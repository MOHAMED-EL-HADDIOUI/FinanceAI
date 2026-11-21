"""
Document processing Celery tasks
Handles batch uploads and document pipeline orchestration
"""
from typing import List
import logging
from datetime import datetime
from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.database import SessionLocal
from app.models.upload_batch import UploadBatch, UploadBatchItem, BatchStatus, BatchItemStatus
from app.models.document import Document

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3)
def process_batch_upload(self, batch_id: str):
    """
    Process all files in a batch upload
    Orchestrates individual file processing tasks
    
    Args:
        batch_id: UUID of the batch to process
    """
    db = SessionLocal()
    try:
        batch = db.query(UploadBatch).filter(UploadBatch.id == batch_id).first()
        if not batch:
            logger.error(f"Batch {batch_id} not found")
            return {"error": "Batch not found"}
        
        # Update batch status
        batch.status = BatchStatus.PROCESSING
        batch.started_at = datetime.utcnow()
        db.commit()
        
        logger.info(f"Processing batch {batch_id} with {batch.total_files} files")
        
        # Process each item
        for item in batch.items:
            if item.status == BatchItemStatus.PENDING:
                # Launch processing task for this item
                task = process_single_document.apply_async(
                    args=[str(item.id)],
                    priority=6
                )
                item.celery_task_id = task.id
                item.status = BatchItemStatus.PROCESSING
                item.started_at = datetime.utcnow()
                db.commit()
        
        return {
            "batch_id": str(batch_id),
            "total_files": batch.total_files,
            "status": "processing"
        }
        
    except Exception as e:
        logger.error(f"Error processing batch {batch_id}: {str(e)}")
        if batch:
            batch.status = BatchStatus.FAILED
            batch.error_message = str(e)
            db.commit()
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3)
def process_single_document(self, item_id: str):
    """
    Process a single document from a batch
    Orchestrates OCR, table extraction, categorization, and indexing
    
    Args:
        item_id: UUID of the batch item to process
    """
    db = SessionLocal()
    try:
        item = db.query(UploadBatchItem).filter(UploadBatchItem.id == item_id).first()
        if not item:
            logger.error(f"Batch item {item_id} not found")
            return {"error": "Item not found"}
        
        logger.info(f"Processing document: {item.original_filename}")
        
        # Initialize processing stages
        stages = {
            "upload": False,
            "validation": False,
            "ocr": False,
            "tables": False,
            "categorization": False,
            "indexing": False
        }
        item.processing_stages = stages
        db.commit()
        
        # Stage 1: Upload & Validation (already done)
        stages["upload"] = True
        stages["validation"] = True
        item.progress = 20
        item.processing_stages = stages
        db.commit()
        
        # Stage 2: Check if OCR needed
        is_scanned = check_if_scanned(item.filename)
        if is_scanned:
            from app.tasks.ocr_tasks import ocr_document_task
            ocr_result = ocr_document_task.apply_async(
                args=[str(item.id)],
                priority=8
            )
            # Wait for OCR to complete (or set callback)
            stages["ocr"] = True
        else:
            stages["ocr"] = "not_needed"
        
        item.progress = 40
        item.processing_stages = stages
        db.commit()
        
        # Stage 3: Table extraction
        has_tables = detect_tables(item.filename)
        if has_tables:
            from app.tasks.extraction_tasks import extract_tables_task
            extract_tables_task.apply_async(
                args=[str(item.id)],
                priority=7
            )
            stages["tables"] = True
        else:
            stages["tables"] = "not_needed"
        
        item.progress = 60
        item.processing_stages = stages
        db.commit()
        
        # Stage 4: Auto-categorization
        from app.tasks.categorization_tasks import auto_categorize_task
        auto_categorize_task.apply_async(
            args=[str(item.id)],
            priority=5
        )
        stages["categorization"] = True
        item.progress = 80
        item.processing_stages = stages
        db.commit()
        
        # Stage 5: Indexing (RAG pipeline)
        # This would integrate with existing document indexing
        stages["indexing"] = True
        item.progress = 100
        item.processing_stages = stages
        item.status = BatchItemStatus.COMPLETED
        item.completed_at = datetime.utcnow()
        db.commit()
        
        # Update batch progress
        update_batch_progress(db, item.batch_id)
        
        logger.info(f"Successfully processed document: {item.original_filename}")
        return {
            "item_id": str(item_id),
            "status": "completed",
            "stages": stages
        }
        
    except Exception as e:
        logger.error(f"Error processing document {item_id}: {str(e)}")
        if item:
            item.status = BatchItemStatus.FAILED
            item.error_message = str(e)
            item.completed_at = datetime.utcnow()
            db.commit()
            update_batch_progress(db, item.batch_id)
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
    finally:
        db.close()


def update_batch_progress(db: Session, batch_id: str):
    """Update batch-level progress counters"""
    batch = db.query(UploadBatch).filter(UploadBatch.id == batch_id).first()
    if not batch:
        return
    
    # Count items by status
    completed = len([i for i in batch.items if i.status == BatchItemStatus.COMPLETED])
    failed = len([i for i in batch.items if i.status == BatchItemStatus.FAILED])
    skipped = len([i for i in batch.items if i.status == BatchItemStatus.SKIPPED])
    processed = completed + failed + skipped
    
    batch.completed_files = completed
    batch.failed_files = failed
    batch.skipped_files = skipped
    batch.processed_files = processed
    
    # Update batch status
    if processed >= batch.total_files:
        if failed == batch.total_files:
            batch.status = BatchStatus.FAILED
        else:
            batch.status = BatchStatus.COMPLETED
        batch.completed_at = datetime.utcnow()
    
    db.commit()


def check_if_scanned(filename: str) -> bool:
    """
    Detect if PDF is scanned (image-based) vs native text
    Placeholder - would use pdf2image + image analysis
    """
    # TODO: Implement actual detection logic
    # - Check if PDF has text layer
    # - If no text layer → scanned
    # - If text layer is very sparse → possibly scanned
    return False


def detect_tables(filename: str) -> bool:
    """
    Detect if document contains tables
    Placeholder - would use Tabula or visual analysis
    """
    # TODO: Implement table detection
    # - Use Tabula to scan for table structures
    # - Check for grid patterns
    return False
