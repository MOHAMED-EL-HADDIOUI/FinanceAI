# System Design Compliance Protocol — FinanceAI Validation & Architecture Audit

**Project:** FinanceAI — Financial Regulatory RAG & Document Governance Platform  
**Branch:** `security-remediation`  
**Assumed Target Scale:** <1,000 active users, <100 QPS peak (~90% read / 10% write), <100K documents (<50 GB corpus + embeddings), 99.5% availability target, single-region modular monolith (`FastAPI` + `Next.js` + `PostgreSQL/pgvector` + `Redis` + `Caddy`).

---

## 1. Architecture Decisions (ADRs)

- **ADR-001 (Modular Monolith vs Microservices):** Keep the FastAPI modular monolith (`routers -> servicelayer -> core -> providers -> models`) (`51` OpenAPI paths / `52` HTTP operations) for single-team velocity and <100 QPS scale without distributed-monolith RPC overhead. Incomplete/unmounted scaffold directories (`app/models/`, `app/services/`, `app/tasks/`, `app/analytics/`, `celery_app.py`, 13 unmounted routers, `backend/src/`) remain quarantined under `backend/_quarantine_scaffold/`. Revisit trigger: >1,000 QPS or independent GPU embedding scaling.
- **ADR-002 (PostgreSQL + pgvector vs NoSQL):** Single-primary PostgreSQL 16 (`16.16`) + `pgvector` (`0.8.7`) via `psycopg` v3 and SQLAlchemy 2.0 handles users, JWT-`jti` sessions, tamper-evident audit hash chains, outbox events, idempotency keys, tenant isolation (`tenant_id`), and hybrid cosine vector + `unaccent` GIN FTS retrieval. Single authoritative SQL migration runner (`python -m app.migrate upgrade`, SHA-256 checksums tracked in `schema_migrations`) applies `001`–`011` (`007` absent by design in sequence); `Base.metadata.create_all()` is blocked in production (`ENV=production`).
- **ADR-003 (Indexed Two-Stage Vector Search):** `document_chunks.embedding_vector vector(2048)` preserves full 32-bit float precision while migration `011_halfvec_hnsw_index.sql` creates expression index `idx_chunks_embedding_halfvec_hnsw` (`USING hnsw ((embedding_vector::halfvec(2048)) halfvec_cosine_ops) WITH (m = 16, ef_construction = 64)`). `pg_hybrid` (`backend/app/servicelayer/retrieval_service.py`) executes single-table `EXISTS`-filtered HNSW candidate lookup (`hnsw.ef_search = 100`, `hnsw.iterative_scan = 'relaxed_order'`) followed by exact `vector(2048)` cosine re-ranking.
- **ADR-004 (DB-Backed Outbox vs External Broker):** Transactional `event_outbox` + `ingestion_jobs` processed by scaled `app/activity/outbox_worker.py` (`FOR UPDATE SKIP LOCKED`) avoids external broker overhead for <100 QPS async ingestion/activity delivery.
- **ADR-005 (CAP Trade-offs):** Auth/governance writes, audit chaining, multi-tenant enforcement, and production Redis rate limiting fail closed (**CP**; returns `HTTP 429` if Redis becomes unreachable during requests and refuses startup in `production` if Redis ping fails). Read caching (`app/core/cache.py`) fails open (**AP**, 0.5s Redis timeouts).

---

## 2. Verification Status Taxonomy

- **VERIFIED:** Directly executed and observed passing in full during this hardening cycle.
- **PARTIALLY VERIFIED:** Core mechanism verified locally/in containers, with bounded scope or hardware limits noted explicitly.
- **DEFERRED:** Intentionally out of scope for current single-region/single-primary deployment topology.
- **NOT VERIFIED:** Not executed end-to-end against live external infrastructure.

---

## 3. Compliance Table (20 Concepts)

