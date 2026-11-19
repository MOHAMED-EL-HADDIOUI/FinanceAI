"""
Activity Feed API routes.

Provides unified activity feed with filtering, search, analytics, and export.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.activity_service import ActivityService


router = APIRouter(prefix="/activity-feed", tags=["activity-feed"])


# ==================== Request/Response Models ====================

class FeedFilters(BaseModel):
    """Activity feed filter model."""
    event_types: Optional[List[str]] = Field(
        None,
        description="Filter by event types"
    )
    actor_ids: Optional[List[str]] = Field(
        None,
        description="Filter by actor IDs"
    )
    resource_types: Optional[List[str]] = Field(
        None,
        description="Filter by resource types"
    )
    search_term: Optional[str] = Field(
        None,
        description="Search term for metadata"
    )
    start_date: Optional[datetime] = Field(
        None,
        description="Start date filter"
    )
    end_date: Optional[datetime] = Field(
        None,
        description="End date filter"
    )
    has_mentions: Optional[bool] = Field(
        None,
        description="Filter for events with mentions"
    )
    is_important: Optional[bool] = Field(
        None,
        description="Filter for important events"
    )


class ActivityEventResponse(BaseModel):
    """Activity event response."""
    id: str
    organization_id: str
    event_type: str
    actor_id: Optional[str]
    resource_type: Optional[str]
    resource_id: Optional[str]
    metadata: Dict[str, Any]
    created_at: datetime
    display_text: Optional[str] = None
    
    class Config:
        from_attributes = True


class UnifiedFeedResponse(BaseModel):
    """Unified feed response with pagination."""
    events: List[ActivityEventResponse]
    total: int
    has_more: bool
    filters_applied: Dict[str, Any]
    page: Dict[str, int]


class TimelineEventResponse(BaseModel):
    """Timeline event with enriched data."""
    id: str
    timestamp: str
    event_type: str
    actor_id: Optional[str]
    resource_type: Optional[str]
    resource_id: Optional[str]
    metadata: Dict[str, Any]
    display_text: str


class AnalyticsSummary(BaseModel):
    """Analytics summary."""
    total_events: int
    avg_per_day: float
    unique_actors: int


class AnalyticsResponse(BaseModel):
    """Activity analytics response."""
    period: Dict[str, Any]
    summary: AnalyticsSummary
    event_types: List[Dict[str, Any]]
    top_contributors: List[Dict[str, Any]]
    time_series: List[Dict[str, Any]]


class UserActivitySummary(BaseModel):
    """User activity summary."""
    user_id: str
    period_days: int
    total_events: int
    avg_per_day: float
    event_breakdown: List[Dict[str, Any]]
    recent_events: List[Dict[str, Any]]


class ExportRequest(BaseModel):
    """Export request model."""
    format: str = Field(
        "json",
        description="Export format: json or csv"
    )
    filters: Optional[FeedFilters] = None
    limit: int = Field(
        1000,
        ge=1,
        le=10000,
        description="Maximum events to export"
    )


# ==================== Endpoints ====================

@router.post("/unified", response_model=UnifiedFeedResponse)
async def get_unified_feed(
    organization_id: UUID,
    user_id: Optional[str] = None,
    filters: Optional[FeedFilters] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    Get unified activity feed with advanced filtering.
    
    Supports filtering by:
    - Event types
    - Actors
    - Resource types
    - Search terms
    - Date ranges
    - Mentions and importance flags
    
    Returns paginated feed with metadata.
    """
    service = ActivityService(db)
    
    filter_dict = filters.model_dump(exclude_none=True) if filters else {}
    
    try:
        feed = await service.get_unified_feed(
            organization_id=organization_id,
            user_id=user_id,
            filters=filter_dict,
            limit=limit,
            offset=offset
        )
        
        # Convert events to response format
        event_responses = []
        for event in feed["events"]:
            event_responses.append(ActivityEventResponse(
                id=str(event.id),
                organization_id=str(event.organization_id),
                event_type=event.event_type,
                actor_id=event.actor_id,
                resource_type=event.resource_type,
                resource_id=str(event.resource_id) if event.resource_id else None,
                metadata=event.metadata or {},
                created_at=event.created_at,
                display_text=service._format_event_display(event)
            ))
        
        return UnifiedFeedResponse(
            events=event_responses,
            total=feed["total"],
            has_more=feed["has_more"],
            filters_applied=feed["filters_applied"],
            page=feed["page"]
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get unified feed: {str(e)}"
        )


