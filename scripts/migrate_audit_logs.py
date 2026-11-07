import sys,os,uuid,hashlib,json,datetime
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    rows=c.execute(text("SELECT id,user_id,action,detail,created_at FROM audit_logs")).fetchall()
    print("audit_logs",len(rows))
    mx=c.execute(text("SELECT coalesce(max(sequence_number),0) FROM audit_events")).scalar()
    for i,r in enumerate(rows):
        uid=str(r[1] or "")
        try: uuid.UUID(uid); actor=uid
        except: actor=""
        c.execute(text("INSERT INTO audit_events(id,sequence_number,actor_user_id,actor_role,action,resource_type,resource_id,outcome,previous_hash,event_hash,occurred_at) VALUES (gen_random_uuid(),:s,:a,'','migrated','audit_logs','audit_logs','SUCCESS','',:h,:t)"),{"s":mx+i+1,"a":actor,"h":hashlib.sha256((str(r[0])+r[2]).encode()).hexdigest(),"t":r[4]})
    print("migrated", c.execute(text("SELECT count(*) FROM audit_events WHERE action='migrated'")).scalar())
