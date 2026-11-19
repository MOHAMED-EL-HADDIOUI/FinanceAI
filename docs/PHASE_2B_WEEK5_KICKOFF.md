# Phase 2B Week 5: Smart Notifications & Alerts - Kickoff Document

**Status**: 🚀 ACTIVE (Week 5 of 6)  
**Timeline**: Days 1-7  
**Target**: Real-time notification system with email digests, @mentions, custom rules  
**Revenue Impact**: +$8K MRR (engagement retention feature)

---

## 📋 Executive Summary

### Mission
Build comprehensive notification system enabling real-time alerts, intelligent batching, email digests, and custom notification rules - keeping users engaged and informed without overwhelming them.

### Success Criteria
- ✅ Real-time notifications via WebSocket (<500ms delivery)
- ✅ Email digest system (daily/weekly, respects quiet hours)
- ✅ @mention notifications with autocomplete
- ✅ Custom notification rules (15+ trigger types)
- ✅ User preferences per notification type
- ✅ Batching and deduplication (<5 mins window)
- ✅ Notification analytics and tracking
- ✅ Mobile-optimized notification UI
- ✅ <100ms notification query performance
- ✅ Zero notification loss (persistent delivery)

### Revenue Model
- **Target**: 1,923 users @ $40/month = $76,920 MRR
- **Current Phase Value**: +$8K MRR from engagement retention
- **Key Metrics**: 
  - Notification open rate >40%
  - Email digest open rate >25%
  - @mention response time <2 hours
  - User notification preference customization >60%

---

## 🎯 Goals & Requirements

### Primary Goals
1. **Real-Time Delivery**: WebSocket-based instant notifications
2. **Intelligent Batching**: Group related notifications, prevent spam
3. **Email Digests**: Daily/weekly summaries with smart content selection
4. **@Mention System**: Parse mentions, notify users, enable autocomplete
5. **Custom Rules**: User-defined notification triggers and filters
6. **Preference Management**: Granular control per notification type
7. **Analytics**: Track delivery, opens, clicks, effectiveness

### User Stories

**Story 1: Real-Time Notifications**
- As a team member, I want instant notifications when someone @mentions me
- So I can respond quickly to important messages

**Story 2: Email Digests**
- As a busy user, I want a daily digest of notifications
- So I can catch up without being interrupted constantly

**Story 3: Custom Rules**
- As a power user, I want to create custom notification rules
- So I only get alerted about things that matter to me

**Story 4: Quiet Hours**
- As a professional, I want to set quiet hours for notifications
- So I'm not disturbed outside working hours

**Story 5: @Mention Autocomplete**
- As a comment author, I want autocomplete when typing @mentions
- So I can quickly mention team members

---

## 🏗️ Technical Architecture

### System Components

#### 1. Backend Models (Day 1)
**File**: `backend/app/models/notification.py` (~500 LOC)

```python
# Core Models
class Notification:
    - id: UUID (PK)
    - user_id: String (FK -> users)
    - type: Enum (mention, comment, document, version, insight, custom)
    - title: String (200 chars)
    - message: Text
    - link: String (URL to relevant resource)
    - metadata: JSONB (flexible data)
    - priority: Enum (low, normal, high, urgent)
    - read_at: DateTime (null = unread)
    - clicked_at: DateTime
    - delivered_at: DateTime
    - created_at: DateTime
    - expires_at: DateTime (auto-cleanup)

class NotificationPreference:
    - id: UUID (PK)
    - user_id: String (FK -> users)
    - type: Enum (notification type)
    - channel: Enum (web, email, both, none)
    - enabled: Boolean
    - quiet_hours_start: Time
    - quiet_hours_end: Time
    - digest_frequency: Enum (realtime, hourly, daily, weekly)
    - created_at: DateTime
    - updated_at: DateTime

class NotificationRule:
    - id: UUID (PK)
    - user_id: String (FK -> users)
    - name: String (100 chars)
    - description: Text
    - trigger: JSONB (conditions)
    - filters: JSONB (filter criteria)
    - actions: JSONB (what to do)
    - priority_override: Enum
    - enabled: Boolean
    - created_at: DateTime
    - updated_at: DateTime

class EmailDigest:
    - id: UUID (PK)
    - user_id: String (FK -> users)
    - frequency: Enum (daily, weekly)
    - notification_ids: Array<UUID>
    - subject: String
    - html_content: Text
    - sent_at: DateTime
    - opened_at: DateTime
    - created_at: DateTime
```

