# FinanceAI PostgreSQL Backup, PITR & High Availability Guide

## 1. Backup Strategy (`scripts/backup_postgres.sh`)

- **Physical Base Backup + Logical Custom Dump:** Combines `pg_basebackup -Ft -z -X fetch` (physical PGDATA snapshot for PITR) and `pg_dump -Fc` (portable clean database restore).
- **WAL Archiving (PITR):** PostgreSQL runs with `wal_level=replica`, `archive_mode=on`, `archive_timeout=300` (maximum **5-minute RPO** even at low write volume), archiving WAL segments to dedicated `db_wal` volume (`/var/lib/postgresql/wal_archive`).
- **Encryption & Integrity:** Every bundle is encrypted before off-host upload with `openssl enc -aes-256-cbc -salt -pbkdf2 -iter 600000 -pass env:BACKUP_ENCRYPTION_KEY`, paired with a verified `.sha256` manifest.
- **Off-Host Storage Enforcement:** `OFFSITE_REQUIRED=true` fails the job (`exit 2`) if `OFFSITE_SYNC_CMD` (e.g., `aws s3 cp --recursive ... s3://financeai-dr-backups/postgres/`) is not configured, ensuring backups never reside solely on the DB host.
- **Retention:** Default `BACKUP_RETENTION_DAYS=30` for off-host/local encrypted bundles and `WAL_RETENTION_DAYS=7` for archived WAL segments.
- **Monitoring:** Emits Prometheus textfile metrics (`financeai_backup_last_exit_code`, `financeai_backup_last_success_timestamp_seconds`); alert rules `FinanceAIBackupFailed` and `FinanceAIBackupOverdue` (>26h without success) are defined in `infrastructure/monitoring/alerts.yml`.

## 2. Restoration Procedures (`scripts/restore_postgres.sh`)

### A. Clean Logical Restoration
1. Provide `BACKUP_ENCRYPTION_KEY` in environment (never CLI args).
2. Run `POSTGRES_USER=financeai ./scripts/restore_postgres.sh <bundle.tar.gz.enc> financeai_restore_check`.
3. Validate `schema_migrations`, `vector` extension, foreign keys, `event_outbox` state, and tamper-evident `verify_chain()`, then start application containers pointing to the restored database.

### B. Point-in-Time Recovery (PITR) Procedure
1. Stop `backend` and `outbox-worker` services (`docker compose -f compose.prod.yaml stop backend outbox-worker`).
2. Extract `physical_base/` (`base.tar.gz`, `pg_wal.tar.gz`) and archived `wal/` from the decrypted backup bundle into a clean `PGDATA` volume and WAL stage directory.
3. Configure `postgresql.auto.conf`:
   - `restore_command = 'cp /wal_stage/%f %p'`
   - `recovery_target_time = '2026-11-21 18:00:00 UTC'`
   - `recovery_target_action = 'promote'`
4. Touch `recovery.signal` in `PGDATA`, start Postgres, verify target state and `verify_chain()`, then run `python -m app.migrate upgrade` and restart application services.

## 3. High Availability Evaluation (Streaming Replication & Failover)

- **Current Single-Region Architecture:** `compose.prod.yaml` runs a single primary PostgreSQL 16 instance (`pgvector/pgvector:pg16`, target scale `<100 QPS`, `99.5%` availability). Streaming standby / automated Pacemaker/Patroni consensus is **not** provisioned in single-node Docker Compose.
- **Configured Replication Prerequisites:** `wal_level=replica`, `max_wal_senders=4`, and WAL archiving are enabled cleanly on the primary so a streaming standby (`pg_basebackup -R`) can attach without primary downtime.
- **Failover & Split-Brain Behavior:**
  - **Primary Failure Behavior:** Application `/ready` returns `"degraded"`, `RateLimitMiddleware` fails closed (`ENV=production`), and writes return errors rather than silent data loss.
  - **Replica Promotion Procedure (When Standby Attached):** Confirm primary is permanently fenced/stopped (STONITH / network isolation to prevent split-brain dual writes), promote standby via `pg_ctl promote -D $PGDATA`, update `DATABASE_URL` DNS/VIP to promoted primary, and reload/restart backend containers.
  - **Connection Recovery:** SQLAlchemy `create_engine(..., pool_pre_ping=True, pool_recycle=1800)` automatically discards stale socket connections after DB failover; `commit_with_retry()` retries transient lock errors.
  - **Split-Brain Prevention:** Never promote a standby while the old primary can accept connections or share writable storage without STONITH / lease fencing (e.g., Patroni + etcd/Consul for multi-node HA).
  - **Replication Lag Monitoring SQL:** `SELECT client_addr, state, write_lag, flush_lag, replay_lag FROM pg_stat_replication;` (primary) and `SELECT now() - pg_last_xact_replay_timestamp() AS replay_lag;` (standby).
  - **RPO / RTO:** Current single-primary + WAL archive target: **RPO <= 5 minutes** (`archive_timeout=300`), **RTO <= 15 minutes** (container recreate + restore from off-host encrypted bundle). Moving to Patroni multi-AZ streaming standby reduces RPO to `<5s` (async) / `0` (sync) and RTO to `<60s`.
