"""Prometheus application metrics (HTTP RED metrics, cache hits/misses, circuit breakers, outbox)."""
from prometheus_client import Counter, Gauge, Histogram

HTTP_REQ = Counter("financeai_http_requests_total", "Total HTTP requests", ["method", "route", "status"])
HTTP_DUR = Histogram("financeai_http_request_duration_seconds", "HTTP request latency in seconds", ["method", "route"])
OUTBOX_PENDING = Gauge("financeai_outbox_events_pending", "Pending outbox events")
OUTBOX_PROCESSED = Counter("financeai_outbox_events_processed_total", "Processed outbox events")
ACTIVITY = Counter("financeai_activity_events_persisted_total", "Persisted activity events")
AUDIT_OK = Gauge("financeai_audit_last_verified_sequence", "Last verified audit sequence")
CACHE_HITS = Counter("financeai_cache_hits_total", "Application cache hits", ["namespace"])
CACHE_MISSES = Counter("financeai_cache_misses_total", "Application cache misses", ["namespace"])
CIRCUIT_OPEN = Gauge("financeai_circuit_breaker_open", "Circuit breaker open state (1=open, 0=closed/half)", ["circuit"])
CIRCUIT_FAILURES = Counter("financeai_circuit_breaker_failures_total", "Circuit breaker recorded failures", ["circuit"])
AI_REQ_TOTAL = Counter("financeai_ai_requests_total", "AI provider requests by circuit and outcome", ["circuit", "outcome"])
AI_REQ_DUR = Histogram("financeai_ai_request_duration_seconds", "AI provider request latency in seconds", ["circuit"])
RETRIEVAL_DUR = Histogram("financeai_retrieval_duration_seconds", "Retrieval latency in seconds", ["mode"])
AUTH_FAILURES = Counter("financeai_auth_failures_total", "Authentication failures", ["reason"])
RATE_LIMIT_HITS = Counter("financeai_rate_limit_blocked_total", "Requests blocked by rate limiter", ["scope"])
DB_POOL_IN_USE = Gauge("financeai_db_pool_checked_out", "Database connections checked out from SQLAlchemy pool")
DB_UP = Gauge("financeai_db_up", "Database connectivity status (1=up, 0=down)")


def exposition(db):
    from prometheus_client import REGISTRY, generate_latest
    from sqlalchemy import text
    from sqlalchemy.exc import SQLAlchemyError

    from app.core.database import engine
    from app.models import OutboxEvent

    OUTBOX_PENDING.set(db.query(OutboxEvent).filter(OutboxEvent.processing_status == "pending").count())
    checkedout_fn = getattr(engine.pool, "checkedout", None)
    if callable(checkedout_fn):
        DB_POOL_IN_USE.set(float(checkedout_fn()))
    try:
        db.execute(text("SELECT 1"))
        DB_UP.set(1.0)
    except SQLAlchemyError:
        DB_UP.set(0.0)
    return generate_latest(REGISTRY).decode()
