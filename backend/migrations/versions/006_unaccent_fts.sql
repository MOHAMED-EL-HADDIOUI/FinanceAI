-- 006: accent-insensitive FTS (unaccent). Original content preserved; only index/query normalize.
CREATE EXTENSION IF NOT EXISTS unaccent;
-- Documented immutable wrapper (fixed 'unaccent' dictionary; caveat: dictionary changes require reindex)
CREATE OR REPLACE FUNCTION immutable_unaccent(text) RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$ SELECT public.unaccent($1) $$;
-- Expression GIN index over unaccented FTS (original text preserved untouched)
CREATE INDEX IF NOT EXISTS idx_chunks_fts_unaccent ON document_chunks USING GIN (to_tsvector('simple', immutable_unaccent(content)));
-- Down: DROP INDEX idx_chunks_fts_unaccent;
