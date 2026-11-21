"""Analytics database models."""
import datetime
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base


def now():
    return datetime.datetime.utcnow()


def uid():
    return str(uuid.uuid4())


class AnalyticsMetric(Base):
    """Time-series metrics for analytics."""
    
    __tablename__ = "analytics_metrics"
    
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    metric_name: Mapped[str] = mapped_column(String, nullable=False, index=True)
    metric_type: Mapped[str] = mapped_column(String, default="counter")  # counter, gauge, histogram
    value: Mapped[float] = mapped_column(Float, default=0.0)
    dimensions: Mapped[str] = mapped_column(Text, default="{}")  # JSON: {category, language, user_role}
    timestamp: Mapped[datetime.datetime] = mapped_column(DateTime, default=now, index=True)


class AnalyticsDashboard(Base):
    """User custom dashboards."""
    
    __tablename__ = "analytics_dashboards"
    
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    layout: Mapped[str] = mapped_column(Text, default="[]")  # JSON: widget positions
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    role: Mapped[str] = mapped_column(String, default="")  # Role-specific dashboards
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=now, onupdate=now)


class AnalyticsWidget(Base):
    """Dashboard widgets."""
    
    __tablename__ = "analytics_widgets"
    
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    dashboard_id: Mapped[str] = mapped_column(ForeignKey("analytics_dashboards.id"), nullable=False)
    widget_type: Mapped[str] = mapped_column(String, nullable=False)  # chart, table, kpi, trend
    config: Mapped[str] = mapped_column(Text, nullable=False)  # JSON: chart config
    position: Mapped[str] = mapped_column(Text, default="{}")  # JSON: x, y, w, h
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=now)


class DocumentAnalytics(Base):
    """Per-document usage analytics."""
    
    __tablename__ = "document_analytics"
    
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), nullable=False, unique=True)
    view_count: Mapped[int] = mapped_column(Integer, default=0)
    query_count: Mapped[int] = mapped_column(Integer, default=0)
    citation_count: Mapped[int] = mapped_column(Integer, default=0)
    avg_relevance: Mapped[float] = mapped_column(Float, default=0.0)
    last_accessed: Mapped[datetime.datetime] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=now, onupdate=now)


class ExportHistory(Base):
    """Track all exports (PDF, Excel, etc.)."""
    
    __tablename__ = "export_history"
    
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    export_type: Mapped[str] = mapped_column(String, nullable=False)  # pdf, excel, csv
    resource_type: Mapped[str] = mapped_column(String, default="")  # conversation, report, dashboard
    resource_id: Mapped[str] = mapped_column(String, default="")
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String, default="success")  # success, failed
    error_message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=now, index=True)
