"""Resilience layer: Thread-safe CircuitBreaker (CLOSED/OPEN/HALF_OPEN), bulkhead semaphore, retries with jitter, and fallbacks."""
import logging
import secrets
import threading
import time
from collections.abc import Callable
from typing import Any

import httpx

from app.core.config import settings
from app.logging_config import request_id_var
from app.monitoring.prometheus import AI_REQ_DUR, AI_REQ_TOTAL, CIRCUIT_FAILURES, CIRCUIT_OPEN

logger = logging.getLogger(__name__)

RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}


class ServiceUnavailableError(Exception):
    """Raised when an external service is unavailable or its circuit is open."""


class CircuitBreaker:
    """Thread-safe CLOSED -> OPEN -> HALF_OPEN circuit breaker."""

    def __init__(self, name: str, failure_threshold: int = 5, recovery_timeout: float = 60.0):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self._lock = threading.Lock()
        self._state = "CLOSED"
        self._failures = 0
        self._opened_at: float | None = None
        self._half_open_in_flight = False
        CIRCUIT_OPEN.labels(circuit=self.name).set(0)

    @property
    def state(self) -> str:
        with self._lock:
            if self._state == "OPEN" and self._opened_at is not None:
                if time.monotonic() - self._opened_at >= self.recovery_timeout:
                    self._state = "HALF_OPEN"
                    self._half_open_in_flight = False
                    CIRCUIT_OPEN.labels(circuit=self.name).set(0)
            return self._state

    def allow_request(self) -> bool:
        with self._lock:
            if self._state == "CLOSED":
                return True
            if self._state == "OPEN":
                if self._opened_at is not None and (time.monotonic() - self._opened_at >= self.recovery_timeout):
                    self._state = "HALF_OPEN"
                    self._half_open_in_flight = True
                    CIRCUIT_OPEN.labels(circuit=self.name).set(0)
                    logger.info("Circuit %s transitioned OPEN -> HALF_OPEN", self.name, extra={"circuit": self.name})
                    return True
                return False
            # HALF_OPEN: allow one probe request at a time
            if not self._half_open_in_flight:
                self._half_open_in_flight = True
                return True
            return False

    def record_success(self) -> None:
        with self._lock:
            prev = self._state
            self._state = "CLOSED"
            self._failures = 0
            self._opened_at = None
            self._half_open_in_flight = False
            CIRCUIT_OPEN.labels(circuit=self.name).set(0)
            if prev != "CLOSED":
                logger.info("Circuit %s transitioned %s -> CLOSED", self.name, prev, extra={"circuit": self.name})

    def record_failure(self) -> None:
        with self._lock:
            self._failures += 1
            self._half_open_in_flight = False
            CIRCUIT_FAILURES.labels(circuit=self.name).inc()
            if self._state == "HALF_OPEN" or self._failures >= self.failure_threshold:
                if self._state != "OPEN":
                    logger.warning(
                        "Circuit %s opened after %d failures",
                        self.name,
                        self._failures,
                        extra={"circuit": self.name},
                    )
                self._state = "OPEN"
                self._opened_at = time.monotonic()
                CIRCUIT_OPEN.labels(circuit=self.name).set(1)

    def reset(self) -> None:
        with self._lock:
            self._state = "CLOSED"
            self._failures = 0
            self._opened_at = None
            self._half_open_in_flight = False
            CIRCUIT_OPEN.labels(circuit=self.name).set(0)

    def call(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        if not self.allow_request():
            raise ServiceUnavailableError(f"Circuit '{self.name}' is OPEN (fail-fast)")
        try:
            res = fn(*args, **kwargs)
            self.record_success()
            return res
        except Exception:
            self.record_failure()
            raise

    def snapshot(self) -> dict[str, Any]:
        st = self.state
        with self._lock:
            return {
                "state": st,
                "failure_count": self._failures,
                "failure_threshold": self.failure_threshold,
                "recovery_timeout": self.recovery_timeout,
            }


# Shared per-dependency breakers & concurrency bulkhead
llm_breaker = CircuitBreaker("llm_circuit", failure_threshold=5, recovery_timeout=60.0)
embedding_breaker = CircuitBreaker("embedding_circuit", failure_threshold=5, recovery_timeout=60.0)
reranker_breaker = CircuitBreaker("reranker_circuit", failure_threshold=3, recovery_timeout=30.0)

_bulkhead = threading.BoundedSemaphore(max(1, settings.NVIDIA_MAX_CONCURRENT_REQUESTS))


def resilient_post_json(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
    *,
    breaker: CircuitBreaker | None = None,
    timeout: float | None = None,
    max_retries: int | None = None,
    post_fn: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Execute HTTP POST with circuit breaker, bulkhead semaphore, timeouts, X-Request-ID, and jittered retries."""
    active_breaker = breaker or llm_breaker
    if not active_breaker.allow_request():
        raise ServiceUnavailableError(f"Circuit '{active_breaker.name}' is OPEN")

    acquired = _bulkhead.acquire(timeout=2.0)
    if not acquired:
        raise ServiceUnavailableError(f"Bulkhead saturated for '{active_breaker.name}'")

    req_timeout = timeout or settings.NVIDIA_TIMEOUT
    retries = settings.NVIDIA_MAX_RETRIES if max_retries is None else max_retries
    hdrs = dict(headers)
    hdrs.setdefault("X-Request-ID", request_id_var.get("-"))
    do_post = post_fn or httpx.post

    last_err: Exception | None = None
    op_start = time.perf_counter()
    try:
        client_timeout = httpx.Timeout(connect=5.0, read=float(req_timeout), write=10.0, pool=5.0)
        for attempt in range(retries + 1):
            try:
                resp = do_post(url, json=payload, headers=hdrs, timeout=client_timeout)
                if resp.status_code in RETRYABLE_STATUS_CODES and attempt < retries:
                    wait = float(resp.headers.get("Retry-After", 0) or 0) or (
                        0.5 * (2**attempt) + secrets.SystemRandom().uniform(0, 0.3)
                    )
                    logger.warning(
                        "Transient HTTP %d from %s (attempt %d/%d), retrying in %.2fs",
                        resp.status_code,
                        active_breaker.name,
                        attempt + 1,
                        retries + 1,
                        min(wait, 10.0),
                        extra={"circuit": active_breaker.name, "status": resp.status_code},
                    )
                    time.sleep(min(wait, 10.0))
                    continue
                resp.raise_for_status()
                active_breaker.record_success()
                AI_REQ_TOTAL.labels(circuit=active_breaker.name, outcome="ok").inc()
                AI_REQ_DUR.labels(circuit=active_breaker.name).observe(time.perf_counter() - op_start)
                return resp.json()
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                if 400 <= status < 500 and status not in RETRYABLE_STATUS_CODES:
                    # Permanent client/auth/validation error (e.g. 400/401/403/404/422): do not retry or trip breaker
                    AI_REQ_TOTAL.labels(circuit=active_breaker.name, outcome="client_error").inc()
                    raise
                last_err = exc
                if status not in RETRYABLE_STATUS_CODES or attempt >= retries:
                    break
            except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPError) as exc:
                last_err = exc
                logger.warning(
                    "Network error from %s (attempt %d/%d): %s",
                    active_breaker.name,
                    attempt + 1,
                    retries + 1,
                    type(exc).__name__,
                    extra={"circuit": active_breaker.name},
                )
                if attempt >= retries:
                    break
            time.sleep(0.5 * (2**attempt) + secrets.SystemRandom().uniform(0, 0.2))

        active_breaker.record_failure()
        AI_REQ_TOTAL.labels(circuit=active_breaker.name, outcome="error").inc()
        AI_REQ_DUR.labels(circuit=active_breaker.name).observe(time.perf_counter() - op_start)
        raise ServiceUnavailableError(f"{active_breaker.name} request failed: {last_err}") from last_err
    finally:
        _bulkhead.release()


def llm_fallback_response() -> dict[str, Any]:
    logger.warning("LLM unavailable, returning degraded fallback")
    return {
        "answer": "",
        "abstained": True,
        "limitations": ["LLM service temporarily unavailable (degraded fallback)"],
    }


def embedding_fallback(dimension: int | None = None) -> list[float]:
    logger.warning("Embedding service unavailable, returning zero fallback vector")
    return [0.0] * (dimension or int(settings.EMBED_DIM))


def reranker_fallback(ranked: list[dict[str, Any]]) -> list[dict[str, Any]]:
    logger.warning("Reranker unavailable, returning base-ranked results")
    return ranked


def check_circuit_health() -> dict[str, Any]:
    return {
        "llm_circuit": llm_breaker.snapshot(),
        "embedding_circuit": embedding_breaker.snapshot(),
        "reranker_circuit": reranker_breaker.snapshot(),
    }
