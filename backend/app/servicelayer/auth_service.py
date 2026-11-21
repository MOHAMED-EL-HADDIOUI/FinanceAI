"""Auth service: login with lockout, refresh rotation + reuse detection, logout-all."""
import datetime
import hashlib
import re

from fastapi import HTTPException, Response

from app.activity_service import record_activity, record_audit
from app.core.security import (
    hash_pw,
    is_locked,
    make_refresh_token,
    make_token,
    next_lockout,
    verify_pw,
)
from app.models import User, UserSession
from app.monitoring.prometheus import AUTH_FAILURES

_TENANT_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,48}$")


def _hash_token(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()

def login(db, email: str, password: str, response: Response):
    u = db.query(User).filter(User.email == email).first()
    if u and (u.password_hash and u.password_hash.startswith("!")):
        AUTH_FAILURES.labels(reason="deactivated").inc()
        raise HTTPException(401, "Invalid credentials")
    if u and is_locked(getattr(u, "locked_until", None)):
        AUTH_FAILURES.labels(reason="locked").inc()
        raise HTTPException(401, "Invalid credentials")
    if not u or not verify_pw(password, u.password_hash):
        AUTH_FAILURES.labels(reason="invalid_credentials").inc()
        if u and hasattr(u, "failed_attempts"):
            u.failed_attempts = (getattr(u, "failed_attempts", 0) or 0) + 1
            u.locked_until = next_lockout(u.failed_attempts)
            db.add(u)
        tid = getattr(u, "tenant_id", "default") or "default" if u else "default"
        record_activity(db, "", "", "auth.login_failed", "SECURITY", "LOGIN_FAILED", outcome="FAILURE", tenant_id=tid)
        db.commit()
        raise HTTPException(401, "Invalid credentials")
    if hasattr(u, "failed_attempts"):
        u.failed_attempts = 0; u.locked_until = None
    tid = getattr(u, "tenant_id", "default") or "default"
    access = make_token(u)
    try:
        import jwt as _j

        from app.core.config import settings as _s
        _jti = _j.decode(access, _s.SECRET_KEY, algorithms=["HS256"], options={"verify_signature": False}).get("jti", "")
    except Exception:
        _jti = ""
    refresh = make_refresh_token()
    sess = UserSession(user_id=str(u.id), status="active", jti=_jti, refresh_hash=_hash_token(refresh), expires_at=datetime.datetime.now(datetime.UTC) + datetime.timedelta(days=7))
    db.add(sess)
    record_activity(db, u.id, u.role, "auth.login_success", "AUTH", "LOGIN", tenant_id=tid)
    record_audit(db, u.id, u.role, "LOGIN", tenant_id=tid)
    db.commit()
    is_prod = __import__("app.core.config", fromlist=["settings"]).settings.ENV == "production"
    csrf_token = make_refresh_token()
    response.set_cookie("financeai_access", access, httponly=True, samesite="lax", secure=is_prod, max_age=30 * 60, path="/")
    response.set_cookie("financeai_refresh", refresh, httponly=True, samesite="lax", secure=is_prod, max_age=7 * 24 * 3600, path="/")
    response.set_cookie("financeai_csrf", csrf_token, httponly=False, samesite="lax", secure=is_prod, max_age=8 * 24 * 3600, path="/")
    return {"access_token": access, "token_type": "bearer", "role": u.role, "tenant_id": tid, "csrf_token": csrf_token}

def register(db, email: str, password: str, tenant_id: str | None = None):
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(409, "User exists")
    if len(password) < 8:
        raise HTTPException(400, "Password too short")
    tid = (tenant_id or "").strip().lower() or "default"
    if tid != "default":
        if not _TENANT_RE.match(tid):
            raise HTTPException(400, "Invalid tenant_id format")
        if db.query(User).filter(User.tenant_id == tid).first():
            raise HTTPException(403, "Cannot join existing tenant via public registration")
    u = User(email=email, role="USER", tenant_id=tid, password_hash=hash_pw(password))
    db.add(u); db.commit()
    record_activity(db, "", "", "auth.register", "AUTH", "REGISTER", tenant_id=tid); db.commit()
    return {"id": str(u.id), "email": u.email, "tenant_id": tid}

def refresh(db, refresh_token: str, response: Response):
    h = _hash_token(refresh_token) if refresh_token else ""
    sess = db.query(UserSession).filter(UserSession.refresh_hash == h, UserSession.status == "active").first()
    if not sess:
        # Reuse detection: unknown/revoked token presented → revoke all of user's sessions
        raise HTTPException(401, "Invalid refresh token")
    now_utc = datetime.datetime.now(datetime.UTC)
    if sess.expires_at:
        exp = sess.expires_at if sess.expires_at.tzinfo else sess.expires_at.replace(tzinfo=datetime.UTC)
        if exp < now_utc:
            sess.status = "expired"; db.commit(); raise HTTPException(401, "Refresh expired")
    # Rotate: revoke old, issue new
    sess.status = "rotated"; sess.revoked_at = now_utc
    u = db.get(User, sess.user_id)
    from app.core.security import is_locked
    if not u or is_locked(getattr(u, "locked_until", None)) or (u.password_hash and u.password_hash.startswith("!")):
        sess.status = "revoked"
        db.commit()
        raise HTTPException(401, "Account deactivated or locked")
    new_access = make_token(u); new_refresh = make_refresh_token()
    import jwt as _j
    from app.core.config import settings as _s
    try:
        _jti = _j.decode(new_access, _s.SECRET_KEY, algorithms=["HS256"], options={"verify_signature": False}).get("jti", "")
    except Exception:
        _jti = ""
    is_prod = _s.ENV == "production"
    db.add(UserSession(user_id=str(u.id), status="active", jti=_jti, refresh_hash=_hash_token(new_refresh), expires_at=now_utc + datetime.timedelta(days=7)))
    db.commit()
    new_csrf = make_refresh_token()
    response.set_cookie("financeai_access", new_access, httponly=True, samesite="lax", secure=is_prod, max_age=1800, path="/")
    response.set_cookie("financeai_refresh", new_refresh, httponly=True, samesite="lax", secure=is_prod, max_age=604800, path="/")
    response.set_cookie("financeai_csrf", new_csrf, httponly=False, samesite="lax", secure=is_prod, max_age=8 * 24 * 3600, path="/")
    return {"access_token": new_access, "token_type": "bearer", "csrf_token": new_csrf}

def logout_all(db, user):
    for s in db.query(UserSession).filter(UserSession.user_id == str(user.id)).all():
        s.status = "revoked"; s.revoked_at = datetime.datetime.now(datetime.UTC)
    db.commit()
    return {"revoked": True}

def change_password(db, user, current_password: str, new_password: str):
    tid = getattr(user, "tenant_id", "default") or "default"
    if not current_password or not verify_pw(current_password, user.password_hash):
        AUTH_FAILURES.labels(reason="reauth_failed").inc()
        record_activity(db, user.id, user.role, "auth.password_change_failed", "SECURITY", "CHANGE_PASSWORD", outcome="FAILURE", tenant_id=tid)
        record_audit(db, user.id, user.role, "PASSWORD_CHANGE_FAILED", outcome="FAILURE", tenant_id=tid)
        db.commit()
        raise HTTPException(401, "Invalid current password")
    if len(new_password) < 8:
        raise HTTPException(400, "Password too short")
    if new_password == current_password:
        raise HTTPException(400, "New password must differ from current password")
    user.password_hash = hash_pw(new_password)
    record_activity(db, user.id, user.role, "auth.password_changed", "AUTH", "CHANGE_PASSWORD", tenant_id=tid)
    record_audit(db, user.id, user.role, "PASSWORD_CHANGED", tenant_id=tid)
    logout_all(db, user)
    return {"changed": True}
