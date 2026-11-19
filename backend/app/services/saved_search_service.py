"""
Saved Search Service for managing user searches, alerts, and schedules.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from uuid import uuid4
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models.search import SavedSearch, SearchAlert
from app.services.search_service import SearchService


class SavedSearchService:
    """
    Manage saved searches, alerts, and scheduled searches.
    
    Features:
    - Save/load/delete searches
    - Create alerts (instant, daily, weekly)
    - Schedule recurring searches
    - Share searches with team
    - Track search performance
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.search_service = SearchService(db)
    
    def save_search(
        self,
        user_id: str,
        name: str,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        is_public: bool = False,
        alert_enabled: bool = False,
        alert_frequency: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Save a search query for future use.
        
        Args:
            user_id: User UUID
            name: Friendly name for the search
            query: Search query string
            filters: Filter dictionary
            is_public: Whether search is shared with team
            alert_enabled: Enable alerts for new results
            alert_frequency: 'instant', 'daily', 'weekly'
        
        Returns:
            Saved search details
        """
        # Create saved search
        saved_search = SavedSearch(
            id=str(uuid4()),
            user_id=user_id,
            name=name,
            query=query,
            filters=filters or {},
            is_public=is_public,
            alert_enabled=alert_enabled,
            alert_frequency=alert_frequency,
            created_at=datetime.utcnow(),
            last_run=None,
            result_count=0
        )
        
        self.db.add(saved_search)
        self.db.commit()
        self.db.refresh(saved_search)
        
        return self._format_saved_search(saved_search)
    
    def get_saved_search(
        self,
        search_id: str,
        user_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get a saved search by ID.
        
        Args:
            search_id: Saved search UUID
            user_id: User UUID (for permission check)
        
        Returns:
            Saved search details or None
        """
        saved_search = self.db.query(SavedSearch).filter(
            SavedSearch.id == search_id,
            or_(
                SavedSearch.user_id == user_id,
                SavedSearch.is_public == True
            )
        ).first()
        
        if not saved_search:
            return None
        
        return self._format_saved_search(saved_search)
    
    def list_saved_searches(
        self,
        user_id: str,
        include_public: bool = True
    ) -> List[Dict[str, Any]]:
        """
        List all saved searches for a user.
        
        Args:
            user_id: User UUID
            include_public: Include public/shared searches
        
        Returns:
            List of saved searches
        """
        query = self.db.query(SavedSearch)
        
        if include_public:
            query = query.filter(
                or_(
                    SavedSearch.user_id == user_id,
                    SavedSearch.is_public == True
                )
            )
        else:
            query = query.filter(SavedSearch.user_id == user_id)
        
        query = query.order_by(SavedSearch.created_at.desc())
        
        saved_searches = query.all()
        
        return [self._format_saved_search(s) for s in saved_searches]
    
    def update_saved_search(
        self,
        search_id: str,
        user_id: str,
        updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Update a saved search.
        
        Args:
            search_id: Saved search UUID
            user_id: User UUID (for permission check)
            updates: Dictionary of fields to update
        
        Returns:
            Updated saved search or None
        """
        saved_search = self.db.query(SavedSearch).filter(
            SavedSearch.id == search_id,
            SavedSearch.user_id == user_id
        ).first()
        
        if not saved_search:
            return None
        
        # Update allowed fields
        allowed_fields = [
            'name', 'query', 'filters', 'is_public',
            'alert_enabled', 'alert_frequency'
        ]
        
        for field in allowed_fields:
            if field in updates:
                setattr(saved_search, field, updates[field])
        
        saved_search.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(saved_search)
        
        return self._format_saved_search(saved_search)
    
    def delete_saved_search(
        self,
        search_id: str,
        user_id: str
    ) -> bool:
        """
        Delete a saved search.
        
        Args:
            search_id: Saved search UUID
            user_id: User UUID (for permission check)
        
        Returns:
            True if deleted, False if not found
        """
        saved_search = self.db.query(SavedSearch).filter(
            SavedSearch.id == search_id,
            SavedSearch.user_id == user_id
        ).first()
        
        if not saved_search:
            return False
        
        self.db.delete(saved_search)
        self.db.commit()
        
        return True
    
    def execute_saved_search(
        self,
        search_id: str,
        user_id: str,
        limit: int = 20,
        offset: int = 0
    ) -> Optional[Dict[str, Any]]:
        """
        Execute a saved search and return results.
        
        Updates last_run timestamp and result_count.
        
        Args:
            search_id: Saved search UUID
            user_id: User UUID
            limit: Max results
            offset: Pagination offset
        
        Returns:
            Search results or None
        """
        saved_search = self.db.query(SavedSearch).filter(
            SavedSearch.id == search_id,
            or_(
                SavedSearch.user_id == user_id,
                SavedSearch.is_public == True
            )
        ).first()
        
        if not saved_search:
            return None
        
        # Execute search
        results = self.search_service.search(
            query=saved_search.query,
            filters=saved_search.filters,
            mode="hybrid",
            limit=limit,
            offset=offset,
            user_id=user_id
        )
        
        # Update saved search metadata
        saved_search.last_run = datetime.utcnow()
        saved_search.result_count = results["total"]
        self.db.commit()
        
        return results
    
    def create_alert(
        self,
        search_id: str,
        user_id: str,
        frequency: str = "daily",
        notification_channels: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Create an alert for a saved search.
        
        Args:
            search_id: Saved search UUID
            user_id: User UUID
            frequency: 'instant', 'daily', 'weekly'
            notification_channels: ['email', 'in_app', 'slack']
        
        Returns:
            Alert details
        """
        # Verify saved search exists and belongs to user
        saved_search = self.db.query(SavedSearch).filter(
            SavedSearch.id == search_id,
            SavedSearch.user_id == user_id
        ).first()
        
        if not saved_search:
            raise ValueError("Saved search not found")
        
        # Create alert
        alert = SearchAlert(
            id=str(uuid4()),
            saved_search_id=search_id,
            user_id=user_id,
            frequency=frequency,
            notification_channels=notification_channels or ['in_app'],
            is_active=True,
            last_triggered=None,
            created_at=datetime.utcnow()
        )
        
        self.db.add(alert)
        
        # Update saved search
        saved_search.alert_enabled = True
        saved_search.alert_frequency = frequency
        
        self.db.commit()
        self.db.refresh(alert)
        
        return {
            "id": alert.id,
            "saved_search_id": alert.saved_search_id,
            "frequency": alert.frequency,
            "notification_channels": alert.notification_channels,
            "is_active": alert.is_active,
            "created_at": alert.created_at.isoformat()
        }
    
    def check_alerts(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Check for triggered alerts and send notifications.
        
        Called periodically by Celery task.
        
        Args:
            user_id: Optional user filter
        
        Returns:
            List of triggered alerts
        """
        # Get active alerts
        query = self.db.query(SearchAlert).filter(
            SearchAlert.is_active == True
        )
        
        if user_id:
            query = query.filter(SearchAlert.user_id == user_id)
        
        alerts = query.all()
        
        triggered_alerts = []
        
        for alert in alerts:
            # Check if alert should fire based on frequency
            should_trigger = False
            
            if alert.frequency == 'instant':
                # Always check instant alerts
                should_trigger = True
            elif alert.frequency == 'daily':
                # Check if last triggered was yesterday or earlier
                if not alert.last_triggered:
                    should_trigger = True
                else:
                    hours_since = (datetime.utcnow() - alert.last_triggered).total_seconds() / 3600
                    should_trigger = hours_since >= 24
            elif alert.frequency == 'weekly':
                # Check if last triggered was a week ago
                if not alert.last_triggered:
                    should_trigger = True
                else:
                    days_since = (datetime.utcnow() - alert.last_triggered).days
                    should_trigger = days_since >= 7
            
            if should_trigger:
                # Execute saved search to check for new results
                saved_search = alert.saved_search
                results = self.search_service.search(
                    query=saved_search.query,
                    filters=saved_search.filters,
                    mode="hybrid",
                    limit=10,
                    user_id=alert.user_id
                )
                
                # Check if there are new results
                if results["total"] > 0:
                    triggered_alerts.append({
                        "alert_id": alert.id,
                        "saved_search_name": saved_search.name,
                        "new_results_count": results["total"],
                        "results_preview": results["results"][:3]
                    })
                    
                    # Update last triggered
                    alert.last_triggered = datetime.utcnow()
                    self.db.commit()
        
        return triggered_alerts
    
    def disable_alert(self, search_id: str, user_id: str) -> bool:
        """Disable alert for a saved search."""
        saved_search = self.db.query(SavedSearch).filter(
            SavedSearch.id == search_id,
            SavedSearch.user_id == user_id
        ).first()
        
        if not saved_search:
            return False
        
        saved_search.alert_enabled = False
        
        # Deactivate alert
        alert = self.db.query(SearchAlert).filter(
            SearchAlert.saved_search_id == search_id,
            SearchAlert.user_id == user_id
        ).first()
        
        if alert:
            alert.is_active = False
        
        self.db.commit()
        
        return True
    
    def _format_saved_search(self, saved_search: SavedSearch) -> Dict[str, Any]:
        """Format saved search for API response."""
        return {
            "id": saved_search.id,
            "user_id": saved_search.user_id,
            "name": saved_search.name,
            "query": saved_search.query,
            "filters": saved_search.filters,
            "is_public": saved_search.is_public,
            "alert_enabled": saved_search.alert_enabled,
            "alert_frequency": saved_search.alert_frequency,
            "created_at": saved_search.created_at.isoformat(),
            "last_run": saved_search.last_run.isoformat() if saved_search.last_run else None,
            "result_count": saved_search.result_count
        }
