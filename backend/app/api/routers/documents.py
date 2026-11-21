import hashlib
import json
import os

from fastapi import APIRouter, Depends, File, Header, HTTPException, Query, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.activity_service import record_activity, record_audit
from app.core.cache import cache_get_or_set, cache_invalidate
from app.core.database import commit_with_retry, get_db
from app.core.dependencies import current_user, require_role, tenant_of
from app.core.idempotency import get_cached_response, store_idempotent_response
from app.models import AuditLog, Chunk, Document, IngestionJob, OutboxEvent
from app.servicelayer.ingestion import _extract, parse_upload, run_job
from app.services import detect_lang

router = APIRouter()
MAX_BYTES = 10_000_000


@router.get("/api/v1/documents")
def list_docs(db: Session = Depends(get_db), u=Depends(current_user)):
    from app.features.reading_time import estimate_reading_time, format_reading_time

    tid = tenant_of(u)

    def _load() -> list[dict]:
        docs = db.query(Document).filter(Document.tenant_id == tid).order_by(Document.created_at.desc()).all()
        # Single aggregate query avoids N+1 lazy-loads on Document.chunks
        chunk_counts: dict[str, int] = {
            str(doc_id): int(cnt)
            for doc_id, cnt in (
                db.query(Chunk.document_id, func.count(Chunk.id))
                .filter(Chunk.tenant_id == tid)
                .group_by(Chunk.document_id)
                .all()
            )
        }
        result = []
        for d in docs:
            reading_time = estimate_reading_time(d.content or "", d.language)
            reading_time_formatted = format_reading_time(reading_time, d.language)
            result.append(
                {
                    "id": str(d.id),
                    "title": d.title,
                    "category": d.category,
                    "language": d.language,
                    "status": "active" if d.lifecycle_status == "in_force" else "inactive",
                    "processing_status": d.processing_status,
                    "lifecycle_status": d.lifecycle_status,
                    "is_demo": d.is_demo,
                    "chunks": int(chunk_counts.get(d.id, 0)),
                    "reading_time": reading_time,
                    "reading_time_formatted": reading_time_formatted,
                }
            )
        return result

    return cache_get_or_set("docs_list", f"t:{tid}", _load, ttl_seconds=60)


@router.post("/api/v1/documents")
async def upload(
    file: UploadFile = File(...),
    title: str = "",
    category: str = "Documentation administrative",
    async_ingest: bool = Query(default=False),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER")),
):
    tid = tenant_of(u)
    if idempotency_key:
        cached = get_cached_response(db, idempotency_key, "/api/v1/documents", "POST", user_id=str(u.id))
        if cached is not None:
            return cached

    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File too large (max 10 MB)")
    safe_filename = os.path.basename((file.filename or "document.txt").replace("\\", "/").replace("\x00", ""))
    try:
        ext, _ = parse_upload(file.filename or "", data)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    checksum = hashlib.sha256(data).hexdigest()
    if db.query(Document).filter(Document.checksum == checksum, Document.tenant_id == tid).first():
        raise HTTPException(409, "Duplicate file (checksum exists)")
    try:
        text = _extract(ext, data)
    except Exception as e:
        raise HTTPException(400, f"Extraction failed: {e}") from e
    if not text.strip():
        raise HTTPException(400, "Empty or scanned document: no extractable text (OCR not configured)")

    # ATOMIC TRANSACTION: Document creation + ingestion job + outbox + audit trail
    try:
        doc = Document(
            title=title or safe_filename,
            category=category,
            language=detect_lang(text),
            content=text,
            checksum=checksum,
            lifecycle_status="draft",
            processing_status="pending",
            uploaded_by=u.email,
            tenant_id=tid,
        )
        db.add(doc)
        db.flush()

        job = IngestionJob(document_id=str(doc.id), tenant_id=tid)
        db.add(job)
        db.flush()
        if async_ingest:
            db.add(
                OutboxEvent(
                    event_id=f"ingest:{job.id}",
                    event_type="document.ingest_requested",
                    payload=json.dumps({"document_id": str(doc.id), "job_id": str(job.id), "tenant_id": tid}),
                    tenant_id=tid,
                )
            )
        record_activity(db, u.id, u.role, "document.uploaded", "DOCUMENT", "UPLOAD", "document", doc.id, tenant_id=tid)
        record_audit(db, u.id, u.role, "DOCUMENT_UPLOAD", "document", doc.id, tenant_id=tid)
        commit_with_retry(db)
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"Document creation failed: {str(e)[:200]}") from e

    if not async_ingest:
        # Execute job inline after commit so ingestion failures leave Document/Job durable
        run_job(db, job)

    cache_invalidate("docs_list")
    resp_body = {
        "id": str(doc.id),
        "title": doc.title,
        "chunks": len(doc.chunks or []),
        "processing_status": doc.processing_status,
        "job_id": job.id,
    }
    if idempotency_key:
        store_idempotent_response(db, idempotency_key, resp_body, "/api/v1/documents", "POST", user_id=str(u.id))
    return resp_body


@router.get("/api/v1/documents/{doc_id}/pages/{page}")
def page(doc_id: str, page: int, db: Session = Depends(get_db), u=Depends(current_user)):
    tid = tenant_of(u)
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    if getattr(doc, "tenant_id", "default") != tid:
        raise HTTPException(403, "Access denied across tenant boundary")
    if doc.lifecycle_status != "in_force" and u.role not in ("ADMIN", "DOCUMENT_MANAGER", "REVIEWER"):
        raise HTTPException(403, "Access denied to unreleased document")
    chunks = [c for c in doc.chunks if c.page_number == page] or doc.chunks[:1]
    record_activity(
        db, u.id, u.role, "document.opened", "DOCUMENT", "OPEN", "document", doc.id, meta={"page": page}, tenant_id=tid
    )
    commit_with_retry(db)
    return {
        "document_id": str(doc.id),
        "title": doc.title,
        "page": page,
        "content": "\n".join(c.content for c in chunks),
        "is_demo": doc.is_demo,
    }


@router.delete("/api/v1/documents/{doc_id}")
def delete_doc(doc_id: str, db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    tid = tenant_of(u)
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(404)
    if getattr(doc, "tenant_id", "default") != tid:
        raise HTTPException(403, "Access denied across tenant boundary")

    try:
        db.delete(doc)
        db.add(AuditLog(user_id=str(u.id), tenant_id=tid, action="delete_document", detail=doc_id))
        commit_with_retry(db)
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"Delete failed: {str(e)[:200]}") from e

    cache_invalidate("docs_list")
    return {"deleted": True}


@router.get("/api/v1/documents/{doc_id}/ingestion-status")
def ingestion_status(doc_id: str, db: Session = Depends(get_db), u=Depends(current_user)):
    tid = tenant_of(u)
    doc = db.get(Document, doc_id)
    if not doc or getattr(doc, "tenant_id", "default") != tid:
        raise HTTPException(403, "Access denied")
    job = (
        db.query(IngestionJob)
        .filter(IngestionJob.document_id == doc_id, IngestionJob.tenant_id == tid)
        .order_by(IngestionJob.created_at.desc())
        .first()
    )
    return {
        "status": job.status if job else "unknown",
        "progress": job.progress if job else 0,
        "failure": job.failure_reason if job else "",
    }
