"""Request-id + observability + security headers + endpoint-specific CSRF + rate limit middleware."""
import hashlib
import hmac
import ipaddress
import logging
import time
import uuid
from urllib.parse import urlparse

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.logging_config import request_id_var
from app.monitoring.prometheus import HTTP_DUR, HTTP_REQ

log = logging.getLogger("financeai.http")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        req_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = req_id
        token = request_id_var.set(req_id)
        start = time.perf_counter()
        status_code = 500
        try:
            resp = await call_next(request)
            status_code = resp.status_code
        finally:
            dur = time.perf_counter() - start
            route = request.scope.get("route")
            route_tmpl = getattr(route, "path", request.url.path)
            HTTP_REQ.labels(method=request.method, route=route_tmpl, status=str(status_code)).inc()
            HTTP_DUR.labels(method=request.method, route=route_tmpl).observe(dur)
            log.info(
                "http_request",
                extra={
                    "method": request.method,
                    "path": route_tmpl,
                    "status": status_code,
                    "duration_ms": round(dur * 1000, 2),
                },
            )
            request_id_var.reset(token)

        resp.headers["x-request-id"] = req_id
        resp.headers["x-content-type-options"] = "nosniff"
        resp.headers["x-frame-options"] = "DENY"
        resp.headers["referrer-policy"] = "strict-origin-when-cross-origin"
        if "cache-control" not in resp.headers:
            resp.headers["cache-control"] = "no-store"
        resp.headers["vary"] = "Origin, Cookie"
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


_EXPENSIVE_PATHS = {"/api/v1/chat/completions", "/api/v1/retrieval/search"}
_SENSITIVE_AUTH_PATHS = {"/api/v1/auth/register", "/api/v1/auth/forgot", "/api/v1/auth/change-password"}


def _is_trusted_proxy(peer_host: str, cidrs_csv: str) -> bool:
    try:
        peer_ip = ipaddress.ip_address(peer_host.strip())
    except ValueError:
        return False
    for entry in cidrs_csv.split(","):
        cidr = entry.strip()
        if not cidr:
            continue
        try:
            if peer_ip in ipaddress.ip_network(cidr, strict=False):
                return True
        except ValueError:
            continue
    return False


def _valid_ip(raw: str) -> str | None:
    try:
        return str(ipaddress.ip_address(raw.strip()))
    except ValueError:
        return None


def extract_client_ip(request: Request) -> str:
    """Extract client IP safely; forwarded headers are honored ONLY from trusted reverse-proxy CIDRs."""
    from app.core.config import settings

    peer = request.client.host if request.client else "unknown"
    if not _is_trusted_proxy(peer, settings.TRUSTED_PROXY_CIDRS):
        return peer

    x_real_ip = request.headers.get("x-real-ip")
    if x_real_ip:
        parsed_real = _valid_ip(x_real_ip)
        if parsed_real and not _is_trusted_proxy(parsed_real, settings.TRUSTED_PROXY_CIDRS):
            return parsed_real

    xff = request.headers.get("x-forwarded-for")
    if xff:
        hops = [h.strip() for h in xff.split(",") if h.strip()]
        for hop in reversed(hops):
            parsed = _valid_ip(hop)
            if parsed and not _is_trusted_proxy(parsed, settings.TRUSTED_PROXY_CIDRS):
                return parsed
        for hop in hops:
            parsed = _valid_ip(hop)
            if parsed:
                return parsed

    if x_real_ip:
        parsed_real = _valid_ip(x_real_ip)
        if parsed_real:
            return parsed_real
    return peer


def _rate_limit_client_key(request: Request) -> str:
    auth = request.headers.get("authorization") or request.cookies.get("financeai_access")
    if auth:
        return "tok:" + hashlib.sha256(auth.encode("utf-8")).hexdigest()[:16]
    return "ip:" + extract_client_ip(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window limiter on auth and expensive AI/upload endpoints."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        from app.core.config import settings
        from app.core.ratelimit import check

        if path.startswith("/api/v1/auth/"):
            client_id = _rate_limit_client_key(request)
            if path == "/api/v1/auth/session":
                limit = settings.AUTH_LOGIN_RATE_LIMIT
            elif path in _SENSITIVE_AUTH_PATHS:
                limit = settings.AUTH_SENSITIVE_RATE_LIMIT
            else:
                limit = settings.AUTH_REFRESH_RATE_LIMIT
            ok, retry = check(client_id, f"auth:{path}", limit=limit, window=settings.RATE_LIMIT_WINDOW_SECONDS)
            if not ok:
                from fastapi.responses import JSONResponse

                from app.monitoring.prometheus import RATE_LIMIT_HITS
                RATE_LIMIT_HITS.labels(scope="auth").inc()
                return JSONResponse(
                    status_code=429,
                    content={"error": "Too many requests", "retry_after": retry},
                    headers={"Retry-After": str(retry)},
                )
        elif path in _EXPENSIVE_PATHS or (path == "/api/v1/documents" and request.method == "POST"):
            client_id = _rate_limit_client_key(request)
            ok, retry = check(
                client_id,
                f"expensive:{path}",
                limit=settings.EXPENSIVE_RATE_LIMIT_PER_WINDOW,
                window=settings.EXPENSIVE_RATE_LIMIT_WINDOW_SECONDS,
            )
            if not ok:
                from fastapi.responses import JSONResponse

                from app.monitoring.prometheus import RATE_LIMIT_HITS
                RATE_LIMIT_HITS.labels(scope="expensive").inc()
                return JSONResponse(
                    status_code=429,
                    content={"error": "Too many requests", "retry_after": retry},
                    headers={"Retry-After": str(retry)},
                )
        return await call_next(request)
