import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
def q(s):
    with e.connect() as c: return [dict(r) for r in c.execute(text(s)).mappings()]
print("embedding_vec non-null", q("SELECT count(*) n FROM document_chunks WHERE embedding_vec IS NOT NULL")[0]["n"])
print("embedding text non-null", q("SELECT count(*) n FROM document_chunks WHERE embedding IS NOT NULL AND embedding<>''")[0]["n"])
print("dims distinct", q("SELECT embedding_dim,embedding_model,count(*) n FROM document_chunks GROUP BY 1,2"))
print("vector dims", q("SELECT count(*) n FROM document_chunks WHERE vector_dims(embedding_vec)<>2048")[0]["n"])
print("tsv non-null", q("SELECT count(*) n FROM document_chunks WHERE content_tsv IS NOT NULL")[0]["n"])
print("tsv generated?", q("SELECT column_name,generation_expression FROM information_schema.columns WHERE table_name='document_chunks' AND column_name='content_tsv'"))
print("message_citations FKs", q("SELECT conname,pg_get_constraintdef(oid) d FROM pg_constraint WHERE conrelid='message_citations'::regclass"))
print("pgvector", q("SELECT extversion FROM pg_extension WHERE extname='vector'"))
print("orphans/newer tables invalid uuid:")
for tbl,col in [("event_outbox","event_id"),("source_verifications","document_id"),("review_assignments","document_id"),("answer_feedback","user_id"),("user_sessions","user_id"),("user_activity_events","actor_user_id"),("lifecycle_events","document_id"),("audit_events","actor_user_id")]:
    try: print(tbl,col,q(f"SELECT count(*) n FROM {tbl}")[0]["n"])
    except Exception as ex: print(tbl,"ERR",str(ex)[:80])
