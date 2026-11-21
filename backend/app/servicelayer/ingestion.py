"""Async ingestion: parse -> chunk -> embed -> persist, via IngestionJob + outbox (idempotent, retry, DLQ)."""
import io
import json
import os

from sqlalchemy import text

from app.core.config import settings
from app.embeddings import get_embedding_provider
from app.models import Chunk, Document, IngestionJob
from app.services import chunk_text, embed


def _extract(ext: str, data: bytes) -> str:
    if ext == "pdf":
        from pypdf import PdfReader

        r = PdfReader(io.BytesIO(data))
        return "\n".join((p.extract_text() or "") for p in r.pages)
    if ext == "docx":
        import docx

        d = docx.Document(io.BytesIO(data))
        parts = [p.text for p in d.paragraphs if p.text and p.text.strip()]
        for table in d.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return "\n".join(parts)
    return data.decode("utf-8", errors="ignore")


def parse_upload(file_name: str, data: bytes) -> tuple[str, str]:
    raw_name = (file_name or "").replace("\x00", "")
    if ".." in raw_name or "/" in raw_name or "\\" in raw_name:
        safe_name = os.path.basename(raw_name.replace("\\", "/"))
        if not safe_name or ".." in safe_name:
            raise ValueError("Invalid filename")
    else:
        safe_name = raw_name
    ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
    if ext not in ("pdf", "txt", "md", "docx", "csv"):
        raise ValueError("Unsupported format")
    if ext == "pdf" and not data.lstrip().startswith(b"%PDF-"):
        raise ValueError("Invalid PDF signature")
    if ext == "docx" and not data.startswith(b"PK\x03\x04"):
        raise ValueError("Invalid DOCX archive signature")
    if ext in ("txt", "md", "csv") and b"\x00" in data:
        raise ValueError("Binary null byte rejected in text upload")
    return ext, _extract(ext, data)


def ingest(db, doc: Document, text_content: str) -> int:
    prov = get_embedding_provider()
    model_name = prov.get_model_name()
    is_pg = not settings.DATABASE_URL.startswith("sqlite")
    expected_dim = int(settings.EMBED_DIM) if (is_pg or settings.ENV == "production") else 0
    doc_tenant = getattr(doc, "tenant_id", "default") or "default"
    created: list[tuple[Chunk, list[float]]] = []
    for c in chunk_text(text_content):
        vec = [float(x) for x in embed(c["content"])]
        if not vec or (expected_dim and len(vec) != expected_dim):
            raise RuntimeError(f"Embedding dimension validation failed: got {len(vec)}, expected {expected_dim}")
        chunk_obj = Chunk(
            document_id=doc.id,
            tenant_id=doc_tenant,
            page_number=c["page_number"],
            chunk_index=c["chunk_index"],
            content=c["content"],
            content_hash=c["content_hash"],
            language=doc.language,
            section_title=c.get("section_title", ""),
            embedding=json.dumps(vec),
            embedding_model=model_name,
            embedding_dim=len(vec),
        )
        db.add(chunk_obj)
        created.append((chunk_obj, vec))
    db.flush()
    if is_pg:
        for chunk_obj, vec in created:
            if len(vec) == 2048:
                vec_str = "[" + ",".join(f"{v:.6f}" for v in vec) + "]"
                db.execute(
                    text("UPDATE document_chunks SET embedding_vector = CAST(:vec AS vector) WHERE id = :id"),
                    {"vec": vec_str, "id": str(chunk_obj.id)},
                )
    return len(created)


def run_job(db, job: IngestionJob) -> None:
    doc = db.get(Document, job.document_id)
    if not doc:
        job.status = "dead_letter"
        job.failure_reason = "document not found"
        db.commit()
        return
    try:
        # Idempotent: clear existing chunks on retry
        db.query(Chunk).filter(Chunk.document_id == doc.id).delete()
        doc.processing_status = "processing"
        db.flush()
        body = doc.content or ""
        if not body.strip():
            raise ValueError("Empty or scanned document: no extractable text (OCR not configured)")
        ingest(db, doc, body)
        doc.processing_status = "ready"
        job.status = "processed"
        job.progress = 100
    except Exception as e:
        db.rollback()
        job.retry_count += 1
        if job.retry_count >= job.max_retries:
            job.status = "dead_letter"
            job.failure_reason = str(e)[:300]
        else:
            job.status = "pending"
            job.failure_reason = str(e)[:300]
        doc = db.get(Document, job.document_id)
        if doc:
            doc.processing_status = "failed"
    db.commit()
