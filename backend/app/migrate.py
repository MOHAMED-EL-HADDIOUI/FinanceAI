"""Authoritative PostgreSQL migration runner (`python -m app.migrate`)."""
import hashlib
import logging
import os
import pathlib
import sys

import psycopg

log = logging.getLogger("financeai.migrate")

MIGRATIONS_DIR = pathlib.Path(__file__).resolve().parents[1] / "migrations" / "versions"


def _normalize_pg_url(url: str) -> str:
    if url.startswith("postgresql+psycopg://"):
        return "postgresql://" + url[len("postgresql+psycopg://") :]
    return url


def discover_migrations() -> list[pathlib.Path]:
    if not MIGRATIONS_DIR.exists():
        return []
    files = sorted(
        p for p in MIGRATIONS_DIR.iterdir()
        if p.is_file() and p.suffix == ".sql" and p.name[:3].isdigit()
    )
    return files


def apply_migrations(db_url: str | None = None) -> list[str]:
    raw_url = db_url if db_url is not None else (os.getenv("DATABASE_URL") or "")
    url = _normalize_pg_url(raw_url)
    if not url or url.startswith("sqlite"):
        raise RuntimeError("app.migrate requires a PostgreSQL DATABASE_URL")

    applied_now: list[str] = []
    migrations = discover_migrations()
    if not migrations:
        raise RuntimeError(f"No SQL migrations found in {MIGRATIONS_DIR}")

    with psycopg.connect(url) as conn:
        with conn.transaction():
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    checksum TEXT NOT NULL,
                    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
                """
            )
        existing = {
            row[0]: row[1]
            for row in conn.execute("SELECT version, checksum FROM schema_migrations").fetchall()
        }
        for path in migrations:
            version = path.name.split("_", 1)[0]
            sql = path.read_text(encoding="utf-8")
            checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
            if version in existing:
                continue
            log.info("Applying migration %s", path.name)
            with conn.transaction():
                conn.execute(sql)
                conn.execute(
                    "INSERT INTO schema_migrations (version, filename, checksum) VALUES (%s, %s, %s)",
                    (version, path.name, checksum),
                )
            applied_now.append(path.name)
    return applied_now


def migration_status(db_url: str | None = None) -> dict[str, list[str]]:
    raw_url = db_url if db_url is not None else (os.getenv("DATABASE_URL") or "")
    url = _normalize_pg_url(raw_url)
    if not url or url.startswith("sqlite"):
        raise RuntimeError("app.migrate requires a PostgreSQL DATABASE_URL")
    with psycopg.connect(url) as conn:
        applied = [
            row[0]
            for row in conn.execute("SELECT filename FROM schema_migrations ORDER BY version").fetchall()
        ]
    all_files = [p.name for p in discover_migrations()]
    pending = [f for f in all_files if f not in set(applied)]
    return {"applied": applied, "pending": pending}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cmd = sys.argv[1] if len(sys.argv) > 1 else "upgrade"
    if cmd == "status":
        print(migration_status())
    elif cmd == "upgrade":
        applied = apply_migrations()
        print(f"Migrations applied: {applied or 'up to date'}")
    else:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        sys.exit(2)
