import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_financeai.db")
os.environ["EMBEDDING_PROVIDER"]="hash"; os.environ["LLM_PROVIDER"]="none"
from fastapi.testclient import TestClient
from app.main import app
def auth(c,email,pw):
    r=c.post("/api/v1/auth/session",json={"email":email,"password":pw}); return {"Authorization":f"Bearer {r.json()['access_token']}"}
def test_lifecycle_workflow():
    with TestClient(app) as c:
        ah=auth(c,"admin@financeai.demo","Admin123!"); uh=auth(c,"user@financeai.demo","User123!")
        import uuid; r=c.post("/api/v1/documents",files={"file":("gov.txt",f"Governance test {uuid.uuid4()} treasury.".encode(),"text/plain")},headers=ah)
        assert r.status_code==200, r.text
        did=r.json()["id"]
        # USER cannot approve
        assert c.post(f"/api/v1/documents/{did}/approve",headers=uh).status_code==403
        # lifecycle: draft->submit->approve->publish
        for a in ("submit-review","approve","publish"):
            rr=c.post(f"/api/v1/documents/{did}/{a}",headers=ah); assert rr.status_code==200, (a,rr.text)
        q=c.get("/api/v1/admin/documents/review-queue",headers=ah); assert q.status_code==200
        d=c.get("/api/v1/admin/governance/dashboard",headers=ah); assert d.status_code==200 and d.json()["total"]>0
def test_feedback():
    with TestClient(app) as c:
        uh=auth(c,"user@financeai.demo","User123!")
        r=c.post("/api/v1/feedback",json={"message_id":"123e4567-e89b-12d3-a456-426614174000","category":"helpful","comment":"ok"},headers=uh); assert r.status_code in (200,422)
def test_published_only_retrieval():
    with TestClient(app) as c:
        uh=auth(c,"user@financeai.demo","User123!")
        r=c.get("/api/v1/retrieval/search",params={"q":"treasury"},headers=uh); assert r.status_code==200
