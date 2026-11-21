import hmac
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import bearer, current_user, require_role, tenant_of
from app.embeddings import embedding_info, get_embedding_provider
from app.llm import get_llm_provider
from app.models import Document
from app.servicelayer.retrieval_service import chunks_by_query, hybrid_retrieve
from app.services import evaluate

router = APIRouter()

class EvalRunReq(BaseModel): questions: list
class PageViewReq(BaseModel): route: str = ""

@router.get("/metrics")
def metrics_prometheus(
    request: Request,
    cred=Depends(bearer),
    db: Session = Depends(get_db),
):
    from app.monitoring.prometheus import exposition

    scrape_tok = settings.METRICS_SCRAPE_TOKEN
    if scrape_tok and cred and cred.credentials:
        try:
            if hmac.compare_digest(cred.credentials.encode("utf-8"), scrape_tok.encode("utf-8")):
                return PlainTextResponse(exposition(db), media_type="text/plain")
        except Exception:
            pass

    u = current_user(request, cred, db)
    if u.role != "ADMIN":
        raise HTTPException(403, "Forbidden")
    return PlainTextResponse(exposition(db), media_type="text/plain")

@router.get("/health")
def health():
    return {"status": "ok", "env": settings.ENV}

@router.get("/ready")
def ready(db: Session = Depends(get_db)):
    from app.monitoring.prometheus import DB_UP

    try:
        db.execute(text("SELECT 1"))
        docs = db.query(Document).count()
        dbok = True
    except Exception:
        db.rollback()
        docs = 0
        dbok = False
    DB_UP.set(1 if dbok else 0)
    return {"status": "ready" if dbok else "degraded", "db": dbok, "documents": docs}

@router.get("/api/v1/retrieval/search")
def search(q: str, db: Session = Depends(get_db), u=Depends(current_user), mode: str | None = None, category: str | None = None, language: str | None = None, rerank: bool = False):
    return hybrid_retrieve(db, q, mode=mode, category=category, language=language, rerank=rerank, tenant_id=tenant_of(u))

@router.get("/api/v1/system/diagnostics/nvidia")
def diagnostics_nvidia(u=Depends(require_role("ADMIN"))):
    from app.diagnostics import run_diagnostics
    return run_diagnostics().get("nvidia", {})

@router.get("/api/v1/system/diagnostics")
def diagnostics(u=Depends(require_role("ADMIN"))):
    from app.diagnostics import run_diagnostics
    return run_diagnostics()


@router.get("/api/suggestions")
def get_suggestions_endpoint(
    language: str = "fr",
    limit: int = 5,
    db: Session = Depends(get_db),
    user = Depends(current_user)
):
    """Get suggested questions for the user (cached per-user with 60s TTL)."""
    from app.core.cache import cache_get_or_set
    from app.features.suggestions import get_suggestions as get_suggestions_func

    raw_uid = getattr(user, "id", None) if user else None
    tid = tenant_of(user) if user else "default"
    uid = str(raw_uid) if raw_uid is not None else "anon"
    scoped_uid: str | None = str(raw_uid) if raw_uid is not None else None
    suggestions = cache_get_or_set(
        "suggestions",
        f"t:{tid}:{language}:{limit}",
        lambda: get_suggestions_func(db=db, language=language, limit=limit, user_id=scoped_uid, tenant_id=tid),
        ttl_seconds=60,
        user_id=uid,
    )
    return {"suggestions": suggestions, "language": language}

