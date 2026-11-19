"""
Teams API router for organization and membership management.

Endpoints:
- POST /api/v1/teams - Create team
- GET /api/v1/teams - List user's teams
- GET /api/v1/teams/{id} - Get team details
- PATCH /api/v1/teams/{id} - Update team
- DELETE /api/v1/teams/{id} - Delete team
- GET /api/v1/teams/{id}/members - List members
- PATCH /api/v1/teams/{id}/members/{user_id} - Update member role
- DELETE /api/v1/teams/{id}/members/{user_id} - Remove member
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.team import Membership, Organization
from app.services.team_service import TeamService

router = APIRouter(prefix="/api/v1/teams", tags=["teams"])


# ==================== Request/Response Models ====================

class CreateTeamRequest(BaseModel):
    """Request model for creating a team."""
    name: str = Field(..., min_length=1, max_length=255, description="Team name")
    plan_type: str = Field(default="team", description="Plan type: free, team, enterprise")


class UpdateTeamRequest(BaseModel):
    """Request model for updating a team."""
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="New team name")
    settings: Optional[dict] = Field(None, description="Team settings")


class UpdateMemberRoleRequest(BaseModel):
    """Request model for updating member role."""
    role: str = Field(..., description="New role: owner, admin, editor, commenter, viewer")


class TeamResponse(BaseModel):
    """Response model for team data."""
    id: str
    name: str
    slug: str
    plan_type: str
    storage_limit: int
    storage_used: int
    storage_percentage: float
    is_storage_full: bool
    settings: dict
    member_count: Optional[int] = None
    created_at: str
    updated_at: str


class MemberResponse(BaseModel):
    """Response model for member data."""
    id: str
    organization_id: str
    user_id: str
    user_email: Optional[str] = None
    user_name: Optional[str] = None
    role: str
    status: str
    joined_at: str
    last_active_at: str
    permissions: dict


# ==================== Dependency: Get Current User ====================

async def get_current_user_id() -> str:
    """
    Get current authenticated user ID.
    
    TODO: Replace with actual authentication logic from your auth system.
    For now, returns a placeholder.
    """
    # This should be replaced with your actual authentication logic
    # Example: return request.state.user_id or decode JWT token
    return "user_123"  # Placeholder


# ==================== Team Endpoints ====================

@router.post("", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
async def create_team(
    request: CreateTeamRequest,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new team.
    
    The current user becomes the owner of the team.
    """
    service = TeamService(db)
    
    try:
        org = await service.create_organization(
            name=request.name,
            creator_user_id=current_user_id,
            plan_type=request.plan_type
        )
        
        # Get member count
        member_count = await service.get_member_count(org.id)
        
        response_data = org.to_dict()
        response_data["member_count"] = member_count
        
        return TeamResponse(**response_data)
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("", response_model=List[TeamResponse])
async def list_teams(
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    List all teams the current user is a member of.
    """
    service = TeamService(db)
    
    orgs = await service.list_user_organizations(current_user_id)
    
    response = []
    for org in orgs:
        member_count = await service.get_member_count(org.id)
        data = org.to_dict()
        data["member_count"] = member_count
        response.append(TeamResponse(**data))
    
    return response


@router.get("/{team_id}", response_model=TeamResponse)
async def get_team(
    team_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Get team details.
    
    User must be a member of the team.
    """
    service = TeamService(db)
    
    # Check if user is member
    has_access = await service.check_user_permission(team_id, current_user_id)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )
    
    org = await service.get_organization(team_id)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )
    
    member_count = await service.get_member_count(org.id)
    data = org.to_dict()
    data["member_count"] = member_count
    
    return TeamResponse(**data)


@router.patch("/{team_id}", response_model=TeamResponse)
async def update_team(
    team_id: UUID,
    request: UpdateTeamRequest,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Update team details.
    
    User must be owner or admin.
    """
    service = TeamService(db)
    
    # Check if user has admin permission
    has_permission = await service.check_user_permission(
        team_id, current_user_id, required_role=Membership.ROLE_ADMIN
    )
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to update this team"
        )
    
    try:
        org = await service.update_organization(
            org_id=team_id,
            name=request.name,
            settings=request.settings
        )
        
        member_count = await service.get_member_count(org.id)
        data = org.to_dict()
        data["member_count"] = member_count
        
        return TeamResponse(**data)
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_team(
    team_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a team.
    
    Only team owners can delete teams.
    This will also delete all memberships, invitations, and permissions.
    """
    service = TeamService(db)
    
    # Check if user is owner
    has_permission = await service.check_user_permission(
        team_id, current_user_id, required_role=Membership.ROLE_OWNER
    )
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only team owners can delete teams"
        )
    
    success = await service.delete_organization(team_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )
    
    return None


# ==================== Member Endpoints ====================

@router.get("/{team_id}/members", response_model=List[MemberResponse])
async def list_members(
    team_id: UUID,
    status: Optional[str] = None,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    List all members of a team.
    
    User must be a member of the team.
    """
    service = TeamService(db)
    
    # Check if user is member
    has_access = await service.check_user_permission(team_id, current_user_id)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )
    
    memberships = await service.list_members(team_id, status=status)
    
    response = []
    for membership in memberships:
        data = membership.to_dict(include_user=True)
        
        # Extract user info if available
        if "user" in data:
            user_data = data.pop("user")
            data["user_email"] = user_data.get("email")
            data["user_name"] = user_data.get("name")
        
        response.append(MemberResponse(**data))
    
    return response


@router.patch("/{team_id}/members/{user_id}", response_model=MemberResponse)
async def update_member_role(
    team_id: UUID,
    user_id: str,
    request: UpdateMemberRoleRequest,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Update a member's role.
    
    User must be owner or admin to change roles.
    """
    service = TeamService(db)
    
    # Check if user has permission to manage members
    has_permission = await service.check_user_permission(
        team_id, current_user_id, required_role=Membership.ROLE_ADMIN
    )
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to manage members"
        )
    
    try:
        membership = await service.update_member_role(
            org_id=team_id,
            user_id=user_id,
            new_role=request.role
        )
        
        data = membership.to_dict(include_user=True)
        
        # Extract user info if available
        if "user" in data:
            user_data = data.pop("user")
            data["user_email"] = user_data.get("email")
            data["user_name"] = user_data.get("name")
        
        return MemberResponse(**data)
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{team_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    team_id: UUID,
    user_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Remove a member from a team.
    
    User must be owner or admin. Cannot remove the last owner.
    """
    service = TeamService(db)
    
    # Check if user has permission to manage members
    has_permission = await service.check_user_permission(
        team_id, current_user_id, required_role=Membership.ROLE_ADMIN
    )
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to remove members"
        )
    
    try:
        success = await service.remove_member(team_id, user_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Member not found"
            )
        
        return None
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{team_id}/stats")
async def get_team_stats(
    team_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Get team statistics.
    
    Returns member count, storage usage, and other metrics.
    """
    service = TeamService(db)
    
    # Check if user is member
    has_access = await service.check_user_permission(team_id, current_user_id)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )
    
    org = await service.get_organization(team_id)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )
    
    member_count = await service.get_member_count(team_id)
    
    return {
        "team_id": str(team_id),
        "member_count": member_count,
        "storage_used": org.storage_used,
        "storage_limit": org.storage_limit,
        "storage_percentage": org.storage_percentage,
        "is_storage_full": org.is_storage_full,
        "plan_type": org.plan_type,
    }
