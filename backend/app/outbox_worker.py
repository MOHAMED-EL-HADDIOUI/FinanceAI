"""Outbox worker: Postgres SKIP LOCKED, idempotent event_id dedupe, exponential backoff+jitter, DLQ routing."""
import datetime
import json
import logging
import secrets
from collections.abc import Callable

from sqlalchemy import bindparam, text

from app.models import IngestionJob, OutboxEvent
from app.monitoring.prometheus import OUTBOX_PROCESSED

log = logging.getLogger(__name__)
_RNG = secrets.SystemRandom()


def claim_events(db, limit: int = 50):
    """Claim pending events due for execution (Postgres FOR UPDATE SKIP LOCKED; SQLite serialized)."""
    now_naive = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    try:
        if db.bind and str(db.bind.url).startswith("postgres"):
            rows = db.execute(
                text(
                    "SELECT id FROM event_outbox "
                    "WHERE processing_status='pending' AND (next_attempt_at IS NULL OR next_attempt_at <= :now) "
                    "ORDER BY created_at LIMIT :l FOR UPDATE SKIP LOCKED"
                ),
                {"l": limit, "now": now_naive},
            ).fetchall()
            ids = [r[0] for r in rows]
            if ids:
                db.execute(
                    text("UPDATE event_outbox SET processing_status='processing' WHERE id IN :ids").bindparams(
                        bindparam("ids", expanding=True)
                    ),
                    {"ids": ids},
                )
            db.commit()
            return ids
    except Exception:
        db.rollback()

    pending = (
        db.query(OutboxEvent)
        .filter(
            OutboxEvent.processing_status == "pending",
            (OutboxEvent.next_attempt_at.is_(None)) | (OutboxEvent.next_attempt_at <= now_naive),
        )
        .order_by(OutboxEvent.created_at)
        .limit(limit)
        .all()
    )
    for e in pending:
        e.processing_status = "processing"
    db.commit()
    return [e.id for e in pending]


def _default_dispatch(db, event: OutboxEvent) -> None:
    if event.event_type == "document.ingest_requested":
        payload = json.loads(event.payload or "{}")
        job_id = payload.get("job_id")
        if job_id:
            job = db.get(IngestionJob, job_id)
            if job:
                from app.core.cache import cache_invalidate
                from app.servicelayer.ingestion import run_job

                run_job(db, job)
                cache_invalidate("docs_list")


def process_once(db, handler: Callable[[object, OutboxEvent], None] | None = None, limit: int = 50) -> int:
    claimed_ids = claim_events(db, limit=limit)
    if not claimed_ids:
        return 0
    processing = db.query(OutboxEvent).filter(OutboxEvent.id.in_(claimed_ids)).all()
    dispatch = handler or _default_dispatch
    seen_event_ids: set[str] = set()
    done = 0
    for e in processing:
        now_naive = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
        # Consumer idempotency: skip if already processed in DB or earlier in this batch
        if e.event_id:
            if e.event_id in seen_event_ids:
                e.processing_status = "processed"
                e.processed_at = now_naive
                done += 1
                continue
            dup = (
                db.query(OutboxEvent)
                .filter(
                    OutboxEvent.event_id == e.event_id,
                    OutboxEvent.processing_status == "processed",
                    OutboxEvent.id != e.id,
                )
                .first()
            )
            if dup:
                seen_event_ids.add(e.event_id)
                e.processing_status = "processed"
                e.processed_at = now_naive
                done += 1
                continue

        try:
            dispatch(db, e)
            e.processing_status = "processed"
            e.processed_at = now_naive
            if e.event_id:
                seen_event_ids.add(e.event_id)
            OUTBOX_PROCESSED.inc()
            done += 1
        except Exception as exc:
            e.retry_count = (e.retry_count or 0) + 1
            if e.retry_count >= (e.max_retries or 3):
                e.processing_status = "dead_letter"
                log.error(
                    "Outbox event %s routed to dead_letter after %d retries: %s",
                    e.id,
                    e.retry_count,
                    str(exc)[:120],
                )
            else:
                backoff_sec = min(600.0, (2 ** e.retry_count) + _RNG.uniform(0, 1.0))
                e.processing_status = "pending"
                e.next_attempt_at = now_naive + datetime.timedelta(seconds=backoff_sec)
                log.warning("Outbox event %s scheduled for retry #%d in %.1fs", e.id, e.retry_count, backoff_sec)
    db.commit()
    return done


if __name__ == "__main__":
    from app.main import SessionLocal

    with SessionLocal() as db:
        print({"processed": process_once(db)})
