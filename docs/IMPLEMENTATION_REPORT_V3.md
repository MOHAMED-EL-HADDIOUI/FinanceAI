# Implementation Report V3
IMPLEMENTED+TESTED: app/diagnostics.py (python -m app.diagnostics, actual checks), Ollama native /api/generate adapter, dataset 50q v3-synthetic-1.0, /system/diagnostics + /admin/embeddings/info endpoints, frontend diagnostics button, 16 tests pass.
ACTIVATED (real evidence): Redis ping+set/get True; Ollama qwen3.5:2b /api/generate 200 once; MiniLM cached model loaded 384d/57.9s (proof only); hash benchmark 50q: hybrid Recall@5 0.8889 MRR 0.6588 nDCG 0.7348 HitRate 0.9722 abstention 1.0.
NOT ACTIVATED: BGE-M3 (download timeout 600s, cache 17KB incomplete — no silent hash fallback when ST selected), pgvector/Postgres (Docker daemon down, SQLite dev), Keycloak (not configured, local JWT), background worker (sync), cross-encoder (no model), structured LLM grounded (Ollama timeouts on long prompts).
BENCHMARKED: hash vs modes (see docs/evaluation/V3_BGE_BENCHMARK.md); BGE benchmark NOT run (model unavailable) — explicitly documented.
Commands: cd backend; python -m app.diagnostics; python -m pytest ../backend/tests -q (from root: python -m pytest backend/tests -q after rm *.db); python -m app.evaluation.run_benchmark; uvicorn app.main:app --port 8000
KNOWN LIMITATIONS: as above. Extractive fallback operational. No metrics fabricated.
