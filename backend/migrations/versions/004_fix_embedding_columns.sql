-- 004: fix column collision from 001/002 drift: embedding(TEXT, model) vs embedding(tsvector, FTS)
-- 1. Rename tsvector column (idempotent)
DO $$ BEGIN
  IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='document_chunks' AND column_name='embedding' AND data_type='tsvector') THEN
    ALTER TABLE document_chunks RENAME COLUMN embedding TO content_tsvector;
  END IF;
END $$;
DROP INDEX IF EXISTS idx_chunks_fts;
CREATE INDEX idx_chunks_fts ON document_chunks USING GIN (content_tsvector);
-- 2. Add model TEXT column + pgvector column (dim validated by app against provider; 2048 = NVIDIA Nemotron-3.5-embed-1b)
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS embedding TEXT DEFAULT '';
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS embedding_dim INTEGER DEFAULT 0;
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='document_chunks' AND column_name='embedding_vector') THEN
    ALTER TABLE document_chunks ADD COLUMN embedding_vector vector(2048);
  END IF;
END $$;
-- NOTE: pgvector caps both HNSW and IVFFlat at 2000 dims; NVIDIA returns 2048 → no ANN index, exact cosine over filtered candidates (retrieval filters first, then ranks).
DROP INDEX IF EXISTS idx_chunks_embedding_hnsw;
DROP INDEX IF EXISTS idx_chunks_embedding_ivf;
CREATE INDEX IF NOT EXISTS idx_chunks_model ON document_chunks (embedding_model, embedding_dim);
CREATE INDEX IF NOT EXISTS idx_chunks_lang ON document_chunks (language);
-- content_tsvector is GENERATED from content (no manual backfill needed).
-- Down: DROP INDEX idx_chunks_embedding_hnsw, idx_chunks_model, idx_chunks_lang; ALTER TABLE DROP COLUMN embedding_vector, embedding, content_tsvector (data loss warning)
