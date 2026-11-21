"""
Search Analytics Service for tracking and analyzing search behavior.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from uuid import uuid4
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from collections import Counter

from app.models.search import SearchQuery, SearchClick, SearchMetrics


class SearchAnalyticsService:
    """
    Track and analyze search queries and user behavior.
    
    Features:
    - Query logging
    - Click tracking
    - Popular queries
    - Zero-result queries
    - Search performance metrics
    - Daily aggregation
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def log_query(
        self,
        user_id: Optional[str],
        query: str,
        filters: Optional[Dict[str, Any]],
        search_mode: str,
        result_count: int,
        query_time_ms: int
    ) -> str:
        """
        Log a search query for analytics.
        
        Args:
            user_id: User UUID (None for anonymous)
            query: Search query string
            filters: Applied filters
            search_mode: 'keyword', 'semantic', or 'hybrid'
            result_count: Number of results returned
            query_time_ms: Query execution time in milliseconds
        
        Returns:
            Query ID
        """
        query_id = str(uuid4())
        
        search_query = SearchQuery(
            id=query_id,
            user_id=user_id,
            query=query,
            filters=filters or {},
            search_mode=search_mode,
            result_count=result_count,
            query_time_ms=query_time_ms,
            created_at=datetime.utcnow()
        )
        
        self.db.add(search_query)
        self.db.commit()
        
        return query_id
    
    def log_click(
        self,
        query_id: str,
        user_id: Optional[str],
        document_id: str,
        result_position: int
    ) -> None:
        """
        Log a click on a search result.
        
        Args:
            query_id: Search query UUID
            user_id: User UUID
            document_id: Document UUID that was clicked
            result_position: Position in search results (1-based)
        """
        click = SearchClick(
            id=str(uuid4()),
            query_id=query_id,
            user_id=user_id,
            document_id=document_id,
            result_position=result_position,
            created_at=datetime.utcnow()
        )
        
        self.db.add(click)
        self.db.commit()
    
    def get_popular_queries(
        self,
        days: int = 7,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Get most popular search queries.
        
        Args:
            days: Look back period in days
            limit: Max queries to return
        
        Returns:
            List of {query, count, avg_results}
        """
        since = datetime.utcnow() - timedelta(days=days)
        
        # Query counts grouped by query text
        results = self.db.query(
            SearchQuery.query,
            func.count(SearchQuery.id).label('count'),
            func.avg(SearchQuery.result_count).label('avg_results')
        ).filter(
            SearchQuery.created_at >= since
        ).group_by(
            SearchQuery.query
        ).order_by(
            desc('count')
        ).limit(limit).all()
        
        return [
            {
                "query": row.query,
                "count": row.count,
                "avg_results": round(row.avg_results, 1) if row.avg_results else 0
            }
            for row in results
        ]
    
    def get_zero_result_queries(
        self,
        days: int = 7,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Get queries that returned zero results.
        
        Useful for identifying content gaps.
        
        Args:
            days: Look back period
            limit: Max queries to return
        
        Returns:
            List of {query, count, last_attempted}
        """
        since = datetime.utcnow() - timedelta(days=days)
        
        results = self.db.query(
            SearchQuery.query,
            func.count(SearchQuery.id).label('count'),
            func.max(SearchQuery.created_at).label('last_attempted')
        ).filter(
            SearchQuery.created_at >= since,
            SearchQuery.result_count == 0
        ).group_by(
            SearchQuery.query
        ).order_by(
            desc('count')
        ).limit(limit).all()
        
        return [
            {
                "query": row.query,
                "count": row.count,
                "last_attempted": row.last_attempted.isoformat() if row.last_attempted else None
            }
            for row in results
        ]
    
    def get_search_metrics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get aggregated search metrics.
        
        Args:
            start_date: Start of period
            end_date: End of period
        
        Returns:
            Comprehensive metrics dictionary
        """
        # Default to last 30 days
        if not end_date:
            end_date = datetime.utcnow()
        if not start_date:
            start_date = end_date - timedelta(days=30)
        
        # Total searches
        total_searches = self.db.query(func.count(SearchQuery.id)).filter(
            SearchQuery.created_at >= start_date,
            SearchQuery.created_at <= end_date
        ).scalar() or 0
        
        # Unique users
        unique_users = self.db.query(func.count(func.distinct(SearchQuery.user_id))).filter(
            SearchQuery.created_at >= start_date,
            SearchQuery.created_at <= end_date,
            SearchQuery.user_id.isnot(None)
        ).scalar() or 0
        
        # Average results per query
        avg_results = self.db.query(func.avg(SearchQuery.result_count)).filter(
            SearchQuery.created_at >= start_date,
            SearchQuery.created_at <= end_date
        ).scalar() or 0
        
        # Average query time
        avg_query_time = self.db.query(func.avg(SearchQuery.query_time_ms)).filter(
            SearchQuery.created_at >= start_date,
            SearchQuery.created_at <= end_date
        ).scalar() or 0
        
        # P95 query time
        p95_query_time = self.db.query(
            func.percentile_cont(0.95).within_group(SearchQuery.query_time_ms.asc())
        ).filter(
            SearchQuery.created_at >= start_date,
            SearchQuery.created_at <= end_date
        ).scalar() or 0
        
        # Zero result count
        zero_result_count = self.db.query(func.count(SearchQuery.id)).filter(
            SearchQuery.created_at >= start_date,
            SearchQuery.created_at <= end_date,
            SearchQuery.result_count == 0
        ).scalar() or 0
        
        # Click-through rate
        queries_with_clicks = self.db.query(func.count(func.distinct(SearchClick.query_id))).join(
            SearchQuery
        ).filter(
            SearchQuery.created_at >= start_date,
            SearchQuery.created_at <= end_date
        ).scalar() or 0
        
        ctr = (queries_with_clicks / total_searches * 100) if total_searches > 0 else 0
        
        # Search mode distribution
        mode_distribution = self.db.query(
            SearchQuery.search_mode,
            func.count(SearchQuery.id).label('count')
        ).filter(
            SearchQuery.created_at >= start_date,
            SearchQuery.created_at <= end_date
        ).group_by(SearchQuery.search_mode).all()
        
        mode_dist = {row.search_mode: row.count for row in mode_distribution}
        
        return {
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "volume": {
                "total_searches": total_searches,
                "unique_users": unique_users,
                "avg_results_per_query": round(avg_results, 1),
                "searches_per_user": round(total_searches / unique_users, 1) if unique_users > 0 else 0
            },
            "performance": {
                "avg_query_time_ms": round(avg_query_time, 0),
                "p95_query_time_ms": round(p95_query_time, 0)
            },
            "engagement": {
                "zero_result_count": zero_result_count,
                "zero_result_rate": round(zero_result_count / total_searches * 100, 1) if total_searches > 0 else 0,
                "click_through_rate": round(ctr, 1),
                "queries_with_clicks": queries_with_clicks
            },
            "search_modes": mode_dist
        }
    
    def get_daily_metrics(
        self,
        days: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Get daily search metrics for trend analysis.
        
        Args:
            days: Number of days to include
        
        Returns:
            List of daily metrics
        """
        since = datetime.utcnow() - timedelta(days=days)
        
        # Group by date
        results = self.db.query(
            func.date(SearchQuery.created_at).label('date'),
            func.count(SearchQuery.id).label('total_searches'),
            func.count(func.distinct(SearchQuery.user_id)).label('unique_users'),
            func.avg(SearchQuery.result_count).label('avg_results'),
            func.avg(SearchQuery.query_time_ms).label('avg_query_time')
        ).filter(
            SearchQuery.created_at >= since
        ).group_by(
            func.date(SearchQuery.created_at)
        ).order_by(
            'date'
        ).all()
        
        return [
            {
                "date": row.date.isoformat(),
                "total_searches": row.total_searches,
                "unique_users": row.unique_users,
                "avg_results": round(row.avg_results, 1) if row.avg_results else 0,
                "avg_query_time_ms": round(row.avg_query_time, 0) if row.avg_query_time else 0
            }
            for row in results
        ]
    
    def get_query_patterns(
        self,
        days: int = 7
    ) -> Dict[str, Any]:
        """
        Analyze query patterns and trends.
        
        Args:
            days: Look back period
        
        Returns:
            Pattern analysis
        """
        since = datetime.utcnow() - timedelta(days=days)
        
        # Get all queries
        queries = self.db.query(SearchQuery.query).filter(
            SearchQuery.created_at >= since
        ).all()
        
        query_texts = [q.query.lower() for q in queries]
        
        # Extract common words (excluding stop words)
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with'}
        
        words = []
        for query in query_texts:
            words.extend([w for w in query.split() if w not in stop_words and len(w) > 2])
        
        # Count common words
        word_counts = Counter(words)
        common_words = [
            {"word": word, "count": count}
            for word, count in word_counts.most_common(20)
        ]
        
        # Average query length
        avg_length = sum(len(q.split()) for q in query_texts) / len(query_texts) if query_texts else 0
        
        return {
            "common_words": common_words,
            "avg_query_length_words": round(avg_length, 1),
            "total_queries_analyzed": len(query_texts)
        }
    
    def aggregate_daily_metrics(self, date: datetime) -> None:
        """
        Aggregate metrics for a specific date.
        
        Called by Celery task once per day.
        
        Args:
            date: Date to aggregate
        """
        start_of_day = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)
        
        # Get metrics for the day
        metrics = self.get_search_metrics(start_of_day, end_of_day)
        
        # Get popular queries
        popular = self.get_popular_queries(days=1, limit=10)
        
        # Create or update SearchMetrics record
        metric_record = self.db.query(SearchMetrics).filter(
            func.date(SearchMetrics.date) == date.date()
        ).first()
        
        if not metric_record:
            metric_record = SearchMetrics(
                id=str(uuid4()),
                date=start_of_day
            )
            self.db.add(metric_record)
        
        # Update metrics
        metric_record.total_searches = metrics["volume"]["total_searches"]
        metric_record.unique_users = metrics["volume"]["unique_users"]
        metric_record.avg_results_per_query = int(metrics["volume"]["avg_results_per_query"])
        metric_record.avg_query_time_ms = int(metrics["performance"]["avg_query_time_ms"])
        metric_record.p95_query_time_ms = int(metrics["performance"]["p95_query_time_ms"])
        metric_record.zero_result_count = metrics["engagement"]["zero_result_count"]
        metric_record.click_through_rate = int(metrics["engagement"]["click_through_rate"] * 100)
        metric_record.popular_queries = [q["query"] for q in popular[:10]]
        
        self.db.commit()
