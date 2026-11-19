# Phase 2A: Real-Time Collaboration Implementation Guide

**Timeline**: Months 4-5 (8 weeks)  
**Status**: 🟢 Active Development  
**Owner**: Engineering Team  
**Updated**: November 15, 2026

---

## 🎯 Executive Summary

Phase 2A transforms FinanceAI from individual productivity tool to **team collaboration platform**, unlocking:

- **3.5x ACV increase** ($120 → $420/month for team plans)
- **15+ collaborative teams** onboarded
- **40% viral coefficient** (organic team growth)
- **85% team workspace adoption rate**

### Strategic Context
- Phase 1: Built individual productivity (COMPLETE ✅)
- **Phase 2A**: Enable team collaboration (CURRENT 🔄)
- Phase 2B: Real-time communication (NEXT)
- Phase 3: Enterprise features (FUTURE)

---

## 📋 Features Overview

### 1. Team Workspaces 🏢
**Purpose**: Multi-user organizations with shared document libraries

**Capabilities**:
- Create/manage organizations
- Team document libraries (shared by default)
- Team folders & collections
- Team-level settings & branding
- Usage quotas per team

**User Stories**:
- "As a team lead, I want to create a workspace so my team can collaborate on financial documents"
- "As a member, I want to see all team documents in one place"
- "As an admin, I want to manage team storage limits"

**Success Metrics**:
- 80% of new signups create teams within 7 days
- 90% of team members access shared docs weekly
- Average team size: 5-8 members

---

### 2. Permission System 🔐
**Purpose**: Role-based access control with granular permissions

**Roles Hierarchy**:
```
Owner (full control)
  └─ Admin (manage members + all Editor permissions)
      └─ Editor (create/edit/delete documents)
          └─ Commenter (add comments only)
              └─ Viewer (read-only access)
```

**Permission Levels**:
- **Organization-level**: Team settings, billing, member management
- **Folder-level**: Inherited by all documents inside
- **Document-level**: Override folder permissions
- **Invitation-level**: Pre-set role before user joins

**Features**:
- Invite by email with role assignment
- Temporary access links (24h/7d/30d expiry)
- Permission inheritance with overrides
- Bulk permission changes
- Audit log of permission changes

**User Stories**:
- "As an admin, I want to invite users with specific roles"
- "As a document owner, I want to share read-only access with external auditors"
- "As a member, I want to see what permissions I have on each document"

**Success Metrics**:
- 95% of teams use 3+ roles
- Zero unauthorized access incidents
- <2% permission-related support tickets

---

### 3. Real-Time Co-Editing ⚡
**Purpose**: Google Docs-style simultaneous editing with conflict resolution

**Technology Stack**:
- **CRDT Engine**: Yjs (Conflict-free Replicated Data Types)
- **WebSocket Layer**: FastAPI native WebSockets
- **Presence System**: Redis pub/sub
- **Persistence**: PostgreSQL with versioning

**Features**:
- Live cursor positions with user colors
- Character-by-character sync (<100ms latency)
- Offline editing with sync on reconnect
- Conflict-free merging (no "merge conflicts")
- Version history preservation
- Selection highlighting
- User presence indicators

**User Flows**:
1. **Join Session**: User opens document → WebSocket connects → Syncs current state
2. **Edit**: User types → CRDT applies change → Broadcasts to peers → UI updates
3. **Conflict**: Two users edit same position → CRDT resolves → Both see consistent result
4. **Offline**: Connection lost → Edits queued locally → Auto-sync on reconnect

**Technical Details**:
```typescript
// CRDT document structure
{
  docId: "doc_123",
  content: YText, // Yjs text CRDT
  metadata: YMap, // Yjs map CRDT
  awareness: { // Presence data
    user_456: { cursor: 120, selection: [120, 135], color: "#FF6B6B" }
  }
}
```

