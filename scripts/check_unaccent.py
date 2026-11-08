import subprocess
for sql in ["SELECT count(*) FROM document_chunks WHERE to_tsvector('simple', immutable_unaccent(content)) @@ plainto_tsquery('simple', immutable_unaccent('tresorerie'))",
            "SELECT count(*) FROM document_chunks WHERE to_tsvector('simple', content) @@ plainto_tsquery('simple', 'tresorerie')",
            "SELECT indexname FROM pg_indexes WHERE tablename='document_chunks' AND indexname='idx_chunks_fts_unaccent'"]:
    cmd = 'docker exec -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres psql -U hiravo_owner -d financeai_staging -At -c "' + sql + '"'
    p = subprocess.run(["wsl", "bash", "-lc", cmd], capture_output=True, text=True)
    print(p.stdout[:600], p.stderr[:200])
