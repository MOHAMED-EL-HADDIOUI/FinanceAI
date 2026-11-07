import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
os.environ["EMBEDDING_PROVIDER"]="hash"; os.environ["LLM_PROVIDER"]="none"
from fastapi.testclient import TestClient
from app.main import app
def auth(c,email,pw):
    r=c.post("/api/v1/auth/session",json={"email":email,"password":pw}); return {"Authorization":f"Bearer {r.json()['access_token']}"}
def test_activity_persisted():
    with TestClient(app) as c:
        uh=auth(c,"user@financeai.demo","User123!")
        c.post("/api/v1/chat/completions",json={"question":"dépense test"},headers=uh)
        acts=c.get("/api/v1/activity/me",headers=uh).json(); assert len(acts)>=2
def test_audit_integrity():
    with TestClient(app) as c:
        ah=auth(c,"admin@financeai.demo","Admin123!")
        i=c.get("/api/v1/admin/audit/integrity",headers=ah).json(); assert i["ok"]==True
def test_cross_user_isolation():
    with TestClient(app) as c:
        ah=auth(c,"admin@financeai.demo","Admin123!"); uh=auth(c,"user@financeai.demo","User123!")
        assert c.get("/api/v1/admin/activity",headers=uh).status_code==403
        assert c.get("/api/v1/admin/audit/integrity",headers=uh).status_code==403