**Indexes**:
- `idx_notifications_user_created` on (user_id, created_at DESC)
- `idx_notifications_user_read` on (user_id, read_at) WHERE read_at IS NULL
- `idx_notifications_type_priority` on (type, priority, created_at)
- `idx_notifications_expires` on (expires_at) WHERE expires_at < NOW()
- `idx_notification_prefs_user` on (user_id)
- `idx_notification_rules_user_enabled` on (user_id, enabled)
- `idx_email_digests_user_freq` on (user_id, frequency, sent_at)

#### 2. Database Migration (Day 1)
**File**: `backend/alembic/versions/010_add_notifications.py` (~250 LOC)

Creates 4 tables:
1. `notifications` (11 columns)
2. `notification_preferences` (10 columns)
3. `notification_rules` (9 columns)
4. `email_digests` (8 columns)

Total: 18 indexes (7 regular + 4 partial + 7 composite)

#### 3. Notification Service (Days 2-3)
**File**: `backend/app/services/notification_service.py` (~900 LOC)

**Components**:

```python
class MentionParser:
    """Parse @mentions from text"""
    - extract_mentions(text: str) -> List[Mention]
    - resolve_users(mentions: List[str]) -> List[User]
    - validate_mention(username: str) -> bool

class NotificationBatcher:
    """Batch and deduplicate notifications"""
    - batch_interval: 5 minutes
    - add_notification(notification: Dict) -> None
    - flush_batch() -> List[Notification]
    - deduplicate(notifications: List) -> List
    - group_by_type(notifications: List) -> Dict

class RuleEngine:
    """Evaluate custom notification rules"""
    - evaluate_rule(rule: NotificationRule, context: Dict) -> bool
    - match_conditions(trigger: Dict, context: Dict) -> bool
    - apply_filters(filters: Dict, notification: Dict) -> bool
    - apply_actions(actions: Dict, notification: Dict) -> Dict

class DigestGenerator:
    """Generate email digests"""
    - generate_daily(user_id: str) -> EmailDigest
    - generate_weekly(user_id: str) -> EmailDigest
    - select_top_notifications(notifications: List, limit: int) -> List
    - render_html_template(notifications: List) -> str
    - calculate_priority_score(notification: Dict) -> float

class NotificationService:
    """Main notification orchestrator"""
    - create(user_id, type, title, message, **kwargs) -> Notification
    - create_mention(user_id, mentioned_by, document_id, comment_id) -> Notification
    - create_batch(notifications: List[Dict]) -> List[Notification]
    - get_unread(user_id, limit, offset) -> List[Notification]
    - mark_read(notification_id, user_id) -> Notification
    - mark_all_read(user_id) -> int
    - mark_clicked(notification_id, user_id) -> Notification
    - delete(notification_id, user_id) -> bool
    - get_preferences(user_id) -> NotificationPreference
    - update_preferences(user_id, prefs: Dict) -> NotificationPreference
    - create_rule(user_id, rule: Dict) -> NotificationRule
    - update_rule(rule_id, user_id, rule: Dict) -> NotificationRule
    - delete_rule(rule_id, user_id) -> bool
    - send_digest(user_id, frequency: str) -> EmailDigest
    - cleanup_expired() -> int
```

**Key Features**:
- Real-time notification creation
- Intelligent batching (5-min window)
- Deduplication (same type + link)
- Rule evaluation before delivery
- Preference checking (quiet hours, channels)
- Priority-based sorting
- Email digest generation
- Analytics tracking

#### 4. WebSocket Manager (Day 3)
**File**: `backend/app/services/websocket_manager.py` (~350 LOC)

```python
class WebSocketManager:
    """Manage WebSocket connections for real-time notifications"""
    - active_connections: Dict[str, Set[WebSocket]]
    - connect(user_id: str, websocket: WebSocket) -> None
    - disconnect(user_id: str, websocket: WebSocket) -> None
    - send_notification(user_id: str, notification: Dict) -> None
    - broadcast_to_team(team_id: str, notification: Dict) -> None
    - broadcast_to_document(document_id: str, notification: Dict) -> None
    - ping_connections() -> None  # Health check
    - cleanup_stale_connections() -> int
```

