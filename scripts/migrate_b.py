import sys,os,re
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
pat=re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
with e.connect() as c:
    rows=c.execute(text("SELECT id,user_id,message_id FROM answer_feedback")).fetchall()
    bad=[r for r in rows if not all(pat.match(str(x)) for x in r)]
    print("answer_feedback rows",len(rows),"invalid uuid",len(bad))
    if bad: sys.exit("STOP invalid uuids")
    orphans=c.execute(text("SELECT id FROM answer_feedback WHERE user_id NOT IN (SELECT id FROM users) OR message_id NOT IN (SELECT id FROM messages)")).fetchall()
    print("orphans",len(orphans))
    if orphans: sys.exit("STOP orphans")
    dups=c.execute(text("SELECT user_id,message_id,count(*) n FROM answer_feedback GROUP BY 1,2 HAVING count(*)>1")).fetchall()
    print("dup pairs",len(dups))
with e.begin() as c:
    c.execute(text("CREATE TABLE IF NOT EXISTS backup_answer_feedback AS SELECT * FROM answer_feedback"))
    for col in ("id","user_id","message_id"):
        c.execute(text(f"ALTER TABLE answer_feedback ALTER COLUMN {col} TYPE uuid USING {col}::uuid"))
    c.execute(text("ALTER TABLE answer_feedback ALTER COLUMN id SET DEFAULT gen_random_uuid()"))
    c.execute(text("ALTER TABLE answer_feedback ALTER COLUMN created_at TYPE timestamptz USING created_at AT TIME ZONE 'UTC'"))
    c.execute(text("ALTER TABLE answer_feedback ALTER COLUMN created_at SET DEFAULT now()"))
    c.execute(text("ALTER TABLE answer_feedback ADD CONSTRAINT fk_fb_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE"))
    c.execute(text("ALTER TABLE answer_feedback ADD CONSTRAINT fk_fb_msg FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE CASCADE"))
    c.execute(text("CREATE INDEX IF NOT EXISTS idx_fb_user ON answer_feedback(user_id)"))
    c.execute(text("CREATE INDEX IF NOT EXISTS idx_fb_msg ON answer_feedback(message_id)"))
    c.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_fb_pair ON answer_feedback(user_id,message_id)"))
print("answer_feedback done")
# other tables (empty): convert uuid/timestamptz generically
with e.begin() as c:
    for tbl,cols in [("source_verifications",["id","document_id"]),("review_assignments",["id","document_id","reviewer_id","assigned_by"]),("lifecycle_events",["id","document_id"]),("user_sessions",["id","user_id"]),("user_activity_events",["id","actor_user_id"]),("audit_events",["id","actor_user_id"]),("event_outbox",["id","event_id"])]:
        rows=c.execute(text(f"SELECT column_name FROM information_schema.columns WHERE table_name='{tbl}'")).fetchall()
        existing={r[0] for r in rows}
        for col in cols:
            if col in existing and col not in ("id",):
                try: c.execute(text(f"ALTER TABLE {tbl} ALTER COLUMN {col} TYPE uuid USING NULLIF({col},'')::uuid"))
                except Exception as ex: print(tbl,col,"skip",str(ex)[:80])
        if "created_at" in existing:
            try: c.execute(text(f"ALTER TABLE {tbl} ALTER COLUMN created_at TYPE timestamptz USING created_at AT TIME ZONE 'UTC'"))
            except: pass
print("other tables done")
