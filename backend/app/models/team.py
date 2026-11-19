"""
Team/Organization models for multi-user collaboration.

This module defines the database models for:
- Organizations (teams)
- Memberships (user-team relationships)
- Invitations (pending team invites)
"""

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class Organization(Base):
    """
    Organization (Team) model.
    
    Represents a team workspace where multiple users collaborate on documents.
    """
    
    __tablename__ = "organizations"
    
    # Primary fields
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    
    # Plan and limits
    plan_type = Column(
        String(50),
        nullable=False,
        default="team",
        comment="Plan type: free, team, enterprise"
    )
    storage_limit = Column(
        BigInteger,
        nullable=False,
        default=10737418240,  # 10GB in bytes
        comment="Maximum storage in bytes"
    )
    storage_used = Column(
        BigInteger,
        nullable=False,
        default=0,
        comment="Current storage usage in bytes"
    )
    
    # Settings (flexible JSON)
    settings = Column(
        JSONB,
        nullable=False,
        default=dict,
        comment="Team-specific settings and preferences"
    )
    
    # Timestamps
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )
    
    # Relationships
    memberships = relationship(
        "Membership",
        back_populates="organization",
        cascade="all, delete-orphan"
    )
    invitations = relationship(
        "Invitation",
        back_populates="organization",
        cascade="all, delete-orphan"
    )
    activity_events = relationship(
        "ActivityEvent",
        back_populates="organization",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Organization(id={self.id}, name={self.name}, plan={self.plan_type})>"
    
    @property
    def storage_percentage(self) -> float:
        """Calculate storage usage percentage."""
        if self.storage_limit == 0:
            return 0.0
        return (self.storage_used / self.storage_limit) * 100
    
    @property
    def is_storage_full(self) -> bool:
        """Check if storage limit is reached."""
        return self.storage_used >= self.storage_limit
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "id": str(self.id),
            "name": self.name,
            "slug": self.slug,
            "plan_type": self.plan_type,
            "storage_limit": self.storage_limit,
            "storage_used": self.storage_used,
            "storage_percentage": round(self.storage_percentage, 2),
            "is_storage_full": self.is_storage_full,
            "settings": self.settings,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


class Membership(Base):
    """
    Membership model representing user-organization relationships.
    
    Defines user roles and status within a team.
    """
    
    __tablename__ = "memberships"
    __table_args__ = (
        UniqueConstraint("organization_id", "user_id", name="uq_org_user"),
        Index("idx_membership_org", "organization_id"),
        Index("idx_membership_user", "user_id"),
        Index("idx_membership_status", "status"),
    )
    
    # Role definitions
    ROLE_OWNER = "owner"
    ROLE_ADMIN = "admin"
    ROLE_EDITOR = "editor"
    ROLE_COMMENTER = "commenter"
    ROLE_VIEWER = "viewer"
    
    VALID_ROLES = [ROLE_OWNER, ROLE_ADMIN, ROLE_EDITOR, ROLE_COMMENTER, ROLE_VIEWER]
    
    # Status definitions
    STATUS_ACTIVE = "active"
    STATUS_SUSPENDED = "suspended"
    
    VALID_STATUSES = [STATUS_ACTIVE, STATUS_SUSPENDED]
    
    # Primary fields
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )
    user_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    
    # Role and status
    role = Column(
        String(50),
        nullable=False,
        comment="User role: owner, admin, editor, commenter, viewer"
    )
    status = Column(
        String(50),
        nullable=False,
        default=STATUS_ACTIVE,
        comment="Membership status: active, suspended"
    )
    
    # Timestamps
    joined_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    last_active_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="memberships")
    user = relationship("User", back_populates="memberships")
    
    def __repr__(self) -> str:
        return (
            f"<Membership(id={self.id}, org={self.organization_id}, "
            f"user={self.user_id}, role={self.role})>"
        )
    
    @property
    def can_manage_members(self) -> bool:
        """Check if role can manage team members."""
        return self.role in [self.ROLE_OWNER, self.ROLE_ADMIN]
    
    @property
    def can_edit_documents(self) -> bool:
        """Check if role can edit documents."""
        return self.role in [self.ROLE_OWNER, self.ROLE_ADMIN, self.ROLE_EDITOR]
    
    @property
    def can_comment(self) -> bool:
        """Check if role can add comments."""
        return self.role in [
            self.ROLE_OWNER,
            self.ROLE_ADMIN,
            self.ROLE_EDITOR,
            self.ROLE_COMMENTER
        ]
    
    @property
    def is_active(self) -> bool:
        """Check if membership is active."""
        return self.status == self.STATUS_ACTIVE
    
    def to_dict(self, include_user: bool = False) -> dict:
        """Convert to dictionary for API responses."""
        data = {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "user_id": str(self.user_id),
            "role": self.role,
            "status": self.status,
            "joined_at": self.joined_at.isoformat(),
            "last_active_at": self.last_active_at.isoformat(),
            "permissions": {
                "can_manage_members": self.can_manage_members,
                "can_edit_documents": self.can_edit_documents,
                "can_comment": self.can_comment,
            }
        }
        
        if include_user and self.user:
            data["user"] = {
                "id": str(self.user.id),
                "email": self.user.email,
                "name": getattr(self.user, "name", None),
            }
        
        return data


class Invitation(Base):
    """
    Invitation model for pending team invites.
    
    Represents an email invitation to join an organization.
    """
    
    __tablename__ = "invitations"
    __table_args__ = (
        Index("idx_invitation_token", "token"),
        Index("idx_invitation_email_org", "email", "organization_id"),
        Index("idx_invitation_expires", "expires_at"),
    )
    
    # Primary fields
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )
    email = Column(String(255), nullable=False, index=True)
    role = Column(
        String(50),
        nullable=False,
        comment="Role to assign when invitation is accepted"
    )
    
    # Token for acceptance link
    token = Column(String(255), unique=True, nullable=False, index=True)
    
    # Tracking
    invited_by = Column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    
    # Timestamps
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    accepted_at = Column(DateTime, nullable=True)
    
    # Relationships
    organization = relationship("Organization", back_populates="invitations")
    inviter = relationship("User", foreign_keys=[invited_by])
    
    def __repr__(self) -> str:
        return (
            f"<Invitation(id={self.id}, email={self.email}, "
            f"org={self.organization_id}, role={self.role})>"
        )
    
    @property
    def is_expired(self) -> bool:
        """Check if invitation has expired."""
        return datetime.utcnow() > self.expires_at
    
    @property
    def is_accepted(self) -> bool:
        """Check if invitation has been accepted."""
        return self.accepted_at is not None
    
    @property
    def is_valid(self) -> bool:
        """Check if invitation can still be accepted."""
        return not self.is_expired and not self.is_accepted
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "email": self.email,
            "role": self.role,
            "token": self.token,
            "invited_by": str(self.invited_by) if self.invited_by else None,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "accepted_at": self.accepted_at.isoformat() if self.accepted_at else None,
            "is_expired": self.is_expired,
            "is_accepted": self.is_accepted,
            "is_valid": self.is_valid,
        }
