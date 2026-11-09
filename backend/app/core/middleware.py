"""Request-id + security headers + endpoint-specific CSRF middleware."""
import hmac
import uuid
from urllib.parse import urlparse

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request.state.request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        resp = await call_next(request)
        resp.headers["x-request-id"] = request.state.request_id
        resp.headers["x-content-type-options"] = "nosniff"
        resp.headers["x-frame-options"] = "DENY"
        resp.headers["referrer-policy"] = "strict-origin-when-cross-origin"
        resp.headers["cache-control"] = "no-store"
        resp.headers["permissions-policy"] = "camera=(), microphone=(), geolocation=()"

        from app.core.config import settings
        origins = " ".join(o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip() and o.strip() != "*")
        connect_src = f"'self' {origins}".strip()
        resp.headers["content-security-policy"] = (
            f"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src {connect_src}; frame-ancestors 'none';"
        )
        if request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https":
            resp.headers["strict-transport-security"] = "max-age=31536000; includeSubDomains"
        return resp

# CSRF matrix:
#   /auth/session, /auth/register, /auth/forgot: Origin validated against allowlist (login-CSRF protection)
#   Cookie-authenticated state-changing calls: double-submit financeai_csrf (in cookie) == x-csrf-token (in header)
#   Bearer-authenticated calls: exempt from double-submit (cross-site cannot forge Bearer header)
CSRF_EXEMPT_PATHS = {"/api/v1/auth/session", "/api/v1/auth/register", "/api/v1/auth/forgot"}

def _is_origin_allowed(origin: str, allowed_origins: list[str], env: str = "development") -> bool:
    try:
        parsed = urlparse(origin)
        origin_base = f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
        for a in allowed_origins:
            target = a.rstrip("/")
            if target == "*":
                if env == "production":
                    continue  # Reject wildcard origin in production
                return True
            if origin_base == target:
                return True
        return False
    except Exception:
        return False

def safe_compare_digest(val_a: str | None, val_b: str | None) -> bool:
    if not val_a or not val_b:
        return False
    try:
        return hmac.compare_digest(val_a.encode("utf-8"), val_b.encode("utf-8"))
    except Exception:
        return False

class CsrfMiddleware(BaseHTTPMiddleware):
    """Endpoint-specific CSRF: double-submit for cookie requests; exact Origin validation for auth & mutative calls."""
    async def dispatch(self, request: Request, call_next):
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            path = request.url.path
            origin = request.headers.get("origin") or request.headers.get("referer")
            from app.core.config import settings
            allowed = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]

            if origin:
                if not _is_origin_allowed(origin, allowed, settings.ENV):
                    from fastapi.responses import JSONResponse
                    return JSONResponse(status_code=403, content={"error": "Origin validation failed"})
            elif path in CSRF_EXEMPT_PATHS and settings.ENV == "production":
                from fastapi.responses import JSONResponse
                return JSONResponse(status_code=403, content={"error": "Missing Origin header"})

            if path not in CSRF_EXEMPT_PATHS and not request.headers.get("authorization"):
                access_cookie = request.cookies.get("financeai_access")
                refresh_cookie = request.cookies.get("financeai_refresh")
                csrf_cookie = request.cookies.get("financeai_csrf")
                presented = request.headers.get("x-csrf-token")
                # When authenticated via session OR refresh cookie, require valid double-submit CSRF token (byte-safe compare)
                if access_cookie or refresh_cookie:
                    if not safe_compare_digest(presented, csrf_cookie):
                        from fastapi.responses import JSONResponse
                        return JSONResponse(status_code=403, content={"error": "CSRF validation failed"})
        return await call_next(request)

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window in-memory limiter (Redis-backed when REDIS_URL set)."""
    def __init__(self, app):
        super().__init__(app)
        self._hits: dict[str, list] = {}

    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith("/api/v1/auth/"):
            from app.core.ratelimit import check
            ip = request.client.host if request.client else "unknown"
            ok, retry = check(ip, request.url.path)
            if not ok:
                from fastapi.responses import JSONResponse
                return JSONResponse(status_code=429, content={"error": "Too many requests", "retry_after": retry}, headers={"Retry-After": str(retry)})
        return await call_next(request)
