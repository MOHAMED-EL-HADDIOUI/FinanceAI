-- 003: typed temporal validity columns (reversible; preserves legacy text + quarantines malformed)
ALTER TABLE documents ADD COLUMN IF NOT EXISTS effective_start_ts timestamptz;
ALTER TABLE documents ADD COLUMN IF NOT EXISTS effective_end_ts timestamptz;
-- Safe conversion: parse ISO dates only; malformed stay NULL and are flagged for quarantine review
UPDATE documents SET effective_start_ts = NULLIF(effective_start, '')::date::timestamptz
  WHERE effective_start ~ '^\d{4}-\d{2}-\d{2}$' AND effective_start_ts IS NULL;
UPDATE documents SET effective_end_ts = NULLIF(effective_end, '')::date::timestamptz
  WHERE effective_end ~ '^\d{4}-\d{2}-\d{2}$' AND effective_end_ts IS NULL;
CREATE INDEX IF NOT EXISTS idx_documents_temporal ON documents (effective_start_ts, effective_end_ts);
-- Quarantine view: legacy values present but unparseable (never silently dropped)
CREATE OR REPLACE VIEW temporal_quarantine AS
  SELECT id, title, effective_start, effective_end FROM documents
  WHERE (effective_start <> '' AND effective_start_ts IS NULL AND effective_start !~ '^\d{4}-\d{2}-\d{2}$')
     OR (effective_end <> '' AND effective_end_ts IS NULL AND effective_end !~ '^\d{4}-\d{2}-\d{2}$');
-- Queries: boundaries are inclusive; NULL start = valid from beginning, NULL end = open-ended
-- Down: DROP VIEW IF EXISTS temporal_quarantine; DROP INDEX ...; ALTER TABLE documents DROP COLUMN effective_start_ts, effective_end_ts;
