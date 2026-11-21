"""
Activity service for tracking and broadcasting team events.

This service handles:
- Activity event creation
- Event filtering and pagination
- Real-time event broadcasting
- Activity feed queries
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import and_, desc, func, or_, String
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.permission import ActivityEvent


class ActivityService:
    """Service for activity event operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ==================== Event Creation ====================
    
    async def log_event(
        self,
        organization_id: UUID,
        event_type: str,
        actor_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[UUID] = None,
        metadata: Optional[dict] = None
    ) -> ActivityEvent:
        """
        Log an activity event.
        
        Args:
            organization_id: Organization where event occurred
            event_type: Type of event (e.g., "document.created")
            actor_id: User who performed the action (optional)
            resource_type: Type of resource affected (optional)
            resource_id: ID of resource affected (optional)
            metadata: Additional event context (optional)
        
        Returns:
            Created ActivityEvent
        """
        event = ActivityEvent.create_event(
            organization_id=organization_id,
            event_type=event_type,
            actor_id=actor_id,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata or {}
        )
        
        self.db.add(event)
        await self.db.commit()
        await self.db.refresh(event)
        
        # TODO: Broadcast event via WebSocket in Week 3-4
        # await self._broadcast_event(event)
        
        return event
    
    async def log_document_created(
        self,
        organization_id: UUID,
        actor_id: str,
        document_id: UUID,
        document_title: str
    ) -> ActivityEvent:
        """Log document creation event."""
        return await self.log_event(
            organization_id=organization_id,
            event_type=ActivityEvent.EVENT_DOCUMENT_CREATED,
            actor_id=actor_id,
            resource_type="document",
            resource_id=document_id,
            metadata={"title": document_title}
        )
    
    async def log_document_updated(
        self,
        organization_id: UUID,
        actor_id: str,
        document_id: UUID,
        document_title: str,
        changes: Optional[dict] = None
    ) -> ActivityEvent:
        """Log document update event."""
        return await self.log_event(
            organization_id=organization_id,
            event_type=ActivityEvent.EVENT_DOCUMENT_UPDATED,
            actor_id=actor_id,
            resource_type="document",
            resource_id=document_id,
            metadata={"title": document_title, "changes": changes or {}}
        )
    
    async def log_document_deleted(
        self,
        organization_id: UUID,
        actor_id: str,
        document_id: UUID,
        document_title: str
    ) -> ActivityEvent:
        """Log document deletion event."""
        return await self.log_event(
            organization_id=organization_id,
            event_type=ActivityEvent.EVENT_DOCUMENT_DELETED,
            actor_id=actor_id,
            resource_type="document",
            resource_id=document_id,
            metadata={"title": document_title}
        )
    
    async def log_comment_added(
        self,
        organization_id: UUID,
        actor_id: str,
        document_id: UUID,
        comment_id: UUID,
        comment_preview: str
    ) -> ActivityEvent:
        """Log comment added event."""
        return await self.log_event(
            organization_id=organization_id,
            event_type=ActivityEvent.EVENT_COMMENT_ADDED,
            actor_id=actor_id,
            resource_type="comment",
            resource_id=comment_id,
            metadata={
                "document_id": str(document_id),
                "preview": comment_preview[:100]
            }
        )
    
    async def log_user_joined(
        self,
        organization_id: UUID,
        user_id: str,
        user_email: str,
        role: str
    ) -> ActivityEvent:
        """Log user joined team event."""
        return await self.log_event(
            organization_id=organization_id,
            event_type=ActivityEvent.EVENT_USER_JOINED,
            actor_id=user_id,
            metadata={"email": user_email, "role": role}
        )
    
    async def log_permission_granted(
        self,
        organization_id: UUID,
        actor_id: str,
        resource_type: str,
        resource_id: UUID,
        principal_type: str,
        principal_id: UUID,
        permission_level: str
    ) -> ActivityEvent:
        """Log permission granted event."""
        return await self.log_event(
            organization_id=organization_id,
            event_type=ActivityEvent.EVENT_PERMISSION_GRANTED,
            actor_id=actor_id,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata={
                "principal_type": principal_type,
                "principal_id": str(principal_id),
                "permission_level": permission_level
            }
        )
    
    # ==================== Event Queries ====================
    
    async def get_activity_feed(
        self,
        organization_id: UUID,
        event_type: Optional[str] = None,
        actor_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[UUID] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[ActivityEvent]:
        """
        Get activity feed with optional filters.
        
        Args:
            organization_id: Organization to get events for
            event_type: Filter by event type (optional)
            actor_id: Filter by actor (optional)
            resource_type: Filter by resource type (optional)
            resource_id: Filter by specific resource (optional)
            limit: Maximum number of events to return
            offset: Number of events to skip
        
        Returns:
            List of ActivityEvents ordered by most recent first
        """
        query = select(ActivityEvent).where(
            ActivityEvent.organization_id == organization_id
        )
        
        # Apply filters
        if event_type:
            query = query.where(ActivityEvent.event_type == event_type)
        
        if actor_id:
            query = query.where(ActivityEvent.actor_id == actor_id)
        
        if resource_type:
            query = query.where(ActivityEvent.resource_type == resource_type)
        
        if resource_id:
            query = query.where(ActivityEvent.resource_id == resource_id)
        
        # Order by most recent first
        query = query.order_by(desc(ActivityEvent.created_at))
        
        # Pagination
        query = query.limit(limit).offset(offset)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_document_activity(
        self,
        organization_id: UUID,
        document_id: UUID,
        limit: int = 50
    ) -> List[ActivityEvent]:
        """Get all activity for a specific document."""
        return await self.get_activity_feed(
            organization_id=organization_id,
            resource_type="document",
            resource_id=document_id,
            limit=limit
        )
    
    async def get_user_activity(
        self,
        organization_id: UUID,
        user_id: str,
        limit: int = 50
    ) -> List[ActivityEvent]:
        """Get all activity by a specific user."""
        return await self.get_activity_feed(
            organization_id=organization_id,
            actor_id=user_id,
            limit=limit
        )
    
    async def get_recent_activity(
        self,
        organization_id: UUID,
        limit: int = 20
    ) -> List[ActivityEvent]:
        """Get most recent activity for organization."""
        return await self.get_activity_feed(
            organization_id=organization_id,
            limit=limit
        )
    
    # ==================== Statistics ====================
    
    async def count_events(
        self,
        organization_id: UUID,
        event_type: Optional[str] = None,
        actor_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> int:
        """
        Count events matching filters.
        
        Args:
            organization_id: Organization to count events for
            event_type: Filter by event type (optional)
            actor_id: Filter by actor (optional)
            start_date: Count events after this date (optional)
            end_date: Count events before this date (optional)
        
        Returns:
            Number of matching events
        """
        query = select(func.count(ActivityEvent.id)).where(
            ActivityEvent.organization_id == organization_id
        )
        
        # Apply filters
        conditions = []
        
        if event_type:
            conditions.append(ActivityEvent.event_type == event_type)
        
        if actor_id:
            conditions.append(ActivityEvent.actor_id == actor_id)
        
        if start_date:
            conditions.append(ActivityEvent.created_at >= start_date)
        
        if end_date:
            conditions.append(ActivityEvent.created_at <= end_date)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    async def get_event_stats(
        self,
        organization_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> dict:
        """
        Get event statistics for an organization.
        
        Args:
            organization_id: Organization to get stats for
            start_date: Start of time range (optional)
            end_date: End of time range (optional)
        
        Returns:
            Dictionary with event counts by category
        """
        # Count total events
        total = await self.count_events(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date
        )
        
        # Count by category
        categories = [
            "document",
            "comment",
            "user",
            "permission",
            "search",
            "upload"
        ]
        
        stats = {"total": total, "by_category": {}}
        
        for category in categories:
            # Get all event types that start with this category
            query = select(func.count(ActivityEvent.id)).where(
                and_(
                    ActivityEvent.organization_id == organization_id,
                    ActivityEvent.event_type.like(f"{category}.%")
                )
            )
            
            if start_date:
                query = query.where(ActivityEvent.created_at >= start_date)
            
            if end_date:
                query = query.where(ActivityEvent.created_at <= end_date)
            
            result = await self.db.execute(query)
            count = result.scalar() or 0
            stats["by_category"][category] = count
        
        return stats
    
    async def get_top_contributors(
        self,
        organization_id: UUID,
        limit: int = 10,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[dict]:
        """
        Get most active users by event count.
        
        Args:
            organization_id: Organization to analyze
            limit: Number of top contributors to return
            start_date: Start of time range (optional)
            end_date: End of time range (optional)
        
        Returns:
            List of {actor_id, event_count} dictionaries
        """
        query = (
            select(
                ActivityEvent.actor_id,
                func.count(ActivityEvent.id).label("event_count")
            )
            .where(
                and_(
                    ActivityEvent.organization_id == organization_id,
                    ActivityEvent.actor_id.isnot(None)
                )
            )
            .group_by(ActivityEvent.actor_id)
            .order_by(desc("event_count"))
            .limit(limit)
        )
        
        if start_date:
            query = query.where(ActivityEvent.created_at >= start_date)
        
        if end_date:
            query = query.where(ActivityEvent.created_at <= end_date)
        
        result = await self.db.execute(query)
        
        contributors = []
        for row in result:
            contributors.append({
                "actor_id": row.actor_id,
                "event_count": row.event_count
            })
        
        return contributors
    
    # ==================== Advanced Feed Features ====================
    
    async def get_unified_feed(
        self,
        organization_id: UUID,
        user_id: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Get unified activity feed with advanced filtering.
        
        Args:
            organization_id: Organization to get feed for
            user_id: Filter for user-specific feed (optional)
            filters: Advanced filters {
                "event_types": ["document.created", "comment.added"],
                "actor_ids": ["user1", "user2"],
                "resource_types": ["document", "comment"],
                "search_term": "budget report",
                "start_date": datetime,
                "end_date": datetime,
                "has_mentions": True,
                "is_important": True
            }
            limit: Maximum events to return
            offset: Pagination offset
        
        Returns:
            {
                "events": [...],
                "total": count,
                "has_more": bool,
                "filters_applied": {...}
            }
        """
        filters = filters or {}
        
        # Base query
        query = select(ActivityEvent).where(
            ActivityEvent.organization_id == organization_id
        )
        
        # Apply filters
        conditions = []
        
        if user_id:
            # Show events relevant to user
            conditions.append(ActivityEvent.actor_id == user_id)
        
        if filters.get("event_types"):
            conditions.append(ActivityEvent.event_type.in_(filters["event_types"]))
        
        if filters.get("actor_ids"):
            conditions.append(ActivityEvent.actor_id.in_(filters["actor_ids"]))
        
        if filters.get("resource_types"):
            conditions.append(ActivityEvent.resource_type.in_(filters["resource_types"]))
        
        if filters.get("search_term"):
            # Search in metadata JSON
            search_term = f"%{filters['search_term']}%"
            conditions.append(
                func.cast(ActivityEvent.metadata, String).ilike(search_term)
            )
        
        if filters.get("start_date"):
            conditions.append(ActivityEvent.created_at >= filters["start_date"])
        
        if filters.get("end_date"):
            conditions.append(ActivityEvent.created_at <= filters["end_date"])
        
        if conditions:
            query = query.where(and_(*conditions))
        
        # Get total count
        count_query = select(func.count(ActivityEvent.id)).where(
            ActivityEvent.organization_id == organization_id
        )
        if conditions:
            count_query = count_query.where(and_(*conditions))
        
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0
        
        # Order and paginate
        query = query.order_by(desc(ActivityEvent.created_at))
        query = query.limit(limit).offset(offset)
        
        result = await self.db.execute(query)
        events = list(result.scalars().all())
        
        return {
            "events": events,
            "total": total,
            "has_more": offset + len(events) < total,
            "filters_applied": filters,
            "page": {
                "limit": limit,
                "offset": offset,
                "count": len(events)
            }
        }
    
    async def search_activities(
        self,
        organization_id: UUID,
        search_term: str,
        search_fields: Optional[List[str]] = None,
        limit: int = 50
    ) -> List[ActivityEvent]:
        """
        Search activities by term in metadata and event types.
        
        Args:
            organization_id: Organization to search
            search_term: Term to search for
            search_fields: Fields to search ["metadata", "event_type", "resource_type"]
            limit: Maximum results
        
        Returns:
            List of matching ActivityEvents
        """
        search_fields = search_fields or ["metadata", "event_type", "resource_type"]
        search_pattern = f"%{search_term}%"
        
        query = select(ActivityEvent).where(
            ActivityEvent.organization_id == organization_id
        )
        
        # Build search conditions
        conditions = []
        
        if "metadata" in search_fields:
            conditions.append(
                func.cast(ActivityEvent.metadata, String).ilike(search_pattern)
            )
        
        if "event_type" in search_fields:
            conditions.append(ActivityEvent.event_type.ilike(search_pattern))
        
        if "resource_type" in search_fields:
            conditions.append(ActivityEvent.resource_type.ilike(search_pattern))
        
        if conditions:
            from sqlalchemy import or_
            query = query.where(or_(*conditions))
        
        query = query.order_by(desc(ActivityEvent.created_at)).limit(limit)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_timeline_view(
        self,
        organization_id: UUID,
        resource_type: str,
        resource_id: UUID,
        include_related: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Get chronological timeline view for a resource.
        
        Args:
            organization_id: Organization ID
            resource_type: Type of resource ("document", "comment", etc.)
            resource_id: Resource ID
            include_related: Include related events (comments, mentions, etc.)
        
        Returns:
            List of timeline events with enriched data
        """
        # Get direct events
        query = select(ActivityEvent).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                ActivityEvent.resource_type == resource_type,
                ActivityEvent.resource_id == resource_id
            )
        )
        
        if include_related and resource_type == "document":
            # Also include comments and mentions on this document
            query = select(ActivityEvent).where(
                and_(
                    ActivityEvent.organization_id == organization_id,
                    or_(
                        and_(
                            ActivityEvent.resource_type == resource_type,
                            ActivityEvent.resource_id == resource_id
                        ),
                        and_(
                            ActivityEvent.event_type.in_([
                                ActivityEvent.EVENT_COMMENT_ADDED,
                                ActivityEvent.EVENT_COMMENT_UPDATED
                            ]),
                            func.cast(ActivityEvent.metadata, String).like(
                                f'%"document_id": "{resource_id}"%'
                            )
                        )
                    )
                )
            )
        
        query = query.order_by(ActivityEvent.created_at)
        result = await self.db.execute(query)
        events = list(result.scalars().all())
        
        # Enrich events with timeline formatting
        timeline = []
        for event in events:
            timeline.append({
                "id": str(event.id),
                "timestamp": event.created_at.isoformat(),
                "event_type": event.event_type,
                "actor_id": event.actor_id,
                "resource_type": event.resource_type,
                "resource_id": str(event.resource_id) if event.resource_id else None,
                "metadata": event.metadata,
                "display_text": self._format_event_display(event)
            })
        
        return timeline
    
    def _format_event_display(self, event: ActivityEvent) -> str:
        """Format event for timeline display."""
        metadata = event.metadata or {}
        
        if event.event_type == ActivityEvent.EVENT_DOCUMENT_CREATED:
            return f"Document '{metadata.get('title', 'Untitled')}' created"
        elif event.event_type == ActivityEvent.EVENT_DOCUMENT_UPDATED:
            return f"Document '{metadata.get('title', 'Untitled')}' updated"
        elif event.event_type == ActivityEvent.EVENT_DOCUMENT_DELETED:
            return f"Document '{metadata.get('title', 'Untitled')}' deleted"
        elif event.event_type == ActivityEvent.EVENT_COMMENT_ADDED:
            preview = metadata.get('preview', '')[:50]
            return f"Comment added: {preview}..."
        elif event.event_type == ActivityEvent.EVENT_USER_JOINED:
            return f"User {metadata.get('email', 'Unknown')} joined as {metadata.get('role', 'member')}"
        elif event.event_type == ActivityEvent.EVENT_PERMISSION_GRANTED:
            return f"Permission {metadata.get('permission_level', 'granted')} granted"
        else:
            return event.event_type.replace(".", " ").title()
    
    # ==================== Analytics ====================
    
    async def get_activity_analytics(
        self,
        organization_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        group_by: str = "day"
    ) -> Dict[str, Any]:
        """
        Get comprehensive activity analytics.
        
        Args:
            organization_id: Organization to analyze
            start_date: Start of analysis period
            end_date: End of analysis period
            group_by: Grouping ("day", "week", "month")
        
        Returns:
            Analytics data including trends, top events, active users
        """
        # Default to last 30 days
        if not end_date:
            end_date = datetime.utcnow()
        if not start_date:
            start_date = end_date - timedelta(days=30)
        
        # Get overall stats
        total_events = await self.count_events(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date
        )
        
        # Get events by type
        event_types_query = (
            select(
                ActivityEvent.event_type,
                func.count(ActivityEvent.id).label("count")
            )
            .where(
                and_(
                    ActivityEvent.organization_id == organization_id,
                    ActivityEvent.created_at >= start_date,
                    ActivityEvent.created_at <= end_date
                )
            )
            .group_by(ActivityEvent.event_type)
            .order_by(desc("count"))
        )
        
        result = await self.db.execute(event_types_query)
        event_types = [
            {"event_type": row.event_type, "count": row.count}
            for row in result
        ]
        
        # Get top contributors
        top_contributors = await self.get_top_contributors(
            organization_id=organization_id,
            limit=10,
            start_date=start_date,
            end_date=end_date
        )
        
        # Get time series data
        time_series = await self._get_time_series(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date,
            group_by=group_by
        )
        
        # Calculate trends
        total_days = (end_date - start_date).days or 1
        avg_events_per_day = total_events / total_days
        
        return {
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
                "days": total_days
            },
            "summary": {
                "total_events": total_events,
                "avg_per_day": round(avg_events_per_day, 2),
                "unique_actors": len(top_contributors)
            },
            "event_types": event_types[:10],
            "top_contributors": top_contributors,
            "time_series": time_series
        }
    
    async def _get_time_series(
        self,
        organization_id: UUID,
        start_date: datetime,
        end_date: datetime,
        group_by: str
    ) -> List[Dict[str, Any]]:
        """Get time series data grouped by period."""
        # Determine date truncation based on group_by
        if group_by == "day":
            date_trunc = func.date_trunc('day', ActivityEvent.created_at)
        elif group_by == "week":
            date_trunc = func.date_trunc('week', ActivityEvent.created_at)
        else:  # month
            date_trunc = func.date_trunc('month', ActivityEvent.created_at)
        
        query = (
            select(
                date_trunc.label("period"),
                func.count(ActivityEvent.id).label("count")
            )
            .where(
                and_(
                    ActivityEvent.organization_id == organization_id,
                    ActivityEvent.created_at >= start_date,
                    ActivityEvent.created_at <= end_date
                )
            )
            .group_by("period")
            .order_by("period")
        )
        
        result = await self.db.execute(query)
        
        return [
            {
                "period": row.period.isoformat() if row.period else None,
                "count": row.count
            }
            for row in result
        ]
    
    async def get_user_activity_summary(
        self,
        organization_id: UUID,
        user_id: str,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Get activity summary for a specific user.
        
        Args:
            organization_id: Organization ID
            user_id: User to analyze
            days: Number of days to analyze
        
        Returns:
            User activity summary
        """
        start_date = datetime.utcnow() - timedelta(days=days)
        
        total_events = await self.count_events(
            organization_id=organization_id,
            actor_id=user_id,
            start_date=start_date
        )
        
        # Get events by type for this user
        query = (
            select(
                ActivityEvent.event_type,
                func.count(ActivityEvent.id).label("count")
            )
            .where(
                and_(
                    ActivityEvent.organization_id == organization_id,
                    ActivityEvent.actor_id == user_id,
                    ActivityEvent.created_at >= start_date
                )
            )
            .group_by(ActivityEvent.event_type)
            .order_by(desc("count"))
        )
        
        result = await self.db.execute(query)
        event_breakdown = [
            {"event_type": row.event_type, "count": row.count}
            for row in result
        ]
        
        # Get most recent activity
        recent = await self.get_user_activity(
            organization_id=organization_id,
            user_id=user_id,
            limit=10
        )
        
        return {
            "user_id": user_id,
            "period_days": days,
            "total_events": total_events,
            "avg_per_day": round(total_events / days, 2),
            "event_breakdown": event_breakdown,
            "recent_events": [
                {
                    "event_type": e.event_type,
                    "timestamp": e.created_at.isoformat(),
                    "resource_type": e.resource_type
                }
                for e in recent
            ]
        }
    
    # ==================== Export ====================
    
    async def export_feed_csv(
        self,
        organization_id: UUID,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 1000
    ) -> str:
        """
        Export activity feed to CSV format.
        
        Args:
            organization_id: Organization to export
            filters: Feed filters to apply
            limit: Maximum events to export
        
        Returns:
            CSV string
        """
        feed_data = await self.get_unified_feed(
            organization_id=organization_id,
            filters=filters,
            limit=limit,
            offset=0
        )
        
        events = feed_data["events"]
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            "Timestamp",
            "Event Type",
            "Actor ID",
            "Resource Type",
            "Resource ID",
            "Metadata"
        ])
        
        # Write events
        for event in events:
            writer.writerow([
                event.created_at.isoformat(),
                event.event_type,
                event.actor_id or "",
                event.resource_type or "",
                str(event.resource_id) if event.resource_id else "",
                json.dumps(event.metadata or {})
            ])
        
        return output.getvalue()
    
    async def export_feed_json(
        self,
        organization_id: UUID,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 1000
    ) -> str:
        """
        Export activity feed to JSON format.
        
        Args:
            organization_id: Organization to export
            filters: Feed filters to apply
            limit: Maximum events to export
        
        Returns:
            JSON string
        """
        feed_data = await self.get_unified_feed(
            organization_id=organization_id,
            filters=filters,
            limit=limit,
            offset=0
        )
        
        events = feed_data["events"]
        
        export_data = {
            "exported_at": datetime.utcnow().isoformat(),
            "organization_id": str(organization_id),
            "filters": filters or {},
            "total_events": feed_data["total"],
            "events": [
                {
                    "id": str(event.id),
                    "timestamp": event.created_at.isoformat(),
                    "event_type": event.event_type,
                    "actor_id": event.actor_id,
                    "resource_type": event.resource_type,
                    "resource_id": str(event.resource_id) if event.resource_id else None,
                    "metadata": event.metadata
                }
                for event in events
            ]
        }
        
        return json.dumps(export_data, indent=2)
    
    async def export_analytics_report(
        self,
        organization_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Export comprehensive analytics report.
        
        Args:
            organization_id: Organization to analyze
            start_date: Report start date
            end_date: Report end date
        
        Returns:
            Complete analytics report
        """
        analytics = await self.get_activity_analytics(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date
        )
        
        # Add category breakdown
        stats = await self.get_event_stats(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date
        )
        
        return {
            "report_generated_at": datetime.utcnow().isoformat(),
            "organization_id": str(organization_id),
            "analytics": analytics,
            "category_breakdown": stats["by_category"],
            "export_info": {
                "format": "json",
                "version": "1.0"
            }
        }
    
    # ==================== Cleanup ====================
    
    async def delete_old_events(
        self,
        organization_id: UUID,
        days_to_keep: int = 90
    ) -> int:
        """
        Delete events older than specified days.
        
        Args:
            organization_id: Organization to clean up
            days_to_keep: Number of days of history to keep
        
        Returns:
            Number of events deleted
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
        
        # Get events to delete
        query = select(ActivityEvent).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                ActivityEvent.created_at < cutoff_date
            )
        )
        
        result = await self.db.execute(query)
        events = result.scalars().all()
        
        count = len(events)
        
        # Delete events
        for event in events:
            await self.db.delete(event)
        
        await self.db.commit()
        
        return count


from datetime import timedelta
import csv
import io
import json
from typing import Dict, Any
