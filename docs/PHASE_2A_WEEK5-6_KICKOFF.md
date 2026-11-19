# 🚀 Phase 2A Week 5-6 Kickoff: Comments & Mentions System

**Timeline**: Week 5-6 of 8  
**Status**: 🟡 **Planning**  
**Estimated Scope**: 2,000+ LOC, 8 files, 8+ endpoints

---

## 🎯 Overview

Build a comprehensive **comments and mentions system** for collaborative document discussion with inline comments, threaded replies, @mentions, reactions, and real-time notifications.

### Goals
1. Enable inline document commenting
2. Support threaded discussions
3. Implement @mentions with notifications
4. Add comment reactions (emoji)
5. Build comment resolution workflow
6. Create real-time comment updates

---

## 📋 Features Breakdown

### 1. Comment System Core
- **Inline Comments**: Attach comments to specific document locations
- **Threaded Replies**: Nested comment discussions
- **Rich Text**: Markdown support with @mentions
- **Attachments**: Link documents/files to comments
- **Comment Types**: Regular, suggestion, question, issue

### 2. Mentions System
- **@User Mentions**: Tag users in comments
- **Autocomplete**: Search users while typing @
- **Notifications**: Alert mentioned users
- **Permissions**: Only mention team members

### 3. Reactions
- **Emoji Reactions**: React to comments with emoji
- **Multiple Reactions**: Users can add multiple reactions
- **Reaction Counts**: Show reaction aggregates
- **Quick Reactions**: Common emoji shortcuts

### 4. Comment Management
- **Edit**: Update comment text
- **Delete**: Remove comments (soft delete)
- **Resolve**: Mark comment threads as resolved
- **Pin**: Pin important comments
- **Filter**: Filter by type, status, author

### 5. Notifications
- **Real-Time**: WebSocket notifications for mentions
- **Email Digest**: Optional email notifications
- **Notification Center**: In-app notification panel
- **Preferences**: User notification settings

---

## 🗄️ Database Schema

### Comments Table
```sql
CREATE TABLE comments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    parent_id UUID REFERENCES comments(id) ON DELETE CASCADE,  -- For replies
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    comment_type VARCHAR(50) DEFAULT 'regular',  -- regular, suggestion, question, issue
    
    -- Location in document
    location_start INTEGER,
    location_end INTEGER,
    location_context TEXT,  -- Quoted text
    
    -- Status
    is_resolved BOOLEAN DEFAULT FALSE,
    resolved_by UUID REFERENCES users(id),
    resolved_at TIMESTAMP,
    is_pinned BOOLEAN DEFAULT FALSE,
    is_deleted BOOLEAN DEFAULT FALSE,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT valid_location CHECK (
        (location_start IS NULL AND location_end IS NULL) OR
        (location_start IS NOT NULL AND location_end IS NOT NULL AND location_start <= location_end)
    )
);

CREATE INDEX idx_comments_document ON comments(document_id, created_at);
CREATE INDEX idx_comments_parent ON comments(parent_id);
CREATE INDEX idx_comments_user ON comments(user_id);
CREATE INDEX idx_comments_resolved ON comments(is_resolved, document_id);
```

### Mentions Table
```sql
CREATE TABLE mentions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    comment_id UUID NOT NULL REFERENCES comments(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    mentioned_by UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(comment_id, user_id)
);

CREATE INDEX idx_mentions_user ON mentions(user_id, is_read);
CREATE INDEX idx_mentions_comment ON mentions(comment_id);
```

### Reactions Table
```sql
CREATE TABLE comment_reactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    comment_id UUID NOT NULL REFERENCES comments(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    emoji VARCHAR(10) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(comment_id, user_id, emoji)
);

CREATE INDEX idx_reactions_comment ON comment_reactions(comment_id);
CREATE INDEX idx_reactions_user ON comment_reactions(user_id);
```

### Notifications Table
```sql
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    notification_type VARCHAR(50) NOT NULL,  -- mention, reply, reaction, resolved
    
    -- Reference
    comment_id UUID REFERENCES comments(id) ON DELETE CASCADE,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    triggered_by UUID REFERENCES users(id) ON DELETE CASCADE,
    
    -- Content
    title VARCHAR(255) NOT NULL,
    message TEXT,
    link VARCHAR(500),
    
    -- Status
    is_read BOOLEAN DEFAULT FALSE,
    read_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_notifications_user ON notifications(user_id, is_read, created_at);
CREATE INDEX idx_notifications_document ON notifications(document_id);
```

