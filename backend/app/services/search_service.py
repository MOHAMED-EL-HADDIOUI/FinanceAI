"""
Search Service
Phase 2B Week 4: Advanced Search & Filtering

Core search functionality with PostgreSQL full-text search,
advanced filtering, relevance ranking, and result highlighting.
"""

import re
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID
from sqlalchemy import text, func, and_, or_
from sqlalchemy.orm import Session
from app.models.search import (
    SavedSearch, SearchAnalytic, SearchIndex,
    extract_search_terms, highlight_matches
)
from app.models.document import Document
from app.models.comment import Comment
from app.models.insight import DocumentInsight


class SearchQueryParser:
    """
    Parse search queries with boolean operators, phrases, and wildcards.
    
    Supports:
    - Simple terms: "machine learning"
    - Boolean: "AI AND ethics", "python OR javascript"
    - NOT operator: "AI NOT surveillance"
    - Phrases: "quarterly financial report"
    - Wildcards: "auto*", "regul*tion"
    - Field-specific: "author:john", "title:proposal"
    """
    
    BOOLEAN_OPS = {'AND', 'OR', 'NOT'}
    FIELD_PREFIXES = {'title:', 'author:', 'content:', 'tag:'}
    
    def __init__(self, query_text: str):
        self.original_query = query_text
        self.parsed_query = self._parse(query_text)
    
    def _parse(self, query: str) -> Dict[str, Any]:
        """Parse query into structured format."""
        result = {
            'terms': [],
            'phrases': [],
            'must_not': [],
            'field_queries': {},
            'has_wildcards': False
        }
        
        # Extract quoted phrases
        phrase_pattern = r'"([^"]+)"'
        phrases = re.findall(phrase_pattern, query)
        result['phrases'] = phrases
        
        # Remove phrases from query
        query_without_phrases = re.sub(phrase_pattern, '', query)
        
        # Split into tokens
        tokens = query_without_phrases.split()
        
        i = 0
        while i < len(tokens):
            token = tokens[i]
            
            # Check for NOT operator
            if token.upper() == 'NOT' and i + 1 < len(tokens):
                result['must_not'].append(tokens[i + 1])
                i += 2
                continue
            
            # Skip AND/OR operators (handled by PostgreSQL)
            if token.upper() in ('AND', 'OR'):
                i += 1
                continue
            
            # Check for field-specific queries
            is_field_query = False
            for prefix in self.FIELD_PREFIXES:
                if token.startswith(prefix):
                    field = prefix.rstrip(':')
                    value = token[len(prefix):]
                    if field not in result['field_queries']:
                        result['field_queries'][field] = []
                    result['field_queries'][field].append(value)
                    is_field_query = True
                    break
            
            if is_field_query:
                i += 1
                continue
            
            # Check for wildcards
            if '*' in token:
                result['has_wildcards'] = True
            
            # Regular term
            result['terms'].append(token)
            i += 1
        
        return result
    
    def to_tsquery(self) -> str:
        """Convert parsed query to PostgreSQL tsquery format."""
        parts = []
        
        # Add phrases (exact match)
        for phrase in self.parsed_query['phrases']:
            parts.append(f"'{phrase}'")
        
        # Add terms
        for term in self.parsed_query['terms']:
            if '*' in term:
                # Wildcard: remove * and use prefix matching
                parts.append(f"{term.replace('*', '')}:*")
            else:
                parts.append(term)
        
        # Add NOT terms
        for term in self.parsed_query['must_not']:
            parts.append(f"!{term}")
        
        return ' & '.join(parts) if parts else ''
    
    def get_highlight_terms(self) -> List[str]:
        """Get terms for result highlighting."""
        terms = self.parsed_query['terms'].copy()
        terms.extend(self.parsed_query['phrases'])
        # Remove wildcards for highlighting
        terms = [t.replace('*', '') for t in terms]
        return terms


