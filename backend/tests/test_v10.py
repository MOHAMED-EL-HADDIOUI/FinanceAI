import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
os.environ["EMBEDDING_PROVIDER"]="hash"; os.environ["LLM_PROVIDER"]="none"
from fastapi.testclient import TestClient
from app.main import app
def auth(c,email,pw):
    r=c.post("/api/v1/auth/session",json={"email":email,"password":pw}); return {"Authorization":f"Bearer {r.json()['access_token']}"}
def test_metrics():
    with TestClient(app) as c:
        ah=auth(c,"admin@financeai.demo","Admin123!"); m=c.get("/api/v1/system/metrics",headers=ah); assert m.status_code==200 and "outbox_pending" in m.json()
def test_retention_execute():
    from app.retention import retention_execute
    from app.main import SessionLocal
    with SessionLocal() as db: assert "deleted" in retention_execute(db,days=10000)
def test_backup_script():
    import pathlib
    import subprocess
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    script = repo_root / "scripts" / "backup_database.py"
    r = subprocess.run([sys.executable, str(script)], cwd=str(repo_root), capture_output=True, text=True)
    assert r.returncode == 0
