-- 008: System Design Compliance (idempotency_keys, retry backoff columns, hot-path indexes)
CREATE TABLE IF NOT EXISTS idempotency_keys (
    key VARCHAR(255) PRIMARY KEY,
    response_body TEXT NOT NULL,
    status_code INTEGER NOT NULL DEFAULT 200,
    request_path VARCHAR(500) NOT NULL,
    request_method VARCHAR(10) NOT NULL,
    user_id VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_idempotency_expires_at ON idempotency_keys(expires_at);

ALTER TABLE ingestion_jobs ADD COLUMN IF NOT EXISTS next_attempt_at TIMESTAMPTZ;
ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS next_attempt_at TIMESTAMPTZ;

-- Hot-path covering indexes (idempotent)
CREATE INDEX IF NOT EXISTS idx_documents_checksum ON documents(checksum);
CREATE INDEX IF NOT EXISTS idx_chunks_doc_idx ON document_chunks(document_id, chunk_index);
CREATE INDEX IF NOT EXISTS idx_chunks_emb_model ON document_chunks(embedding_model);
CREATE INDEX IF NOT EXISTS idx_conversations_user ON conversations(user_id);
CREATE INDEX IF NOT EXISTS idx_messages_conv_created ON messages(conversation_id, created_at);
CREATE INDEX IF NOT EXISTS idx_review_doc_rev ON review_assignments(document_id, reviewer_id);
CREATE INDEX IF NOT EXISTS idx_activity_actor_occurred ON user_activity_events(actor_user_id, occurred_at);
CREATE INDEX IF NOT EXISTS idx_audit_seq ON audit_events(sequence_number);
CREATE INDEX IF NOT EXISTS idx_user_sessions_refresh_hash ON user_sessions(refresh_hash);
CREATE INDEX IF NOT EXISTS idx_ingestion_status_created ON ingestion_jobs(status, created_at);
CREATE INDEX IF NOT EXISTS idx_outbox_status_created ON event_outbox(processing_status, created_at);
CREATE INDEX IF NOT EXISTS idx_outbox_event_id ON event_outbox(event_id);
