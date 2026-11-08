"""Async ingestion: parse → chunk → embed → persist, via IngestionJob + outbox (idempotent, retry, DLQ)."""
import hashlib, json, io
from app.models import Document, Chunk, IngestionJob
from app.services import chunk_text, embed, detect_lang
from app.embeddings import get_embedding_provider

def _extract(ext: str, data: bytes) -> str:
    if ext == "pdf":
        from pypdf import PdfReader
        r = PdfReader(io.BytesIO(data))
        pages = []
        for p in r.pages:
            pages.append(p.extract_text() or "")
        return "\n".join(pages)
    if ext == "docx":
        raise ValueError("DOCX extraction not configured — upload PDF/TXT/MD")
    return data.decode("utf-8", errors="ignore")

def parse_upload(file_name: str, data: bytes) -> str:
    ext = file_name.rsplit(".", 1)[-1].lower() if file_name else ""
    if ext not in ("pdf", "txt", "md", "docx", "csv"):
        raise ValueError("Unsupported format")
    return ext, _extract(ext, data)

def ingest(db, doc: Document, text: str) -> int:
    prov = get_embedding_provider()
    for c in chunk_text(text):
        db.add(Chunk(document_id=doc.id, page_number=c["page_number"], chunk_index=c["chunk_index"],
                     content=c["content"], content_hash=c["content_hash"], language=doc.language,
                     section_title=c.get("section_title", ""), embedding=json.dumps(embed(c["content"])),
                     embedding_model=prov.get_model_name(), embedding_dim=prov.get_embedding_dimension()))
    return len(doc.chunks)

def run_job(db, job: IngestionJob) -> None:
    doc = db.get(Document, job.document_id)
    if not doc:
        job.status = "dead_letter"; job.failure_reason = "document not found"; db.commit(); return
    try:
        # Idempotent: clear existing chunks on retry
        db.query(Chunk).filter(Chunk.document_id == doc.id).delete()
        doc.processing_status = "processing"; db.flush()
        text = doc.content or ""
        if not text.strip():
            raise ValueError("Empty or scanned document: no extractable text (OCR not configured)")
        ingest(db, doc, text)
        doc.processing_status = "ready"; job.status = "processed"; job.progress = 100
    except Exception as e:
        db.rollback()
        job.retry_count += 1
        if job.retry_count >= job.max_retries:
            job.status = "dead_letter"; job.failure_reason = str(e)[:300]
        else:
            job.status = "pending"; job.failure_reason = str(e)[:300]
        doc = db.get(Document, job.document_id)
        if doc: doc.processing_status = "failed"
    db.commit()
