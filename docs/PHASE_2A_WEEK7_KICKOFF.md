# 🚀 Phase 2A Week 7 Kickoff: Activity Feed & Timeline

**Timeline**: Week 7 of 8  
**Status**: 🟡 **Starting**  
**Estimated Scope**: 1,800+ LOC, 6 files

---

## 🎯 Overview

Build a comprehensive **unified activity feed and timeline** that aggregates all collaboration events into a single, filterable, searchable stream with analytics and export capabilities.

### Goals
1. Unified activity timeline across all events
2. Advanced filtering and search
3. Activity analytics and insights
4. Export functionality (CSV, JSON)
5. Real-time activity stream
6. Activity grouping and aggregation

---

## 📋 Features Breakdown

### 1. Unified Activity Feed
- **All Events**: Comments, mentions, documents, teams, permissions
- **Timeline View**: Chronological stream
- **Grouped View**: Group by document/user/day
- **Infinite Scroll**: Load more on scroll
- **Real-Time**: Live updates via WebSocket

### 2. Advanced Filtering
- **By Type**: Filter specific event types
- **By User**: Filter by actor
- **By Document**: Filter by resource
- **By Date Range**: Custom date filters
- **By Organization**: Filter by org
- **Saved Filters**: Save filter presets

### 3. Activity Search
- **Full-Text**: Search across all activity
- **Metadata Search**: Search by fields
- **Combined Filters**: Search + filters
- **Autocomplete**: Search suggestions

### 4. Activity Analytics
- **Event Counts**: Total by type
- **Time Series**: Activity over time
- **Top Contributors**: Most active users
- **Top Documents**: Most active docs
- **Engagement Metrics**: Comments, reactions, etc.
- **Charts**: Visual analytics

### 5. Export Functionality
- **CSV Export**: Spreadsheet format
- **JSON Export**: Raw data
- **Filtered Export**: Export current view
- **Scheduled Export**: Auto-export daily/weekly
- **Email Reports**: Digest emails

---

## 🛠️ Implementation Plan

### Phase 1: Backend Enhancement (Day 1-2)

**Note**: We already have `activity_events` table and `ActivityService` from Week 3-4. We'll enhance them for the unified feed.

**Tasks**:
- [ ] Enhance ActivityService with feed methods
- [ ] Add feed filtering and pagination
- [ ] Add activity search
- [ ] Add activity grouping
- [ ] Add analytics methods
- [ ] Add export methods

### Phase 2: Backend API (Day 3-4)

**Files to Create**:
1. `backend/app/api/routers/activity_feed.py` - Feed endpoints

**Endpoints**:
- `GET /api/v1/activity-feed` - Unified feed
- `GET /api/v1/activity-feed/search` - Search
- `GET /api/v1/activity-feed/analytics` - Analytics
- `GET /api/v1/activity-feed/export` - Export
- `GET /api/v1/activity-feed/grouped` - Grouped view

**Tasks**:
- [ ] Create activity feed router
- [ ] Implement feed endpoints
- [ ] Add search endpoint
- [ ] Add analytics endpoint
- [ ] Add export endpoint
- [ ] Register router

### Phase 3: Frontend Hooks (Day 5-6)

**Files to Create**:
2. `frontend/src/hooks/useActivityFeed.ts` - Activity feed hook
3. `frontend/src/hooks/useActivityAnalytics.ts` - Analytics hook

**Tasks**:
- [ ] useActivityFeed hook
  - Fetch unified feed
  - Real-time updates
  - Filtering
  - Pagination
  - Search
- [ ] useActivityAnalytics hook
  - Fetch analytics
  - Time series data
  - Top contributors
  - Charts data

### Phase 4: Frontend Components (Day 7-8)

**Files to Create**:
4. `frontend/src/components/activity/ActivityFeedView.tsx` - Main feed
5. `frontend/src/components/activity/ActivityFilters.tsx` - Filter panel
6. `frontend/src/components/activity/ActivityAnalytics.tsx` - Analytics dashboard

**Tasks**:
- [ ] ActivityFeedView component
  - Timeline view
  - Grouped view
  - Infinite scroll
  - Real-time updates
- [ ] ActivityFilters component
  - Type filters
  - User/document filters
  - Date range picker
  - Saved filters
- [ ] ActivityAnalytics component
  - Charts (time series, pie, bar)
  - Metrics cards
  - Top lists
  - Export button

---

## 🎨 UI/UX Design

### Activity Feed Layout
```
┌─────────────────────────────────────────────────────────────┐
│ Activity Feed                    [Filters ▼] [Analytics]    │
├─────────────────────────────────────────────────────────────┤
│ 📊 Showing 247 activities • Today: 12 • This week: 89      │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│ ● Today                                                      │
│   └─ 10:30 AM • @john commented on "Budget Report"         │
│                  "Let's review this section"                │
│                  📄 Budget Report                           │
│                                                              │
│   └─ 09:15 AM • @jane resolved comment in "Q3 Plan"        │
│                  ✅ Marked as resolved                      │
│                                                              │
│ ● Yesterday                                                  │
│   └─ 5:45 PM • @mike mentioned you in "Strategy Doc"       │
│                  "@alice can you take a look?"              │
│                                                              │
│   └─ 2:30 PM • New document: "Market Analysis"             │
│                  📝 Created by @sarah                       │
│                                                              │
│ [Load more...]                                              │
└─────────────────────────────────────────────────────────────┘
```

### Activity Analytics Dashboard
```
┌─────────────────────────────────────────────────────────────┐
│ Activity Analytics               [Export] [Date Range ▼]    │
├─────────────────────────────────────────────────────────────┤
│ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐           │
│ │ 1,247   │ │ 89      │ │ 156     │ │ 23      │           │
│ │ Events  │ │ Today   │ │ Comments│ │ Users   │           │
│ └─────────┘ └─────────┘ └─────────┘ └─────────┘           │
│                                                              │
│ Activity Over Time                                          │
│ ┌─────────────────────────────────────────────────────────┐│
│ │     •                                                    ││
│ │    • •         •                                        ││
│ │   •   •   •   • •                                       ││
│ │  •     • •   •   •                                      ││
│ │ •       •           •                                   ││
│ └─────────────────────────────────────────────────────────┘│
│ Mon  Tue  Wed  Thu  Fri  Sat  Sun                          │
│                                                              │
│ Top Contributors          Event Types                       │
│ 1. @john     (45)        💬 Comments (234)                 │
│ 2. @jane     (38)        ✅ Resolved  (89)                 │
│ 3. @mike     (29)        📄 Documents (67)                 │
│ 4. @sarah    (24)        👤 Mentions  (45)                 │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 Estimated Metrics

| Metric | Estimate |
|--------|----------|
| Total Files | 6 |
| Backend Files | 1 (enhancement) |
| Frontend Files | 5 |
| Lines of Code | 1,800+ |
| API Endpoints | 5 |
| React Hooks | 2 |
| React Components | 3 |

---

## ✅ Success Criteria

- [ ] Users can see unified activity feed
- [ ] Filter by type, user, document, date
- [ ] Search across all activities
- [ ] View activity analytics
- [ ] Export to CSV/JSON
- [ ] Real-time activity updates
- [ ] Infinite scroll loading
- [ ] Grouped timeline view
- [ ] Activity charts and metrics

---

**Ready to build Week 7!** 🚀