**Success Metrics**:
- 99.5% sync success rate
- <100ms latency for edits
- <0.1% conflict resolution failures
- 90% of teams use co-editing weekly

---

### 4. Comments & Annotations 💬
**Purpose**: Contextual communication without leaving documents

**Features**:
- **Inline Comments**: Attach to specific text ranges
- **Thread Conversations**: Reply to comments
- **@Mentions**: Notify specific users (@john.doe)
- **Resolve/Unresolve**: Mark discussions as complete
- **Comment Types**: Question, Suggestion, Issue, Praise
- **Rich Formatting**: Markdown support in comments
- **Attachments**: Add screenshots/files to comments

**Comment States**:
- 🟡 Open (active discussion)
- 🟢 Resolved (issue fixed)
- 🔴 Escalated (needs urgent attention)
- ⚪ Archived (historical)

**Notification Rules**:
- Mentioned users: instant notification
- Document watchers: batched (every 30 min)
- Comment authors: replies only
- Team members: digest option

**User Stories**:
- "As a reviewer, I want to comment on specific numbers to request clarification"
- "As an author, I want to resolve comments after addressing feedback"
- "As a CFO, I want to @mention analysts for urgent questions"

**Success Metrics**:
- 70% of shared documents have comments
- Average 3.5 comments per document
- 85% comment resolution rate
- <5 min average response time for @mentions

---

### 5. Activity Feed 📊
**Purpose**: Real-time awareness of team actions

**Event Types**:
- Document created/edited/deleted
- User joined/left team
- Comment added/resolved
- Permission changed
- File uploaded
- Search performed (aggregated)
- Export generated

**Feed Views**:
- **All Activity**: Entire organization
- **My Activity**: Current user's actions
- **Document Activity**: Single document timeline
- **User Activity**: Specific team member
- **Filtered**: By type, date range, user

**Display Format**:
```
[Avatar] [User] [Action] [Resource] [Time]
👤 John Doe edited "Q4 Report.pdf" 2 minutes ago
👤 Sarah Chen commented on "Budget 2027.xlsx" 5 minutes ago
👤 Mike Ross joined the team 1 hour ago
```

**Features**:
- Real-time updates (WebSocket)
- Infinite scroll pagination
- Click to jump to resource
- Mark as read/unread
- Email digest options (hourly/daily/weekly)

**Success Metrics**:
- 60% of users check feed daily
- Average 15 feed interactions per user per week
- 90% feed accuracy (no missed events)

---

### 6. Team Analytics 📈
**Purpose**: Insights into team collaboration patterns

**Metrics Tracked**:

**Team Overview**:
- Active members (daily/weekly/monthly)
- Total documents
- Storage usage
- Collaboration score (0-100)

**Member Metrics**:
- Documents created/edited
- Comments posted/received
- @mentions sent/received
- Co-editing sessions
- Average response time

**Document Metrics**:
- Most edited documents
- Most commented documents
- Co-editing frequency
- View/edit ratio
- Sharing patterns

**Collaboration Health**:
- Team engagement trend
- Response time trend
- Collaboration distribution (balanced vs concentrated)
- Knowledge silos detection

**Dashboard Views**:
1. **Executive Dashboard**: High-level KPIs
2. **Team Manager View**: Member productivity
3. **Document Insights**: Content engagement
4. **Trends**: Week-over-week changes

**Success Metrics**:
- 70% of team admins view analytics weekly
- 85% find insights actionable
- 15% average productivity improvement

---

## 🏗️ Technical Architecture

### Database Schema

