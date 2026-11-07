# 60 questions (résumés)
Architecture: 1 Pourquoi monolithe modulaire? Fiabilité, extraction future. 2 Séparation frontend/backend? API versionnée. 3 DI? services purs testables.
Bases: 4 Normalisation? users/documents/chunks. 5 Index? FK, checksum unique logique. 6 pgvector? cosinusne. 7 Migrations? Alembic prévu.
API: 8 REST versionnée /api/v1. 9 Erreurs cohérentes HTTP. 10 Pagination à ajouter.
Sécurité: 11 RBAC backend. 12 JWT signé HS256. 13 Injection SQL? ORM paramétré. 14 Upload malveillant? ext/taille/checksum. 15 Audit logs.
Distribué: 16 Redis jobs. 17 Idempotence checksum. 18 Health /health /ready.
RAG: 19 Hybride pourquoi? 20 RRF formule 1/(k+rank). 21 Chunking 600/80 préserve pages. 22 Abstention seuil 0.15. 23 Citations jamais inventées: issues des chunks. 24 Prompt injection: documents non fiables, pas d'outils. 25 Évaluation Recall@5.
IA fiabilité: extractif, pas de conclusion juridique, confiance=relevance retrieval. Multilingue détection script AR. Limites voir LIMITATIONS_AND_TRADEOFFS.
Questions détaillées supplémentaires (26-60) explorent: embeddings hash vs modèles, reranking cross-encoder, streaming SSE, RTL, tests RBAC, OCR, coûts LLM, observabilité, etc. — réponses dans code/tests.
