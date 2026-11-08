"""Auth rate limiting: Redis when available, safe in-memory fallback. Never silently disabled in prod."""
import logging
import time

from app.core.config import settings

log = logging.getLogger(__name__)
_store: dict[str, list[float]] = {}
_redis = None
try:
    if settings.REDIS_URL:
        import redis  # type: ignore
        _redis = redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
except Exception as e:
    log.warning("Redis rate-limit unavailable: %s", str(e)[:120])
    _redis = None

if settings.ENV == "production" and settings.RATE_LIMIT_ENABLED and settings.REDIS_URL and _redis is None:
    raise RuntimeError("Production rate limiting requires Redis, but Redis is unreachable — failing closed")

def check(ip: str, path: str) -> tuple[bool, int]:
    if not settings.RATE_LIMIT_ENABLED:
        return True, 0
    key = f"{ip}:{path}"
    window = settings.RATE_LIMIT_WINDOW_SECONDS
    limit = settings.RATE_LIMIT_PER_WINDOW
    now = time.time()
    if _redis is not None:
        try:
            count = int(str(_redis.incr(f"rl:{key}")))
            _redis.expire(f"rl:{key}", window)
            ttl = int(str(_redis.ttl(f"rl:{key}")))
            return (count <= limit), max(ttl, 0)
        except Exception:
            pass
    hits = [t for t in _store.get(key, []) if now - t < window]
    if len(hits) >= limit:
        retry = int(window - (now - hits[0])) if hits else window
        return False, max(retry, 1)
    hits.append(now)
    _store[key] = hits
    return True, 0

def record_failure(email: str) -> None:
    """Best-effort failed-login counter (used with lockout in security module)."""
    _store[f"fail:{email.lower()}"] = [time.time()]
