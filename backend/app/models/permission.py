"""
Permission models for fine-grained access control.

This module defines the database models for:
- Resource permissions (documents, folders)
- Activity events (audit trail)
"""

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class Permission(Base):
    """
    Permission model for resource access control.
    
    Supports permissions on documents and folders with inheritance.
    """
    
    __tablename__ = "permissions"
    __table_args__ = (
        Index("idx_permission_resource", "resource_type", "resource_id"),
        Index("idx_permission_principal", "principal_type", "principal_id"),
        Index("idx_permission_granted_by", "granted_by"),
    )
    
    # Resource types
    RESOURCE_DOCUMENT = "document"
    RESOURCE_FOLDER = "folder"
    
    VALID_RESOURCE_TYPES = [RESOURCE_DOCUMENT, RESOURCE_FOLDER]
    
    # Principal types (who the permission is granted to)
    PRINCIPAL_USER = "user"
    PRINCIPAL_ORGANIZATION = "organization"
    
    VALID_PRINCIPAL_TYPES = [PRINCIPAL_USER, PRINCIPAL_ORGANIZATION]
    
    # Permission levels
    LEVEL_OWNER = "owner"
    LEVEL_EDITOR = "editor"
    LEVEL_COMMENTER = "commenter"
    LEVEL_VIEWER = "viewer"
    
    VALID_LEVELS = [LEVEL_OWNER, LEVEL_EDITOR, LEVEL_COMMENTER, LEVEL_VIEWER]
    
    # Primary fields
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Resource (what is being accessed)
    resource_type = Column(
        String(50),
        nullable=False,
        comment="Type of resource: document, folder"
    )
    resource_id = Column(
        PGUUID(as_uuid=True),
        nullable=False,
        comment="ID of the resource"
    )
    
    # Principal (who is accessing)
    principal_type = Column(
        String(50),
        nullable=False,
        comment="Type of principal: user, organization"
    )
    principal_id = Column(
        PGUUID(as_uuid=True),
        nullable=False,
        comment="ID of the user or organization"
    )
    
    # Permission level
    permission_level = Column(
        String(50),
        nullable=False,
        comment="Access level: owner, editor, commenter, viewer"
    )
    
    # Tracking
    granted_by = Column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="User who granted this permission"
    )
    granted_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Optional expiration
    expires_at = Column(
        DateTime,
        nullable=True,
        comment="When this permission expires (NULL = never)"
    )
    
    # Relationships
    granter = relationship("User", foreign_keys=[granted_by])
    
    def __repr__(self) -> str:
        return (
            f"<Permission(id={self.id}, resource={self.resource_type}:{self.resource_id}, "
            f"principal={self.principal_type}:{self.principal_id}, level={self.permission_level})>"
        )
    
    @property
    def is_expired(self) -> bool:
        """Check if permission has expired."""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at
    
    @property
    def is_active(self) -> bool:
        """Check if permission is currently active."""
        return not self.is_expired
    
    @property
    def can_edit(self) -> bool:
        """Check if this permission allows editing."""
        return self.permission_level in [self.LEVEL_OWNER, self.LEVEL_EDITOR]
    
    @property
    def can_comment(self) -> bool:
        """Check if this permission allows commenting."""
        return self.permission_level in [
            self.LEVEL_OWNER,
            self.LEVEL_EDITOR,
            self.LEVEL_COMMENTER
        ]
    
    @property
    def can_delete(self) -> bool:
        """Check if this permission allows deletion."""
        return self.permission_level == self.LEVEL_OWNER
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "id": str(self.id),
            "resource_type": self.resource_type,
            "resource_id": str(self.resource_id),
            "principal_type": self.principal_type,
            "principal_id": str(self.principal_id),
            "permission_level": self.permission_level,
            "granted_by": str(self.granted_by) if self.granted_by else None,
            "granted_at": self.granted_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "is_active": self.is_active,
            "capabilities": {
                "can_edit": self.can_edit,
                "can_comment": self.can_comment,
                "can_delete": self.can_delete,
            }
        }


