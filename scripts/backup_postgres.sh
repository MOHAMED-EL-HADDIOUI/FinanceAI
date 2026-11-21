#!/usr/bin/env bash
# Production PostgreSQL full + PITR WAL encrypted backup & off-host replication script.
set -euo pipefail

DB_CONTAINER="${DB_CONTAINER:-financeai-prod-db-1}"
POSTGRES_USER="${POSTGRES_USER:?POSTGRES_USER required}"
POSTGRES_DB="${POSTGRES_DB:-financeai}"
BACKUP_DIR="${BACKUP_DIR:-./backups/postgres}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"
WAL_RETENTION_DAYS="${WAL_RETENTION_DAYS:-7}"
OFFSITE_REQUIRED="${OFFSITE_REQUIRED:-true}"
BACKUP_OFFSITE_DIR="${BACKUP_OFFSITE_DIR:-}"
OFFSITE_SYNC_BIN="${OFFSITE_SYNC_BIN:-}"
METRICS_TEXTFILE_DIR="${METRICS_TEXTFILE_DIR:-}"
: "${BACKUP_ENCRYPTION_KEY:?BACKUP_ENCRYPTION_KEY required (do not store unencrypted backups)}"

TS="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_DIR="${BACKUP_DIR}/${TS}"
mkdir -p "${OUT_DIR}"

write_metric() {
  local status="$1"
  if [[ -n "${METRICS_TEXTFILE_DIR}" ]]; then
    mkdir -p "${METRICS_TEXTFILE_DIR}"
    cat > "${METRICS_TEXTFILE_DIR}/financeai_backup.prom.$$" << EOF
# HELP financeai_backup_last_exit_code Exit code of last PostgreSQL backup (0=ok, non-zero=failed)
# TYPE financeai_backup_last_exit_code gauge
financeai_backup_last_exit_code ${status}
EOF
    if [[ "${status}" -eq 0 ]]; then
      cat >> "${METRICS_TEXTFILE_DIR}/financeai_backup.prom.$$" << EOF
# HELP financeai_backup_last_success_timestamp_seconds Unix timestamp of last verified PostgreSQL backup
# TYPE financeai_backup_last_success_timestamp_seconds gauge
financeai_backup_last_success_timestamp_seconds $(date +%s)
EOF
    fi
    mv "${METRICS_TEXTFILE_DIR}/financeai_backup.prom.$$" "${METRICS_TEXTFILE_DIR}/financeai_backup.prom"
  fi
}

on_err() {
  write_metric 1
  echo "ERROR: backup failed at timestamp ${TS}" >&2
}
trap on_err ERR

echo "[1/5] Switching WAL segment for PITR consistency..."
docker exec "${DB_CONTAINER}" psql -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -Atc "SELECT pg_switch_wal();" >/dev/null

echo "[2/5] Taking logical pg_dump (-Fc) and physical basebackup (-Ft -z)..."
docker exec "${DB_CONTAINER}" pg_dump -U "${POSTGRES_USER}" -Fc "${POSTGRES_DB}" > "${OUT_DIR}/logical_${POSTGRES_DB}.dump"
docker exec "${DB_CONTAINER}" sh -c "rm -rf /tmp/base_${TS} && pg_basebackup -U '${POSTGRES_USER}' -D /tmp/base_${TS} -Ft -z -X fetch -P" >/dev/null
docker cp "${DB_CONTAINER}:/tmp/base_${TS}" "${OUT_DIR}/physical_base"
docker exec "${DB_CONTAINER}" rm -rf "/tmp/base_${TS}"

echo "[3/5] Archiving WAL segments and encrypting artifacts (AES-256-CBC PBKDF2)..."
mkdir -p "${OUT_DIR}/wal"
docker cp "${DB_CONTAINER}:/var/lib/postgresql/wal_archive/." "${OUT_DIR}/wal/" || true
tar -C "${OUT_DIR}" -czf "${OUT_DIR}/bundle_${TS}.tar.gz" "logical_${POSTGRES_DB}.dump" "physical_base" "wal"
rm -rf "${OUT_DIR}/logical_${POSTGRES_DB}.dump" "${OUT_DIR}/physical_base" "${OUT_DIR}/wal"

openssl enc -aes-256-cbc -salt -pbkdf2 -iter 600000 \
  -in "${OUT_DIR}/bundle_${TS}.tar.gz" \
  -out "${OUT_DIR}/bundle_${TS}.tar.gz.enc" \
  -pass env:BACKUP_ENCRYPTION_KEY
rm -f "${OUT_DIR}/bundle_${TS}.tar.gz"

echo "[4/5] Writing SHA-256 manifest and verifying encrypted archive readability..."
(cd "${OUT_DIR}" && sha256sum "bundle_${TS}.tar.gz.enc" > "bundle_${TS}.tar.gz.enc.sha256" && sha256sum -c "bundle_${TS}.tar.gz.enc.sha256")
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 \
  -in "${OUT_DIR}/bundle_${TS}.tar.gz.enc" \
  -pass env:BACKUP_ENCRYPTION_KEY | tar -tzf - >/dev/null

echo "[5/5] Off-host backup sync and retention enforcement..."
if [[ -n "${BACKUP_OFFSITE_DIR}" ]]; then
  mkdir -p "${BACKUP_OFFSITE_DIR}"
  cp -a "${OUT_DIR}" "${BACKUP_OFFSITE_DIR}/"
elif [[ -n "${OFFSITE_SYNC_BIN}" ]]; then
  "${OFFSITE_SYNC_BIN}" "${OUT_DIR}"
elif [[ "${OFFSITE_REQUIRED}" == "true" ]]; then
  echo "ERROR: OFFSITE_REQUIRED=true but BACKUP_OFFSITE_DIR / OFFSITE_SYNC_BIN is empty — refusing local-only backup" >&2
  exit 2
fi

find "${BACKUP_DIR}" -mindepth 1 -maxdepth 1 -type d -mtime +"${RETENTION_DAYS}" -exec rm -rf {} + || true
docker exec "${DB_CONTAINER}" sh -c "find /var/lib/postgresql/wal_archive -type f -mtime +${WAL_RETENTION_DAYS} -delete" || true

write_metric 0
echo "Backup verified and complete: ${OUT_DIR}/bundle_${TS}.tar.gz.enc"