**Features**:
- Connection pooling per user
- Automatic reconnection handling
- Heartbeat ping/pong
- Graceful degradation (fallback to polling)
- Room-based broadcasting (team, document)

#### 5. Notification API (Days 3-4)
**File**: `backend/app/api/routers/notifications.py` (~650 LOC)

**Endpoints**:

```python
# Notification CRUD
GET    /api/notifications              # List notifications (paginated)
GET    /api/notifications/unread       # Count unread
GET    /api/notifications/{id}         # Get notification
POST   /api/notifications/{id}/read    # Mark as read
POST   /api/notifications/read-all     # Mark all read
POST   /api/notifications/{id}/click   # Track click
DELETE /api/notifications/{id}         # Delete notification

# Preferences
GET    /api/notifications/preferences         # Get preferences
PUT    /api/notifications/preferences         # Update preferences
POST   /api/notifications/preferences/reset   # Reset to defaults

# Rules
GET    /api/notifications/rules        # List rules
POST   /api/notifications/rules        # Create rule
GET    /api/notifications/rules/{id}   # Get rule
PUT    /api/notifications/rules/{id}   # Update rule
DELETE /api/notifications/rules/{id}   # Delete rule
POST   /api/notifications/rules/{id}/test  # Test rule with sample data

# Digests
POST   /api/notifications/digest/trigger   # Manually trigger digest
GET    /api/notifications/digest/preview   # Preview next digest
GET    /api/notifications/digest/history   # Past digests

# Analytics
GET    /api/notifications/analytics/summary     # User notification stats
GET    /api/notifications/analytics/engagement  # Open/click rates
GET    /api/notifications/analytics/types       # Breakdown by type

# WebSocket
WS     /api/notifications/ws           # WebSocket connection

# Mentions
GET    /api/notifications/mentions/users      # Autocomplete users for @mentions
POST   /api/notifications/mentions/notify     # Create mention notification
```

**Query Parameters**:
- `?limit=20&offset=0` - Pagination
- `?unread_only=true` - Filter unread
- `?type=mention,comment` - Filter by type
- `?priority=high,urgent` - Filter by priority
- `?since=2024-01-01T00:00:00Z` - Time-based filter

---

### Frontend Architecture (Days 4-6)

#### 1. Notification Hook (Day 4)
**File**: `frontend/src/hooks/useNotifications.ts` (~450 LOC)

```typescript
interface UseNotificationsReturn {
  // State
  notifications: Notification[];
  unreadCount: number;
  isLoading: boolean;
  error: string | null;
  isConnected: boolean;  // WebSocket status
  
  // Actions
  fetchNotifications: (filters?: NotificationFilters) => Promise<void>;
  markAsRead: (id: string) => Promise<void>;
  markAllAsRead: () => Promise<void>;
  trackClick: (id: string) => Promise<void>;
  deleteNotification: (id: string) => Promise<void>;
  
  // Preferences
  preferences: NotificationPreference | null;
  updatePreferences: (prefs: Partial<NotificationPreference>) => Promise<void>;
  
  // Rules
  rules: NotificationRule[];
  createRule: (rule: CreateRuleInput) => Promise<NotificationRule>;
  updateRule: (id: string, rule: UpdateRuleInput) => Promise<NotificationRule>;
  deleteRule: (id: string) => Promise<void>;
  
  // Real-time
  connect: () => void;
  disconnect: () => void;
  
  // Pagination
  hasMore: boolean;
  loadMore: () => Promise<void>;
}
```

**Features**:
- WebSocket connection management
- Auto-reconnect on disconnect
- Optimistic updates
- Real-time notification append
- Sound/desktop notification support
- Local caching

#### 2. NotificationBell Component (Day 4)
**File**: `frontend/src/components/notifications/NotificationBell.tsx` (~250 LOC)

```typescript
interface NotificationBellProps {
  position?: 'header' | 'sidebar';
  maxPreview?: number;
  showCount?: boolean;
  playSound?: boolean;
}
```

**Features**:
- Badge with unread count
- Dropdown with recent notifications
- "Mark all read" button
- Link to full notification center
- Sound on new notification
- Desktop notification permission
- Responsive design

