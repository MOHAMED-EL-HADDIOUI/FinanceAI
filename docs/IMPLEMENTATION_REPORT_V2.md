# Implementation Report V2
1 Implémenté: app/embeddings.py (Hash + SentenceTransformer BGE-M3 lazy), app/llm.py (none/mock/openai/ollama, structured Pydantic, retry/timeout), app/rerank.py, services.retrieve(mode/weights/filters/rerank, model-purity), grounded_answer LLM+validate_citations, app/evaluation/{dataset 32q,metrics,run_benchmark}, endpoints embedding-info/llm-info/reindex/evaluation/dataset+benchmark, frontend settings.
2 Arch: providers injectés, business logic inchangée, extractive fallback conservé.
3 DB: Chunk.embedding_model/embedding_dim (default hash-384-v1/384, migration-safe), reindex endpoint.
4 Embeddings: BGE-M3 configurable env, 1024d attendu, hash 384 test-only.
5 LLM: voir llm.py, aucun secret hardcodé.
6 Retrieval: semantic/lexical/hybrid/hybrid+rerank comparés.
7 Benchmark (réel, hash, dataset v2-synthetic-1.0, 24 answerable): semantic Recall@5 0.8542 MRR 0.6326 nDCG 0.7081; lexical 0.8542/0.7215/0.777; hybrid 0.8542/0.666/0.734; hybrid+rerank same (identity). Abstention 1.0, HitRate 0.9583. Détails docs/evaluation/RAG_V2_REPORT.md. Commande: cd backend; python -m app.evaluation.run_benchmark
8 Tests: 13 passed (5 originaux + 8 V2) après rm test_financeai.db — commande: Remove-Item test_financeai.db,financeai.db; python -m pytest backend/tests -q
9 Sécurité: citation validation rejette ids inventés, prompt injection bornée (test), clés env uniquement.
10 Perf: benchmark latencies ~0.02s (SQLite/hash, petit corpus).
11 Limites: BGE-M3/LLM/cross-encoder non activés sans install/clés/modèles; pas de pgvector/FTS natif, pas d'Alembic (create_all), frontend minimal amélioré seulement.
12 Run: cd backend; pip install -r requirements.txt; uvicorn app.main:app --port 8000 ; cd ../frontend; npm install; npm run dev. Pour sémantique réelle: pip install sentence-transformers; EMBEDDING_PROVIDER=sentence_transformers EMBEDDING_MODEL=BAAI/bge-m3 puis POST /api/v1/admin/reindex.
