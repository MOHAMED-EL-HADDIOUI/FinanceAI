"""
Dashboard Service

Manages custom dashboard configurations, widgets, and layouts.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from uuid import UUID

from sqlalchemy import and_, or_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.dashboard import DashboardConfig, DashboardWidget, AnalyticsCache


class DashboardService:
    """Service for dashboard operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ==================== Dashboard CRUD ====================
    
    async def create_dashboard(
        self,
        organization_id: UUID,
        user_id: str,
        name: str,
        description: Optional[str] = None,
        layout: Optional[Dict[str, Any]] = None,
        is_default: bool = False,
        is_shared: bool = False
    ) -> DashboardConfig:
        """
        Create a new dashboard configuration.
        
        Args:
            organization_id: Organization ID
            user_id: Owner user ID
            name: Dashboard name
            description: Dashboard description
            layout: Grid layout configuration
            is_default: Set as default dashboard
            is_shared: Share with team
        
        Returns:
            Created DashboardConfig
        """
        # If setting as default, unset other defaults
        if is_default:
            await self._unset_default_dashboards(organization_id, user_id)
        
        dashboard = DashboardConfig(
            organization_id=organization_id,
            user_id=user_id,
            name=name,
            description=description,
            layout=layout or {},
            is_default=is_default,
            is_shared=is_shared
        )
        
        self.db.add(dashboard)
        await self.db.commit()
        await self.db.refresh(dashboard)
        
        return dashboard
    
    async def get_dashboard(
        self,
        dashboard_id: UUID,
        load_widgets: bool = True
    ) -> Optional[DashboardConfig]:
        """Get dashboard by ID with optional widget loading."""
        query = select(DashboardConfig).where(DashboardConfig.id == dashboard_id)
        result = await self.db.execute(query)
        dashboard = result.scalar_one_or_none()
        
        if dashboard and load_widgets:
            # Explicitly load widgets
            await self.db.refresh(dashboard, ['widgets'])
        
        return dashboard
    
    async def list_dashboards(
        self,
        organization_id: UUID,
        user_id: Optional[str] = None,
        include_shared: bool = True
    ) -> List[DashboardConfig]:
        """
        List dashboards for organization/user.
        
        Args:
            organization_id: Organization to filter by
            user_id: User to filter by (optional)
            include_shared: Include shared dashboards
        
        Returns:
            List of dashboards
        """
        conditions = [DashboardConfig.organization_id == organization_id]
        
        if user_id:
            if include_shared:
                # User's own dashboards OR shared dashboards
                conditions.append(
                    or_(
                        DashboardConfig.user_id == user_id,
                        DashboardConfig.is_shared == True
                    )
                )
            else:
                # Only user's own dashboards
                conditions.append(DashboardConfig.user_id == user_id)
        elif include_shared:
            # All dashboards including shared
            conditions.append(DashboardConfig.is_shared == True)
        
        query = select(DashboardConfig).where(and_(*conditions)).order_by(
            desc(DashboardConfig.is_default),
            desc(DashboardConfig.created_at)
        )
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_default_dashboard(
        self,
        organization_id: UUID,
        user_id: str
    ) -> Optional[DashboardConfig]:
        """Get user's default dashboard."""
        query = select(DashboardConfig).where(
            and_(
                DashboardConfig.organization_id == organization_id,
                DashboardConfig.user_id == user_id,
                DashboardConfig.is_default == True
            )
        )
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def update_dashboard(
        self,
        dashboard_id: UUID,
        name: Optional[str] = None,
        description: Optional[str] = None,
        layout: Optional[Dict[str, Any]] = None,
        is_default: Optional[bool] = None,
        is_shared: Optional[bool] = None
    ) -> Optional[DashboardConfig]:
        """Update dashboard configuration."""
        dashboard = await self.get_dashboard(dashboard_id, load_widgets=False)
        
        if not dashboard:
            return None
        
        if name is not None:
            dashboard.name = name
        
        if description is not None:
            dashboard.description = description
        
        if layout is not None:
            dashboard.layout = layout
        
        if is_default is not None:
            if is_default:
                await self._unset_default_dashboards(
                    dashboard.organization_id,
                    dashboard.user_id
                )
            dashboard.is_default = is_default
        
        if is_shared is not None:
            dashboard.is_shared = is_shared
        
        dashboard.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(dashboard)
        
        return dashboard
    
    async def delete_dashboard(self, dashboard_id: UUID) -> bool:
        """Delete a dashboard (cascades to widgets)."""
        dashboard = await self.get_dashboard(dashboard_id, load_widgets=False)
        
        if not dashboard:
            return False
        
        await self.db.delete(dashboard)
        await self.db.commit()
        
        return True
    
    async def _unset_default_dashboards(
        self,
        organization_id: UUID,
        user_id: str
    ) -> None:
        """Unset all default flags for user's dashboards."""
        query = select(DashboardConfig).where(
            and_(
                DashboardConfig.organization_id == organization_id,
                DashboardConfig.user_id == user_id,
                DashboardConfig.is_default == True
            )
        )
        
        result = await self.db.execute(query)
        dashboards = result.scalars().all()
        
        for dashboard in dashboards:
            dashboard.is_default = False
        
        await self.db.commit()
    
    # ==================== Widget Management ====================
    
    async def add_widget(
        self,
        dashboard_id: UUID,
        widget_type: str,
        config: Dict[str, Any],
        position_x: int,
        position_y: int,
        width: int,
        height: int
    ) -> DashboardWidget:
        """Add a widget to a dashboard."""
        widget = DashboardWidget.create_widget(
            dashboard_id=dashboard_id,
            widget_type=widget_type,
            config=config,
            position_x=position_x,
            position_y=position_y,
            width=width,
            height=height
        )
        
        self.db.add(widget)
        await self.db.commit()
        await self.db.refresh(widget)
        
        return widget
    
    async def get_widget(self, widget_id: UUID) -> Optional[DashboardWidget]:
        """Get widget by ID."""
        query = select(DashboardWidget).where(DashboardWidget.id == widget_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def list_widgets(self, dashboard_id: UUID) -> List[DashboardWidget]:
        """List all widgets for a dashboard."""
        query = select(DashboardWidget).where(
            DashboardWidget.dashboard_id == dashboard_id
        ).order_by(
            DashboardWidget.position_y,
            DashboardWidget.position_x
        )
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def update_widget(
        self,
        widget_id: UUID,
        widget_type: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None,
        position_x: Optional[int] = None,
        position_y: Optional[int] = None,
        width: Optional[int] = None,
        height: Optional[int] = None
    ) -> Optional[DashboardWidget]:
        """Update widget configuration."""
        widget = await self.get_widget(widget_id)
        
        if not widget:
            return None
        
        if widget_type is not None:
            widget.widget_type = widget_type
        
        if config is not None:
            widget.config = config
        
        if position_x is not None:
            widget.position_x = position_x
        
        if position_y is not None:
            widget.position_y = position_y
        
        if width is not None:
            widget.width = width
        
        if height is not None:
            widget.height = height
        
        await self.db.commit()
        await self.db.refresh(widget)
        
        return widget
    
    async def delete_widget(self, widget_id: UUID) -> bool:
        """Delete a widget."""
        widget = await self.get_widget(widget_id)
        
        if not widget:
            return False
        
        await self.db.delete(widget)
        await self.db.commit()
        
        return True
    
    async def bulk_update_widget_positions(
        self,
        widget_updates: List[Dict[str, Any]]
    ) -> bool:
        """
        Bulk update widget positions for drag-and-drop.
        
        Args:
            widget_updates: List of {id, position_x, position_y, width, height}
        
        Returns:
            Success boolean
        """
        try:
            for update in widget_updates:
                widget_id = UUID(update['id'])
                widget = await self.get_widget(widget_id)
                
                if widget:
                    if 'position_x' in update:
                        widget.position_x = update['position_x']
                    if 'position_y' in update:
                        widget.position_y = update['position_y']
                    if 'width' in update:
                        widget.width = update['width']
                    if 'height' in update:
                        widget.height = update['height']
            
            await self.db.commit()
            return True
        
        except Exception:
            await self.db.rollback()
            return False
    
    # ==================== Analytics Cache ====================
    
    async def set_cache(
        self,
        organization_id: UUID,
        cache_key: str,
        cache_type: str,
        data: Dict[str, Any],
        ttl_minutes: int = 15
    ) -> AnalyticsCache:
        """Set analytics cache entry with TTL."""
        # Check if cache entry exists
        existing_query = select(AnalyticsCache).where(
            and_(
                AnalyticsCache.organization_id == organization_id,
                AnalyticsCache.cache_key == cache_key
            )
        )
        
        result = await self.db.execute(existing_query)
        cache_entry = result.scalar_one_or_none()
        
        if cache_entry:
            # Update existing
            cache_entry.data = data
            cache_entry.expires_at = datetime.utcnow() + timedelta(minutes=ttl_minutes)
            cache_entry.created_at = datetime.utcnow()
        else:
            # Create new
            cache_entry = AnalyticsCache.create_cache(
                organization_id=organization_id,
                cache_key=cache_key,
                cache_type=cache_type,
                data=data,
                ttl_minutes=ttl_minutes
            )
            self.db.add(cache_entry)
        
        await self.db.commit()
        await self.db.refresh(cache_entry)
        
        return cache_entry
    
    async def get_cache(
        self,
        organization_id: UUID,
        cache_key: str
    ) -> Optional[Dict[str, Any]]:
        """Get cached analytics data if not expired."""
        query = select(AnalyticsCache).where(
            and_(
                AnalyticsCache.organization_id == organization_id,
                AnalyticsCache.cache_key == cache_key
            )
        )
        
        result = await self.db.execute(query)
        cache_entry = result.scalar_one_or_none()
        
        if not cache_entry:
            return None
        
        if cache_entry.is_expired():
            # Delete expired entry
            await self.db.delete(cache_entry)
            await self.db.commit()
            return None
        
        return cache_entry.data
    
    async def invalidate_cache(
        self,
        organization_id: UUID,
        cache_key: Optional[str] = None,
        cache_type: Optional[str] = None
    ) -> int:
        """
        Invalidate cache entries.
        
        Args:
            organization_id: Organization to invalidate for
            cache_key: Specific key to invalidate (optional)
            cache_type: Type of cache to invalidate (optional)
        
        Returns:
            Number of entries invalidated
        """
        conditions = [AnalyticsCache.organization_id == organization_id]
        
        if cache_key:
            conditions.append(AnalyticsCache.cache_key == cache_key)
        
        if cache_type:
            conditions.append(AnalyticsCache.cache_type == cache_type)
        
        query = select(AnalyticsCache).where(and_(*conditions))
        result = await self.db.execute(query)
        entries = result.scalars().all()
        
        count = len(entries)
        
        for entry in entries:
            await self.db.delete(entry)
        
        await self.db.commit()
        
        return count
    
    async def cleanup_expired_cache(self) -> int:
        """Remove all expired cache entries. Returns count removed."""
        query = select(AnalyticsCache).where(
            AnalyticsCache.expires_at < datetime.utcnow()
        )
        
        result = await self.db.execute(query)
        expired = result.scalars().all()
        
        count = len(expired)
        
        for entry in expired:
            await self.db.delete(entry)
        
        await self.db.commit()
        
        return count
    
    # ==================== Dashboard Templates ====================
    
    async def create_default_dashboard(
        self,
        organization_id: UUID,
        user_id: str
    ) -> DashboardConfig:
        """
        Create a default dashboard with common widgets.
        
        Useful for onboarding new users.
        """
        dashboard = await self.create_dashboard(
            organization_id=organization_id,
            user_id=user_id,
            name="My Dashboard",
            description="Default analytics dashboard",
            layout={
                "cols": 12,
                "rowHeight": 60,
                "breakpoints": {"lg": 1200, "md": 996, "sm": 768, "xs": 480}
            },
            is_default=True,
            is_shared=False
        )
        
        # Add default widgets
        widgets_config = [
            {
                "type": "metric",
                "config": {"metric": "total_events", "title": "Total Events"},
                "x": 0, "y": 0, "w": 3, "h": 2
            },
            {
                "type": "metric",
                "config": {"metric": "active_users", "title": "Active Users"},
                "x": 3, "y": 0, "w": 3, "h": 2
            },
            {
                "type": "metric",
                "config": {"metric": "engagement_score", "title": "Engagement"},
                "x": 6, "y": 0, "w": 3, "h": 2
            },
            {
                "type": "metric",
                "config": {"metric": "avg_per_day", "title": "Avg/Day"},
                "x": 9, "y": 0, "w": 3, "h": 2
            },
            {
                "type": "chart",
                "config": {"chart_type": "line", "metric": "time_series", "title": "Activity Timeline"},
                "x": 0, "y": 2, "w": 8, "h": 4
            },
            {
                "type": "chart",
                "config": {"chart_type": "pie", "metric": "event_types", "title": "Event Types"},
                "x": 8, "y": 2, "w": 4, "h": 4
            },
            {
                "type": "table",
                "config": {"data_source": "top_contributors", "title": "Top Contributors"},
                "x": 0, "y": 6, "w": 6, "h": 3
            },
            {
                "type": "heatmap",
                "config": {"metric": "hourly_activity", "title": "Activity Heatmap"},
                "x": 6, "y": 6, "w": 6, "h": 3
            }
        ]
        
        for widget_config in widgets_config:
            await self.add_widget(
                dashboard_id=dashboard.id,
                widget_type=widget_config["type"],
                config=widget_config["config"],
                position_x=widget_config["x"],
                position_y=widget_config["y"],
                width=widget_config["w"],
                height=widget_config["h"]
            )
        
        await self.db.refresh(dashboard, ['widgets'])
        
        return dashboard
