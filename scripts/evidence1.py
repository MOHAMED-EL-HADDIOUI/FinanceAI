import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    print(c.execute(text("SELECT pg_get_functiondef(oid) FROM pg_proc WHERE proname='log_lifecycle'")).scalar()[:1200])
    print("lifecycle_events count", c.execute(text("SELECT count(*) FROM lifecycle_events")).scalar())
    print("actor setting", c.execute(text("SELECT current_setting('app.actor',true)")).scalar())
