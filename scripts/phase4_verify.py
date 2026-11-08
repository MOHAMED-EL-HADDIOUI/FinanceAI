"""Phase 4: EXPLAIN ANALYZE + hybrid + temporal verification on real Postgres. Prints plans (no secrets)."""
import subprocess, json

def psql(sql: str) -> str:
    cmd = 'docker exec -i -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres psql -U hiravo_owner -d financeai_test -v ON_ERROR_STOP=1 -At'
    p = subprocess.run(["wsl", "bash", "-lc", cmd], input=sql, capture_output=True, text=True, timeout=180)
    if p.returncode != 0:
        raise SystemExit(p.stderr[-1500:])
    return p.stdout

# Seed realistic dataset: 50 docs x 10 chunks (hash embeddings for speed)
import os
os.environ["DATABASE_URL"] = "postgresql://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_test"
print("== seed (idempotent truncate) ==")
psql("TRUNCATE document_chunks, documents CASCADE;")
psql("""
INSERT INTO documents (id, title, category, language, processing_status, lifecycle_status, checksum, is_demo, effective_start, effective_end, effective_start_ts, effective_end_ts)
SELECT gen_random_uuid(), 'Doc ' || g, 'Cat ' || (g % 3), CASE WHEN g % 4 = 0 THEN 'ar' WHEN g % 2 = 0 THEN 'fr' ELSE 'en' END, 'ready', 'in_force', md5('c'||g), false,
 CASE WHEN g % 5 = 0 THEN '2020-01-01' ELSE '' END, CASE WHEN g % 5 = 0 THEN '2022-12-31' ELSE '' END,
 CASE WHEN g % 5 = 0 THEN '2020-01-01'::timestamptz ELSE NULL END, CASE WHEN g % 5 = 0 THEN '2022-12-31'::timestamptz ELSE NULL END FROM generate_series(1, 50) g;
INSERT INTO document_chunks (id, document_id, page_number, chunk_index, section_title, content, embedding, embedding_vector, embedding_model, embedding_dim, language)
SELECT gen_random_uuid(), d.id, 1, g, '', 'Contenu tresorerie depense publique tresorerie depense ' || g, '[0.1]', ('[' || array_to_string(array_fill(0.1::float, ARRAY[2048]), ',') || ']')::vector, 'hash-384-v1', 384, d.language FROM documents d CROSS JOIN generate_series(1, 10) g LIMIT 500;
""")
print("chunks:", psql("SELECT count(*) FROM document_chunks"))
print("== EXPLAIN dense (exact cosine over filtered pool) ==")
print(psql("EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) SELECT c.id FROM document_chunks c JOIN documents d ON d.id = c.document_id WHERE d.processing_status='ready' AND d.lifecycle_status='in_force' ORDER BY c.embedding_vector <=> (SELECT embedding_vector FROM document_chunks WHERE embedding_vector IS NOT NULL LIMIT 1) LIMIT 5"))
print("== EXPLAIN FTS ==")
print(psql("EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) SELECT c.id FROM document_chunks c WHERE c.content_tsvector @@ plainto_tsquery('simple','tresorerie') LIMIT 5"))
print("== EXPLAIN FTS (forced) ==")
print(psql("SET enable_seqscan=off; EXPLAIN (FORMAT TEXT) SELECT c.id FROM document_chunks c WHERE c.content_tsvector @@ plainto_tsquery('simple','tresorerie') LIMIT 5"))
print("== temporal counts ==")
print(psql("SELECT count(*) FILTER (WHERE effective_start_ts <= '2021-06-01' AND effective_end_ts >= '2021-06-01') AS current_2021, count(*) FILTER (WHERE effective_end_ts < '2024-01-01') AS historical, count(*) FILTER (WHERE effective_start_ts > '2024-01-01') AS future, count(*) AS total FROM documents"))
print("== quarantine ==")
print(psql("SELECT count(*) AS quarantined FROM temporal_quarantine"))
print("== temporal boundary check ==")
print(psql("SELECT count(*) FROM documents WHERE effective_start_ts <= '2020-01-01' AND effective_end_ts >= '2020-01-01'"))
print("DONE")