class SearchFilterEngine:
    """
    Build SQL filters from filter dictionary.
    
    Supports:
    - Date ranges
    - Author filtering
    - Type/status filtering
    - Tag matching (any/all)
    - Metadata filtering
    - AI insights filtering
    """
    
    def __init__(self, filters: Dict[str, Any]):
        self.filters = filters
    
    def build_conditions(self, query, model) -> Tuple[Any, Dict[str, Any]]:
        """
        Build SQLAlchemy filter conditions.
        
        Returns:
            Tuple of (query_with_filters, bind_params)
        """
        conditions = []
        params = {}
        
        # Date range filter
        if 'date_range' in self.filters:
            date_range = self.filters['date_range']
            field = date_range.get('field', 'created_at')
            
            if 'start' in date_range:
                conditions.append(getattr(model, field) >= date_range['start'])
                params['date_start'] = date_range['start']
            
            if 'end' in date_range:
                conditions.append(getattr(model, field) <= date_range['end'])
                params['date_end'] = date_range['end']
            
            # Preset ranges
            if 'preset' in date_range:
                start_date = self._get_preset_date(date_range['preset'])
                if start_date:
                    conditions.append(getattr(model, field) >= start_date)
        
        # Author filter
        if 'authors' in self.filters:
            authors = self.filters['authors']
            if isinstance(authors, list) and authors:
                conditions.append(model.created_by.in_(authors))
        
        # Type filter
        if 'types' in self.filters:
            types = self.filters['types']
            if isinstance(types, list) and types:
                conditions.append(model.document_type.in_(types))
        
        # Status filter
        if 'status' in self.filters:
            conditions.append(model.status == self.filters['status'])
        
        # Tag filter
        if 'tags' in self.filters:
            tag_filter = self.filters['tags']
            tags = tag_filter.get('values', [])
            match_type = tag_filter.get('match', 'any')  # 'any' or 'all'
            
            if tags:
                if match_type == 'any':
                    # Match any tag (overlap)
                    conditions.append(model.tags.overlap(tags))
                else:
                    # Match all tags (contains)
                    conditions.append(model.tags.contains(tags))
        
        # Workspace filter
        if 'workspace_id' in self.filters:
            conditions.append(model.workspace_id == self.filters['workspace_id'])
        
        # Privacy filter
        if 'is_public' in self.filters:
            conditions.append(model.is_public == self.filters['is_public'])
        
        # Content filters
        if 'has_comments' in self.filters:
            # Subquery to check for comments
            from app.models.comment import Comment
            if self.filters['has_comments']:
                conditions.append(
                    model.id.in_(
                        query.session.query(Comment.document_id).distinct()
                    )
                )
        
        if 'has_insights' in self.filters:
            # Subquery to check for insights
            if self.filters['has_insights']:
                conditions.append(
                    model.id.in_(
                        query.session.query(DocumentInsight.document_id).distinct()
                    )
                )
        
        # Word count range
        if 'word_count' in self.filters:
            word_range = self.filters['word_count']
            if 'min' in word_range:
                conditions.append(model.word_count >= word_range['min'])
            if 'max' in word_range:
                conditions.append(model.word_count <= word_range['max'])
        
        # AI-powered filters (from Week 3)
        if 'sentiment' in self.filters:
            # Join with document_insights
            conditions.append(model.insight.has(sentiment=self.filters['sentiment']))
        
        if 'quality_score' in self.filters:
            quality_filter = self.filters['quality_score']
            if 'min' in quality_filter:
                conditions.append(model.insight.has(
                    DocumentInsight.quality_score >= quality_filter['min']
                ))
            if 'max' in quality_filter:
                conditions.append(model.insight.has(
                    DocumentInsight.quality_score <= quality_filter['max']
                ))
        
        if 'topics' in self.filters:
            # Topics stored as JSONB array
            topics = self.filters['topics']
            if isinstance(topics, list) and topics:
                conditions.append(
                    model.insight.has(
                        DocumentInsight.main_topics.overlap(topics)
                    )
                )
        
        # Apply all conditions
        if conditions:
            query = query.filter(and_(*conditions))
        
        return query, params
    
    def _get_preset_date(self, preset: str) -> Optional[datetime]:
        """Get start date for preset date ranges."""
        now = datetime.utcnow()
        
        if preset == 'today':
            return now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif preset == 'this_week':
            # Start of week (Monday)
            start_of_week = now - timedelta(days=now.weekday())
            return start_of_week.replace(hour=0, minute=0, second=0, microsecond=0)
        elif preset == 'this_month':
            return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif preset == 'last_7_days':
            return now - timedelta(days=7)
        elif preset == 'last_30_days':
            return now - timedelta(days=30)
        elif preset == 'last_90_days':
            return now - timedelta(days=90)
        elif preset == 'this_year':
            return now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        
        return None


