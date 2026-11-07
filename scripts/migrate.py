import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
def run(name,stmts):
    print(f"== {name} ==")
    with e.begin() as c:
        for s in stmts: c.execute(text(s))
    print("OK",name)
# 001 backup
run("001_backup",[
 "CREATE TABLE IF NOT EXISTS backup_documents AS SELECT * FROM documents",
 "CREATE TABLE IF NOT EXISTS backup_document_chunks AS SELECT * FROM document_chunks",
 "CREATE TABLE IF NOT EXISTS backup_messages AS SELECT * FROM messages",
 "CREATE TABLE IF NOT EXISTS backup_audit_logs AS SELECT * FROM audit_logs",
])
# 002 types: empty-string uuids -> NULL, then cast
run("002_types",[
 "UPDATE documents SET validated_by=NULL WHERE validated_by=''",
 "UPDATE documents SET uploaded_by=NULL WHERE uploaded_by=''",
 "UPDATE documents SET supersedes_id=NULL WHERE supersedes_id=''",
 "ALTER TABLE documents ALTER COLUMN validated_by TYPE uuid USING NULLIF(validated_by,'')::uuid",
 "ALTER TABLE documents ALTER COLUMN uploaded_by TYPE uuid USING NULLIF(uploaded_by,'')::uuid",
 "ALTER TABLE documents ALTER COLUMN supersedes_id TYPE uuid USING NULLIF(supersedes_id,'')::uuid",
 "ALTER TABLE documents ALTER COLUMN version TYPE integer USING CASE WHEN version ~ '^[0-9]+$' THEN version::integer ELSE 1 END",
 "ALTER TABLE documents ALTER COLUMN publication_date TYPE date USING NULLIF(publication_date,'')::date",
 "ALTER TABLE documents ALTER COLUMN effective_start TYPE date USING NULLIF(effective_start,'')::date",
 "ALTER TABLE documents ALTER COLUMN effective_end TYPE date USING NULLIF(effective_end,'')::date",
 "ALTER TABLE documents ALTER COLUMN validated_at TYPE timestamptz USING NULLIF(validated_at,'')::timestamptz",
])
print("done 001-002")
