import hashlib, json, os, datetime
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, select, func, text
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
from app.core.config import settings
from app.models import Base, User, Document, Chunk, Conversation, Message, AuditLog, Feedback, LifecycleEvent, ReviewAssignment, SourceVerification, ActivityEvent, AuditEvent, UserSession
from app.activity_service import record_activity, record_audit, verify_chain
from app.services import embed, chunk_text, retrieve, grounded_answer, detect_lang, normalize, evaluate, validate_citations
from app.embeddings import embedding_info, get_embedding_provider
from app.llm import get_llm_provider
import jwt

engine=create_engine(settings.DATABASE_URL, connect_args={"check_same_thread":False} if settings.DATABASE_URL.startswith("sqlite") else {})
SessionLocal=sessionmaker(bind=engine, autoflush=False)
Base.metadata.create_all(engine)

def get_db():
    db=SessionLocal()
    try: yield db
    finally: db.close()

import os as _os
def hash_pw(p):
    salt=_os.urandom(16); h=hashlib.pbkdf2_hmac("sha256",p.encode(),salt,600000)
    return f"pbkdf2_sha256$600000${salt.hex()}${h.hex()}"
def verify_pw(p,stored):
    try:
        _,it,salt,hh=stored.split("$"); h=hashlib.pbkdf2_hmac("sha256",p.encode(),bytes.fromhex(salt),int(it)); import hmac as _hm; return _hm.compare_digest(h.hex(),hh)
    except Exception: return False
def make_token(u): return jwt.encode({"sub":str(u.id),"email":u.email,"role":u.role}, settings.SECRET_KEY, algorithm="HS256")

from fastapi.security import HTTPBearer
bearer=HTTPBearer(auto_error=False)
def current_user(cred=Depends(bearer), db=Depends(get_db)):
    if not cred: raise HTTPException(401,"Missing token")
    try: payload=jwt.decode(cred.credentials, settings.SECRET_KEY, algorithms=["HS256"])
    except Exception: raise HTTPException(401,"Invalid token")
    u=db.query(User).filter(User.id==payload["sub"]).first()
    if not u: raise HTTPException(401,"User not found")
    return u

PERMISSIONS={"ADMIN":["*"],"DOCUMENT_MANAGER":["documents:upload","documents:edit_draft","documents:submit_review","documents:manage_versions"],"REVIEWER":["documents:view_review_queue","documents:review","documents:verify_source"],"USER":[]}
def require_role(*roles):
    def dep(u=Depends(current_user)):
        if u.role not in roles: raise HTTPException(403,"Forbidden")
        return u
    return dep
def require_perm(perm):
    def dep(u=Depends(current_user)):
        allowed=PERMISSIONS.get(u.role,[])
        if perm not in allowed and "*" not in allowed: raise HTTPException(403,"Forbidden")
        return u
    return dep

def audit(db,user_id,action,detail=""):
    db.add(AuditLog(user_id=user_id,action=action,detail=detail)); db.commit()

DEMO=[
 ("Guide de démonstration — Exécution de la dépense publique","Dépenses publiques","fr","Les principales étapes de l'exécution de la dépense publique sont : l'engagement, la liquidation, l'ordonnancement et le paiement. L'engagement constate l'affectation des crédits. L'ordonnancement est l'acte par lequel l'ordonnateur donne l'ordre de payer."),
 ("Guide de démonstration — Trésorerie Générale","Trésorerie générale","fr","La Trésorerie Générale du Royaume assure la gestion des deniers publics, le paiement des dépenses et la reddition des comptes. Elle centralise les recettes et exécute les paiements ordonnancés."),
 ("Demo Guide — Public Procurement","Marchés publics","en","Public procurement in this demonstration guide is governed by principles of transparency, competition and equal treatment of bidders. Thresholds and procedures are described in the sample policy."),
 ("دليل تجريبي — الخزينة العامة","Trésorerie générale","ar","الخزينة العامة للمملكة مسؤولة عن تدبير الأموال العمومية وأداء النفقات. تشمل مهامها تحصيل المداخيل وتنفيذ المدفوعات."),
 ("Guide de démonstration — Investissements publics","Investissements publics","fr","Les investissements publics sont programmés dans le cadre de la loi de finances et suivis par indicateurs d'exécution budgétaire."),
]

