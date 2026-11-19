import json

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import current_user, require_role
from app.embeddings import embedding_info, get_embedding_provider
from app.llm import get_llm_provider
from app.models import Document
from app.servicelayer.retrieval_service import chunks_by_query, hybrid_retrieve
from app.services import evaluate

router = APIRouter()

class EvalRunReq(BaseModel): questions: list
class PageViewReq(BaseModel): route: str = ""

@router.get("/metrics")
def metrics_prometheus(db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    from app.monitoring.prometheus import exposition
    return PlainTextResponse(exposition(db), media_type="text/plain")

@router.get("/health")
def health():
    return {"status": "ok", "env": settings.ENV}

@router.get("/ready")
def ready(db: Session = Depends(get_db)):
    try: db.execute(text("SELECT 1")); dbok = True
    except Exception: dbok = False
    return {"status": "ready" if dbok else "degraded", "db": dbok, "documents": db.query(Document).count()}

@router.get("/api/v1/retrieval/search")
def search(q: str, db: Session = Depends(get_db), u=Depends(current_user), mode: str | None = None, category: str | None = None, language: str | None = None, rerank: bool = False):
    return hybrid_retrieve(db, q, mode=mode, category=category, language=language, rerank=rerank)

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
    """Get suggested questions for the user."""
    from app.features.suggestions import get_suggestions as get_suggestions_func
    
    suggestions = get_suggestions_func(
        db=db,
        language=language,
        limit=limit,
        user_id=str(user.id) if user else None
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
    prov = get_embedding_provider(); n = 0
    for c in db.query(__import__("app.models", fromlist=["Chunk"]).Chunk).all(): c.embedding = json.dumps(prov.embed_text(c.content)); c.embedding_model = prov.get_model_name(); c.embedding_dim = prov.get_embedding_dimension(); n += 1
    from app.models import AuditLog
    db.add(AuditLog(user_id=str(u.id), action="reindex", detail=prov.get_model_name())); db.commit()
    return {"reindexed": n, "model": prov.get_model_name()}

@router.get("/api/v1/evaluation/dataset")
def eval_dataset(u=Depends(current_user)):
    from app.evaluation.dataset import DATASET_VERSION, QUESTIONS
    return {"version": DATASET_VERSION, "questions": QUESTIONS}

@router.post("/api/v1/evaluation/benchmark")
def eval_benchmark(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    from app.evaluation.dataset import QUESTIONS
    from app.evaluation.metrics import run_retrieval_eval
    chunks = chunks_by_query(db)
    out = {}
    for mode in ("semantic", "lexical", "hybrid"):
        out[mode] = run_retrieval_eval(QUESTIONS, lambda q, top_k=10, m=mode: __import__("app.services", fromlist=["retrieve"]).retrieve(q, chunks, top_k=top_k, mode=m))
    out["hybrid+rerank"] = run_retrieval_eval(QUESTIONS, lambda q, top_k=10: __import__("app.services", fromlist=["retrieve"]).retrieve(q, chunks, top_k=top_k, mode="hybrid", rerank=True))
    return {"embedding": embedding_info(), "configs": out}

@router.post("/api/v1/evaluation/run")
def eval_run(body: EvalRunReq, db: Session = Depends(get_db), u=Depends(current_user)):
    chunks = chunks_by_query(db)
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
    record_activity(db, u.id, u.role, "navigation.page_view", "NAVIGATION", "PAGE_VIEW", meta={"route": body.route}); db.commit()
    return {"recorded": True}

