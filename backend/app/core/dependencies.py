"""Central dependency injection: current_user (Bearer or HttpOnly cookie), RBAC, pagination."""
from fastapi import Depends, HTTPException, Query, Request
from fastapi.security import HTTPBearer

from app.core.database import get_db
from app.core.security import decode_token
from app.models import User

bearer = HTTPBearer(auto_error=False)

PERMISSIONS = {
    "ADMIN": ["*"],
    "DOCUMENT_MANAGER": ["documents:upload", "documents:edit_draft", "documents:submit_review", "documents:manage_versions", "documents:view_review_queue"],
    "REVIEWER": ["documents:view_review_queue", "documents:review", "documents:verify_source"],
    "USER": [],
}

def _extract_token(request: Request, cred):
    if cred:
        return cred.credentials
    # Refresh/access cookie fallback (HttpOnly)
    return request.cookies.get("financeai_access")

def current_user(request: Request, cred=Depends(bearer), db=Depends(get_db)):
    token = _extract_token(request, cred)
    if not token:
        raise HTTPException(401, "Missing token")
    try:
        payload = decode_token(token)
    except Exception:
        raise HTTPException(401, "Invalid or expired token") from None
    u = db.query(User).filter(User.id == payload["sub"]).first()
    if not u:
        raise HTTPException(401, "User not found")
    from app.core.security import is_locked
    if is_locked(getattr(u, "locked_until", None)) or (u.password_hash and u.password_hash.startswith("!")):
        raise HTTPException(401, "Account deactivated or locked")
    # Bind JWT to live session: bearer tokens are validated against UserSession[jti] so logout-all revokes immediately
    from app.models import UserSession
    jti = payload.get("jti")
    if jti:
        sess = db.query(UserSession).filter(UserSession.jti == jti, UserSession.status == "active").first()
        if sess is None:
            raise HTTPException(401, "Session revoked")
    else:
        # Legacy tokens without jti: require at least one active session
        with db.begin_nested() if False else db:
            pass
        actives = db.query(UserSession).filter(UserSession.user_id == str(u.id), UserSession.status == "active").count()
        if actives == 0:
            raise HTTPException(401, "Session revoked")
    return u

def tenant_of(u) -> str:
    return str(getattr(u, "tenant_id", None) or "default")


def require_role(*roles):
    def dep(u=Depends(current_user)):
        if u.role not in roles:
            raise HTTPException(403, "Forbidden")
        return u
    return dep

def require_perm(perm):
    def dep(u=Depends(current_user)):
        allowed = PERMISSIONS.get(u.role, [])
        if perm not in allowed and "*" not in allowed:
            raise HTTPException(403, "Forbidden")
        return u
    return dep

def pagination(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    return {"page": page, "page_size": page_size, "offset": (page - 1) * page_size}

def paginate(q, page_cfg):
    total = q.count()
    rows = q.offset(page_cfg["offset"]).limit(page_cfg["page_size"]).all()
    return {"items": rows, "total": total, "page": page_cfg["page"], "page_size": page_cfg["page_size"]}
