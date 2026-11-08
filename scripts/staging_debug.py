import os, json, sys
os.environ["DATABASE_URL"] = "postgresql+psycopg2://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_staging"
os.environ.setdefault("EMBEDDING_PROVIDER", "nvidia")
os.environ.setdefault("LLM_PROVIDER", "nvidia")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from fastapi.testclient import TestClient
from app.main import app
with TestClient(app, raise_server_exceptions=False) as c:
    r = c.post("/api/v1/auth/session", json={"email": "user@financeai.demo", "password": "User123!"})
    print("login", r.status_code)
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    r = c.post("/api/v1/chat/completions", json={"question": "Quelles sont les étapes de la dépense publique ?"}, headers=h)
    print("chat", r.status_code)
    print(json.dumps(r.json(), ensure_ascii=False)[:1200])
    r = c.get("/api/v1/retrieval/search", params={"q": "dépense publique"}, headers=h)
    print("search", r.status_code, str(r.json())[:400])
