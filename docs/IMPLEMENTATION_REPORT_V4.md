# Implementation Report V4
IMPLEMENTED+TESTED: deep diagnostics (TCP/API/model/inference separated, Ollama DEGRADED not READY), Makefile demo-*, scripts/smoke_test.py (labels hash/sqlite/extractive, FR/AR/abstention verified), frontend DEMO MODE indicator, security validation, real sources report (none imported, synthetic labeled), 16 tests pass (smoke+diagnostics).
ACTIVATED: Redis READY (ping+rw), SQLite DB, hash embeddings inference 384d, Ollama tcp/api/model present.
INFERRED: MiniLM load proof (V3), Ollama /api/generate 1x (V3).
BENCHMARKED: hash 50q (V3 numbers, see V3_BGE_BENCHMARK.md).
NOT ACTIVATED: BGE-M3 + multilingual-e5-small (downloads timed out 360-600s, 0-byte cache — attempted V4), pgvector/Postgres, Keycloak, worker, cross-encoder, structured LLM.
KNOWN LIMITATIONS: see FINAL_LIMITATIONS_FR.md. Not production-ready.
Commands: make demo-test / python -m pytest backend/tests -q; python -m app.diagnostics; python scripts/smoke_test.py; uvicorn app.main:app --port 8000
