# V4 System Status (2026-11-06, real diagnostics)
DEMO/SQLite mode. Embeddings: hash READY inference 384d (test-only, NOT multilingual semantic). BGE-M3/e5-small: NOT ACTIVATED (downloads timed out 360-600s, 0-byte cache). MiniLM cache: loaded earlier, English-centric, not default.
Ollama: tcp+api+model_present READY, generation DEGRADED (1x /api/generate success, structured timeouts) — not READY from TCP.
Redis: READY (ping+read/write). DB SQLite READY, pgvector NOT_VERIFIED. Keycloak NOT_CONFIGURED. Worker NOT_CONFIGURED.
LLM: none (extractive). Benchmark hash 50q as V3.
