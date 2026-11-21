"""
Upload Batch Models for Phase 1B
Handles batch document uploads with progress tracking
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import enum

from app.database import Base


class BatchStatus(str, enum.Enum):
    """Upload batch status enum"""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class BatchItemStatus(str, enum.Enum):
    """Individual file status in batch"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class UploadBatch(Base):
    """
    Represents a batch upload operation
    Tracks overall progress for multiple files uploaded together
    """
    __tablename__ = "upload_batches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    # Progress tracking
    total_files = Column(Integer, nullable=False, default=0)
    processed_files = Column(Integer, nullable=False, default=0)
    completed_files = Column(Integer, nullable=False, default=0)
    failed_files = Column(Integer, nullable=False, default=0)
    skipped_files = Column(Integer, nullable=False, default=0)
    
    # Status
    status = Column(Enum(BatchStatus), nullable=False, default=BatchStatus.QUEUED, index=True)
    error_message = Column(Text, nullable=True)
    
    # Metadata
    metadata = Column(JSONB, nullable=True)  # {upload_method: "drag_drop", client_info: {...}}
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="upload_batches")
    items = relationship("UploadBatchItem", back_populates="batch", cascade="all, delete-orphan")
    
    @property
    def progress_percentage(self) -> float:
        """Calculate overall progress percentage"""
        if self.total_files == 0:
            return 0.0
        return (self.processed_files / self.total_files) * 100
    
    @property
    def is_complete(self) -> bool:
        """Check if batch is fully processed"""
        return self.processed_files >= self.total_files
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate"""
        if self.processed_files == 0:
            return 0.0
        return (self.completed_files / self.processed_files) * 100
    
    def to_dict(self):
        """Serialize to dict for API responses"""
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "total_files": self.total_files,
            "processed_files": self.processed_files,
            "completed_files": self.completed_files,
            "failed_files": self.failed_files,
            "skipped_files": self.skipped_files,
            "status": self.status.value,
            "progress_percentage": round(self.progress_percentage, 2),
            "success_rate": round(self.success_rate, 2),
            "error_message": self.error_message,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "items": [item.to_dict() for item in self.items] if self.items else []
        }


class UploadBatchItem(Base):
    """
    Represents a single file in a batch upload
    Tracks individual file processing status
    """
    __tablename__ = "upload_batch_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    batch_id = Column(UUID(as_uuid=True), ForeignKey("upload_batches.id"), nullable=False, index=True)
    
    # File info
    filename = Column(String(500), nullable=False)
    original_filename = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)  # bytes
    mime_type = Column(String(100), nullable=True)
    
    # Processing status
    status = Column(Enum(BatchItemStatus), nullable=False, default=BatchItemStatus.PENDING, index=True)
    progress = Column(Float, nullable=False, default=0.0)  # 0-100
    error_message = Column(Text, nullable=True)
    
    # Result
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=True, index=True)
    
    # Processing details
    processing_stages = Column(JSONB, nullable=True)  # Track which stages completed
    # Example: {upload: true, ocr: true, indexing: false, tables: false}
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Celery task tracking
    celery_task_id = Column(String(255), nullable=True, index=True)
    
    # Relationships
    batch = relationship("UploadBatch", back_populates="items")
    document = relationship("Document", back_populates="batch_items")
    
    @property
    def processing_time_seconds(self) -> Optional[float]:
        """Calculate processing time"""
        if self.started_at and self.completed_at:
            delta = self.completed_at - self.started_at
            return delta.total_seconds()
        return None
    
    @property
    def is_finished(self) -> bool:
        """Check if processing is done (success or failure)"""
        return self.status in [BatchItemStatus.COMPLETED, BatchItemStatus.FAILED, BatchItemStatus.SKIPPED]
    
    def to_dict(self):
        """Serialize to dict for API responses"""
        return {
            "id": str(self.id),
            "batch_id": str(self.batch_id),
            "filename": self.filename,
            "original_filename": self.original_filename,
            "file_size": self.file_size,
            "mime_type": self.mime_type,
            "status": self.status.value,
            "progress": round(self.progress, 2),
            "error_message": self.error_message,
            "document_id": str(self.document_id) if self.document_id else None,
            "processing_stages": self.processing_stages,
            "processing_time_seconds": self.processing_time_seconds,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "celery_task_id": self.celery_task_id
        }
