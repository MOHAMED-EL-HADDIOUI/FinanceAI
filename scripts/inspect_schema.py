import sys,os,json
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
def q(sql):
    with e.connect() as c: return [dict(r) for r in c.execute(text(sql)).mappings()]
print("== tables =="); print(json.dumps(q("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY 1"),indent=1))
print("== row counts ==")
for t in ["users","documents","document_chunks","conversations","messages","answer_feedback","audit_events","audit_logs","user_activity_events","user_sessions","review_assignments","source_verifications","lifecycle_events","event_outbox"]:
    try: print(t, q(f"SELECT count(*) n FROM {t}")[0]["n"])
    except Exception as ex: print(t,"ERR",str(ex)[:120])
print("== columns =="); print(json.dumps(q("SELECT table_name,column_name,data_type,udt_name,column_default,is_nullable FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name,ordinal_position"),indent=1)[:4000])
print("== indexes =="); print(json.dumps(q("SELECT indexname,indexdef FROM pg_indexes WHERE schemaname='public'"),indent=1)[:2000])
print("== constraints =="); print(json.dumps(q("SELECT conname,contype FROM pg_constraint WHERE connamespace='public'::regnamespace"),indent=1)[:2000])
print("== pgvector =="); print(q("SELECT name,installed_version FROM pg_available_extensions WHERE name='vector'"))
print("== embedding dims =="); print(q("SELECT embedding_dim,count(*) n FROM document_chunks GROUP BY 1"))
print("== embedding parse ==")
with e.connect() as c:
    r=c.execute(text("SELECT embedding FROM document_chunks LIMIT 3")).fetchall()
    for row in r:
        v=row[0] or "[]"
        try:
            import json as j; arr=j.loads(v); print("dim",len(arr))
        except Exception as ex: print("unparseable",str(ex)[:80])
print("== varchar UUID validity counts (invalid = not uuid) ==")
for tbl,col in [("source_verifications","document_id"),("review_assignments","document_id"),("lifecycle_events","document_id"),("user_sessions","user_id"),("answer_feedback","user_id"),("user_activity_events","actor_user_id"),("audit_events","actor_user_id"),("event_outbox","event_id")]:
    try: print(tbl,col, q(f"SELECT count(*) n FROM {tbl} WHERE {col}<>'' AND {col} NOT SIMILAR TO '[0-9a-fA-F]{{8}}-[0-9a-fA-F]{{4}}-[0-9a-fA-F]{{4}}-[0-9a-fA-F]{{4}}-[0-9a-fA-F]{{12}}'")[0]["n"])
    except Exception as ex: print(tbl,"ERR",str(ex)[:100])
print("== orphans ==")
print("chunks orphan docs", q("SELECT count(*) n FROM document_chunks WHERE document_id NOT IN (SELECT id FROM documents)")[0]["n"])
print("messages orphan conv", q("SELECT count(*) n FROM messages WHERE conversation_id NOT IN (SELECT id FROM conversations)")[0]["n"])
print("conversations orphan users", q("SELECT count(*) n FROM conversations WHERE user_id NOT IN (SELECT id FROM users)")[0]["n"])