---

## 🛠️ Implementation Plan

### Phase 1: Backend Foundation (Day 1-2)
**Files to Create:**
1. `backend/app/models/comment.py` - Comment models
2. `backend/alembic/versions/xxx_add_comments_system.py` - Migration

**Tasks:**
- [ ] Create Comment model
- [ ] Create Mention model
- [ ] Create CommentReaction model
- [ ] Create Notification model
- [ ] Write migration script
- [ ] Run migration

### Phase 2: Backend Services (Day 3-4)
**Files to Create:**
3. `backend/app/services/comment_service.py` - Comment CRUD + logic
4. `backend/app/services/mention_service.py` - Mention detection + notifications
5. `backend/app/services/notification_service.py` - Notification management

**Tasks:**
- [ ] Implement CommentService
  - Create, read, update, delete
  - Reply management
  - Resolution workflow
  - Pin/unpin
- [ ] Implement MentionService
  - Parse @mentions from text
  - Create mention records
  - Trigger notifications
  - Autocomplete search
- [ ] Implement NotificationService
  - Create notifications
  - Mark as read
  - Get user notifications
  - Cleanup old notifications

### Phase 3: Backend API (Day 5-6)
**Files to Create:**
6. `backend/app/api/routers/comments.py` - Comment endpoints
7. `backend/app/api/routers/notifications.py` - Notification endpoints

**Tasks:**
- [ ] Comment endpoints
  - `POST /api/v1/comments` - Create comment
  - `GET /api/v1/comments/document/{id}` - List comments
  - `GET /api/v1/comments/{id}` - Get comment
  - `PUT /api/v1/comments/{id}` - Update comment
  - `DELETE /api/v1/comments/{id}` - Delete comment
  - `POST /api/v1/comments/{id}/resolve` - Resolve comment
  - `POST /api/v1/comments/{id}/pin` - Pin comment
  - `POST /api/v1/comments/{id}/reactions` - Add reaction
  - `DELETE /api/v1/comments/{id}/reactions/{emoji}` - Remove reaction
- [ ] Notification endpoints
  - `GET /api/v1/notifications` - Get user notifications
  - `PUT /api/v1/notifications/{id}/read` - Mark as read
  - `PUT /api/v1/notifications/read-all` - Mark all as read
  - `DELETE /api/v1/notifications/{id}` - Delete notification
- [ ] Register routers in main.py

### Phase 4: Frontend Hooks (Day 7-8)
**Files to Create:**
8. `frontend/src/hooks/useComments.ts` - Comment management
9. `frontend/src/hooks/useMentions.ts` - Mention autocomplete
10. `frontend/src/hooks/useNotifications.ts` - Notification management

**Tasks:**
- [ ] useComments hook
  - Fetch comments for document
  - Create/update/delete comments
  - Add replies
  - Resolve/unresolve
  - Add/remove reactions
  - Real-time updates via WebSocket
- [ ] useMentions hook
  - Parse text for mentions
  - Autocomplete user search
  - Highlight mentions
  - Get mention suggestions
- [ ] useNotifications hook
  - Fetch notifications
  - Mark as read
  - Real-time notification updates
  - Notification count

### Phase 5: Frontend Components (Day 9-10)
**Files to Create:**
11. `frontend/src/components/comments/CommentThread.tsx` - Comment thread view
12. `frontend/src/components/comments/CommentInput.tsx` - Comment composer
13. `frontend/src/components/comments/CommentItem.tsx` - Individual comment
14. `frontend/src/components/comments/MentionAutocomplete.tsx` - @mention picker
15. `frontend/src/components/comments/NotificationPanel.tsx` - Notification center

**Tasks:**
- [ ] CommentThread component
  - Display comment tree
  - Handle replies
  - Show reactions
  - Filter options
- [ ] CommentInput component
  - Rich text editor
  - @mention detection
  - Attachment support
  - Submit/cancel
- [ ] CommentItem component
  - Comment display
  - Edit mode
  - Reaction bar
  - Reply button
  - Resolve button
- [ ] MentionAutocomplete component
  - User search
  - Keyboard navigation
  - Insert mention
