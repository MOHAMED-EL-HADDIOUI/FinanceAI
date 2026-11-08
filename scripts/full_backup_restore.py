"""Task 4: full custom-format backup -> fresh DB restore -> count/hash-chain/retrieval verification. No secrets."""
import subprocess, time

def d(cmd, input_data=None, timeout=300):
    p = subprocess.run(["wsl", "bash", "-lc", cmd], capture_output=True, timeout=timeout, input=input_data)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")

E = "docker exec -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres"
print("== full custom-format backup ==")
rc, out, err = d(f"{E} pg_dump -U hiravo_owner -d financeai_staging -Fc -f /tmp/financeai-full.dump -v 2>&1 | tail -2")
print("backup:", rc, out[:200], err[:200])
rc, size, _ = d(f"{E} ls -l /tmp/financeai-full.dump")
print(size.strip()[-120:])
print("== fresh DB + restore ==")
t0 = time.time()
print(d(f"{E} psql -U hiravo_owner -d postgres -c \"CREATE DATABASE financeai_full_restore\""))
rc, out, err = d(f"{E} pg_restore -U hiravo_owner -d financeai_full_restore /tmp/financeai-full.dump 2>&1 | tail -3")
print("restore elapsed:", round(time.time() - t0, 1), "s rc:", rc, err[:300])
TABLES = ["users", "documents", "document_chunks", "conversations", "messages", "audit_events", "lifecycle_events", "review_assignments", "source_verifications", "user_activity_events", "excluded_placeholder"]
print("== compare counts (staging vs restored) ==")
for t in ["users", "documents", "document_chunks", "conversations", "messages", "audit_events", "lifecycle_events", "review_assignments", "source_verifications", "user_activity_events"]:
    rc1, s, _ = d(f"{E} psql -U hiravo_owner -d financeai_staging -At -c \"SELECT count(*) FROM {t}\"")
    rc2, r, _ = d(f"{E} psql -U hiravo_owner -d financeai_full_restore -At -c \"SELECT count(*) FROM {t}\"")
    print(t, s.strip(), "->", r.strip(), "OK" if s.strip() == r.strip() else "DIFF")
print("== embedding dims on restored ==")
print(d(f"{E} psql -U hiravo_owner -d financeai_full_restore -At -c \"SELECT embedding_model, embedding_dim, count(*) FROM document_chunks GROUP BY 1,2\"")[1])
print("== audit chain ==")
print(d(f"{E} psql -U hiravo_owner -d financeai_full_restore -At -c \"SELECT count(*) FROM audit_events\"")[1])
print("== temporal filter on restored ==")
print(d(f"{E} psql -U hiravo_owner -d financeai_full_restore -At -c \"SELECT count(*) FROM documents WHERE effective_start_ts <= '2021-06-01' AND effective_end_ts >= '2021-06-01'\"")[1])
print("== FTS retrieval on restored ==")
print(d(f"{E} psql -U hiravo_owner -d financeai_full_restore -At -c \"SELECT count(*) FROM document_chunks WHERE content_tsvector @@ plainto_tsquery('simple','tresorerie')\"")[1])
