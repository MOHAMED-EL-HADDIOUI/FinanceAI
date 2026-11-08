-- 002: auth lockout, sessions refresh, ingestion jobs, lifecycle + pgvector/FTS (preserve data)
ALTER TABLE users ADD COLUMN IF NOT EXISTS failed_attempts integer NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS locked_until timestamptz;
ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS refresh_hash text DEFAULT '';
ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS expires_at timestamptz;
CREATE INDEX IF NOT EXISTS idx_user_sessions_user ON user_sessions(user_id);
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name='ingestion_jobs') THEN
    CREATE TABLE ingestion_jobs (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), document_id text NOT NULL, status text DEFAULT 'pending', progress int DEFAULT 0, failure_reason text DEFAULT '', retry_count int DEFAULT 0, max_retries int DEFAULT 3, created_at timestamptz DEFAULT now(), processed_at timestamptz);
    CREATE INDEX idx_ingestion_doc ON ingestion_jobs(document_id);
  END IF;
END $$;
ALTER TABLE documents ADD COLUMN IF NOT EXISTS lifecycle_status text DEFAULT 'draft';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS version text DEFAULT '1';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS effective_start text DEFAULT '';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS effective_end text DEFAULT '';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS validated_by text DEFAULT '';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS validated_at text DEFAULT '';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS supersedes_id text DEFAULT '';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS issuing_institution text DEFAULT '';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS uploaded_by text DEFAULT '';
CREATE INDEX IF NOT EXISTS idx_documents_lifecycle ON documents(lifecycle_status, processing_status);
CREATE EXTENSION IF NOT EXISTS vector;
-- FTS + vector columns (idempotent; dim validated by app against provider)
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS embedding tsvector GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED;
CREATE INDEX IF NOT EXISTS idx_chunks_fts ON document_chunks USING GIN (embedding);
-- HNSW index is created after first embedding column exists (vector(1536) placeholder; app validates dim).
-- Down: drop the above indexes/columns/tables.
