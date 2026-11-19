import datetime
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase): pass
def now(): return datetime.datetime.utcnow()
def uid(): return str(uuid.uuid4())
class User(Base):
    __tablename__="users"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    email:Mapped[str]=mapped_column(String,unique=True)
    password_hash:Mapped[str]=mapped_column(String)
    role:Mapped[str]=mapped_column(String,default="USER")  # ADMIN, DOCUMENT_MANAGER, REVIEWER, USER
    failed_attempts:Mapped[int]=mapped_column(Integer,default=0)
    locked_until:Mapped[datetime.datetime]=mapped_column(DateTime,nullable=True)
    created_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
    # Team relationships
    memberships=relationship("Membership",back_populates="user",cascade="all,delete-orphan")
    # Comment relationships
    comments=relationship("Comment",foreign_keys="Comment.user_id",back_populates="author")
    mentions_received=relationship("Mention",foreign_keys="Mention.user_id",back_populates="user")
    comment_reactions=relationship("CommentReaction",back_populates="user")
    notifications=relationship("Notification",foreign_keys="Notification.user_id",back_populates="user")
class Document(Base):
    __tablename__="documents"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    title:Mapped[str]=mapped_column(String)
    category:Mapped[str]=mapped_column(String,default="Documentation administrative")
    language:Mapped[str]=mapped_column(String,default="fr")
    processing_status:Mapped[str]=mapped_column(String,default="pending")
    checksum:Mapped[str]=mapped_column(String,default="")
    source_url:Mapped[str]=mapped_column(String,default="")
    reference_number:Mapped[str]=mapped_column(String,default="")
    publication_date:Mapped[str]=mapped_column(String,default="")
    is_demo:Mapped[bool]=mapped_column(Boolean,default=False)
    lifecycle_status:Mapped[str]=mapped_column(String,default="draft")
    version:Mapped[str]=mapped_column(String,default="1")
    effective_start:Mapped[str]=mapped_column(String,default="")
    effective_end:Mapped[str]=mapped_column(String,default="")
    effective_start_ts:Mapped[object]=mapped_column(DateTime(timezone=True),nullable=True)
    effective_end_ts:Mapped[object]=mapped_column(DateTime(timezone=True),nullable=True)
    validated_by:Mapped[str]=mapped_column(String,default="")
    validated_at:Mapped[str]=mapped_column(String,default="")
    supersedes_id:Mapped[str]=mapped_column(String,default="")
    issuing_institution:Mapped[str]=mapped_column(String,default="")
    uploaded_by:Mapped[str]=mapped_column(String,default="")
    content:Mapped[str]=mapped_column(Text,default="")  # stored extracted text for demo; chunks below
    created_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
    chunks=relationship("Chunk",back_populates="document",cascade="all,delete-orphan")
    comments=relationship("Comment",back_populates="document",cascade="all,delete-orphan")
class Chunk(Base):
    __tablename__="document_chunks"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    document_id:Mapped[str]=mapped_column(ForeignKey("documents.id"))
    page_number:Mapped[int]=mapped_column(Integer,default=1)
    chunk_index:Mapped[int]=mapped_column(Integer,default=0)
    section_title:Mapped[str]=mapped_column(String,default="")
    content:Mapped[str]=mapped_column(Text)
    embedding:Mapped[str]=mapped_column(Text,default="")  # JSON list float
    embedding_model:Mapped[str]=mapped_column(String,default="hash-384-v1")
    embedding_dim:Mapped[int]=mapped_column(Integer,default=384)
    language:Mapped[str]=mapped_column(String,default="fr")
    content_hash:Mapped[str]=mapped_column(String,default="")
    document=relationship("Document",back_populates="chunks")
class Conversation(Base):
    __tablename__="conversations"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    user_id:Mapped[str]=mapped_column(ForeignKey("users.id"))
    title:Mapped[str]=mapped_column(String,default="Nouvelle conversation")
    created_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
class Message(Base):
    __tablename__="messages"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    conversation_id:Mapped[str]=mapped_column(ForeignKey("conversations.id"))
    role:Mapped[str]=mapped_column(String)
    content:Mapped[str]=mapped_column(Text)
    language:Mapped[str]=mapped_column(String,default="fr")
    confidence:Mapped[float]=mapped_column(Float,default=0)
    abstained:Mapped[bool]=mapped_column(Boolean,default=False)
    citations:Mapped[str]=mapped_column(Text,default="[]")  # JSON
    created_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
class Feedback(Base):
    __tablename__="answer_feedback"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    user_id:Mapped[str]=mapped_column(String,default="")
    message_id:Mapped[str]=mapped_column(String,default="")
    category:Mapped[str]=mapped_column(String,default="helpful")
    comment:Mapped[str]=mapped_column(Text,default="")
    review_status:Mapped[str]=mapped_column(String,default="open")
    created_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
