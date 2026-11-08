"""Phase 4: real Postgres/pgvector validation via WSL Docker daemon (no secrets printed)."""
import os, subprocess, json, textwrap

PSQL = ["wsl", "bash", "-lc"]

def run(sql: str) -> str:
    cmd = f"docker exec -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres psql -U hiravo_owner -d financeai_test -At -c \"{sql}\""
    out = subprocess.run(PSQL + [cmd], capture_output=True, text=True, timeout=120)
    return (out.stdout or "") + (out.stderr or "")

def psql(sql: str) -> None:
    cmd = f"docker exec -i -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres psql -U hiravo_owner -d financeai_test -v ON_ERROR_STOP=1"
    p = subprocess.run(PSQL + [cmd], input=sql, capture_output=True, text=True, timeout=180)
    print(p.stdout[-2000:] + p.stderr[-2000:])
    if p.returncode != 0:
        raise SystemExit(f"FAIL: {p.returncode}")

os.makedirs("scripts", exist_ok=True)
print("== create test database ==")
subprocess.run(PSQL + ["docker exec -e PGPASSWORD=CHANGE-ME-owner-password hiravo-postgres psql -U hiravo_owner -d postgres -c \"CREATE DATABASE financeai_test\""], capture_output=True, text=True)

base = "backend/migrations/versions"
for f in ["001_initial.sql", "002_auth_ingestion_pgvector.sql", "003_temporal_typed.sql"]:
    print(f"== apply {f} ==")
    if f.startswith("002"):
        # 001 is minimal; bootstrap full model schema first (fresh-install path), then apply enrichment
        print("== bootstrap model schema (SQLAlchemy via Windows localhost:5432) ==")
        env = dict(os.environ); env["DATABASE_URL"] = "postgresql://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_test"; env["EMBEDDING_PROVIDER"] = "hash"; env["LLM_PROVIDER"] = "none"
        r = subprocess.run(["python", "-c", "from app.main import init_db; init_db()"], capture_output=True, text=True, timeout=180, cwd="backend", env=env)
        print(r.stdout[-500:] + r.stderr[-1000:])
    psql(open(f"{base}/{f}").read())

print("== extensions =="); print(run("SELECT extname, extversion FROM pg_extension WHERE extname='vector'"))
print("== tables count =="); print(run("SELECT count(*) FROM pg_tables WHERE schemaname='public'"))
print("== tables =="); print(run("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1"))
print("== temporal cols =="); print(run("SELECT column_name, data_type FROM information_schema.columns WHERE table_name='documents' AND column_name LIKE 'effective%'"))
print("== version =="); print(run("SELECT version()"))
print("== FTS check =="); print(run("SELECT to_tsvector('simple','finance treasury') @@ plainto_tsquery('simple','treasury')"))
print("== pytest (inside WSL) ==")
pytest_cmd = "cd /mnt/c/Users/asus/OneDrive/Desktop/FinanceAI/backend && PYTHONPATH=. TEST_PG_URL=postgresql://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_test REQUIRE_PG_TESTS=1 EMBEDDING_PROVIDER=hash LLM_PROVIDER=none python3 -m pytest tests/test_pg_integration.py -q -p no:warnings"
p = subprocess.run(PSQL + [pytest_cmd], capture_output=True, text=True, timeout=300)
print(p.stdout[-3000:] + p.stderr[-2000:])
print("DONE")
