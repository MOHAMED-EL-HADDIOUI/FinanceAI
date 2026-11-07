# FinanceAI

<div align="center">

```
    ███████╗ ██╗███╗   ██╗ █████╗ ███╗   ██╗ ██████╗███████╗ █████╗ ██╗
    ██╔════╝ ████╗  ██║██╔══██╗████╗  ██║██╔════╝██╔════╝██╔══██╗██║
    █████╗  ██╔██╗ ██║███████║██╔██╗ ██║██║     █████╗  ███████║██║
    ██╔══╝  ██║╚██╗██║██╔══██║██║╚██╗██║██║     ██╔══╝  ██╔══██║██║
    ██║     ██║ ╚████║██║  ██║██║ ╚████║╚██████╗███████╗██║  ██║██║
    ╚═╝     ╚═╝  ╚═══╝╚═╝  ╚═╝╚═╝  ╚═══╝ ╚═════╝╚══════╝╚═╝  ╚═╝╚═╝
```

### *Understand Public Finance. Discover Knowledge. Make Information Accessible.*

**Multilingual (FR · عربي · EN · ES) evidence-grounded RAG for Moroccan public-finance documentation**

![FastAPI](https://img.shields.io/badge/FastAPI-0.141-009688?style=flat-square) ![Next.js](https://img.shields.io/badge/Next.js-14-black?style=flat-square) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-336791?style=flat-square) ![NVIDIA](https://img.shields.io/badge/NVIDIA-NIM-76B900?style=flat-square) ![Tests](https://img.shields.io/badge/tests-45_passed-brightgreen?style=flat-square)

</div>

> ⚠️ **Independent demonstration project** for a State Engineer recruitment interview. Not an official Ministry application — no government affiliation, authorization or endorsement. All demo documents are **SYNTHETIC DEMONSTRATION DATA**.

---

## ✨ Features

- 🔍 **Hybrid RAG** — semantic (NVIDIA Nemotron 2048-dim) + lexical FTS, RRF fusion, reranking
- 📄 **Evidence-grounded answers** — every claim cites real document + page; abstains when evidence is insufficient
- 🏛️ **Institutional governance** — document lifecycle (draft→review→validated→published), reviewer workflow, source verification, versioning & temporal validity
- 🔐 **Security** — JWT RBAC (ADMIN / DOCUMENT_MANAGER / REVIEWER / USER), citation validation, prompt-injection boundaries, hash-chained audit trail
- 🌍 **Multilingual UI** — French, Arabic (RTL), English, Spanish
- 📊 **Observability** — Prometheus metrics, activity tracking, transactional outbox, backups

---

## 🚀 Quick Start

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --port 8000

# Frontend
cd ../frontend
npm install
npm run dev -- -p 3001   # port 6000 is reserved on Windows

# Worker
python -m app.activity.outbox_worker
```

**Demo logins:** `admin@financeai.demo / Admin123!` · `reviewer@financeai.demo / Reviewer123!` · `user@financeai.demo / User123!`

---

## 📚 Documentation

| Guide | Link |
|---|---|
| Architecture | `docs/ARCHITECTURE.md` |
| Security | `docs/SECURITY_VALIDATION_V4.md` |
| Evaluation | `docs/evaluation/` |
| Interview (FR) | `docs/interview/` |
| Deployment | `docs/PRODUCTION_DEPLOYMENT.md` |

## 🧪 Tests

```bash
EMBEDDING_PROVIDER=hash LLM_PROVIDER=none python -m pytest backend/tests -q  # 45 passed
```
