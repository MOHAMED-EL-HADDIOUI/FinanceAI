"""Document version control models."""
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, JSON, Boolean, Index
from sqlalchemy.orm import relationship
from backend.app.database import Base
import uuid


def generate_uuid():
    """Generate UUID string."""
    return str(uuid.uuid4())


class DocumentVersion(Base):
    """Document version snapshot model."""
    
    __tablename__ = "document_versions"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    version_number = Column(Integer, nullable=False)
    
    # Content snapshot
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False)  # SHA-256 hash for deduplication
    content_size = Column(Integer, nullable=False)  # Size in bytes
    
    # Metadata snapshot
    metadata = Column(JSON, default=dict)  # Snapshot of document metadata at this version
    
    # Version info
    version_type = Column(String(20), nullable=False, default="auto")  # auto, manual, merge, conflict
    description = Column(Text)  # User-provided description for manual versions
    tags = Column(JSON, default=list)  # Version tags for easy reference
    
    # Author info
    created_by = Column(String, ForeignKey("users.id", ondelete="SET NULL"))
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Change statistics
    changes_summary = Column(JSON, default=dict)  # {lines_added, lines_removed, chars_added, chars_removed}
    parent_version_id = Column(String, ForeignKey("document_versions.id", ondelete="SET NULL"))
    
    # Status
    is_current = Column(Boolean, default=False)  # Is this the current version?
    is_tagged = Column(Boolean, default=False)  # Has user-created tags?
    is_conflict_resolved = Column(Boolean, default=True)  # Was there a conflict?
    
    # Relationships
    document = relationship("Document", back_populates="versions")
    created_by_user = relationship("User", foreign_keys=[created_by])
    parent_version = relationship("DocumentVersion", remote_side=[id], foreign_keys=[parent_version_id])
    diffs = relationship("VersionDiff", back_populates="version", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_document_version", "document_id", "version_number"),
        Index("idx_document_current", "document_id", "is_current"),
        Index("idx_version_created", "created_at"),
        Index("idx_version_hash", "content_hash"),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "document_id": self.document_id,
            "version_number": self.version_number,
            "content_hash": self.content_hash,
            "content_size": self.content_size,
            "metadata": self.metadata,
            "version_type": self.version_type,
            "description": self.description,
            "tags": self.tags,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "changes_summary": self.changes_summary,
            "parent_version_id": self.parent_version_id,
            "is_current": self.is_current,
            "is_tagged": self.is_tagged,
            "is_conflict_resolved": self.is_conflict_resolved,
        }


class VersionTag(Base):
    """Named tags for important versions."""
    
    __tablename__ = "version_tags"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    version_id = Column(String, ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False)
    
    # Tag info
    name = Column(String(100), nullable=False)  # e.g., "v1.0", "Q4-Review", "Final"
    description = Column(Text)
    color = Column(String(7), default="#3b82f6")  # Hex color for UI
    
    # Metadata
    created_by = Column(String, ForeignKey("users.id", ondelete="SET NULL"))
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    version = relationship("DocumentVersion", backref="version_tags")
    created_by_user = relationship("User", foreign_keys=[created_by])
    
    # Indexes
    __table_args__ = (
        Index("idx_version_tag", "version_id", "name", unique=True),
        Index("idx_tag_created", "created_at"),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "version_id": self.version_id,
            "name": self.name,
            "description": self.description,
            "color": self.color,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class VersionDiff(Base):
    """Diff between two versions."""
    
    __tablename__ = "version_diffs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    version_id = Column(String, ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False)
    compared_to_version_id = Column(String, ForeignKey("document_versions.id", ondelete="CASCADE"))
    
    # Diff data
    diff_type = Column(String(20), nullable=False, default="unified")  # unified, split, inline
    diff_content = Column(JSON, nullable=False)  # Structured diff data
    
    # Statistics
    lines_added = Column(Integer, default=0)
    lines_removed = Column(Integer, default=0)
    lines_changed = Column(Integer, default=0)
    chars_added = Column(Integer, default=0)
    chars_removed = Column(Integer, default=0)
    
    # Metadata
    generated_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    generated_by = Column(String, ForeignKey("users.id", ondelete="SET NULL"))
    
    # Relationships
    version = relationship("DocumentVersion", foreign_keys=[version_id], back_populates="diffs")
    compared_to_version = relationship("DocumentVersion", foreign_keys=[compared_to_version_id])
    generated_by_user = relationship("User", foreign_keys=[generated_by])
    
    # Indexes
    __table_args__ = (
        Index("idx_diff_versions", "version_id", "compared_to_version_id"),
        Index("idx_diff_generated", "generated_at"),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "version_id": self.version_id,
            "compared_to_version_id": self.compared_to_version_id,
            "diff_type": self.diff_type,
            "diff_content": self.diff_content,
            "lines_added": self.lines_added,
            "lines_removed": self.lines_removed,
            "lines_changed": self.lines_changed,
            "chars_added": self.chars_added,
            "chars_removed": self.chars_removed,
            "generated_at": self.generated_at.isoformat() if self.generated_at else None,
            "generated_by": self.generated_by,
        }


class VersionConflict(Base):
    """Track merge conflicts between versions."""
    
    __tablename__ = "version_conflicts"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    
    # Conflicting versions
    version_a_id = Column(String, ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False)
    version_b_id = Column(String, ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False)
    base_version_id = Column(String, ForeignKey("document_versions.id", ondelete="CASCADE"))
    
    # Conflict data
    conflict_regions = Column(JSON, nullable=False)  # List of conflicting text regions
    conflict_type = Column(String(20), nullable=False, default="content")  # content, metadata, both
    
    # Resolution
    is_resolved = Column(Boolean, default=False)
    resolved_version_id = Column(String, ForeignKey("document_versions.id", ondelete="SET NULL"))
    resolution_strategy = Column(String(20))  # accept_a, accept_b, manual, merged
    
    # Metadata
    detected_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    resolved_at = Column(DateTime)
    resolved_by = Column(String, ForeignKey("users.id", ondelete="SET NULL"))
    
    # Relationships
    document = relationship("Document", backref="version_conflicts")
    version_a = relationship("DocumentVersion", foreign_keys=[version_a_id])
    version_b = relationship("DocumentVersion", foreign_keys=[version_b_id])
    base_version = relationship("DocumentVersion", foreign_keys=[base_version_id])
    resolved_version = relationship("DocumentVersion", foreign_keys=[resolved_version_id])
    resolved_by_user = relationship("User", foreign_keys=[resolved_by])
    
    # Indexes
    __table_args__ = (
        Index("idx_conflict_document", "document_id", "is_resolved"),
        Index("idx_conflict_detected", "detected_at"),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "document_id": self.document_id,
            "version_a_id": self.version_a_id,
            "version_b_id": self.version_b_id,
            "base_version_id": self.base_version_id,
            "conflict_regions": self.conflict_regions,
            "conflict_type": self.conflict_type,
            "is_resolved": self.is_resolved,
            "resolved_version_id": self.resolved_version_id,
            "resolution_strategy": self.resolution_strategy,
            "detected_at": self.detected_at.isoformat() if self.detected_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "resolved_by": self.resolved_by,
        }
