import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__),".."))
os.environ["DATABASE_URL"]="sqlite:///./test_financeai.db"
from fastapi.testclient import TestClient
from app.main import app
import pathlib
# db file created on import; do not unlink (Windows file lock)

def auth(c,email,pw):
    r=c.post("/api/v1/auth/session",json={"email":email,"password":pw}); assert r.status_code==200, r.text
    return {"Authorization":f"Bearer {r.json()['access_token']}"}

def test_health_and_auth_and_rbac():
    with TestClient(app) as c:
        assert c.get("/health").json()["status"]=="ok"
        assert c.get("/api/v1/documents").status_code==401
        uh=auth(c,"user@financeai.demo","User123!")
        ah=auth(c,"admin@financeai.demo","Admin123!")
        assert c.get("/api/v1/documents",headers=uh).status_code==200
        # USER cannot delete
        docs=c.get("/api/v1/documents",headers=ah).json(); did=docs[0]["id"]
        assert c.delete(f"/api/v1/documents/{did}",headers=uh).status_code==403

def test_grounded_chat_and_citation():
    with TestClient(app) as c:
        uh=auth(c,"user@financeai.demo","User123!")
        r=c.post("/api/v1/chat/completions",json={"question":"Quelles sont les principales étapes de l'exécution de la dépense publique ?"},headers=uh)
        assert r.status_code==200, r.text
        d=r.json(); assert d["abstained"]==False; assert len(d["citations"])>=1
        cit=d["citations"][0]; assert cit["page_number"]>=1 and cit["chunk_id"]
        page=c.get(f"/api/v1/documents/{cit['document_id']}/pages/{cit['page_number']}",headers=uh)
        assert page.status_code==200 and len(page.json()["content"])>0

def test_abstention():
    with TestClient(app) as c:
        uh=auth(c,"user@financeai.demo","User123!")
        r=c.post("/api/v1/chat/completions",json={"question":"xyzzy quantum particle hypothesis unrelated"},headers=uh)
        assert r.json()["abstained"]==True

def test_arabic():
    with TestClient(app) as c:
        uh=auth(c,"user@financeai.demo","User123!")
        r=c.post("/api/v1/chat/completions",json={"question":"ما هي مهام الخزينة العامة للمملكة؟"},headers=uh)
        assert r.json()["language"]=="ar"

def test_upload_and_eval():
    with TestClient(app) as c:
        ah=auth(c,"admin@financeai.demo","Admin123!")
        r=c.post("/api/v1/documents",files={"file":("sample.txt",b"Hello public finance test document about treasury operations.","text/plain")},headers=ah)
        assert r.status_code==200, r.text
        e=c.post("/api/v1/evaluation/run",json={"questions":[{"question":"treasury operations","expected_document_ids":[]}]},headers=ah)
        assert e.status_code==200 and "recall@5" in e.json()