```sql
-- Organizations (Teams)
CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    plan_type VARCHAR(50) DEFAULT 'team', -- free, team, enterprise
    storage_limit BIGINT DEFAULT 10737418240, -- 10GB in bytes
    storage_used BIGINT DEFAULT 0,
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Team Memberships
CREATE TABLE memberships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL, -- owner, admin, editor, commenter, viewer
    status VARCHAR(50) DEFAULT 'active', -- active, suspended
    joined_at TIMESTAMP DEFAULT NOW(),
    last_active_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(organization_id, user_id)
);

-- Invitations
CREATE TABLE invitations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL,
    token VARCHAR(255) UNIQUE NOT NULL,
    invited_by UUID REFERENCES users(id),
    expires_at TIMESTAMP NOT NULL,
    accepted_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_token (token),
    INDEX idx_email_org (email, organization_id)
);

-- Resource Permissions (documents, folders)
CREATE TABLE permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    resource_type VARCHAR(50) NOT NULL, -- document, folder
    resource_id UUID NOT NULL,
    principal_type VARCHAR(50) NOT NULL, -- user, organization
    principal_id UUID NOT NULL,
    permission_level VARCHAR(50) NOT NULL, -- owner, editor, commenter, viewer
    granted_by UUID REFERENCES users(id),
    granted_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,
    INDEX idx_resource (resource_type, resource_id),
    INDEX idx_principal (principal_type, principal_id)
);

-- Comments
CREATE TABLE comments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    parent_id UUID REFERENCES comments(id) ON DELETE CASCADE, -- for replies
    author_id UUID REFERENCES users(id),
    content TEXT NOT NULL,
    type VARCHAR(50) DEFAULT 'general', -- question, suggestion, issue, praise
    status VARCHAR(50) DEFAULT 'open', -- open, resolved, escalated, archived
    position_start INT, -- character offset for inline comments
    position_end INT,
    resolved_by UUID REFERENCES users(id),
    resolved_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_document (document_id),
    INDEX idx_author (author_id),
    INDEX idx_status (status)
);

-- Mentions
CREATE TABLE mentions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    comment_id UUID REFERENCES comments(id) ON DELETE CASCADE,
    mentioned_user_id UUID REFERENCES users(id),
    read_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_user_unread (mentioned_user_id, read_at)
);

-- Activity Events
CREATE TABLE activity_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    actor_id UUID REFERENCES users(id),
    event_type VARCHAR(100) NOT NULL, -- document.created, comment.added, etc.
    resource_type VARCHAR(50),
    resource_id UUID,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_org_time (organization_id, created_at DESC),
    INDEX idx_actor_time (actor_id, created_at DESC)
);

-- Presence (in-memory via Redis, schema for reference)
-- Key: presence:{doc_id}:{user_id}
-- Value: { cursor: 120, selection: [120, 135], color: "#FF6B6B", last_seen: timestamp }
-- TTL: 30 seconds (auto-expire if user disconnects)

-- WebSocket Connections (in-memory via Redis)
-- Key: connections:{user_id}
-- Value: Set of connection_ids
-- Used for routing messages to correct WebSocket connections
```

### API Endpoints

```
POST   /api/v1/teams                    # Create team
GET    /api/v1/teams                    # List user's teams
GET    /api/v1/teams/{id}               # Get team details
PATCH  /api/v1/teams/{id}               # Update team
DELETE /api/v1/teams/{id}               # Delete team

POST   /api/v1/teams/{id}/members       # Invite member
GET    /api/v1/teams/{id}/members       # List members
PATCH  /api/v1/teams/{id}/members/{uid} # Update member role
DELETE /api/v1/teams/{id}/members/{uid} # Remove member

POST   /api/v1/invitations              # Create invitation
GET    /api/v1/invitations              # List invitations
POST   /api/v1/invitations/{token}/accept # Accept invitation
DELETE /api/v1/invitations/{id}         # Revoke invitation

POST   /api/v1/permissions              # Grant permission
GET    /api/v1/permissions              # List permissions
DELETE /api/v1/permissions/{id}         # Revoke permission

WS     /api/v1/ws/document/{id}         # WebSocket for real-time editing
GET    /api/v1/documents/{id}/presence  # Get current users in document

POST   /api/v1/comments                 # Create comment
GET    /api/v1/comments                 # List comments (filter by doc_id)
PATCH  /api/v1/comments/{id}            # Update comment
DELETE /api/v1/comments/{id}            # Delete comment
POST   /api/v1/comments/{id}/resolve    # Resolve comment
POST   /api/v1/comments/{id}/unresolve  # Unresolve comment

GET    /api/v1/activity                 # Get activity feed
GET    /api/v1/activity/document/{id}   # Document-specific activity
GET    /api/v1/activity/user/{id}       # User-specific activity

GET    /api/v1/analytics/team           # Team analytics
GET    /api/v1/analytics/members        # Member metrics
GET    /api/v1/analytics/documents      # Document insights
GET    /api/v1/analytics/trends         # Collaboration trends
```