@router.get("/search", response_model=List[ActivityEventResponse])
async def search_activities(
    organization_id: UUID,
    search_term: str = Query(..., min_length=1),
    search_fields: Optional[List[str]] = Query(
        None,
        description="Fields to search: metadata, event_type, resource_type"
    ),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db)
):
    """
    Search activities by term.
    
    Searches in:
    - Event metadata
    - Event types
    - Resource types
    
    Returns matching events ordered by recency.
    """
    service = ActivityService(db)
    
    try:
        events = await service.search_activities(
            organization_id=organization_id,
            search_term=search_term,
            search_fields=search_fields or ["metadata", "event_type", "resource_type"],
            limit=limit
        )
        
        return [
            ActivityEventResponse(
                id=str(event.id),
                organization_id=str(event.organization_id),
                event_type=event.event_type,
                actor_id=event.actor_id,
                resource_type=event.resource_type,
                resource_id=str(event.resource_id) if event.resource_id else None,
                metadata=event.metadata or {},
                created_at=event.created_at,
                display_text=service._format_event_display(event)
            )
            for event in events
        ]
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}"
        )


@router.get("/timeline/{resource_type}/{resource_id}", response_model=List[TimelineEventResponse])
async def get_timeline_view(
    organization_id: UUID,
    resource_type: str,
    resource_id: UUID,
    include_related: bool = Query(
        True,
        description="Include related events (comments, mentions)"
    ),
    db: AsyncSession = Depends(get_db)
):
    """
    Get chronological timeline for a resource.
    
    Shows all events related to the resource in time order.
    Optionally includes related events like comments and mentions.
    
    Useful for document history, audit trails, etc.
    """
    service = ActivityService(db)
    
    try:
        timeline = await service.get_timeline_view(
            organization_id=organization_id,
            resource_type=resource_type,
            resource_id=resource_id,
            include_related=include_related
        )
        
        return [TimelineEventResponse(**event) for event in timeline]
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get timeline: {str(e)}"
        )


@router.get("/analytics", response_model=AnalyticsResponse)
async def get_activity_analytics(
    organization_id: UUID,
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    group_by: str = Query(
        "day",
        regex="^(day|week|month)$",
        description="Time series grouping"
    ),
    db: AsyncSession = Depends(get_db)
):
    """
    Get comprehensive activity analytics.
    
    Provides:
    - Total event counts
    - Event type breakdown
    - Top contributors
    - Time series data (daily/weekly/monthly)
    - Trends and averages
    
    Default period: Last 30 days.
    """
    service = ActivityService(db)
    
    try:
        analytics = await service.get_activity_analytics(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date,
            group_by=group_by
        )
        
        return AnalyticsResponse(
            period=analytics["period"],
            summary=AnalyticsSummary(**analytics["summary"]),
            event_types=analytics["event_types"],
            top_contributors=analytics["top_contributors"],
            time_series=analytics["time_series"]
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get analytics: {str(e)}"
        )


@router.get("/analytics/user/{user_id}", response_model=UserActivitySummary)
async def get_user_activity_summary(
    organization_id: UUID,
    user_id: str,
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    Get activity summary for a specific user.
    
    Shows:
    - Total events by user
    - Event type breakdown
    - Average activity per day
    - Recent events
    
    Useful for user engagement tracking.
    """
    service = ActivityService(db)
    
    try:
        summary = await service.get_user_activity_summary(
            organization_id=organization_id,
            user_id=user_id,
            days=days
        )
        
        return UserActivitySummary(**summary)
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get user summary: {str(e)}"
        )


@router.post("/export")
async def export_feed(
    organization_id: UUID,
    export_request: ExportRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Export activity feed data.
    
    Supports formats:
    - JSON: Complete structured export
    - CSV: Spreadsheet-compatible format
    
    Applies same filters as unified feed.
    Returns file download with appropriate content type.
    """
    service = ActivityService(db)
    
    try:
        filter_dict = (
            export_request.filters.model_dump(exclude_none=True)
            if export_request.filters
            else {}
        )
        
        if export_request.format == "csv":
            csv_data = await service.export_feed_csv(
                organization_id=organization_id,
                filters=filter_dict,
                limit=export_request.limit
            )
            
            return Response(
                content=csv_data,
                media_type="text/csv",
                headers={
                    "Content-Disposition": f"attachment; filename=activity_feed_{organization_id}.csv"
                }
            )
        
        elif export_request.format == "json":
            json_data = await service.export_feed_json(
                organization_id=organization_id,
                filters=filter_dict,
                limit=export_request.limit
            )
            
            return Response(
                content=json_data,
                media_type="application/json",
                headers={
                    "Content-Disposition": f"attachment; filename=activity_feed_{organization_id}.json"
                }
            )
        
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported export format: {export_request.format}"
            )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Export failed: {str(e)}"
        )


@router.post("/export/analytics")
async def export_analytics_report(
    organization_id: UUID,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Export comprehensive analytics report.
    
    Generates detailed JSON report including:
    - All analytics metrics
    - Category breakdowns
    - Time series data
    - Top contributors
    
    Returns JSON file download.
    """
    service = ActivityService(db)
    
    try:
        report = await service.export_analytics_report(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date
        )
        
        import json
        json_data = json.dumps(report, indent=2)
        
        return Response(
            content=json_data,
            media_type="application/json",
            headers={
                "Content-Disposition": f"attachment; filename=analytics_report_{organization_id}.json"
            }
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to export analytics report: {str(e)}"
        )