def seed(db):
    if db.query(User).count()==0:
        for email,role,pw in [("admin@financeai.demo","ADMIN","Admin123!"),("manager@financeai.demo","DOCUMENT_MANAGER","Manager123!"),("reviewer@financeai.demo","REVIEWER","Reviewer123!"),("user@financeai.demo","USER","User123!")]:
            db.add(User(email=email,role=role,password_hash=hash_pw(pw)))
        db.commit()
    if db.query(Document).count()==0:
        for title,cat,lang,content in DEMO:
            doc=Document(title=title,category=cat,language=lang,content=content,is_demo=True,checksum=hashlib.sha256(content.encode()).hexdigest(),lifecycle_status="in_force",processing_status="ready")
            db.add(doc); db.flush()
            prov=get_embedding_provider()
            for c in chunk_text(content,page=1):
                db.add(Chunk(document_id=doc.id,page_number=c["page_number"],chunk_index=c["chunk_index"],content=c["content"],content_hash=c["content_hash"],language=lang,embedding=json.dumps(embed(c["content"])),embedding_model=prov.get_model_name(),embedding_dim=prov.get_embedding_dimension()))
        db.commit()

app=FastAPI(title="FinanceAI",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:3000"],allow_methods=["*"],allow_headers=["*"],allow_credentials=True)

@app.on_event("startup")
def startup():
    with SessionLocal() as db: seed(db)

@app.get("/metrics")
def metrics_prometheus(db=Depends(get_db)):
    from app.monitoring.prometheus import exposition
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(exposition(db),media_type="text/plain")
@app.get("/health")
def health(): return {"status":"ok","env":settings.ENV}
@app.get("/ready")
def ready(db=Depends(get_db)):
    from sqlalchemy import text
    try: db.execute(text("SELECT 1")); dbok=True
    except Exception: dbok=False
    return {"status":"ready" if dbok else "degraded","db":dbok,"documents":db.query(Document).count(),"prod_issues":__import__("app.core.config",fromlist=["validate_production"]).validate_production()}

class RegisterReq(BaseModel): email:str; password:str
@app.post("/api/v1/auth/register")
def register(body:RegisterReq, db=Depends(get_db)):
    if db.query(User).filter(User.email==body.email).first(): raise HTTPException(409,"User exists")
    if len(body.password)<8: raise HTTPException(400,"Password too short")
    u=User(email=body.email,role="USER",password_hash=hash_pw(body.password)); db.add(u); record_activity(db,"","", "auth.register","AUTH","REGISTER"); db.commit(); return {"id":str(u.id),"email":u.email}
class ForgotReq(BaseModel): email:str
@app.post("/api/v1/auth/forgot")
def forgot(body:ForgotReq, db=Depends(get_db)):
    # Demo: no email sent; token returned only in dev (never in production)
    import secrets; tok=secrets.token_urlsafe(16)
    record_activity(db,"","", "auth.password_reset_requested","AUTH","RESET_REQUEST"); db.commit()
    return {"detail":"If account exists, reset link sent (demo: token not stored)","dev_token":tok if settings.ENV!="production" else None}
class Login(BaseModel): email:str; password:str
@app.post("/api/v1/auth/session")
def login(body:Login, db=Depends(get_db)):
    u=db.query(User).filter(User.email==body.email).first()
    if not u or not verify_pw(body.password,u.password_hash):
        record_activity(db,"", "", "auth.login_failed","SECURITY","LOGIN_FAILED",outcome="FAILURE"); db.commit(); raise HTTPException(401,"Invalid credentials")
    audit(db,u.id,"login",body.email)
    record_activity(db,u.id,u.role,"auth.login_success","AUTH","LOGIN"); record_audit(db,u.id,u.role,"LOGIN")
    db.add(UserSession(user_id=str(u.id))); db.commit()
    return {"access_token":make_token(u),"token_type":"bearer","role":u.role}
@app.get("/api/v1/auth/me")
def me(u=Depends(current_user)): return {"id":u.id,"email":u.email,"role":u.role}

@app.get("/api/v1/documents")
def list_docs(db=Depends(get_db), u=Depends(current_user)):
    docs=db.query(Document).all()
    return [{"id":str(d.id),"title":d.title,"category":d.category,"language":d.language,"status":"active" if d.lifecycle_status=="in_force" else "inactive","processing_status":d.processing_status,"lifecycle_status":d.lifecycle_status,"is_demo":d.is_demo,"chunks":len(d.chunks)} for d in docs]

@app.post("/api/v1/documents")
async def upload(file:UploadFile=File(...), title:str="", category:str="Documentation administrative", db=Depends(get_db), u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))):
    data=await file.read()
    if len(data)>10_000_000: raise HTTPException(400,"File too large")
    ext=file.filename.rsplit(".",1)[-1].lower() if file.filename else ""
    if ext not in ("pdf","txt","md","docx","csv"): raise HTTPException(400,"Unsupported format")
    checksum=hashlib.sha256(data).hexdigest()
    if db.query(Document).filter(Document.checksum==checksum).first(): raise HTTPException(409,"Duplicate file (checksum exists)")
    text=""
    if ext=="pdf":
        try:
            from pypdf import PdfReader; import io
            r=PdfReader(io.BytesIO(data)); text="\n".join((p.extract_text() or "") for p in r.pages)
        except Exception as e: raise HTTPException(400,f"PDF extraction failed: {e}")
    elif ext=="docx":
        raise HTTPException(400,"DOCX extraction not configured in demo — upload PDF/TXT/MD")
    else: text=data.decode("utf-8",errors="ignore")
    if not text.strip(): raise HTTPException(400,"Empty or scanned document: no extractable text (OCR not configured)")
    doc=Document(title=title or file.filename,category=category,language=detect_lang(text),content=text,checksum=checksum,lifecycle_status="draft",processing_status="pending")
    db.add(doc); db.flush()
    try:
        doc.processing_status="processing"; db.flush()
        prov=get_embedding_provider()
        for c in chunk_text(text):
            db.add(Chunk(document_id=doc.id,page_number=c["page_number"],chunk_index=c["chunk_index"],content=c["content"],content_hash=c["content_hash"],language=doc.language,embedding=json.dumps(embed(c["content"])),embedding_model=prov.get_model_name(),embedding_dim=prov.get_embedding_dimension()))
        db.commit()
        doc.processing_status="ready"; record_activity(db,u.id,u.role,"document.uploaded","DOCUMENT","UPLOAD","document",doc.id); record_audit(db,u.id,u.role,"DOCUMENT_UPLOAD","document",doc.id); db.commit()
    except Exception:
        db.rollback()
        doc.processing_status="failed"; db.commit(); raise HTTPException(500,"Ingestion failed - document marked failed")
    return {"id":str(doc.id),"title":doc.title,"chunks":len(doc.chunks),"processing_status":"ready"}

