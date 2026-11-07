import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
os.environ["EMBEDDING_PROVIDER"]="hash"; os.environ["LLM_PROVIDER"]="none"
from fastapi.testclient import TestClient
from app.main import app
def auth(c,email,pw):
    r=c.post("/api/v1/auth/session",json={"email":email,"password":pw}); return {"Authorization":f"Bearer {r.json()['access_token']}"}
def test_gates():
    with TestClient(app) as c:
        uh=auth(c,"user@financeai.demo","User123!"); ah=auth(c,"admin@financeai.demo","Admin123!")
        assert c.get("/api/v1/admin/audit/integrity",headers=ah).json()["ok"]==True
        assert c.get("/api/v1/activity/me",headers=uh).status_code==200
        assert c.get("/api/v1/admin/activity",headers=uh).status_code==403
    print("PASS gates")
