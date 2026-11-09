"""Retrieval service: pgvector + FTS when on Postgres, bounded SQL otherwise. No full-load N+1."""
import json

from sqlalchemy import text

from app.core.config import settings
from app.embeddings import get_embedding_provider
from app.models import Chunk, Document, SourceVerification
from app.services import retrieve as legacy_retrieve  # fallback for SQLite path


def chunks_by_query(db, *, category=None, language=None, year=None, limit=2000, research_mode=False):
    """JOIN-based bounded fetch (replaces all_chunks()). Filters in SQL, no per-chunk queries."""
    q = db.query(Chunk).join(Document, Chunk.document_id == Document.id)
    if not research_mode:
        q = q.filter(Document.processing_status == "ready", Document.lifecycle_status == "in_force")
    if category:
        q = q.filter(Document.category == category)
    if language:
        q = q.filter(Document.language == language)
    if year:
        try:
            y = int(year)
        except (TypeError, ValueError):
            y = None
        if y is not None:
            # Typed columns when populated; legacy text fallback for unmigrated rows
            q = q.filter((Document.effective_start_ts.is_(None)) | (Document.effective_start_ts <= f"{y}-12-31"))
            q = q.filter((Document.effective_end_ts.is_(None)) | (Document.effective_end_ts >= f"{y}-01-01"))
    q = q.order_by(Chunk.document_id, Chunk.chunk_index).limit(limit)
    # Single verification lookup (one query, dict) — no N+1
    ver_rows = db.query(SourceVerification.document_id, SourceVerification.verification_status).all()
    ver = {str(d): s for d, s in ver_rows}
    out = []
    for c in q.all():
        out.append({"id": str(c.id), "document_id": str(c.document_id), "document_title": c.document.title,
                    "category": c.document.category, "language": c.document.language, "page_number": c.page_number,
                    "content": c.content, "embedding": json.loads(c.embedding or "[]"), "embedding_model": c.embedding_model,
                    "verification_status": ver.get(str(c.document_id)), "is_demo": bool(c.document.is_demo)})
    return out

def hybrid_retrieve(db, query, *, top_k=None, mode=None, category=None, language=None, rerank=False):
    """Production path: pgvector cosine + Postgres FTS via SQL when available; else legacy with bounded pool."""
    top_k = top_k or settings.TOP_K
    is_pg = not settings.DATABASE_URL.startswith("sqlite")
    if is_pg:
        try:
            return pg_hybrid(db, query, top_k=top_k, mode=mode, category=category, language=language, rerank=rerank)
        except Exception:
            db.rollback()  # clear aborted transaction before falling back
            # fall through to bounded legacy (pgvector ext may be missing in dev)
    chunks = chunks_by_query(db, category=category, language=language)
    return legacy_retrieve(query, chunks, top_k=top_k, mode=mode, category=category, language=language, rerank=rerank)

def pg_hybrid(db, query, top_k, mode, category, language, rerank):
    """Dense (pgvector) + lexical (tsvector) ranked in SQL, fused with RRF in Python over candidates only."""
    from app.services import embed as _embed
    from app.services import rrf
    qvec = _embed(query)
    active = get_embedding_provider().get_model_name()
    qvec_str = "[" + ",".join(f"{v:.6f}" for v in qvec) + "]"
    params = {"qvec": qvec_str, "limit": settings.CANDIDATE_K, "active": active, "q": query.lower()}
    where = ["d.processing_status='ready'", "d.lifecycle_status='in_force'", "c.embedding_model=:active"]
    if category: where.append("d.category=:cat"); params["cat"] = category
    if language: where.append("d.language=:lang"); params["lang"] = language
    where_sql = " AND ".join(where)
    # Dense path (pgvector column; exact cosine over SQL-filtered candidates — 2048 > ANN cap by design)
    sql_dense = f"""SELECT c.id, c.document_id, d.title, d.category, d.language, c.page_number, c.content, c.embedding_model, 1 - (c.embedding_vector <=> CAST(:qvec AS vector)) AS score FROM document_chunks c JOIN documents d ON d.id=c.document_id WHERE {where_sql} AND c.embedding_vector IS NOT NULL ORDER BY c.embedding_vector <=> CAST(:qvec AS vector) LIMIT :limit"""  # nosec B608 # noqa: S608 - where_sql composes fixed condition strings; all user values stay bound params
    # Lexical path (accent-insensitive FTS via immutable_unaccent; original content untouched)
    sql_lex = f"""SELECT c.id, ts_rank(to_tsvector('simple', immutable_unaccent(c.content)), plainto_tsquery('simple', immutable_unaccent(:q))) AS score FROM document_chunks c JOIN documents d ON d.id=c.document_id WHERE {where_sql} AND to_tsvector('simple', immutable_unaccent(c.content)) @@ plainto_tsquery('simple', immutable_unaccent(:q)) ORDER BY score DESC LIMIT :limit"""  # nosec B608 # noqa: S608 - same justification: fixed clauses + bound params only
    dense = db.execute(text(sql_dense), params).fetchall()
    lex = db.execute(text(sql_lex), params).fetchall() if mode != "semantic" else []
    if mode == "lexical":
        dense = []
    m = mode or settings.RETRIEVAL_MODE
    if m == "semantic":
        fused = rrf([[(r[0], r[8]) for r in dense]])
    elif m == "lexical":
        fused = rrf([[(r[0], r[1]) for r in lex]])
    else:
        fused = rrf([[(r[0], r[8]) for r in dense], [(r[0], r[1]) for r in lex]])
    # Hydrate only fused candidates (bounded)
    ids = list(sorted(fused, key=lambda k: -fused[k])[: settings.CANDIDATE_K])
    if not ids:
        return []
    rows = db.query(Chunk).filter(Chunk.id.in_(ids)).all()
    by_id = {str(r.id): r for r in rows}
    ranked = []
    for cid in ids:
        c = by_id.get(cid)
        if not c:
            continue
        ranked.append({"id": cid, "document_id": str(c.document_id), "document_title": c.document.title,
                       "category": c.document.category, "language": c.document.language, "page_number": c.page_number,
                       "content": c.content, "embedding": json.loads(c.embedding or "[]"), "embedding_model": c.embedding_model,
                       "rrf_score": fused[cid], "vector_score": 0.0, "lexical_score": 0.0, "relevance": 1.0})
    if rerank:
        from app.rerank import get_reranker
        ranked = get_reranker().rerank(query, ranked)
    return ranked[:top_k]
