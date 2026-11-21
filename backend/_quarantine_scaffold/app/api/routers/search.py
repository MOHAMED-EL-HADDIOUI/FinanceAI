"""
Search API Router
Phase 2B Week 4: Advanced Search & Filtering

REST API endpoints for search functionality:
- Full-text search with filters
- Saved searches CRUD
- Search suggestions/autocomplete
- Search analytics
"""

from typing import List, Optional, Dict, Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field, validator
from datetime import datetime

from app.database import get_db
from app.services.search_service import SearchService
from app.models.search import SavedSearch, SearchAnalytic
from app.models.user import User
from app.api.dependencies import get_current_user, limiter


router = APIRouter(prefix="/search", tags=["search"])


# ============================================================================
# Request/Response Models
# ============================================================================

class SearchRequest(BaseModel):
    """Search request body."""
    query: str = Field(..., min_length=1, max_length=500, description="Search query")
    filters: Optional[Dict[str, Any]] = Field(default={}, description="Filter conditions")
    sort_by: str = Field(default="relevance", description="Sort order")
    limit: int = Field(default=50, ge=1, le=100, description="Results per page")
    offset: int = Field(default=0, ge=0, description="Pagination offset")
    
    @validator('sort_by')
    def validate_sort_by(cls, v):
        allowed = ['relevance', 'date', 'title', 'quality']
        if v not in allowed:
            raise ValueError(f"sort_by must be one of {allowed}")
        return v


class SearchResultItem(BaseModel):
    """Single search result."""
    id: str
    title: str
    snippet: str
    description: Optional[str]
    document_type: Optional[str]
    status: str
    created_by: str
    created_at: str
    updated_at: str
    tags: List[str]
    relevance_score: float
    word_count: Optional[int]
    view_count: int
    comment_count: int


class SearchResponse(BaseModel):
    """Search results response."""
    results: List[SearchResultItem]
    total: int
    query: str
    filters: Dict[str, Any]
    sort_by: str
    limit: int
    offset: int
    execution_time_ms: int
    has_more: bool


class SavedSearchCreate(BaseModel):
    """Create saved search request."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    query_text: str = Field(..., min_length=1)
    filters: Dict[str, Any] = Field(default={})
    sort_by: str = Field(default="relevance")
    is_public: bool = Field(default=False)
    shared_with_team_id: Optional[str] = None


class SavedSearchUpdate(BaseModel):
    """Update saved search request."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    query_text: Optional[str] = None
    filters: Optional[Dict[str, Any]] = None
    sort_by: Optional[str] = None
    is_public: Optional[bool] = None
    shared_with_team_id: Optional[str] = None


class SavedSearchResponse(BaseModel):
    """Saved search response."""
    id: str
    user_id: str
    name: str
    description: Optional[str]
    query_text: str
    filters: Dict[str, Any]
    sort_by: str
    is_public: bool
    shared_with_team_id: Optional[str]
    execution_count: int
    last_executed_at: Optional[str]
    created_at: str
    updated_at: str


class ClickTrackRequest(BaseModel):
    """Track click on search result."""
    search_id: str
    document_id: str
    position: int = Field(..., ge=1, description="Position in results (1-based)")


class SearchSuggestion(BaseModel):
    """Search suggestion."""
    query: str
    source: str  # 'popular', 'history', 'saved'
    execution_count: Optional[int] = None


class SearchAnalyticsResponse(BaseModel):
    """Search analytics summary."""
    total_searches: int
    unique_queries: int
    avg_execution_time_ms: float
    zero_result_rate: float
    click_through_rate: float
    popular_queries: List[Dict[str, Any]]
    popular_filters: Dict[str, int]
    search_trend: List[Dict[str, Any]]


# ============================================================================
# Endpoints
# ============================================================================

