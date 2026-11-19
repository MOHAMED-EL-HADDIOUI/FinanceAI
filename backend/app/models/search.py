"""
Search Models
Phase 2B Week 4: Advanced Search & Filtering

Models for saved searches, search analytics, and search index metadata.
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID, uuid4
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, Text, 
    TIMESTAMP, ForeignKey, Index, CheckConstraint
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
from sqlalchemy.orm import relationship
from app.database import Base


class SavedSearch(Base):
    """
    Saved search queries for quick re-execution.
    
    Users can save frequently used search queries with filters,
    share them with team members, and track usage statistics.
    """
    __tablename__ = "saved_searches"
    
    # Primary Key
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Ownership
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Search Definition
    name = Column(String(255), nullable=False)
    description = Column(Text)
    query_text = Column(Text)  # The search query string
    filters = Column(JSONB, default={})  # Complex filter object
    sort_by = Column(String(50), default="relevance")  # relevance, date, title, quality
    
    # Sharing
    is_public = Column(Boolean, default=False)
    shared_with_team_id = Column(PG_UUID(as_uuid=True), ForeignKey("teams.id", ondelete="SET NULL"))
    
    # Usage Statistics
    execution_count = Column(Integer, default=0)
    last_executed_at = Column(TIMESTAMP)
    
    # Timestamps
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="saved_searches")
    team = relationship("Team", back_populates="saved_searches")
    
    # Indexes
    __table_args__ = (
        Index('idx_saved_searches_user', 'user_id'),
        Index('idx_saved_searches_team', 'shared_with_team_id'),
        Index('idx_saved_searches_public', 'is_public', postgresql_where=Column('is_public') == True),
        Index('idx_saved_searches_name', 'name'),
        Index('idx_saved_searches_execution_count', 'execution_count'),
        CheckConstraint('execution_count >= 0', name='check_execution_count_non_negative'),
    )
    
    def __repr__(self):
        return f"<SavedSearch {self.name} by user {self.user_id}>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'id': str(self.id),
            'user_id': str(self.user_id),
            'name': self.name,
            'description': self.description,
            'query_text': self.query_text,
            'filters': self.filters,
            'sort_by': self.sort_by,
            'is_public': self.is_public,
            'shared_with_team_id': str(self.shared_with_team_id) if self.shared_with_team_id else None,
            'execution_count': self.execution_count,
            'last_executed_at': self.last_executed_at.isoformat() if self.last_executed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
    
    def increment_execution_count(self):
        """Increment execution counter and update timestamp."""
        self.execution_count += 1
        self.last_executed_at = datetime.utcnow()


class SearchAnalytic(Base):
    """
    Search analytics tracking for understanding user behavior.
    
    Tracks every search query, results, and user interactions to:
    - Identify popular queries
    - Find zero-result queries (failed searches)
    - Measure search performance
    - Optimize search relevance
    """
    __tablename__ = "search_analytics"
    
    # Primary Key
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # User (nullable for anonymous tracking)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    
    # Search Query
    query_text = Column(Text, nullable=False)
    filters = Column(JSONB, default={})
    
    # Search Results
    results_count = Column(Integer)
    execution_time_ms = Column(Integer)  # Query execution time in milliseconds
    
    # User Interaction
    clicked_document_id = Column(PG_UUID(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"))
    clicked_position = Column(Integer)  # Position in results list (1-based)
    
    # Context
    search_context = Column(String(50))  # 'global', 'workspace', 'folder'
    source = Column(String(50))  # 'search_bar', 'saved_search', 'api', 'suggestion'
    
    # Timestamp
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="search_analytics")
    clicked_document = relationship("Document")
    
    # Indexes
    __table_args__ = (
        Index('idx_search_analytics_user', 'user_id', 'created_at'),
        Index('idx_search_analytics_created_at', 'created_at'),
        Index('idx_search_analytics_query_fts', 'query_text', postgresql_using='gin',
              postgresql_ops={'query_text': 'gin_trgm_ops'}),
        Index('idx_search_analytics_results_count', 'results_count'),
        Index('idx_search_analytics_zero_results', 'results_count', 
              postgresql_where=Column('results_count') == 0),
        Index('idx_search_analytics_source', 'source'),
        CheckConstraint('results_count >= 0', name='check_results_count_non_negative'),
        CheckConstraint('execution_time_ms >= 0', name='check_execution_time_non_negative'),
        CheckConstraint('clicked_position > 0', name='check_clicked_position_positive'),
    )
    
    def __repr__(self):
        return f"<SearchAnalytic query='{self.query_text[:30]}...' results={self.results_count}>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'id': str(self.id),
            'user_id': str(self.user_id) if self.user_id else None,
            'query_text': self.query_text,
            'filters': self.filters,
            'results_count': self.results_count,
            'execution_time_ms': self.execution_time_ms,
            'clicked_document_id': str(self.clicked_document_id) if self.clicked_document_id else None,
            'clicked_position': self.clicked_position,
            'search_context': self.search_context,
            'source': self.source,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
    
    @property
    def is_zero_result(self) -> bool:
        """Check if this search returned zero results."""
        return self.results_count == 0
    
    @property
    def had_click_through(self) -> bool:
        """Check if user clicked on any result."""
        return self.clicked_document_id is not None


class SearchIndex(Base):
    """
    Search index metadata for tracking and maintenance.
    
    Tracks information about database indexes used for search:
    - Index names and types
    - Statistics (size, document count)
    - Last rebuild time
    - Performance metrics
    """
    __tablename__ = "search_indexes"
    
    # Primary Key
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Index Definition
    index_name = Column(String(100), unique=True, nullable=False)
    index_type = Column(String(50))  # 'gin', 'btree', 'gist', 'hash'
    table_name = Column(String(100))
    column_name = Column(String(100))
    
    # Statistics
    document_count = Column(Integer, default=0)
    index_size_bytes = Column(Integer)  # Size of the index on disk
    avg_query_time_ms = Column(Float)  # Average query execution time
    
    # Maintenance
    last_rebuilt_at = Column(TIMESTAMP)
    last_vacuumed_at = Column(TIMESTAMP)
    rebuild_required = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_search_indexes_name', 'index_name'),
        Index('idx_search_indexes_table', 'table_name'),
        Index('idx_search_indexes_rebuild_required', 'rebuild_required',
              postgresql_where=Column('rebuild_required') == True),
        CheckConstraint('document_count >= 0', name='check_document_count_non_negative'),
        CheckConstraint('index_size_bytes >= 0', name='check_index_size_non_negative'),
        CheckConstraint('avg_query_time_ms >= 0', name='check_avg_query_time_non_negative'),
    )
    
    def __repr__(self):
        return f"<SearchIndex {self.index_name} on {self.table_name}.{self.column_name}>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'id': str(self.id),
            'index_name': self.index_name,
            'index_type': self.index_type,
            'table_name': self.table_name,
            'column_name': self.column_name,
            'document_count': self.document_count,
            'index_size_bytes': self.index_size_bytes,
            'index_size_mb': round(self.index_size_bytes / (1024 * 1024), 2) if self.index_size_bytes else None,
            'avg_query_time_ms': self.avg_query_time_ms,
            'last_rebuilt_at': self.last_rebuilt_at.isoformat() if self.last_rebuilt_at else None,
            'last_vacuumed_at': self.last_vacuumed_at.isoformat() if self.last_vacuumed_at else None,
            'rebuild_required': self.rebuild_required,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
    
    def mark_for_rebuild(self):
        """Mark this index as requiring rebuild."""
        self.rebuild_required = True
        self.updated_at = datetime.utcnow()
    
    def record_rebuild(self):
        """Record that index was rebuilt."""
        self.last_rebuilt_at = datetime.utcnow()
        self.rebuild_required = False
        self.updated_at = datetime.utcnow()
    
    def update_statistics(self, document_count: int, size_bytes: int, avg_query_time: float):
        """Update index statistics."""
        self.document_count = document_count
        self.index_size_bytes = size_bytes
        self.avg_query_time_ms = avg_query_time
        self.updated_at = datetime.utcnow()


# Helper functions for search query building

def build_search_query(
    query_text: str,
    filters: Dict[str, Any],
    sort_by: str = "relevance",
    limit: int = 50,
    offset: int = 0
) -> str:
    """
    Build PostgreSQL full-text search query with filters.
    
    Args:
        query_text: The search query string
        filters: Dictionary of filter conditions
        sort_by: Sort order (relevance, date, title, quality)
        limit: Maximum results to return
        offset: Pagination offset
        
    Returns:
        SQL query string (parameterized)
    """
    # Base query with full-text search
    query = """
    SELECT 
        d.id,
        d.title,
        d.content,
        d.description,
        d.created_at,
        d.updated_at,
        d.created_by,
        ts_rank(
            to_tsvector('english', 
                coalesce(d.title, '') || ' ' || 
                coalesce(d.content, '') || ' ' || 
                coalesce(d.description, '')
            ),
            plainto_tsquery('english', :query_text)
        ) AS relevance_score
    FROM documents d
    WHERE to_tsvector('english', 
        coalesce(d.title, '') || ' ' || 
        coalesce(d.content, '') || ' ' || 
        coalesce(d.description, '')
    ) @@ plainto_tsquery('english', :query_text)
    """
    
    # Add filters
    filter_conditions = []
    
    if filters.get('date_range'):
        date_range = filters['date_range']
        if date_range.get('start'):
            filter_conditions.append("d.created_at >= :date_start")
        if date_range.get('end'):
            filter_conditions.append("d.created_at <= :date_end")
    
    if filters.get('authors'):
        filter_conditions.append("d.created_by = ANY(:authors)")
    
    if filters.get('types'):
        filter_conditions.append("d.document_type = ANY(:types)")
    
    if filters.get('tags'):
        filter_conditions.append("d.tags && :tags")
    
    if filters.get('status'):
        filter_conditions.append("d.status = :status")
    
    if filters.get('workspace_id'):
        filter_conditions.append("d.workspace_id = :workspace_id")
    
    if filter_conditions:
        query += " AND " + " AND ".join(filter_conditions)
    
    # Add sorting
    if sort_by == "relevance":
        query += " ORDER BY relevance_score DESC, d.created_at DESC"
    elif sort_by == "date":
        query += " ORDER BY d.created_at DESC"
    elif sort_by == "title":
        query += " ORDER BY d.title ASC"
    elif sort_by == "quality":
        query += " ORDER BY d.quality_score DESC NULLS LAST"
    
    # Add pagination
    query += " LIMIT :limit OFFSET :offset"
    
    return query


def extract_search_terms(query_text: str) -> List[str]:
    """
    Extract individual search terms from query text.
    
    Handles:
    - Simple terms
    - Quoted phrases
    - Boolean operators (AND, OR, NOT)
    
    Args:
        query_text: The search query string
        
    Returns:
        List of search terms
    """
    import re
    
    # Find quoted phrases
    phrases = re.findall(r'"([^"]*)"', query_text)
    
    # Remove quoted phrases from query
    remaining = re.sub(r'"[^"]*"', '', query_text)
    
    # Split remaining text into words
    words = remaining.split()
    
    # Remove boolean operators
    words = [w for w in words if w.upper() not in ('AND', 'OR', 'NOT')]
    
    # Combine phrases and words
    return phrases + words


def highlight_matches(text: str, query_terms: List[str], max_length: int = 200) -> str:
    """
    Highlight search term matches in text snippet.
    
    Args:
        text: The text to search
        query_terms: Terms to highlight
        max_length: Maximum snippet length
        
    Returns:
        HTML snippet with <mark> tags around matches
    """
    import re
    
    if not text or not query_terms:
        return text[:max_length] + "..." if len(text) > max_length else text
    
    # Find first match position
    first_match_pos = float('inf')
    for term in query_terms:
        match = re.search(re.escape(term), text, re.IGNORECASE)
        if match:
            first_match_pos = min(first_match_pos, match.start())
    
    # Extract snippet around first match
    if first_match_pos != float('inf'):
        start = max(0, first_match_pos - max_length // 2)
        end = min(len(text), start + max_length)
        snippet = text[start:end]
        
        # Add ellipsis
        if start > 0:
            snippet = "..." + snippet
        if end < len(text):
            snippet = snippet + "..."
    else:
        snippet = text[:max_length] + "..." if len(text) > max_length else text
    
    # Highlight matches
    for term in query_terms:
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        snippet = pattern.sub(lambda m: f'<mark>{m.group()}</mark>', snippet)
    
    return snippet
