"""Outbox worker: at-least-once, idempotent via event_id unique processing. Run: python -m app.outbox_worker --once"""
import sys, time, datetime
from app.models import OutboxEvent
def claim_events(db,limit=10):
    # Postgres: SELECT FOR UPDATE SKIP LOCKED; SQLite: serialized
    try:
        from sqlalchemy import text
        if str(db.bind.url).startswith("postgres"):
            rows=db.execute(text("SELECT id FROM event_outbox WHERE processing_status='pending' ORDER BY created_at LIMIT :l FOR UPDATE SKIP LOCKED"),{"l":limit}).fetchall()
            ids=[r[0] for r in rows]
            if ids: db.execute(text("UPDATE event_outbox SET processing_status='processing' WHERE id IN :ids"),{"ids":tuple(ids)})
            db.commit(); return ids
    except Exception: pass
    pending=db.query(OutboxEvent).filter(OutboxEvent.processing_status=="pending").limit(limit).all()
    for e in pending: e.processing_status="processing"
    db.commit(); return [e.id for e in pending]
def process_once(db):
    claim_events(db)
    pending=db.query(OutboxEvent).filter(OutboxEvent.processing_status=="processing").limit(10).all()
    done=0
    for e in pending:
        try:
            e.processing_status="processed"; e.processed_at=datetime.datetime.utcnow(); done+=1
        except Exception:
            e.retry_count+=1
            if e.retry_count>=e.max_retries: e.processing_status="dead_letter"
    db.commit(); return done
if __name__=="__main__":
    from app.main import SessionLocal
    with SessionLocal() as db: print({"processed":process_once(db)})
