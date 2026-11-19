"""Add analytics tables

Revision ID: analytics_v1
Revises: previous_migration
Create Date: 2026-11-14

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = 'analytics_v1'
down_revision = None  # Set this to your latest migration
branch_labels = None
depends_on = None


def upgrade():
    # Analytics Metrics table
    op.create_table(
        'analytics_metrics',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('metric_name', sa.String(), nullable=False),
        sa.Column('metric_type', sa.String(), nullable=False),
        sa.Column('value', sa.Float(), nullable=False),
        sa.Column('dimensions', sa.Text(), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_analytics_metrics_name', 'analytics_metrics', ['metric_name'])
    op.create_index('ix_analytics_metrics_timestamp', 'analytics_metrics', ['timestamp'])
    
    # Analytics Dashboards table
    op.create_table(
        'analytics_dashboards',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('layout', sa.Text(), nullable=False),
        sa.Column('is_default', sa.Boolean(), nullable=False),
        sa.Column('role', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Analytics Widgets table
    op.create_table(
        'analytics_widgets',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('dashboard_id', sa.String(), nullable=False),
        sa.Column('widget_type', sa.String(), nullable=False),
        sa.Column('config', sa.Text(), nullable=False),
        sa.Column('position', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['dashboard_id'], ['analytics_dashboards.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Document Analytics table
    op.create_table(
        'document_analytics',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('document_id', sa.String(), nullable=False),
        sa.Column('view_count', sa.Integer(), nullable=False),
        sa.Column('query_count', sa.Integer(), nullable=False),
        sa.Column('citation_count', sa.Integer(), nullable=False),
        sa.Column('avg_relevance', sa.Float(), nullable=False),
        sa.Column('last_accessed', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('document_id')
    )
    
    # Export History table
    op.create_table(
        'export_history',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('export_type', sa.String(), nullable=False),
        sa.Column('resource_type', sa.String(), nullable=False),
        sa.Column('resource_id', sa.String(), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_export_history_created_at', 'export_history', ['created_at'])


def downgrade():
    op.drop_index('ix_export_history_created_at', table_name='export_history')
    op.drop_table('export_history')
    op.drop_table('document_analytics')
    op.drop_table('analytics_widgets')
    op.drop_table('analytics_dashboards')
    op.drop_index('ix_analytics_metrics_timestamp', table_name='analytics_metrics')
    op.drop_index('ix_analytics_metrics_name', table_name='analytics_metrics')
    op.drop_table('analytics_metrics')