@app.get("/api/v1/documents/{doc_id}/pages/{page}")
def page(doc_id:str,page:int,db=Depends(get_db),u=Depends(current_user)):
    doc=db.get(Document,doc_id)
    if not doc: raise HTTPException(404,"Document not found")
    chunks=[c for c in doc.chunks if c.page_number==page] or doc.chunks[:1]
    record_activity(db,u.id,u.role,"document.opened","DOCUMENT","OPEN","document",doc.id,meta={"page":page}); db.commit()
    return {"document_id":str(doc.id),"title":doc.title,"page":page,"content":"\n".join(c.content for c in chunks),"is_demo":doc.is_demo}

@app.delete("/api/v1/documents/{doc_id}")
def delete_doc(doc_id:str,db=Depends(get_db),u=Depends(require_role("ADMIN"))):
    doc=db.get(Document,doc_id)
    if not doc: raise HTTPException(404)
    db.delete(doc); audit(db,u.id,"delete_document",doc_id); db.commit(); return {"deleted":True}

def all_chunks(db, category=None, language=None, research_mode=False, year=None):
    q=db.query(Chunk).join(Document)
    if not research_mode:
        q=q.filter((Document.processing_status=="ready") & (Document.lifecycle_status=="in_force"))
    if year:
        q=q.filter((Document.effective_start=="" ) | (Document.effective_start<=str(year)))
        q=q.filter((Document.effective_end=="") | (Document.effective_end>=str(year)))
    if category: q=q.filter(Document.category==category)
    if language: q=q.filter(Document.language==language)
    out=[]
    for c in q.all():
        sv=db.query(SourceVerification).filter(SourceVerification.document_id==str(c.document_id)).first()
        out.append({"id":str(c.id),"document_id":str(c.document_id),"document_title":c.document.title,"category":c.document.category,"language":c.document.language,"page_number":c.page_number,"content":c.content,"embedding":json.loads(c.embedding or "[]"),"embedding_model":c.embedding_model,"verification_status":sv.verification_status if sv else None,"is_demo":c.document.is_demo})
    return out

