import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.begin() as c:
    c.execute(text("CREATE ROLE app_backend LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE"))
    for tbl in ["users","documents","document_chunks","conversations","messages","answer_feedback","audit_events","user_activity_events","user_sessions","lifecycle_events","source_verifications","review_assignments","event_outbox","message_citations","audit_logs"]:
        try: c.execute(text(f"GRANT SELECT,INSERT,UPDATE,DELETE ON {tbl} TO app_backend"))
        except: pass
    c.execute(text("REVOKE UPDATE,DELETE,TRUNCATE ON audit_events FROM app_backend"))
    c.execute(text("ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM anon,authenticated,PUBLIC"))
print("app_backend created (audit UPDATE/DELETE/TRUNCATE revoked)")
