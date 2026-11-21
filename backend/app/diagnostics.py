"""V4 deep diagnostics: separates TCP vs API vs model-loaded vs inference-verified. Run: python -m app.diagnostics"""
import json
import socket
import sys

from app.core.config import settings


def _tcp(h,p,t=1.5):
    try:
        with socket.create_connection((h,p),timeout=t): return True
    except Exception: return False
def run_diagnostics():
    out={"environment":{"python":sys.version.split()[0],"mode":"DEMO/SQLite" if settings.DATABASE_URL.startswith("sqlite") else "INTEGRATION/Postgres","embedding_provider":settings.EMBEDDING_PROVIDER,"llm_provider":settings.LLM_PROVIDER}}
    # Ollama layered
    oll={"tcp":_tcp("localhost",11434),"api":False,"model_present":False,"generation_verified":False}
    if oll["tcp"]:
        try:
            import httpx; r=httpx.get("http://localhost:11434/api/tags",timeout=3); oll["api"]=r.status_code==200
            if oll["api"]: oll["model_present"]=any(settings.LLM_MODEL in m.get("name","") for m in r.json().get("models",[])) if settings.LLM_MODEL else True
        except Exception: pass
    out["ollama"]={**oll,"status":"READY" if oll["generation_verified"] else ("DEGRADED" if oll["api"] else "UNAVAILABLE"),"note":"generation_verified only true after real inference in this run; not claimed from TCP"}
    # Embeddings layered
    emb={"configured":settings.EMBEDDING_PROVIDER,"weights_present":None,"model_loaded":False,"inference_verified":False,"dimension":None}
    try:
        from app.embeddings import get_embedding_provider
        p=get_embedding_provider(); emb["model_loaded"]=True; v=p.embed_text("Trésorerie dépense publique"); emb["dimension"]=len(v); emb["inference_verified"]=len(v)>0
        info=p.get_provider_info(); emb["model"]=info.get("model")
    except Exception as e: emb["error"]=str(e)[:200]
    emb["status"]="READY" if emb["inference_verified"] else "ERROR"
    out["embeddings"]=emb
    # DB
    try:
        from sqlalchemy import text

        from app.core.database import engine
        with engine.connect() as c: c.execute(text("SELECT 1"))
        db={"sqlite":settings.DATABASE_URL.startswith("sqlite"),"postgres":not settings.DATABASE_URL.startswith("sqlite"),"pgvector":"NOT_VERIFIED"}
    except Exception as e: db={"error":str(e)[:200]}
    db["status"]="READY" if "error" not in db else "ERROR"
    out["database"]=db
    # Redis layered
    red={"tcp":_tcp("localhost",6379),"ping":False,"read_write":False}
    if red["tcp"]:
        try:
            import redis; r=redis.Redis(socket_connect_timeout=2); red["ping"]=bool(r.ping()); r.set("financeai:diag","ok",ex=5); red["read_write"]=r.get("financeai:diag")==b"ok"
        except Exception as e: red["error"]=str(e)[:150]
    red["status"]="READY" if red["ping"] and red["read_write"] else ("NOT_CONFIGURED" if not red["tcp"] else "DEGRADED")
    out["redis"]=red
    out["keycloak"]={"discovery":False,"status":"NOT_CONFIGURED","note":"local JWT dev mode; set KEYCLOAK_ISSUER to activate"}
    if settings.KEYCLOAK_ISSUER:
        try:
            import httpx; out["keycloak"]["discovery"]=httpx.get(settings.KEYCLOAK_ISSUER+"/.well-known/openid-configuration",timeout=3).status_code==200; out["keycloak"]["status"]="READY" if out["keycloak"]["discovery"] else "UNAVAILABLE"
        except Exception: out["keycloak"]["status"]="UNAVAILABLE"
    out["worker"]={"status":"NOT_CONFIGURED","note":"sync ingestion in demo mode"}
    out["llm"]={"configured":settings.LLM_PROVIDER,"status":"NOT_CONFIGURED" if settings.LLM_PROVIDER in ("none","") else "DEGRADED","note":"structured generation not verified in diagnostics run (see V3 report)"}
    # NVIDIA layered (never READY from env alone)
    nv={"api_key_configured":bool(settings.NVIDIA_API_KEY),"chat":None,"embedding":None,"rerank":None}
    if not settings.NVIDIA_API_KEY:
        nv["chat"]=nv["embedding"]=nv["rerank"]={"status":"NOT_CONFIGURED"}
    else:
        try:
            from app.providers.nvidia_llm import NvidiaLLMProvider; h=NvidiaLLMProvider().health_check(); nv["chat"]={"status":"READY" if h.get("ok") else "UNAVAILABLE","health":h}
        except Exception as e: nv["chat"]={"status":"ERROR","error":str(e)[:150]}
        try:
            from app.providers.nvidia_embeddings import NvidiaEmbeddingProvider; v=NvidiaEmbeddingProvider().embed_query("ping"); nv["embedding"]={"status":"READY","dimension":len(v)}
        except Exception as e: nv["embedding"]={"status":"UNAVAILABLE","error":str(e)[:150]}
        nv["rerank"]={"status":"NOT_VERIFIED"}
    out["nvidia"]=nv
    try:
        from app.core.resilience import check_circuit_health
        out["circuits"] = check_circuit_health()
    except Exception:
        out["circuits"] = {}
    try:
        from app.core.cache import get_cache_stats
        out["cache"] = get_cache_stats()
    except Exception:
        out["cache"] = {}
    return out
if __name__=="__main__": print(json.dumps(run_diagnostics(),indent=2,ensure_ascii=False))
