import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.begin() as c:
    c.execute(text("""CREATE OR REPLACE VIEW active_documents AS SELECT * FROM documents WHERE processing_status='ready' AND lifecycle_status='in_force' AND deleted_at IS NULL AND (effective_start IS NULL OR effective_start<=CURRENT_DATE) AND (effective_end IS NULL OR effective_end>=CURRENT_DATE)"""))
    c.execute(text("""
CREATE OR REPLACE FUNCTION match_chunks(query_embedding halfvec(2048), query_text text, match_count int, filter_language text DEFAULT NULL)
RETURNS TABLE(chunk_id uuid,document_id uuid,score float,verification_status text,is_demo boolean) LANGUAGE sql STABLE AS $$
WITH vec AS (SELECT id,document_id,embedding_vec<=>query_embedding AS d FROM document_chunks ORDER BY d LIMIT 20),
lex AS (SELECT id,document_id,ts_rank(content_tsv,plainto_tsquery('simple',query_text)) AS r FROM document_chunks WHERE content_tsv @@ plainto_tsquery('simple',query_text) ORDER BY r DESC LIMIT 20)
SELECT v.id,v.document_id,1/(60+ROW_NUMBER() OVER (ORDER BY v.d))+COALESCE(l.r,0), sv.verification_status, d.is_demo FROM vec v LEFT JOIN lex l ON l.id=v.id JOIN active_documents d ON d.id=v.document_id LEFT JOIN source_verifications sv ON sv.document_id=d.id ORDER BY 3 DESC LIMIT match_count
$$"""))
print("view+function done")
with e.connect() as c:
    print("active docs", c.execute(text("SELECT count(*) FROM active_documents")).scalar())
    print("match_chunks", c.execute(text("SELECT count(*) FROM match_chunks((SELECT embedding_vec FROM document_chunks LIMIT 1),'dépense',5)")).scalar())