class ChatReq(BaseModel): question:str; conversation_id:str|None=None; retrieval_mode:str|None=None; llm_mode:str|None=None; rerank:bool=False; category:str|None=None; language:str|None=None
@app.post("/api/v1/chat/completions")
def chat(body:ChatReq, db=Depends(get_db), u=Depends(current_user)):
    if not body.question.strip(): raise HTTPException(400,"Empty question")
    conv_id=body.conversation_id
    if conv_id:
        conv=db.get(Conversation,conv_id)
        if not conv or conv.user_id!=u.id: raise HTTPException(403,"No access to conversation")
    else:
        conv=Conversation(user_id=u.id,title=body.question[:60]); db.add(conv); db.commit(); db.refresh(conv); conv_id=conv.id
    chunks=all_chunks(db, category=body.category, language=body.language)
    ranked=retrieve(body.question, chunks, mode=body.retrieval_mode, rerank=body.rerank, category=body.category, language=body.language)
    llm=None
    if body.llm_mode=="llm":
        prov=get_llm_provider()
        if prov.name!="none": llm=prov
    result=grounded_answer(body.question, ranked, db_chunks=chunks, llm_provider=llm)
    db.add(Message(conversation_id=conv_id,role="user",content=body.question,language=result["language"]))
    db.add(Message(conversation_id=conv_id,role="assistant",content=result["answer"],language=result["language"],confidence=result["confidence"],abstained=result["abstained"],citations=json.dumps(result["citations"])))
    record_activity(db,u.id,u.role,"chat.question_submitted","AI_ACTIVITY","SUBMIT_QUESTION","conversation",conv_id,meta={"language":result["language"],"abstained":result["abstained"],"citations":len(result["citations"])})
    record_audit(db,u.id,u.role,"CHAT_QUESTION","conversation",conv_id)
    audit(db,u.id,"chat",body.question[:100]); db.commit()
    return {**result,"conversation_id":conv_id}

@app.get("/api/v1/conversations")
def convs(db=Depends(get_db),u=Depends(current_user)):
    return [{"id":c.id,"title":c.title,"created_at":str(c.created_at)} for c in db.query(Conversation).filter(Conversation.user_id==u.id).all()]
@app.get("/api/v1/conversations/{cid}")
def conv_detail(cid:str,db=Depends(get_db),u=Depends(current_user)):
    c=db.get(Conversation,cid)
    if not c or c.user_id!=u.id: raise HTTPException(403)
    return [{"role":m.role,"content":m.content,"citations":m.citations} for m in db.query(Message).filter(Message.conversation_id==cid).all()]