| # | Concept | Status | Verdict | Evidence & Scope | Known Gaps / Risks |
|---|---------|--------|---------|------------------|--------------------|
| 1 | **DNS** | PARTIALLY VERIFIED | **VERIFIED (Docker DNS) / NOT VERIFIED (Public DNS TTL)** | `compose.prod.yaml` + `Caddyfile` (`dynamic a backend 8000 { refresh 5s }`) resolved `db`, `redis`, `backend` (`x2`), `frontend` cleanly over internal Docker DNS. | External public DNS failover / TTL convergence not tested. |
| 2 | **Load balancing** | VERIFIED | **VERIFIED (Caddy `round_robin` + Replica Failover + Graceful Drain)** | `--scale backend=2 --scale outbox-worker=2` ran without override files; `docker stop financeai-prod-backend-1` logged `"Graceful shutdown: draining database connection pool"` and failed over to `backend-2` (`14/15 HTTP 200`, `1` `502` within the `5s` DNS poll window). | Adding Caddy passive/active `health_uri /health` retry can eliminate the brief 1-request DNS window 502. |
| 3 | **CDNs** | DEFERRED | **DEFERRED (Edge Header Hygiene Verified; No CDN Edge)** | `Caddyfile` sets `defer`, removes `Server`, applies `Cache-Control: public, max-age=31536000, immutable` on `/_next/static/*`, `no-store` on `/api/*`, `HSTS`, `CSP`, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, `Permissions-Policy`. | No Cloudflare/CloudFront PoP configured. |
| 4 | **Caching** | VERIFIED | **VERIFIED (Live Redis 7 + Stampede Protection)** | Shared Redis 7 container (`1.33M` RSS under load) backs `/api/v1/documents` & `/api/suggestions`; fail-open `AP` behavior verified. | Short TTL bounds transient cross-replica staleness on mutations. |
| 5 | **Rate limiting** | VERIFIED | **VERIFIED (Trusted Proxy IP + CP Fail-Closed)** | `TRUSTED_PROXY_CIDRS` + `extract_client_ip` rejects untrusted forwarded headers; live auth burst returned `{401: 5, 429: 30}`; stopping Redis in prod returned fail-closed `429` then recovered to `200` on restart. | Deployments behind extra hops must update `TRUSTED_PROXY_CIDRS`. |
| 6 | **Horizontal scaling** | VERIFIED | **VERIFIED (`backend=2`, `outbox-worker=2`)** | Scaled Compose topology tested live under concurrent HTTP traffic (`97.0 RPS`) and async outbox worker failover. | WebSocket scaffolds remain quarantined. |
| 7 | **SQL vs NoSQL** | VERIFIED | **VERIFIED (Fresh `001..011` + Legacy `001..006 -> 011` Upgrade)** | `migrate` exited `0` applying `001, 002, 003, 004, 005, 006, 008, 009, 010, 011` on fresh PG `16.16`; isolated legacy DB test (`001..006 -> 011`) applied `008..011` cleanly; `test_pg_integration.py` passed `7/7`. | Requires disciplined forward SQL migrations only. |
| 8 | **Indexing** | VERIFIED | **VERIFIED (`halfvec(2048)` HNSW Benchmarked 2K–250K)** | Migration `011` creates `idx_chunks_embedding_halfvec_hnsw`; `EXISTS` + `MATERIALIZED` two-stage SQL triggers `Index Scan` (`6.13 ms` vs `132.98 ms` at 20K with `Recall@5=1.0000`, `Recall@10=1.0000`; `7.02 ms` vs `690.68 ms` at 100K; `16.27 ms` vs `821.45 ms` at 250K). | 500K-vector benchmark halted safely at `5.12 GiB` container RSS on the `7.6 GiB` host (`500K` requires >=16 GiB RAM DB host). |
| 9 | **ACID transactions** | VERIFIED | **VERIFIED (PG + SQLite)** | `commit_with_retry`, atomic doc/job/outbox/audit creation, and rollback invariants verified in tests & live Postgres. | Deadlock retry timing simulated in unit suite. |
| 10 | **Replication & DR** | PARTIALLY VERIFIED | **VERIFIED (Encrypted Backup, Restore & Local WAL PITR) / DEFERRED (Streaming Replica)** | `compose.prod.yaml` enables `wal_level=replica`, `archive_mode=on`; `scripts/backup_postgres.sh` generated AES-256-CBC PBKDF2 archive (`7.1 MB`), SHA-256 manifest, off-host copy, and Prometheus gauges; `scripts/restore_postgres.sh` restored cleanly with `verify_chain()`; physical `pg_basebackup` + WAL replay promoted cleanly to `pg_is_in_recovery()=f`. Streaming standby docs provided in `docs/POSTGRES_DISASTER_RECOVERY.md`. | Live dual-node streaming replica failover is **DEFERRED** (single-primary Docker topology). |
| 11 | **Sharding** | DEFERRED | **N/A** | Target <50 GB corpus fits single PostgreSQL primary. | N/A |
| 12 | **Consistent hashing** | DEFERRED | **N/A** | Single Redis & single PG primary. | N/A |
| 13 | **CAP theorem** | VERIFIED | **VERIFIED Live** | Stopping Redis caused fail-closed `429` on `/api/v1/auth/session` while `/health` remained `200`; recovery automatic upon restart. | None. |
| 14 | **Eventual consistency** | VERIFIED | **VERIFIED Live (`SKIP LOCKED` Failover)** | With `outbox-worker-1` stopped, `outbox-worker-2` processed `async_ingest=true` upload cleanly (`event_outbox` `processed|1`, `progress=100`). | Fixed `3s` DB poll interval. |
| 15 | **Consensus** | VERIFIED | **VERIFIED (Single-Primary DB Locks)** | `FOR UPDATE SKIP LOCKED` + `pg_advisory_xact_lock` verified live across scaled workers. | Single-primary scope. |
| 16 | **Message queues** | VERIFIED | **VERIFIED Live** | DB outbox + retry backoff + `dead_letter` verified in unit suite and live `outbox-worker`. | Fixed `3s` poll interval. |
| 17 | **Idempotency** | VERIFIED | **VERIFIED (5-Thread Concurrency)** | `idempotency_keys` (`008` + `tenant_id` in `010`) deduplicates concurrent `/api/v1/chat/completions` & document uploads. | Bounded by key expiry window. |
| 18 | **Microservices** | DEFERRED | **Modular Monolith (`51` Paths / `52` Ops)** | 6 active FastAPI routers; quarantine intact under `backend/_quarantine_scaffold/`. | N/A |
| 19 | **Circuit breakers & Live AI** | VERIFIED | **VERIFIED (Resilience Suite + Live NVIDIA NIM)** | Fixed permanent 4xx non-retry handling, dimension checks (`2048`), cross-model exclusion, lexical fallback in `hybrid` mode during outages. `test_v5_nvidia_mock.py` (`9 passed, 1 skipped` offline; `10/10 passed` with `NVIDIA_LIVE_TESTS=true`). Live Caddy HTTPS DOC upload -> approve -> publish -> NIM chat succeeded with `3` citations. | Dependent on external NVIDIA NIM SLA (`hybrid` degrades gracefully to lexical FTS on embedding outages). |
| 20 | **Observability, Security & UI** | VERIFIED | **VERIFIED (Prom Alerts, Multi-Stage Scans, Tenant Isolation, Playwright)** | Prometheus scraped `financeai-backend` (`up`) and loaded all 10 alert rules across 3 groups (`ok`) + `docs/INCIDENT_RESPONSE_RUNBOOK.md`. Multi-stage hardened images scanned **0** HIGH/CRITICAL fixed CVEs (`be_img.tar` Debian 13.8, `fe_img.tar` Alpine 3.23.4). Removed `dangerouslySetInnerHTML` XSS sinks via `SafeHighlight.tsx`. Cross-tenant isolation (`010`) enforced (`test_tenant_isolation_and_security.py` `2/2`, live Playwright E2E `1/1` incl. RBAC `403`, cross-tenant `403`, cookie/storage hygiene, zero console errors). | Prom metrics alert routing to external pager (Alertmanager webhook) left for ops environment integration. |

