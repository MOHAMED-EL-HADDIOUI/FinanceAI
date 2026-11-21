"""
Notifications API Router - Phase 2B Week 5
REST endpoints + WebSocket for real-time notifications
"""
from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid
import logging

from ...database import get_db
from ...services.notification_service import NotificationService, MentionParser, DigestGenerator
from ...services.websocket_manager import websocket_manager
from ...models.notification import (
    NotificationType,
    NotificationPriority,
    NotificationChannel,
    DigestFrequency
)
from ...api.dependencies import get_current_user
from ...models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


# ============================================================================
# Request/Response Models (Pydantic)
# ============================================================================

from pydantic import BaseModel, Field

class NotificationCreate(BaseModel):
    """Create notification request"""
    user_id: str
    type: str
    title: str = Field(..., max_length=200)
    message: str
    link: Optional[str] = None
    metadata: Dict[str, Any] = {}
    priority: str = "normal"

class NotificationUpdate(BaseModel):
    """Update notification request"""
    read: Optional[bool] = None

class PreferenceUpdate(BaseModel):
    """Update preferences request"""
    type: str
    channel: Optional[str] = None
    enabled: Optional[bool] = None
    quiet_hours_start: Optional[str] = None  # HH:MM format
    quiet_hours_end: Optional[str] = None
    digest_frequency: Optional[str] = None

class RuleCreate(BaseModel):
    """Create rule request"""
    name: str = Field(..., max_length=100)
    description: Optional[str] = None
    trigger: Dict[str, Any]
    filters: Dict[str, Any] = {}
    actions: Dict[str, Any]
    priority_override: Optional[str] = None
    enabled: bool = True

class RuleUpdate(BaseModel):
    """Update rule request"""
    name: Optional[str] = None
    description: Optional[str] = None
    trigger: Optional[Dict[str, Any]] = None
    filters: Optional[Dict[str, Any]] = None
    actions: Optional[Dict[str, Any]] = None
    priority_override: Optional[str] = None
    enabled: Optional[bool] = None

class MentionNotifyRequest(BaseModel):
    """Create mention notification request"""
    user_id: str
    mentioned_by: str
    document_id: Optional[str] = None
    comment_id: Optional[str] = None
    text: Optional[str] = None


# ============================================================================
# Notification CRUD Endpoints
# ============================================================================

