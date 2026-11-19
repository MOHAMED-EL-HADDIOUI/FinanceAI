"""
Activity API router for activity feed and event tracking.

Endpoints:
- GET /api/v1/activity - Get activity feed
- GET /api/v1/activity/document/{id} - Get document activity
- GET /api/v1/activity/user/{id} - Get user activity
- GET /api/v1/activity/stats - Get activity statistics
"""

from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.activity_service import ActivityService
from app.services.team_service import TeamService

router = APIRouter(prefix="/api/v1/activity", tags=["activity"])


# ==================== Response Models ====================

class ActivityEventResponse(BaseModel):
    """Response model for activity event."""
    id: str
    organization_id: str
    event_type: str
    event_category: str
    event_action: str
    actor: dict
    resource_type: Optional[str]
    resource_id: Optional[str]
    metadata: dict
    created_at: str


class ActivityStatsResponse(BaseModel):
    """Response model for activity statistics."""
    total: int
    by_category: dict
    top_contributors: Optional[List[dict]] = None


# ==================== Dependency: Get Current User ====================

async def get_current_user_id() -> str:
    """
    Get current authenticated user ID.
    
    TODO: Replace with actual authentication logic.
    """
    return "user_123"  # Placeholder


# ==================== Activity Endpoints ====================

@router.get("", response_model=List[ActivityEventResponse])
async def get_activity_feed(
    organization_id: str,
    event_type: Optional[str] = None,
    actor_id: Optional[str] = None,
    resource_type: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Get activity feed for an organization.
    
    Query params:
    - organization_id: Organization ID (required)
    - event_type: Filter by event type (optional)
    - actor_id: Filter by actor (optional)
    - resource_type: Filter by resource type (optional)
    - limit: Maximum events to return (1-100, default 50)
    - offset: Number of events to skip (default 0)
    
    Returns paginated list of activity events.
    """
    org_id = UUID(organization_id)
    
    # Verify user is member of organization
    team_service = TeamService(db)
    has_access = await team_service.check_user_permission(org_id, current_user_id)
    
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this organization"
        )
    
    # Get activity feed
    activity_service = ActivityService(db)
    events = await activity_service.get_activity_feed(
        organization_id=org_id,
        event_type=event_type,
        actor_id=actor_id,
        resource_type=resource_type,
        limit=limit,
        offset=offset
    )
    
    # Convert to response models
    response = []
    for event in events:
        data = event.to_dict(include_actor=True)
        response.append(ActivityEventResponse(**data))
    
    return response


@router.get("/document/{document_id}", response_model=List[ActivityEventResponse])
async def get_document_activity(
    document_id: UUID,
    organization_id: str,
    limit: int = Query(50, ge=1, le=100),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Get activity for a specific document.
    
    Args:
        document_id: Document ID
        organization_id: Organization ID
        limit: Maximum events to return
    
    Returns activity events for the document.
    """
    org_id = UUID(organization_id)
    
    # Verify user has access
    team_service = TeamService(db)
    has_access = await team_service.check_user_permission(org_id, current_user_id)
    
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this organization"
        )
    
    # Get document activity
    activity_service = ActivityService(db)
    events = await activity_service.get_document_activity(
        organization_id=org_id,
        document_id=document_id,
        limit=limit
    )
    
    response = []
    for event in events:
        data = event.to_dict(include_actor=True)
        response.append(ActivityEventResponse(**data))
    
    return response


@router.get("/user/{user_id}", response_model=List[ActivityEventResponse])
async def get_user_activity(
    user_id: str,
    organization_id: str,
    limit: int = Query(50, ge=1, le=100),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Get activity by a specific user.
    
    Args:
        user_id: User ID to get activity for
        organization_id: Organization ID
        limit: Maximum events to return
    
    Returns activity events by the user.
    """
    org_id = UUID(organization_id)
    
    # Verify user has access
    team_service = TeamService(db)
    has_access = await team_service.check_user_permission(org_id, current_user_id)
    
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this organization"
        )
    
    # Get user activity
    activity_service = ActivityService(db)
    events = await activity_service.get_user_activity(
        organization_id=org_id,
        user_id=user_id,
        limit=limit
    )
    
    response = []
    for event in events:
        data = event.to_dict(include_actor=True)
        response.append(ActivityEventResponse(**data))
    
    return response


@router.get("/recent", response_model=List[ActivityEventResponse])
async def get_recent_activity(
    organization_id: str,
    limit: int = Query(20, ge=1, le=50),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Get most recent activity for an organization.
    
    Args:
        organization_id: Organization ID
        limit: Maximum events to return (1-50, default 20)
    
    Returns most recent activity events.
    """
    org_id = UUID(organization_id)
    
    # Verify user has access
    team_service = TeamService(db)
    has_access = await team_service.check_user_permission(org_id, current_user_id)
    
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this organization"
        )
    
    # Get recent activity
    activity_service = ActivityService(db)
    events = await activity_service.get_recent_activity(
        organization_id=org_id,
        limit=limit
    )
    
    response = []
    for event in events:
        data = event.to_dict(include_actor=True)
        response.append(ActivityEventResponse(**data))
    
    return response


@router.get("/stats", response_model=ActivityStatsResponse)
async def get_activity_stats(
    organization_id: str,
    days: int = Query(7, ge=1, le=90),
    include_contributors: bool = Query(True),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Get activity statistics for an organization.
    
    Args:
        organization_id: Organization ID
        days: Number of days to analyze (1-90, default 7)
        include_contributors: Include top contributors (default True)
    
    Returns:
        - total: Total event count
        - by_category: Event counts by category
        - top_contributors: Top 10 most active users (if enabled)
    """
    org_id = UUID(organization_id)
    
    # Verify user has access
    team_service = TeamService(db)
    has_access = await team_service.check_user_permission(org_id, current_user_id)
    
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this organization"
        )
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Get stats
    activity_service = ActivityService(db)
    stats = await activity_service.get_event_stats(
        organization_id=org_id,
        start_date=start_date,
        end_date=end_date
    )
    
    # Get top contributors if requested
    top_contributors = None
    if include_contributors:
        top_contributors = await activity_service.get_top_contributors(
            organization_id=org_id,
            limit=10,
            start_date=start_date,
            end_date=end_date
        )
    
    return ActivityStatsResponse(
        total=stats["total"],
        by_category=stats["by_category"],
        top_contributors=top_contributors
    )


@router.delete("/cleanup")
async def cleanup_old_events(
    organization_id: str,
    days_to_keep: int = Query(90, ge=30, le=365),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete old activity events (admin only).
    
    Args:
        organization_id: Organization ID
        days_to_keep: Days of history to keep (30-365, default 90)
    
    Returns:
        Number of events deleted
    """
    org_id = UUID(organization_id)
    
    # Verify user is admin
    team_service = TeamService(db)
    from app.models.team import Membership
    has_permission = await team_service.check_user_permission(
        org_id, current_user_id, required_role=Membership.ROLE_ADMIN
    )
    
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin permission required"
        )
    
    # Delete old events
    activity_service = ActivityService(db)
    deleted_count = await activity_service.delete_old_events(
        organization_id=org_id,
        days_to_keep=days_to_keep
    )
    
    return {
        "deleted": deleted_count,
        "days_kept": days_to_keep,
        "message": f"Deleted {deleted_count} events older than {days_to_keep} days"
    }
