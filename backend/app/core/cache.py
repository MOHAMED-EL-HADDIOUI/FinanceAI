"""Application read cache: Redis-backed (fail-open to source DB), stampede lock, versioned invalidation."""
import json
import logging
import threading
import time
from collections.abc import Callable
from typing import Any

from app.core.config import settings
from app.monitoring.prometheus import CACHE_HITS, CACHE_MISSES

log = logging.getLogger(__name__)

_lock = threading.Lock()
_key_locks: dict[str, threading.Lock] = {}
_mem_store: dict[str, tuple[float, str]] = {}
_mem_versions: dict[str, int] = {}
_stats = {"hits": 0, "misses": 0, "errors": 0}


def _get_key_lock(key: str) -> threading.Lock:
    with _lock:
        lk = _key_locks.get(key)
        if lk is None:
            lk = threading.Lock()
            _key_locks[key] = lk
        return lk


def _get_redis():
    if not settings.REDIS_URL:
        return None
    try:
        import redis  # type: ignore

        return redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=0.5, socket_timeout=0.5)
    except Exception as exc:
        log.warning("Cache Redis init failed: %s", str(exc)[:120])
        return None


def _namespace_version(namespace: str, client=None) -> int:
    if client is not None:
        try:
            raw = client.get(f"cver:{namespace}")
            if raw is None:
                client.setnx(f"cver:{namespace}", 1)
                return 1
            return int(raw)
        except Exception as exc:
            _stats["errors"] += 1
            log.warning("Cache Redis version lookup fallback: %s", str(exc)[:100])
    with _lock:
        return _mem_versions.get(namespace, 1)


def _full_key(namespace: str, key: str, user_id: str | None, client=None) -> str:
    ver = _namespace_version(namespace, client=client)
    scope = f"u:{user_id}" if user_id else "shared"
    return f"cache:{namespace}:v{ver}:{scope}:{key}"


def cache_get_or_set(
    namespace: str,
    key: str,
    loader: Callable[[], Any],
    *,
    ttl_seconds: int = 60,
    user_id: str | None = None,
) -> Any:
    """Get cached JSON-serializable value or compute with per-key stampede lock. Fail-open if Redis is down."""
    client = _get_redis()
    fkey = _full_key(namespace, key, user_id, client=client)

    # 1. Fast read
    if client is not None:
        try:
            raw = client.get(fkey)
            if raw is not None:
                CACHE_HITS.labels(namespace=namespace).inc()
                _stats["hits"] += 1
                return json.loads(raw)
        except Exception as exc:
            _stats["errors"] += 1
            log.warning("Cache Redis GET failed, falling back: %s", str(exc)[:100])
            client = None
    else:
        with _lock:
            entry = _mem_store.get(fkey)
            if entry and entry[0] > time.time():
                CACHE_HITS.labels(namespace=namespace).inc()
                _stats["hits"] += 1
                return json.loads(entry[1])

    # 2. Stampede protection (singleflight per key)
    k_lock = _get_key_lock(fkey)
    with k_lock:
        # Re-check inside lock
        if client is not None:
            try:
                raw = client.get(fkey)
                if raw is not None:
                    CACHE_HITS.labels(namespace=namespace).inc()
                    _stats["hits"] += 1
                    return json.loads(raw)
            except Exception:
                client = None
        else:
            with _lock:
                entry = _mem_store.get(fkey)
                if entry and entry[0] > time.time():
                    CACHE_HITS.labels(namespace=namespace).inc()
                    _stats["hits"] += 1
                    return json.loads(entry[1])

        CACHE_MISSES.labels(namespace=namespace).inc()
        _stats["misses"] += 1
        value = loader()
        encoded = json.dumps(value, default=str)

        if client is not None:
            try:
                client.setex(fkey, ttl_seconds, encoded)
            except Exception as exc:
                _stats["errors"] += 1
                log.warning("Cache Redis SETEX failed: %s", str(exc)[:100])
        else:
            with _lock:
                _mem_store[fkey] = (time.time() + ttl_seconds, encoded)
        return value


def cache_invalidate(namespace: str) -> None:
    """O(1) version-bump invalidation for a cache namespace across instances."""
    with _lock:
        _mem_versions[namespace] = _mem_versions.get(namespace, 1) + 1
        stale = [k for k in _mem_store if k.startswith(f"cache:{namespace}:")]
        for k in stale:
            _mem_store.pop(k, None)

    client = _get_redis()
    if client is not None:
        try:
            client.incr(f"cver:{namespace}")
        except Exception as exc:
            _stats["errors"] += 1
            log.warning("Cache Redis invalidation failed: %s", str(exc)[:100])


def cache_clear_all() -> None:
    """Reset in-memory cache state (used in tests)."""
    with _lock:
        _mem_store.clear()
        _mem_versions.clear()
        _stats["hits"] = 0
        _stats["misses"] = 0
        _stats["errors"] = 0


def get_cache_stats() -> dict[str, Any]:
    total = _stats["hits"] + _stats["misses"]
    ratio = round(_stats["hits"] / total, 4) if total > 0 else 0.0
    return {**_stats, "hit_ratio": ratio}