### Technology Stack

**Backend**:
- FastAPI WebSockets (native support)
- Redis (presence, pub/sub, connection tracking)
- PostgreSQL (persistent storage)
- Celery (background jobs for notifications)

**Frontend**:
- Yjs (CRDT library)
- y-websocket (Yjs WebSocket provider)
- TipTap or ProseMirror (rich text editor with Yjs binding)
- React Query (WebSocket state management)
- Zustand (local collaboration state)

**Infrastructure**:
- WebSocket sticky sessions (load balancer config)
- Redis Cluster (high availability for presence)
- PostgreSQL read replicas (activity feed scaling)

---

## 📅 8-Week Implementation Timeline

### Week 1-2: Foundation Layer
**Goal**: Team workspace and permission infrastructure

**Backend**:
- [ ] Create database models (organizations, memberships, invitations, permissions)
- [ ] Write migration: `add_teams_permissions.py`
- [ ] Build `TeamService` (create/update/delete teams)
- [ ] Build `PermissionService` (access control logic)
- [ ] Build `InvitationService` (invite/accept flow)
- [ ] Create API router: `/api/v1/teams`
- [ ] Create API router: `/api/v1/invitations`
- [ ] Create API router: `/api/v1/permissions`
- [ ] Write unit tests (80%+ coverage)

**Frontend**:
- [ ] Create `useTeam.ts` hook (team operations)
- [ ] Create `usePermissions.ts` hook (permission checks)
- [ ] Build `TeamSettings` page
- [ ] Build `InviteMembers` modal
- [ ] Build `MembersList` component
- [ ] Build `PermissionSelector` component

**Deliverables**:
- Teams CRUD fully functional
- Invitation flow working end-to-end
- Permission checks enforced on all document operations

---

### Week 3-4: Real-Time Infrastructure
**Goal**: WebSocket connections and CRDT synchronization

**Backend**:
- [ ] Set up Redis for presence/pub-sub
- [ ] Build `WebSocketManager` (connection handling)
- [ ] Build `PresenceService` (user tracking)
- [ ] Build `CRDTService` (Yjs document management)
- [ ] Create WebSocket endpoint: `/api/v1/ws/document/{id}`
- [ ] Implement presence broadcasting
- [ ] Implement edit broadcasting
- [ ] Add connection recovery logic
- [ ] Write WebSocket integration tests

**Frontend**:
- [ ] Install Yjs and y-websocket
- [ ] Create `useWebSocket.ts` hook
- [ ] Create `usePresence.ts` hook
- [ ] Create `useCollaboration.ts` hook
- [ ] Build `PresenceIndicators` component (avatars)
- [ ] Build `LiveCursors` component
- [ ] Build `CollaborativeEditor` wrapper
- [ ] Add connection status indicator

**Deliverables**:
- Multiple users can edit same document simultaneously
- Cursors and selections visible to all users
- Edits sync in <100ms
- Graceful offline/reconnect handling

---

### Week 5-6: Comments & Communication
**Goal**: Contextual discussions within documents