TRANSITIONS={"submit-review":("draft","under_review"),"approve":("under_review","validated"),"reject":("under_review","rejected"),"publish":("validated","in_force"),"withdraw":("in_force","withdrawn")}
class AssignReq(BaseModel): reviewer_email:str
@app.post("/api/v1/documents/{doc_id}/assign-reviewer")
def assign_reviewer(doc_id:str,body:AssignReq,db=Depends(get_db),u=Depends(require_role("ADMIN"))):
    reviewer=db.query(User).filter(User.email==body.reviewer_email).first()
    if not reviewer or reviewer.role!="REVIEWER": raise HTTPException(400,"Reviewer not found")
    a=ReviewAssignment(document_id=doc_id,reviewer_id=str(reviewer.id),assigned_by=u.email); db.add(a); db.commit(); return {"id":a.id,"reviewer":reviewer.email}
class VerifyReq(BaseModel): status:str="VERIFIED"; classification:str="SYNTHETIC_DEMONSTRATION"; notes:str=""; source_url:str=""
@app.post("/api/v1/documents/{doc_id}/verify-source")
def verify_source(doc_id:str,body:VerifyReq,db=Depends(get_db),u=Depends(require_perm("documents:verify_source"))):
    if body.status not in ("VERIFIED","REJECTED","PENDING"): raise HTTPException(400,"Invalid status")
    v=SourceVerification(document_id=doc_id,source_url=body.source_url,verification_status=body.status,verification_notes=body.notes,verified_by=u.email,source_classification=body.classification)
    db.add(v); audit(db,u.id,"verify_source",doc_id); db.commit(); return {"id":v.id,"status":v.verification_status}
def transition(doc_id,action,db,u):
    try: db.execute(text("SELECT set_config('app.actor',:a,true)"),{"a":str(u.id)})
    except Exception: pass
    doc=db.get(Document,doc_id)
    if not doc: raise HTTPException(404,"Document not found")
    if action=="approve" and str(doc.id) in [str(a.document_id) for a in db.query(ReviewAssignment).filter(ReviewAssignment.reviewer_id==str(u.id)).all()] and doc.uploaded_by==u.email: raise HTTPException(403,"Self-approval forbidden")
    prev,expected=TRANSITIONS[action]
    cur=doc.lifecycle_status or "draft"
    if cur!=prev: raise HTTPException(409,f"Invalid transition {cur}->{action}")
    doc.lifecycle_status=expected
    if action=="publish" and doc.supersedes_id: 
        old=db.get(Document,str(doc.supersedes_id))
        if old: old.lifecycle_status="superseded"
    if action=="approve": doc.validated_by=u.email; doc.validated_at=str(datetime.datetime.utcnow())
    db.add(LifecycleEvent(document_id=str(doc.id),actor=u.email,action=action,prev_state=cur,new_state=expected))
    record_activity(db,u.id,u.role,f"governance.{action}","GOVERNANCE",action.upper(),"document",doc.id,meta={"prev":cur,"new":expected}); record_audit(db,u.id,u.role,f"GOVERNANCE_{action.upper()}","document",doc.id)
    audit(db,u.id,action,str(doc.id)); db.commit(); return {"id":str(doc.id),"lifecycle_status":expected}
@app.post("/api/v1/documents/{doc_id}/submit-review")
def submit_review(doc_id:str,db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))): return transition(doc_id,"submit-review",db,u)
@app.post("/api/v1/documents/{doc_id}/approve")
def approve(doc_id:str,db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))): return transition(doc_id,"approve",db,u)
@app.post("/api/v1/documents/{doc_id}/reject")
def reject(doc_id:str,db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))): return transition(doc_id,"reject",db,u)
@app.post("/api/v1/documents/{doc_id}/publish")
def publish(doc_id:str,db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))): return transition(doc_id,"publish",db,u)
@app.post("/api/v1/documents/{doc_id}/withdraw")
def withdraw(doc_id:str,db=Depends(get_db),u=Depends(require_role("ADMIN"))): return transition(doc_id,"withdraw",db,u)
@app.get("/api/v1/admin/documents/review-queue")
def review_queue(db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))):
    return [{"id":str(d.id),"title":d.title,"lifecycle_status":d.lifecycle_status} for d in db.query(Document).filter(Document.lifecycle_status.in_(["draft","under_review"])).all()]
