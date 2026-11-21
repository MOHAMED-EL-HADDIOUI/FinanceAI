"""
Notification Models - Phase 2B Week 5
Smart notifications, alerts, email digests, custom rules
"""
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from sqlalchemy import (
    Column, String, Text, Boolean, DateTime, Enum as SQLEnum,
    Integer, ARRAY, Index, CheckConstraint, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import enum
import uuid

from ..database import Base


# ============================================================================
# Enums
# ============================================================================

class NotificationType(str, enum.Enum):
    """Notification type categories"""
    MENTION = "mention"           # @username mentions
    COMMENT = "comment"           # New comments
    DOCUMENT = "document"         # Document changes
    VERSION = "version"           # Version updates
    INSIGHT = "insight"           # AI insights
    SEARCH = "search"             # Saved search results
    TEAM = "team"                 # Team invites/changes
    SYSTEM = "system"             # System announcements
    CUSTOM = "custom"             # Custom rule triggers


class NotificationPriority(str, enum.Enum):
    """Notification priority levels"""
    LOW = "low"                   # Informational
    NORMAL = "normal"             # Default
    HIGH = "high"                 # Important
    URGENT = "urgent"             # Requires immediate attention


class NotificationChannel(str, enum.Enum):
    """Delivery channels"""
    WEB = "web"                   # In-app only
    EMAIL = "email"               # Email only
    BOTH = "both"                 # Web + Email
    NONE = "none"                 # Disabled


class DigestFrequency(str, enum.Enum):
    """Email digest frequency"""
    REALTIME = "realtime"         # Immediate (no batching)
    HOURLY = "hourly"             # Every hour
    DAILY = "daily"               # Once per day (6 AM)
    WEEKLY = "weekly"             # Once per week (Monday 9 AM)


# ============================================================================
# Models
# ============================================================================

class Notification(Base):
    """
    Core notification model
    Stores individual notifications for users
    """
    __tablename__ = "notifications"

    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # User Association
    user_id = Column(String(255), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Content
    type = Column(SQLEnum(NotificationType), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    link = Column(String(500))  # URL to relevant resource

    # Metadata (flexible JSON for type-specific data)
    metadata = Column(JSONB, nullable=False, default=dict)
    # Example metadata:
    # {
    #   "document_id": "abc123",
    #   "comment_id": "def456",
    #   "mentioned_by": "user@example.com",
    #   "team_id": "team123",
    #   "rule_id": "rule456"
    # }

    # Priority
    priority = Column(
        SQLEnum(NotificationPriority),
        nullable=False,
        default=NotificationPriority.NORMAL,
        index=True
    )

    # State Tracking
    read_at = Column(DateTime, nullable=True)          # When user read it
    clicked_at = Column(DateTime, nullable=True)       # When user clicked link
    delivered_at = Column(DateTime, nullable=False, default=datetime.utcnow)  # When sent

    # Lifecycle
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    expires_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.utcnow() + timedelta(days=30)
    )  # Auto-cleanup after 30 days

    # Relationships
    user = relationship("User", back_populates="notifications")

    # Indexes
    __table_args__ = (
        # User's notifications ordered by creation (most common query)
        Index("idx_notifications_user_created", "user_id", "created_at"),

        # Unread notifications query
        Index("idx_notifications_user_read", "user_id", "read_at",
              postgresql_where=(Column("read_at").is_(None))),

        # Filter by type and priority
        Index("idx_notifications_type_priority", "type", "priority", "created_at"),

        # Cleanup expired notifications
        Index("idx_notifications_expires", "expires_at",
              postgresql_where=(Column("expires_at") < datetime.utcnow())),

        # Search metadata (GIN index for JSONB)
        Index("idx_notifications_metadata_gin", "metadata", postgresql_using="gin"),

        # Check constraints
        CheckConstraint("LENGTH(title) > 0", name="ck_notification_title_not_empty"),
        CheckConstraint("LENGTH(message) > 0", name="ck_notification_message_not_empty"),
    )

    def __repr__(self):
        return f"<Notification(id={self.id}, type={self.type}, user={self.user_id}, read={self.read_at is not None})>"

    @property
    def is_read(self) -> bool:
        """Check if notification has been read"""
        return self.read_at is not None

    @property
    def is_clicked(self) -> bool:
        """Check if notification link was clicked"""
        return self.clicked_at is not None

    @property
    def is_expired(self) -> bool:
        """Check if notification has expired"""
        return self.expires_at < datetime.utcnow()

    @property
    def age_minutes(self) -> int:
        """Get notification age in minutes"""
        return int((datetime.utcnow() - self.created_at).total_seconds() / 60)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            "id": str(self.id),
            "user_id": self.user_id,
            "type": self.type.value,
            "title": self.title,
            "message": self.message,
            "link": self.link,
            "metadata": self.metadata,
            "priority": self.priority.value,
            "is_read": self.is_read,
            "is_clicked": self.is_clicked,
            "read_at": self.read_at.isoformat() if self.read_at else None,
            "clicked_at": self.clicked_at.isoformat() if self.clicked_at else None,
            "delivered_at": self.delivered_at.isoformat(),
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "age_minutes": self.age_minutes
        }


class NotificationPreference(Base):
    """
    User notification preferences
    Controls how and when users receive notifications
    """
    __tablename__ = "notification_preferences"

    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # User Association (one preference set per user per type)
    user_id = Column(String(255), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Notification Type
    type = Column(SQLEnum(NotificationType), nullable=False)

    # Delivery Settings
    channel = Column(
        SQLEnum(NotificationChannel),
        nullable=False,
        default=NotificationChannel.BOTH
    )
    enabled = Column(Boolean, nullable=False, default=True)

    # Quiet Hours (no notifications during this time)
    quiet_hours_start = Column(DateTime, nullable=True)  # e.g., 22:00
    quiet_hours_end = Column(DateTime, nullable=True)    # e.g., 08:00

    # Email Digest Settings
    digest_frequency = Column(
        SQLEnum(DigestFrequency),
        nullable=False,
        default=DigestFrequency.DAILY
    )

    # Lifecycle
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="notification_preferences")

    # Indexes
    __table_args__ = (
        # Unique constraint: one preference per user per type
        Index("idx_notification_prefs_user_type", "user_id", "type", unique=True),

        # Query user's enabled preferences
        Index("idx_notification_prefs_user_enabled", "user_id", "enabled"),
    )

    def __repr__(self):
        return f"<NotificationPreference(user={self.user_id}, type={self.type}, channel={self.channel})>"

    def is_quiet_hours(self) -> bool:
        """Check if current time is within quiet hours"""
        if not self.quiet_hours_start or not self.quiet_hours_end:
            return False

        now = datetime.utcnow().time()
        start = self.quiet_hours_start.time()
        end = self.quiet_hours_end.time()

        if start < end:
            # Normal case: e.g., 22:00 - 08:00
            return start <= now <= end
        else:
            # Overnight case: e.g., 08:00 - 22:00 (inverted)
            return now >= start or now <= end

    def should_send(self, channel: NotificationChannel) -> bool:
        """Check if notification should be sent via given channel"""
        if not self.enabled:
            return False

        if self.is_quiet_hours():
            return False

        if self.channel == NotificationChannel.NONE:
            return False

        if self.channel == NotificationChannel.BOTH:
            return True

        return self.channel == channel

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            "id": str(self.id),
            "user_id": self.user_id,
            "type": self.type.value,
            "channel": self.channel.value,
            "enabled": self.enabled,
            "quiet_hours_start": self.quiet_hours_start.isoformat() if self.quiet_hours_start else None,
            "quiet_hours_end": self.quiet_hours_end.isoformat() if self.quiet_hours_end else None,
            "digest_frequency": self.digest_frequency.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


class NotificationRule(Base):
    """
    Custom notification rules
    Allows users to define triggers, filters, and actions
    """
    __tablename__ = "notification_rules"

    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # User Association
    user_id = Column(String(255), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Rule Definition
    name = Column(String(100), nullable=False)
    description = Column(Text)

    # Trigger Conditions (JSONB for flexibility)
    trigger = Column(JSONB, nullable=False)
    # Example trigger:
    # {
    #   "type": "document",
    #   "action": "created",
    #   "folder": "/marketing",
    #   "tags": ["campaign", "launch"]
    # }

    # Filters (additional conditions)
    filters = Column(JSONB, nullable=False, default=dict)
    # Example filters:
    # {
    #   "exclude_authors": ["bot@example.com"],
    #   "time_window": {"start": "09:00", "end": "17:00"},
    #   "min_file_size": 1000000
    # }

    # Actions (what to do when rule matches)
    actions = Column(JSONB, nullable=False)
    # Example actions:
    # {
    #   "send_notification": true,
    #   "priority": "high",
    #   "channel": "email",
    #   "message_template": "New {type} in {folder}",
    #   "add_tags": ["urgent"]
    # }

    # Priority Override
    priority_override = Column(SQLEnum(NotificationPriority), nullable=True)

    # State
    enabled = Column(Boolean, nullable=False, default=True)

    # Lifecycle
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="notification_rules")

    # Indexes
    __table_args__ = (
        # Query user's enabled rules
        Index("idx_notification_rules_user_enabled", "user_id", "enabled"),

        # Search triggers (GIN index for JSONB)
        Index("idx_notification_rules_trigger_gin", "trigger", postgresql_using="gin"),

        # Check constraints
        CheckConstraint("LENGTH(name) > 0", name="ck_rule_name_not_empty"),
    )

    def __repr__(self):
        return f"<NotificationRule(id={self.id}, name={self.name}, user={self.user_id}, enabled={self.enabled})>"

    def matches(self, context: Dict[str, Any]) -> bool:
        """
        Check if this rule matches the given context
        
        Args:
            context: Event context (type, action, metadata, etc.)
        
        Returns:
            True if rule matches, False otherwise
        """
        if not self.enabled:
            return False

        # Check trigger conditions
        for key, value in self.trigger.items():
            if key not in context:
                return False
            if isinstance(value, list):
                if context[key] not in value:
                    return False
            elif context[key] != value:
                return False

        # Check filters
        for key, value in self.filters.items():
            if key.startswith("exclude_"):
                field = key.replace("exclude_", "")
                if field in context and context[field] in value:
                    return False

        return True

    def apply_actions(self, notification: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply rule actions to notification
        
        Args:
            notification: Notification data
        
        Returns:
            Modified notification data
        """
        modified = notification.copy()

        # Apply priority override
        if self.priority_override:
            modified["priority"] = self.priority_override.value

        # Apply message template
        if "message_template" in self.actions:
            template = self.actions["message_template"]
            modified["message"] = template.format(**notification.get("metadata", {}))

        # Apply channel override
        if "channel" in self.actions:
            modified["channel"] = self.actions["channel"]

        # Add tags to metadata
        if "add_tags" in self.actions:
            modified.setdefault("metadata", {})
            modified["metadata"].setdefault("tags", [])
            modified["metadata"]["tags"].extend(self.actions["add_tags"])

        return modified

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            "id": str(self.id),
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "trigger": self.trigger,
            "filters": self.filters,
            "actions": self.actions,
            "priority_override": self.priority_override.value if self.priority_override else None,
            "enabled": self.enabled,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


class EmailDigest(Base):
    """
    Email digest records
    Tracks sent email digests for analytics
    """
    __tablename__ = "email_digests"

    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # User Association
    user_id = Column(String(255), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Digest Settings
    frequency = Column(SQLEnum(DigestFrequency), nullable=False)

    # Content
    notification_ids = Column(ARRAY(UUID(as_uuid=True)), nullable=False)  # UUIDs of included notifications
    subject = Column(String(200), nullable=False)
    html_content = Column(Text, nullable=False)

    # Tracking
    sent_at = Column(DateTime, nullable=True)    # When email was sent
    opened_at = Column(DateTime, nullable=True)  # When user opened email (tracking pixel)

    # Lifecycle
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="email_digests")

    # Indexes
    __table_args__ = (
        # Query user's digests by frequency
        Index("idx_email_digests_user_freq", "user_id", "frequency", "sent_at"),

        # Track sent digests
        Index("idx_email_digests_sent", "sent_at",
              postgresql_where=(Column("sent_at").isnot(None))),

        # Track opened digests
        Index("idx_email_digests_opened", "opened_at",
              postgresql_where=(Column("opened_at").isnot(None))),
    )

    def __repr__(self):
        return f"<EmailDigest(id={self.id}, user={self.user_id}, frequency={self.frequency}, sent={self.sent_at is not None})>"

    @property
    def is_sent(self) -> bool:
        """Check if digest has been sent"""
        return self.sent_at is not None

    @property
    def is_opened(self) -> bool:
        """Check if digest has been opened"""
        return self.opened_at is not None

    @property
    def open_rate(self) -> Optional[float]:
        """Calculate open rate (opened / sent)"""
        if not self.is_sent:
            return None
        return 1.0 if self.is_opened else 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            "id": str(self.id),
            "user_id": self.user_id,
            "frequency": self.frequency.value,
            "notification_count": len(self.notification_ids),
            "notification_ids": [str(nid) for nid in self.notification_ids],
            "subject": self.subject,
            "is_sent": self.is_sent,
            "is_opened": self.is_opened,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "opened_at": self.opened_at.isoformat() if self.opened_at else None,
            "created_at": self.created_at.isoformat(),
            "open_rate": self.open_rate
        }
