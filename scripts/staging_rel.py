import os, json, sys
os.environ["DATABASE_URL"] = "postgresql+psycopg2://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_staging"
os.environ.setdefault("EMBEDDING_PROVIDER", "nvidia")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.core.database import SessionLocal
from app.servicelayer.retrieval_service import hybrid_retrieve, chunks_by_query
with SessionLocal() as db:
    chunks = chunks_by_query(db)
    print("pool", len(chunks), {c["embedding_model"] for c in chunks})
    for q in ["xyzzy unrelated quantum question zzz", "Quelles sont les étapes de la dépense publique ?"]:
        r = hybrid_retrieve(db, q, top_k=3)
        print(q, [(c["id"][:8], round(c.get("relevance", 0), 3)) for c in r])
