"""Analytics API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.analytics.service import AnalyticsService
from app.core.database import get_db
from app.core.dependencies import current_user, require_role

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview")
async def get_overview(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    user=Depends(require_role(["ADMIN", "DOCUMENT_MANAGER"]))
):
    """Get comprehensive analytics overview."""
    service = AnalyticsService(db)
    return service.get_overview(days)


@router.get("/documents/stats")
async def get_document_stats(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    user=Depends(require_role(["ADMIN", "DOCUMENT_MANAGER"]))
):
    """Get document statistics."""
    service = AnalyticsService(db)
    return service.get_document_stats(days)


@router.get("/documents/trends")
async def get_document_trends(
    days: int = Query(90, ge=1, le=365),
    db: Session = Depends(get_db),
    user=Depends(require_role(["ADMIN", "DOCUMENT_MANAGER"]))
):
    """Get document upload trends over time."""
    service = AnalyticsService(db)
    return {
        "trends": service.get_document_trends(days),
        "period_days": days
    }


@router.get("/queries/stats")
async def get_query_stats(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    user=Depends(require_role(["ADMIN", "DOCUMENT_MANAGER"]))
):
    """Get query analytics."""
    service = AnalyticsService(db)
    return service.get_query_analytics(days)


@router.get("/queries/trends")
async def get_query_trends(
    days: int = Query(90, ge=1, le=365),
    db: Session = Depends(get_db),
    user=Depends(require_role(["ADMIN", "DOCUMENT_MANAGER"]))
):
    """Get query trends over time."""
    service = AnalyticsService(db)
    return {
        "trends": service.get_query_trends(days),
        "period_days": days
    }


@router.get("/queries/confidence")
async def get_confidence_distribution(
    db: Session = Depends(get_db),
    user=Depends(require_role(["ADMIN", "DOCUMENT_MANAGER"]))
):
    """Get confidence score distribution."""
    service = AnalyticsService(db)
    return service.get_confidence_distribution()


@router.get("/users/stats")
async def get_user_stats(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    user=Depends(require_role(["ADMIN"]))
):
    """Get user activity statistics (admin only)."""
    service = AnalyticsService(db)
    return service.get_user_analytics(days)


@router.get("/trending")
async def get_trending_topics(
    days: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db),
    user=Depends(require_role(["ADMIN", "DOCUMENT_MANAGER"]))
):
    """Get trending topics from recent queries."""
    service = AnalyticsService(db)
    return {
        "trending": service.get_trending_topics(days),
        "period_days": days
    }


@router.get("/documents/popular")
async def get_popular_documents(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    user=Depends(require_role(["ADMIN", "DOCUMENT_MANAGER"]))
):
    """Get most frequently cited documents."""
    service = AnalyticsService(db)
    return {
        "popular_documents": service.get_popular_documents(limit)
    }


@router.get("/budget/variance")
async def get_budget_variance(
    category: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(require_role(["ADMIN"]))
):
    """
    Get budget variance analysis.
    
    Note: This is a placeholder for structured data extraction feature.
    """
    service = AnalyticsService(db)
    return service.get_budget_variance_analysis(category)


@router.post("/export/report")
async def export_analytics_report(
    format: str = Query("pdf", regex="^(pdf|excel)$"),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    user=Depends(require_role(["ADMIN", "DOCUMENT_MANAGER"]))
):
    """Export analytics report as PDF or Excel."""
    service = AnalyticsService(db)
    
    try:
        report_bytes = service.export_analytics_report(
            report_type="overview",
            days=days,
            format=format
        )
    except ImportError as e:
        raise HTTPException(500, f"Export generation not available: {str(e)}")
    except Exception as e:
        raise HTTPException(500, f"Export failed: {str(e)}")
    
    if format == "pdf":
        media_type = "application/pdf"
        extension = "pdf"
    else:
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        extension = "xlsx"
    
    return Response(
        content=report_bytes,
        media_type=media_type,
        headers={
            "Content-Disposition": f"attachment; filename=analytics-report-{days}d.{extension}"
        }
    )
