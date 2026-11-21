"""
Permission service for fine-grained access control.

This service handles:
- Resource permissions (documents, folders)
- Permission inheritance
- Access control checks
- Permission caching
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.permission import Permission


class PermissionService:
    """Service for permission operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ==================== Permission Management ====================
    
    async def grant_permission(
        self,
        resource_type: str,
        resource_id: UUID,
        principal_type: str,
        principal_id: UUID,
        permission_level: str,
        granted_by_user_id: Optional[str] = None,
        expires_at: Optional[datetime] = None
    ) -> Permission:
        """
        Grant a permission on a resource.
        
        Args:
            resource_type: Type of resource (document, folder)
            resource_id: ID of the resource
            principal_type: Type of principal (user, organization)
            principal_id: ID of the user or organization
            permission_level: Access level (owner, editor, commenter, viewer)
            granted_by_user_id: User granting the permission (optional)
            expires_at: Expiration datetime (optional)
        
        Returns:
            Created Permission
        
        Raises:
            ValueError: If invalid resource/principal type or permission level
        """
        # Validate inputs
        if resource_type not in Permission.VALID_RESOURCE_TYPES:
            raise ValueError(f"Invalid resource type: {resource_type}")
        
        if principal_type not in Permission.VALID_PRINCIPAL_TYPES:
            raise ValueError(f"Invalid principal type: {principal_type}")
        
        if permission_level not in Permission.VALID_LEVELS:
            raise ValueError(f"Invalid permission level: {permission_level}")
        
        # Check if permission already exists
        existing = await self.get_permission(
            resource_type, resource_id, principal_type, principal_id
        )
        
        if existing:
            # Update existing permission
            existing.permission_level = permission_level
            existing.granted_by = granted_by_user_id
            existing.granted_at = datetime.utcnow()
            existing.expires_at = expires_at
            
            await self.db.commit()
            await self.db.refresh(existing)
            
            return existing
        
        # Create new permission
        permission = Permission(
            resource_type=resource_type,
            resource_id=resource_id,
            principal_type=principal_type,
            principal_id=principal_id,
            permission_level=permission_level,
            granted_by=granted_by_user_id,
            expires_at=expires_at,
        )
        
        self.db.add(permission)
        await self.db.commit()
        await self.db.refresh(permission)
        
        return permission
    
    async def get_permission(
        self,
        resource_type: str,
        resource_id: UUID,
        principal_type: str,
        principal_id: UUID
    ) -> Optional[Permission]:
        """Get a specific permission."""
        result = await self.db.execute(
            select(Permission).where(
                and_(
                    Permission.resource_type == resource_type,
                    Permission.resource_id == resource_id,
                    Permission.principal_type == principal_type,
                    Permission.principal_id == principal_id
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def list_permissions(
        self,
        resource_type: Optional[str] = None,
        resource_id: Optional[UUID] = None,
        principal_type: Optional[str] = None,
        principal_id: Optional[UUID] = None
    ) -> List[Permission]:
        """
        List permissions with optional filters.
        
        Args:
            resource_type: Filter by resource type (optional)
            resource_id: Filter by resource ID (optional)
            principal_type: Filter by principal type (optional)
            principal_id: Filter by principal ID (optional)
        
        Returns:
            List of Permissions
        """
        query = select(Permission)
        
        conditions = []
        if resource_type:
            conditions.append(Permission.resource_type == resource_type)
        if resource_id:
            conditions.append(Permission.resource_id == resource_id)
        if principal_type:
            conditions.append(Permission.principal_type == principal_type)
        if principal_id:
            conditions.append(Permission.principal_id == principal_id)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def revoke_permission(
        self,
        resource_type: str,
        resource_id: UUID,
        principal_type: str,
        principal_id: UUID
    ) -> bool:
        """
        Revoke a permission.
        
        Args:
            resource_type: Type of resource
            resource_id: ID of the resource
            principal_type: Type of principal
            principal_id: ID of the principal
        
        Returns:
            True if permission was revoked
        """
        permission = await self.get_permission(
            resource_type, resource_id, principal_type, principal_id
        )
        
        if not permission:
            return False
        
        await self.db.delete(permission)
        await self.db.commit()
        
        return True
    
    async def revoke_all_permissions(
        self,
        resource_type: str,
        resource_id: UUID
    ) -> int:
        """
        Revoke all permissions on a resource.
        
        Args:
            resource_type: Type of resource
            resource_id: ID of the resource
        
        Returns:
            Number of permissions revoked
        """
        permissions = await self.list_permissions(
            resource_type=resource_type,
            resource_id=resource_id
        )
        
        count = len(permissions)
        
        for permission in permissions:
            await self.db.delete(permission)
        
        await self.db.commit()
        
        return count
    
    # ==================== Access Control Checks ====================
    
    async def check_access(
        self,
        user_id: str,
        user_org_ids: List[UUID],
        resource_type: str,
        resource_id: UUID,
        required_level: str = Permission.LEVEL_VIEWER
    ) -> bool:
        """
        Check if a user has access to a resource.
        
        This method checks both:
        1. Direct user permissions
        2. Organization permissions (if user is member)
        
        Args:
            user_id: User ID to check
            user_org_ids: List of organization IDs user belongs to
            resource_type: Type of resource
            resource_id: ID of the resource
            required_level: Minimum required permission level
        
        Returns:
            True if user has required access level
        """
        # Get permission level hierarchy
        level_hierarchy = {
            Permission.LEVEL_OWNER: 4,
            Permission.LEVEL_EDITOR: 3,
            Permission.LEVEL_COMMENTER: 2,
            Permission.LEVEL_VIEWER: 1,
        }
        
        required_level_value = level_hierarchy.get(required_level, 0)
        
        # Check direct user permission
        user_permission = await self.get_permission(
            resource_type=resource_type,
            resource_id=resource_id,
            principal_type=Permission.PRINCIPAL_USER,
            principal_id=UUID(user_id)
        )
        
        if user_permission and user_permission.is_active:
            user_level = level_hierarchy.get(user_permission.permission_level, 0)
            if user_level >= required_level_value:
                return True
        
        # Check organization permissions
        for org_id in user_org_ids:
            org_permission = await self.get_permission(
                resource_type=resource_type,
                resource_id=resource_id,
                principal_type=Permission.PRINCIPAL_ORGANIZATION,
                principal_id=org_id
            )
            
            if org_permission and org_permission.is_active:
                org_level = level_hierarchy.get(org_permission.permission_level, 0)
                if org_level >= required_level_value:
                    return True
        
        return False
    
    async def get_user_permission_level(
        self,
        user_id: str,
        user_org_ids: List[UUID],
        resource_type: str,
        resource_id: UUID
    ) -> Optional[str]:
        """
        Get the highest permission level a user has on a resource.
        
        Args:
            user_id: User ID
            user_org_ids: List of organization IDs user belongs to
            resource_type: Type of resource
            resource_id: ID of the resource
        
        Returns:
            Highest permission level (owner/editor/commenter/viewer) or None
        """
        level_hierarchy = {
            Permission.LEVEL_OWNER: 4,
            Permission.LEVEL_EDITOR: 3,
            Permission.LEVEL_COMMENTER: 2,
            Permission.LEVEL_VIEWER: 1,
        }
        
        highest_level = 0
        highest_level_name = None
        
        # Check direct user permission
        user_permission = await self.get_permission(
            resource_type=resource_type,
            resource_id=resource_id,
            principal_type=Permission.PRINCIPAL_USER,
            principal_id=UUID(user_id)
        )
        
        if user_permission and user_permission.is_active:
            level_value = level_hierarchy.get(user_permission.permission_level, 0)
            if level_value > highest_level:
                highest_level = level_value
                highest_level_name = user_permission.permission_level
        
        # Check organization permissions
        for org_id in user_org_ids:
            org_permission = await self.get_permission(
                resource_type=resource_type,
                resource_id=resource_id,
                principal_type=Permission.PRINCIPAL_ORGANIZATION,
                principal_id=org_id
            )
            
            if org_permission and org_permission.is_active:
                level_value = level_hierarchy.get(org_permission.permission_level, 0)
                if level_value > highest_level:
                    highest_level = level_value
                    highest_level_name = org_permission.permission_level
        
        return highest_level_name
    
    async def list_accessible_resources(
        self,
        user_id: str,
        user_org_ids: List[UUID],
        resource_type: str,
        min_permission_level: str = Permission.LEVEL_VIEWER
    ) -> List[UUID]:
        """
        List all resource IDs a user can access.
        
        Args:
            user_id: User ID
            user_org_ids: List of organization IDs user belongs to
            resource_type: Type of resource
            min_permission_level: Minimum required permission level
        
        Returns:
            List of resource IDs user can access
        """
        level_hierarchy = {
            Permission.LEVEL_OWNER: 4,
            Permission.LEVEL_EDITOR: 3,
            Permission.LEVEL_COMMENTER: 2,
            Permission.LEVEL_VIEWER: 1,
        }
        
        required_level_value = level_hierarchy.get(min_permission_level, 0)
        
        # Build query for user + organization permissions
        principal_conditions = [
            and_(
                Permission.principal_type == Permission.PRINCIPAL_USER,
                Permission.principal_id == UUID(user_id)
            )
        ]
        
        for org_id in user_org_ids:
            principal_conditions.append(
                and_(
                    Permission.principal_type == Permission.PRINCIPAL_ORGANIZATION,
                    Permission.principal_id == org_id
                )
            )
        
        # Get all permissions
        result = await self.db.execute(
            select(Permission).where(
                and_(
                    Permission.resource_type == resource_type,
                    or_(*principal_conditions)
                )
            )
        )
        
        permissions = result.scalars().all()
        
        # Filter by permission level and active status
        resource_ids = set()
        for perm in permissions:
            if not perm.is_active:
                continue
            
            level_value = level_hierarchy.get(perm.permission_level, 0)
            if level_value >= required_level_value:
                resource_ids.add(perm.resource_id)
        
        return list(resource_ids)
    
    # ==================== Bulk Operations ====================
    
    async def bulk_grant_permissions(
        self,
        resource_type: str,
        resource_id: UUID,
        principals: List[tuple],  # [(principal_type, principal_id, permission_level)]
        granted_by_user_id: Optional[str] = None
    ) -> List[Permission]:
        """
        Grant multiple permissions at once.
        
        Args:
            resource_type: Type of resource
            resource_id: ID of the resource
            principals: List of (principal_type, principal_id, permission_level) tuples
            granted_by_user_id: User granting the permissions (optional)
        
        Returns:
            List of created/updated Permissions
        """
        permissions = []
        
        for principal_type, principal_id, permission_level in principals:
            permission = await self.grant_permission(
                resource_type=resource_type,
                resource_id=resource_id,
                principal_type=principal_type,
                principal_id=principal_id,
                permission_level=permission_level,
                granted_by_user_id=granted_by_user_id
            )
            permissions.append(permission)
        
        return permissions
    
    async def copy_permissions(
        self,
        source_resource_type: str,
        source_resource_id: UUID,
        target_resource_type: str,
        target_resource_id: UUID,
        granted_by_user_id: Optional[str] = None
    ) -> List[Permission]:
        """
        Copy all permissions from one resource to another.
        
        Args:
            source_resource_type: Source resource type
            source_resource_id: Source resource ID
            target_resource_type: Target resource type
            target_resource_id: Target resource ID
            granted_by_user_id: User granting the permissions (optional)
        
        Returns:
            List of created Permissions on target
        """
        # Get all permissions from source
        source_permissions = await self.list_permissions(
            resource_type=source_resource_type,
            resource_id=source_resource_id
        )
        
        # Create same permissions on target
        target_permissions = []
        
        for perm in source_permissions:
            if not perm.is_active:
                continue
            
            target_perm = await self.grant_permission(
                resource_type=target_resource_type,
                resource_id=target_resource_id,
                principal_type=perm.principal_type,
                principal_id=perm.principal_id,
                permission_level=perm.permission_level,
                granted_by_user_id=granted_by_user_id
            )
            target_permissions.append(target_perm)
        
        return target_permissions