#### 3. NotificationCenter Component (Day 5)
**File**: `frontend/src/components/notifications/NotificationCenter.tsx` (~400 LOC)

**Features**:
- Tabbed view: All / Unread / Mentions / Custom
- Infinite scroll
- Bulk actions (select, mark read, delete)
- Filter by type and priority
- Time grouping (Today, Yesterday, This Week, Older)
- Notification preview cards
- Click tracking
- Empty states

#### 4. NotificationSettings Component (Day 5)
**File**: `frontend/src/components/notifications/NotificationSettings.tsx` (~350 LOC)

**Sections**:
1. **Channels**: Enable/disable web, email, both
2. **Notification Types**: Toggle each type individually
3. **Quiet Hours**: Start/end time picker
4. **Digest Frequency**: Radio buttons (realtime, hourly, daily, weekly)
5. **Custom Rules**: CRUD interface for rules
6. **Preview**: Test notifications

#### 5. RuleBuilder Component (Day 5)
**File**: `frontend/src/components/notifications/RuleBuilder.tsx` (~300 LOC)

**UI**:
```
┌─────────────────────────────────────────┐
│ Rule Name: [Marketing Updates        ] │
│                                         │
│ When:                                   │
│ ┌─────────────────────────────────────┐ │
│ │ [Document] [is created]             │ │
│ │ [in folder] [/marketing]            │ │
│ │ + Add condition                     │ │
│ └─────────────────────────────────────┘ │
│                                         │
│ Then:                                   │
│ ┌─────────────────────────────────────┐ │
│ │ [Send notification]                 │ │
│ │ [Priority: High]                    │ │
│ │ [Channel: Web + Email]              │ │
│ └─────────────────────────────────────┘ │
│                                         │
│ [Test Rule] [Cancel] [Save]            │
└─────────────────────────────────────────┘
```

**Features**:
- Visual rule builder (no code)
- Drag-and-drop conditions
- Condition templates
- Live validation
- Test with sample data
- Import/export rules

#### 6. DigestPreview Component (Day 6)
**File**: `frontend/src/components/notifications/DigestPreview.tsx` (~200 LOC)

**Features**:
- Preview next digest content
- Email HTML rendering
- Notification selection (top priority)
- Send test digest button
- Change frequency inline

#### 7. MentionAutocomplete Component (Day 6)
**File**: `frontend/src/components/notifications/MentionAutocomplete.tsx` (~250 LOC)

**Features**:
- Trigger on "@" character
- Fuzzy search users
- Keyboard navigation (arrow keys, enter, escape)
- Avatar + name display
- Insert mention at cursor
- Support multiple mentions

---

## 📊 Database Schema

### Notifications Table
```sql
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type VARCHAR(50) NOT NULL,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    link VARCHAR(500),
    metadata JSONB DEFAULT '{}',
    priority VARCHAR(20) DEFAULT 'normal',
    read_at TIMESTAMP,
    clicked_at TIMESTAMP,
    delivered_at TIMESTAMP DEFAULT NOW(),
    created_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP DEFAULT NOW() + INTERVAL '30 days'
);

-- Indexes
CREATE INDEX idx_notifications_user_created 
    ON notifications(user_id, created_at DESC);

CREATE INDEX idx_notifications_user_read 
    ON notifications(user_id, read_at) 
    WHERE read_at IS NULL;

CREATE INDEX idx_notifications_type_priority 
    ON notifications(type, priority, created_at);

CREATE INDEX idx_notifications_expires 
    ON notifications(expires_at) 
    WHERE expires_at < NOW();

CREATE INDEX idx_notifications_metadata_gin 
    ON notifications USING gin(metadata);
```

### Notification Preferences Table
```sql
CREATE TABLE notification_preferences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type VARCHAR(50) NOT NULL,
    channel VARCHAR(20) DEFAULT 'both',
    enabled BOOLEAN DEFAULT true,
    quiet_hours_start TIME,
    quiet_hours_end TIME,
    digest_frequency VARCHAR(20) DEFAULT 'daily',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_notification_prefs_user 
    ON notification_preferences(user_id);
```

### Notification Rules Table
```sql
CREATE TABLE notification_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    trigger JSONB NOT NULL,
    filters JSONB DEFAULT '{}',
    actions JSONB NOT NULL,
    priority_override VARCHAR(20),
    enabled BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_notification_rules_user_enabled 
    ON notification_rules(user_id, enabled);
```