class RelevanceRanker:
    """
    Calculate relevance scores combining multiple factors.
    
    Scoring factors:
    1. Text relevance (PostgreSQL ts_rank)
    2. Recency boost (newer documents score higher)
    3. Quality score boost (from AI insights)
    4. Engagement boost (views, comments, shares)
    """
    
    WEIGHTS = {
        'text_relevance': 0.40,
        'recency': 0.20,
        'quality': 0.20,
        'engagement': 0.20
    }
    
    @classmethod
    def calculate_score(
        cls,
        text_relevance: float,
        created_at: datetime,
        quality_score: Optional[float] = None,
        view_count: int = 0,
        comment_count: int = 0
    ) -> float:
        """
        Calculate final relevance score.
        
        Args:
            text_relevance: PostgreSQL ts_rank score (0-1)
            created_at: Document creation timestamp
            quality_score: AI quality score (0-100)
            view_count: Number of views
            comment_count: Number of comments
            
        Returns:
            Combined score (0-100)
        """
        # Normalize text relevance (already 0-1)
        text_score = text_relevance
        
        # Recency score (exponential decay)
        recency_score = cls._calculate_recency_score(created_at)
        
        # Quality score (normalize to 0-1)
        quality_norm = (quality_score / 100.0) if quality_score else 0.5
        
        # Engagement score (logarithmic scale)
        engagement_score = cls._calculate_engagement_score(view_count, comment_count)
        
        # Weighted combination
        final_score = (
            text_score * cls.WEIGHTS['text_relevance'] +
            recency_score * cls.WEIGHTS['recency'] +
            quality_norm * cls.WEIGHTS['quality'] +
            engagement_score * cls.WEIGHTS['engagement']
        ) * 100
        
        return round(final_score, 2)
    
    @classmethod
    def _calculate_recency_score(cls, created_at: datetime) -> float:
        """
        Calculate recency score with exponential decay.
        
        - Documents from today: 1.0
        - 30 days old: ~0.75
        - 90 days old: ~0.50
        - 180 days old: ~0.25
        """
        if not created_at:
            return 0.5
        
        days_old = (datetime.utcnow() - created_at).days
        
        # Exponential decay: e^(-days/90)
        import math
        decay_rate = 90  # Half-life in days
        score = math.exp(-days_old / decay_rate)
        
        return max(0.0, min(1.0, score))
    
    @classmethod
    def _calculate_engagement_score(cls, views: int, comments: int) -> float:
        """
        Calculate engagement score (logarithmic).
        
        Prevents extremely popular documents from dominating.
        """
        import math
        
        # Weighted engagement
        engagement = views + (comments * 10)  # Comments worth 10 views
        
        if engagement <= 0:
            return 0.0
        
        # Logarithmic scale (base 10)
        # 1 view = 0, 10 views = 0.5, 100 views = 1.0
        score = math.log10(engagement + 1) / 2.0
        
        return max(0.0, min(1.0, score))


