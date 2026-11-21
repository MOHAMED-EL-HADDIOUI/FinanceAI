"""
Add teams and permissions tables.

Revision ID: add_teams_permissions
Revises: add_search_tables
Create Date: 2026-11-15 10:00:00.000000

This migration creates the foundation for Phase 2A:
- Organizations (teams)
- Memberships (user-team relationships)
- Invitations (pending team invites)
- Permissions (resource access control)
- ActivityEvents (audit trail)
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = 'add_teams_permissions'
down_revision = 'add_search_tables'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create teams and permissions tables."""
    
    # 1. Organizations table
    op.create_table(
        'organizations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('slug', sa.String(100), nullable=False, unique=True),
        sa.Column('plan_type', sa.String(50), nullable=False, default='team'),
        sa.Column('storage_limit', sa.BigInteger(), nullable=False, default=10737418240),
        sa.Column('storage_used', sa.BigInteger(), nullable=False, default=0),
        sa.Column('settings', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    
    # Indexes for organizations
    op.create_index('idx_org_name', 'organizations', ['name'])
    op.create_index('idx_org_slug', 'organizations', ['slug'], unique=True)
    
    
    # 2. Memberships table
    op.create_table(
        'memberships',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('organization_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),  # String to match existing users table
        sa.Column('role', sa.String(50), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, default='active'),
        sa.Column('joined_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('last_active_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('organization_id', 'user_id', name='uq_org_user'),
    )
    
    # Indexes for memberships
    op.create_index('idx_membership_org', 'memberships', ['organization_id'])
    op.create_index('idx_membership_user', 'memberships', ['user_id'])
    op.create_index('idx_membership_status', 'memberships', ['status'])
    
    
    # 3. Invitations table
    op.create_table(
        'invitations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('organization_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('role', sa.String(50), nullable=False),
        sa.Column('token', sa.String(255), nullable=False, unique=True),
        sa.Column('invited_by', sa.String(), nullable=True),  # String to match users table
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('accepted_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['invited_by'], ['users.id'], ondelete='SET NULL'),
    )
    
    # Indexes for invitations
    op.create_index('idx_invitation_token', 'invitations', ['token'], unique=True)
    op.create_index('idx_invitation_email_org', 'invitations', ['email', 'organization_id'])
    op.create_index('idx_invitation_expires', 'invitations', ['expires_at'])
    
    
    # 4. Permissions table
    op.create_table(
        'permissions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('principal_type', sa.String(50), nullable=False),
        sa.Column('principal_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('permission_level', sa.String(50), nullable=False),
        sa.Column('granted_by', sa.String(), nullable=True),  # String to match users table
        sa.Column('granted_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['granted_by'], ['users.id'], ondelete='SET NULL'),
    )
    
    # Indexes for permissions
    op.create_index('idx_permission_resource', 'permissions', ['resource_type', 'resource_id'])
    op.create_index('idx_permission_principal', 'permissions', ['principal_type', 'principal_id'])
    op.create_index('idx_permission_granted_by', 'permissions', ['granted_by'])
    
    
    # 5. Activity Events table
    op.create_table(
        'activity_events',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('organization_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('actor_id', sa.String(), nullable=True),  # String to match users table
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('resource_type', sa.String(50), nullable=True),
        sa.Column('resource_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('metadata', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['actor_id'], ['users.id'], ondelete='SET NULL'),
    )
    
    # Indexes for activity_events
    op.create_index('idx_activity_org_time', 'activity_events', ['organization_id', 'created_at'], postgresql_using='btree')
    op.create_index('idx_activity_actor_time', 'activity_events', ['actor_id', 'created_at'], postgresql_using='btree')
    op.create_index('idx_activity_resource', 'activity_events', ['resource_type', 'resource_id'])
    op.create_index('idx_activity_type', 'activity_events', ['event_type'])


def downgrade() -> None:
    """Drop teams and permissions tables."""
    
    # Drop in reverse order (respecting foreign keys)
    op.drop_table('activity_events')
    op.drop_table('permissions')
    op.drop_table('invitations')
    op.drop_table('memberships')
    op.drop_table('organizations')
