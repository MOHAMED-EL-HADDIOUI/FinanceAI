"""
Batch Upload API Router
Handles multi-file uploads with progress tracking
"""
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from fastapi.responses import JSONResponse
from typing import List
from sqlalchemy.orm import Session
import uuid
import os
import shutil
import tempfile
from datetime import datetime

from app.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.models.upload_batch import UploadBatch, UploadBatchItem, BatchStatus, BatchItemStatus
from app.tasks.document_tasks import process_batch_upload

router = APIRouter(prefix="/api/v1/documents", tags=["batch-upload"])

# Configuration
UPLOAD_DIR = os.getenv("UPLOAD_DIR") or os.path.join(tempfile.gettempdir(), "financeai_uploads")
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
MAX_BATCH_SIZE = 20  # files
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".docx", ".csv", ".xlsx"}


@router.post("/batch", response_model=dict)
async def create_batch_upload(
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload multiple documents in a batch
    
    **Limits:**
    - Max 20 files per batch
    - Max 50MB per file
    - Allowed formats: PDF, TXT, MD, DOCX, CSV, XLSX
    
    **Returns:**
    - batch_id: UUID for tracking progress
    - batch_status: Initial status
    - files: List of uploaded files with IDs
    """
    # Validation
    if len(files) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No files provided"
        )
    
    if len(files) > MAX_BATCH_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Too many files. Maximum {MAX_BATCH_SIZE} files per batch"
        )
    
    # ATOMIC TRANSACTION: Create batch + all items
    try:
        with db.begin_nested():
            # Create batch record
            batch = UploadBatch(
                user_id=current_user.id,
                total_files=len(files),
                status=BatchStatus.QUEUED,
                metadata={
                    "upload_method": "api",
                    "client_timestamp": datetime.utcnow().isoformat()
                }
            )
            db.add(batch)
            db.flush()  # Get batch.id
            
            # Create upload directory for this batch
            batch_dir = os.path.join(UPLOAD_DIR, str(batch.id))
            os.makedirs(batch_dir, exist_ok=True)
            
            uploaded_items = []
            
            # Process each file
            for file in files:
                try:
                    # Validate file extension
                    filename = file.filename.lower()
                    file_ext = os.path.splitext(filename)[1]
                    if file_ext not in ALLOWED_EXTENSIONS:
                        raise ValueError(f"File type {file_ext} not allowed")
                    
                    # Read file to check size
                    content = await file.read()
                    file_size = len(content)
                    
                    if file_size > MAX_FILE_SIZE:
                        raise ValueError(f"File too large: {file_size / 1024 / 1024:.1f}MB (max {MAX_FILE_SIZE / 1024 / 1024}MB)")
                    
                    # Generate unique filename
                    unique_filename = f"{uuid.uuid4()}{file_ext}"
                    file_path = os.path.join(batch_dir, unique_filename)
                    
                    # Save file
                    with open(file_path, "wb") as f:
                        f.write(content)
                    
                    # Create batch item record
                    item = UploadBatchItem(
                        batch_id=batch.id,
                        filename=file_path,
                        original_filename=file.filename,
                        file_size=file_size,
                        mime_type=file.content_type,
                        status=BatchItemStatus.PENDING
                    )
                    db.add(item)
                    db.flush()
                    
                    uploaded_items.append({
                        "id": str(item.id),
                        "original_filename": file.filename,
                        "file_size": file_size,
                        "status": "pending"
                    })
                    
                except ValueError as e:
                    # Skip this file and continue
                    skipped_item = UploadBatchItem(
                        batch_id=batch.id,
                        filename="",
                        original_filename=file.filename,
                        file_size=0,
                        status=BatchItemStatus.SKIPPED,
                        error_message=str(e)
                    )
                    db.add(skipped_item)
                    batch.skipped_files += 1
        
        db.commit()  # Single commit for batch + all items
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"Batch creation failed: {str(e)[:200]}") from e
    
    # Trigger async processing
    task = process_batch_upload.apply_async(
        args=[str(batch.id)],
        priority=6
    )
    
    return {
        "batch_id": str(batch.id),
        "status": "queued",
        "total_files": len(files),
        "uploaded_files": len(uploaded_items),
        "skipped_files": batch.skipped_files,
        "files": uploaded_items,
        "task_id": task.id
    }


@router.get("/batch/{batch_id}/status", response_model=dict)
async def get_batch_status(
    batch_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get status of a batch upload
    
    **Returns:**
    - Batch progress (percentage)
    - Status (queued, processing, completed, failed)
    - Individual file statuses
    - Success rate
    """
    batch = db.query(UploadBatch).filter(
        UploadBatch.id == batch_id,
        UploadBatch.user_id == current_user.id
    ).first()
    
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Batch not found"
        )
    
    return batch.to_dict()


@router.get("/batch/recent", response_model=List[dict])
async def get_recent_batches(
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get user's recent batch uploads
    
    **Query Parameters:**
    - limit: Number of batches to return (default 10, max 50)
    """
    if limit > 50:
        limit = 50
    
    batches = db.query(UploadBatch).filter(
        UploadBatch.user_id == current_user.id
    ).order_by(UploadBatch.created_at.desc()).limit(limit).all()
    
    return [batch.to_dict() for batch in batches]


@router.post("/batch/{batch_id}/retry", response_model=dict)
async def retry_batch(
    batch_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retry failed files in a batch
    
    **Returns:**
    - Number of files queued for retry
    """
    batch = db.query(UploadBatch).filter(
        UploadBatch.id == batch_id,
        UploadBatch.user_id == current_user.id
    ).first()
    
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Batch not found"
        )
    
    # Find failed items
    failed_items = [item for item in batch.items if item.status == BatchItemStatus.FAILED]
    
    if not failed_items:
        return {"message": "No failed items to retry", "retry_count": 0}
    
    # Reset failed items to pending
    from app.tasks.document_tasks import process_single_document
    retry_count = 0
    
    for item in failed_items:
        item.status = BatchItemStatus.PENDING
        item.error_message = None
        item.progress = 0
        
        # Re-queue processing
        task = process_single_document.apply_async(
            args=[str(item.id)],
            priority=6
        )
        item.celery_task_id = task.id
        retry_count += 1
    
    # Update batch status
    if batch.status == BatchStatus.FAILED:
        batch.status = BatchStatus.PROCESSING
    
    batch.failed_files = batch.failed_files - retry_count
    batch.processed_files = batch.processed_files - retry_count
    
    db.commit()
    
    return {
        "message": f"Retrying {retry_count} failed files",
        "retry_count": retry_count,
        "batch_id": str(batch_id)
    }


@router.delete("/batch/{batch_id}", response_model=dict)
async def cancel_batch(
    batch_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Cancel a batch upload (only if not completed)
    
    **Note:** Files already processed will remain in the system
    """
    batch = db.query(UploadBatch).filter(
        UploadBatch.id == batch_id,
        UploadBatch.user_id == current_user.id
    ).first()
    
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Batch not found"
        )
    
    if batch.status == BatchStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel completed batch"
        )
    
    # Mark as cancelled
    batch.status = BatchStatus.CANCELLED
    batch.completed_at = datetime.utcnow()
    
    # Cancel pending items
    for item in batch.items:
        if item.status == BatchItemStatus.PENDING:
            item.status = BatchItemStatus.SKIPPED
            item.error_message = "Batch cancelled by user"
    
    db.commit()
    
    return {
        "message": "Batch cancelled",
        "batch_id": str(batch_id),
        "status": "cancelled"
    }
