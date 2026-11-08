"""Central auth/crypto primitives: PBKDF2, JWT with exp/iat/jti, refresh rotation, lockout."""
import datetime
import hashlib
import hmac
import secrets
import uuid

import jwt

from app.core.config import settings

ALLOWED_ALGS = ["HS256"]

def hash_pw(p: str) -> str:
    salt = secrets.token_bytes(16)
    h = hashlib.pbkdf2_hmac("sha256", p.encode(), salt, 600_000)
    return f"pbkdf2_sha256$600000${salt.hex()}${h.hex()}"

def verify_pw(p: str, stored: str) -> bool:
    try:
        _, it, salt, hh = stored.split("$")
        h = hashlib.pbkdf2_hmac("sha256", p.encode(), bytes.fromhex(salt), int(it))
        return hmac.compare_digest(h.hex(), hh)
    except Exception:
        return False

def _now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)

def make_token(u, expires_min: int = 30) -> str:
    now = _now()
    payload = {
        "sub": str(u.id), "email": u.email, "role": u.role,
        "iat": now, "nbf": now, "exp": now + datetime.timedelta(minutes=expires_min),
        "jti": str(uuid.uuid4()),
        "iss": settings.JWT_ISSUER, "aud": settings.JWT_AUDIENCE,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")

def make_refresh_token() -> str:
    return secrets.token_urlsafe(32)

def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.SECRET_KEY, algorithms=ALLOWED_ALGS,
                      issuer=settings.JWT_ISSUER, audience=settings.JWT_AUDIENCE,
                      options={"require": ["exp", "iat", "jti", "iss", "aud", "sub"]})

def is_locked(locked_until: datetime.datetime | None) -> bool:
    if not locked_until:
        return False
    if locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=datetime.timezone.utc)
    return locked_until > _now()

def next_lockout(attempts: int) -> datetime.datetime | None:
    if attempts >= settings.LOCKOUT_THRESHOLD:
        return _now() + datetime.timedelta(minutes=settings.LOCKOUT_MINUTES)
    return None
