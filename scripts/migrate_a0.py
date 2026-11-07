import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    r=c.execute(text("SELECT count(*) n FROM messages WHERE citations IS NOT NULL AND citations<>'' AND citations<>'[]'")).scalar()
    print("messages with citations",r)
    rows=c.execute(text("SELECT citations FROM messages WHERE citations IS NOT NULL AND citations<>'' AND citations<>'[]' LIMIT 3")).fetchall()
    for row in rows: print(str(row[0])[:200])
with e.begin() as c:
    c.execute(text("ALTER TABLE message_citations ADD CONSTRAINT fk_cit_chunk FOREIGN KEY (chunk_id) REFERENCES document_chunks(id) ON DELETE RESTRICT"))
    c.execute(text("CREATE INDEX IF NOT EXISTS idx_cit_chunk ON message_citations(chunk_id)"))
    c.execute(text("ALTER TABLE message_citations DROP COLUMN IF EXISTS document_id"))
print("A0 done: chunk FK added, document_id dropped (derive via chunk->document join)")
