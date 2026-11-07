import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
def run(name,stmts):
    print(f"== {name} ==")
    with e.begin() as c:
        for s in stmts: c.execute(text(s))
    print("OK",name)
run("003_constraints",[
 "ALTER TABLE documents ADD CONSTRAINT chk_dates CHECK (effective_end IS NULL OR effective_start IS NULL OR effective_end>=effective_start)",
 "ALTER TABLE messages ADD CONSTRAINT chk_conf CHECK (confidence BETWEEN 0 AND 1)",
 "ALTER TABLE documents ADD CONSTRAINT uq_checksum UNIQUE (checksum)",
 "ALTER TABLE document_chunks ADD CONSTRAINT uq_chunk UNIQUE (document_id,chunk_index)",
 "ALTER TABLE conversations ADD CONSTRAINT fk_conv_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE",
 "ALTER TABLE messages ADD CONSTRAINT fk_msg_conv FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE",
 "ALTER TABLE document_chunks ADD CONSTRAINT fk_chunk_doc FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE",
 "ALTER TABLE documents ADD CONSTRAINT fk_supersedes FOREIGN KEY (supersedes_id) REFERENCES documents(id) ON DELETE SET NULL",
])
run("004_rag",[
 "ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS embedding_vec vector(2048)",
 "UPDATE document_chunks SET embedding_vec = embedding::vector",
 "CREATE INDEX IF NOT EXISTS idx_chunks_hnsw ON document_chunks USING ivfflat (embedding_vec vector_cosine_ops)",
 "ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS content_tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple',content)) STORED",
 "CREATE INDEX IF NOT EXISTS idx_chunks_tsv ON document_chunks USING gin (content_tsv)",
 "CREATE TABLE IF NOT EXISTS message_citations (message_id uuid REFERENCES messages(id) ON DELETE CASCADE, chunk_id uuid, document_id uuid, score double precision, rank int, PRIMARY KEY (message_id,chunk_id))",
])
run("005_audit",[
 "ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS metadata jsonb DEFAULT '{}'",
 "ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS request_id text",
 "ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS payload_json jsonb DEFAULT '{}'",
 "ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS next_retry_at timestamptz",
 "ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS last_error text",
 "CREATE UNIQUE INDEX IF NOT EXISTS uq_outbox_event ON event_outbox(event_id)",
 "CREATE INDEX IF NOT EXISTS idx_outbox_status ON event_outbox(processing_status,created_at)",
 "CREATE INDEX IF NOT EXISTS idx_audit_resource ON audit_events(resource_type,resource_id)",
 "CREATE INDEX IF NOT EXISTS idx_docs_lifecycle ON documents(lifecycle_status)",
 "ALTER TABLE users ADD COLUMN IF NOT EXISTS updated_at timestamptz DEFAULT now()",
 "ALTER TABLE documents ADD COLUMN IF NOT EXISTS updated_at timestamptz DEFAULT now()",
 "ALTER TABLE documents ADD COLUMN IF NOT EXISTS deleted_at timestamptz",
])
print("done")
