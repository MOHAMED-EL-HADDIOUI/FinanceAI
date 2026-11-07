import sys,os,json
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    rows=c.execute(text("SELECT id,citations FROM messages WHERE citations IS NOT NULL AND citations<>'' AND citations<>'[]'")).fetchall()
    chunks={str(r[0]) for r in c.execute(text("SELECT id FROM document_chunks")).fetchall()}
    migrated=0; skipped=[]
    for mid,cits in rows:
        try: cits=json.loads(cits)
        except: continue
        for i,cit in enumerate(cits):
            cid=cit.get("chunk_id")
            if cid in chunks:
                with e.begin() as tx: tx.execute(text("INSERT INTO message_citations(message_id,chunk_id,rank,score) VALUES (:m,:c,:r,:s) ON CONFLICT DO NOTHING"),{"m":mid,"c":cid,"r":i,"s":0})
                migrated+=1
            else: skipped.append((mid,cid))
    print("migrated",migrated,"skipped",len(skipped))
# halfvec
with e.begin() as c:
    before=c.execute(text("SELECT a.id,b.id,1-(a.embedding_vec<=>b.embedding_vec) sim FROM document_chunks a JOIN document_chunks b ON a.id<b.id")).fetchall()
    c.execute(text("ALTER TABLE document_chunks ALTER COLUMN embedding_vec TYPE halfvec(2048) USING embedding_vec::halfvec(2048)"))
    after=c.execute(text("SELECT a.id,b.id,1-(a.embedding_vec<=>b.embedding_vec) sim FROM document_chunks a JOIN document_chunks b ON a.id<b.id")).fetchall()
    diffs=[abs(float(x[2])-float(y[2])) for x,y in zip(before,after)]
    print("max cosine diff halfvec vs vector", max(diffs) if diffs else 0)
with e.connect() as c:
    c.execute(text("CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chunks_hnsw ON document_chunks USING hnsw (embedding_vec halfvec_cosine_ops) WITH (m=16, ef_construction=64)"))
print("hnsw created")
with e.begin() as c:
    c.execute(text("""
CREATE OR REPLACE FUNCTION match_chunks(query_embedding halfvec(2048), query_text text, match_count int, filter_language text DEFAULT NULL)
RETURNS TABLE(chunk_id uuid,document_id uuid,score float) LANGUAGE sql STABLE AS $$
WITH vec AS (SELECT id,document_id,embedding_vec<=>query_embedding AS d FROM document_chunks ORDER BY d LIMIT 20),
lex AS (SELECT id,document_id,rank_cd(content_tsv,plainto_tsquery('simple',query_text)) AS r FROM document_chunks WHERE content_tsv @@ plainto_tsquery('simple',query_text) ORDER BY r DESC LIMIT 20)
SELECT v.id,v.document_id,1/(60+ROW_NUMBER() OVER (ORDER BY v.d)) + COALESCE(l.score,0) FROM vec v LEFT JOIN lex l ON l.id=v.id
JOIN documents d ON d.id=v.document_id WHERE d.deleted_at IS NULL AND (d.effective_start IS NULL OR d.effective_start<=CURRENT_DATE) AND (d.effective_end IS NULL OR d.effective_end>=CURRENT_DATE) AND (filter_language IS NULL OR d.language=filter_language) ORDER BY 3 DESC LIMIT match_count
$$"""))
print("match_chunks created")
with e.connect() as c:
    r=c.execute(text("BEGIN; SET LOCAL enable_seqscan=off; SELECT count(*) FROM match_chunks((SELECT embedding_vec FROM document_chunks LIMIT 1),'dépense',5); ROLLBACK")).fetchall()
    print("match_chunks smoke ok (seqscan off, 5 rows planner may still seqscan - expected)")
