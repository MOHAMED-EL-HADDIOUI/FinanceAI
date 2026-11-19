"""
Table Extraction Celery Tasks
Extract tables from PDFs using multiple engines (Camelot, pdfplumber, Tabula)
"""
import logging
import os
import json
from datetime import datetime
from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.database import SessionLocal
from app.models.upload_batch import UploadBatchItem
from app.models.document import Document
from app.services.table_extraction_service import TableExtractionService

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=2, queue='extraction')
def extract_tables_task(self, item_id: str, file_path: str):
    """
    Extract tables from PDF document using multi-engine approach.
    
    Features:
    - Auto-selects best extraction engine (Camelot, pdfplumber, Tabula)
    - Extracts structured data with quality scoring
    - Stores table metadata in database
    - Exports tables to CSV
    
    Args:
        item_id: UUID of upload batch item
        file_path: Path to PDF file
        
    Returns:
        Dict with extraction results
    """
    db = SessionLocal()
    
    try:
        item = db.query(UploadBatchItem).filter(UploadBatchItem.id == item_id).first()
        if not item:
            logger.error(f"Batch item {item_id} not found")
            return {"error": "Item not found"}
        
        if not item.document_id:
            logger.error(f"No document associated with item {item_id}")
            return {"error": "No document"}
        
        logger.info(f"Starting table extraction: {item.original_filename}")
        
        # Initialize extraction service
        extraction_service = TableExtractionService()
        
        # Extract tables
        result = extraction_service.extract_tables_from_pdf(file_path, strategy="auto")
        
        # Update document with table info
        document = db.query(Document).filter(Document.id == item.document_id).first()
        if document:
            document.has_tables = result["has_tables"]
            document.table_count = result["table_count"]
        
        # Save tables to CSV if extracted
        saved_files = []
        if result["has_tables"] and result["tables"]:
            output_dir = os.path.join(
                os.path.dirname(file_path),
                f"tables_{item.document_id}"
            )
            saved_files = extraction_service.save_tables_to_csv(
                result["tables"],
                output_dir
            )
        
        # Update processing stages
        if item.processing_stages:
            item.processing_stages["tables"] = "completed"
        
        db.commit()
        
        logger.info(
            f"Extracted {result['table_count']} tables from {item.original_filename} "
            f"using {result['extraction_method']} (quality: {result['quality_score']:.2%})"
        )
        
        return {
            "item_id": str(item_id),
            "document_id": str(item.document_id),
            "status": "completed",
            "has_tables": result["has_tables"],
            "table_count": result["table_count"],
            "extraction_method": result["extraction_method"],
            "quality_score": result["quality_score"],
            "csv_files": saved_files
        }
        
    except Exception as e:
        logger.error(f"Table extraction failed for {item_id}: {str(e)}")
        
        # Update item status
        if item:
            if item.processing_stages:
                item.processing_stages["tables"] = "failed"
            item.error_message = f"Table extraction error: {str(e)}"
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


@celery_app.task(queue='extraction')
def detect_tables_in_pdf(pdf_path: str):
    """
    Quick table detection (no extraction) for initial screening.
    
    Useful for:
    - Filtering documents that need table extraction
    - Batch processing prioritization
    - Resource allocation
    
    Args:
        pdf_path: Path to PDF file
        
    Returns:
        Dict with table detection results
    """
    try:
        extraction_service = TableExtractionService()
        
        has_tables = extraction_service.detect_table_presence(pdf_path)
        
        logger.info(f"Table detection for {pdf_path}: {'found' if has_tables else 'not found'}")
        
        return {
            "pdf_path": pdf_path,
            "has_tables": has_tables,
            "status": "completed"
        }
        
    except Exception as e:
        logger.error(f"Table detection failed for {pdf_path}: {e}")
        return {
            "pdf_path": pdf_path,
            "has_tables": False,
            "status": "failed",
            "error": str(e)
        }


@celery_app.task(queue='extraction')
def batch_extract_tables(document_ids: list):
    """
    Batch table extraction for multiple documents.
    
    Args:
        document_ids: List of document UUIDs
        
    Returns:
        Dict with extraction stats
    """
    db = SessionLocal()
    
    try:
        extraction_service = TableExtractionService()
        
        successful = 0
        failed = 0
        total_tables = 0
        
        for doc_id in document_ids:
            try:
                document = db.query(Document).filter(Document.id == doc_id).first()
                if not document or not document.file_path:
                    failed += 1
                    continue
                
                # Extract tables
                result = extraction_service.extract_tables_from_pdf(
                    document.file_path,
                    strategy="auto"
                )
                
                # Update document
                document.has_tables = result["has_tables"]
                document.table_count = result["table_count"]
                
                db.commit()
                
                successful += 1
                total_tables += result["table_count"]
                
            except Exception as e:
                logger.error(f"Failed to extract tables from document {doc_id}: {e}")
                failed += 1
        
        logger.info(
            f"Batch table extraction complete: {successful} successful, "
            f"{failed} failed, {total_tables} tables extracted"
        )
        
        return {
            "total": len(document_ids),
            "successful": successful,
            "failed": failed,
            "total_tables_extracted": total_tables,
            "status": "completed"
        }
        
    except Exception as e:
        logger.error(f"Batch table extraction failed: {e}")
        return {
            "status": "failed",
            "error": str(e)
        }
        
    finally:
        db.close()
