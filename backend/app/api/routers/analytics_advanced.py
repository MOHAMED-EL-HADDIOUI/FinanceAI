"""
Advanced Analytics API routes.

Provides engagement scoring, predictive analytics, dashboards, and insights.
"""

from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.analytics_service import AnalyticsService
from app.services.dashboard_service import DashboardService


router = APIRouter(prefix="/analytics/advanced", tags=["analytics-advanced"])


# ==================== Request/Response Models ====================

class EngagementScoreResponse(BaseModel):
    """User engagement score response."""
    user_id: str
    period_days: int
    total_score: float
    level: str
    components: Dict[str, Any]
    activity_summary: Dict[str, Any]


class DocumentPopularityResponse(BaseModel):
    """Document popularity response."""
    document_id: str
    period_days: int
    popularity_score: float
    level: str
    metrics: Dict[str, int]
    scores: Dict[str, float]


class TeamEngagementResponse(BaseModel):
    """Team engagement summary."""
    organization_id: str
    period_days: int
    active_users: int
    total_activities: int
    avg_engagement_per_user_per_day: float
    team_health: str


class ForecastPoint(BaseModel):
    """Single forecast data point."""
    date: str
    predicted_count: float
    lower_bound: float
    upper_bound: float
    confidence: int


class ForecastResponse(BaseModel):
    """Activity forecast response."""
    organization_id: str
    forecast_period_days: int
    historical_period_days: int
    trend: str
    slope: float
    current_avg: float
    forecasts: List[ForecastPoint]


class AnomalyResponse(BaseModel):
    """Anomaly detection response."""
    date: str
    count: int
    expected_range: Dict[str, float]
    z_score: float
    deviation_percent: float
    type: str
    severity: str


class ActivityPatternResponse(BaseModel):
    """Activity pattern analysis."""
    organization_id: str
    period_days: int
    peak_hours: Dict[str, Any]
    hourly_distribution: List[Dict[str, Any]]
    day_of_week_distribution: List[Dict[str, Any]]
    busiest_day: Optional[str]


class CollaborationRecommendation(BaseModel):
    """Collaboration recommendation."""
    user_id: str
    shared_documents: int
    reason: str
    confidence: float


class DashboardCreateRequest(BaseModel):
    """Dashboard creation request."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    layout: Optional[Dict[str, Any]] = None
    is_default: bool = False
    is_shared: bool = False


class DashboardUpdateRequest(BaseModel):
    """Dashboard update request."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    layout: Optional[Dict[str, Any]] = None
    is_default: Optional[bool] = None
    is_shared: Optional[bool] = None


class WidgetCreateRequest(BaseModel):
    """Widget creation request."""
    widget_type: str = Field(..., max_length=50)
    config: Dict[str, Any]
    position_x: int = Field(..., ge=0)
    position_y: int = Field(..., ge=0)
    width: int = Field(..., ge=1, le=12)
    height: int = Field(..., ge=1, le=10)


class WidgetUpdateRequest(BaseModel):
    """Widget update request."""
    widget_type: Optional[str] = Field(None, max_length=50)
    config: Optional[Dict[str, Any]] = None
    position_x: Optional[int] = Field(None, ge=0)
    position_y: Optional[int] = Field(None, ge=0)
    width: Optional[int] = Field(None, ge=1, le=12)
    height: Optional[int] = Field(None, ge=1, le=10)


class BulkWidgetUpdate(BaseModel):
    """Bulk widget position update."""
    widget_updates: List[Dict[str, Any]]


# ==================== Engagement Endpoints ====================

@router.get("/engagement/user/{user_id}", response_model=EngagementScoreResponse)
async def get_user_engagement(
    organization_id: UUID,
    user_id: str,
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    Get engagement score for a user.
    
    Calculates comprehensive engagement score (0-100) based on:
    - Documents created and viewed
    - Comments posted
    - Mentions given/received
    - Reactions given
    - Collaboration frequency
    
    Returns detailed breakdown of score components.
    """
    service = AnalyticsService(db)
    
    try:
        score = await service.calculate_user_engagement_score(
            organization_id=organization_id,
            user_id=user_id,
            days=days
        )
        
        return EngagementScoreResponse(**score)
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to calculate engagement score: {str(e)}"
        )


@router.get("/engagement/document/{document_id}", response_model=DocumentPopularityResponse)
async def get_document_popularity(
    organization_id: UUID,
    document_id: UUID,
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    Get popularity score for a document.
    
    Calculates popularity (0-100) based on:
    - Total views and unique viewers
    - Comments and mentions
    - Reactions on comments
    
    Returns detailed metrics and popularity level.
    """
    service = AnalyticsService(db)
    
    try:
        popularity = await service.calculate_document_popularity(
            organization_id=organization_id,
            document_id=document_id,
            days=days
        )
        
        return DocumentPopularityResponse(**popularity)
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to calculate document popularity: {str(e)}"
        )


