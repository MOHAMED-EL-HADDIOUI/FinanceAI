import hashlib

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.activity_service import record_activity, record_audit
from app.core.database import get_db
from app.core.dependencies import current_user, require_role
from app.models import Document, IngestionJob
from app.servicelayer.ingestion import parse_upload, run_job
from app.services import detect_lang

router = APIRouter()
MAX_BYTES = 10_000_000

@router.get("/api/v1/documents")
def list_docs(db: Session = Depends(get_db), u=Depends(current_user)):
    from app.features.reading_time import estimate_reading_time, format_reading_time
    
    docs = db.query(Document).all()
    result = []
    
    for d in docs:
        reading_time = estimate_reading_time(d.content or "", d.language)
        reading_time_formatted = format_reading_time(reading_time, d.language)
        
        result.append({
            "id": str(d.id),
            "title": d.title,
            "category": d.category,
            "language": d.language,
            "status": "active" if d.lifecycle_status == "in_force" else "inactive",
            "processing_status": d.processing_status,
            "lifecycle_status": d.lifecycle_status,
            "is_demo": d.is_demo,
            "chunks": len(d.chunks),
            "reading_time": reading_time,
            "reading_time_formatted": reading_time_formatted,
        })
    
    return result

@router.post("/api/v1/documents")
async def upload(file: UploadFile = File(...), title: str = "", category: str = "Documentation administrative",
                 db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(400, "File too large")
    try:
        ext, _ = parse_upload(file.filename or "", data)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    checksum = hashlib.sha256(data).hexdigest()
    if db.query(Document).filter(Document.checksum == checksum).first():
        raise HTTPException(409, "Duplicate file (checksum exists)")
    try:
        # Extract synchronously for validation, persist text, then ingest via job (async path)
        from app.servicelayer.ingestion import _extract
        text = _extract(ext, data)
    except Exception as e:
        raise HTTPException(400, f"Extraction failed: {e}") from e
    if not text.strip():
        raise HTTPException(400, "Empty or scanned document: no extractable text (OCR not configured)")
    # ATOMIC TRANSACTION: Document creation + ingestion job + audit trail
    try:
        with db.begin_nested():  # Savepoint for nested transaction
            doc = Document(title=title or file.filename, category=category, language=detect_lang(text), content=text,
                           checksum=checksum, lifecycle_status="draft", processing_status="pending", uploaded_by=u.email)
            db.add(doc)
            db.flush()  # Get doc.id without committing
            
            job = IngestionJob(document_id=str(doc.id))
            db.add(job)
            
            record_activity(db, u.id, u.role, "document.uploaded", "DOCUMENT", "UPLOAD", "document", doc.id)
            record_audit(db, u.id, u.role, "DOCUMENT_UPLOAD", "document", doc.id)
        
        db.commit()  # Single commit for all operations
        
        # Execute job inline in demo (production runs outbox worker); idempotent via run_job
        # Job execution happens AFTER commit so failures don't rollback document creation
        run_job(db, job)
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"Document creation failed: {str(e)[:200]}") from e
    return {"id": str(doc.id), "title": doc.title, "chunks": len(doc.chunks or []), "processing_status": doc.processing_status, "job_id": job.id}

@router.get("/api/v1/documents/{doc_id}/pages/{page}")
def page(doc_id: str, page: int, db: Session = Depends(get_db), u=Depends(current_user)):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    if doc.lifecycle_status != "in_force" and u.role not in ("ADMIN", "DOCUMENT_MANAGER", "REVIEWER"):
        raise HTTPException(403, "Access denied to unreleased document")
    chunks = [c for c in doc.chunks if c.page_number == page] or doc.chunks[:1]
    record_activity(db, u.id, u.role, "document.opened", "DOCUMENT", "OPEN", "document", doc.id, meta={"page": page}); db.commit()
    return {"document_id": str(doc.id), "title": doc.title, "page": page, "content": "\n".join(c.content for c in chunks), "is_demo": doc.is_demo}

@router.delete("/api/v1/documents/{doc_id}")
def delete_doc(doc_id: str, db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(404)
    
    # ATOMIC: Delete + audit log
    try:
        with db.begin_nested():
            db.delete(doc)
            from app.models import AuditLog
            db.add(AuditLog(user_id=str(u.id), action="delete_document", detail=doc_id))
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"Delete failed: {str(e)[:200]}") from e
    
    return {"deleted": True}

@router.get("/api/v1/documents/{doc_id}/ingestion-status")
def ingestion_status(doc_id: str, db: Session = Depends(get_db), u=Depends(current_user)):
    job = db.query(IngestionJob).filter(IngestionJob.document_id == doc_id).order_by(IngestionJob.created_at.desc()).first()
    return {"status": job.status if job else "unknown", "progress": job.progress if job else 0, "failure": job.failure_reason if job else ""}

