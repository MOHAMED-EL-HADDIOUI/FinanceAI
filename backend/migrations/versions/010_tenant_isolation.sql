-- 010: Multi-tenant isolation columns & composite indexes (backward-compatible DEFAULT 'default')
ALTER TABLE users ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'default';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'default';
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'default';
ALTER TABLE conversations ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'default';
ALTER TABLE ingestion_jobs ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'default';
ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'default';
ALTER TABLE user_activity_events ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'default';
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'default';
ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'default';
ALTER TABLE answer_feedback ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'default';
ALTER TABLE idempotency_keys ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'default';

CREATE INDEX IF NOT EXISTS idx_users_tenant ON users(tenant_id);
CREATE INDEX IF NOT EXISTS idx_documents_tenant_lifecycle ON documents(tenant_id, lifecycle_status, processing_status);
CREATE INDEX IF NOT EXISTS idx_chunks_tenant_model ON document_chunks(tenant_id, embedding_model);
CREATE INDEX IF NOT EXISTS idx_conversations_tenant_user ON conversations(tenant_id, user_id);
CREATE INDEX IF NOT EXISTS idx_ingestion_tenant_doc ON ingestion_jobs(tenant_id, document_id);
CREATE INDEX IF NOT EXISTS idx_outbox_tenant_status ON event_outbox(tenant_id, processing_status);
CREATE INDEX IF NOT EXISTS idx_activity_tenant_actor ON user_activity_events(tenant_id, actor_user_id, occurred_at);
CREATE INDEX IF NOT EXISTS idx_audit_tenant_seq ON audit_events(tenant_id, sequence_number);

-- Down: drop indexes and tenant_id columns if rolling back on isolated environment.
