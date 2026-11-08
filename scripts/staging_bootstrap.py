import os, sys
os.environ["DATABASE_URL"] = os.getenv("STAGING_DB_URL", "postgresql+psycopg2://hiravo_owner:CHANGE-ME-owner-password@localhost:5432/financeai_staging")
os.environ.setdefault("EMBEDDING_PROVIDER", "hash")
os.environ.setdefault("LLM_PROVIDER", "none")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.main import init_db
init_db()
print("bootstrap ok")
