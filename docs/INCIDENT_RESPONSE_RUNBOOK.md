# FinanceAI Incident Response Runbook

Use this runbook when Prometheus alert rules (`infrastructure/monitoring/alerts.yml`) or health probes fire. Never log or expose JWTs, passwords, `.env` values, or raw PII during triage.

## 1. Alert Triage Matrix

| Alert | Severity | Immediate Triage | Remediation & Verification |
| :--- | :--- | :--- | :--- |
| `FinanceAITargetDown` | Critical | `docker compose -f compose.prod.yaml ps`, `docker compose logs --tail=100 backend proxy` | Verify `METRICS_SCRAPE_TOKEN`, restart unhealthy backend replica, confirm `GET /health` and `/metrics` return `200`. |
| `FinanceAIDatabaseDown` | Critical | Check `db` container health, disk space, `pg_isready`, and PostgreSQL logs | Verify `db` volume free space; restart `db` if crashed; follow [POSTGRES_DISASTER_RECOVERY.md](POSTGRES_DISASTER_RECOVERY.md) if data corruption occurs. |
| `FinanceAIHigh5xxErrorRate` | Critical | Inspect structured JSON backend logs filtered by `"status":500` and `request_id` | Check recent deployment, DB connection exhaustion (`financeai_db_pool_checked_out`), or Redis outage; scale replicas or roll back faulty release. |
| `FinanceAIHighP95Latency` | Warning | Inspect `financeai_retrieval_duration_seconds`, `financeai_ai_request_duration_seconds`, `pg_stat_activity` | Verify `idx_chunks_embedding_halfvec_hnsw` index usage (`EXPLAIN ANALYZE`), check slow NVIDIA NIM responses or lock contention. |
| `FinanceAICircuitBreakerOpen` | Critical | Identify `$labels.circuit` (`nvidia_llm`, `nvidia_embed`, `nvidia_rerank`), check NVIDIA endpoint reachability/quota | Retrieval automatically degrades to lexical FTS in `hybrid` mode; verify upstream API key/status, wait for `HALF_OPEN` recovery (`CIRCUIT_RESET_TIMEOUT`). |
| `FinanceAIOutboxQueueBacklog` | Warning | Check `outbox-worker` logs and `SELECT processing_status, count(*) FROM event_outbox GROUP BY 1;` | Scale `outbox-worker` (`--scale outbox-worker=2`), inspect dead-letter rows (`processing_status='failed'`), verify Redis & DB health. |
| `FinanceAIBackupFailed` / `Overdue` | Critical/Warning | Inspect backup cron logs and `BACKUP_DIR` / `REMOTE_BACKUP_DIR` disk usage & permissions | Verify `BACKUP_ENCRYPTION_KEY`, run `scripts/backup_postgres.sh` manually, verify `.sha256` and off-host sync. |
| `FinanceAIAuthFailureSpike` | Warning | Inspect `financeai_auth_failures_total` by `reason` and Caddy access logs for top source IPs | Confirm `TRUSTED_PROXY_CIDRS` integrity; verify Redis sliding-window rate limiter; temporarily block abusive source CIDRs at edge proxy if credential-stuffing occurs. |
| `FinanceAIRateLimitSurge` | Warning | Inspect `financeai_rate_limit_blocked_total` by `scope` and backend logs | Check whether legitimate traffic needs replica/limit tuning or abusive client is tripping `/api/auth/*` or chat rate limits. |

## 2. Standard Containment Steps

1. **Isolate failing component:** Avoid destructive restarts before capturing `docker compose logs --since=15m` and Prometheus `/api/v1/alerts` snapshot.
2. **Verify CP security invariants:** Confirm rate limiter (`Redis`) is healthy so auth endpoints remain fail-closed (`503` on Redis outage rather than silently bypassing limits).
3. **Recovery sign-off:** Confirm `/health` returns `200`, Prometheus alerts clear to `inactive`, `audit_events` hash chain passes `verify_chain()`, and no sensitive values entered logs.
