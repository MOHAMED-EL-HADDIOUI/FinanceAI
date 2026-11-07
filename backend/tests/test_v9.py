import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
os.environ["EMBEDDING_PROVIDER"]="hash"; os.environ["LLM_PROVIDER"]="none"
from fastapi.testclient import TestClient
from app.main import app
def auth(c,email,pw):
    r=c.post("/api/v1/auth/session",json={"email":email,"password":pw}); return {"Authorization":f"Bearer {r.json()['access_token']}"}
def test_document_activity():
    with TestClient(app) as c:
        ah=auth(c,"admin@financeai.demo","Admin123!")
        r=c.post("/api/v1/documents",files={"file":("v9.txt",b"V9 activity test treasury document.","text/plain")},headers=ah); assert r.status_code==200,r.text
        did=r.json()["id"]
        p=c.get(f"/api/v1/documents/{did}/pages/1",headers=ah); assert p.status_code==200
        acts=c.get("/api/v1/admin/activity",headers=ah).json(); types=[a["event_type"] for a in acts]; assert "document.uploaded" in types and "document.opened" in types
def test_outbox_worker():
    from app.main import SessionLocal
    from app.models import OutboxEvent
    from app.outbox_worker import process_once
    with SessionLocal() as db:
        db.add(OutboxEvent(event_id="test-1",event_type="test")); db.commit()
        assert process_once(db)>=1
def test_retention_dry_run():
    from app.main import SessionLocal
    from app.retention import retention_dry_run
    with SessionLocal() as db: assert "eligible" in retention_dry_run(db)
def test_page_view():
    with TestClient(app) as c:
        uh=auth(c,"user@financeai.demo","User123!")
        r=c.post("/api/v1/activity/page-view",json={"route":"/admin/activity"},headers=uh); assert r.status_code==200