### Email Digests Table
```sql
CREATE TABLE email_digests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    frequency VARCHAR(20) NOT NULL,
    notification_ids UUID[] NOT NULL,
    subject VARCHAR(200) NOT NULL,
    html_content TEXT NOT NULL,
    sent_at TIMESTAMP,
    opened_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_email_digests_user_freq 
    ON email_digests(user_id, frequency, sent_at);
```

---

## 🔄 Key Workflows

### Workflow 1: Real-Time Notification Delivery
```
1. Event occurs (comment, mention, document change)
2. NotificationService.create() called
3. Check user preferences (enabled? channel? quiet hours?)
4. Evaluate custom rules (priority override? filters?)
5. Add to batcher (5-min window)
6. Batcher flushes:
   - Deduplicate (same type + link)
   - Group by user
   - Apply final filters
7. For each notification:
   - Save to database
   - If WebSocket connected: send immediately
   - If email channel: queue for digest
8. Track delivery metrics
```

### Workflow 2: @Mention Notification
```
1. User types comment with "@username"
2. Frontend: MentionAutocomplete triggers
3. User selects from dropdown
4. On submit: MentionParser.extract_mentions()
5. Resolve usernames to user IDs
6. For each mentioned user:
   - Create mention notification
   - Priority: high (mentions are important)
   - Link: direct to comment
7. WebSocket: push notification immediately
8. Email: include in next digest (or immediate if urgent)
```

### Workflow 3: Email Digest Generation
```
1. Cron job runs (6 AM daily, 9 AM Monday weekly)
2. For each user with digest preference:
   - Get unread notifications since last digest
   - Filter by user preferences
   - Calculate priority scores
   - Select top N (daily: 10, weekly: 20)
   - Render HTML template
   - Save EmailDigest record
   - Send via email service
3. Track open rates (tracking pixel)
```

### Workflow 4: Custom Rule Evaluation
```
1. New notification created
2. Fetch user's active rules
3. For each rule:
   - Match trigger conditions (type, source, metadata)
   - Apply filters (exclude patterns, time windows)
   - If matched:
     * Apply priority override
     * Apply channel override
     * Modify message template
     * Add metadata tags
4. Continue with modified notification
```

---

## 🎨 UI/UX Design Patterns

### Color Scheme
```css
/* Notification Types */
--notification-mention: #10b981;    /* Green - mentions are important */
--notification-comment: #3b82f6;    /* Blue - social interactions */
--notification-document: #8b5cf6;   /* Purple - content changes */
--notification-version: #f59e0b;    /* Orange - version updates */
--notification-insight: #ec4899;    /* Pink - AI insights */
--notification-custom: #6366f1;     /* Indigo - custom rules */

/* Priority Colors */
--priority-low: #9ca3af;
--priority-normal: #3b82f6;
--priority-high: #f59e0b;
--priority-urgent: #ef4444;

/* States */
--notification-unread: #f3f4f6;
--notification-read: #ffffff;
--notification-hover: #e5e7eb;
```

### Component States
```css
/* Notification Bell */
.notification-bell {
  - Default: Gray icon
  - Has unread: Blue icon + badge
  - New notification: Bounce animation + sound
  - Dropdown open: Blue background
}

/* Notification Item */
.notification-item {
  - Unread: Bold text + blue left border
  - Read: Normal text + no border
  - Hover: Gray background
  - Click: Mark as read + navigate
}

/* Rule Builder */
.rule-condition {
  - Valid: Green checkmark
  - Invalid: Red error message
  - Testing: Yellow spinner
}
```

### Responsive Breakpoints
```css
/* Desktop: Full sidebar + dropdown */
@media (min-width: 1024px) {
  - NotificationBell in header
  - Dropdown: 400px width, right-aligned
  - NotificationCenter: 2-column layout
}

/* Tablet: Compact dropdown */
@media (min-width: 768px) and (max-width: 1023px) {
  - NotificationBell in header
  - Dropdown: 350px width
  - NotificationCenter: 1-column layout
}

/* Mobile: Full-screen modal */
@media (max-width: 767px) {
  - NotificationBell in bottom nav
  - Dropdown: Full-screen modal
  - NotificationCenter: Full-screen
  - Swipe to dismiss
}
```

