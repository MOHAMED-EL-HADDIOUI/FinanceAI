import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.begin() as c:
    c.execute(text("CREATE TABLE IF NOT EXISTS backup_documents_v12 AS SELECT * FROM documents"))
    print("backup", c.execute(text("SELECT count(*) FROM backup_documents_v12")).scalar())
    c.execute(text("ALTER TABLE lifecycle_events ADD COLUMN IF NOT EXISTS note text"))
    c.execute(text("UPDATE documents SET lifecycle_status='in_force', processing_status='ready' WHERE lifecycle_status IS NULL OR lifecycle_status='published'"))
    c.execute(text("UPDATE documents SET processing_status='ready' WHERE processing_status='indexed'"))
    for r in c.execute(text("SELECT id FROM documents")).fetchall():
        c.execute(text("INSERT INTO lifecycle_events(id,document_id,actor,action,prev_state,new_state,note,created_at) VALUES (gen_random_uuid(),:d,'migration','backfill','none','in_force','assigned by migration; no review performed; demo data',now())"),{"d":str(r[0])})
    c.execute(text("ALTER TABLE documents ALTER COLUMN lifecycle_status SET DEFAULT 'draft'"))
    c.execute(text("ALTER TABLE documents ALTER COLUMN processing_status SET DEFAULT 'pending'"))
    # constraints (drop existing if rerun)
    c.execute(text("ALTER TABLE documents DROP CONSTRAINT IF EXISTS chk_lifecycle"))
    c.execute(text("ALTER TABLE documents ADD CONSTRAINT chk_lifecycle CHECK (lifecycle_status IN ('draft','under_review','validated','in_force','superseded','withdrawn','rejected'))"))
    c.execute(text("ALTER TABLE documents DROP CONSTRAINT IF EXISTS chk_processing"))
    c.execute(text("ALTER TABLE documents ADD CONSTRAINT chk_processing CHECK (processing_status IN ('pending','processing','ready','failed'))"))
print("backfill+constraints done")
with e.connect() as c:
    print(c.execute(text("SELECT id,lifecycle_status,processing_status FROM documents LIMIT 5")).fetchall())
    print(c.execute(text("SELECT actor,prev_state,new_state,note FROM lifecycle_events")).fetchall())