class ActivityEvent(Base):
    """
    Activity event model for audit trail and activity feeds.
    
    Tracks all significant actions within an organization.
    """
    
    __tablename__ = "activity_events"
    __table_args__ = (
        Index("idx_activity_org_time", "organization_id", "created_at"),
        Index("idx_activity_actor_time", "actor_id", "created_at"),
        Index("idx_activity_resource", "resource_type", "resource_id"),
        Index("idx_activity_type", "event_type"),
    )
    
    # Event types (extensible via naming convention)
    # Format: {resource}.{action}
    EVENT_DOCUMENT_CREATED = "document.created"
    EVENT_DOCUMENT_UPDATED = "document.updated"
    EVENT_DOCUMENT_DELETED = "document.deleted"
    EVENT_DOCUMENT_VIEWED = "document.viewed"
    EVENT_DOCUMENT_SHARED = "document.shared"
    EVENT_DOCUMENT_EXPORTED = "document.exported"
    
    EVENT_COMMENT_ADDED = "comment.added"
    EVENT_COMMENT_EDITED = "comment.edited"
    EVENT_COMMENT_DELETED = "comment.deleted"
    EVENT_COMMENT_RESOLVED = "comment.resolved"
    
    EVENT_USER_JOINED = "user.joined"
    EVENT_USER_LEFT = "user.left"
    EVENT_USER_ROLE_CHANGED = "user.role_changed"
    EVENT_USER_SUSPENDED = "user.suspended"
    
    EVENT_PERMISSION_GRANTED = "permission.granted"
    EVENT_PERMISSION_REVOKED = "permission.revoked"
    
    EVENT_SEARCH_PERFORMED = "search.performed"
    EVENT_UPLOAD_COMPLETED = "upload.completed"
    
    # Primary fields
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )
    
    # Actor (who performed the action)
    actor_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="User who performed the action (NULL for system events)"
    )
    
    # Event details
    event_type = Column(
        String(100),
        nullable=False,
        comment="Type of event (e.g., document.created, comment.added)"
    )
    
    # Resource (what was affected)
    resource_type = Column(
        String(50),
        nullable=True,
        comment="Type of affected resource"
    )
    resource_id = Column(
        PGUUID(as_uuid=True),
        nullable=True,
        comment="ID of affected resource"
    )
    
    # Additional context (flexible JSON)
    metadata = Column(
        JSONB,
        nullable=False,
        default=dict,
        comment="Additional event context and details"
    )
    
    # Timestamp
    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        index=True
    )
    
    # Relationships
    organization = relationship("Organization", back_populates="activity_events")
    actor = relationship("User", foreign_keys=[actor_id])
    
    def __repr__(self) -> str:
        return (
            f"<ActivityEvent(id={self.id}, type={self.event_type}, "
            f"actor={self.actor_id}, org={self.organization_id})>"
        )
    
    @property
    def actor_name(self) -> Optional[str]:
        """Get actor's name if available."""
        if self.actor:
            return getattr(self.actor, "name", self.actor.email)
        return "System"
    
    @property
    def event_category(self) -> str:
        """Extract event category from event type (e.g., 'document' from 'document.created')."""
        return self.event_type.split(".")[0] if "." in self.event_type else "unknown"
    
    @property
    def event_action(self) -> str:
        """Extract event action from event type (e.g., 'created' from 'document.created')."""
        parts = self.event_type.split(".")
        return parts[1] if len(parts) > 1 else self.event_type
    
    def to_dict(self, include_actor: bool = True) -> dict:
        """Convert to dictionary for API responses."""
        data = {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "event_type": self.event_type,
            "event_category": self.event_category,
            "event_action": self.event_action,
            "resource_type": self.resource_type,
            "resource_id": str(self.resource_id) if self.resource_id else None,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
        }
        
        if include_actor:
            data["actor"] = {
                "id": str(self.actor_id) if self.actor_id else None,
                "name": self.actor_name,
            }
        
        return data
    
    @classmethod
    def create_event(
        cls,
        organization_id: UUID,
        event_type: str,
        actor_id: Optional[UUID] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[UUID] = None,
        metadata: Optional[dict] = None,
    ) -> "ActivityEvent":
        """
        Factory method to create activity events.
        
        Args:
            organization_id: Organization where event occurred
            event_type: Type of event (e.g., "document.created")
            actor_id: User who performed the action (optional)
            resource_type: Type of resource affected (optional)
            resource_id: ID of resource affected (optional)
            metadata: Additional event context (optional)
        
        Returns:
            New ActivityEvent instance
        """
        return cls(
            organization_id=organization_id,
            event_type=event_type,
            actor_id=actor_id,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata or {},
        )
