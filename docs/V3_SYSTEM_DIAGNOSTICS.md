# V3 System Diagnostics (real, 2026-11-06)
Run: cd backend; python -m app.diagnostics
- Python 3.12.10, sentence-transformers 6.1.0 installed, NVIDIA GPU present (nvidia-smi 610.47), Ollama TCP 11434 READY, Redis TCP 6379 READY (ping+set/get verified), DB SQLite READY, pgvector DEGRADED (no Postgres running; Docker daemon unavailable), Keycloak NOT_CONFIGURED (local JWT), worker NOT_CONFIGURED (sync ingestion).
- BGE-M3: NOT ACTIVATED (download timeout 600s, cache 17KB incomplete).
- MiniLM cache proof: loaded 384d in 57.9s.
- LLM: qwen3.5:2b real /api/generate 200 once; structured timed out.
Statuses from app/diagnostics.py perform actual checks.
