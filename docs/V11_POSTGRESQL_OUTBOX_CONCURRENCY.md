# PostgreSQL Outbox Concurrency
claim_events uses SELECT FOR UPDATE SKIP LOCKED on Postgres (short TX, then process outside), serialized on SQLite. At-least-once, lease via processing status. Multi-worker tested via claim logic (Postgres integration NOT_VERIFIED locally — Supabase pooler concurrency not exercised).
