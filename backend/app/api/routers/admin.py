from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.activity_service import verify_chain
from app.core.database import get_db
from app.core.dependencies import require_role
from app.models import (
    ActivityEvent,
    AuditEvent,
    Chunk,
    Conversation,
    Document,
    Feedback,
    LifecycleEvent,
    Message,
    OutboxEvent,
    User,
)

router = APIRouter()

@router.get("/api/v1/admin/feedback")
def feedback_list(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    return [{"id": f.id, "category": f.category, "comment": f.comment, "review_status": f.review_status} for f in db.query(Feedback).all()]

@router.get("/api/v1/admin/governance/dashboard")
def gov_dashboard(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    c = Counter(d.lifecycle_status for d in db.query(Document).all())
    return {"documents_by_lifecycle": dict(c), "total": db.query(Document).count(), "feedback_open": db.query(Feedback).filter(Feedback.review_status == "open").count(), "audit_events": db.query(LifecycleEvent).count()}

@router.get("/api/v1/admin/activity")
def admin_activity(db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    return [{"event_type": e.event_type, "actor_role": e.actor_role, "action": e.action, "outcome": e.outcome, "occurred_at": str(e.occurred_at)} for e in db.query(ActivityEvent).order_by(ActivityEvent.occurred_at.desc()).limit(100).all()]

@router.get("/api/v1/admin/audit-events")
def audit_events(db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    return [{"seq": e.sequence_number, "action": e.action, "actor_role": e.actor_role, "hash": e.event_hash} for e in db.query(AuditEvent).order_by(AuditEvent.sequence_number.desc()).limit(100).all()]

@router.get("/api/v1/admin/audit/integrity")
def audit_integrity(db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    return verify_chain(db)

@router.get("/api/v1/admin/dashboard")
def dashboard(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    return {"documents": db.query(Document).count(), "chunks": db.query(Chunk).count(), "conversations": db.query(Conversation).count(), "messages": db.query(Message).count(), "users": db.query(User).count(), "abstentions": db.query(Message).filter(Message.abstained.is_(True)).count(), "audit_logs": db.query(__import__("app.models", fromlist=["AuditLog"]).AuditLog).count()}

@router.get("/api/v1/admin/audit-logs")
def audits(db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    from app.models import AuditLog
    return [{"action": a.action, "detail": a.detail, "created_at": str(a.created_at)} for a in db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(50).all()]

@router.get("/api/v1/system/metrics")
def metrics(db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    return {"activity_events": db.query(ActivityEvent).count(), "audit_events": db.query(AuditEvent).count(),
            "outbox_pending": db.query(OutboxEvent).filter(OutboxEvent.processing_status == "pending").count(),
            "outbox_processed": db.query(OutboxEvent).filter(OutboxEvent.processing_status == "processed").count(),
            "outbox_dead": db.query(OutboxEvent).filter(OutboxEvent.processing_status == "dead_letter").count()}