@router.get("/engagement/team", response_model=TeamEngagementResponse)
async def get_team_engagement(
    organization_id: UUID,
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    Get team-wide engagement summary.
    
    Returns aggregated engagement metrics for entire organization
    including active users, total activities, and team health indicator.
    """
    service = AnalyticsService(db)
    
    try:
        summary = await service.get_team_engagement_summary(
            organization_id=organization_id,
            days=days
        )
        
        return TeamEngagementResponse(**summary)
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get team engagement: {str(e)}"
        )


# ==================== Predictive Analytics ====================

@router.get("/predictions/forecast", response_model=ForecastResponse)
async def get_activity_forecast(
    organization_id: UUID,
    forecast_days: int = Query(7, ge=1, le=30),
    db: AsyncSession = Depends(get_db)
):
    """
    Forecast activity trend.
    
    Uses historical data (last 30 days) to predict future activity
    with confidence intervals. Returns daily predictions with
    trend direction (increasing/decreasing/stable).
    """
    service = AnalyticsService(db)
    
    try:
        forecast = await service.forecast_activity_trend(
            organization_id=organization_id,
            forecast_days=forecast_days
        )
        
        if "error" in forecast:
            raise HTTPException(status_code=400, detail=forecast["error"])
        
        return ForecastResponse(**forecast)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate forecast: {str(e)}"
        )


@router.get("/predictions/anomalies", response_model=List[AnomalyResponse])
async def detect_anomalies(
    organization_id: UUID,
    days: int = Query(30, ge=7, le=365),
    threshold: float = Query(2.0, ge=1.0, le=5.0),
    db: AsyncSession = Depends(get_db)
):
    """
    Detect activity anomalies.
    
    Identifies days with significantly unusual activity levels
    using statistical analysis (standard deviations from mean).
    
    Returns anomalies sorted by severity.
    """
    service = AnalyticsService(db)
    
    try:
        anomalies = await service.detect_anomalies(
            organization_id=organization_id,
            days=days,
            threshold_std_devs=threshold
        )
        
        return [AnomalyResponse(**anomaly) for anomaly in anomalies]
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to detect anomalies: {str(e)}"
        )


# ==================== Pattern Analysis ====================

@router.get("/patterns/activity", response_model=ActivityPatternResponse)
async def analyze_activity_patterns(
    organization_id: UUID,
    days: int = Query(30, ge=7, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    Analyze activity patterns.
    
    Returns insights about when team is most active:
    - Peak hours of the day
    - Hourly distribution
    - Day of week distribution
    - Busiest day identification
    
    Useful for understanding team work patterns.
    """
    service = AnalyticsService(db)
    
    try:
        patterns = await service.analyze_activity_patterns(
            organization_id=organization_id,
            days=days
        )
        
        return ActivityPatternResponse(**patterns)
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to analyze patterns: {str(e)}"
        )


@router.get("/recommendations/collaboration", response_model=List[CollaborationRecommendation])
async def get_collaboration_recommendations(
    organization_id: UUID,
    user_id: str,
    limit: int = Query(5, ge=1, le=20),
    db: AsyncSession = Depends(get_db)
):
    """
    Get collaboration recommendations.
    
    Suggests users to collaborate with based on shared interests
    and activity patterns. Uses document overlap to find potential
    collaborators.
    """
    service = AnalyticsService(db)
    
    try:
        recommendations = await service.get_collaboration_recommendations(
            organization_id=organization_id,
            user_id=user_id,
            limit=limit
        )
        
        return [CollaborationRecommendation(**rec) for rec in recommendations]
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get recommendations: {str(e)}"
        )


# ==================== Dashboard Endpoints ====================

@router.post("/dashboards")
async def create_dashboard(
    organization_id: UUID,
    user_id: str,
    request: DashboardCreateRequest,
    db: AsyncSession = Depends(get_db)
):
    """Create a new dashboard configuration."""
    service = DashboardService(db)
    
    try:
        dashboard = await service.create_dashboard(
            organization_id=organization_id,
            user_id=user_id,
            name=request.name,
            description=request.description,
            layout=request.layout,
            is_default=request.is_default,
            is_shared=request.is_shared
        )
        
        return dashboard.to_dict()
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create dashboard: {str(e)}"
        )


@router.get("/dashboards")
async def list_dashboards(
    organization_id: UUID,
    user_id: Optional[str] = None,
    include_shared: bool = Query(True),
    db: AsyncSession = Depends(get_db)
):
    """List dashboards for organization/user."""
    service = DashboardService(db)
    
    try:
        dashboards = await service.list_dashboards(
            organization_id=organization_id,
            user_id=user_id,
            include_shared=include_shared
        )
        
        return [dashboard.to_dict() for dashboard in dashboards]
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list dashboards: {str(e)}"
        )


