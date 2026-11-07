import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
u=settings.DATABASE_URL
print("db mode","postgres" if u.startswith("postgres") else "sqlite")
print("supabase host", "supabase.com" in u)
try:
    from sqlalchemy import create_engine,text
    e=create_engine(u)
    with e.connect() as c:
        print("SELECT 1", c.execute(text("SELECT 1")).scalar())
        print("public tables", c.execute(text("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'")).scalar())
        print("pgvector installed", c.execute(text("SELECT count(*) FROM pg_extension WHERE extname='vector'")).scalar())
        rows=c.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")).fetchall()
        print("tables list", [r[0] for r in rows][:20])
except Exception as ex:
    print("ERROR", type(ex).__name__, str(ex)[:300])
