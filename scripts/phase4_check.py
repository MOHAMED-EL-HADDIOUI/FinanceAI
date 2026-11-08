import subprocess
Q = [
    "SELECT column_name, data_type FROM information_schema.columns WHERE table_name='document_chunks' ORDER BY ordinal_position",
    "SELECT indexname, indexdef FROM pg_indexes WHERE tablename='document_chunks'",
]
for sql in Q:
    cmd = 'docker exec -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres psql -U hiravo_owner -d financeai_test -At -c "' + sql + '"'
    p = subprocess.run(["wsl", "bash", "-lc", cmd], capture_output=True, text=True)
    print(p.stdout[:2000]); print("err:", p.stderr[:300])
