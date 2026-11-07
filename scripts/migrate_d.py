import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.begin() as c:
    # audit_events bigint seq (no gaps: max+1 in function, UNIQUE NOT NULL)
    c.execute(text("ALTER TABLE audit_events ALTER COLUMN sequence_number TYPE bigint USING sequence_number::bigint"))
    c.execute(text("ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS request_id uuid"))
    c.execute(text("ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS ip inet"))
    c.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_audit_seq ON audit_events(sequence_number)"))
    # outbox jsonb
    c.execute(text("ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS payload_json jsonb DEFAULT '{}'"))
    c.execute(text("ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS last_error text"))
    c.execute(text("ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS next_retry_at timestamptz"))
    c.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_outbox_event2 ON event_outbox(event_id)"))
    c.execute(text("CREATE INDEX IF NOT EXISTS idx_outbox_pending_retry ON event_outbox(processing_status,next_retry_at)"))
    # sessions
    c.execute(text("ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS token_hash text"))
    c.execute(text("ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS expires_at timestamptz"))
    c.execute(text("ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS ip inet"))
    c.execute(text("ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS user_agent text"))
    c.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_session_token ON user_sessions(token_hash)"))
print("D schema done")