---

## 🧪 Testing Strategy

### Unit Tests
```python
# Backend
- test_notification_creation()
- test_mention_parsing()
- test_notification_batching()
- test_rule_evaluation()
- test_quiet_hours_respect()
- test_digest_generation()
- test_deduplication()

# Frontend
- test_notification_hook_state()
- test_websocket_reconnection()
- test_mention_autocomplete()
- test_rule_builder_validation()
- test_mark_as_read()
```

### Integration Tests
```python
- test_end_to_end_notification_flow()
- test_websocket_delivery()
- test_email_digest_sending()
- test_mention_notification_creation()
- test_custom_rule_triggering()
```

### Performance Tests
```python
- test_notification_query_performance()  # <100ms for 1000 notifications
- test_websocket_scalability()           # 10K concurrent connections
- test_batching_efficiency()             # <5s batch flush time
- test_digest_generation_speed()         # <2s per user
```

### E2E Tests
```typescript
- test_receive_realtime_notification()
- test_mark_all_as_read()
- test_create_custom_rule()
- test_mention_autocomplete_usage()
- test_notification_preferences_update()
```

---

## 📈 Performance Targets

### Response Times
| Endpoint | Target | Acceptable | Unacceptable |
|----------|--------|------------|--------------|
| GET /api/notifications | 50ms | 100ms | >200ms |
| WS notification delivery | 100ms | 500ms | >1s |
| POST mark as read | 20ms | 50ms | >100ms |
| GET preferences | 30ms | 75ms | >150ms |
| POST create rule | 50ms | 100ms | >200ms |

### Scalability
- **Notifications**: 100K+ per user, <100ms query
- **WebSocket**: 10K concurrent connections
- **Batching**: 5-min window, <5s flush time
- **Digests**: 10K users, <2s per user

### Reliability
- **Delivery**: 99.9% success rate
- **WebSocket**: Auto-reconnect, <10s downtime
- **Deduplication**: <0.1% duplicate rate
- **Email**: 95% delivery rate

---

## 🔐 Security Considerations

### Access Control
```python
# Notifications are user-scoped
- Users can only read their own notifications
- Cannot create notifications for other users (admin only)
- Rules apply only to own notifications

# Authorization checks
@require_auth
def get_notifications(user_id: str):
    if current_user.id != user_id:
        raise Forbidden("Cannot access other user's notifications")
```

### Data Privacy
```python
# Notification metadata sanitization
- Remove sensitive data from metadata
- Don't expose internal IDs in notifications
- Encrypt notification content at rest

# Email digest security
- Include unsubscribe link
- One-time tokens for email actions
- Rate limit digest generation
```

### WebSocket Security
```python
# Connection authentication
- Require valid JWT token
- Verify token on connect
- Disconnect on token expiration
- Rate limit connections per user

# Message validation
- Validate message schema
- Sanitize HTML content
- Prevent XSS in notifications
```

---

## 📦 Dependencies

### Backend
```python
# requirements.txt additions
websockets==12.0      # WebSocket support
bleach==6.1.0         # HTML sanitization
jinja2==3.1.2         # Email template rendering
celery==5.3.4         # Background digest jobs
redis==5.0.1          # Celery broker + WebSocket pub/sub
```

### Frontend
```typescript
// package.json additions
"socket.io-client": "^4.6.0",  // WebSocket client
"react-mentions": "^4.4.0",    // @mention component
"date-fns": "^2.30.0",         // Time formatting
"react-use-websocket": "^4.5.0" // WebSocket hook
```

---

## 📅 Implementation Timeline

### Day 1: Backend Models & Migration
**Deliverables**:
- ✅ `backend/app/models/notification.py` (4 models, 500 LOC)
- ✅ `backend/alembic/versions/010_add_notifications.py` (4 tables, 18 indexes, 250 LOC)

**Tasks**:
1. Define Notification, NotificationPreference, NotificationRule, EmailDigest models
2. Create database migration
3. Add indexes for performance
4. Update __init__.py imports

**Estimated Time**: 4 hours

---

### Day 2: Notification Service - Core
**Deliverables**:
- ✅ `backend/app/services/notification_service.py` (NotificationService, MentionParser, 500 LOC)

