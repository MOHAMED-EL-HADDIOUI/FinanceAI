"""Add document versioning system

Revision ID: 007
Revises: 006
Create Date: 2024

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '007'
down_revision = '006'
branch_labels = None
depends_on = None


def upgrade():
    # Create document_versions table
    op.create_table(
        'document_versions',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('document_id', sa.String(), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('content_hash', sa.String(64), nullable=False),
        sa.Column('content_size', sa.Integer(), nullable=False),
        sa.Column('metadata', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('version_type', sa.String(20), nullable=False, server_default='auto'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('tags', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('changes_summary', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('parent_version_id', sa.String(), nullable=True),
        sa.Column('is_current', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('is_tagged', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('is_conflict_resolved', sa.Boolean(), nullable=True, server_default='true'),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['parent_version_id'], ['document_versions.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_document_version', 'document_versions', ['document_id', 'version_number'])
    op.create_index('idx_document_current', 'document_versions', ['document_id', 'is_current'])
    op.create_index('idx_version_created', 'document_versions', ['created_at'])
    op.create_index('idx_version_hash', 'document_versions', ['content_hash'])

    # Create version_tags table
    op.create_table(
        'version_tags',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('version_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('color', sa.String(7), nullable=True, server_default='#3b82f6'),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['version_id'], ['document_versions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_version_tag', 'version_tags', ['version_id', 'name'], unique=True)
    op.create_index('idx_tag_created', 'version_tags', ['created_at'])

    # Create version_diffs table
    op.create_table(
        'version_diffs',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('version_id', sa.String(), nullable=False),
        sa.Column('compared_to_version_id', sa.String(), nullable=True),
        sa.Column('diff_type', sa.String(20), nullable=False, server_default='unified'),
        sa.Column('diff_content', postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.Column('lines_added', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('lines_removed', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('lines_changed', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('chars_added', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('chars_removed', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('generated_at', sa.DateTime(), nullable=False),
        sa.Column('generated_by', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['version_id'], ['document_versions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['compared_to_version_id'], ['document_versions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['generated_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_diff_versions', 'version_diffs', ['version_id', 'compared_to_version_id'])
    op.create_index('idx_diff_generated', 'version_diffs', ['generated_at'])

    # Create version_conflicts table
    op.create_table(
        'version_conflicts',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('document_id', sa.String(), nullable=False),
        sa.Column('version_a_id', sa.String(), nullable=False),
        sa.Column('version_b_id', sa.String(), nullable=False),
        sa.Column('base_version_id', sa.String(), nullable=True),
        sa.Column('conflict_regions', postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.Column('conflict_type', sa.String(20), nullable=False, server_default='content'),
        sa.Column('is_resolved', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('resolved_version_id', sa.String(), nullable=True),
        sa.Column('resolution_strategy', sa.String(20), nullable=True),
        sa.Column('detected_at', sa.DateTime(), nullable=False),
        sa.Column('resolved_at', sa.DateTime(), nullable=True),
        sa.Column('resolved_by', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['version_a_id'], ['document_versions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['version_b_id'], ['document_versions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['base_version_id'], ['document_versions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['resolved_version_id'], ['document_versions.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['resolved_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_conflict_document', 'version_conflicts', ['document_id', 'is_resolved'])
    op.create_index('idx_conflict_detected', 'version_conflicts', ['detected_at'])


def downgrade():
    op.drop_index('idx_conflict_detected', table_name='version_conflicts')
    op.drop_index('idx_conflict_document', table_name='version_conflicts')
    op.drop_table('version_conflicts')
    
    op.drop_index('idx_diff_generated', table_name='version_diffs')
    op.drop_index('idx_diff_versions', table_name='version_diffs')
    op.drop_table('version_diffs')
    
    op.drop_index('idx_tag_created', table_name='version_tags')
    op.drop_index('idx_version_tag', table_name='version_tags')
    op.drop_table('version_tags')
    
    op.drop_index('idx_version_hash', table_name='document_versions')
    op.drop_index('idx_version_created', table_name='document_versions')
    op.drop_index('idx_document_current', table_name='document_versions')
    op.drop_index('idx_document_version', table_name='document_versions')
    op.drop_table('document_versions')
