import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    rows=c.execute(text("SELECT column_name,data_type,udt_name FROM information_schema.columns WHERE table_name='document_chunks'")).fetchall()
    for r in rows: print(r)
    print("chunks", c.execute(text("SELECT count(*) FROM document_chunks")).scalar())