@router.post("/", response_model=SearchResponse)
@limiter.limit("100/minute")
async def search_documents(
    request: SearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Search documents with full-text search and advanced filtering.
    
    **Query Syntax**:
    - Simple: `machine learning`
    - Boolean: `AI AND ethics`, `python OR javascript`
    - NOT: `AI NOT surveillance`
    - Phrases: `"quarterly report"`
    - Wildcards: `auto*`, `regul*tion`
    - Field-specific: `author:john`, `title:proposal`
    
    **Filter Options**:
    - `date_range`: `{start, end, preset}`
    - `authors`: `[user_id, ...]`
    - `types`: `[type, ...]`
    - `tags`: `{values: [...], match: 'any'|'all'}`
    - `status`: `draft|published|archived`
    - `workspace_id`: `uuid`
    - `has_comments`: `boolean`
    - `has_insights`: `boolean`
    - `sentiment`: `positive|negative|neutral`
    - `quality_score`: `{min, max}`
    - `topics`: `[topic, ...]`
    
    **Sort Options**: `relevance`, `date`, `title`, `quality`
    """
    service = SearchService(db)
    
    try:
        results = await service.search_documents(
            query_text=request.query,
            filters=request.filters,
            sort_by=request.sort_by,
            limit=request.limit,
            offset=request.offset,
            user_id=current_user.id
        )
        return results
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}"
        )


@router.get("/suggestions")
@limiter.limit("200/minute")
async def get_search_suggestions(
    q: str = Query(..., min_length=1, max_length=100, description="Query prefix"),
    limit: int = Query(10, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get search suggestions/autocomplete.
    
    Returns suggestions from:
    - Popular queries
    - User's search history
    - User's saved searches
    """
    service = SearchService(db)
    
    try:
        suggestions = await service.get_suggestions(
            query_text=q,
            user_id=current_user.id,
            limit=limit
        )
        return {"suggestions": suggestions, "query": q}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get suggestions: {str(e)}"
        )


@router.post("/track-click")
async def track_click(
    request: ClickTrackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Track when user clicks on a search result.
    
    Used for analytics and relevance tuning.
    """
    service = SearchService(db)
    
    try:
        await service.track_click(
            search_id=UUID(request.search_id),
            document_id=UUID(request.document_id),
            position=request.position
        )
        return {"success": True}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to track click: {str(e)}"
        )


# ============================================================================
# Saved Searches Endpoints
# ============================================================================

@router.post("/saved", response_model=SavedSearchResponse, status_code=status.HTTP_201_CREATED)
async def create_saved_search(
    request: SavedSearchCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new saved search.
    
    Saved searches can be:
    - Private (only visible to creator)
    - Public (visible to all users)
    - Shared with a team
    """
    service = SearchService(db)
    
    try:
        saved_search = await service.create_saved_search(
            user_id=current_user.id,
            name=request.name,
            query_text=request.query_text,
            filters=request.filters,
            description=request.description,
            sort_by=request.sort_by
        )
        
        if request.is_public:
            saved_search.is_public = True
        
        if request.shared_with_team_id:
            saved_search.shared_with_team_id = UUID(request.shared_with_team_id)
        
        db.commit()
        db.refresh(saved_search)
        
        return saved_search.to_dict()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create saved search: {str(e)}"
        )


@router.get("/saved", response_model=List[SavedSearchResponse])
async def get_saved_searches(
    include_public: bool = Query(True, description="Include public saved searches"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get user's saved searches.
    
    Returns:
    - User's own saved searches
    - Public saved searches (if include_public=true)
    """
    service = SearchService(db)
    
    try:
        saved_searches = await service.get_user_saved_searches(
            user_id=current_user.id,
            include_public=include_public
        )
        return [s.to_dict() for s in saved_searches]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get saved searches: {str(e)}"
        )


@router.get("/saved/{saved_search_id}", response_model=SavedSearchResponse)
async def get_saved_search(
    saved_search_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a single saved search by ID."""
    saved_search = db.query(SavedSearch).filter(
        SavedSearch.id == UUID(saved_search_id)
    ).first()
    
    if not saved_search:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved search not found"
        )
    
    # Check access permission
    if (saved_search.user_id != current_user.id and 
        not saved_search.is_public and
        saved_search.shared_with_team_id not in [t.id for t in current_user.teams]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return saved_search.to_dict()


@router.put("/saved/{saved_search_id}", response_model=SavedSearchResponse)
async def update_saved_search(
    saved_search_id: str,
    request: SavedSearchUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a saved search."""
    saved_search = db.query(SavedSearch).filter(
        SavedSearch.id == UUID(saved_search_id)
    ).first()
    
    if not saved_search:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved search not found"
        )
    
    # Only owner can update
    if saved_search.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the owner can update this saved search"
        )
    
    try:
        # Update fields
        if request.name is not None:
            saved_search.name = request.name
        if request.description is not None:
            saved_search.description = request.description
        if request.query_text is not None:
            saved_search.query_text = request.query_text
        if request.filters is not None:
            saved_search.filters = request.filters
        if request.sort_by is not None:
            saved_search.sort_by = request.sort_by
        if request.is_public is not None:
            saved_search.is_public = request.is_public
        if request.shared_with_team_id is not None:
            saved_search.shared_with_team_id = UUID(request.shared_with_team_id)
        
        saved_search.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(saved_search)
        
        return saved_search.to_dict()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update saved search: {str(e)}"
        )


@router.delete("/saved/{saved_search_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_saved_search(
    saved_search_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a saved search."""
    saved_search = db.query(SavedSearch).filter(
        SavedSearch.id == UUID(saved_search_id)
    ).first()
    
    if not saved_search:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved search not found"
        )
    
    # Only owner can delete
    if saved_search.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the owner can delete this saved search"
        )
    
    try:
        db.delete(saved_search)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete saved search: {str(e)}"
        )


