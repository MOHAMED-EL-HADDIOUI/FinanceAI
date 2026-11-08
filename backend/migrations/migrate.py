"""Versioned SQL migration runner: ordered, idempotent, state-tracked. Usage: python -m app.migrations.migrate
Reads backend/migrations/versions/*.sql in order; records in migration_state; requires backup ack in prod."""
import os, glob, hashlib, sys
import sqlalchemy

VERSION_DIR = os.path.join(os.path.dirname(__file__), "versions")

def ensure_state(conn):
    conn.execute(sqlalchemy.text("CREATE TABLE IF NOT EXISTS migration_state (version text PRIMARY KEY, checksum text, applied_at timestamptz NOT NULL DEFAULT now())"))

def pending(conn):
    ensure_state(conn)
    applied = {r[0] for r in conn.execute(sqlalchemy.text("SELECT version FROM migration_state")).fetchall()}
    files = sorted(glob.glob(os.path.join(VERSION_DIR, "*.sql")))
    return [(os.path.basename(f), f) for f in files if os.path.basename(f) not in applied]

def main():
    url = os.getenv("DATABASE_URL", "")
    if not url or url.startswith("sqlite"):
        print("migrate: DATABASE_URL must be PostgreSQL in this runner"); sys.exit(2)
    if os.getenv("ENV") == "production" and os.getenv("BACKUP_ACK") != "1":
        print("migrate: set BACKUP_ACK=1 after confirming backup"); sys.exit(2)
    e = sqlalchemy.create_engine(url)
    with e.begin() as c:
        todo = pending(c)
        if not todo:
            print("migrate: nothing to do"); return
        for ver, path in todo:
            sql = open(path).read()
            print(f"migrate: applying {ver}")
            # Skip DDL that Postgres can't transactionalize in one begin() where needed; idempotent IF NOT EXISTS keeps re-runs safe.
            for stmt in [s for s in sql.split(";") if s.strip() and not s.strip().startswith("--")]:
                c.execute(sqlalchemy.text(stmt))
            c.execute(sqlalchemy.text("INSERT INTO migration_state (version, checksum) VALUES (:v, :c)"), {"v": ver, "c": hashlib.sha256(sql.encode()).hexdigest()})
    print("migrate: done")

if __name__ == "__main__":
    main()
