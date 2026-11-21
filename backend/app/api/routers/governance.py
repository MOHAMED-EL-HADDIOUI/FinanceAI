from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.activity_service import record_audit
from app.core.database import get_db
from app.core.dependencies import (
    current_user,
    require_perm,
    require_role,
    tenant_of,
)
from app.models import (
    Document,
    ReviewAssignment,
    SourceVerification,
    User,
)
from app.servicelayer.governance_service import enforce_transition

router = APIRouter()

class AssignReq(BaseModel): reviewer_email: str
class VerifyReq(BaseModel): status: str = "VERIFIED"; classification: str = "SYNTHETIC_DEMONSTRATION"; notes: str = ""; source_url: str = ""

@router.post("/api/v1/documents/{doc_id}/assign-reviewer")
def assign_reviewer(doc_id: str, body: AssignReq, db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    tid = tenant_of(u)
    doc = db.get(Document, doc_id)
    if not doc or getattr(doc, "tenant_id", "default") != tid:
        raise HTTPException(403, "Access denied")
    reviewer = db.query(User).filter(User.email == body.reviewer_email, User.tenant_id == tid).first()
    if not reviewer or reviewer.role != "REVIEWER":
        raise HTTPException(400, "Reviewer not found")
    a = ReviewAssignment(document_id=doc_id, reviewer_id=str(reviewer.id), assigned_by=u.email)
    db.add(a); db.commit()
    return {"id": a.id, "reviewer": reviewer.email}

@router.post("/api/v1/documents/{doc_id}/verify-source")
def verify_source(doc_id: str, body: VerifyReq, db: Session = Depends(get_db), u=Depends(require_perm("documents:verify_source"))):
    tid = tenant_of(u)
    doc = db.get(Document, doc_id)
    if not doc or getattr(doc, "tenant_id", "default") != tid:
        raise HTTPException(403, "Access denied")
    if body.status not in ("VERIFIED", "REJECTED", "PENDING"):
        raise HTTPException(400, "Invalid status")
    from app.core.security import validate_safe_url
    try:
        safe_url = validate_safe_url(body.source_url) if body.source_url else ""
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    v = SourceVerification(document_id=doc_id, source_url=safe_url, verification_status=body.status,
                            verification_notes=body.notes, verified_by=u.email, source_classification=body.classification)
    db.add(v); record_audit(db, u.id, u.role, "VERIFY_SOURCE", "document", doc_id, tenant_id=tid); db.commit()
    return {"id": v.id, "status": v.verification_status}

def _transition(doc_id, action, db, u):
    return enforce_transition(db, doc_id, action, u)

# Reviewer may approve/reject (governance service enforces assignment); managers/admins submit/publish.
@router.post("/api/v1/documents/{doc_id}/submit-review")
def submit_review(doc_id: str, db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    return _transition(doc_id, "submit-review", db, u)

@router.post("/api/v1/documents/{doc_id}/approve")
def approve(doc_id: str, db: Session = Depends(get_db), u=Depends(require_role("REVIEWER", "ADMIN"))):
    return _transition(doc_id, "approve", db, u)

@router.post("/api/v1/documents/{doc_id}/reject")
def reject(doc_id: str, db: Session = Depends(get_db), u=Depends(require_role("REVIEWER", "ADMIN"))):
    return _transition(doc_id, "reject", db, u)

@router.post("/api/v1/documents/{doc_id}/publish")
def publish(doc_id: str, db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER"))):
    return _transition(doc_id, "publish", db, u)

@router.post("/api/v1/documents/{doc_id}/withdraw")
def withdraw(doc_id: str, db: Session = Depends(get_db), u=Depends(require_role("ADMIN"))):
    return _transition(doc_id, "withdraw", db, u)

@router.get("/api/v1/admin/documents/review-queue")
def review_queue(db: Session = Depends(get_db), u=Depends(require_role("ADMIN", "DOCUMENT_MANAGER", "REVIEWER"))):
    tid = tenant_of(u)
    q = db.query(Document).filter(Document.tenant_id == tid, Document.lifecycle_status.in_(["draft", "under_review"])).order_by(Document.created_at.desc())
    total = q.count()
    rows = q.offset(0).limit(20).all()
    return {"items": [{"id": str(d.id), "title": d.title, "lifecycle_status": d.lifecycle_status} for d in rows], "total": total}

@router.get("/api/v1/documents/{doc_id}/versions")
def versions(doc_id: str, db: Session = Depends(get_db), u=Depends(current_user)):
    tid = tenant_of(u)
    d = db.get(Document, doc_id)
    if not d:
        raise HTTPException(404)
    if getattr(d, "tenant_id", "default") != tid:
        raise HTTPException(403, "Access denied across tenant boundary")
    if d.lifecycle_status != "in_force" and u.role not in ("ADMIN", "DOCUMENT_MANAGER", "REVIEWER"):
        raise HTTPException(403, "Access denied to unreleased document versions")
    return [{"id": str(d.id), "version": d.version, "lifecycle_status": d.lifecycle_status, "effective_start": d.effective_start, "effective_end": d.effective_end}]

