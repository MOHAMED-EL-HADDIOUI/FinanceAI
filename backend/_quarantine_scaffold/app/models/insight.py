"""
Document Insights Models

AI-powered document intelligence:
- DocumentInsight: Main insights storage
- DocumentSuggestion: Writing suggestions
- TopicTag: Topic taxonomy
- InsightCache: Cache for expensive AI operations
"""

from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, Index, JSON
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Optional

from backend.app.models.base import Base


class DocumentInsight(Base):
    """
    Store AI-generated insights for documents
    
    Caching strategy: Store insights to avoid re-processing
    Invalidation: On significant document changes (detected via content_hash)
    """
    __tablename__ = "document_insights"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, unique=True)
    
    # Summary (multiple lengths for different use cases)
    summary_short = Column(Text, nullable=True)  # 1-2 sentences
    summary_medium = Column(Text, nullable=True)  # 3-5 sentences
    summary_long = Column(Text, nullable=True)  # Full paragraph
    key_points = Column(JSON, nullable=True)  # List of bullet points
    
    # Sentiment Analysis
    sentiment_score = Column(Float, nullable=True)  # -1 (negative) to 1 (positive)
    sentiment_label = Column(String(20), nullable=True)  # positive/neutral/negative
    sentiment_confidence = Column(Float, nullable=True)  # 0-1 confidence
    tone = Column(String(50), nullable=True)  # professional/casual/formal/persuasive/etc
    emotions = Column(JSON, nullable=True)  # {joy: 0.8, anger: 0.1, ...}
    
    # Topics & Categories
    topics = Column(ARRAY(String), nullable=True)  # Extracted topics
    categories = Column(ARRAY(String), nullable=True)  # Document categories
    entities = Column(JSON, nullable=True)  # Named entities: {people: [], places: [], orgs: []}
    keywords = Column(ARRAY(String), nullable=True)  # Top keywords
    
    # Quality Metrics
    quality_score = Column(Float, nullable=True)  # 0-100 overall quality
    readability_score = Column(Float, nullable=True)  # Flesch-Kincaid grade level
    complexity_score = Column(Float, nullable=True)  # Sentence complexity
    completeness_score = Column(Float, nullable=True)  # Content completeness
    seo_score = Column(Float, nullable=True)  # SEO optimization score
    engagement_score = Column(Float, nullable=True)  # Predicted engagement
    
    # Document Statistics
    word_count = Column(Integer, nullable=True)
    sentence_count = Column(Integer, nullable=True)
    paragraph_count = Column(Integer, nullable=True)
    reading_time_minutes = Column(Integer, nullable=True)
    avg_sentence_length = Column(Float, nullable=True)
    vocabulary_richness = Column(Float, nullable=True)  # Unique words ratio
    
    # Cache Management
    content_hash = Column(String(64), nullable=False, index=True)  # SHA-256 for cache invalidation
    analyzed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)  # Cache expiration
    
    # AI Model Info
    model_version = Column(String(50), nullable=True)  # GPT-4, Claude-3, etc
    processing_time_ms = Column(Integer, nullable=True)  # Time taken to generate
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    document = relationship("Document", back_populates="insights")
    suggestions = relationship("DocumentSuggestion", back_populates="insight", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_document_insights_document_id', 'document_id'),
        Index('idx_document_insights_content_hash', 'content_hash'),
        Index('idx_document_insights_expires_at', 'expires_at'),
        Index('idx_document_insights_analyzed_at', 'analyzed_at'),
    )
    
    def is_expired(self) -> bool:
        """Check if insight cache has expired"""
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at
    
    def needs_refresh(self, new_content_hash: str) -> bool:
        """Check if insights need refresh due to content change"""
        return self.content_hash != new_content_hash or self.is_expired()
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for API response"""
        return {
            "id": str(self.id),
            "document_id": str(self.document_id),
            "summary": {
                "short": self.summary_short,
                "medium": self.summary_medium,
                "long": self.summary_long,
                "key_points": self.key_points or []
            },
            "sentiment": {
                "score": self.sentiment_score,
                "label": self.sentiment_label,
                "confidence": self.sentiment_confidence,
                "tone": self.tone,
                "emotions": self.emotions or {}
            },
            "topics": {
                "topics": self.topics or [],
                "categories": self.categories or [],
                "entities": self.entities or {},
                "keywords": self.keywords or []
            },
            "quality": {
                "overall_score": self.quality_score,
                "readability_score": self.readability_score,
                "complexity_score": self.complexity_score,
                "completeness_score": self.completeness_score,
                "seo_score": self.seo_score,
                "engagement_score": self.engagement_score
            },
            "statistics": {
                "word_count": self.word_count,
                "sentence_count": self.sentence_count,
                "paragraph_count": self.paragraph_count,
                "reading_time_minutes": self.reading_time_minutes,
                "avg_sentence_length": self.avg_sentence_length,
                "vocabulary_richness": self.vocabulary_richness
            },
            "meta": {
                "analyzed_at": self.analyzed_at.isoformat() if self.analyzed_at else None,
                "expires_at": self.expires_at.isoformat() if self.expires_at else None,
                "model_version": self.model_version,
                "processing_time_ms": self.processing_time_ms,
                "is_expired": self.is_expired()
            }
        }


class DocumentSuggestion(Base):
    """
    Store AI-generated writing suggestions
    
    Types: grammar, style, readability, vocabulary, formatting
    Severity: error (must fix), warning (should fix), info (consider)
    """
    __tablename__ = "document_suggestions"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    insight_id = Column(UUID(as_uuid=True), ForeignKey("document_insights.id", ondelete="CASCADE"), nullable=False)
    
    # Suggestion Details
    suggestion_type = Column(String(50), nullable=False)  # grammar/style/readability/vocabulary/formatting
    severity = Column(String(20), nullable=False)  # error/warning/info
    category = Column(String(50), nullable=True)  # Subcategory: spelling, punctuation, clarity, etc
    
    # Text Context
    original_text = Column(Text, nullable=False)  # Text to replace
    suggested_text = Column(Text, nullable=True)  # Replacement (None for deletion)
    explanation = Column(Text, nullable=True)  # Why this suggestion
    
    # Position in Document
    position_start = Column(Integer, nullable=False)  # Character offset start
    position_end = Column(Integer, nullable=False)  # Character offset end
    line_number = Column(Integer, nullable=True)  # Line number (if available)
    
    # User Actions
    applied = Column(Boolean, default=False, nullable=False)
    dismissed = Column(Boolean, default=False, nullable=False)
    applied_at = Column(DateTime(timezone=True), nullable=True)
    dismissed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Confidence & Impact
    confidence = Column(Float, nullable=True)  # 0-1 AI confidence
    impact_score = Column(Float, nullable=True)  # Expected quality improvement
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    insight = relationship("DocumentInsight", back_populates="suggestions")
    
    # Indexes
    __table_args__ = (
        Index('idx_document_suggestions_insight_id', 'insight_id'),
        Index('idx_document_suggestions_type', 'suggestion_type'),
        Index('idx_document_suggestions_severity', 'severity'),
        Index('idx_document_suggestions_applied', 'applied'),
    )
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for API response"""
        return {
            "id": str(self.id),
            "type": self.suggestion_type,
            "severity": self.severity,
            "category": self.category,
            "original_text": self.original_text,
            "suggested_text": self.suggested_text,
            "explanation": self.explanation,
            "position": {
                "start": self.position_start,
                "end": self.position_end,
                "line": self.line_number
            },
            "status": {
                "applied": self.applied,
                "dismissed": self.dismissed,
                "applied_at": self.applied_at.isoformat() if self.applied_at else None,
                "dismissed_at": self.dismissed_at.isoformat() if self.dismissed_at else None
            },
            "confidence": self.confidence,
            "impact_score": self.impact_score,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class TopicTag(Base):
    """
    Topic taxonomy for document categorization
    
    Extracted automatically via AI/NLP
    Can be manually curated
    """
    __tablename__ = "topic_tags"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Topic Details
    name = Column(String(100), nullable=False, unique=True, index=True)
    slug = Column(String(100), nullable=False, unique=True, index=True)  # URL-friendly
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=True)  # Hierarchical category
    color = Column(String(7), nullable=True)  # Hex color for UI
    icon = Column(String(50), nullable=True)  # Icon name/emoji
    
    # Statistics
    document_count = Column(Integer, default=0, nullable=False)  # How many docs have this topic
    trending_score = Column(Float, default=0.0, nullable=False)  # Popularity score
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships (via document topics array, not explicit FK)
    # We'll query dynamically: documents where topics @> ARRAY['topic_name']
    
    # Source
    source = Column(String(20), default="ai", nullable=False)  # ai/manual/imported
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_topic_tags_name', 'name'),
        Index('idx_topic_tags_slug', 'slug'),
        Index('idx_topic_tags_category', 'category'),
        Index('idx_topic_tags_trending', 'trending_score'),
        Index('idx_topic_tags_document_count', 'document_count'),
    )
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for API response"""
        return {
            "id": str(self.id),
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "category": self.category,
            "color": self.color,
            "icon": self.icon,
            "statistics": {
                "document_count": self.document_count,
                "trending_score": self.trending_score,
                "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None
            },
            "source": self.source,
            "created_by": str(self.created_by) if self.created_by else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


class InsightCache(Base):
    """
    Generic cache for expensive AI/NLP operations
    
    Used to avoid redundant processing of same content
    Key: content_hash + insight_type
    """
    __tablename__ = "insight_cache"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Cache Key
    content_hash = Column(String(64), nullable=False, index=True)  # SHA-256
    insight_type = Column(String(50), nullable=False, index=True)  # summary/sentiment/topics/etc
    cache_key = Column(String(128), nullable=False, unique=True, index=True)  # hash + type
    
    # Cached Result
    result = Column(JSON, nullable=False)  # Actual insight data
    
    # Cache Management
    hit_count = Column(Integer, default=0, nullable=False)  # How many times used
    expires_at = Column(DateTime(timezone=True), nullable=False)  # TTL
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_accessed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_insight_cache_key', 'cache_key'),
        Index('idx_insight_cache_content_hash', 'content_hash'),
        Index('idx_insight_cache_expires_at', 'expires_at'),
    )
    
    def is_expired(self) -> bool:
        """Check if cache entry has expired"""
        return datetime.utcnow() > self.expires_at
    
    def increment_hit(self):
        """Increment hit counter and update last accessed"""
        self.hit_count += 1
        self.last_accessed_at = datetime.utcnow()
    
    @staticmethod
    def generate_cache_key(content_hash: str, insight_type: str) -> str:
        """Generate cache key from hash and type"""
        return f"{content_hash}:{insight_type}"
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for API response"""
        return {
            "id": str(self.id),
            "cache_key": self.cache_key,
            "insight_type": self.insight_type,
            "result": self.result,
            "hit_count": self.hit_count,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "is_expired": self.is_expired(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_accessed_at": self.last_accessed_at.isoformat() if self.last_accessed_at else None
        }


# Update Document model relationship (add to existing Document model)
"""
Add to Document model in backend/app/models/document.py:

from sqlalchemy.orm import relationship

class Document(Base):
    # ... existing fields ...
    
    # Add relationship
    insights = relationship("DocumentInsight", back_populates="document", uselist=False)
"""
