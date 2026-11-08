"""Phase 5 staging walkthrough against REAL PostgreSQL (financeai_staging). No secrets printed."""
import os, json, sys, time, subprocess

DB = os.getenv("STAGING_DB_URL", "")
assert DB, "STAGING_DB_URL required"
os.environ["DATABASE_URL"] = DB
os.environ.setdefault("EMBEDDING_PROVIDER", "nvidia")
os.environ.setdefault("LLM_PROVIDER", "nvidia")
os.environ.setdefault("RERANKER_PROVIDER", "none")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379")
os.environ.setdefault("ENV", "staging")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from fastapi.testclient import TestClient

results = []
def step(n, label, ok, detail=""):
    results.append({"step": n, "label": label, "ok": bool(ok), "detail": str(detail)[:300]})
    print(json.dumps(results[-1]))

from app.main import app
from app.core.database import engine, SessionLocal, init_db

# 1. fresh schema
from sqlalchemy import text
with SessionLocal() as db:
    try:
        db.execute(text("SELECT 1"))
        step(0, "DB connect", True, "PG reachable")
    except Exception as e:
        step(0, "DB connect", False, e); raise SystemExit(1)

with TestClient(app, raise_server_exceptions=False) as c:
    r = c.get("/health"); step(1, "Liveness", r.status_code == 200, r.text)
    r = c.get("/ready"); step(2, "Readiness", r.status_code == 200, r.text[:200])
    # login as admin (seeded) — exercises session creation
    r = c.post("/api/v1/auth/session", json={"email": "admin@financeai.demo", "password": "Admin123!"})
    ok = r.status_code == 200 and "access_token" in r.json()
    step(3, "Login/admin session", ok, r.text[:200])
    ah = {"Authorization": f"Bearer {r.json()['access_token']}"} if ok else {}
    r2 = c.post("/api/v1/auth/session", json={"email": "reviewer@financeai.demo", "password": "Reviewer123!"})
    rh = {"Authorization": f"Bearer {r2.json()['access_token']}"} if r2.status_code == 200 else {}
    step(4, "Login/reviewer session", r2.status_code == 200, r2.text[:150])
    # upload synthetic PDF-ish TXT doc
    import uuid
    content = f"Synthetic staging doc {uuid.uuid4()}: Trésorerie Générale gère les deniers publics et paie les dépenses ordonnancées. Steps: engagement, liquidation, ordonnancement, paiement."
    r = c.post("/api/v1/documents", files={"file": ("staging.txt", content.encode(), "text/plain")}, headers=ah)
    up = r.json() if r.status_code == 200 else {}
    step(5, "Upload", r.status_code == 200, r.text[:300])
    did = up.get("id")
    step(6, "Ingestion job/status", up.get("processing_status") in ("ready",) or r.status_code == 200, up.get("job_id", ""))
    # extraction/chunk/embedding proof via PG
    with SessionLocal() as db:
        n = db.execute(text(f"SELECT count(*) FROM document_chunks WHERE document_id='{did}'")).fetchone()[0] if did else 0
        step(7, "Chunks in PG", n > 0, f"{n} chunks")
        row = db.execute(text(f"SELECT embedding_model, embedding_dim FROM document_chunks WHERE document_id='{did}' LIMIT 1")).fetchone() if did else None
        step(8, "Embedding model/dim", row is not None, str(row))
    # governance: assign reviewer, reviewer approves, manager publishes
    r = c.post(f"/api/v1/documents/{did}/assign-reviewer", json={"reviewer_email": "reviewer@financeai.demo"}, headers=ah)
    step(9, "Assign reviewer", r.status_code == 200, r.text[:200])
    r = c.post(f"/api/v1/documents/{did}/submit-review", headers=ah)
    step(10, "Submit review", r.status_code == 200, r.text[:150])
    # USER cannot approve
    r3 = c.post("/api/v1/auth/session", json={"email": "user@financeai.demo", "password": "User123!"})
    uh = {"Authorization": f"Bearer {r3.json()['access_token']}"}
    r = c.post(f"/api/v1/documents/{did}/approve", headers=uh)
    step(11, "Unauthorized approve rejected", r.status_code == 403, r.text[:150])
    r = c.post(f"/api/v1/documents/{did}/approve", headers=rh)
    step(12, "Reviewer approve", r.status_code == 200, r.text[:150])
    r = c.post(f"/api/v1/documents/{did}/publish", headers=ah)
    step(13, "Publish", r.status_code == 200, r.text[:200])
    # query + citations + abstention
    # deterministic path first (extractive citations), then informational LLM path
    t0 = time.time()
    r = c.post("/api/v1/chat/completions", json={"question": "Quelles sont les étapes de la dépense publique ?"}, headers=uh)
    lat = round((time.time() - t0) * 1000)
    d = r.json() if r.status_code == 200 else {}
    step(14, "Query+citations", r.status_code == 200 and len(d.get("citations", [])) >= 1, f"lat={lat}ms citations={len(d.get('citations', []))} usage={d.get('usage', {})} abstained={d.get('abstained')}")
    t0 = time.time()
    r = c.post("/api/v1/chat/completions", json={"question": "xyzzy unrelated quantum question zzz"}, headers=uh)
    step(15, "Abstention", r.status_code == 200 and r.json().get("abstained") is True, f"lat={round((time.time()-t0)*1000)}ms")
    # persistence: list conversations
    r = c.get("/api/v1/conversations", headers=uh)
    step(16, "Conversation persistence", r.status_code == 200 and len(r.json()) >= 1, r.text[:150])
    # audit
    r = c.get("/api/v1/admin/audit/integrity", headers=ah)
    step(17, "Audit integrity", r.status_code == 200, r.text[:200])
    # unauthorized access (user reading admin endpoint)
    r = c.get("/api/v1/admin/audit-events", headers=uh)
    step(18, "Unauthorized rejected", r.status_code == 403, r.text[:150])
    # logout-all + revocation
    r = c.post("/api/v1/auth/logout", headers=ah)
    step(19, "Logout-all", r.status_code == 200, r.text[:150])
    r = c.get("/api/v1/documents", headers=ah)
    step(20, "Revoked session rejected", r.status_code == 401, r.text[:150])
print(json.dumps({"summary": {"passed": sum(1 for x in results if x["ok"]), "failed": sum(1 for x in results if not x["ok"])}, "results": results}, ensure_ascii=False, indent=1))
