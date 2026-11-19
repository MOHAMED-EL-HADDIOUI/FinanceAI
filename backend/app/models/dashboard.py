"""
Dashboard configuration models for custom analytics dashboards.
"""

from datetime import datetime
from typing import Any, Dict
from uuid import UUID, uuid4

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class DashboardConfig(Base):
    """
    Dashboard configuration model.
    
    Stores user-defined dashboard layouts with widget positions.
    """
    __tablename__ = "dashboard_configs"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("organizations.id"),
        nullable=False,
        index=True
    )
    user_id = Column(String(255), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    layout = Column(JSONB, nullable=False, default=dict)  # Grid layout config
    is_default = Column(Boolean, default=False)
    is_shared = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    widgets = relationship(
        "DashboardWidget",
        back_populates="dashboard",
        cascade="all, delete-orphan",
        lazy="select"
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert dashboard to dictionary."""
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "layout": self.layout,
            "is_default": self.is_default,
            "is_shared": self.is_shared,
            "widget_count": len(self.widgets) if self.widgets else 0,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


class DashboardWidget(Base):
    """
    Dashboard widget model.
    
    Represents individual widgets within a dashboard with configuration.
    """
    __tablename__ = "dashboard_widgets"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    dashboard_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("dashboard_configs.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    widget_type = Column(String(50), nullable=False)  # 'metric', 'chart', 'table', 'heatmap', etc.
    config = Column(JSONB, nullable=False, default=dict)  # Widget-specific configuration
    position_x = Column(Integer, nullable=False)  # Grid X position
    position_y = Column(Integer, nullable=False)  # Grid Y position
    width = Column(Integer, nullable=False)  # Grid width (columns)
    height = Column(Integer, nullable=False)  # Grid height (rows)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    dashboard = relationship("DashboardConfig", back_populates="widgets")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert widget to dictionary."""
        return {
            "id": str(self.id),
            "dashboard_id": str(self.dashboard_id),
            "widget_type": self.widget_type,
            "config": self.config,
            "position": {
                "x": self.position_x,
                "y": self.position_y
            },
            "size": {
                "width": self.width,
                "height": self.height
            },
            "created_at": self.created_at.isoformat()
        }
    
    @classmethod
    def create_widget(
        cls,
        dashboard_id: UUID,
        widget_type: str,
        config: Dict[str, Any],
        position_x: int,
        position_y: int,
        width: int,
        height: int
    ) -> "DashboardWidget":
        """Create a new widget."""
        return cls(
            dashboard_id=dashboard_id,
            widget_type=widget_type,
            config=config,
            position_x=position_x,
            position_y=position_y,
            width=width,
            height=height
        )


class AnalyticsCache(Base):
    """
    Analytics cache model.
    
    Caches expensive analytics calculations with TTL.
    """
    __tablename__ = "analytics_cache"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("organizations.id"),
        nullable=False,
        index=True
    )
    cache_key = Column(String(255), nullable=False)
    cache_type = Column(String(50), nullable=False)  # 'engagement', 'prediction', 'anomaly', etc.
    data = Column(JSONB, nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert cache entry to dictionary."""
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "cache_key": self.cache_key,
            "cache_type": self.cache_type,
            "data": self.data,
            "expires_at": self.expires_at.isoformat(),
            "created_at": self.created_at.isoformat()
        }
    
    @classmethod
    def create_cache(
        cls,
        organization_id: UUID,
        cache_key: str,
        cache_type: str,
        data: Dict[str, Any],
        ttl_minutes: int = 15
    ) -> "AnalyticsCache":
        """Create a new cache entry with TTL."""
        expires_at = datetime.utcnow() + timedelta(minutes=ttl_minutes)
        return cls(
            organization_id=organization_id,
            cache_key=cache_key,
            cache_type=cache_type,
            data=data,
            expires_at=expires_at
        )
    
    def is_expired(self) -> bool:
        """Check if cache entry is expired."""
        return datetime.utcnow() > self.expires_at


from datetime import timedelta