@router.post("/saved/{saved_search_id}/execute", response_model=SearchResponse)
async def execute_saved_search(
    saved_search_id: str,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Execute a saved search.
    
    Updates execution count and last_executed_at.
    """
    service = SearchService(db)
    
    try:
        results = await service.execute_saved_search(
            saved_search_id=UUID(saved_search_id),
            limit=limit,
            offset=offset
        )
        return results
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute saved search: {str(e)}"
        )


# ============================================================================
# Analytics Endpoints
# ============================================================================

@router.get("/analytics/summary", response_model=SearchAnalyticsResponse)
async def get_search_analytics(
    days: int = Query(30, ge=1, le=365, description="Days to analyze"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get search analytics summary.
    
    Admin-only endpoint for understanding search patterns.
    """
    # Check admin permission
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    try:
        from datetime import timedelta
        from sqlalchemy import func
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Total searches
        total_searches = db.query(func.count(SearchAnalytic.id)).filter(
            SearchAnalytic.created_at >= start_date
        ).scalar()
        
        # Unique queries
        unique_queries = db.query(func.count(func.distinct(SearchAnalytic.query_text))).filter(
            SearchAnalytic.created_at >= start_date
        ).scalar()
        
        # Avg execution time
        avg_execution_time = db.query(func.avg(SearchAnalytic.execution_time_ms)).filter(
            SearchAnalytic.created_at >= start_date
        ).scalar() or 0.0
        
        # Zero result rate
        zero_results = db.query(func.count(SearchAnalytic.id)).filter(
            SearchAnalytic.created_at >= start_date,
            SearchAnalytic.results_count == 0
        ).scalar()
        zero_result_rate = (zero_results / total_searches * 100) if total_searches > 0 else 0.0
        
        # Click-through rate
        clicks = db.query(func.count(SearchAnalytic.id)).filter(
            SearchAnalytic.created_at >= start_date,
            SearchAnalytic.clicked_document_id.isnot(None)
        ).scalar()
        click_through_rate = (clicks / total_searches * 100) if total_searches > 0 else 0.0
        
        # Popular queries
        popular_queries = db.query(
            SearchAnalytic.query_text,
            func.count(SearchAnalytic.id).label('count')
        ).filter(
            SearchAnalytic.created_at >= start_date
        ).group_by(SearchAnalytic.query_text).order_by(
            func.count(SearchAnalytic.id).desc()
        ).limit(10).all()
        
        return {
            "total_searches": total_searches,
            "unique_queries": unique_queries,
            "avg_execution_time_ms": round(avg_execution_time, 2),
            "zero_result_rate": round(zero_result_rate, 2),
            "click_through_rate": round(click_through_rate, 2),
            "popular_queries": [
                {"query": q, "count": c} for q, c in popular_queries
            ],
            "popular_filters": {},  # TODO: Analyze filters usage
            "search_trend": []  # TODO: Daily search counts
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get analytics: {str(e)}"
        )


@router.get("/analytics/zero-results")
async def get_zero_result_queries(
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get queries that returned zero results.
    
    Useful for identifying gaps in content or indexing.
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    try:
        from sqlalchemy import func
        
        zero_results = db.query(
            SearchAnalytic.query_text,
            func.count(SearchAnalytic.id).label('count'),
            func.max(SearchAnalytic.created_at).label('last_attempt')
        ).filter(
            SearchAnalytic.results_count == 0
        ).group_by(SearchAnalytic.query_text).order_by(
            func.count(SearchAnalytic.id).desc()
        ).limit(limit).all()
        
        return {
            "zero_result_queries": [
                {
                    "query": q,
                    "attempt_count": c,
                    "last_attempt": la.isoformat()
                }
                for q, c, la in zero_results
            ]
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get zero-result queries: {str(e)}"
        )


@router.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Search service health check."""
    try:
        # Test database connection
        db.execute(text("SELECT 1"))
        
        # Check if FTS extension is available
        result = db.execute(text("SELECT to_tsvector('english', 'test')")).scalar()
        
        return {
            "status": "healthy",
            "database": "connected",
            "full_text_search": "operational" if result else "unavailable"
        }
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "error": str(e)
            }
        )
