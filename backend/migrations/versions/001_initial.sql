-- 001: Authoritative initial PostgreSQL schema aligned with app/models.py (TEXT/VARCHAR keys matching ORM)
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS users (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    email text UNIQUE NOT NULL,
    password_hash text NOT NULL,
    role text NOT NULL DEFAULT 'USER',
    failed_attempts integer NOT NULL DEFAULT 0,
    locked_until timestamptz,
    created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS documents (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    title text NOT NULL,
    category text DEFAULT 'Documentation administrative',
    language text DEFAULT 'fr',
    processing_status text DEFAULT 'pending',
    checksum text DEFAULT '',
    source_url text DEFAULT '',
    reference_number text DEFAULT '',
    publication_date text DEFAULT '',
    is_demo boolean DEFAULT false,
    lifecycle_status text DEFAULT 'draft',
    version text DEFAULT '1',
    effective_start text DEFAULT '',
    effective_end text DEFAULT '',
    effective_start_ts timestamptz,
    effective_end_ts timestamptz,
    validated_by text DEFAULT '',
    validated_at text DEFAULT '',
    supersedes_id text DEFAULT '',
    issuing_institution text DEFAULT '',
    uploaded_by text DEFAULT '',
    content text DEFAULT '',
    created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS document_chunks (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    document_id text NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page_number int DEFAULT 1,
    chunk_index int DEFAULT 0,
    section_title text DEFAULT '',
    content text NOT NULL DEFAULT '',
    embedding text DEFAULT '',
    embedding_model text DEFAULT 'hash-384-v1',
    embedding_dim int DEFAULT 384,
    language text DEFAULT 'fr',
    content_hash text DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_chunks_document ON document_chunks(document_id);

CREATE TABLE IF NOT EXISTS conversations (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    user_id text NOT NULL REFERENCES users(id),
    title text DEFAULT 'Nouvelle conversation',
    created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS messages (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    conversation_id text NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role text NOT NULL,
    content text NOT NULL DEFAULT '',
    language text DEFAULT 'fr',
    confidence double precision DEFAULT 0,
    abstained boolean DEFAULT false,
    citations text DEFAULT '[]',
    created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    user_id text DEFAULT '',
    action text NOT NULL,
    detail text DEFAULT '',
    created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS answer_feedback (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    user_id text DEFAULT '',
    message_id text DEFAULT '',
    category text DEFAULT 'helpful',
    comment text DEFAULT '',
    review_status text DEFAULT 'open',
    created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS lifecycle_events (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    document_id text DEFAULT '',
    actor text DEFAULT '',
    action text NOT NULL,
    prev_state text DEFAULT '',
    new_state text DEFAULT '',
    created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS review_assignments (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    document_id text DEFAULT '',
    reviewer_id text DEFAULT '',
    assigned_by text DEFAULT '',
    status text DEFAULT 'assigned',
    created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS source_verifications (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    document_id text DEFAULT '',
    source_url text DEFAULT '',
    issuing_institution text DEFAULT '',
    source_classification text DEFAULT 'SYNTHETIC_DEMONSTRATION',
    verification_status text DEFAULT 'PENDING',
    verified_by text DEFAULT '',
    verification_notes text DEFAULT '',
    created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS user_activity_events (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    event_type text DEFAULT '',
    event_category text DEFAULT '',
    action text DEFAULT '',
    actor_user_id text DEFAULT '',
    actor_role text DEFAULT '',
    resource_type text DEFAULT '',
    resource_id text DEFAULT '',
    outcome text DEFAULT 'SUCCESS',
    occurred_at timestamptz DEFAULT now(),
    meta text DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS audit_events (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    sequence_number integer DEFAULT 0,
    actor_user_id text DEFAULT '',
    actor_role text DEFAULT '',
    action text NOT NULL,
    resource_type text DEFAULT '',
    resource_id text DEFAULT '',
    outcome text DEFAULT 'SUCCESS',
    previous_hash text DEFAULT '',
    event_hash text DEFAULT '',
    occurred_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS user_sessions (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    user_id text DEFAULT '',
    status text DEFAULT 'active',
    jti text DEFAULT '',
    refresh_hash text DEFAULT '',
    expires_at timestamptz,
    started_at timestamptz DEFAULT now(),
    ended_at timestamptz,
    revoked_at timestamptz
);

CREATE TABLE IF NOT EXISTS ingestion_jobs (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    document_id text DEFAULT '',
    status text DEFAULT 'pending',
    progress integer DEFAULT 0,
    failure_reason text DEFAULT '',
    retry_count integer DEFAULT 0,
    max_retries integer DEFAULT 3,
    next_attempt_at timestamptz,
    created_at timestamptz DEFAULT now(),
    processed_at timestamptz
);

CREATE TABLE IF NOT EXISTS event_outbox (
    id text PRIMARY KEY DEFAULT gen_random_uuid()::text,
    event_id text DEFAULT '',
    event_type text DEFAULT '',
    payload text DEFAULT '{}',
    processing_status text DEFAULT 'pending',
    retry_count integer DEFAULT 0,
    max_retries integer DEFAULT 3,
    next_attempt_at timestamptz,
    created_at timestamptz DEFAULT now(),
    processed_at timestamptz
);
