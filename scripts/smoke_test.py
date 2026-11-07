"""Smoke test: labels actual mode used. Run from repo root: python scripts/smoke_test.py"""
import os,sys,json
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
os.environ.setdefault("DATABASE_URL","sqlite:///./financeai.db")
from fastapi.testclient import TestClient
from app.main import app
from app.embeddings import embedding_info
from app.core.config import settings
with TestClient(app) as c:
    mode={"embedding":embedding_info(),"llm_provider":settings.LLM_PROVIDER,"db":"sqlite"}
    print("MODE",json.dumps(mode,ensure_ascii=False))
    tok=c.post("/api/v1/auth/session",json={"email":"user@financeai.demo","password":"User123!"}).json()["access_token"]
    h={"Authorization":f"Bearer {tok}"}
    for q in ["Quelles sont les étapes de la dépense publique ?","ما هي مهام الخزينة العامة للمملكة؟","xyzzy unrelated question"]:
        r=c.post("/api/v1/chat/completions",json={"question":q},headers=h); d=r.json()
        print(q[:40], "abstained=",d["abstained"],"citations=",len(d["citations"]),"lang=",d["language"])
    print("diagnostics",c.get("/api/v1/system/diagnostics",headers=h).status_code)
