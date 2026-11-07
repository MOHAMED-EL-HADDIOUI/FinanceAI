import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    print("null checks", c.execute(text("SELECT (SELECT count(*) FROM messages WHERE conversation_id IS NULL OR role='' OR content=''),(SELECT count(*) FROM conversations WHERE user_id IS NULL),(SELECT count(*) FROM document_chunks WHERE document_id IS NULL OR content='' OR chunk_index IS NULL)")).fetchone())
    print("roles", c.execute(text("SELECT DISTINCT role FROM users")).fetchall())
with e.begin() as c:
    for s in [
        "ALTER TABLE messages ALTER COLUMN conversation_id SET NOT NULL",
        "ALTER TABLE messages ALTER COLUMN role SET NOT NULL",
        "ALTER TABLE messages ALTER COLUMN content SET NOT NULL",
        "ALTER TABLE conversations ALTER COLUMN user_id SET NOT NULL",
        "ALTER TABLE users ALTER COLUMN role SET NOT NULL",
        "ALTER TABLE users ALTER COLUMN role SET DEFAULT 'USER'",
        "ALTER TABLE document_chunks ALTER COLUMN document_id SET NOT NULL",
        "ALTER TABLE document_chunks ALTER COLUMN content SET NOT NULL",
        "ALTER TABLE document_chunks ALTER COLUMN chunk_index SET NOT NULL",
        "ALTER TABLE users ADD CONSTRAINT chk_role CHECK (role IN ('ADMIN','DOCUMENT_MANAGER','REVIEWER','USER'))",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_email_ci ON users(lower(email))",
    ]: c.execute(text(s))
print("STEP C done")
