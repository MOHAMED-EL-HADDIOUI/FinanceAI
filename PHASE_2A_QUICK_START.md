# Phase 2A Quick Start Guide

**Last Updated**: November 15, 2026  
**Status**: Week 1-2 Complete (Foundation Layer)

---

## 🚀 Getting Started

### Prerequisites
- Phase 1 fully deployed and working
- PostgreSQL database
- Python 3.10+
- Redis (required for Week 3-4 real-time features)

---

## 📦 Installation

### 1. Run Database Migration
```bash
cd backend

# Apply the new migration
alembic upgrade head

# Verify tables created
psql $DATABASE_URL -c "\dt"
# Should see: organizations, memberships, invitations, permissions, activity_events
```

### 2. Verify API Registration
The routers are already registered in `main.py`. Restart your backend:

```bash
# Development
uvicorn app.main:app --reload --port 8000

# Production
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

### 3. Test API Endpoints
```bash
# Health check
curl http://localhost:8000/api/v1/system/health

# List teams (should return empty array initially)
curl http://localhost:8000/api/v1/teams \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## 🎯 Quick Testing Workflow

### Step 1: Create a Team
```bash
curl -X POST http://localhost:8000/api/v1/teams \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "name": "Engineering Team",
    "plan_type": "team"
  }'
```

**Response:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Engineering Team",
  "slug": "engineering-team",
  "plan_type": "team",
  "storage_limit": 10737418240,
  "storage_used": 0,
  "storage_percentage": 0.0,
  "is_storage_full": false,
  "member_count": 1,
  "created_at": "2026-11-15T10:00:00Z",
  "updated_at": "2026-11-15T10:00:00Z"
}
```

### Step 2: Invite a Member
```bash
curl -X POST http://localhost:8000/api/v1/invitations \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "organization_id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "colleague@company.com",
    "role": "editor",
    "expires_in_days": 7
  }'
```

**Response:**
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "organization_id": "550e8400-e29b-41d4-a716-446655440000",
  "organization_name": "Engineering Team",
  "email": "colleague@company.com",
  "role": "editor",
  "token": "Xj8kL2mN9pQ3rS5tU7vW8xY0zA1bC2dE3fG4hI5jK6",
  "is_valid": true,
  "is_expired": false,
  "is_accepted": false,
  "created_at": "2026-11-15T10:05:00Z",
  "expires_at": "2026-11-22T10:05:00Z"
}
```

### Step 3: Check Invitation
```bash
# Public endpoint (no auth required)
curl http://localhost:8000/api/v1/invitations/check/Xj8kL2mN9pQ3rS5tU7vW8xY0zA1bC2dE3fG4hI5jK6
```

**Response:**
```json
{
  "valid": true,
  "expired": false,
  "accepted": false,
  "organization_name": "Engineering Team",
  "role": "editor",
  "expires_at": "2026-11-22T10:05:00Z"
}
```

### Step 4: Accept Invitation
```bash
# User must be logged in
curl -X POST http://localhost:8000/api/v1/invitations/Xj8kL2mN9pQ3rS5tU7vW8xY0zA1bC2dE3fG4hI5jK6/accept \
  -H "Authorization: Bearer INVITEE_TOKEN"
```

**Response:**
```json
{
  "success": true,
  "message": "Successfully joined Engineering Team",
  "membership": {
    "id": "770e8400-e29b-41d4-a716-446655440002",
    "organization_id": "550e8400-e29b-41d4-a716-446655440000",
    "user_id": "user_456",
    "role": "editor",
    "status": "active",
    "joined_at": "2026-11-15T10:10:00Z"
  }
}
```

### Step 5: List Members
```bash
curl http://localhost:8000/api/v1/teams/550e8400-e29b-41d4-a716-446655440000/members \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response:**
```json
[
  {
    "id": "880e8400-e29b-41d4-a716-446655440003",
    "organization_id": "550e8400-e29b-41d4-a716-446655440000",
    "user_id": "user_123",
    "user_email": "admin@company.com",
    "role": "owner",
    "status": "active",
    "joined_at": "2026-11-15T10:00:00Z",
    "permissions": {
      "can_manage_members": true,
      "can_edit_documents": true,
      "can_comment": true
    }
  },
  {
    "id": "770e8400-e29b-41d4-a716-446655440002",
    "organization_id": "550e8400-e29b-41d4-a716-446655440000",
    "user_id": "user_456",
    "user_email": "colleague@company.com",
    "role": "editor",
    "status": "active",
    "joined_at": "2026-11-15T10:10:00Z",
    "permissions": {
      "can_manage_members": false,
      "can_edit_documents": true,
      "can_comment": true
    }
  }
]
```

### Step 6: Grant Document Permission
```python
from app.services.permission_service import PermissionService
from uuid import UUID