@router.get("/api/v1/admin/embeddings/info")
def emb_info_v3(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    info = embedding_info(); info["loaded"] = True; info["inference"] = "hash deterministic" if info.get("provider") == "hash" else "sentence-transformers"
    return info

@router.get("/api/v1/admin/embedding-info")
def emb_info(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    return embedding_info()

@router.get("/api/v1/admin/llm-info")
def llm_info(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    try: p = get_llm_provider(); return {**p.get_model_info(), "health": p.health_check()}
    except Exception as e: return {"error": str(e)[:200]}

@router.post("/api/v1/admin/reindex")
def reindex(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    from app.models import AuditLog, Chunk

    tid = tenant_of(u)
    prov = get_embedding_provider()
    is_pg = not settings.DATABASE_URL.startswith("sqlite")
    expected_dim = int(settings.EMBED_DIM) if (is_pg or settings.ENV == "production") else 0
    n = 0
    for c in db.query(Chunk).filter(Chunk.tenant_id == tid).all():
        vec = prov.embed_text(c.content)
        dim = len(vec)
        if not vec or (expected_dim and dim != expected_dim):
            raise HTTPException(500, f"Embedding dimension mismatch during reindex: {dim} vs {expected_dim}")
        c.embedding = json.dumps(vec)
        c.embedding_model = prov.get_model_name()
        c.embedding_dim = dim
        if is_pg and dim == 2048:
            vec_str = "[" + ",".join(f"{float(v):.6f}" for v in vec) + "]"
            db.execute(
                text("UPDATE document_chunks SET embedding_vector = CAST(:vec AS vector) WHERE id = :id"),
                {"vec": vec_str, "id": str(c.id)},
            )
        n += 1
    db.add(AuditLog(user_id=str(u.id), tenant_id=tid, action="reindex", detail=prov.get_model_name()))
    db.commit()
    return {"reindexed": n, "model": prov.get_model_name()}

@router.get("/api/v1/evaluation/dataset")
def eval_dataset(u=Depends(current_user)):
    from app.evaluation.dataset import DATASET_VERSION, QUESTIONS
    return {"version": DATASET_VERSION, "questions": QUESTIONS}

@router.post("/api/v1/evaluation/benchmark")
def eval_benchmark(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    from app.evaluation.dataset import QUESTIONS
    from app.evaluation.metrics import run_retrieval_eval
    chunks = chunks_by_query(db, tenant_id=tenant_of(u))
    out = {}
    for mode in ("semantic", "lexical", "hybrid"):
        out[mode] = run_retrieval_eval(QUESTIONS, lambda q, top_k=10, m=mode: __import__("app.services", fromlist=["retrieve"]).retrieve(q, chunks, top_k=top_k, mode=m))
    try:
        out["hybrid+rerank"] = run_retrieval_eval(QUESTIONS, lambda q, top_k=10: __import__("app.services", fromlist=["retrieve"]).retrieve(q, chunks, top_k=top_k, mode="hybrid", rerank=True))
    except Exception as e:
        out["hybrid+rerank"] = {"error": str(e)[:200]}
    return {"embedding": embedding_info(), "configs": out}

@router.post("/api/v1/evaluation/run")
def eval_run(body: EvalRunReq, db: Session = Depends(get_db), u=Depends(current_user)):
    chunks = chunks_by_query(db, tenant_id=tenant_of(u))
    return evaluate(body.questions, lambda q: __import__("app.services", fromlist=["retrieve"]).retrieve(q, chunks))

@router.get("/api/v1/activity/me")
def my_activity(db: Session = Depends(get_db), u=Depends(current_user)):
    from app.models import ActivityEvent
    return [{"event_type": e.event_type, "action": e.action, "outcome": e.outcome, "occurred_at": str(e.occurred_at)} for e in db.query(ActivityEvent).filter(ActivityEvent.actor_user_id == str(u.id)).order_by(ActivityEvent.occurred_at.desc()).limit(100).all()]

@router.get("/api/v1/sessions/me")
def my_sessions(db: Session = Depends(get_db), u=Depends(current_user)):
    from app.models import UserSession
    return [{"id": s.id, "status": s.status} for s in db.query(UserSession).filter(UserSession.user_id == str(u.id)).all()]

@router.post("/api/v1/activity/page-view")
def page_view(body: PageViewReq, db: Session = Depends(get_db), u=Depends(current_user)):
    from app.activity_service import record_activity
    record_activity(db, u.id, u.role, "navigation.page_view", "NAVIGATION", "PAGE_VIEW", meta={"route": body.route}, tenant_id=tenant_of(u)); db.commit()
    return {"recorded": True}

