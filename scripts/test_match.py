import sys,os,uuid
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.connect() as c:
    chunk=c.execute(text("SELECT id,document_id,embedding_vec,content FROM document_chunks LIMIT 1")).fetchone()
    emb=chunk[2]; content=chunk[3]
    cases=[("draft","ready",None,None,None),("under_review","ready",None,None,None),("validated","ready",None,None,None),("rejected","ready",None,None,None),("superseded","ready",None,None,None),("withdrawn","ready",None,None,None),("in_force","ready","past",None,None),("in_force","ready",None,"future",None),("in_force","ready",None,None,"deleted"),("in_force","pending",None,None,None),("in_force","processing",None,None,None),("in_force","failed",None,None,None),("in_force","ready",None,None,None)]
    for life,proc,eff_end,eff_start,deleted in cases:
        did=str(uuid.uuid4()); cid=str(uuid.uuid4())
        ee="2020-01-01" if eff_end=="past" else eff_end; es="2999-01-01" if eff_start=="future" else eff_start; dl="now()" if deleted else None
        c.execute(text(f"INSERT INTO documents(id,title,checksum,lifecycle_status,processing_status,effective_end,effective_start,deleted_at) VALUES (:i,'t',:k,:l,:p,:e,:s,{'now()::timestamptz' if deleted else 'NULL'})"),{"i":did,"k":f"chk-{did[:8]}","l":life,"p":proc,"e":ee,"s":es})
        c.execute(text("INSERT INTO document_chunks(id,document_id,page_number,chunk_index,content,embedding_vec) VALUES (:i,:d,1,0,:c,:v)"),{"i":cid,"d":did,"c":content,"v":emb})
    rows=c.execute(text("SELECT count(*) FROM match_chunks((SELECT embedding_vec FROM document_chunks LIMIT 1),'test',50)")).scalar()
    print("match_chunks returned",rows,"(expected 5 backfilled + 1 positive = 6)")
    c.rollback()
    print("counts", c.execute(text("SELECT (SELECT count(*) FROM documents),(SELECT count(*) FROM document_chunks)")).fetchone())
