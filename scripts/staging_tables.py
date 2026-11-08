import subprocess
for sql in ["SELECT count(*) FROM pg_tables WHERE schemaname='public'", "SELECT column_name, data_type FROM information_schema.columns WHERE table_name='document_chunks' ORDER BY ordinal_position"]:
    cmd = 'docker exec -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres psql -U hiravo_owner -d financeai_staging -At -c "' + sql + '"'
    p = subprocess.run(["wsl", "bash", "-lc", cmd], capture_output=True, text=True)
    print(p.stdout[:1200]); print("err:", p.stderr[:200])
