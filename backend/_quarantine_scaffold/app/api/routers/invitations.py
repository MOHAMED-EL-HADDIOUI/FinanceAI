"""
Invitations API router for team invitation management.

Endpoints:
- POST /api/v1/invitations - Create invitation
- GET /api/v1/invitations - List invitations (for current team)
- POST /api/v1/invitations/{token}/accept - Accept invitation
- DELETE /api/v1/invitations/{id} - Revoke invitation
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.team import Invitation, Membership
from app.services.team_service import TeamService

router = APIRouter(prefix="/api/v1/invitations", tags=["invitations"])


# ==================== Request/Response Models ====================

class CreateInvitationRequest(BaseModel):
    """Request model for creating an invitation."""
    organization_id: str = Field(..., description="Organization ID")
    email: EmailStr = Field(..., description="Email to invite")
    role: str = Field(..., description="Role: owner, admin, editor, commenter, viewer")
    expires_in_days: int = Field(default=7, ge=1, le=30, description="Days until expiration")


class InvitationResponse(BaseModel):
    """Response model for invitation data."""
    id: str
    organization_id: str
    organization_name: Optional[str] = None
    email: str
    role: str
    token: str
    invited_by: Optional[str] = None
    inviter_email: Optional[str] = None
    created_at: str
    expires_at: str
    accepted_at: Optional[str] = None
    is_expired: bool
    is_accepted: bool
    is_valid: bool


class AcceptInvitationRequest(BaseModel):
    """Request model for accepting an invitation."""
    token: str = Field(..., description="Invitation token")


# ==================== Dependency: Get Current User ====================

async def get_current_user_id() -> str:
    """
    Get current authenticated user ID.
    
    TODO: Replace with actual authentication logic.
    """
    return "user_123"  # Placeholder


# ==================== Invitation Endpoints ====================

@router.post("", response_model=InvitationResponse, status_code=status.HTTP_201_CREATED)
async def create_invitation(
    request: CreateInvitationRequest,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Create an invitation to join a team.
    
    User must be owner or admin of the team.
    """
    service = TeamService(db)
    
    org_id = UUID(request.organization_id)
    
    # Check if user has permission to invite
    has_permission = await service.check_user_permission(
        org_id, current_user_id, required_role=Membership.ROLE_ADMIN
    )
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to invite members"
        )
    
    # Validate role
    if request.role not in Membership.VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role: {request.role}"
        )
    
    try:
        invitation = await service.create_invitation(
            org_id=org_id,
            email=request.email,
            role=request.role,
            invited_by_user_id=current_user_id,
            expires_in_days=request.expires_in_days
        )
        
        # Get organization name
        org = await service.get_organization(org_id)
        
        data = invitation.to_dict()
        data["organization_name"] = org.name if org else None
        
        return InvitationResponse(**data)
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create invitation: {str(e)}"
        )


@router.get("", response_model=List[InvitationResponse])
async def list_invitations(
    organization_id: Optional[str] = None,
    include_expired: bool = False,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    List invitations for a team.
    
    User must be a member of the team to see its invitations.
    """
    service = TeamService(db)
    
    if not organization_id:
        # List invitations from all teams user is part of
        orgs = await service.list_user_organizations(current_user_id)
        
        all_invitations = []
        for org in orgs:
            invites = await service.list_invitations(org.id, include_expired)
            for inv in invites:
                data = inv.to_dict()
                data["organization_name"] = org.name
                all_invitations.append(InvitationResponse(**data))
        
        return all_invitations
    
    # List invitations for specific team
    org_id = UUID(organization_id)
    
    # Check if user is member
    has_access = await service.check_user_permission(org_id, current_user_id)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )
    
    invitations = await service.list_invitations(org_id, include_expired)
    
    # Get organization name
    org = await service.get_organization(org_id)
    
    response = []
    for inv in invitations:
        data = inv.to_dict()
        data["organization_name"] = org.name if org else None
        response.append(InvitationResponse(**data))
    
    return response


@router.post("/{token}/accept", status_code=status.HTTP_200_OK)
async def accept_invitation(
    token: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Accept an invitation and join the team.
    
    The token must be valid (not expired, not already accepted).
    """
    service = TeamService(db)
    
    try:
        membership = await service.accept_invitation(token, current_user_id)
        
        # Get organization details
        org = await service.get_organization(membership.organization_id)
        
        return {
            "success": True,
            "message": f"Successfully joined {org.name if org else 'team'}",
            "membership": membership.to_dict(),
            "organization": org.to_dict() if org else None
        }
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to accept invitation: {str(e)}"
        )


@router.delete("/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_invitation(
    invitation_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Revoke an invitation.
    
    User must be owner or admin of the team.
    """
    service = TeamService(db)
    
    # Get invitation to check organization
    invitation = await service.get_invitation(invitation_id)
    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found"
        )
    
    # Check if user has permission
    has_permission = await service.check_user_permission(
        invitation.organization_id, current_user_id, required_role=Membership.ROLE_ADMIN
    )
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to revoke invitations"
        )
    
    success = await service.revoke_invitation(invitation_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found"
        )
    
    return None


@router.get("/check/{token}")
async def check_invitation(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Check if an invitation token is valid.
    
    This is a public endpoint (no authentication required)
    so users can check invitations before logging in.
    """
    service = TeamService(db)
    
    invitation = await service.get_invitation_by_token(token)
    
    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found"
        )
    
    # Get organization details
    org = await service.get_organization(invitation.organization_id)
    
    return {
        "valid": invitation.is_valid,
        "expired": invitation.is_expired,
        "accepted": invitation.is_accepted,
        "organization_name": org.name if org else None,
        "role": invitation.role,
        "expires_at": invitation.expires_at.isoformat(),
    }


@router.post("/{invitation_id}/resend", response_model=InvitationResponse)
async def resend_invitation(
    invitation_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Resend an invitation (extend expiration).
    
    User must be owner or admin of the team.
    """
    service = TeamService(db)
    
    # Get invitation
    invitation = await service.get_invitation(invitation_id)
    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found"
        )
    
    # Check if user has permission
    has_permission = await service.check_user_permission(
        invitation.organization_id, current_user_id, required_role=Membership.ROLE_ADMIN
    )
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to resend invitations"
        )
    
    # Cannot resend accepted invitations
    if invitation.is_accepted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot resend an accepted invitation"
        )
    
    # Create new invitation with same details
    try:
        new_invitation = await service.create_invitation(
            org_id=invitation.organization_id,
            email=invitation.email,
            role=invitation.role,
            invited_by_user_id=current_user_id,
            expires_in_days=7
        )
        
        # Delete old invitation
        await service.revoke_invitation(invitation_id)
        
        # Get organization name
        org = await service.get_organization(invitation.organization_id)
        
        data = new_invitation.to_dict()
        data["organization_name"] = org.name if org else None
        
        return InvitationResponse(**data)
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to resend invitation: {str(e)}"
        )
