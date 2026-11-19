"""add dashboards and analytics cache

Revision ID: 006
Revises: 005
Create Date: 2026-11-14

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '006'
down_revision = '005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create dashboard_configs table
    op.create_table(
        'dashboard_configs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('organization_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', sa.String(length=255), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('layout', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('is_default', sa.Boolean(), nullable=True, default=False),
        sa.Column('is_shared', sa.Boolean(), nullable=True, default=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(
        op.f('ix_dashboard_configs_organization_id'),
        'dashboard_configs',
        ['organization_id'],
        unique=False
    )
    op.create_index(
        op.f('ix_dashboard_configs_user_id'),
        'dashboard_configs',
        ['user_id'],
        unique=False
    )
    
    # Create dashboard_widgets table
    op.create_table(
        'dashboard_widgets',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('dashboard_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('widget_type', sa.String(length=50), nullable=False),
        sa.Column('config', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('position_x', sa.Integer(), nullable=False),
        sa.Column('position_y', sa.Integer(), nullable=False),
        sa.Column('width', sa.Integer(), nullable=False),
        sa.Column('height', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ['dashboard_id'],
            ['dashboard_configs.id'],
            ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(
        op.f('ix_dashboard_widgets_dashboard_id'),
        'dashboard_widgets',
        ['dashboard_id'],
        unique=False
    )
    
    # Create analytics_cache table
    op.create_table(
        'analytics_cache',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('organization_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('cache_key', sa.String(length=255), nullable=False),
        sa.Column('cache_type', sa.String(length=50), nullable=False),
        sa.Column('data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('organization_id', 'cache_key', name='uq_analytics_cache_org_key')
    )
    op.create_index(
        op.f('ix_analytics_cache_organization_id'),
        'analytics_cache',
        ['organization_id'],
        unique=False
    )
    op.create_index(
        op.f('ix_analytics_cache_expires_at'),
        'analytics_cache',
        ['expires_at'],
        unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_analytics_cache_expires_at'), table_name='analytics_cache')
    op.drop_index(op.f('ix_analytics_cache_organization_id'), table_name='analytics_cache')
    op.drop_table('analytics_cache')
    
    op.drop_index(op.f('ix_dashboard_widgets_dashboard_id'), table_name='dashboard_widgets')
    op.drop_table('dashboard_widgets')
    
    op.drop_index(op.f('ix_dashboard_configs_user_id'), table_name='dashboard_configs')
    op.drop_index(op.f('ix_dashboard_configs_organization_id'), table_name='dashboard_configs')
    op.drop_table('dashboard_configs')
