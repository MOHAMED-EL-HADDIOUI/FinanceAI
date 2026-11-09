import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
os.environ["EMBEDDING_PROVIDER"]="hash"; os.environ["LLM_PROVIDER"]="none"
from fastapi.testclient import TestClient
from app.main import app
def test_metrics_endpoint():
    with TestClient(app) as c:
        assert c.get("/metrics").status_code == 401
        r_auth = c.post("/api/v1/auth/session", json={"email": "admin@financeai.demo", "password": "Admin123!"})
        tok = r_auth.json()["access_token"]
        r = c.get("/metrics", headers={"Authorization": f"Bearer {tok}"})
        assert r.status_code == 200 and "financeai_" in r.text

def test_restore_dry_run():
    import pathlib
    import subprocess
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    script = repo_root / "scripts" / "test_isolated_restore.py"
    env = dict(os.environ, RESTORE_TEST_MODE="true", RESTORE_TEST_DATABASE_URL="sqlite:///restored_test.db")
    r = subprocess.run([sys.executable, str(script), "--dry-run"], cwd=str(repo_root), env=env, capture_output=True, text=True)
    assert r.returncode == 0
def test_no_high_cardinality_labels():
    from app.monitoring.prometheus import HTTP_REQ
    assert set(HTTP_REQ._labelnames)=={"method","route","status"}
