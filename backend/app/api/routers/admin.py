from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.activity_service import verify_chain
from app.core.database import get_db
from app.core.dependencies import require_role, tenant_of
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
    tid = tenant_of(u)
    return [{"id": f.id, "category": f.category, "comment": f.comment, "review_status": f.review_status} for f in db.query(Feedback).filter(Feedback.tenant_id == tid).all()]

@router.get("/api/v1/admin/governance/dashboard")
def gov_dashboard(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    tid = tenant_of(u)
    docs = db.query(Document).filter(Document.tenant_id == tid).all()
    c = Counter(d.lifecycle_status for d in docs)
    doc_ids = [d.id for d in docs]
    le_cnt = db.query(LifecycleEvent).filter(LifecycleEvent.document_id.in_(doc_ids)).count() if doc_ids else 0
    return {"documents_by_lifecycle": dict(c), "total": len(docs), "feedback_open": db.query(Feedback).filter(Feedback.tenant_id == tid, Feedback.review_status == "open").count(), "audit_events": le_cnt}

@router.get("/api/v1/admin/activity")
def admin_activity(db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    tid = tenant_of(u)
    return [{"event_type": e.event_type, "actor_role": e.actor_role, "action": e.action, "outcome": e.outcome, "occurred_at": str(e.occurred_at)} for e in db.query(ActivityEvent).filter(ActivityEvent.tenant_id == tid).order_by(ActivityEvent.occurred_at.desc()).limit(100).all()]

@router.get("/api/v1/admin/audit-events")
def audit_events(db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    tid = tenant_of(u)
    return [{"seq": e.sequence_number, "action": e.action, "actor_role": e.actor_role, "hash": e.event_hash} for e in db.query(AuditEvent).filter(AuditEvent.tenant_id == tid).order_by(AuditEvent.sequence_number.desc()).limit(100).all()]

@router.get("/api/v1/admin/audit/integrity")
def audit_integrity(db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    return verify_chain(db)

@router.get("/api/v1/admin/dashboard")
def dashboard(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    tid = tenant_of(u)
    conv_ids = [c.id for c in db.query(Conversation.id).filter(Conversation.tenant_id == tid).all()]
    msg_cnt = db.query(Message).filter(Message.conversation_id.in_(conv_ids)).count() if conv_ids else 0
    abs_cnt = db.query(Message).filter(Message.conversation_id.in_(conv_ids), Message.abstained.is_(True)).count() if conv_ids else 0
    from app.models import AuditLog
    return {"documents": db.query(Document).filter(Document.tenant_id == tid).count(), "chunks": db.query(Chunk).filter(Chunk.tenant_id == tid).count(), "conversations": len(conv_ids), "messages": msg_cnt, "users": db.query(User).filter(User.tenant_id == tid).count(), "abstentions": abs_cnt, "audit_logs": db.query(AuditLog).filter(AuditLog.tenant_id == tid).count()}

@router.get("/api/v1/admin/audit-logs")
def audits(db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    tid = tenant_of(u)
    from app.models import AuditLog
    return [{"action": a.action, "detail": a.detail, "created_at": str(a.created_at)} for a in db.query(AuditLog).filter(AuditLog.tenant_id == tid).order_by(AuditLog.created_at.desc()).limit(50).all()]

@router.get("/api/v1/system/metrics")
def metrics(db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    tid = tenant_of(u)
    return {"activity_events": db.query(ActivityEvent).filter(ActivityEvent.tenant_id == tid).count(), "audit_events": db.query(AuditEvent).filter(AuditEvent.tenant_id == tid).count(),
            "outbox_pending": db.query(OutboxEvent).filter(OutboxEvent.tenant_id == tid, OutboxEvent.processing_status == "pending").count(),
            "outbox_processed": db.query(OutboxEvent).filter(OutboxEvent.tenant_id == tid, OutboxEvent.processing_status == "processed").count(),
            "outbox_dead": db.query(OutboxEvent).filter(OutboxEvent.tenant_id == tid, OutboxEvent.processing_status == "dead_letter").count()}
