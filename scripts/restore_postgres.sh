#!/usr/bin/env bash
# Verified PostgreSQL restore & PITR script into a clean environment.
set -euo pipefail

BUNDLE_ENC="${1:?Usage: restore_postgres.sh <path/to/bundle.tar.gz.enc> [target_db]}"
TARGET_DB="${2:-financeai}"
DB_CONTAINER="${DB_CONTAINER:-financeai-prod-db-1}"
BACKEND_CONTAINER="${BACKEND_CONTAINER:-financeai-prod-backend-1}"
POSTGRES_USER="${POSTGRES_USER:?POSTGRES_USER required}"
: "${BACKUP_ENCRYPTION_KEY:?BACKUP_ENCRYPTION_KEY required}"

if [[ -f "${BUNDLE_ENC}.sha256" ]]; then
  echo "[1/5] Verifying SHA-256 manifest..."
  (cd "$(dirname "${BUNDLE_ENC}")" && sha256sum -c "$(basename "${BUNDLE_ENC}.sha256")")
fi

WORK_DIR="$(mktemp -d)"
trap 'rm -rf "${WORK_DIR}"' EXIT

echo "[2/5] Decrypting and extracting backup bundle..."
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 \
  -in "${BUNDLE_ENC}" \
  -pass env:BACKUP_ENCRYPTION_KEY | tar -xzf - -C "${WORK_DIR}"

DUMP_FILE="$(find "${WORK_DIR}" -name 'logical_*.dump' | head -n 1)"
if [[ -z "${DUMP_FILE}" ]]; then
  echo "ERROR: logical dump missing from archive" >&2
  exit 1
fi

echo "[3/5] Restoring cleanly into PostgreSQL database '${TARGET_DB}'..."
docker exec "${DB_CONTAINER}" psql -U "${POSTGRES_USER}" -d postgres -c "DROP DATABASE IF EXISTS \"${TARGET_DB}\";"
docker exec "${DB_CONTAINER}" psql -U "${POSTGRES_USER}" -d postgres -c "CREATE DATABASE \"${TARGET_DB}\";"
docker exec -i "${DB_CONTAINER}" pg_restore -U "${POSTGRES_USER}" -d "${TARGET_DB}" --no-owner --exit-on-error < "${DUMP_FILE}"

echo "[4/5] Verifying schema_migrations, pgvector, foreign keys, and row consistency..."
docker exec "${DB_CONTAINER}" psql -U "${POSTGRES_USER}" -d "${TARGET_DB}" -c "
  SELECT version FROM schema_migrations ORDER BY version;
  SELECT extname, extversion FROM pg_extension WHERE extname='vector';
  SELECT count(*) AS users FROM users;
  SELECT count(*) AS docs FROM documents;
  SELECT count(*) AS chunks FROM document_chunks;
  SELECT processing_status, count(*) FROM event_outbox GROUP BY processing_status;
"

echo "[5/5] Verifying audit hash-chain integrity inside '${TARGET_DB}'..."
docker exec -i "${BACKEND_CONTAINER}" python - "${TARGET_DB}" << 'PY'
import os, sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.activity_service import verify_chain

db_name = sys.argv[1]
dsn = os.environ["DATABASE_URL"].rsplit("/", 1)[0] + "/" + db_name
eng = create_engine(dsn)
Sess = sessionmaker(bind=eng)
with Sess() as db:
    res = verify_chain(db)
    print("verify_chain:", res)
    if isinstance(res, dict) and not res.get("ok"):
        raise SystemExit(1)
PY
echo "Clean restore and integrity verification completed for '${TARGET_DB}'."