@app.get("/api/v1/documents/{doc_id}/versions")
def versions(doc_id:str,db=Depends(get_db),u=Depends(current_user)):
    d=db.get(Document,doc_id)
    if not d: raise HTTPException(404)
    return [{"id":str(d.id),"version":d.version,"lifecycle_status":d.lifecycle_status,"effective_start":d.effective_start,"effective_end":d.effective_end}]
import uuid as _uuid
class FeedbackReq(BaseModel): message_id:_uuid.UUID; category:str="helpful"; comment:str=""
@app.post("/api/v1/feedback")
def feedback(body:FeedbackReq,db=Depends(get_db),u=Depends(current_user)):
    f=Feedback(user_id=str(u.id),message_id=str(body.message_id),category=body.category,comment=body.comment); record_activity(db,u.id,u.role,"feedback.submitted","FEEDBACK","SUBMIT_FEEDBACK"); db.add(f); db.commit(); return {"id":f.id,"category":f.category}
@app.get("/api/v1/admin/feedback")
def feedback_list(db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))):
    return [{"id":f.id,"category":f.category,"comment":f.comment,"review_status":f.review_status} for f in db.query(Feedback).all()]
@app.get("/api/v1/admin/governance/dashboard")
def gov_dashboard(db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))):
    from collections import Counter
    c=Counter(d.lifecycle_status for d in db.query(Document).all())
    return {"documents_by_lifecycle":dict(c),"total":db.query(Document).count(),"feedback_open":db.query(Feedback).filter(Feedback.review_status=="open").count(),"audit_events":db.query(LifecycleEvent).count()}
@app.get("/api/v1/activity/me")
def my_activity(db=Depends(get_db),u=Depends(current_user)):
    return [{"event_type":e.event_type,"action":e.action,"outcome":e.outcome,"occurred_at":str(e.occurred_at)} for e in db.query(ActivityEvent).filter(ActivityEvent.actor_user_id==str(u.id)).order_by(ActivityEvent.occurred_at.desc()).limit(100).all()]
@app.get("/api/v1/admin/activity")
def admin_activity(db=Depends(get_db),u=Depends(require_role("ADMIN"))):
    return [{"event_type":e.event_type,"actor_role":e.actor_role,"action":e.action,"outcome":e.outcome,"occurred_at":str(e.occurred_at)} for e in db.query(ActivityEvent).order_by(ActivityEvent.occurred_at.desc()).limit(100).all()]
@app.get("/api/v1/admin/audit-events")
def audit_events(db=Depends(get_db),u=Depends(require_role("ADMIN"))):
    return [{"seq":e.sequence_number,"action":e.action,"actor_role":e.actor_role,"hash":e.event_hash[:12]} for e in db.query(AuditEvent).order_by(AuditEvent.sequence_number.desc()).limit(100).all()]
@app.get("/api/v1/admin/audit/integrity")
def audit_integrity(db=Depends(get_db),u=Depends(require_role("ADMIN"))): return verify_chain(db)
@app.get("/api/v1/sessions/me")
def my_sessions(db=Depends(get_db),u=Depends(current_user)):
    return [{"id":s.id,"status":s.status} for s in db.query(UserSession).filter(UserSession.user_id==str(u.id)).all()]
class PageViewReq(BaseModel): route:str=""
@app.post("/api/v1/activity/page-view")
def page_view(body:PageViewReq,db=Depends(get_db),u=Depends(current_user)):
    record_activity(db,u.id,u.role,"navigation.page_view","NAVIGATION","PAGE_VIEW",meta={"route":body.route}); db.commit(); return {"recorded":True}
class EvalReq(BaseModel): questions:list
@app.post("/api/v1/evaluation/run")
def eval_run(body:EvalReq,db=Depends(get_db),u=Depends(current_user)):
    chunks=all_chunks(db)
    return evaluate(body.questions, lambda q: retrieve(q,chunks))

