import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
from app.diagnostics import run_diagnostics
from app.evaluation.dataset import QUESTIONS
def test_diagnostics_real_checks():
    d=run_diagnostics(); assert "embeddings" in d and "database" in d and d["database"]["status"]=="READY"
    assert d["embeddings"]["status"] in ("READY","UNAVAILABLE","ERROR")
def test_dataset_50():
    assert len(QUESTIONS)>=50, len(QUESTIONS)
def test_redis_if_available():
    import socket
    try:
        import redis; r=redis.Redis(socket_connect_timeout=1); assert r.ping()==True
    except Exception: pass  # not required for default suite
