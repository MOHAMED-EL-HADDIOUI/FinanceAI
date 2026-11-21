"""
Auto-Categorization Celery Tasks
AI-based document classification using embeddings and ML
"""
import logging
from datetime import datetime
from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.database import SessionLocal
from app.models.upload_batch import UploadBatchItem
from app.models.document import Document
from app.services.categorization_service import CategorizationService

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=2, queue='default')
def auto_categorize_task(self, item_id: str):
    """
    Automatically categorize document using embeddings and ML-based classification.
    
    Features:
    - Semantic similarity with existing documents
    - Keyword and pattern matching
    - Multi-label suggestions
    - Confidence scoring
    
    Args:
        item_id: UUID of upload batch item
        
    Returns:
        Dict with categorization results
    """
    db = SessionLocal()
    
    try:
        item = db.query(UploadBatchItem).filter(UploadBatchItem.id == item_id).first()
        if not item:
            logger.error(f"Batch item {item_id} not found")
            return {"error": "Item not found"}
        
        logger.info(f"Starting auto-categorization: {item.original_filename}")
        
        # Get document
        if not item.document_id:
            logger.error(f"No document_id for batch item {item_id}")
            return {"error": "No document associated"}
        
        document = db.query(Document).filter(Document.id == item.document_id).first()
        if not document:
            logger.error(f"Document {item.document_id} not found")
            return {"error": "Document not found"}
        
        # Get categorization service
        categorization_service = CategorizationService(db)
        
        # Prepare content and metadata
        content = document.content or ""
        metadata = {
            "filename": item.original_filename,
            "file_type": document.file_type,
            "file_size": item.file_size
        }
        
        # Categorize document
        result = categorization_service.categorize_document(
            document_id=str(document.id),
            content=content,
            metadata=metadata
        )
        
        # Update document with results
        document.auto_category = result["category"]
        document.category_confidence = result["confidence"]
        
        # Store suggested categories
        suggested = [
            {"category": s["category"], "confidence": s["confidence"]}
            for s in result["suggested_categories"]
        ]
        document.suggested_categories = suggested
        
        # Update processing stages
        if item.processing_stages:
            item.processing_stages["categorization"] = "completed"
        
        db.commit()
        
        logger.info(
            f"Categorized {item.original_filename} as '{result['category']}' "
            f"with {result['confidence']:.2%} confidence"
        )
        
        return {
            "item_id": str(item_id),
            "document_id": str(document.id),
            "status": "completed",
            "category": result["category"],
            "confidence": result["confidence"],
            "suggested_categories": result["suggested_categories"],
            "reasoning": result.get("reasoning", "")
        }
        
    except Exception as e:
        logger.error(f"Auto-categorization failed for {item_id}: {str(e)}")
        
        # Update item status
        if item:
            if item.processing_stages:
                item.processing_stages["categorization"] = "failed"
            item.error_message = f"Categorization error: {str(e)}"
            db.commit()
        
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
        
        return {
            "item_id": str(item_id),
            "status": "failed",
            "error": str(e)
        }
        
    finally:
        db.close()


@celery_app.task(queue='default')
def batch_categorize_documents(document_ids: list):
    """
    Bulk categorization for multiple documents.
    
    Useful for:
    - Categorizing uncategorized documents
    - Recategorizing with improved models
    - Batch processing after model updates
    
    Args:
        document_ids: List of document UUIDs
        
    Returns:
        Dict with categorization stats
    """
    db = SessionLocal()
    
    try:
        categorization_service = CategorizationService(db)
        
        successful = 0
        failed = 0
        
        for doc_id in document_ids:
            try:
                document = db.query(Document).filter(Document.id == doc_id).first()
                if not document:
                    logger.warning(f"Document {doc_id} not found")
                    failed += 1
                    continue
                
                # Categorize
                result = categorization_service.categorize_document(
                    document_id=str(document.id),
                    content=document.content or "",
                    metadata={
                        "filename": document.filename,
                        "file_type": document.file_type
                    }
                )
                
                # Update document
                document.auto_category = result["category"]
                document.category_confidence = result["confidence"]
                document.suggested_categories = [
                    {"category": s["category"], "confidence": s["confidence"]}
                    for s in result["suggested_categories"]
                ]
                
                db.commit()
                successful += 1
                
            except Exception as e:
                logger.error(f"Failed to categorize document {doc_id}: {e}")
                failed += 1
        
        logger.info(
            f"Bulk categorization complete: {successful} successful, {failed} failed"
        )
        
        return {
            "total": len(document_ids),
            "successful": successful,
            "failed": failed,
            "status": "completed"
        }
        
    except Exception as e:
        logger.error(f"Bulk categorization failed: {e}")
        return {"error": str(e), "status": "failed"}
        
    finally:
        db.close()


@celery_app.task(queue='default')
def recategorize_all_documents():
    """
    Recategorize all documents in the system.
    
    Useful after:
    - Major model updates
    - Category definition changes
    - Performance improvements
    
    Returns:
        Dict with recategorization stats
    """
    db = SessionLocal()
    
    try:
        # Get all document IDs
        document_ids = [str(doc.id) for doc in db.query(Document.id).all()]
        
        logger.info(f"Starting recategorization of {len(document_ids)} documents")
        
        # Trigger batch categorization
        result = batch_categorize_documents.delay(document_ids)
        
        return {
            "total_documents": len(document_ids),
            "task_id": result.id,
            "status": "started"
        }
        
    except Exception as e:
        logger.error(f"Failed to start recategorization: {e}")
        return {"error": str(e), "status": "failed"}
        
    finally:
        db.close()
