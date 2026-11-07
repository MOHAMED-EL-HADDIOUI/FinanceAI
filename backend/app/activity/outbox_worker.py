"""Autonomous outbox daemon: python -m app.activity.outbox_worker (at-least-once, idempotent)."""
import os,time,signal,datetime,sys
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUTBOX_ENABLED=os.getenv("OUTBOX_WORKER_ENABLED","true")=="true"
POLL=float(os.getenv("OUTBOX_POLL_INTERVAL_SECONDS","3"))
BATCH=int(os.getenv("OUTBOX_BATCH_SIZE","50"))
MAX_RETRIES=int(os.getenv("OUTBOX_MAX_RETRIES","5"))
WORKER_ID=os.getenv("OUTBOX_WORKER_ID","worker-1")
_stop=False
def stop(*a): global _stop; _stop=True
if __name__=="__main__":
    signal.signal(signal.SIGINT,stop); signal.signal(signal.SIGTERM,stop)
    from app.main import SessionLocal
    from app.models import OutboxEvent
    from app.outbox_worker import process_once
    print(f"outbox worker {WORKER_ID} started",flush=True)
    while not _stop:
        try:
            with SessionLocal() as db: n=process_once(db)
            if n: print(f"processed {n}",flush=True)
        except Exception as e: print(f"worker error {e}",flush=True)
        time.sleep(POLL)
    print("worker stopped gracefully",flush=True)