**Backend**:
- [ ] Create database models (comments, mentions)
- [ ] Write migration: `add_comments.py`
- [ ] Build `CommentService` (CRUD + threading)
- [ ] Build `MentionService` (notification logic)
- [ ] Create API router: `/api/v1/comments`
- [ ] Implement comment resolution workflow
- [ ] Build notification system (Celery tasks)
- [ ] Add email notifications for mentions
- [ ] Write comment tests

**Frontend**:
- [ ] Create `useComments.ts` hook
- [ ] Build `CommentThread` component
- [ ] Build `CommentInput` component (with @mention autocomplete)
- [ ] Build `CommentSidebar` component
- [ ] Build `MentionNotifications` component
- [ ] Add inline comment indicators in editor
- [ ] Add resolve/unresolve UI
- [ ] Add comment type selector

**Deliverables**:
- Users can comment on specific text ranges
- @mentions send instant notifications
- Comment threads support replies
- Resolved comments visually distinct

---

### Week 7: Activity Feed
**Goal**: Real-time awareness of team actions

**Backend**:
- [ ] Create database model (activity_events)
- [ ] Write migration: `add_activity.py`
- [ ] Build `ActivityService` (event logging)
- [ ] Add activity hooks to all services (document edits, comments, etc.)
- [ ] Create API router: `/api/v1/activity`
- [ ] Implement filtering (by type, user, date)
- [ ] Implement pagination (cursor-based)
- [ ] Add WebSocket broadcasting for new events

**Frontend**:
- [ ] Create `useActivity.ts` hook
- [ ] Build `ActivityFeed` component
- [ ] Build `ActivityItem` component (with icons)
- [ ] Build `ActivityFilters` component
- [ ] Add real-time updates via WebSocket
- [ ] Add infinite scroll
- [ ] Add "jump to resource" links

**Deliverables**:
- Activity feed shows all team events in real-time
- Users can filter by type/user/document
- Clicking event navigates to resource

---

### Week 8: Analytics & Polish
**Goal**: Team insights and production readiness

**Backend**:
- [ ] Build `AnalyticsService` (aggregate metrics)
- [ ] Create API router: `/api/v1/analytics`
- [ ] Write analytics queries (optimized with indexes)
- [ ] Add caching layer (Redis) for expensive queries
- [ ] Build Celery task for daily metric calculation
- [ ] Add rate limiting on analytics endpoints

**Frontend**:
- [ ] Create `useAnalytics.ts` hook
- [ ] Build `TeamDashboard` page
- [ ] Build `MemberMetrics` component
- [ ] Build `DocumentInsights` component
- [ ] Build `CollaborationTrends` charts (recharts)
- [ ] Add date range selector
- [ ] Add export analytics to CSV

**Polish**:
- [ ] Full end-to-end testing
- [ ] Performance optimization (N+1 queries, caching)
- [ ] Security audit (permission checks, input validation)
- [ ] Documentation (API docs, user guides)
- [ ] Deploy to staging
- [ ] Load testing (100 concurrent users)
- [ ] Bug fixes and refinement

**Deliverables**:
- Analytics dashboard with 10+ key metrics
- Production-ready Phase 2A
- Full test coverage
- User documentation complete

---

## 🎯 Success Metrics

### Adoption Metrics
- **Target**: 80% of users create/join a team within 7 days
- **Measure**: `COUNT(memberships WHERE created_at > NOW() - INTERVAL '7 days') / COUNT(users WHERE created_at > NOW() - INTERVAL '7 days')`

### Engagement Metrics
- **Target**: 90% of team members access shared docs weekly
- **Measure**: `COUNT(DISTINCT user_id FROM activity WHERE event_type = 'document.viewed' AND created_at > NOW() - INTERVAL '7 days') / COUNT(memberships)`

### Collaboration Metrics
- **Target**: 70% of shared documents have comments
- **Measure**: `COUNT(DISTINCT document_id FROM comments) / COUNT(documents WHERE permissions.principal_type = 'organization')`