class LifecycleEvent(Base):
    __tablename__="lifecycle_events"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    document_id:Mapped[str]=mapped_column(String,default="")
    actor:Mapped[str]=mapped_column(String,default="")
    action:Mapped[str]=mapped_column(String)
    prev_state:Mapped[str]=mapped_column(String,default="")
    new_state:Mapped[str]=mapped_column(String,default="")
    created_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
class ReviewAssignment(Base):
    __tablename__="review_assignments"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    document_id:Mapped[str]=mapped_column(String,default="")
    reviewer_id:Mapped[str]=mapped_column(String,default="")
    assigned_by:Mapped[str]=mapped_column(String,default="")
    status:Mapped[str]=mapped_column(String,default="assigned")
    created_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
class SourceVerification(Base):
    __tablename__="source_verifications"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    document_id:Mapped[str]=mapped_column(String,default="")
    source_url:Mapped[str]=mapped_column(String,default="")
    issuing_institution:Mapped[str]=mapped_column(String,default="")
    source_classification:Mapped[str]=mapped_column(String,default="SYNTHETIC_DEMONSTRATION")
    verification_status:Mapped[str]=mapped_column(String,default="PENDING")
    verified_by:Mapped[str]=mapped_column(String,default="")
    verification_notes:Mapped[str]=mapped_column(Text,default="")
    created_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
class ActivityEvent(Base):
    __tablename__="user_activity_events"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    event_type:Mapped[str]=mapped_column(String,default="")
    event_category:Mapped[str]=mapped_column(String,default="")
    action:Mapped[str]=mapped_column(String,default="")
    actor_user_id:Mapped[str]=mapped_column(String,default="")
    actor_role:Mapped[str]=mapped_column(String,default="")
    resource_type:Mapped[str]=mapped_column(String,default="")
    resource_id:Mapped[str]=mapped_column(String,default="")
    outcome:Mapped[str]=mapped_column(String,default="SUCCESS")
    occurred_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
    meta:Mapped[str]=mapped_column(Text,default="{}")
class AuditEvent(Base):
    __tablename__="audit_events"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    sequence_number:Mapped[int]=mapped_column(Integer,default=0)
    actor_user_id:Mapped[str]=mapped_column(String,default="")
    actor_role:Mapped[str]=mapped_column(String,default="")
    action:Mapped[str]=mapped_column(String)
    resource_type:Mapped[str]=mapped_column(String,default="")
    resource_id:Mapped[str]=mapped_column(String,default="")
    outcome:Mapped[str]=mapped_column(String,default="SUCCESS")
    previous_hash:Mapped[str]=mapped_column(String,default="")
    event_hash:Mapped[str]=mapped_column(String,default="")
    occurred_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
class UserSession(Base):
    __tablename__="user_sessions"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    user_id:Mapped[str]=mapped_column(String,default="",index=True)
    status:Mapped[str]=mapped_column(String,default="active")
    jti:Mapped[str]=mapped_column(String,default="",index=True)
    refresh_hash:Mapped[str]=mapped_column(String,default="")
    expires_at:Mapped[datetime.datetime]=mapped_column(DateTime,nullable=True)
    started_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
    ended_at:Mapped[datetime.datetime]=mapped_column(DateTime,nullable=True)
    revoked_at:Mapped[datetime.datetime]=mapped_column(DateTime,nullable=True)
class IngestionJob(Base):
    __tablename__="ingestion_jobs"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    document_id:Mapped[str]=mapped_column(String,default="",index=True)
    status:Mapped[str]=mapped_column(String,default="pending")
    progress:Mapped[int]=mapped_column(Integer,default=0)
    failure_reason:Mapped[str]=mapped_column(Text,default="")
    retry_count:Mapped[int]=mapped_column(Integer,default=0)
    max_retries:Mapped[int]=mapped_column(Integer,default=3)
    created_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
    processed_at:Mapped[datetime.datetime]=mapped_column(DateTime,nullable=True)
class OutboxEvent(Base):
    __tablename__="event_outbox"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    event_id:Mapped[str]=mapped_column(String,default="")
    event_type:Mapped[str]=mapped_column(String,default="")
    payload:Mapped[str]=mapped_column(Text,default="{}")
    processing_status:Mapped[str]=mapped_column(String,default="pending")
    retry_count:Mapped[int]=mapped_column(Integer,default=0)
    max_retries:Mapped[int]=mapped_column(Integer,default=3)
    created_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
    processed_at:Mapped[datetime.datetime]=mapped_column(DateTime,nullable=True)
class AuditLog(Base):
    __tablename__="audit_logs"
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    user_id:Mapped[str]=mapped_column(String,default="")
    action:Mapped[str]=mapped_column(String)
    detail:Mapped[str]=mapped_column(Text,default="")
    created_at:Mapped[datetime.datetime]=mapped_column(DateTime,default=now)