# In your document upload/share endpoint
permission_service = PermissionService(db)

# Grant organization-wide access to a document
await permission_service.grant_permission(
    resource_type="document",
    resource_id=UUID("990e8400-e29b-41d4-a716-446655440004"),
    principal_type="organization",
    principal_id=UUID("550e8400-e29b-41d4-a716-446655440000"),
    permission_level="editor",
    granted_by_user_id="user_123"
)

# Now all "Engineering Team" members can edit this document
```

### Step 7: Check Access Before Operations
```python
# Before allowing document edit
from app.services.team_service import TeamService
from app.services.permission_service import PermissionService

team_service = TeamService(db)
permission_service = PermissionService(db)

# Get user's organizations
user_orgs = await team_service.list_user_organizations(current_user_id)
user_org_ids = [org.id for org in user_orgs]

# Check if user can edit the document
has_access = await permission_service.check_access(
    user_id=current_user_id,
    user_org_ids=user_org_ids,
    resource_type="document",
    resource_id=document_id,
    required_level="editor"
)

if not has_access:
    raise HTTPException(403, "You don't have permission to edit this document")

# Proceed with edit...
```

---

## 🔧 Integration with Existing Code

### 1. Update Document Upload to Support Teams
```python
# In your documents router
from app.services.permission_service import PermissionService