### Performance Metrics
- **WebSocket latency**: <100ms for edit propagation
- **Sync success rate**: >99.5%
- **Uptime**: >99.9%
- **API response time**: <200ms (p95)

### Business Metrics
- **Team plan adoption**: 15+ teams in first month
- **ACV increase**: $120 → $420 (3.5x)
- **Viral coefficient**: 0.4 (40% of users invite others)
- **Churn reduction**: -20% (teams churn less than individuals)

---

## 🚧 Risk Management

### Technical Risks

**Risk 1: WebSocket Scalability**
- **Impact**: High - Core feature dependency
- **Probability**: Medium
- **Mitigation**: 
  - Redis pub/sub for message routing
  - Sticky sessions on load balancer
  - Connection pooling and limits
  - Graceful degradation (fallback to polling)

**Risk 2: CRDT Conflict Resolution**
- **Impact**: High - Data consistency critical
- **Probability**: Low (Yjs is battle-tested)
- **Mitigation**:
  - Extensive testing with concurrent edits
  - Version history for rollback
  - Monitoring for resolution failures
  - Manual conflict resolution UI as escape hatch

**Risk 3: Permission Check Performance**
- **Impact**: Medium - Affects all operations
- **Probability**: Medium
- **Mitigation**:
  - Aggressive caching (Redis, 5-minute TTL)
  - Database indexes on permission lookups
  - Bulk permission checks
  - Background permission recalculation

### Product Risks

**Risk 4: Feature Complexity**
- **Impact**: Medium - User confusion
- **Probability**: Medium
- **Mitigation**:
  - Progressive disclosure (hide advanced features initially)
  - Onboarding tour for teams
  - Tooltips and contextual help
  - User testing with 5 teams before launch

**Risk 5: Pricing Resistance**
- **Impact**: High - Revenue target at risk
- **Probability**: Medium
- **Mitigation**:
  - Free tier for teams <3 members
  - 30-day trial for paid plans
  - Clear ROI messaging (time saved, etc.)
  - Discount for annual billing

---

## 📚 Resources

### External Documentation
- [Yjs CRDT Documentation](https://docs.yjs.dev/)
- [FastAPI WebSockets Guide](https://fastapi.tiangolo.com/advanced/websockets/)
- [Redis Pub/Sub Patterns](https://redis.io/docs/interact/pubsub/)

### Internal Documents
- `DATABASE_SCHEMA.md` - Full schema reference
- `API_REFERENCE.md` - Endpoint documentation
- `WEBSOCKET_PROTOCOL.md` - WebSocket message format
- `PERMISSION_MODEL.md` - Access control rules

### Code Examples
- `/examples/crdt_integration.py` - Yjs Python bindings
- `/examples/websocket_client.ts` - Frontend WebSocket usage
- `/examples/permission_middleware.py` - Permission decorators

---

## 🎉 Definition of Done

Phase 2A is complete when:

- [ ] All 6 feature sets implemented and tested
- [ ] 15+ beta teams successfully onboarded
- [ ] 80%+ feature adoption rate among teams
- [ ] <0.1% sync failure rate in production
- [ ] Zero critical security issues
- [ ] All documentation complete (user + developer)
- [ ] Load testing passed (100 concurrent users)
- [ ] Metrics dashboard tracking all KPIs
- [ ] Team plan billing integrated
- [ ] Product marketing materials ready

**Sign-off Required**:
- [ ] Engineering Lead
- [ ] Product Manager
- [ ] Security Team
- [ ] Customer Success (beta feedback)

---

## 📞 Team Contacts

**Product Owner**: [Name]  
**Engineering Lead**: [Name]  
**Frontend Lead**: [Name]  
**Backend Lead**: [Name]  
**DevOps**: [Name]

---

*Document Version: 1.0*  
*Last Updated: November 15, 2026*  
*Next Review: End of Week 2*
