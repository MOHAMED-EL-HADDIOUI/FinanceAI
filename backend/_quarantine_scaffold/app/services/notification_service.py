"""
Notification Service - Phase 2B Week 5
Core notification logic: creation, batching, rules, digests, @mentions
"""
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
import re
import uuid
import logging

from ..models.notification import (
    Notification,
    NotificationPreference,
    NotificationRule,
    EmailDigest,
    NotificationType,
    NotificationPriority,
    NotificationChannel,
    DigestFrequency
)
from ..models.user import User

logger = logging.getLogger(__name__)


# ============================================================================
# Mention Parser
# ============================================================================

class MentionParser:
    """
    Parse @mentions from text
    Extracts @username mentions and resolves them to user IDs
    """
    
    # Regex pattern for @mentions
    # Matches: @username, @user.name, @user_name, @user-name
    MENTION_PATTERN = re.compile(r'@([\w\.\-]+)')
    
    @classmethod
    def extract_mentions(cls, text: str) -> List[str]:
        """
        Extract all @mention usernames from text
        
        Args:
            text: Text content to parse
        
        Returns:
            List of mentioned usernames (without @)
        """
        if not text:
            return []
        
        matches = cls.MENTION_PATTERN.findall(text)
        # Remove duplicates while preserving order
        seen = set()
        unique_mentions = []
        for mention in matches:
            if mention.lower() not in seen:
                seen.add(mention.lower())
                unique_mentions.append(mention)
        
        return unique_mentions
    
    @classmethod
    def resolve_users(cls, db: Session, mentions: List[str]) -> List[User]:
        """
        Resolve usernames to User objects
        
        Args:
            db: Database session
            mentions: List of usernames
        
        Returns:
            List of resolved User objects
        """
        if not mentions:
            return []
        
        # Query users by email (case-insensitive)
        users = db.query(User).filter(
            func.lower(User.email).in_([m.lower() for m in mentions])
        ).all()
        
        return users
    
    @classmethod
    def validate_mention(cls, db: Session, username: str) -> bool:
        """
        Check if a username exists
        
        Args:
            db: Database session
            username: Username to validate
        
        Returns:
            True if user exists, False otherwise
        """
        user = db.query(User).filter(
            func.lower(User.email) == username.lower()
        ).first()
        
        return user is not None


# ============================================================================
# Notification Batcher
# ============================================================================