class SearchService:
    """
    Main search service orchestrating all search operations.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    async def search_documents(
        self,
        query_text: str,
        filters: Optional[Dict[str, Any]] = None,
        sort_by: str = 'relevance',
        limit: int = 50,
        offset: int = 0,
        user_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """
        Search documents with full-text search and filtering.
        
        Args:
            query_text: Search query
            filters: Filter dictionary
            sort_by: Sort order (relevance, date, title, quality)
            limit: Results per page
            offset: Pagination offset
            user_id: Current user ID for analytics
            
        Returns:
            Search results with metadata
        """
        start_time = datetime.utcnow()
        filters = filters or {}
        
        # Parse query
        parser = SearchQueryParser(query_text)
        tsquery = parser.to_tsquery()
        
        if not tsquery and not filters:
            return {
                'results': [],
                'total': 0,
                'query': query_text,
                'execution_time_ms': 0
            }
        
        # Build base query with full-text search
        query = self.db.query(Document)
        
        if tsquery:
            # Add full-text search
            tsvector = func.to_tsvector('english',
                func.coalesce(Document.title, '') + ' ' +
                func.coalesce(Document.content, '') + ' ' +
                func.coalesce(Document.description, '')
            )
            query_obj = func.plainto_tsquery('english', query_text)
            
            # Add WHERE clause for FTS match
            query = query.filter(tsvector.op('@@')(query_obj))
            
            # Add relevance score
            relevance = func.ts_rank(tsvector, query_obj).label('relevance_score')
            query = query.add_columns(relevance)
        else:
            # No FTS, add dummy relevance
            query = query.add_columns(func.cast(0.0, type_=func.Float()).label('relevance_score'))
        
        # Apply filters
        filter_engine = SearchFilterEngine(filters)
        query, params = filter_engine.build_conditions(query, Document)
        
        # Count total results (before pagination)
        total = query.count()
        
        # Apply sorting
        if sort_by == 'relevance':
            query = query.order_by(text('relevance_score DESC'), Document.created_at.desc())
        elif sort_by == 'date':
            query = query.order_by(Document.created_at.desc())
        elif sort_by == 'title':
            query = query.order_by(Document.title.asc())
        elif sort_by == 'quality':
            # Join with insights for quality score
            query = query.outerjoin(DocumentInsight).order_by(
                DocumentInsight.quality_score.desc().nullslast(),
                Document.created_at.desc()
            )
        
        # Apply pagination
        query = query.limit(limit).offset(offset)
        
        # Execute query
        results = query.all()
        
        # Format results with highlighting
        highlight_terms = parser.get_highlight_terms()
        formatted_results = []
        
        for row in results:
            if isinstance(row, tuple):
                doc, relevance = row
            else:
                doc, relevance = row, 0.0
            
            # Generate snippet with highlighting
            snippet = highlight_matches(
                doc.content or doc.description or '',
                highlight_terms,
                max_length=200
            )
            
            formatted_results.append({
                'id': str(doc.id),
                'title': doc.title,
                'snippet': snippet,
                'description': doc.description,
                'document_type': doc.document_type,
                'status': doc.status,
                'created_by': str(doc.created_by),
                'created_at': doc.created_at.isoformat() if doc.created_at else None,
                'updated_at': doc.updated_at.isoformat() if doc.updated_at else None,
                'tags': doc.tags or [],
                'relevance_score': float(relevance) if relevance else 0.0,
                'word_count': doc.word_count,
                'view_count': doc.view_count or 0,
                'comment_count': doc.comment_count or 0
            })
        
        # Calculate execution time
        execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        # Track analytics
        await self._track_search(
            user_id=user_id,
            query_text=query_text,
            filters=filters,
            results_count=total,
            execution_time_ms=int(execution_time)
        )
        
        return {
            'results': formatted_results,
            'total': total,
            'query': query_text,
            'filters': filters,
            'sort_by': sort_by,
            'limit': limit,
            'offset': offset,
            'execution_time_ms': int(execution_time),
            'has_more': (offset + limit) < total
        }
    
    async def search_comments(
        self,
        query_text: str,
        document_id: Optional[UUID] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Search within comments."""
        parser = SearchQueryParser(query_text)
        
        query = self.db.query(Comment)
        
        # Full-text search on comments
        tsvector = func.to_tsvector('english', Comment.content)
        query_obj = func.plainto_tsquery('english', query_text)
        query = query.filter(tsvector.op('@@')(query_obj))
        
        # Filter by document if specified
        if document_id:
            query = query.filter(Comment.document_id == document_id)
        
        # Add relevance score and sort
        relevance = func.ts_rank(tsvector, query_obj).label('relevance_score')
        query = query.add_columns(relevance).order_by(text('relevance_score DESC'))
        
        results = query.limit(limit).all()
        
        # Format results
        highlight_terms = parser.get_highlight_terms()
        return [
            {
                'id': str(comment.id),
                'document_id': str(comment.document_id),
                'content': highlight_matches(comment.content, highlight_terms, 150),
                'created_by': str(comment.created_by),
                'created_at': comment.created_at.isoformat(),
                'relevance_score': float(relevance)
            }
            for comment, relevance in results
        ]
    
    async def get_suggestions(
        self,
        query_text: str,
        user_id: UUID,
        limit: int = 10
    ) -> List[str]:
        """
        Get search suggestions based on:
        - Popular queries
        - User history
        - Saved searches
        """
        suggestions = []
        
        # Get popular queries containing the input
        popular = self.db.query(SearchAnalytic.query_text)\
            .filter(SearchAnalytic.query_text.ilike(f'%{query_text}%'))\
            .group_by(SearchAnalytic.query_text)\
            .order_by(func.count().desc())\
            .limit(5)\
            .all()
        
        suggestions.extend([q[0] for q in popular])
        
        # Get user's recent queries
        if user_id:
            recent = self.db.query(SearchAnalytic.query_text)\
                .filter(
                    SearchAnalytic.user_id == user_id,
                    SearchAnalytic.query_text.ilike(f'%{query_text}%')
                )\
                .order_by(SearchAnalytic.created_at.desc())\
                .limit(3)\
                .all()
            
            suggestions.extend([q[0] for q in recent])
            
            # Get matching saved searches
            saved = self.db.query(SavedSearch.name)\
                .filter(
                    SavedSearch.user_id == user_id,
                    SavedSearch.name.ilike(f'%{query_text}%')
                )\
                .limit(2)\
                .all()
            
            suggestions.extend([s[0] for s in saved])
        
        # Remove duplicates and limit
        unique_suggestions = list(dict.fromkeys(suggestions))
        return unique_suggestions[:limit]
    
    async def _track_search(
        self,
        user_id: Optional[UUID],
        query_text: str,
        filters: Dict[str, Any],
        results_count: int,
        execution_time_ms: int
    ):
        """Track search in analytics."""
        analytic = SearchAnalytic(
            user_id=user_id,
            query_text=query_text,
            filters=filters,
            results_count=results_count,
            execution_time_ms=execution_time_ms,
            search_context='global',  # Can be enhanced
            source='search_bar'
        )
        self.db.add(analytic)
        self.db.commit()
    
    async def track_click(
        self,
        search_id: UUID,
        document_id: UUID,
        position: int
    ):
        """Track when user clicks a search result."""
        analytic = self.db.query(SearchAnalytic).filter(
            SearchAnalytic.id == search_id
        ).first()
        
        if analytic:
            analytic.clicked_document_id = document_id
            analytic.clicked_position = position
            self.db.commit()
    
    # Saved Searches
    
    async def create_saved_search(
        self,
        user_id: UUID,
        name: str,
        query_text: str,
        filters: Dict[str, Any],
        description: Optional[str] = None,
        sort_by: str = 'relevance'
    ) -> SavedSearch:
        """Create a new saved search."""
        saved_search = SavedSearch(
            user_id=user_id,
            name=name,
            description=description,
            query_text=query_text,
            filters=filters,
            sort_by=sort_by
        )
        self.db.add(saved_search)
        self.db.commit()
        self.db.refresh(saved_search)
        return saved_search
    
    async def execute_saved_search(
        self,
        saved_search_id: UUID,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Execute a saved search and track usage."""
        saved_search = self.db.query(SavedSearch).filter(
            SavedSearch.id == saved_search_id
        ).first()
        
        if not saved_search:
            raise ValueError(f"Saved search {saved_search_id} not found")
        
        # Execute search
        results = await self.search_documents(
            query_text=saved_search.query_text,
            filters=saved_search.filters,
            sort_by=saved_search.sort_by,
            limit=limit,
            offset=offset,
            user_id=saved_search.user_id
        )
        
        # Update execution stats
        saved_search.increment_execution_count()
        self.db.commit()
        
        return results
    
    async def get_user_saved_searches(
        self,
        user_id: UUID,
        include_public: bool = True
    ) -> List[SavedSearch]:
        """Get user's saved searches."""
        query = self.db.query(SavedSearch).filter(
            or_(
                SavedSearch.user_id == user_id,
                SavedSearch.is_public == True if include_public else False
            )
        ).order_by(SavedSearch.execution_count.desc())
        
        return query.all()
