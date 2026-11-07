import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    print(c.execute(text("SELECT tableowner FROM pg_tables WHERE tablename='audit_events'")).fetchall())
    print(c.execute(text("SELECT current_user, (SELECT rolsuper FROM pg_roles WHERE rolname=current_user) super, (SELECT rolbypassrls FROM pg_roles WHERE rolname=current_user) bypass")).fetchall())
    print(c.execute(text("SELECT count(*) FROM audit_events")).fetchone())
