"""Governance service: single enforcement point for lifecycle transitions."""
import datetime

from fastapi import HTTPException
from sqlalchemy import text

from app.activity_service import record_activity, record_audit
from app.models import Document, LifecycleEvent, ReviewAssignment

TRANSITIONS = {"submit-review": ("draft", "under_review"), "approve": ("under_review", "validated"),
               "reject": ("under_review", "rejected"), "publish": ("validated", "in_force"), "withdraw": ("in_force", "withdrawn")}

def enforce_transition(db, doc_id, action, user):
    """Enforces: assignment (approve/reject), self-approval ban, state machine, ADMIN override audit."""
    try:
        db.execute(text("SELECT set_config('app.actor',:a,true)"), {"a": str(user.id)})
    except Exception:
        pass
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    user_tenant = getattr(user, "tenant_id", "default") or "default"
    if getattr(doc, "tenant_id", "default") != user_tenant:
        raise HTTPException(403, "Access denied across tenant boundary")
    # Approve/Reject require a valid active assignment belonging to the reviewer (ADMIN may override with audit)
    if action in ("approve", "reject"):
        if user.role != "ADMIN":
            rows = db.query(ReviewAssignment).filter(ReviewAssignment.document_id == doc_id, ReviewAssignment.reviewer_id == str(user.id)).all()
            active = [a for a in rows if (a.status or "assigned").lower() == "assigned"]
            if not active:
                raise HTTPException(403, "No active review assignment for this document")
        if doc.uploaded_by and doc.uploaded_by == user.email and user.role != "ADMIN":
            raise HTTPException(403, "Self-approval forbidden")
        if user.role not in ("REVIEWER", "ADMIN"):
            raise HTTPException(403, "Reviewer role required to approve/reject")
    if action in ("publish", "submit-review"):
        if user.role not in ("ADMIN", "DOCUMENT_MANAGER") and user.role != "ADMIN":
            raise HTTPException(403, "Document manager or admin required")
        if action == "publish" and user.role == "DOCUMENT_MANAGER" and doc.uploaded_by == user.email:
            raise HTTPException(403, "Cannot publish own document without reviewer approval")
    prev, expected = TRANSITIONS[action]
    cur = doc.lifecycle_status or "draft"
    if cur != prev:
        raise HTTPException(409, f"Invalid transition {cur}->{action}")
    doc.lifecycle_status = expected
    if action == "publish" and doc.supersedes_id:
        old = db.get(Document, str(doc.supersedes_id))
        if old:
            old.lifecycle_status = "superseded"
    if action == "approve":
        doc.validated_by = user.email
        doc.validated_at = datetime.datetime.now(datetime.UTC).isoformat()
    db.add(LifecycleEvent(document_id=str(doc.id), actor=user.email, action=action, prev_state=cur, new_state=expected))
    reason = f"override by {user.email}" if (action in ("approve","reject") and user.role == "ADMIN" and not db.query(ReviewAssignment).filter(ReviewAssignment.document_id==doc_id, ReviewAssignment.reviewer_id==str(user.id)).first()) else ""
    meta = {"prev": cur, "new": expected, "override_reason": reason} if reason else {"prev": cur, "new": expected}
    record_activity(db, user.id, user.role, f"governance.{action}", "GOVERNANCE", action.upper(), "document", doc.id, meta=meta, tenant_id=user_tenant)
    record_audit(db, user.id, user.role, f"GOVERNANCE_{action.upper()}", "document", doc.id, tenant_id=user_tenant)
    db.commit()
    from app.core.cache import cache_invalidate
    cache_invalidate("docs_list")
    return {"id": str(doc.id), "lifecycle_status": expected}