- [ ] NotificationPanel component
  - Notification list
  - Mark as read
  - Click to navigate
  - Unread count badge

---

## 🎨 UI/UX Design

### Comment Thread Layout
```
┌─────────────────────────────────────────────────────┐
│ 📝 Comments (12)            [Filters ▼] [+ Add]    │
├─────────────────────────────────────────────────────┤
│                                                      │
│ ● John Doe • 2h ago                  [⋯]           │
│   This section needs clarification. @jane          │
│   📎 document.pdf                                   │
│   👍 3  ❤️ 1  [Reply] [Resolve]                    │
│                                                      │
│   └─ ● Jane Smith • 1h ago                         │
│       Good catch! I'll update it.                  │
│       ✅ Resolved                                   │
│                                                      │
│ ● Mike Johnson • 5m ago              [⋯]           │
│   💡 Suggestion: Add example here                  │
│   [Reply] [Resolve]                                │
│                                                      │
└─────────────────────────────────────────────────────┘
```

### Comment Input
```
┌─────────────────────────────────────────────────────┐
│ Add a comment...                                    │
│ ┌─────────────────────────────────────────────────┐│
│ │ @jane Let's discuss this section...            ││
│ │                                                 ││
│ │ @j ▼                                           ││
│ │ ┌─────────────────────┐                        ││
│ │ │ @jane.smith         │                        ││
│ │ │ @john.doe           │                        ││
│ │ └─────────────────────┘                        ││
│ └─────────────────────────────────────────────────┘│
│ 💡 Regular  ▼     📎 Attach      [Cancel] [Post]  │
└─────────────────────────────────────────────────────┘
```

### Notification Panel
```
┌─────────────────────────────────────────────────────┐
│ 🔔 Notifications (5)                [Mark all read]│
├─────────────────────────────────────────────────────┤
│ ● @john mentioned you in "Q3 Report"   • 2m ago    │
│   "Can you review this @jane?"                      │
│                                                      │
│ ○ Sarah replied to your comment        • 15m ago   │
│   "Great point about the metrics!"                  │
│                                                      │
│ ○ Comment resolved in "Budget"         • 1h ago    │
│   Mike resolved your comment                        │
│                                                      │
└─────────────────────────────────────────────────────┘
```

---

## 🔄 Real-Time Updates

### WebSocket Events
```typescript
// Comment events
{
  type: "comment:created" | "comment:updated" | "comment:deleted" |
        "comment:resolved" | "comment:reaction_added" | "comment:reaction_removed",
  data: {
    comment: Comment,
    user: User
  }
}

// Mention events
{
  type: "mention:created",
  data: {
    mention: Mention,
    comment: Comment
  }
}

// Notification events
{
  type: "notification:created",
  data: {
    notification: Notification
  }
}
```

---

## 📊 Estimated Metrics

| Metric | Estimate |
|--------|----------|
| Total Files | 15 |
| Backend Files | 7 |
| Frontend Files | 8 |
| Lines of Code | 2,500+ |
| Database Tables | 4 |
| API Endpoints | 14+ |
| React Hooks | 3 |
| React Components | 5 |

---

## ✅ Success Criteria

- [ ] Users can add inline comments to documents
- [ ] Comments support threaded replies
- [ ] @mentions work with autocomplete
- [ ] Users receive real-time notifications for mentions
- [ ] Comments can be resolved/unresolve
- [ ] Reactions work on all comments
- [ ] Comment filtering by type/status/author
- [ ] Notification center shows all user notifications
- [ ] All operations respect team permissions

---

## 🚀 Getting Started

### Step 1: Create Models & Migration
```bash
# Create models file
# Create migration
alembic revision --autogenerate -m "add_comments_system"
alembic upgrade head
```

### Step 2: Implement Services
```bash
# Create service files
# Implement CommentService
# Implement MentionService
# Implement NotificationService
```

### Step 3: Build API
```bash
# Create router files
# Implement endpoints
# Register routers
# Test API
```

### Step 4: Frontend Hooks
```bash
# Create hook files
# Implement useComments
# Implement useMentions
# Implement useNotifications
```

### Step 5: UI Components
```bash
# Create component files
# Build CommentThread
# Build CommentInput
# Build NotificationPanel
```

---

**Ready to build Week 5-6? Let's implement the comments & mentions system!** 🚀
