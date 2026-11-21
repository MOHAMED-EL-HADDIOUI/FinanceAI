-- 011: pgvector halfvec(2048) HNSW expression index for sub-10ms scalable ANN retrieval
-- pgvector caps full-precision `vector` HNSW at 2000 dims; `halfvec` supports up to 4000 dims.
-- Preserving `embedding_vector vector(2048)` enables two-stage ANN candidate fetch + exact cosine re-score.
CREATE INDEX IF NOT EXISTS idx_chunks_embedding_halfvec_hnsw
ON document_chunks
USING hnsw ((embedding_vector::halfvec(2048)) halfvec_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Down: DROP INDEX IF EXISTS idx_chunks_embedding_halfvec_hnsw;