@router.post("/upload")
async def upload_document(
    file: UploadFile,
    organization_id: Optional[str] = None,  # NEW: Team ID
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    # ... existing upload logic ...
    
    # NEW: Grant team access if organization_id provided
    if organization_id:
        permission_service = PermissionService(db)
        await permission_service.grant_permission(
            resource_type="document",
            resource_id=document.id,
            principal_type="organization",
            principal_id=UUID(organization_id),
            permission_level="editor",
            granted_by_user_id=current_user_id
        )
    else:
        # Grant personal access
        await permission_service.grant_permission(
            resource_type="document",
            resource_id=document.id,
            principal_type="user",
            principal_id=UUID(current_user_id),
            permission_level="owner",
            granted_by_user_id=current_user_id
        )
    
    return {"id": str(document.id), "title": document.title}
```

### 2. Filter Documents by Team Access
```python
# In your documents list endpoint
from app.services.permission_service import PermissionService

@router.get("/documents")
async def list_documents(
    organization_id: Optional[str] = None,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    permission_service = PermissionService(db)
    team_service = TeamService(db)
    
    # Get user's organizations
    user_orgs = await team_service.list_user_organizations(current_user_id)
    user_org_ids = [org.id for org in user_orgs]
    
    # Get all document IDs user can access
    accessible_doc_ids = await permission_service.list_accessible_resources(
        user_id=current_user_id,
        user_org_ids=user_org_ids,
        resource_type="document",
        min_permission_level="viewer"
    )
    
    # Filter by organization if specified
    if organization_id:
        org_doc_ids = await permission_service.list_accessible_resources(
            user_id=current_user_id,
            user_org_ids=[UUID(organization_id)],
            resource_type="document",
            min_permission_level="viewer"
        )
        accessible_doc_ids = list(set(accessible_doc_ids) & set(org_doc_ids))
    
    # Query documents
    documents = await db.execute(
        select(Document)
        .where(Document.id.in_(accessible_doc_ids))
        .order_by(Document.created_at.desc())
    )
    
    return [doc.to_dict() for doc in documents.scalars().all()]
```

---

## 🧪 Testing Checklist

### Backend Tests
```bash
cd backend

# Run unit tests
pytest tests/services/test_team_service.py
pytest tests/services/test_permission_service.py

# Run integration tests
pytest tests/api/test_teams.py
pytest tests/api/test_invitations.py

# Check coverage
pytest --cov=app/services --cov=app/api/routers --cov-report=html
```

### Manual Testing
- [ ] Create team
- [ ] Invite member
- [ ] Accept invitation
- [ ] List members
- [ ] Update member role
- [ ] Remove member
- [ ] Grant document permission
- [ ] Check document access
- [ ] List accessible documents

---

## 📊 Monitoring

### Database Queries to Monitor
```sql
-- Count organizations
SELECT COUNT(*) FROM organizations;

-- Count active memberships
SELECT COUNT(*) FROM memberships WHERE status = 'active';

-- Count pending invitations
SELECT COUNT(*) FROM invitations WHERE accepted_at IS NULL AND expires_at > NOW();

-- Top 5 teams by member count
SELECT o.name, COUNT(m.id) as member_count
FROM organizations o
LEFT JOIN memberships m ON m.organization_id = o.id AND m.status = 'active'
GROUP BY o.id, o.name
ORDER BY member_count DESC
LIMIT 5;

-- Storage usage by team
SELECT o.name, 
       o.storage_used / 1073741824.0 as storage_gb,
       o.storage_limit / 1073741824.0 as limit_gb,
       (o.storage_used::float / o.storage_limit * 100) as usage_percent
FROM organizations o
ORDER BY usage_percent DESC;
```

### Key Metrics
- **Teams created**: `SELECT COUNT(*) FROM organizations`
- **Active members**: `SELECT COUNT(*) FROM memberships WHERE status='active'`
- **Invitations sent**: `SELECT COUNT(*) FROM invitations`
- **Invitation acceptance rate**: `SELECT (COUNT(CASE WHEN accepted_at IS NOT NULL THEN 1 END)::float / COUNT(*) * 100) FROM invitations`

---

## 🔒 Security Checklist

- [x] Role-based access control implemented
- [x] Permission checks on all team operations
- [x] Secure invitation tokens (32-byte URL-safe)
- [x] Foreign key constraints prevent orphaned data
- [x] Audit trail for all actions (ActivityEvent table)
- [ ] Rate limiting on invitation endpoints (Week 3-4)
- [ ] Email verification for invitations (Week 3-4)
- [ ] Permission caching with Redis (Week 3-4)

---

## 🐛 Common Issues & Solutions

### Issue: "Table 'organizations' does not exist"
**Solution**: Run the migration
```bash
cd backend
alembic upgrade head
```

### Issue: "Team router not found"
**Solution**: Check `main.py` includes both routers:
```python
from app.api.routers import teams, invitations
app.include_router(teams.router)
app.include_router(invitations.router)
```

### Issue: "get_current_user_id() returns placeholder"
**Solution**: This is expected for Week 1-2. Wire your actual authentication in Week 3-4:
```python
async def get_current_user_id(token: str = Depends(oauth2_scheme)) -> str:
    # Your auth logic here
    payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    return payload.get("sub")
```

### Issue: "Permission denied on team operation"
**Solution**: Check user's role and membership status:
```python
membership = await team_service.get_membership(org_id, user_id)
print(f"Role: {membership.role}, Status: {membership.status}")
```

---

## 📚 Next Steps

### Week 3-4: Real-Time Infrastructure
1. Set up Redis for presence and pub/sub
2. Implement WebSocket manager
3. Integrate Yjs CRDT for collaborative editing
4. Build presence system with live cursors
5. Create frontend WebSocket hooks

### Frontend Integration (Week 3-4)
1. Create `useTeam.ts` hook
2. Create `useInvitations.ts` hook
3. Build team settings page
4. Build member management UI
5. Build invitation flow UI

---

## 💡 Tips & Best Practices

### 1. Always Check Permissions
```python
# GOOD
has_access = await permission_service.check_access(...)
if not has_access:
    raise HTTPException(403)

# BAD - Assuming access
document = await get_document(id)
```

### 2. Use Organization Access for Team Documents
```python
# Team document - grant org permission
await permission_service.grant_permission(
    principal_type="organization",
    principal_id=org_id,
    ...
)

# Personal document - grant user permission
await permission_service.grant_permission(
    principal_type="user",
    principal_id=user_id,
    ...
)
```

### 3. Track Storage Usage
```python
# After document upload
await team_service.update_storage_usage(
    org_id=org_id,
    bytes_added=file_size
)

# After document deletion
await team_service.update_storage_usage(
    org_id=org_id,
    bytes_removed=file_size
)
```

### 4. Update Last Active
```python
# On each API call from a team member
await team_service.update_last_active(org_id, user_id)
```

---

## 📞 Support

### Questions?
- Review `PHASE_2A_KICKOFF.md` for full specifications
- Review `PHASE_2A_WEEK1-2_COMPLETE.md` for implementation details
- Check API responses for detailed error messages

### Found a Bug?
1. Check database migration was applied
2. Verify routers are registered
3. Check authentication returns valid user ID
4. Review logs for detailed error traces

---

*Document Version: 1.0*  
*Last Updated: November 15, 2026*  
*Status: Week 1-2 Foundation Complete*
