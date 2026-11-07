import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
tables=["event_outbox","source_verifications","review_assignments","user_sessions","user_activity_events","lifecycle_events","audit_events"]
with e.connect() as c:
    for t in tables:
        n=c.execute(text(f"SELECT count(*) FROM {t}")).scalar()
        print(t,n)
        if n!=0: sys.exit(f"STOP {t} non-empty")
# orphan check documents validated/uploaded
with e.connect() as c:
    print("validated_by orphans", c.execute(text("SELECT count(*) FROM documents WHERE validated_by IS NOT NULL AND validated_by NOT IN (SELECT id FROM users)")).scalar())
    print("uploaded_by orphans", c.execute(text("SELECT count(*) FROM documents WHERE uploaded_by IS NOT NULL AND uploaded_by NOT IN (SELECT id FROM users)")).scalar())
with e.begin() as c:
    # convert empty tables
    for tbl,cols in [("source_verifications",["id","document_id"]),("review_assignments",["id","document_id","reviewer_id","assigned_by"]),("lifecycle_events",["id","document_id"]),("user_sessions",["id","user_id"]),("user_activity_events",["id"]),("audit_events",["id"]),("event_outbox",["id"])]:
        rows=c.execute(text(f"SELECT column_name FROM information_schema.columns WHERE table_name='{tbl}'")).fetchall(); ex={r[0] for r in rows}
        for col in cols:
            if col in ex: c.execute(text(f"ALTER TABLE {tbl} ALTER COLUMN {col} TYPE uuid USING NULLIF({col}::text,'')::uuid"))
        if "created_at" in ex: c.execute(text(f"ALTER TABLE {tbl} ALTER COLUMN created_at TYPE timestamptz USING created_at AT TIME ZONE 'UTC'"))
    # resource_id is polymorphic (documents/conversations/etc) — no single FK by design
    # comments: no FK on actor (history survives deletion)
    c.execute(text("COMMENT ON COLUMN audit_events.actor_user_id IS 'No FK by design: audit history must survive user deletion'"))
    c.execute(text("COMMENT ON COLUMN user_activity_events.actor_user_id IS 'No FK by design: activity history must survive user deletion'"))
print("done")