@router.get("/dashboards/{dashboard_id}")
async def get_dashboard(
    dashboard_id: UUID,
    load_widgets: bool = Query(True),
    db: AsyncSession = Depends(get_db)
):
    """Get dashboard by ID with optional widgets."""
    service = DashboardService(db)
    
    dashboard = await service.get_dashboard(dashboard_id, load_widgets=load_widgets)
    
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    result = dashboard.to_dict()
    
    if load_widgets and dashboard.widgets:
        result["widgets"] = [widget.to_dict() for widget in dashboard.widgets]
    
    return result


@router.put("/dashboards/{dashboard_id}")
async def update_dashboard(
    dashboard_id: UUID,
    request: DashboardUpdateRequest,
    db: AsyncSession = Depends(get_db)
):
    """Update dashboard configuration."""
    service = DashboardService(db)
    
    dashboard = await service.update_dashboard(
        dashboard_id=dashboard_id,
        name=request.name,
        description=request.description,
        layout=request.layout,
        is_default=request.is_default,
        is_shared=request.is_shared
    )
    
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    return dashboard.to_dict()


@router.delete("/dashboards/{dashboard_id}")
async def delete_dashboard(
    dashboard_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete a dashboard."""
    service = DashboardService(db)
    
    success = await service.delete_dashboard(dashboard_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    return {"message": "Dashboard deleted successfully"}


@router.get("/dashboards/default/get")
async def get_default_dashboard(
    organization_id: UUID,
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get user's default dashboard."""
    service = DashboardService(db)
    
    dashboard = await service.get_default_dashboard(organization_id, user_id)
    
    if not dashboard:
        raise HTTPException(status_code=404, detail="No default dashboard found")
    
    await db.refresh(dashboard, ['widgets'])
    result = dashboard.to_dict()
    result["widgets"] = [widget.to_dict() for widget in dashboard.widgets]
    
    return result


@router.post("/dashboards/default/create")
async def create_default_dashboard(
    organization_id: UUID,
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Create a default dashboard with standard widgets."""
    service = DashboardService(db)
    
    try:
        dashboard = await service.create_default_dashboard(
            organization_id=organization_id,
            user_id=user_id
        )
        
        result = dashboard.to_dict()
        result["widgets"] = [widget.to_dict() for widget in dashboard.widgets]
        
        return result
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create default dashboard: {str(e)}"
        )


# ==================== Widget Endpoints ====================

@router.post("/dashboards/{dashboard_id}/widgets")
async def add_widget(
    dashboard_id: UUID,
    request: WidgetCreateRequest,
    db: AsyncSession = Depends(get_db)
):
    """Add a widget to a dashboard."""
    service = DashboardService(db)
    
    try:
        widget = await service.add_widget(
            dashboard_id=dashboard_id,
            widget_type=request.widget_type,
            config=request.config,
            position_x=request.position_x,
            position_y=request.position_y,
            width=request.width,
            height=request.height
        )
        
        return widget.to_dict()
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to add widget: {str(e)}"
        )


@router.get("/dashboards/{dashboard_id}/widgets")
async def list_widgets(
    dashboard_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """List all widgets for a dashboard."""
    service = DashboardService(db)
    
    widgets = await service.list_widgets(dashboard_id)
    
    return [widget.to_dict() for widget in widgets]


@router.put("/widgets/{widget_id}")
async def update_widget(
    widget_id: UUID,
    request: WidgetUpdateRequest,
    db: AsyncSession = Depends(get_db)
):
    """Update widget configuration."""
    service = DashboardService(db)
    
    widget = await service.update_widget(
        widget_id=widget_id,
        widget_type=request.widget_type,
        config=request.config,
        position_x=request.position_x,
        position_y=request.position_y,
        width=request.width,
        height=request.height
    )
    
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")
    
    return widget.to_dict()


@router.delete("/widgets/{widget_id}")
async def delete_widget(
    widget_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete a widget."""
    service = DashboardService(db)
    
    success = await service.delete_widget(widget_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Widget not found")
    
    return {"message": "Widget deleted successfully"}


@router.post("/widgets/bulk-update")
async def bulk_update_widgets(
    request: BulkWidgetUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Bulk update widget positions for drag-and-drop."""
    service = DashboardService(db)
    
    success = await service.bulk_update_widget_positions(request.widget_updates)
    
    if not success:
        raise HTTPException(
            status_code=500,
            detail="Failed to update widget positions"
        )
    
    return {"message": "Widgets updated successfully"}
