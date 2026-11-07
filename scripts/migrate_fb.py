import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.begin() as c:
    c.execute(text("CREATE TABLE IF NOT EXISTS backup_answer_feedback AS SELECT * FROM answer_feedback"))
    c.execute(text("DELETE FROM answer_feedback WHERE message_id=''"))
    print("backup count", c.execute(text("SELECT count(*) FROM backup_answer_feedback")).scalar())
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
print("done")
