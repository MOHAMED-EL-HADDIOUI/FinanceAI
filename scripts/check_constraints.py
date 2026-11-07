import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    for tbl in ("users","messages","documents","source_verifications","review_assignments"):
        print(tbl, c.execute(text(f"SELECT conname,pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid='{tbl}'::regclass")).fetchall())
    print("nulls", c.execute(text("SELECT (SELECT count(*) FROM messages WHERE conversation_id IS NULL),(SELECT count(*) FROM users WHERE role IS NULL)")).fetchone())
