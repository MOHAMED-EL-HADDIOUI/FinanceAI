from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import Conversation, Message, Feedback
from app.services import grounded_answer
from app.servicelayer.retrieval_service import hybrid_retrieve, chunks_by_query
from app.embeddings import get_embedding_provider
from app.llm import get_llm_provider
from app.activity_service import record_activity, record_audit
from app.models import AuditLog
import json, uuid

router = APIRouter()

class ChatReq(BaseModel):
    question: str; conversation_id: str | None = None; retrieval_mode: str | None = None
    llm_mode: str | None = None; rerank: bool = False; category: str | None = None; language: str | None = None

@router.post("/api/v1/chat/completions")
def chat(body: ChatReq, db: Session = Depends(get_db), u=Depends(current_user)):
    if not body.question.strip():
        raise HTTPException(400, "Empty question")
    conv_id = body.conversation_id
    if conv_id:
        conv = db.get(Conversation, conv_id)
        if not conv or conv.user_id != u.id:
            raise HTTPException(403, "No access to conversation")
    else:
        conv = Conversation(user_id=u.id, title=body.question[:60]); db.add(conv); db.commit(); db.refresh(conv); conv_id = conv.id
    chunks = chunks_by_query(db, category=body.category, language=body.language)
    ranked = hybrid_retrieve(db, body.question, mode=body.retrieval_mode, rerank=body.rerank, category=body.category, language=body.language)
    llm = None
    if body.llm_mode == "llm":
        prov = get_llm_provider()
        if prov.name != "none":
            llm = prov
    result = grounded_answer(body.question, ranked, db_chunks=chunks, llm_provider=llm)
    db.add(Message(conversation_id=conv_id, role="user", content=body.question, language=result["language"]))
    db.add(Message(conversation_id=conv_id, role="assistant", content=result["answer"], language=result["language"],
                   confidence=result["confidence"], abstained=result["abstained"], citations=json.dumps(result["citations"])))
    record_activity(db, u.id, u.role, "chat.question_submitted", "AI_ACTIVITY", "SUBMIT_QUESTION", "conversation", conv_id,
                    meta={"language": result["language"], "abstained": result["abstained"], "citations": len(result["citations"])})
    record_audit(db, u.id, u.role, "CHAT_QUESTION", "conversation", conv_id)
    db.add(AuditLog(user_id=str(u.id), action="chat", detail=body.question[:100])); db.commit()
    return {**result, "conversation_id": conv_id}

@router.get("/api/v1/conversations")
def convs(db: Session = Depends(get_db), u=Depends(current_user)):
    return [{"id": c.id, "title": c.title, "created_at": str(c.created_at)} for c in db.query(Conversation).filter(Conversation.user_id == u.id).all()]

@router.get("/api/v1/conversations/{cid}")
def conv_detail(cid: str, db: Session = Depends(get_db), u=Depends(current_user)):
    c = db.get(Conversation, cid)
    if not c or c.user_id != u.id:
        raise HTTPException(403)
    return [{"role": m.role, "content": m.content, "citations": m.citations} for m in db.query(Message).filter(Message.conversation_id == cid).all()]

class FeedbackReq(BaseModel): message_id: uuid.UUID; category: str = "helpful"; comment: str = ""

@router.post("/api/v1/feedback")
def feedback(body: FeedbackReq, db: Session = Depends(get_db), u=Depends(current_user)):
    f = Feedback(user_id=str(u.id), message_id=str(body.message_id), category=body.category, comment=body.comment)
    record_activity(db, u.id, u.role, "feedback.submitted", "FEEDBACK", "SUBMIT_FEEDBACK"); db.add(f); db.commit()
    return {"id": f.id, "category": f.category}

