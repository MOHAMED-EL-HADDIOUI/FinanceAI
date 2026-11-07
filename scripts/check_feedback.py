import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    print("feedback orphan user", c.execute(text("SELECT count(*) FROM answer_feedback WHERE user_id NOT IN (SELECT id FROM users)")).scalar())
    print("feedback orphan msg", c.execute(text("SELECT count(*) FROM answer_feedback WHERE message_id NOT IN (SELECT id FROM messages)")).scalar())
    print("match_chunks", c.execute(text("SELECT count(*) FROM match_chunks((SELECT embedding_vec FROM document_chunks LIMIT 1),'dépense',5)")).scalar())
    print("hnsw", c.execute(text("SELECT indexname FROM pg_indexes WHERE indexname='idx_chunks_hnsw'")).fetchall())
