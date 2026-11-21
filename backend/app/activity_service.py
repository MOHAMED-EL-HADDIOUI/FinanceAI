import hashlib
import json

from sqlalchemy import text

from app.models import ActivityEvent, AuditEvent


def _hash(prev,data): return hashlib.sha256((prev+json.dumps(data,sort_keys=True,default=str)).encode()).hexdigest()
def record_activity(db,user_id,role,event_type,category,action,resource_type="",resource_id="",outcome="SUCCESS",meta=None,tenant_id: str = "default"):
    e=ActivityEvent(event_type=event_type,event_category=category,action=action,actor_user_id=str(user_id),actor_role=role,tenant_id=tenant_id or "default",resource_type=resource_type,resource_id=str(resource_id),outcome=outcome,meta=json.dumps(meta or {}))
    db.add(e); return e
def record_audit(db,user_id,role,action,resource_type="",resource_id="",outcome="SUCCESS",tenant_id: str = "default"):
    # advisory lock prevents fork (Postgres only); seq = max+1
    try: db.execute(text("SELECT pg_advisory_xact_lock(42)"))
    except Exception: pass
    prev=db.query(AuditEvent).order_by(AuditEvent.sequence_number.desc()).first()
    seq=(prev.sequence_number+1) if prev else 1; prev_hash=prev.event_hash if prev else None
    import datetime as _dt
    data={"seq":seq,"actor":str(user_id),"action":action,"resource":str(resource_id),"outcome":outcome,"prev":prev_hash,"ts":_dt.datetime.utcnow().isoformat()}
    h=_hash(prev_hash or "",data)
    e=AuditEvent(sequence_number=seq,actor_user_id=str(user_id),actor_role=role,tenant_id=tenant_id or "default",action=action,resource_type=resource_type,resource_id=str(resource_id),outcome=outcome,previous_hash=prev_hash,event_hash=h)
    db.add(e); return e
def verify_chain(db):
    prev=None; seq=1
    for e in db.query(AuditEvent).order_by(AuditEvent.sequence_number).all():
        if e.sequence_number!=seq: return {"ok":False,"reason":f"break at {seq}"}
        if prev is None and e.previous_hash not in (None,""): return {"ok":False,"reason":"genesis hash"}
        if prev is not None and e.previous_hash!=prev: return {"ok":False,"reason":f"link break at {seq}"}
        prev=e.event_hash; seq+=1
    return {"ok":True,"events":seq-1}