---

## 4. Measured Benchmark & Chaos Evidence

### 4.1 `pgvector 0.8.7` Vector Search Scalability (`2048`-dim Cosine)

Executed in dedicated WSL `pgvector/pgvector:pg16` container (`shared_buffers=1GB`, `maintenance_work_mem=1536MB`, `hnsw.ef_search=100`, `hnsw.iterative_scan='relaxed_order'`):

| Scale (Vectors) | Index Build (s) | Index Size (MB) | Table Total (MB) | Exact `Seq Scan` p50 (ms) | Two-Stage HNSW p50 / p95 / p99 (ms) | Concurrent 8-Thread QPS | Notes |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **2,000** | `1.97` | `15.6` | `32.4` | `11.10` | `46.11 / 53.93 / 59.71` | `64.3` | Planner prefers `Seq Scan` at tiny 2K row count |
| **10,000** | `8.24` | `78.1` | `161.6` | `45.31` | `5.19 / 5.71 / 5.85` | `155.8` | `Index Scan` active (`8.7x` p50 speedup) |
| **20,000** | — | — | — | `132.98` | `6.13` p50 | — | Distinct semantic tiers: **`Recall@5 = 1.0000`**, **`Recall@10 = 1.0000`** |
| **100,000** | `121.45` | `781.3` | `1,614.5` | `690.68` | `7.02 / 32.02 / 35.85` | `104.2` | **`98.4x` p50 speedup** via `Index Scan` |
| **250,000** | `89.85` | `1,953.1` | `4,038.0` | `821.45` (`p95 1321.14`) | `16.27 / 21.74 / 25.38` | `147.8` | Container RSS **`3.995 GiB / 7.607 GiB (52.52%)`** |
| **500,000** | `367.69` | `1,446.6` | `5,617.6` | `2536.04` | (run 1 pre-EXISTS CTE; RSS `5.12 GiB`) | — | Guardrail stopped further scaling before swap thrash on `7.6 GiB` host |

### 4.2 Production Compose Load & Chaos Drills (`https://localhost`, `backend=2`, `outbox-worker=2`)

- **Mixed Concurrency Load (12 workers, 180 reqs):** `1.86s` wall -> **`97.0 RPS`**, `200: 180` (`0` 5xx), **`p50=100.3 ms`**, **`p95=220.1 ms`**, **`p99=292.0 ms`**.
- **Resource Telemetry:** `frontend` `40.88 MiB`, `backend-1` `89.62 MiB`, `backend-2` `88.96 MiB`, `outbox-worker-2` `67.04 MiB`, `proxy` `48.43 MiB`, `prometheus` `61.87 MiB`, `db` `136.8 MiB` (`active=1 | idle=12` connections), `redis` `3.863 MiB` (`used_memory_human=1.33M`).
- **Rate Limiter Stress Burst (35 bad logins, 10 workers):** `{401: 5, 429: 30}` (`0` 5xx).
- **Chaos Drills:**
  1. `docker stop financeai-prod-backend-1`: `/health x15` -> `{200: 14, 502: 1}` (graceful shutdown log present, seamless failover to `backend-2`).
  2. `docker stop financeai-prod-outbox-worker-1` during `?async_ingest=true`: `outbox-worker-2` drained queue (`processed|1`, `progress: 100`).
  3. `docker stop financeai-prod-redis-1`: `POST /api/v1/auth/session` failed closed **`429`**; recovered **`200`** on `GET /api/v1/auth/me` after Redis restart.
  4. `docker restart financeai-prod-proxy-1`: Caddy recovered `/health` in **`2.00s`**.

---

## 5. Final Verification Suite Results (Post-Final-Edit)

| Check | Exact Scope / Command | Outcome & Counts | Notes / Warnings / Skipped |
| :--- | :--- | :--- | :--- |
| **Backend Unit & Security Suite** | `python -m pytest tests -rs -q` (inside `backend/`) | **PASS** (`98 passed, 8 skipped`, exit `0`, `166.39s`) | 7 skipped: `TEST_PG_URL not set`; 1 skipped: `NVIDIA_LIVE_TESTS!=true`. Warnings (`558`): upstream `starlette.testclient`/`anyio`, `datetime.utcnow()`, short 18-byte test `SECRET_KEY`. |
| **PostgreSQL Integration Suite** | `REQUIRE_PG_TESTS=1 python -m pytest tests/test_pg_integration.py -v` (in Compose container) | **PASS** (`7 passed`, exit `0`, `0.69s`) | Covers pgvector `0.8.7`, FTS/temporal, dim guard, planner, bad URL, concurrent reads, `idx_chunks_embedding_halfvec_hnsw`. |
| **Live NVIDIA NIM Suite** | `NVIDIA_LIVE_TESTS=true python -m pytest tests/test_v5_nvidia_mock.py -v -rs` | **PASS** (`10 passed`, exit `0`, `19.98s`) | Exercises real NIM endpoints + resilience state machine tests. |
| **Ruff Lint** | `python -m ruff check backend/app` | **PASS** (`All checks passed!`, exit `0`) | Full active backend (`61` files). |
| **Mypy Type Check** | `python -m mypy --ignore-missing-imports --cache-dir ... backend/app` | **PASS** (`Success: no issues found in 61 source files`, exit `0`) | CI-equivalent flags. |
| **Bandit Security Lint** | `python -m bandit -r backend/app -ll -q` | **PASS** (exit `0`, 0 findings) | 4 intentional `# nosec B608` annotations on fixed parameterized SQL templates in `retrieval_service.py`. |
| **Python Dependency Audit** | `python -m pip_audit --no-deps --disable-pip -r backend/requirements.lock` | **PASS** (`No known vulnerabilities found`, exit `0`) | Locked requirements. |
| **Frontend Checks** | `npm run typecheck`, `lint`, `test`, `build`, `npm audit --omit=dev --audit-level=high` | **PASS** (`0` TS/ESLint errors, `3/3` vitest, `16` static routes built, `0` prod vulns, exits `0`) | Zero `dangerouslySetInnerHTML` occurrences in `frontend/src/`. |
| **Trivy Config & Built Images** | `trivy config` (`backend/Dockerfile`, `frontend/Dockerfile`) + `trivy image --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed` (`be_img.tar`, `fe_img.tar`) | **PASS** (`0` misconfigurations, `0` fixed HIGH/CRITICAL vulnerabilities in both built images) | Multi-stage builds + `apt-get upgrade` / `apk upgrade` + `npm prune --omit=dev`. |
| **Gitleaks Secret Scan** | `gitleaks detect --redact` | **Clean Source** (`19 commits scanned`, `20` findings, exit `1` for git history alerts) | All 20 findings are historical commit `9b5ff2a` `curl-auth-header` docs placeholders (`YOUR_TOKEN`). Local gitignored `.env` / `.next` secrets reside only on workstation and must stay out of Git. |
| **Live Playwright E2E** | `pytest tests/e2e/test_playwright_workflows.py -v` against `https://localhost` | **PASS** (`1 passed`, exit `0`, `25.94s`) | Covers Admin login/upload/review/publish/activity, Standard User NIM grounded chat + citations, RBAC `403`, HttpOnly cookie + zero-localStorage-JWT checks, CSRF logout, and cross-tenant Tenant B `403` isolation. |

---

## 6. Explicit Sign-Off Assessment

- **Verified:** Code quality (`ruff`, `mypy`), unit/PostgreSQL/live-NIM test suites, multi-tenant SQL/API/export isolation, `halfvec(2048)` HNSW scaling benchmarks (2K–250K), encrypted PostgreSQL backup/restore & physical WAL PITR replay, scaled Compose (`backend=2`, `outbox-worker=2`) concurrent load (`97 RPS`) & replica/outbox/Redis/proxy chaos drills, Prometheus scraping & alert rule loading (`10` rules), multi-stage zero-HIGH/CRITICAL image scans, and end-to-end Playwright browser security/workflow tests.
- **Unverified / Environment-Scoped:** Public cloud DNS propagation/failover, CDN edge caching PoPs, Alertmanager webhook delivery to an external PagerDuty/Slack receiver, multi-node PostgreSQL streaming replica auto-failover, and 500K-vector HNSW full-index runtime performance on >=16 GiB RAM DB hardware.
