"""
Team service for managing organizations and memberships.

This service handles:
- Organization (team) creation and management
- Member invitations and management
- Storage quota tracking
- Team settings
"""

import secrets
from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID

from sqlalchemy import and_, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.team import Invitation, Membership, Organization
from app.services.permission_service import PermissionService


class TeamService:
    """Service for team/organization operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.permission_service = PermissionService(db)
    
    # ==================== Organization Management ====================
    
    async def create_organization(
        self,
        name: str,
        creator_user_id: str,
        plan_type: str = "team",
        storage_limit: int = 10737418240,  # 10GB
    ) -> Organization:
        """
        Create a new organization with the creator as owner.
        
        Args:
            name: Organization name
            creator_user_id: ID of the user creating the org
            plan_type: Plan type (free, team, enterprise)
            storage_limit: Storage limit in bytes
        
        Returns:
            Created Organization
        """
        # Generate unique slug from name
        slug = self._generate_slug(name)
        
        # Check if slug exists
        existing = await self.get_organization_by_slug(slug)
        if existing:
            # Add random suffix if slug exists
            slug = f"{slug}-{secrets.token_hex(4)}"
        
        # Create organization
        org = Organization(
            name=name,
            slug=slug,
            plan_type=plan_type,
            storage_limit=storage_limit,
            storage_used=0,
            settings={},
        )
        
        self.db.add(org)
        await self.db.flush()  # Get org.id without committing
        
        # Create owner membership
        membership = Membership(
            organization_id=org.id,
            user_id=creator_user_id,
            role=Membership.ROLE_OWNER,
            status=Membership.STATUS_ACTIVE,
        )
        
        self.db.add(membership)
        await self.db.commit()
        await self.db.refresh(org)
        
        return org
    
    async def get_organization(self, org_id: UUID) -> Optional[Organization]:
        """Get organization by ID."""
        result = await self.db.execute(
            select(Organization).where(Organization.id == org_id)
        )
        return result.scalar_one_or_none()
    
    async def get_organization_by_slug(self, slug: str) -> Optional[Organization]:
        """Get organization by slug."""
        result = await self.db.execute(
            select(Organization).where(Organization.slug == slug)
        )
        return result.scalar_one_or_none()
    
    async def list_user_organizations(self, user_id: str) -> List[Organization]:
        """List all organizations a user is a member of."""
        result = await self.db.execute(
            select(Organization)
            .join(Membership, Membership.organization_id == Organization.id)
            .where(
                and_(
                    Membership.user_id == user_id,
                    Membership.status == Membership.STATUS_ACTIVE
                )
            )
            .order_by(Organization.created_at.desc())
        )
        return list(result.scalars().all())
    
    async def update_organization(
        self,
        org_id: UUID,
        name: Optional[str] = None,
        settings: Optional[dict] = None,
    ) -> Organization:
        """
        Update organization details.
        
        Args:
            org_id: Organization ID
            name: New name (optional)
            settings: New settings (optional)
        
        Returns:
            Updated Organization
        """
        org = await self.get_organization(org_id)
        if not org:
            raise ValueError(f"Organization {org_id} not found")
        
        if name:
            org.name = name
            org.slug = self._generate_slug(name)
        
        if settings is not None:
            org.settings = settings
        
        org.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(org)
        
        return org
    
    async def delete_organization(self, org_id: UUID) -> bool:
        """
        Delete an organization and all related data.
        
        Args:
            org_id: Organization ID
        
        Returns:
            True if deleted successfully
        """
        org = await self.get_organization(org_id)
        if not org:
            return False
        
        await self.db.delete(org)
        await self.db.commit()
        
        return True
    
    async def update_storage_usage(
        self,
        org_id: UUID,
        bytes_added: int = 0,
        bytes_removed: int = 0
    ) -> Organization:
        """
        Update organization storage usage.
        
        Args:
            org_id: Organization ID
            bytes_added: Bytes to add
            bytes_removed: Bytes to remove
        
        Returns:
            Updated Organization
        """
        org = await self.get_organization(org_id)
        if not org:
            raise ValueError(f"Organization {org_id} not found")
        
        org.storage_used += bytes_added - bytes_removed
        org.storage_used = max(0, org.storage_used)  # Never negative
        
        await self.db.commit()
        await self.db.refresh(org)
        
        return org
    
    # ==================== Membership Management ====================
    
    async def get_membership(
        self,
        org_id: UUID,
        user_id: str
    ) -> Optional[Membership]:
        """Get user's membership in an organization."""
        result = await self.db.execute(
            select(Membership).where(
                and_(
                    Membership.organization_id == org_id,
                    Membership.user_id == user_id
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def list_members(
        self,
        org_id: UUID,
        status: Optional[str] = None
    ) -> List[Membership]:
        """
        List all members of an organization.
        
        Args:
            org_id: Organization ID
            status: Filter by status (optional)
        
        Returns:
            List of Memberships
        """
        query = select(Membership).where(Membership.organization_id == org_id)
        
        if status:
            query = query.where(Membership.status == status)
        
        query = query.order_by(Membership.joined_at.asc())
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def update_member_role(
        self,
        org_id: UUID,
        user_id: str,
        new_role: str
    ) -> Membership:
        """
        Update a member's role.
        
        Args:
            org_id: Organization ID
            user_id: User ID
            new_role: New role (owner, admin, editor, commenter, viewer)
        
        Returns:
            Updated Membership
        """
        if new_role not in Membership.VALID_ROLES:
            raise ValueError(f"Invalid role: {new_role}")
        
        membership = await self.get_membership(org_id, user_id)
        if not membership:
            raise ValueError(f"Membership not found")
        
        membership.role = new_role
        
        await self.db.commit()
        await self.db.refresh(membership)
        
        return membership
    
    async def suspend_member(
        self,
        org_id: UUID,
        user_id: str
    ) -> Membership:
        """Suspend a member."""
        membership = await self.get_membership(org_id, user_id)
        if not membership:
            raise ValueError(f"Membership not found")
        
        membership.status = Membership.STATUS_SUSPENDED
        
        await self.db.commit()
        await self.db.refresh(membership)
        
        return membership
    
    async def activate_member(
        self,
        org_id: UUID,
        user_id: str
    ) -> Membership:
        """Activate a suspended member."""
        membership = await self.get_membership(org_id, user_id)
        if not membership:
            raise ValueError(f"Membership not found")
        
        membership.status = Membership.STATUS_ACTIVE
        
        await self.db.commit()
        await self.db.refresh(membership)
        
        return membership
    
    async def remove_member(
        self,
        org_id: UUID,
        user_id: str
    ) -> bool:
        """
        Remove a member from an organization.
        
        Args:
            org_id: Organization ID
            user_id: User ID to remove
        
        Returns:
            True if removed successfully
        """
        membership = await self.get_membership(org_id, user_id)
        if not membership:
            return False
        
        # Prevent removing last owner
        if membership.role == Membership.ROLE_OWNER:
            owner_count = await self._count_owners(org_id)
            if owner_count <= 1:
                raise ValueError("Cannot remove the last owner")
        
        await self.db.delete(membership)
        await self.db.commit()
        
        return True
    
    async def update_last_active(
        self,
        org_id: UUID,
        user_id: str
    ) -> None:
        """Update member's last active timestamp."""
        membership = await self.get_membership(org_id, user_id)
        if membership:
            membership.last_active_at = datetime.utcnow()
            await self.db.commit()
    
    # ==================== Invitation Management ====================
    
    async def create_invitation(
        self,
        org_id: UUID,
        email: str,
        role: str,
        invited_by_user_id: str,
        expires_in_days: int = 7
    ) -> Invitation:
        """
        Create an invitation to join an organization.
        
        Args:
            org_id: Organization ID
            email: Email to invite
            role: Role to assign when accepted
            invited_by_user_id: User ID of inviter
            expires_in_days: Days until invitation expires
        
        Returns:
            Created Invitation
        """
        if role not in Membership.VALID_ROLES:
            raise ValueError(f"Invalid role: {role}")
        
        # Check if invitation already exists
        existing = await self.get_invitation_by_email(org_id, email)
        if existing and existing.is_valid:
            raise ValueError(f"Active invitation already exists for {email}")
        
        # Generate secure token
        token = secrets.token_urlsafe(32)
        
        # Create invitation
        invitation = Invitation(
            organization_id=org_id,
            email=email,
            role=role,
            token=token,
            invited_by=invited_by_user_id,
            expires_at=datetime.utcnow() + timedelta(days=expires_in_days),
        )
        
        self.db.add(invitation)
        await self.db.commit()
        await self.db.refresh(invitation)
        
        return invitation
    
    async def get_invitation(self, invitation_id: UUID) -> Optional[Invitation]:
        """Get invitation by ID."""
        result = await self.db.execute(
            select(Invitation).where(Invitation.id == invitation_id)
        )
        return result.scalar_one_or_none()
    
    async def get_invitation_by_token(self, token: str) -> Optional[Invitation]:
        """Get invitation by token."""
        result = await self.db.execute(
            select(Invitation).where(Invitation.token == token)
        )
        return result.scalar_one_or_none()
    
    async def get_invitation_by_email(
        self,
        org_id: UUID,
        email: str
    ) -> Optional[Invitation]:
        """Get pending invitation by email."""
        result = await self.db.execute(
            select(Invitation).where(
                and_(
                    Invitation.organization_id == org_id,
                    Invitation.email == email,
                    Invitation.accepted_at.is_(None)
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def list_invitations(
        self,
        org_id: UUID,
        include_expired: bool = False
    ) -> List[Invitation]:
        """
        List all invitations for an organization.
        
        Args:
            org_id: Organization ID
            include_expired: Include expired invitations
        
        Returns:
            List of Invitations
        """
        query = select(Invitation).where(Invitation.organization_id == org_id)
        
        if not include_expired:
            query = query.where(Invitation.expires_at > datetime.utcnow())
        
        query = query.order_by(Invitation.created_at.desc())
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def accept_invitation(
        self,
        token: str,
        user_id: str
    ) -> Membership:
        """
        Accept an invitation and create membership.
        
        Args:
            token: Invitation token
            user_id: User ID accepting the invitation
        
        Returns:
            Created Membership
        """
        invitation = await self.get_invitation_by_token(token)
        
        if not invitation:
            raise ValueError("Invitation not found")
        
        if not invitation.is_valid:
            raise ValueError("Invitation is no longer valid")
        
        # Mark invitation as accepted
        invitation.accepted_at = datetime.utcnow()
        
        # Create membership
        membership = Membership(
            organization_id=invitation.organization_id,
            user_id=user_id,
            role=invitation.role,
            status=Membership.STATUS_ACTIVE,
        )
        
        self.db.add(membership)
        await self.db.commit()
        await self.db.refresh(membership)
        
        return membership
    
    async def revoke_invitation(self, invitation_id: UUID) -> bool:
        """
        Revoke (delete) an invitation.
        
        Args:
            invitation_id: Invitation ID
        
        Returns:
            True if revoked successfully
        """
        invitation = await self.get_invitation(invitation_id)
        if not invitation:
            return False
        
        await self.db.delete(invitation)
        await self.db.commit()
        
        return True
    
    # ==================== Permission Checks ====================
    
    async def check_user_permission(
        self,
        org_id: UUID,
        user_id: str,
        required_role: Optional[str] = None
    ) -> bool:
        """
        Check if user has permission in an organization.
        
        Args:
            org_id: Organization ID
            user_id: User ID
            required_role: Minimum required role (optional)
        
        Returns:
            True if user has permission
        """
        membership = await self.get_membership(org_id, user_id)
        
        if not membership or not membership.is_active:
            return False
        
        if not required_role:
            return True
        
        # Role hierarchy check
        role_hierarchy = {
            Membership.ROLE_OWNER: 5,
            Membership.ROLE_ADMIN: 4,
            Membership.ROLE_EDITOR: 3,
            Membership.ROLE_COMMENTER: 2,
            Membership.ROLE_VIEWER: 1,
        }
        
        user_role_level = role_hierarchy.get(membership.role, 0)
        required_role_level = role_hierarchy.get(required_role, 0)
        
        return user_role_level >= required_role_level
    
    async def get_user_role(
        self,
        org_id: UUID,
        user_id: str
    ) -> Optional[str]:
        """Get user's role in an organization."""
        membership = await self.get_membership(org_id, user_id)
        return membership.role if membership else None
    
    # ==================== Statistics ====================
    
    async def get_member_count(self, org_id: UUID) -> int:
        """Get count of active members."""
        result = await self.db.execute(
            select(func.count(Membership.id)).where(
                and_(
                    Membership.organization_id == org_id,
                    Membership.status == Membership.STATUS_ACTIVE
                )
            )
        )
        return result.scalar() or 0
    
    async def _count_owners(self, org_id: UUID) -> int:
        """Count number of owners in an organization."""
        result = await self.db.execute(
            select(func.count(Membership.id)).where(
                and_(
                    Membership.organization_id == org_id,
                    Membership.role == Membership.ROLE_OWNER,
                    Membership.status == Membership.STATUS_ACTIVE
                )
            )
        )
        return result.scalar() or 0
    
    # ==================== Helper Methods ====================
    
    def _generate_slug(self, name: str) -> str:
        """
        Generate a URL-safe slug from organization name.
        
        Args:
            name: Organization name
        
        Returns:
            URL-safe slug
        """
        import re
        
        # Convert to lowercase and replace spaces with hyphens
        slug = name.lower().strip()
        slug = re.sub(r'[^\w\s-]', '', slug)
        slug = re.sub(r'[-\s]+', '-', slug)
        slug = slug[:100]  # Limit length
        
        return slug
