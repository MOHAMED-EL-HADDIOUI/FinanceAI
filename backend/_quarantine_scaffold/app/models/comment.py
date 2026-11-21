from sqlalchemy import Column, String, Boolean, Integer, Text, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from .base import Base, TimestampMixin


class Comment(Base, TimestampMixin):
    """Comment model for document discussions"""
    __tablename__ = "comments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("comments.id", ondelete="CASCADE"), nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    content = Column(Text, nullable=False)
    comment_type = Column(String(50), default="regular", nullable=False)  # regular, suggestion, question, issue
    
    # Location in document
    location_start = Column(Integer, nullable=True)
    location_end = Column(Integer, nullable=True)
    location_context = Column(Text, nullable=True)  # Quoted text from document
    
    # Status
    is_resolved = Column(Boolean, default=False, nullable=False)
    resolved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    resolved_at = Column(String(50), nullable=True)  # ISO timestamp
    is_pinned = Column(Boolean, default=False, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    document = relationship("Document", back_populates="comments")
    author = relationship("User", foreign_keys=[user_id], back_populates="comments")
    resolver = relationship("User", foreign_keys=[resolved_by])
    replies = relationship("Comment", backref="parent", remote_side=[id], cascade="all, delete-orphan")
    mentions = relationship("Mention", back_populates="comment", cascade="all, delete-orphan")
    reactions = relationship("CommentReaction", back_populates="comment", cascade="all, delete-orphan")
    
    __table_args__ = (
        CheckConstraint(
            "(location_start IS NULL AND location_end IS NULL) OR "
            "(location_start IS NOT NULL AND location_end IS NOT NULL AND location_start <= location_end)",
            name="valid_location"
        ),
        CheckConstraint(
            "comment_type IN ('regular', 'suggestion', 'question', 'issue')",
            name="valid_comment_type"
        ),
    )

    def __repr__(self):
        return f"<Comment {self.id} by {self.user_id} on {self.document_id}>"

    def to_dict(self, include_replies=False, include_reactions=False):
        """Convert to dictionary"""
        data = {
            "id": str(self.id),
            "document_id": str(self.document_id),
            "parent_id": str(self.parent_id) if self.parent_id else None,
            "user_id": str(self.user_id),
            "content": self.content,
            "comment_type": self.comment_type,
            "location_start": self.location_start,
            "location_end": self.location_end,
            "location_context": self.location_context,
            "is_resolved": self.is_resolved,
            "resolved_by": str(self.resolved_by) if self.resolved_by else None,
            "resolved_at": self.resolved_at,
            "is_pinned": self.is_pinned,
            "is_deleted": self.is_deleted,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        
        # Include author info
        if self.author:
            data["author"] = {
                "id": str(self.author.id),
                "email": self.author.email,
                "full_name": self.author.full_name,
            }
        
        # Include replies
        if include_replies and self.replies:
            data["replies"] = [
                reply.to_dict(include_replies=False, include_reactions=include_reactions)
                for reply in self.replies
                if not reply.is_deleted
            ]
            data["reply_count"] = len([r for r in self.replies if not r.is_deleted])
        
        # Include reactions
        if include_reactions and self.reactions:
            # Group reactions by emoji
            reactions_grouped = {}
            for reaction in self.reactions:
                if reaction.emoji not in reactions_grouped:
                    reactions_grouped[reaction.emoji] = {
                        "emoji": reaction.emoji,
                        "count": 0,
                        "users": []
                    }
                reactions_grouped[reaction.emoji]["count"] += 1
                reactions_grouped[reaction.emoji]["users"].append(str(reaction.user_id))
            
            data["reactions"] = list(reactions_grouped.values())
        
        return data


class Mention(Base, TimestampMixin):
    """Mention model for @user mentions in comments"""
    __tablename__ = "mentions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    comment_id = Column(UUID(as_uuid=True), ForeignKey("comments.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    mentioned_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    comment = relationship("Comment", back_populates="mentions")
    user = relationship("User", foreign_keys=[user_id], back_populates="mentions_received")
    mentioner = relationship("User", foreign_keys=[mentioned_by])
    
    __table_args__ = (
        UniqueConstraint('comment_id', 'user_id', name='uq_comment_user_mention'),
    )

    def __repr__(self):
        return f"<Mention {self.id} @{self.user_id} in comment {self.comment_id}>"

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": str(self.id),
            "comment_id": str(self.comment_id),
            "user_id": str(self.user_id),
            "mentioned_by": str(self.mentioned_by),
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CommentReaction(Base, TimestampMixin):
    """Reaction model for emoji reactions on comments"""
    __tablename__ = "comment_reactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    comment_id = Column(UUID(as_uuid=True), ForeignKey("comments.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    emoji = Column(String(10), nullable=False)
    
    # Relationships
    comment = relationship("Comment", back_populates="reactions")
    user = relationship("User", back_populates="comment_reactions")
    
    __table_args__ = (
        UniqueConstraint('comment_id', 'user_id', 'emoji', name='uq_comment_user_emoji'),
    )

    def __repr__(self):
        return f"<Reaction {self.emoji} by {self.user_id} on {self.comment_id}>"

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": str(self.id),
            "comment_id": str(self.comment_id),
            "user_id": str(self.user_id),
            "emoji": self.emoji,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Notification(Base, TimestampMixin):
    """Notification model for user alerts"""
    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    notification_type = Column(String(50), nullable=False)  # mention, reply, reaction, resolved, comment
    
    # Reference
    comment_id = Column(UUID(as_uuid=True), ForeignKey("comments.id", ondelete="CASCADE"), nullable=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=True)
    triggered_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    
    # Content
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=True)
    link = Column(String(500), nullable=True)
    
    # Status
    is_read = Column(Boolean, default=False, nullable=False)
    read_at = Column(String(50), nullable=True)  # ISO timestamp
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], back_populates="notifications")
    comment = relationship("Comment")
    document = relationship("Document")
    trigger_user = relationship("User", foreign_keys=[triggered_by])
    
    __table_args__ = (
        CheckConstraint(
            "notification_type IN ('mention', 'reply', 'reaction', 'resolved', 'comment', 'document_shared')",
            name="valid_notification_type"
        ),
    )

    def __repr__(self):
        return f"<Notification {self.id} for {self.user_id}: {self.notification_type}>"

    def to_dict(self):
        """Convert to dictionary"""
        data = {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "notification_type": self.notification_type,
            "comment_id": str(self.comment_id) if self.comment_id else None,
            "document_id": str(self.document_id) if self.document_id else None,
            "triggered_by": str(self.triggered_by) if self.triggered_by else None,
            "title": self.title,
            "message": self.message,
            "link": self.link,
            "is_read": self.is_read,
            "read_at": self.read_at,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        
        # Include trigger user info
        if self.trigger_user:
            data["triggered_by_user"] = {
                "id": str(self.trigger_user.id),
                "email": self.trigger_user.email,
                "full_name": self.trigger_user.full_name,
            }
        
        return data