**Tasks**:
1. Implement NotificationService CRUD
2. Build MentionParser (@username extraction)
3. Add preference checking
4. Implement mark as read/clicked
5. Add analytics tracking

**Estimated Time**: 6 hours

---

### Day 3: Advanced Services & API
**Deliverables**:
- ✅ `backend/app/services/notification_service.py` (add NotificationBatcher, RuleEngine, DigestGenerator, +400 LOC)
- ✅ `backend/app/services/websocket_manager.py` (350 LOC)
- ✅ `backend/app/api/routers/notifications.py` (15 REST endpoints, 650 LOC)

**Tasks**:
1. Build NotificationBatcher (batching + deduplication)
2. Implement RuleEngine (evaluate custom rules)
3. Create DigestGenerator (HTML email rendering)
4. Build WebSocketManager (connection pooling)
5. Create REST API endpoints
6. Add WebSocket endpoint
7. Register router in main.py

**Estimated Time**: 8 hours

---

### Day 4: Frontend Hook & Bell
**Deliverables**:
- ✅ `frontend/src/hooks/useNotifications.ts` (450 LOC)
- ✅ `frontend/src/components/notifications/NotificationBell.tsx` (250 LOC)
- ✅ `frontend/src/components/notifications/NotificationBell.css` (300 LOC)

**Tasks**:
1. Build useNotifications hook (state management)
2. Implement WebSocket connection logic
3. Add auto-reconnect
4. Build NotificationBell component
5. Add dropdown with recent notifications
6. Style notification bell
7. Add sound/desktop notification support

**Estimated Time**: 6 hours

---

### Day 5: Notification Center & Settings
**Deliverables**:
- ✅ `frontend/src/components/notifications/NotificationCenter.tsx` (400 LOC)
- ✅ `frontend/src/components/notifications/NotificationCenter.css` (450 LOC)
- ✅ `frontend/src/components/notifications/NotificationSettings.tsx` (350 LOC)
- ✅ `frontend/src/components/notifications/NotificationSettings.css` (400 LOC)
- ✅ `frontend/src/components/notifications/RuleBuilder.tsx` (300 LOC)
- ✅ `frontend/src/components/notifications/RuleBuilder.css` (350 LOC)

**Tasks**:
1. Build NotificationCenter (tabbed view, infinite scroll)
2. Implement bulk actions
3. Add filtering and time grouping
4. Build NotificationSettings (preferences UI)
5. Create RuleBuilder (visual rule editor)
6. Style all components

**Estimated Time**: 8 hours

---

### Day 6: Digest & Mention Components
**Deliverables**:
- ✅ `frontend/src/components/notifications/DigestPreview.tsx` (200 LOC)
- ✅ `frontend/src/components/notifications/DigestPreview.css` (250 LOC)
- ✅ `frontend/src/components/notifications/MentionAutocomplete.tsx` (250 LOC)
- ✅ `frontend/src/components/notifications/MentionAutocomplete.css` (200 LOC)
- ✅ `frontend/src/components/notifications/index.ts` (30 LOC)

**Tasks**:
1. Build DigestPreview (email HTML preview)
2. Create MentionAutocomplete (@mention dropdown)
3. Add keyboard navigation
4. Style components
5. Create barrel exports

**Estimated Time**: 5 hours

---

### Day 7: Documentation & Testing
**Deliverables**:
- ✅ `docs/PHASE_2B_WEEK5_COMPLETE.md` (800 lines)
- ✅ Unit tests for core services
- ✅ Integration tests for API
- ✅ E2E tests for frontend

**Tasks**:
1. Write completion document
2. Add code comments
3. Write unit tests (backend)
4. Write integration tests
5. Write E2E tests (frontend)
6. Final code review
7. Performance testing

**Estimated Time**: 6 hours

---

## 🎯 Success Metrics

### Technical Metrics
- ✅ <100ms notification query (99th percentile)
- ✅ <500ms WebSocket delivery
- ✅ 99.9% notification delivery rate
- ✅ <0.1% duplicate rate
- ✅ 10K concurrent WebSocket connections
- ✅ Zero notification loss

### User Metrics
- ✅ >40% notification open rate
- ✅ >25% email digest open rate
- ✅ >60% users customize preferences
- ✅ <2 hours @mention response time
- ✅ >30% create custom rules

