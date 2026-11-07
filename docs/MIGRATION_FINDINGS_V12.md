# Migration Findings (STEP 0 — real DB, no changes made)
Tables: 14 (users 3, documents 5, document_chunks 5, conversations 7, messages 10, answer_feedback 2, audit_events 0, audit_logs 18, user_activity_events 0, user_sessions 0, review_assignments 0, source_verifications 0, lifecycle_events 0, event_outbox 0)
pgvector: available + installed 0.8.2 ✓
Embeddings: all 2048-dim, parse as JSON vectors ✓ (single dim — safe to convert to vector(2048))
Varchar UUID validity: 0 invalid in all checked columns (empty tables or valid UUIDs)
Orphans: 0 chunks/docs, 0 messages/conv, 0 conv/users
Constraints: only PKs + users_email unique; no FKs, no NOT NULL beyond PKs, no RLS policies found, no triggers
Timestamps: timestamp without tz, no defaults
Migration plan (staged, idempotent, each with rollback + verification):
001_backup: CREATE TABLE backup_documents/chunks/messages/audit_logs AS SELECT *
002_types: convert ids->uuid (USING ::uuid), timestamps->timestamptz, documents dates->date, version->int (needs data check: versions are '1' strings — safe cast), validated_by/uploaded_by/supersedes_id->uuid (empty strings -> NULL first)
003_constraints: CHECK enums, NOT NULL, UNIQUE (checksum nullable unique, document chunks (document_id,chunk_index), feedback (user_id,message_id)), FKs with CASCADE/RESTRICT, NOT VALID+VALIDATE
004_rag: embedding text->vector(2048) via new column + swap, HNSW cosine index, tsvector GIN, message_citations table + migrate JSON citations
005_audit: migrate audit_logs->audit_events, drop audit_logs (after backup), sequence for sequence_number, metadata/ip/request_id, append-only trigger, verify_chain function; activity vs audit: KEEP SEPARATE (activity=usage analytics, audit=security state changes — different retention)
006_indexes_housekeeping: FK/filter indexes, updated_at+trigger, deleted_at soft delete, RLS enable + policies (profiles table recommended if Supabase Auth adopted — not now)
Risks/decisions needed: version int cast (OK '1'), empty-string uuids -> NULL, checksum unique (5 docs distinct? verify), RLS policies need Supabase Auth confirmation, embedding vector(2048) fixed dim locks model — future model change requires new column.
