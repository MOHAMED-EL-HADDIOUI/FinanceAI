"""
OCR Celery Tasks
Async text extraction from scanned PDFs
"""
import logging
from datetime import datetime
from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.database import SessionLocal
from app.models.upload_batch import UploadBatchItem, BatchItemStatus
from app.models.document import Document
from app.services.ocr_service import OCRService, OCRResult

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=2)
def ocr_document_task(self, item_id: str):
    """
    Perform OCR on a document
    
    Args:
        item_id: UUID of upload batch item
        
    Returns:
        Dict with OCR results
    """
    db = SessionLocal()
    
    try:
        # Get batch item
        item = db.query(UploadBatchItem).filter(UploadBatchItem.id == item_id).first()
        if not item:
            logger.error(f"Batch item {item_id} not found")
            return {"error": "Item not found"}
        
        logger.info(f"Starting OCR: {item.original_filename}")
        
        # Initialize OCR service
        ocr_service = OCRService()
        
        # Check if file is actually scanned
        if not ocr_service.is_scanned_pdf(item.filename):
            logger.info(f"File is not scanned, skipping OCR: {item.original_filename}")
            
            # Update processing stages
            if item.processing_stages:
                item.processing_stages["ocr"] = "not_needed"
            
            db.commit()
            return {"status": "skipped", "reason": "not_scanned"}
        
        # Perform OCR
        result = ocr_service.process_pdf(
            pdf_path=item.filename,
            language=None,  # Auto-detect
            preprocess=True
        )
        
        # Save OCR text to file
        text_output_path = item.filename + ".ocr.txt"
        ocr_service.save_result(result, text_output_path)
        
        # Update document if it exists
        if item.document_id:
            document = db.query(Document).filter(Document.id == item.document_id).first()
            if document:
                document.is_scanned = True
                document.ocr_confidence = result.confidence
                document.ocr_language = result.language
                
                # Store OCR warnings in metadata
                if result.warnings:
                    if not document.metadata:
                        document.metadata = {}
                    document.metadata["ocr_warnings"] = result.warnings
        
        # Update batch item
        if item.processing_stages:
            item.processing_stages["ocr"] = True
        
        db.commit()
        
        logger.info(f"OCR completed: {item.original_filename}, confidence: {result.confidence:.1f}%")
        
        return {
            "item_id": str(item_id),
            "status": "completed",
            "confidence": result.confidence,
            "language": result.language,
            "page_count": result.page_count,
            "processing_time": result.processing_time,
            "text_length": len(result.text),
            "warnings": result.warnings
        }
        
    except Exception as e:
        logger.error(f"OCR failed for {item_id}: {str(e)}")
        
        # Update item with error
        if item:
            if item.processing_stages:
                item.processing_stages["ocr"] = False
            
            # Don't fail the entire item, just mark OCR as failed
            if not item.error_message:
                item.error_message = f"OCR failed: {str(e)}"
            
            db.commit()
        
        # Retry logic
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
        
        return {
            "item_id": str(item_id),
            "status": "failed",
            "error": str(e)
        }
        
    finally:
        db.close()


@celery_app.task(bind=True)
def batch_ocr_quality_report(self, batch_id: str):
    """
    Generate OCR quality report for entire batch
    
    Args:
        batch_id: UUID of upload batch
        
    Returns:
        Dict with quality statistics
    """
    db = SessionLocal()
    
    try:
        from app.models.upload_batch import UploadBatch
        
        batch = db.query(UploadBatch).filter(UploadBatch.id == batch_id).first()
        if not batch:
            return {"error": "Batch not found"}
        
        # Collect OCR stats from documents
        ocr_stats = {
            "total_documents": 0,
            "scanned_documents": 0,
            "avg_confidence": 0.0,
            "low_quality_count": 0,
            "language_distribution": {},
            "warnings": []
        }
        
        confidences = []
        
        for item in batch.items:
            if item.document_id:
                doc = db.query(Document).filter(Document.id == item.document_id).first()
                if doc and doc.is_scanned:
                    ocr_stats["scanned_documents"] += 1
                    
                    if doc.ocr_confidence:
                        confidences.append(doc.ocr_confidence)
                        
                        if doc.ocr_confidence < 70:
                            ocr_stats["low_quality_count"] += 1
                    
                    # Language distribution
                    if doc.ocr_language:
                        lang = doc.ocr_language
                        ocr_stats["language_distribution"][lang] = \
                            ocr_stats["language_distribution"].get(lang, 0) + 1
                    
                    # Collect warnings
                    if doc.metadata and "ocr_warnings" in doc.metadata:
                        ocr_stats["warnings"].extend(doc.metadata["ocr_warnings"])
            
            ocr_stats["total_documents"] += 1
        
        # Calculate averages
        if confidences:
            ocr_stats["avg_confidence"] = sum(confidences) / len(confidences)
        
        logger.info(f"OCR quality report for batch {batch_id}: {ocr_stats}")
        
        return ocr_stats
        
    except Exception as e:
        logger.error(f"Failed to generate OCR report: {e}")
        return {"error": str(e)}
        
    finally:
        db.close()


@celery_app.task
def test_ocr_service():
    """
    Test task to verify OCR service is working
    Health check for Tesseract installation
    
    Returns:
        Dict with service status
    """
    try:
        from app.services.ocr_service import OCRService
        
        service = OCRService()
        
        # Try to get Tesseract version
        import pytesseract
        version = pytesseract.get_tesseract_version()
        
        return {
            "status": "healthy",
            "tesseract_version": str(version),
            "languages_available": pytesseract.get_languages()
        }
        
    except Exception as e:
        logger.error(f"OCR service test failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }
