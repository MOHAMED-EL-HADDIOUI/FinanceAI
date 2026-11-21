<div align="center">

<img src="frontend/public/logo.svg" alt="FinanceAI Logo" width="96" height="96" />

# FinanceAI

### *Understand Public Finance. Discover Knowledge. Verify Every Claim.*

**Multi-tenant, evidence-grounded Hybrid RAG & institutional document governance platform (FR · عربي · EN · ES)**

[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=flat-square&logo=fastapi)](backend/app/main.py)
[![Next.js](https://img.shields.io/badge/Next.js-16.4.5_%2B_React_19-000000?style=flat-square&logo=nextdotjs)](frontend/package.json)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-pgvector_0.8.7-336791?style=flat-square&logo=postgresql)](backend/migrations/versions)
[![Redis](https://img.shields.io/badge/Redis-7-DC382D?style=flat-square&logo=redis)](backend/app/core/ratelimit.py)
[![NVIDIA NIM](https://img.shields.io/badge/NVIDIA-NIM_2048d-76B900?style=flat-square&logo=nvidia)](backend/app/providers)
[![Tests](https://img.shields.io/badge/Verified-98_Unit_%7C_7_PG_%7C_10_NIM_%7C_E2E-2ea44f?style=flat-square)](docs/SYSTEM_DESIGN_COMPLIANCE_AUDIT.md)
[![Security](https://img.shields.io/badge/Trivy_%26_Audits-0_High%2FCritical-success?style=flat-square)](docs/SYSTEM_DESIGN_COMPLIANCE_AUDIT.md)

</div>

> **Notice:** Independent engineering demonstration project for public-finance regulatory knowledge management. Not an official Ministry application; no government affiliation or endorsement. Production deployments disable demo seeding (`SEED_DEMO=false`).

---

## Architecture Overview

FinanceAI is engineered as a hardened **modular monolith** behind a single-origin TLS reverse proxy, eliminating distributed-monolith RPC overhead while scaling stateless web APIs and transactional workers independently.

```mermaid
flowchart TB
    Client["Client Browser (Next.js App · FR / AR-RTL / EN / ES)"]
    Proxy["Caddy 2 TLS Reverse Proxy<br/>HSTS · CSP · X-Frame-Options · X-Real-IP · round_robin"]

    Client -->|HTTPS / HTTP2| Proxy
    Proxy -->|"/_next/static/* & SSR pages"| FE["Next.js 16.4.5 Frontend<br/>Multi-stage node:20-alpine"]
    Proxy -->|"/api/* · /health · /ready"| BE1["FastAPI Backend #1<br/>python:3.12-slim"]
    Proxy -->|"/api/* · /health · /ready"| BE2["FastAPI Backend #2<br/>python:3.12-slim"]

    BE1 & BE2 -->|"CP Rate Limit + AP Cache"| Redis[("Redis 7<br/>Sliding-Window ZSET")]
    BE1 & BE2 -->|"SQLAlchemy 2.0 + psycopg3"| PG[("PostgreSQL 16.16 + pgvector 0.8.7<br/>halfvec(2048) HNSW · GIN FTS<br/>Tenant Isolation · WAL Archive")]
    PG -->|"FOR UPDATE SKIP LOCKED"| W1["Outbox Worker #1"]
    PG -->|"FOR UPDATE SKIP LOCKED"| W2["Outbox Worker #2"]

    BE1 & BE2 & W1 & W2 -->|"Circuit Breakers + Retries"| NIM["NVIDIA NIM APIs<br/>Embeddings · LLM · Reranker"]
    Prom["Prometheus v2.53.0<br/>Bearer Scrape + 10 Alert Rules"] -->|"/metrics"| BE1 & BE2
```

---

## Hybrid RAG & Document Governance Pipeline

Every uploaded regulatory text progresses through strict validation, multi-stage indexing, human governance approval, and citation-guarded retrieval:

```mermaid
flowchart LR
    Up["Upload (.pdf / .docx / .txt)<br/>Magic Bytes + Size Guard"] --> Ingest["Chunking & 2048-d Embedding<br/>Sync or async_ingest=true Outbox"]
    Ingest --> Gov{"Governance Lifecycle"}
    Gov -->|"draft → pending_review → approved"| Pub["in_force (Published)"]

    Query["User Question"] --> Hybrid["pg_hybrid Retrieval"]
    Pub --> Hybrid
    Hybrid --> ANN["Stage 1: halfvec(2048) HNSW<br/>iterative_scan + EXISTS tenant/status"]
    Hybrid --> FTS["Lexical GIN tsvector<br/>immutable_unaccent"]
    ANN --> Exact["Stage 2: Exact vector(2048)<br/>Cosine Re-Score"]
    Exact & FTS --> RRF["RRF Fusion + Rerank<br/>(Graceful Lexical Fallback on Outage)"]
    RRF --> LLM["Grounded Structured LLM<br/>Validate cited_chunk_ids ⊆ ranked[:5]"]
    LLM --> Ans["Verified Cited Answer<br/>or Safe Abstention"]
```

---

## Security & Defense-in-Depth Flow

```mermaid
flowchart LR
    Req["Incoming Request"] --> Edge["Origin / Referer Check<br/>+ Double-Submit CSRF Token"]
    Edge --> IP["Trusted Proxy CIDR Check<br/>TRUSTED_PROXY_CIDRS"]
    IP --> RL["Endpoint Sliding-Window Rate Limit<br/>Fail-Closed (CP) via Redis"]
    RL --> Auth["HttpOnly Cookies + JWT jti Revocation<br/>RBAC: ADMIN · DOC_MGR · REVIEWER · USER"]
    Auth --> Tenant["Strict tenant_id Scoping<br/>11 Tables + Cache Keys + Exports"]
    Tenant --> Audit["Hash-Chained Audit Log (verify_chain)<br/>+ Formula/XSS Safe Outputs"]
```

---

## Core Capabilities

| Domain | Implemented Features |
| :--- | :--- |
| **Hybrid Vector & FTS RAG** | 2048-dim semantic embeddings (`nvidia/nemotron-3-embed-1b`), two-stage `halfvec(2048)` HNSW ANN + exact `vector(2048)` cosine re-rank (`pgvector 0.8.7`), accent-insensitive `unaccent` GIN FTS, Reciprocal Rank Fusion (RRF), NVIDIA reranking, and graceful lexical FTS fallback when embedding endpoints degrade. |
| **Evidence & Hallucination Guardrails** | Strict structured JSON output parsing, server-side citation ID validation against retrieved chunks, explicit abstention when supporting evidence is lacking, and cross-model embedding contamination prevention. |
| **Institutional Governance** | Full document lifecycle (`draft` → `pending_review` → `approved` → `in_force`), reviewer queues, source metadata/verification tracking, temporal validity fields, and PDF / DOCX / TXT text extraction with magic-byte upload validation. |
| **Multi-Tenant Security & Auth** | Complete `tenant_id` isolation across REST routes, SQL queries, cache namespaces, retrieval, exports, and audit chains; HttpOnly/SameSite cookies (`financeai_access`, `financeai_refresh`) + double-submit `financeai_csrf` (zero JWTs in `localStorage`/`sessionStorage`); session revocation (`jti`); account lockout; trusted-proxy IP extraction; and `X-Forwarded-*` spoof rejection. |
| **Observability, Async & DR** | Transactional `event_outbox` + `ingestion_jobs` processed by horizontally scaled `SKIP LOCKED` workers; idempotency keys; Prometheus `/metrics` with Bearer token auth and `10` alerting rules (`alerts.yml`); WAL archiving + AES-256-CBC PBKDF2 encrypted backups (`backup_postgres.sh` / `restore_postgres.sh`) + incident runbooks. |
| **Multilingual Web App (16 Routes)** | Built with Next.js 16.4.5, React 19, Tailwind CSS, Chart.js, and Vitest: Chat workspace (`/`), Documents & Batch Upload, Search with XSS-safe `<SafeHighlight />`, Analytics, Admin Review Queue, Admin & Profile Activity dashboards, and FR / AR (RTL) / EN / ES localization. |

---

## Verified Performance & Quality Benchmarks

Measurements captured directly on the repository's WSL Docker Compose stack (`pgvector/pgvector:pg16`, `redis:7`, `caddy:2-alpine`, `backend=2`, `outbox-worker=2`):

| Benchmark / Check | Measured Result |
| :--- | :--- |
| **`pgvector` Search Speedup (`2048`-d)** | `10K` vectors: **`5.19 ms`** p50 (`155.8 QPS`, `8.7x` faster) · `100K` vectors: **`7.02 ms`** p50 (`104.2 QPS`, **`98.4x`** faster vs `690.68 ms` exact scan) · `250K` vectors: **`16.27 ms`** p50 (`147.8 QPS`) · `20K` semantic tier test: **`Recall@5 = 1.0000`**, **`Recall@10 = 1.0000`**. |
| **Scaled Stack Throughput** | `97.0 RPS` sustained mixed HTTPS load (`12` workers, `180/180 HTTP 200`, `p50=100.3 ms`, `p95=220.1 ms`, `p99=292.0 ms`, `0` 5xx). |
| **Chaos & Recovery Drills** | Replica kill failover (`backend-1` → `backend-2` with graceful drain), `outbox-worker-2` `SKIP LOCKED` takeover (`progress=100`), Redis outage fail-closed (`HTTP 429`) & recovery, Caddy restart in **`2.00s`**, clean DB restore + physical WAL PITR replay promotion. |
| **Test & Security Suites** | Backend: `98 passed, 8 skipped` (unit/security), `7/7 passed` (`PostgreSQL`), `10/10 passed` (`NVIDIA_LIVE_TESTS=true`), Playwright E2E `1/1 passed` · Frontend: `tsc`, `eslint`, `vitest` (`3/3`), `next build` (`16` static routes), `npm audit` (`0` vulns) · Static/Containers: `ruff`, `mypy` (`61` files), `bandit`, `pip-audit`, `trivy image` (`0` fixed HIGH/CRITICAL CVEs on both built images). |

---

## Repository Structure

```text
FinanceAI/
├── backend/
│   ├── app/
│   │   ├── api/routers/          # 6 mounted routers (auth, documents, chat, governance, admin, system)
│   │   ├── core/                 # config, database, security, dependencies, middleware, cache, ratelimit, resilience
│   │   ├── servicelayer/         # auth, governance, ingestion, retrieval (2-stage HNSW + FTS + RRF)
│   │   ├── providers/            # NVIDIA NIM chat, embeddings, reranker + hash/mock fallbacks
│   │   ├── exports/              # PDF (ReportLab) & formula-safe Excel/CSV (OpenPyXL) generators
│   │   ├── monitoring/           # Prometheus metrics & DB health/pool gauges
│   │   ├── activity/             # Outbox worker (FOR UPDATE SKIP LOCKED) & audit hash-chain verifier
│   │   └── migrate.py            # Authoritative SQL migration runner (001..011)
│   ├── migrations/versions/      # Ordered PostgreSQL SQL migrations (pgvector, FTS, tenant_id, halfvec HNSW)
│   ├── tests/                    # Unit, security, tenant-isolation, resilience & PG integration tests
│   └── _quarantine_scaffold/     # Explicitly quarantined non-active scaffolding
├── frontend/
│   ├── public/logo.svg           # FinanceAI vector brand emblem
│   └── src/                      # Next.js 16.4.5 App Router pages, hooks & XSS-safe UI components
├── infrastructure/
│   ├── proxy/Caddyfile           # TLS, security headers, cache rules, dynamic DNS load balancing
│   └── monitoring/               # prometheus.yml & alerts.yml (10 production alert rules)
├── scripts/                      # backup_postgres.sh, restore_postgres.sh & operational helpers
├── tests/e2e/                    # Headless Playwright browser workflows & security boundary E2E tests
└── docs/                         # System design compliance audit, DR guide, incident runbook & ADRs
```

---

## Quick Start

### 1. Production Docker Compose Stack (Scaled Replicas + HTTPS Proxy)

Configure required secrets in an external `.env` / environment file (never commit secrets; use `.env.example` as a reference):

```bash
# Build & launch PostgreSQL (pgvector + WAL archiving), Redis, migrations, 2x backend, 2x outbox-worker, frontend, Caddy & Prometheus
docker compose -f compose.prod.yaml --env-file .env build
docker compose -f compose.prod.yaml --env-file .env up -d --scale backend=2 --scale outbox-worker=2

# Verify health through Caddy TLS proxy
curl -sk https://localhost/health
curl -sk https://localhost/ready
```

### 2. Local Development

```bash
# Backend API (SQLite dev mode + local dev providers)
cd backend
pip install -r requirements.txt
uvicorn app.main:app --port 8000 --reload

# Outbox worker
python -m app.activity.outbox_worker

# Frontend (Next.js 16.4.5)
cd ../frontend
npm ci
npm run dev -- -p 3001
```

### 3. Run Verification Suites

```bash
# Backend offline tests & static checks
cd backend
EMBEDDING_PROVIDER=hash LLM_PROVIDER=none python -m pytest tests -rs -q
python -m ruff check app
python -m mypy --ignore-missing-imports app

# Frontend typecheck, lint, unit tests & production build
cd ../frontend
npm run typecheck && npm run lint && npm test && npm run build
```

---

## Key Documentation

| Document | Purpose |
| :--- | :--- |
| [System Design Compliance Audit](docs/SYSTEM_DESIGN_COMPLIANCE_AUDIT.md) | 20-concept architecture audit, ADRs, benchmarks, chaos drills & test evidence |
| [PostgreSQL Disaster Recovery](docs/POSTGRES_DISASTER_RECOVERY.md) | Encrypted backup, PITR WAL replay, clean restore & streaming replica procedures |
| [Incident Response Runbook](docs/INCIDENT_RESPONSE_RUNBOOK.md) | Triage matrix and remediation workflows for all 10 Prometheus alerts |
| [Architecture Guide](docs/ARCHITECTURE.md) | Detailed service boundaries and modular monolith structure |
| [Production Deployment](docs/PRODUCTION_DEPLOYMENT.md) | Environment hardening, TLS configuration & deployment checklist |