### Business Metrics
- ✅ +$8K MRR from engagement retention
- ✅ 15% reduction in user churn
- ✅ 25% increase in daily active users
- ✅ 3x increase in comment engagement

---

## 🚀 Post-Week 5 Enhancements (Future)

### Phase 3 Features
1. **Push Notifications**: Mobile push via FCM/APNs
2. **Notification Channels**: Slack, Teams, Discord integrations
3. **Smart Bundling**: AI-powered notification grouping
4. **Sentiment Analysis**: Prioritize based on message tone
5. **Notification Scheduling**: Send notifications at optimal times
6. **Multi-Language**: Localized notification messages
7. **Rich Notifications**: Images, videos, interactive buttons
8. **Notification Templates**: Reusable notification designs

### Advanced Rules
1. **Conditional Logic**: IF/ELSE, AND/OR operators
2. **Time-Based Rules**: Only notify during specific times
3. **Frequency Limiting**: Max N notifications per hour
4. **Escalation Rules**: Increase priority if no response
5. **Team Rules**: Share rules across team members

---

## 📚 Resources & References

### Documentation
- WebSocket Protocol: https://datatracker.ietf.org/doc/html/rfc6455
- PostgreSQL LISTEN/NOTIFY: https://www.postgresql.org/docs/current/sql-notify.html
- Web Notifications API: https://developer.mozilla.org/en-US/docs/Web/API/Notifications_API
- Email Best Practices: https://sendgrid.com/blog/email-best-practices/

### Libraries
- FastAPI WebSockets: https://fastapi.tiangolo.com/advanced/websockets/
- Socket.IO: https://socket.io/docs/v4/
- React Mentions: https://github.com/signavio/react-mentions
- Celery: https://docs.celeryproject.org/

### Inspiration
- GitHub Notifications: https://github.com/notifications
- Slack Notifications: https://slack.com/help/articles/201355156
- Linear Notifications: https://linear.app/docs/notifications

---

## 📋 Checklist

### Pre-Implementation
- [x] Requirements reviewed
- [x] Architecture approved
- [x] Dependencies identified
- [x] Timeline confirmed
- [x] Kickoff document created

### Day 1: Backend Foundation
- [ ] Models created (notification.py)
- [ ] Migration created (010_add_notifications.py)
- [ ] Migration tested
- [ ] Indexes verified

### Day 2: Core Service
- [ ] NotificationService implemented
- [ ] MentionParser implemented
- [ ] Preference checking added
- [ ] CRUD operations tested

### Day 3: Advanced Services
- [ ] NotificationBatcher implemented
- [ ] RuleEngine implemented
- [ ] DigestGenerator implemented
- [ ] WebSocketManager implemented
- [ ] REST API created
- [ ] WebSocket endpoint added
- [ ] Router registered

### Day 4: Frontend Base
- [ ] useNotifications hook created
- [ ] WebSocket logic implemented
- [ ] NotificationBell component created
- [ ] Bell styled
- [ ] Sound/desktop notifications added

### Day 5: Main UI
- [ ] NotificationCenter created
- [ ] Bulk actions implemented
- [ ] NotificationSettings created
- [ ] RuleBuilder created
- [ ] All components styled

### Day 6: Special Components
- [ ] DigestPreview created
- [ ] MentionAutocomplete created
- [ ] Keyboard navigation added
- [ ] Barrel exports created

### Day 7: Polish & Testing
- [ ] Unit tests written
- [ ] Integration tests written
- [ ] E2E tests written
- [ ] Performance tested
- [ ] Documentation complete
- [ ] Code reviewed
- [ ] Week 5 complete document created

---

## 🎉 Week 5 Kick-off

**Status**: 🚀 READY TO BUILD  
**Confidence Level**: ⭐⭐⭐⭐⭐ (5/5)  
**Estimated Delivery**: Day 7 (100% complete)

**First Steps**:
1. Create backend models (Day 1)
2. Create database migration (Day 1)
3. Run migration and verify tables (Day 1)
4. Begin NotificationService implementation (Day 2)

**Blocking Dependencies**: None - can start immediately

---

**Document Version**: 1.0  
**Created**: 2024-01-XX  
**Author**: FinanceAI Development Team  
**Next Review**: After Week 5 completion
