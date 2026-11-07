# Outbox Architecture
event_outbox table (pending/processed/dead_letter, retry_count/max_retries, event_id unique). Worker app/outbox_worker.py process_once (at-least-once, idempotent by event_id, exponential backoff via retry_count). Audit primary in same transaction as business change; outbox for secondary processing. Delivery: at-least-once, NOT exactly-once.
