import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
os.environ["EMBEDDING_PROVIDER"]="hash"; os.environ["LLM_PROVIDER"]="none"
from fastapi.testclient import TestClient
from app.main import app
def auth(c,email,pw):
    r=c.post("/api/v1/auth/session",json={"email":email,"password":pw}); assert r.status_code==200,r.text; return {"Authorization":f"Bearer {r.json()['access_token']}"}
def test_reviewer_rbac():
    with TestClient(app) as c:
        rh=auth(c,"reviewer@financeai.demo","Reviewer123!"); ah=auth(c,"admin@financeai.demo","Admin123!"); uh=auth(c,"user@financeai.demo","User123!")
        assert c.get("/api/v1/admin/governance/dashboard",headers=rh).status_code==403
        assert c.get("/api/v1/admin/governance/dashboard",headers=uh).status_code==403
        assert c.get("/api/v1/admin/governance/dashboard",headers=ah).status_code==200
def test_assign_and_verify():
    with TestClient(app) as c:
        ah=auth(c,"admin@financeai.demo","Admin123!"); rh=auth(c,"reviewer@financeai.demo","Reviewer123!")
        r=c.post("/api/v1/documents",files={"file":("v7.txt",b"V7 review test treasury document content here.","text/plain")},headers=ah); assert r.status_code==200,r.text
        did=r.json()["id"]
        a=c.post(f"/api/v1/documents/{did}/assign-reviewer",json={"reviewer_email":"reviewer@financeai.demo"},headers=ah); assert a.status_code==200,a.text
        v=c.post(f"/api/v1/documents/{did}/verify-source",json={"status":"VERIFIED","classification":"SYNTHETIC_DEMONSTRATION","notes":"demo"},headers=rh); assert v.status_code==200,v.text
        # USER cannot verify
        uh=auth(c,"user@financeai.demo","User123!"); assert c.post(f"/api/v1/documents/{did}/verify-source",json={"status":"VERIFIED"},headers=uh).status_code==403
