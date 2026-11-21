"""Sliding-window rate limiting: atomic Redis ZSET when available, thread-safe in-memory fallback. Fails closed in prod."""
import logging
import threading
import time
import uuid

from app.core.config import settings

log = logging.getLogger(__name__)
_lock = threading.Lock()
_store: dict[str, list[float]] = {}
_redis = None

try:
    if settings.REDIS_URL:
        import redis  # type: ignore

        _redis = redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1)
        _redis.ping()
except Exception as e:
    log.warning("Redis rate-limit unavailable: %s", str(e)[:120])
    _redis = None

if settings.ENV == "production" and settings.RATE_LIMIT_ENABLED and settings.REDIS_URL and _redis is None:
    raise RuntimeError("Production rate limiting requires Redis, but Redis is unreachable — failing closed")


def reset() -> None:
    """Clear in-memory rate limit state (for testing)."""
    with _lock:
        _store.clear()


def check(
    client_id: str,
    path: str,
    limit: int | None = None,
    window: int | None = None,
) -> tuple[bool, int]:
    """Sliding-window check. Returns (allowed, retry_after_seconds)."""
    if not settings.RATE_LIMIT_ENABLED:
        return True, 0

    w = window if window is not None else settings.RATE_LIMIT_WINDOW_SECONDS
    lim = limit if limit is not None else settings.RATE_LIMIT_PER_WINDOW
    key = f"{client_id}:{path}"
    now = time.time()

    if _redis is not None:
        try:
            rkey = f"rl:sw:{key}"
            cutoff = now - w
            member = f"{now}:{uuid.uuid4().hex[:8]}"
            pipe = _redis.pipeline()
            pipe.zremrangebyscore(rkey, 0, cutoff)
            pipe.zcard(rkey)
            pipe.zadd(rkey, {member: now})
            pipe.pexpire(rkey, w * 1000)
            res = pipe.execute()
            count_before = int(res[1])
            if count_before >= lim:
                # Over limit: remove the speculatively added entry
                _redis.zrem(rkey, member)
                oldest = _redis.zrange(rkey, 0, 0, withscores=True)
                retry = (
                    int(w - (now - float(oldest[0][1]))) + 1
                    if isinstance(oldest, list) and oldest
                    else w
                )
                return False, max(retry, 1)
            return True, 0
        except Exception as exc:
            if settings.ENV == "production":
                log.error("Production Redis rate limit failure (failing closed): %s", str(exc)[:100])
                return False, w
            log.warning("Redis sliding window error, using in-memory fallback: %s", str(exc)[:100])

    with _lock:
        hits = [t for t in _store.get(key, []) if now - t < w]
        if len(hits) >= lim:
            _store[key] = hits
            retry = int(w - (now - hits[0])) + 1 if hits else w
            return False, max(retry, 1)
        hits.append(now)
        _store[key] = hits
        return True, 0


def record_failure(email: str) -> None:
    """Best-effort failed-login counter (used with lockout in security module)."""
    with _lock:
        _store[f"fail:{email.lower()}"] = [time.time()]
