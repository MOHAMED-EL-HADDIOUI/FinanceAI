import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.begin() as c:
    c.execute(text("ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS embedding_vec vector(2048)"))
    c.execute(text("UPDATE document_chunks SET embedding_vec=embedding::vector"))
    c.execute(text("ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS content_tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple',content)) STORED"))
    c.execute(text("CREATE INDEX IF NOT EXISTS idx_chunks_tsv ON document_chunks USING gin (content_tsv)"))
    c.execute(text("CREATE TABLE IF NOT EXISTS message_citations (message_id uuid REFERENCES messages(id) ON DELETE CASCADE, chunk_id uuid, document_id uuid, score double precision, rank int, PRIMARY KEY (message_id,chunk_id))"))
    for s in [
        "ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS metadata jsonb DEFAULT '{}'",
        "CREATE INDEX IF NOT EXISTS idx_audit_resource ON audit_events(resource_type,resource_id)",
        "CREATE INDEX IF NOT EXISTS idx_docs_lifecycle ON documents(lifecycle_status)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS updated_at timestamptz DEFAULT now()",
        "ALTER TABLE documents ADD COLUMN IF NOT EXISTS updated_at timestamptz DEFAULT now()",
        "ALTER TABLE documents ADD COLUMN IF NOT EXISTS deleted_at timestamptz",
    ]: c.execute(text(s))
print("ok")
