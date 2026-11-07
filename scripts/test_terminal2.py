import sys,os,uuid
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    did=str(uuid.uuid4())
    c.execute(text("INSERT INTO documents(id,title,checksum,lifecycle_status,processing_status) VALUES (:i,'t','chk-t2','draft','ready')"),{"i":did})
    for old,new in [("draft","under_review"),("under_review","validated"),("validated","in_force"),("in_force","withdrawn")]:
        c.execute(text(f"UPDATE documents SET lifecycle_status='{new}' WHERE id='{did}'")); print(old,"->",new,"ok")
    for target in ("in_force","draft"):
        try:
            with c.begin_nested():
                c.execute(text(f"UPDATE documents SET lifecycle_status='{target}' WHERE id='{did}'"))
            print("withdrawn->",target,"UNEXPECTED OK")
        except Exception: print("withdrawn->",target,"rejected (savepoint rollback)")
    c.rollback()
    print("counts", c.execute(text("SELECT (SELECT count(*) FROM documents),(SELECT count(*) FROM lifecycle_events)")).fetchone())
