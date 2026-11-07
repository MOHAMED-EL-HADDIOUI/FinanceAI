# V2 Discovery
- Embeddings: services.embed() hash MD5 tokens -> 384-dim normalized JSON in Chunk.embedding (Text). No model metadata/version stored.
- Retrieval: cosine(vector) vs lexical token-overlap, RRF k=60 unweighted, top_k=5, no filters, no rerank, no Postgres FTS/pgvector (SQLite-compatible Python).
- Generation: grounded_answer extractive verbatim top chunk, citations=ranked[:3] from retrieved set only, abstain if relevance<0.15. No LLM.
- API: /api/v1/auth/session, /me, /documents CRUD+pages, /chat/completions, /conversations, /evaluation/run (Recall@5 only), /admin/dashboard, /retrieval/search. ChatReq{question,conversation_id}.
- Tests: backend/tests/test_api.py 5 tests pass (auth/RBAC, citation, abstention, Arabic, upload/eval).
- DB: SQLAlchemy create_all, no Alembic migrations present; adding metadata columns needs migration-safe defaults (SQLite/Postgres compatible, new columns nullable/default).
- Compat: keep embed/retrieve/grounded_answer signatures, keep DEFAULT embedding=hash for tests/offline, add provider abstraction + metadata fields with defaults so old rows remain readable. Never mix embedding models: retrieve() filters by active model id stored on chunk.