@router.get("")
async def list_notifications(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    unread_only: bool = Query(False),
    type_filter: Optional[str] = Query(None, description="Comma-separated types"),
    priority_filter: Optional[str] = Query(None, description="Comma-separated priorities"),
    since: Optional[datetime] = Query(None, description="Only after this timestamp"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List user's notifications with filters
    
    Query Parameters:
    - limit: Results per page (1-100, default 20)
    - offset: Pagination offset
    - unread_only: Filter unread only
    - type_filter: Comma-separated types (e.g., "mention,comment")
    - priority_filter: Comma-separated priorities (e.g., "high,urgent")
    - since: ISO timestamp (e.g., "2024-01-01T00:00:00Z")
    """
    service = NotificationService(db)
    
    # Parse type filter
    types = None
    if type_filter:
        try:
            types = [NotificationType(t.strip()) for t in type_filter.split(",")]
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Invalid notification type: {e}")
    
    # Get notifications
    notifications, total = service.get_all(
        user_id=current_user.id,
        limit=limit,
        offset=offset,
        unread_only=unread_only,
        type_filter=types
    )
    
    # Filter by timestamp if provided
    if since:
        notifications = [n for n in notifications if n.created_at >= since]
        total = len(notifications)
    
    # Filter by priority if provided
    if priority_filter:
        try:
            priorities = [NotificationPriority(p.strip()) for p in priority_filter.split(",")]
            notifications = [n for n in notifications if n.priority in priorities]
            total = len(notifications)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Invalid priority: {e}")
    
    return {
        "notifications": [n.to_dict() for n in notifications],
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": offset + len(notifications) < total
    }


@router.get("/unread")
async def get_unread_count(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get count of unread notifications"""
    service = NotificationService(db)
    notifications, total = service.get_unread(current_user.id, limit=1)
    
    return {
        "unread_count": total
    }


@router.get("/{notification_id}")
async def get_notification(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get single notification"""
    from ...models.notification import Notification
    
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()
    
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return notification.to_dict()


@router.post("/{notification_id}/read")
async def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark notification as read"""
    service = NotificationService(db)
    notification = service.mark_read(notification_id, current_user.id)
    
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return notification.to_dict()


@router.post("/read-all")
async def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark all notifications as read"""
    service = NotificationService(db)
    count = service.mark_all_read(current_user.id)
    
    return {
        "marked_count": count,
        "message": f"Marked {count} notifications as read"
    }


@router.post("/{notification_id}/click")
async def track_notification_click(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Track notification link click"""
    service = NotificationService(db)
    notification = service.mark_clicked(notification_id, current_user.id)
    
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return notification.to_dict()


@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete notification"""
    service = NotificationService(db)
    deleted = service.delete(notification_id, current_user.id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return {
        "message": "Notification deleted"
    }


# ============================================================================
# Preferences Endpoints
# ============================================================================

@router.get("/preferences")
async def get_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's notification preferences"""
    from ...models.notification import NotificationPreference
    
    preferences = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == current_user.id
    ).all()
    
    return {
        "preferences": [p.to_dict() for p in preferences]
    }


@router.put("/preferences")
async def update_preferences(
    prefs: PreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update notification preferences"""
    service = NotificationService(db)
    
    # Validate type
    try:
        notif_type = NotificationType(prefs.type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid notification type: {prefs.type}")
    
    # Build updates dict
    updates = {}
    if prefs.channel:
        try:
            updates["channel"] = NotificationChannel(prefs.channel)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid channel: {prefs.channel}")
    
    if prefs.enabled is not None:
        updates["enabled"] = prefs.enabled
    
    if prefs.quiet_hours_start:
        try:
            updates["quiet_hours_start"] = datetime.strptime(prefs.quiet_hours_start, "%H:%M")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid time format, use HH:MM")
    
    if prefs.quiet_hours_end:
        try:
            updates["quiet_hours_end"] = datetime.strptime(prefs.quiet_hours_end, "%H:%M")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid time format, use HH:MM")
    
    if prefs.digest_frequency:
        try:
            updates["digest_frequency"] = DigestFrequency(prefs.digest_frequency)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid digest frequency: {prefs.digest_frequency}")
    
    # Update preferences
    preference = service.update_preferences(
        user_id=current_user.id,
        type=notif_type,
        **updates
    )
    
    return preference.to_dict()


@router.post("/preferences/reset")
async def reset_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Reset preferences to defaults"""
    from ...models.notification import NotificationPreference
    
    # Delete all preferences (will use defaults)
    db.query(NotificationPreference).filter(
        NotificationPreference.user_id == current_user.id
    ).delete()
    db.commit()
    
    return {
        "message": "Preferences reset to defaults"
    }


# ============================================================================
# Rules Endpoints
# ============================================================================

@router.get("/rules")
async def list_rules(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List user's notification rules"""
    from ...models.notification import NotificationRule
    
    rules = db.query(NotificationRule).filter(
        NotificationRule.user_id == current_user.id
    ).order_by(NotificationRule.created_at.desc()).all()
    
    return {
        "rules": [r.to_dict() for r in rules]
    }


@router.post("/rules")
async def create_rule(
    rule_data: RuleCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create notification rule"""
    from ...models.notification import NotificationRule
    
    # Validate priority override
    priority_override = None
    if rule_data.priority_override:
        try:
            priority_override = NotificationPriority(rule_data.priority_override)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid priority: {rule_data.priority_override}")
    
    # Create rule
    rule = NotificationRule(
        user_id=current_user.id,
        name=rule_data.name,
        description=rule_data.description,
        trigger=rule_data.trigger,
        filters=rule_data.filters,
        actions=rule_data.actions,
        priority_override=priority_override,
        enabled=rule_data.enabled
    )
    
    db.add(rule)
    db.commit()
    db.refresh(rule)
    
    return rule.to_dict()


@router.get("/rules/{rule_id}")
async def get_rule(
    rule_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get single rule"""
    from ...models.notification import NotificationRule
    
    rule = db.query(NotificationRule).filter(
        NotificationRule.id == rule_id,
        NotificationRule.user_id == current_user.id
    ).first()
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    return rule.to_dict()


@router.put("/rules/{rule_id}")
async def update_rule(
    rule_id: uuid.UUID,
    rule_data: RuleUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update notification rule"""
    from ...models.notification import NotificationRule
    
    rule = db.query(NotificationRule).filter(
        NotificationRule.id == rule_id,
        NotificationRule.user_id == current_user.id
    ).first()
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    # Update fields
    if rule_data.name:
        rule.name = rule_data.name
    if rule_data.description is not None:
        rule.description = rule_data.description
    if rule_data.trigger:
        rule.trigger = rule_data.trigger
    if rule_data.filters is not None:
        rule.filters = rule_data.filters
    if rule_data.actions:
        rule.actions = rule_data.actions
    if rule_data.priority_override:
        try:
            rule.priority_override = NotificationPriority(rule_data.priority_override)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid priority: {rule_data.priority_override}")
    if rule_data.enabled is not None:
        rule.enabled = rule_data.enabled
    
    rule.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(rule)
    
    return rule.to_dict()


@router.delete("/rules/{rule_id}")
async def delete_rule(
    rule_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete notification rule"""
    from ...models.notification import NotificationRule
    
    rule = db.query(NotificationRule).filter(
        NotificationRule.id == rule_id,
        NotificationRule.user_id == current_user.id
    ).first()
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    db.delete(rule)
    db.commit()
    
    return {
        "message": "Rule deleted"
    }


@router.post("/rules/{rule_id}/test")
async def test_rule(
    rule_id: uuid.UUID,
    context: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Test rule with sample context"""
    from ...models.notification import NotificationRule
    from ...services.notification_service import RuleEngine
    
    rule = db.query(NotificationRule).filter(
        NotificationRule.id == rule_id,
        NotificationRule.user_id == current_user.id
    ).first()
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    # Test if rule matches
    matches = RuleEngine.evaluate_rule(rule, context)
    
    # If matches, show what actions would be applied
    result = {
        "matches": matches
    }
    
    if matches:
        sample_notification = {
            "user_id": current_user.id,
            "type": context.get("type", "custom"),
            "title": "Test Notification",
            "message": "This is a test",
            "metadata": context
        }
        
        modified = RuleEngine.apply_actions(rule, sample_notification)
        result["modified_notification"] = modified
    
    return result


# ============================================================================
# Digest Endpoints
# ============================================================================

@router.post("/digest/trigger")
async def trigger_digest(
    frequency: str = Query(..., description="daily or weekly"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Manually trigger digest generation"""
    try:
        freq = DigestFrequency(frequency)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid frequency: {frequency}")
    
    # TODO: Implement digest generation and sending
    # This would queue an email job via Celery
    
    return {
        "message": f"{frequency.capitalize()} digest triggered",
        "frequency": frequency,
        "user_id": current_user.id
    }


@router.get("/digest/preview")
async def preview_digest(
    frequency: str = Query("daily", description="daily or weekly"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Preview next digest content"""
    service = NotificationService(db)
    
    # Get unread notifications
    notifications, _ = service.get_unread(current_user.id, limit=100)
    
    # Select top notifications for digest
    limit = 10 if frequency == "daily" else 20
    top_notifications = DigestGenerator.select_top_notifications(notifications, limit=limit)
    
    return {
        "preview": {
            "frequency": frequency,
            "notification_count": len(top_notifications),
            "notifications": [n.to_dict() for n in top_notifications]
        }
    }


@router.get("/digest/history")
async def digest_history(
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get past email digests"""
    from ...models.notification import EmailDigest
    
    digests = db.query(EmailDigest).filter(
        EmailDigest.user_id == current_user.id
    ).order_by(EmailDigest.created_at.desc()).limit(limit).all()
    
    return {
        "digests": [d.to_dict() for d in digests]
    }


# ============================================================================
# Analytics Endpoints
# ============================================================================

@router.get("/analytics/summary")
async def analytics_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get notification analytics summary"""
    from ...models.notification import Notification
    from sqlalchemy import func
    
    # Total counts
    total = db.query(func.count(Notification.id)).filter(
        Notification.user_id == current_user.id
    ).scalar()
    
    unread = db.query(func.count(Notification.id)).filter(
        Notification.user_id == current_user.id,
        Notification.read_at.is_(None)
    ).scalar()
    
    # Counts by type
    by_type = db.query(
        Notification.type,
        func.count(Notification.id)
    ).filter(
        Notification.user_id == current_user.id
    ).group_by(Notification.type).all()
    
    # Counts by priority
    by_priority = db.query(
        Notification.priority,
        func.count(Notification.id)
    ).filter(
        Notification.user_id == current_user.id
    ).group_by(Notification.priority).all()
    
    return {
        "total": total,
        "unread": unread,
        "read": total - unread,
        "by_type": {t: c for t, c in by_type},
        "by_priority": {p: c for p, c in by_priority}
    }


@router.get("/analytics/engagement")
async def analytics_engagement(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get engagement metrics (open/click rates)"""
    from ...models.notification import Notification
    from sqlalchemy import func
    
    # Read rate
    total = db.query(func.count(Notification.id)).filter(
        Notification.user_id == current_user.id
    ).scalar()
    
    read_count = db.query(func.count(Notification.id)).filter(
        Notification.user_id == current_user.id,
        Notification.read_at.isnot(None)
    ).scalar()
    
    clicked_count = db.query(func.count(Notification.id)).filter(
        Notification.user_id == current_user.id,
        Notification.clicked_at.isnot(None)
    ).scalar()
    
    read_rate = (read_count / total * 100) if total > 0 else 0
    click_rate = (clicked_count / total * 100) if total > 0 else 0
    
    return {
        "total_notifications": total,
        "read_count": read_count,
        "clicked_count": clicked_count,
        "read_rate": round(read_rate, 2),
        "click_rate": round(click_rate, 2)
    }


@router.get("/analytics/types")
async def analytics_by_type(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get breakdown by notification type"""
    from ...models.notification import Notification
    from sqlalchemy import func, case
    
    # Count and read rate by type
    results = db.query(
        Notification.type,
        func.count(Notification.id).label("total"),
        func.sum(
            case([(Notification.read_at.isnot(None), 1)], else_=0)
        ).label("read_count")
    ).filter(
        Notification.user_id == current_user.id
    ).group_by(Notification.type).all()
    
    breakdown = []
    for type_val, total, read_count in results:
        read_rate = (read_count / total * 100) if total > 0 else 0
        breakdown.append({
            "type": type_val,
            "total": total,
            "read_count": read_count,
            "unread_count": total - read_count,
            "read_rate": round(read_rate, 2)
        })
    
    return {
        "breakdown": breakdown
    }


# ============================================================================
# Mentions Endpoints
# ============================================================================

@router.get("/mentions/users")
async def autocomplete_users(
    query: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Autocomplete users for @mentions"""
    # Search users by email prefix
    users = db.query(User).filter(
        User.email.ilike(f"{query}%")
    ).limit(limit).all()
    
    return {
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "display_name": u.email.split("@")[0]
            }
            for u in users
        ]
    }


@router.post("/mentions/notify")
async def create_mention_notification(
    mention_data: MentionNotifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create notification for @mention"""
    service = NotificationService(db)
    
    notification = service.create_mention(
        user_id=mention_data.user_id,
        mentioned_by=mention_data.mentioned_by,
        document_id=mention_data.document_id,
        comment_id=mention_data.comment_id,
        text=mention_data.text
    )
    
    if not notification:
        raise HTTPException(status_code=400, detail="Failed to create mention notification")
    
    # Send via WebSocket if connected
    await websocket_manager.send_notification(
        user_id=mention_data.user_id,
        notification=notification.to_dict()
    )
    
    return notification.to_dict()


# ============================================================================
# WebSocket Endpoint
# ============================================================================

@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT authentication token")
):
    """
    WebSocket connection for real-time notifications
    
    Query Parameters:
    - token: JWT token for authentication
    
    Messages (server -> client):
    - {"type": "connection", "status": "connected", ...}
    - {"type": "notification", "data": {...}, "timestamp": "..."}
    - {"type": "ping", "timestamp": "..."}
    
    Messages (client -> server):
    - {"type": "pong"}
    - {"type": "subscribe", "room": "team:123"}
    - {"type": "unsubscribe", "room": "team:123"}
    """
    # TODO: Verify JWT token
    # For now, extract user_id from token (simplified)
    user_id = "mock_user"  # Replace with actual JWT verification
    
    await websocket_manager.connect(user_id, websocket)
    
    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_json()
            
            message_type = data.get("type")
            
            if message_type == "pong":
                # Heartbeat response
                pass
            
            elif message_type == "subscribe":
                # Subscribe to room
                room = data.get("room")
                if room:
                    websocket_manager.join_room(user_id, room)
            
            elif message_type == "unsubscribe":
                # Unsubscribe from room
                room = data.get("room")
                if room:
                    websocket_manager.leave_room(user_id, room)
            
    except WebSocketDisconnect:
        await websocket_manager.disconnect(user_id, websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket_manager.disconnect(user_id, websocket)