@app.get("/api/v1/admin/dashboard")
def dashboard(db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))):
    return {"documents":db.query(Document).count(),"chunks":db.query(Chunk).count(),"conversations":db.query(Conversation).count(),"messages":db.query(Message).count(),"users":db.query(User).count(),"abstentions":db.query(Message).filter(Message.abstained==True).count(),"audit_logs":db.query(AuditLog).count()}
@app.get("/api/v1/admin/audit-logs")
def audits(db=Depends(get_db),u=Depends(require_role("ADMIN"))):
    return [{"action":a.action,"detail":a.detail,"created_at":str(a.created_at)} for a in db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(50).all()]
@app.get("/api/v1/retrieval/search")
def search(q:str,db=Depends(get_db),u=Depends(current_user),mode:str|None=None,category:str|None=None,language:str|None=None,rerank:bool=False):
    return retrieve(q, all_chunks(db,category,language), mode=mode, category=category, language=language, rerank=rerank)
@app.get("/api/v1/system/metrics")
def metrics(db=Depends(get_db),u=Depends(require_role("ADMIN"))):
    from app.models import OutboxEvent
    return {"activity_events":db.query(ActivityEvent).count(),"audit_events":db.query(AuditEvent).count(),"outbox_pending":db.query(OutboxEvent).filter(OutboxEvent.processing_status=="pending").count(),"outbox_processed":db.query(OutboxEvent).filter(OutboxEvent.processing_status=="processed").count(),"outbox_dead":db.query(OutboxEvent).filter(OutboxEvent.processing_status=="dead_letter").count()}
@app.get("/api/v1/system/diagnostics/nvidia")
def diagnostics_nvidia(u=Depends(current_user)):
    from app.diagnostics import run_diagnostics; return run_diagnostics().get("nvidia",{})
@app.get("/api/v1/system/diagnostics")
def diagnostics(u=Depends(current_user)):
    from app.diagnostics import run_diagnostics; return run_diagnostics()
@app.get("/api/v1/admin/embeddings/info")
def emb_info_v3(db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))):
    info=embedding_info(); info["loaded"]=True; info["inference"]="hash deterministic" if info.get("provider")=="hash" else "sentence-transformers"
    return info
@app.get("/api/v1/admin/embedding-info")
def emb_info(db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))): return embedding_info()
@app.get("/api/v1/admin/llm-info")
def llm_info(db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))):
    try: p=get_llm_provider(); return {**p.get_model_info(),"health":p.health_check()}
    except Exception as e: return {"error":str(e)}
@app.post("/api/v1/admin/reindex")
def reindex(db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))):
    prov=get_embedding_provider(); n=0
    for c in db.query(Chunk).all(): c.embedding=json.dumps(prov.embed_text(c.content)); c.embedding_model=prov.get_model_name(); c.embedding_dim=prov.get_embedding_dimension(); n+=1
    audit(db,u.id,"reindex",prov.get_model_name()); db.commit(); return {"reindexed":n,"model":prov.get_model_name()}
@app.get("/api/v1/evaluation/dataset")
def eval_dataset(u=Depends(current_user)):
    from app.evaluation.dataset import QUESTIONS,DATASET_VERSION; return {"version":DATASET_VERSION,"questions":QUESTIONS}
@app.post("/api/v1/evaluation/benchmark")
def eval_benchmark(db=Depends(get_db),u=Depends(require_role("ADMIN","DOCUMENT_MANAGER"))):
    from app.evaluation.dataset import QUESTIONS
    from app.evaluation.metrics import run_retrieval_eval
    chunks=all_chunks(db); out={}
    for mode in ("semantic","lexical","hybrid"): out[mode]=run_retrieval_eval(QUESTIONS, lambda q,top_k=10,m=mode: retrieve(q,chunks,top_k=top_k,mode=m))
    out["hybrid+rerank"]=run_retrieval_eval(QUESTIONS, lambda q,top_k=10: retrieve(q,chunks,top_k=top_k,mode="hybrid",rerank=True))
    return {"embedding":embedding_info(),"configs":out}
