from prometheus_client import Counter, Histogram, Gauge
HTTP_REQ=Counter("financeai_http_requests_total","requests",["method","route","status"])
HTTP_DUR=Histogram("financeai_http_request_duration_seconds","duration",["method","route"])
OUTBOX_PENDING=Gauge("financeai_outbox_events_pending","pending")
OUTBOX_PROCESSED=Counter("financeai_outbox_events_processed_total","processed")
ACTIVITY=Counter("financeai_activity_events_persisted_total","activity")
AUDIT_OK=Gauge("financeai_audit_last_verified_sequence","seq")
def exposition(db):
    from app.models import OutboxEvent, ActivityEvent, AuditEvent
    OUTBOX_PENDING.set(db.query(OutboxEvent).filter(OutboxEvent.processing_status=="pending").count())
    lines=[]
    from prometheus_client import generate_latest, REGISTRY
    return generate_latest(REGISTRY).decode()
