import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    print("unknown actor", c.execute(text("SELECT count(*) FROM lifecycle_events WHERE actor='unknown'")).scalar())
    print("docs", c.execute(text("SELECT count(*) FROM documents")).scalar())
    print("lifecycle", c.execute(text("SELECT count(*) FROM lifecycle_events")).scalar())
