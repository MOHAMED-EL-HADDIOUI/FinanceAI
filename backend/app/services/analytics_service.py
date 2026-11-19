"""
Advanced Analytics Service

Provides engagement scoring, predictive analytics, anomaly detection,
and pattern analysis for premium collaboration insights.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from uuid import UUID
import math
import statistics

from sqlalchemy import and_, func, desc, distinct
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.permission import ActivityEvent
from app.models.comment import Comment, CommentReaction


class AnalyticsService:
    """Service for advanced analytics operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ==================== Engagement Scoring ====================
    
    async def calculate_user_engagement_score(
        self,
        organization_id: UUID,
        user_id: str,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive engagement score for a user.
        
        Score (0-100) based on:
        - Documents viewed (20%)
        - Comments posted (25%)
        - Mentions given/received (15%)
        - Reactions given (10%)
        - Documents created (20%)
        - Collaboration frequency (10%)
        
        Returns engagement score with breakdown.
        """
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get document-related activities
        doc_created_query = select(func.count(ActivityEvent.id)).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                ActivityEvent.actor_id == user_id,
                ActivityEvent.event_type == 'document.created',
                ActivityEvent.created_at >= start_date
            )
        )
        doc_created_result = await self.db.execute(doc_created_query)
        docs_created = doc_created_result.scalar() or 0
        
        doc_viewed_query = select(func.count(ActivityEvent.id)).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                ActivityEvent.actor_id == user_id,
                ActivityEvent.event_type.in_(['document.viewed', 'document.updated']),
                ActivityEvent.created_at >= start_date
            )
        )
        doc_viewed_result = await self.db.execute(doc_viewed_query)
        docs_viewed = doc_viewed_result.scalar() or 0
        
        # Get comment activities
        comments_query = select(func.count(Comment.id)).where(
            and_(
                Comment.organization_id == organization_id,
                Comment.user_id == user_id,
                Comment.created_at >= start_date
            )
        )
        comments_result = await self.db.execute(comments_query)
        comments_posted = comments_result.scalar() or 0
        
        # Get mention activities
        mentions_query = select(func.count(ActivityEvent.id)).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                func.cast(ActivityEvent.metadata, String).like(f'%{user_id}%'),
                ActivityEvent.event_type == 'comment.added',
                ActivityEvent.created_at >= start_date
            )
        )
        mentions_result = await self.db.execute(mentions_query)
        mentions = mentions_result.scalar() or 0
        
        # Get reaction activities
        reactions_query = select(func.count(CommentReaction.id)).where(
            and_(
                CommentReaction.user_id == user_id,
                CommentReaction.created_at >= start_date
            )
        )
        reactions_result = await self.db.execute(reactions_query)
        reactions_given = reactions_result.scalar() or 0
        
        # Calculate collaboration frequency (unique days active)
        days_active_query = select(
            func.count(distinct(func.date(ActivityEvent.created_at)))
        ).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                ActivityEvent.actor_id == user_id,
                ActivityEvent.created_at >= start_date
            )
        )
        days_active_result = await self.db.execute(days_active_query)
        days_active = days_active_result.scalar() or 0
        collab_frequency = (days_active / days) * 100 if days > 0 else 0
        
        # Calculate component scores (normalize to 0-100 each)
        max_docs_created = 50  # Assume 50 docs in 30 days is 100%
        max_docs_viewed = 100
        max_comments = 100
        max_mentions = 50
        max_reactions = 100
        
        docs_created_score = min((docs_created / max_docs_created) * 100, 100)
        docs_viewed_score = min((docs_viewed / max_docs_viewed) * 100, 100)
        comments_score = min((comments_posted / max_comments) * 100, 100)
        mentions_score = min((mentions / max_mentions) * 100, 100)
        reactions_score = min((reactions_given / max_reactions) * 100, 100)
        
        # Weighted total
        total_score = (
            (docs_viewed_score * 0.20) +
            (comments_score * 0.25) +
            (mentions_score * 0.15) +
            (reactions_score * 0.10) +
            (docs_created_score * 0.20) +
            (collab_frequency * 0.10)
        )
        
        # Determine engagement level
        if total_score >= 80:
            level = "Very High"
        elif total_score >= 60:
            level = "High"
        elif total_score >= 40:
            level = "Medium"
        elif total_score >= 20:
            level = "Low"
        else:
            level = "Very Low"
        
        return {
            "user_id": user_id,
            "period_days": days,
            "total_score": round(total_score, 2),
            "level": level,
            "components": {
                "documents_created": {
                    "count": docs_created,
                    "score": round(docs_created_score, 2),
                    "weight": 20
                },
                "documents_viewed": {
                    "count": docs_viewed,
                    "score": round(docs_viewed_score, 2),
                    "weight": 20
                },
                "comments_posted": {
                    "count": comments_posted,
                    "score": round(comments_score, 2),
                    "weight": 25
                },
                "mentions": {
                    "count": mentions,
                    "score": round(mentions_score, 2),
                    "weight": 15
                },
                "reactions_given": {
                    "count": reactions_given,
                    "score": round(reactions_score, 2),
                    "weight": 10
                },
                "collaboration_frequency": {
                    "days_active": days_active,
                    "score": round(collab_frequency, 2),
                    "weight": 10
                }
            },
            "activity_summary": {
                "total_activities": (
                    docs_created + docs_viewed + comments_posted +
                    mentions + reactions_given
                ),
                "avg_per_day": round(
                    (docs_created + docs_viewed + comments_posted +
                     mentions + reactions_given) / days,
                    2
                )
            }
        }
    
    async def calculate_document_popularity(
        self,
        organization_id: UUID,
        document_id: UUID,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Calculate document popularity score.
        
        Score (0-100) based on:
        - Total views (30%)
        - Unique viewers (25%)
        - Comments count (20%)
        - Mentions count (15%)
        - Reactions count (10%)
        """
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get view events
        views_query = select(func.count(ActivityEvent.id)).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                ActivityEvent.resource_id == document_id,
                ActivityEvent.event_type.in_(['document.viewed', 'document.opened']),
                ActivityEvent.created_at >= start_date
            )
        )
        views_result = await self.db.execute(views_query)
        total_views = views_result.scalar() or 0
        
        # Get unique viewers
        unique_viewers_query = select(
            func.count(distinct(ActivityEvent.actor_id))
        ).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                ActivityEvent.resource_id == document_id,
                ActivityEvent.event_type.in_(['document.viewed', 'document.opened']),
                ActivityEvent.created_at >= start_date
            )
        )
        unique_result = await self.db.execute(unique_viewers_query)
        unique_viewers = unique_result.scalar() or 0
        
        # Get comments
        comments_query = select(func.count(Comment.id)).where(
            and_(
                Comment.organization_id == organization_id,
                Comment.document_id == document_id,
                Comment.created_at >= start_date
            )
        )
        comments_result = await self.db.execute(comments_query)
        comments_count = comments_result.scalar() or 0
        
        # Get mentions (in metadata)
        mentions_query = select(func.count(ActivityEvent.id)).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                func.cast(ActivityEvent.metadata, String).like(f'%{str(document_id)}%'),
                ActivityEvent.created_at >= start_date
            )
        )
        mentions_result = await self.db.execute(mentions_query)
        mentions_count = mentions_result.scalar() or 0
        
        # Get reactions (on comments for this document)
        reactions_query = select(func.count(CommentReaction.id)).where(
            and_(
                Comment.organization_id == organization_id,
                Comment.document_id == document_id,
                CommentReaction.comment_id == Comment.id,
                CommentReaction.created_at >= start_date
            )
        ).select_from(Comment).join(CommentReaction)
        reactions_result = await self.db.execute(reactions_query)
        reactions_count = reactions_result.scalar() or 0
        
        # Calculate component scores
        max_views = 200
        max_unique = 50
        max_comments = 50
        max_mentions = 30
        max_reactions = 50
        
        views_score = min((total_views / max_views) * 100, 100)
        unique_score = min((unique_viewers / max_unique) * 100, 100)
        comments_score = min((comments_count / max_comments) * 100, 100)
        mentions_score = min((mentions_count / max_mentions) * 100, 100)
        reactions_score = min((reactions_count / max_reactions) * 100, 100)
        
        # Weighted total
        total_score = (
            (views_score * 0.30) +
            (unique_score * 0.25) +
            (comments_score * 0.20) +
            (mentions_score * 0.15) +
            (reactions_score * 0.10)
        )
        
        # Determine popularity level
        if total_score >= 80:
            level = "Viral"
        elif total_score >= 60:
            level = "Popular"
        elif total_score >= 40:
            level = "Moderate"
        elif total_score >= 20:
            level = "Low"
        else:
            level = "Minimal"
        
        return {
            "document_id": str(document_id),
            "period_days": days,
            "popularity_score": round(total_score, 2),
            "level": level,
            "metrics": {
                "total_views": total_views,
                "unique_viewers": unique_viewers,
                "comments": comments_count,
                "mentions": mentions_count,
                "reactions": reactions_count
            },
            "scores": {
                "views": round(views_score, 2),
                "unique_viewers": round(unique_score, 2),
                "comments": round(comments_score, 2),
                "mentions": round(mentions_score, 2),
                "reactions": round(reactions_score, 2)
            }
        }
    
    async def get_team_engagement_summary(
        self,
        organization_id: UUID,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Calculate team-wide engagement summary.
        
        Returns aggregated engagement metrics for entire organization.
        """
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get unique active users
        active_users_query = select(
            func.count(distinct(ActivityEvent.actor_id))
        ).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                ActivityEvent.created_at >= start_date,
                ActivityEvent.actor_id.isnot(None)
            )
        )
        active_result = await self.db.execute(active_users_query)
        active_users = active_result.scalar() or 0
        
        # Get total activities
        total_activities_query = select(func.count(ActivityEvent.id)).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                ActivityEvent.created_at >= start_date
            )
        )
        total_result = await self.db.execute(total_activities_query)
        total_activities = total_result.scalar() or 0
        
        # Calculate average engagement (activities per user per day)
        avg_engagement = (
            total_activities / (active_users * days)
            if active_users > 0 and days > 0
            else 0
        )
        
        # Determine team health
        if avg_engagement >= 10:
            health = "Excellent"
        elif avg_engagement >= 5:
            health = "Good"
        elif avg_engagement >= 2:
            health = "Fair"
        elif avg_engagement >= 1:
            health = "Low"
        else:
            health = "Critical"
        
        return {
            "organization_id": str(organization_id),
            "period_days": days,
            "active_users": active_users,
            "total_activities": total_activities,
            "avg_engagement_per_user_per_day": round(avg_engagement, 2),
            "team_health": health
        }
    
    # ==================== Predictive Analytics ====================
    
    async def forecast_activity_trend(
        self,
        organization_id: UUID,
        forecast_days: int = 7
    ) -> Dict[str, Any]:
        """
        Forecast activity trend using simple moving average.
        
        Uses last 30 days of data to predict next N days.
        Returns daily predictions with confidence intervals.
        """
        # Get last 30 days of activity
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=30)
        
        # Get daily activity counts
        daily_query = (
            select(
                func.date(ActivityEvent.created_at).label('date'),
                func.count(ActivityEvent.id).label('count')
            )
            .where(
                and_(
                    ActivityEvent.organization_id == organization_id,
                    ActivityEvent.created_at >= start_date,
                    ActivityEvent.created_at < end_date
                )
            )
            .group_by(func.date(ActivityEvent.created_at))
            .order_by('date')
        )
        
        result = await self.db.execute(daily_query)
        daily_data = [(row.date, row.count) for row in result]
        
        if len(daily_data) < 7:
            return {
                "error": "Insufficient data for forecasting",
                "min_days_required": 7,
                "days_available": len(daily_data)
            }
        
        # Calculate moving average (7-day window)
        counts = [count for _, count in daily_data]
        moving_avg = sum(counts[-7:]) / 7 if len(counts) >= 7 else sum(counts) / len(counts)
        
        # Calculate trend (simple linear regression)
        x_values = list(range(len(counts)))
        y_values = counts
        
        n = len(x_values)
        sum_x = sum(x_values)
        sum_y = sum(y_values)
        sum_xy = sum(x * y for x, y in zip(x_values, y_values))
        sum_x2 = sum(x * x for x in x_values)
        
        if n * sum_x2 - sum_x * sum_x != 0:
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
        else:
            slope = 0
        
        # Calculate standard deviation for confidence interval
        std_dev = statistics.stdev(counts) if len(counts) > 1 else 0
        
        # Generate forecasts
        forecasts = []
        last_count = counts[-1]
        
        for day in range(1, forecast_days + 1):
            # Prediction combines moving average with trend
            predicted = moving_avg + (slope * day)
            predicted = max(0, predicted)  # Can't have negative activities
            
            # Confidence intervals (±1.96 * std_dev for 95%)
            lower_bound = max(0, predicted - (1.96 * std_dev))
            upper_bound = predicted + (1.96 * std_dev)
            
            forecast_date = end_date + timedelta(days=day)
            
            forecasts.append({
                "date": forecast_date.date().isoformat(),
                "predicted_count": round(predicted, 2),
                "lower_bound": round(lower_bound, 2),
                "upper_bound": round(upper_bound, 2),
                "confidence": 95
            })
        
        # Determine trend direction
        if slope > 0.5:
            trend = "increasing"
        elif slope < -0.5:
            trend = "decreasing"
        else:
            trend = "stable"
        
        return {
            "organization_id": str(organization_id),
            "forecast_period_days": forecast_days,
            "historical_period_days": 30,
            "trend": trend,
            "slope": round(slope, 4),
            "current_avg": round(moving_avg, 2),
            "forecasts": forecasts
        }
    
    async def detect_anomalies(
        self,
        organization_id: UUID,
        days: int = 30,
        threshold_std_devs: float = 2.0
    ) -> List[Dict[str, Any]]:
        """
        Detect anomalies in activity patterns.
        
        Identifies days with activity significantly above/below normal
        (> threshold standard deviations from mean).
        """
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Get daily activity counts
        daily_query = (
            select(
                func.date(ActivityEvent.created_at).label('date'),
                func.count(ActivityEvent.id).label('count')
            )
            .where(
                and_(
                    ActivityEvent.organization_id == organization_id,
                    ActivityEvent.created_at >= start_date,
                    ActivityEvent.created_at < end_date
                )
            )
            .group_by(func.date(ActivityEvent.created_at))
            .order_by('date')
        )
        
        result = await self.db.execute(daily_query)
        daily_data = {row.date: row.count for row in result}
        
        if len(daily_data) < 7:
            return []
        
        counts = list(daily_data.values())
        mean = statistics.mean(counts)
        std_dev = statistics.stdev(counts) if len(counts) > 1 else 0
        
        if std_dev == 0:
            return []  # No variation, no anomalies
        
        # Find anomalies
        anomalies = []
        
        for date, count in daily_data.items():
            z_score = (count - mean) / std_dev
            
            if abs(z_score) >= threshold_std_devs:
                severity = "critical" if abs(z_score) >= 3.0 else "warning"
                anomaly_type = "spike" if z_score > 0 else "drop"
                
                anomalies.append({
                    "date": date.isoformat(),
                    "count": count,
                    "expected_range": {
                        "min": round(mean - threshold_std_devs * std_dev, 2),
                        "max": round(mean + threshold_std_devs * std_dev, 2)
                    },
                    "z_score": round(z_score, 2),
                    "deviation_percent": round(abs((count - mean) / mean * 100), 2),
                    "type": anomaly_type,
                    "severity": severity
                })
        
        return sorted(anomalies, key=lambda x: abs(x['z_score']), reverse=True)
    
    # ==================== Pattern Analysis ====================
    
    async def analyze_activity_patterns(
        self,
        organization_id: UUID,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Analyze activity patterns including peak hours and collaboration networks.
        """
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get hourly distribution
        hourly_query = (
            select(
                func.extract('hour', ActivityEvent.created_at).label('hour'),
                func.count(ActivityEvent.id).label('count')
            )
            .where(
                and_(
                    ActivityEvent.organization_id == organization_id,
                    ActivityEvent.created_at >= start_date
                )
            )
            .group_by('hour')
            .order_by('hour')
        )
        
        hourly_result = await self.db.execute(hourly_query)
        hourly_data = {int(row.hour): row.count for row in hourly_result}
        
        # Find peak hours
        if hourly_data:
            peak_hour = max(hourly_data, key=hourly_data.get)
            peak_count = hourly_data[peak_hour]
        else:
            peak_hour = None
            peak_count = 0
        
        # Get day of week distribution
        dow_query = (
            select(
                func.extract('dow', ActivityEvent.created_at).label('day_of_week'),
                func.count(ActivityEvent.id).label('count')
            )
            .where(
                and_(
                    ActivityEvent.organization_id == organization_id,
                    ActivityEvent.created_at >= start_date
                )
            )
            .group_by('day_of_week')
            .order_by('day_of_week')
        )
        
        dow_result = await self.db.execute(dow_query)
        dow_data = {int(row.day_of_week): row.count for row in dow_result}
        
        day_names = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        dow_formatted = [
            {"day": day_names[dow], "count": dow_data.get(dow, 0)}
            for dow in range(7)
        ]
        
        return {
            "organization_id": str(organization_id),
            "period_days": days,
            "peak_hours": {
                "hour": peak_hour,
                "count": peak_count,
                "time_range": f"{peak_hour}:00-{peak_hour+1}:00" if peak_hour is not None else None
            },
            "hourly_distribution": [
                {"hour": hour, "count": hourly_data.get(hour, 0)}
                for hour in range(24)
            ],
            "day_of_week_distribution": dow_formatted,
            "busiest_day": max(dow_formatted, key=lambda x: x['count'])['day'] if dow_formatted else None
        }
    
    async def get_collaboration_recommendations(
        self,
        organization_id: UUID,
        user_id: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Generate collaboration recommendations based on activity patterns.
        
        Suggests users to collaborate with based on shared interests.
        """
        # Get user's recent activity
        user_docs_query = select(distinct(ActivityEvent.resource_id)).where(
            and_(
                ActivityEvent.organization_id == organization_id,
                ActivityEvent.actor_id == user_id,
                ActivityEvent.resource_type == 'document',
                ActivityEvent.created_at >= datetime.utcnow() - timedelta(days=30)
            )
        ).limit(10)
        
        result = await self.db.execute(user_docs_query)
        user_docs = [row[0] for row in result if row[0]]
        
        if not user_docs:
            return []
        
        # Find other users active on same documents
        similar_users_query = (
            select(
                ActivityEvent.actor_id,
                func.count(distinct(ActivityEvent.resource_id)).label('shared_docs')
            )
            .where(
                and_(
                    ActivityEvent.organization_id == organization_id,
                    ActivityEvent.resource_id.in_(user_docs),
                    ActivityEvent.actor_id != user_id,
                    ActivityEvent.actor_id.isnot(None)
                )
            )
            .group_by(ActivityEvent.actor_id)
            .order_by(desc('shared_docs'))
            .limit(limit)
        )
        
        similar_result = await self.db.execute(similar_users_query)
        
        recommendations = []
        for row in similar_result:
            recommendations.append({
                "user_id": row.actor_id,
                "shared_documents": row.shared_docs,
                "reason": "Works on similar documents",
                "confidence": min(row.shared_docs / len(user_docs) * 100, 100)
            })
        
        return recommendations


from sqlalchemy import String
