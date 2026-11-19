import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.activity_service import record_activity, record_audit
from app.core.database import get_db
from app.core.dependencies import current_user
from app.llm import get_llm_provider
from app.models import AuditLog, Conversation, Feedback, Message
from app.servicelayer.retrieval_service import chunks_by_query, hybrid_retrieve
from app.services import grounded_answer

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


# Export endpoints
from fastapi.responses import Response

@router.post("/api/v1/conversations/{conversation_id}/export/pdf")
def export_conversation_pdf(conversation_id: str, db: Session = Depends(get_db), u=Depends(current_user)):
    """Export conversation to PDF format."""
    from app.exports.pdf_generator import ConversationPDFExporter
    
    conv = db.get(Conversation, conversation_id)
    if not conv or conv.user_id != u.id:
        raise HTTPException(403, "No access to conversation")
    
    messages = db.query(Message).filter(Message.conversation_id == conversation_id).all()
    
    # Prepare data
    conversation_data = {
        "id": conv.id,
        "title": conv.title,
        "created_at": str(conv.created_at),
    }
    
    messages_data = [
        {
            "role": m.role,
            "content": m.content,
            "confidence": m.confidence,
            "abstained": m.abstained,
            "citations": m.citations,
            "created_at": str(m.created_at),
        }
        for m in messages
    ]
    
    user_data = {
        "email": u.email,
        "role": u.role,
    }
    
    # Generate PDF
    try:
        exporter = ConversationPDFExporter()
        pdf_bytes = exporter.generate(conversation_data, messages_data, user_data)
    except ImportError as e:
        raise HTTPException(500, f"PDF generation not available: {str(e)}")
    
    # Record activity
    record_activity(db, u.id, u.role, "conversation.exported_pdf", "EXPORT", "EXPORT_PDF", "conversation", conversation_id)
    record_audit(db, u.id, u.role, "EXPORT_CONVERSATION_PDF", "conversation", conversation_id)
    
    # Return PDF
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=conversation-{conversation_id[:8]}.pdf"
        }
    )


@router.post("/api/v1/conversations/{conversation_id}/export/excel")
def export_conversation_excel(conversation_id: str, db: Session = Depends(get_db), u=Depends(current_user)):
    """Export conversation to Excel format."""
    from app.exports.excel_generator import ConversationExcelExporter
    
    conv = db.get(Conversation, conversation_id)
    if not conv or conv.user_id != u.id:
        raise HTTPException(403, "No access to conversation")
    
    messages = db.query(Message).filter(Message.conversation_id == conversation_id).all()
    
    conversation_data = {
        "id": conv.id,
        "title": conv.title,
        "created_at": str(conv.created_at),
    }
    
    messages_data = [
        {
            "role": m.role,
            "content": m.content,
            "confidence": m.confidence,
            "abstained": m.abstained,
            "created_at": str(m.created_at),
        }
        for m in messages
    ]
    
    user_data = {
        "email": u.email,
        "role": u.role,
    }
    
    try:
        exporter = ConversationExcelExporter()
        excel_bytes = exporter.generate(conversation_data, messages_data, user_data)
    except ImportError as e:
        raise HTTPException(500, f"Excel generation not available: {str(e)}")
    
    record_activity(db, u.id, u.role, "conversation.exported_excel", "EXPORT", "EXPORT_EXCEL", "conversation", conversation_id)
    record_audit(db, u.id, u.role, "EXPORT_CONVERSATION_EXCEL", "conversation", conversation_id)
    
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename=conversation-{conversation_id[:8]}.xlsx"
        }
    )