class NotificationBatcher:
    """
    Batch and deduplicate notifications
    Collects notifications over a time window and flushes as a batch
    """
    
    def __init__(self, batch_interval_minutes: int = 5):
        """
        Initialize batcher
        
        Args:
            batch_interval_minutes: How long to collect before flushing
        """
        self.batch_interval = timedelta(minutes=batch_interval_minutes)
        self.pending_notifications: List[Dict[str, Any]] = []
        self.last_flush = datetime.utcnow()
    
    def add_notification(self, notification: Dict[str, Any]) -> None:
        """
        Add notification to batch
        
        Args:
            notification: Notification data dict
        """
        self.pending_notifications.append(notification)
    
    def should_flush(self) -> bool:
        """Check if batch should be flushed"""
        return datetime.utcnow() - self.last_flush >= self.batch_interval
    
    def deduplicate(self, notifications: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Remove duplicate notifications
        Duplicates = same user_id + type + link within batch window
        
        Args:
            notifications: List of notification dicts
        
        Returns:
            Deduplicated list (keeps first occurrence)
        """
        seen = set()
        unique = []
        
        for notif in notifications:
            # Create dedup key
            key = (
                notif["user_id"],
                notif["type"],
                notif.get("link", "")
            )
            
            if key not in seen:
                seen.add(key)
                unique.append(notif)
        
        return unique
    
    def group_by_user(self, notifications: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Group notifications by user_id
        
        Args:
            notifications: List of notification dicts
        
        Returns:
            Dict mapping user_id to list of notifications
        """
        grouped = {}
        for notif in notifications:
            user_id = notif["user_id"]
            if user_id not in grouped:
                grouped[user_id] = []
            grouped[user_id].append(notif)
        
        return grouped
    
    def flush_batch(self) -> List[Dict[str, Any]]:
        """
        Flush pending notifications
        
        Returns:
            Deduplicated, grouped notifications ready for saving
        """
        if not self.pending_notifications:
            return []
        
        # Deduplicate
        unique_notifications = self.deduplicate(self.pending_notifications)
        
        # Clear pending
        self.pending_notifications = []
        self.last_flush = datetime.utcnow()
        
        return unique_notifications


# ============================================================================
# Rule Engine
# ============================================================================

class RuleEngine:
    """
    Evaluate custom notification rules
    Matches events against user-defined triggers and applies actions
    """
    
    @staticmethod
    def evaluate_rule(rule: NotificationRule, context: Dict[str, Any]) -> bool:
        """
        Check if rule matches context
        
        Args:
            rule: NotificationRule object
            context: Event context dict
        
        Returns:
            True if rule matches, False otherwise
        """
        if not rule.enabled:
            return False
        
        # Check trigger conditions
        trigger = rule.trigger
        for key, value in trigger.items():
            if key not in context:
                return False
            
            if isinstance(value, list):
                # List: any value matches
                if context[key] not in value:
                    return False
            else:
                # Exact match
                if context[key] != value:
                    return False
        
        # Check filters (exclusion rules)
        filters = rule.filters
        for key, value in filters.items():
            if key.startswith("exclude_"):
                field = key.replace("exclude_", "")
                if field in context:
                    if isinstance(value, list):
                        if context[field] in value:
                            return False
                    elif context[field] == value:
                        return False
            
            elif key == "time_window":
                # Time-based filtering
                now = datetime.utcnow().time()
                start = datetime.strptime(value["start"], "%H:%M").time()
                end = datetime.strptime(value["end"], "%H:%M").time()
                
                if start < end:
                    if not (start <= now <= end):
                        return False
                else:
                    # Overnight window
                    if not (now >= start or now <= end):
                        return False
        
        return True
    
    @staticmethod
    def apply_actions(rule: NotificationRule, notification: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply rule actions to notification
        
        Args:
            rule: NotificationRule object
            notification: Notification data dict
        
        Returns:
            Modified notification dict
        """
        modified = notification.copy()
        actions = rule.actions
        
        # Priority override
        if rule.priority_override:
            modified["priority"] = rule.priority_override.value
        
        # Message template
        if "message_template" in actions:
            template = actions["message_template"]
            try:
                metadata = notification.get("metadata", {})
                modified["message"] = template.format(**metadata)
            except KeyError:
                # Template variables missing, keep original message
                pass
        
        # Channel override
        if "channel" in actions:
            modified["channel"] = actions["channel"]
        
        # Add tags to metadata
        if "add_tags" in actions:
            modified.setdefault("metadata", {})
            modified["metadata"].setdefault("tags", [])
            modified["metadata"]["tags"].extend(actions["add_tags"])
        
        # Add rule ID to metadata for tracking
        modified.setdefault("metadata", {})
        modified["metadata"]["rule_id"] = str(rule.id)
        
        return modified


# ============================================================================
# Digest Generator
# ============================================================================

class DigestGenerator:
    """
    Generate email digests
    Selects top notifications and renders HTML email
    """
    
    @staticmethod
    def calculate_priority_score(notification: Notification) -> float:
        """
        Calculate priority score for notification
        Used to rank notifications in digest
        
        Args:
            notification: Notification object
        
        Returns:
            Priority score (higher = more important)
        """
        # Base score from priority
        priority_scores = {
            NotificationPriority.URGENT: 100.0,
            NotificationPriority.HIGH: 75.0,
            NotificationPriority.NORMAL: 50.0,
            NotificationPriority.LOW: 25.0
        }
        score = priority_scores.get(notification.priority, 50.0)
        
        # Boost for mentions (always important)
        if notification.type == NotificationType.MENTION:
            score += 25.0
        
        # Recency bonus (newer = higher score)
        age_hours = (datetime.utcnow() - notification.created_at).total_seconds() / 3600
        recency_bonus = max(0, 25.0 - age_hours)  # Max 25 points for < 1 hour old
        score += recency_bonus
        
        # Boost for unread
        if not notification.is_read:
            score += 10.0
        
        return score
    
    @staticmethod
    def select_top_notifications(
        notifications: List[Notification],
        limit: int = 10
    ) -> List[Notification]:
        """
        Select top N notifications for digest
        
        Args:
            notifications: List of notifications
            limit: How many to include
        
        Returns:
            Top N notifications sorted by priority score
        """
        if not notifications:
            return []
        
        # Calculate scores
        scored = [(n, DigestGenerator.calculate_priority_score(n)) for n in notifications]
        
        # Sort by score (descending)
        scored.sort(key=lambda x: x[1], reverse=True)
        
        # Take top N
        top_notifications = [n for n, score in scored[:limit]]
        
        return top_notifications
    
    @staticmethod
    def render_html_template(notifications: List[Notification], user: User, frequency: DigestFrequency) -> str:
        """
        Render HTML email template
        
        Args:
            notifications: List of notifications to include
            user: User receiving digest
            frequency: Digest frequency
        
        Returns:
            HTML string
        """
        # Simple HTML template
        # In production, use Jinja2 templates
        
        frequency_labels = {
            DigestFrequency.HOURLY: "Hourly",
            DigestFrequency.DAILY: "Daily",
            DigestFrequency.WEEKLY: "Weekly"
        }
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 600px;
                    margin: 0 auto;
                    padding: 20px;
                }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 30px;
                    border-radius: 10px 10px 0 0;
                    text-align: center;
                }}
                .notification {{
                    border-left: 4px solid #667eea;
                    padding: 15px;
                    margin: 15px 0;
                    background: #f9fafb;
                    border-radius: 5px;
                }}
                .notification.urgent {{
                    border-left-color: #ef4444;
                }}
                .notification.high {{
                    border-left-color: #f59e0b;
                }}
                .notification-title {{
                    font-weight: bold;
                    margin-bottom: 5px;
                }}
                .notification-message {{
                    color: #666;
                }}
                .notification-time {{
                    font-size: 0.875rem;
                    color: #999;
                    margin-top: 5px;
                }}
                .cta {{
                    display: inline-block;
                    background: #667eea;
                    color: white;
                    padding: 12px 24px;
                    text-decoration: none;
                    border-radius: 5px;
                    margin: 20px 0;
                }}
                .footer {{
                    text-align: center;
                    color: #999;
                    font-size: 0.875rem;
                    margin-top: 30px;
                    padding-top: 20px;
                    border-top: 1px solid #eee;
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>📬 Your {frequency_labels.get(frequency, 'Daily')} Digest</h1>
                <p>Hi {user.email}, here's what happened recently.</p>
            </div>
            
            <div class="content">
        """
        
        # Add notifications
        for notif in notifications:
            priority_class = notif.priority.value if notif.priority in [NotificationPriority.URGENT, NotificationPriority.HIGH] else ""
            time_ago = DigestGenerator._time_ago(notif.created_at)
            
            html += f"""
                <div class="notification {priority_class}">
                    <div class="notification-title">{notif.title}</div>
                    <div class="notification-message">{notif.message}</div>
                    <div class="notification-time">{time_ago}</div>
                </div>
            """
        
        html += """
            </div>
            
            <div style="text-align: center;">
                <a href="https://financeai.app/notifications" class="cta">View All Notifications</a>
            </div>
            
            <div class="footer">
                <p>You're receiving this because you opted for email digests.</p>
                <p><a href="https://financeai.app/settings/notifications">Update preferences</a></p>
            </div>
            
            <!-- Tracking pixel -->
            <img src="https://financeai.app/api/digests/{uuid.uuid4()}/track" width="1" height="1" alt="" />
        </body>
        </html>
        """
        
        return html
    
    @staticmethod
    def _time_ago(dt: datetime) -> str:
        """Convert datetime to human-readable time ago"""
        delta = datetime.utcnow() - dt
        
        if delta.days > 0:
            return f"{delta.days}d ago"
        elif delta.seconds >= 3600:
            hours = delta.seconds // 3600
            return f"{hours}h ago"
        elif delta.seconds >= 60:
            minutes = delta.seconds // 60
            return f"{minutes}m ago"
        else:
            return "just now"


# ============================================================================
# Notification Service
# ============================================================================

class NotificationService:
    """
    Main notification orchestrator
    Handles creation, batching, rules, preferences, and delivery
    """
    
    def __init__(self, db: Session):
        """
        Initialize service
        
        Args:
            db: Database session
        """
        self.db = db
        self.batcher = NotificationBatcher(batch_interval_minutes=5)
    
    # ========================================================================
    # Notification CRUD
    # ========================================================================
    
    def create(
        self,
        user_id: str,
        type: NotificationType,
        title: str,
        message: str,
        link: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        priority: NotificationPriority = NotificationPriority.NORMAL
    ) -> Notification:
        """
        Create a single notification
        
        Args:
            user_id: User ID
            type: Notification type
            title: Title (200 chars max)
            message: Message content
            link: Optional link to resource
            metadata: Optional metadata dict
            priority: Priority level
        
        Returns:
            Created Notification object
        """
        # Check user preferences
        preference = self.get_preferences(user_id, type)
        if preference and not preference.enabled:
            logger.info(f"Notification skipped - user {user_id} disabled {type}")
            return None
        
        if preference and preference.is_quiet_hours():
            logger.info(f"Notification queued - user {user_id} in quiet hours")
            # Queue for digest instead of immediate delivery
            # (Not implemented in this version)
        
        # Create notification
        notification = Notification(
            user_id=user_id,
            type=type,
            title=title,
            message=message,
            link=link,
            metadata=metadata or {},
            priority=priority
        )
        
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        
        logger.info(f"Notification created: {notification.id} for user {user_id}")
        
        return notification
    
    def create_mention(
        self,
        user_id: str,
        mentioned_by: str,
        document_id: Optional[str] = None,
        comment_id: Optional[str] = None,
        text: Optional[str] = None
    ) -> Notification:
        """
        Create @mention notification
        
        Args:
            user_id: User being mentioned
            mentioned_by: User who mentioned
            document_id: Optional document ID
            comment_id: Optional comment ID
            text: Optional comment text
        
        Returns:
            Created Notification object
        """
        title = f"@{mentioned_by} mentioned you"
        message = text[:200] if text else "You were mentioned in a comment"
        
        link = None
        if document_id and comment_id:
            link = f"/documents/{document_id}#comment-{comment_id}"
        elif document_id:
            link = f"/documents/{document_id}"
        
        metadata = {
            "mentioned_by": mentioned_by,
            "document_id": document_id,
            "comment_id": comment_id
        }
        
        return self.create(
            user_id=user_id,
            type=NotificationType.MENTION,
            title=title,
            message=message,
            link=link,
            metadata=metadata,
            priority=NotificationPriority.HIGH  # Mentions are always important
        )
    
    def create_batch(self, notifications: List[Dict[str, Any]]) -> List[Notification]:
        """
        Create multiple notifications in batch
        
        Args:
            notifications: List of notification data dicts
        
        Returns:
            List of created Notification objects
        """
        created = []
        
        for notif_data in notifications:
            notif = self.create(**notif_data)
            if notif:
                created.append(notif)
        
        return created
    
    def get_unread(
        self,
        user_id: str,
        limit: int = 20,
        offset: int = 0
    ) -> Tuple[List[Notification], int]:
        """
        Get user's unread notifications
        
        Args:
            user_id: User ID
            limit: Results per page
            offset: Pagination offset
        
        Returns:
            Tuple of (notifications, total_count)
        """
        query = self.db.query(Notification).filter(
            and_(
                Notification.user_id == user_id,
                Notification.read_at.is_(None)
            )
        ).order_by(desc(Notification.created_at))
        
        total = query.count()
        notifications = query.limit(limit).offset(offset).all()
        
        return notifications, total
    
    def get_all(
        self,
        user_id: str,
        limit: int = 20,
        offset: int = 0,
        unread_only: bool = False,
        type_filter: Optional[List[NotificationType]] = None
    ) -> Tuple[List[Notification], int]:
        """
        Get user's notifications with filters
        
        Args:
            user_id: User ID
            limit: Results per page
            offset: Pagination offset
            unread_only: Only unread
            type_filter: Filter by types
        
        Returns:
            Tuple of (notifications, total_count)
        """
        query = self.db.query(Notification).filter(
            Notification.user_id == user_id
        )
        
        if unread_only:
            query = query.filter(Notification.read_at.is_(None))
        
        if type_filter:
            query = query.filter(Notification.type.in_(type_filter))
        
        query = query.order_by(desc(Notification.created_at))
        
        total = query.count()
        notifications = query.limit(limit).offset(offset).all()
        
        return notifications, total
    
    def mark_read(self, notification_id: uuid.UUID, user_id: str) -> Optional[Notification]:
        """
        Mark notification as read
        
        Args:
            notification_id: Notification ID
            user_id: User ID (for authorization)
        
        Returns:
            Updated Notification object or None
        """
        notification = self.db.query(Notification).filter(
            and_(
                Notification.id == notification_id,
                Notification.user_id == user_id
            )
        ).first()
        
        if not notification:
            return None
        
        if not notification.read_at:
            notification.read_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(notification)
        
        return notification
    
    def mark_all_read(self, user_id: str) -> int:
        """
        Mark all notifications as read
        
        Args:
            user_id: User ID
        
        Returns:
            Number of notifications marked
        """
        count = self.db.query(Notification).filter(
            and_(
                Notification.user_id == user_id,
                Notification.read_at.is_(None)
            )
        ).update({"read_at": datetime.utcnow()})
        
        self.db.commit()
        
        return count
    
    def mark_clicked(self, notification_id: uuid.UUID, user_id: str) -> Optional[Notification]:
        """
        Mark notification link as clicked
        
        Args:
            notification_id: Notification ID
            user_id: User ID (for authorization)
        
        Returns:
            Updated Notification object or None
        """
        notification = self.db.query(Notification).filter(
            and_(
                Notification.id == notification_id,
                Notification.user_id == user_id
            )
        ).first()
        
        if not notification:
            return None
        
        if not notification.clicked_at:
            notification.clicked_at = datetime.utcnow()
            # Also mark as read when clicked
            if not notification.read_at:
                notification.read_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(notification)
        
        return notification
    
    def delete(self, notification_id: uuid.UUID, user_id: str) -> bool:
        """
        Delete notification
        
        Args:
            notification_id: Notification ID
            user_id: User ID (for authorization)
        
        Returns:
            True if deleted, False if not found
        """
        notification = self.db.query(Notification).filter(
            and_(
                Notification.id == notification_id,
                Notification.user_id == user_id
            )
        ).first()
        
        if not notification:
            return False
        
        self.db.delete(notification)
        self.db.commit()
        
        return True
    
    # ========================================================================
    # Preferences
    # ========================================================================
    
    def get_preferences(
        self,
        user_id: str,
        type: Optional[NotificationType] = None
    ) -> Optional[NotificationPreference]:
        """
        Get user's notification preferences
        
        Args:
            user_id: User ID
            type: Optional specific notification type
        
        Returns:
            NotificationPreference object or None
        """
        query = self.db.query(NotificationPreference).filter(
            NotificationPreference.user_id == user_id
        )
        
        if type:
            query = query.filter(NotificationPreference.type == type)
        
        return query.first()
    
    def update_preferences(
        self,
        user_id: str,
        type: NotificationType,
        **updates
    ) -> NotificationPreference:
        """
        Update notification preferences
        
        Args:
            user_id: User ID
            type: Notification type
            **updates: Fields to update
        
        Returns:
            Updated NotificationPreference object
        """
        preference = self.get_preferences(user_id, type)
        
        if not preference:
            # Create new preference
            preference = NotificationPreference(
                user_id=user_id,
                type=type,
                **updates
            )
            self.db.add(preference)
        else:
            # Update existing
            for key, value in updates.items():
                if hasattr(preference, key):
                    setattr(preference, key, value)
            preference.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(preference)
        
        return preference
    
    # ========================================================================
    # Analytics & Cleanup
    # ========================================================================
    
    def cleanup_expired(self) -> int:
        """
        Delete expired notifications
        
        Returns:
            Number of notifications deleted
        """
        count = self.db.query(Notification).filter(
            Notification.expires_at < datetime.utcnow()
        ).delete()
        
        self.db.commit()
        
        logger.info(f"Cleaned up {count} expired notifications")
        
        return count
