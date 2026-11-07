import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
os.environ["EMBEDDING_PROVIDER"]="hash"; os.environ["LLM_PROVIDER"]="none"
from fastapi.testclient import TestClient
from app.main import app
def test_metrics_endpoint():
    with TestClient(app) as c:
        r=c.get("/metrics"); assert r.status_code==200 and "financeai_" in r.text
def test_restore_dry_run():
    import subprocess; env=dict(os.environ,RESTORE_TEST_MODE="true",RESTORE_TEST_DATABASE_URL="sqlite:///restored_test.db")
    r=subprocess.run([sys.executable,"scripts/test_isolated_restore.py","--dry-run"],cwd="..",env=env,capture_output=True,text=True); assert r.returncode==0
def test_no_high_cardinality_labels():
    from app.monitoring.prometheus import HTTP_REQ
    assert set(HTTP_REQ._labelnames)=={"method","route","status"}
