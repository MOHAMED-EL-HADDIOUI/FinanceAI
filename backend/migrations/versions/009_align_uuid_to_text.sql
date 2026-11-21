-- 009: Upgrade path for legacy databases created with older 001_initial.sql (uuid PKs -> text PKs matching ORM)
DO $$
DECLARE
  rec record;
BEGIN
  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema = 'public' AND table_name = 'users' AND column_name = 'id' AND data_type = 'uuid'
  ) THEN
    DROP VIEW IF EXISTS temporal_quarantine;

    ALTER TABLE document_chunks DROP CONSTRAINT IF EXISTS document_chunks_document_id_fkey;
    ALTER TABLE conversations DROP CONSTRAINT IF EXISTS conversations_user_id_fkey;
    ALTER TABLE messages DROP CONSTRAINT IF EXISTS messages_conversation_id_fkey;
    ALTER TABLE user_sessions DROP CONSTRAINT IF EXISTS user_sessions_user_id_fkey;

    FOR rec IN
      SELECT table_name, column_name
      FROM information_schema.columns
      WHERE table_schema = 'public'
        AND data_type = 'uuid'
      ORDER BY table_name, column_name
    LOOP
      EXECUTE format('ALTER TABLE %I ALTER COLUMN %I DROP DEFAULT', rec.table_name, rec.column_name);
      EXECUTE format('ALTER TABLE %I ALTER COLUMN %I TYPE text USING %I::text', rec.table_name, rec.column_name, rec.column_name);
    END LOOP;

    ALTER TABLE document_chunks ADD CONSTRAINT document_chunks_document_id_fkey FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE;
    ALTER TABLE conversations ADD CONSTRAINT conversations_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(id);
    ALTER TABLE messages ADD CONSTRAINT messages_conversation_id_fkey FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE;
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='public' AND table_name='user_sessions' AND column_name='user_id') THEN
      ALTER TABLE user_sessions ADD CONSTRAINT user_sessions_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
    END IF;

    CREATE OR REPLACE VIEW temporal_quarantine AS
      SELECT id, title, effective_start, effective_end FROM documents
      WHERE (effective_start <> '' AND effective_start_ts IS NULL AND effective_start !~ '^\d{4}-\d{2}-\d{2}$')
         OR (effective_end <> '' AND effective_end_ts IS NULL AND effective_end !~ '^\d{4}-\d{2}-\d{2}$');
  END IF;
END $$;
