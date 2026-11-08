"""Request-id + security headers + endpoint-specific CSRF middleware."""
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request.state.request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        resp = await call_next(request)
        resp.headers["x-request-id"] = request.state.request_id
        resp.headers["x-content-type-options"] = "nosniff"
        resp.headers["x-frame-options"] = "DENY"
        resp.headers["referrer-policy"] = "no-referrer"
        resp.headers["cache-control"] = "no-store"
        if request.url.scheme == "https":
            resp.headers["strict-transport-security"] = "max-age=31536000; includeSubDomains"
        return resp

# CSRF matrix (documented):
#   /auth/session (login): public, no prior cookie, Bearer issued — EXEMPT from double-submit, but ORIGIN-validated (login-CSRF protection)
#   /auth/register, /auth/forgot: public, no cookie — EXEMPT from double-submit, ORIGIN-validated
#   /auth/refresh: cookie-based rotating refresh — PROTECTED (cookie + no Bearer → x-csrf-token required)
#   /auth/logout, /auth/change-password: cookie OR Bearer — PROTECTED when no Bearer present (double-submit)
#   All other POST/PUT/PATCH/DELETE: Bearer → EXEMPT (documented); cookie-only → PROTECTED (double-submit)
CSRF_EXEMPT_PATHS = {"/api/v1/auth/session", "/api/v1/auth/register", "/api/v1/auth/forgot"}

class CsrfMiddleware(BaseHTTPMiddleware):
    """Endpoint-specific CSRF: double-submit for cookie requests; Origin validation for public auth (login-CSRF)."""
    async def dispatch(self, request: Request, call_next):
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            path = request.url.path
            origin = request.headers.get("origin") or request.headers.get("referer")
            if path in CSRF_EXEMPT_PATHS:
                # Login/register/forgot: validate Origin against CORS allowlist when present
                from app.core.config import settings
                if origin:
                    allowed = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
                    if not any(origin.startswith(a) for a in allowed):
                        from fastapi.responses import JSONResponse
                        return JSONResponse(status_code=403, content={"error": "Origin validation failed"})
            elif not request.headers.get("authorization"):
                expected = request.cookies.get("financeai_access")
                presented = request.headers.get("x-csrf-token")
                if expected and presented != expected:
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
