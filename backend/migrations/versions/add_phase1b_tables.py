"""add phase1b tables

Revision ID: phase1b_001
Revises: add_analytics_tables
Create Date: 2026-11-14

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB


# revision identifiers
revision = 'phase1b_001'
down_revision = 'add_analytics_tables'
branch_labels = None
depends_on = None


def upgrade():
    # Create upload_batches table
    op.create_table(
        'upload_batches',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('total_files', sa.Integer, nullable=False, default=0),
        sa.Column('processed_files', sa.Integer, nullable=False, default=0),
        sa.Column('completed_files', sa.Integer, nullable=False, default=0),
        sa.Column('failed_files', sa.Integer, nullable=False, default=0),
        sa.Column('skipped_files', sa.Integer, nullable=False, default=0),
        sa.Column('status', sa.String(20), nullable=False, index=True),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('metadata', JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('started_at', sa.DateTime, nullable=True),
        sa.Column('completed_at', sa.DateTime, nullable=True),
    )
    op.create_index('ix_upload_batches_user_id', 'upload_batches', ['user_id'])
    op.create_index('ix_upload_batches_status', 'upload_batches', ['status'])
    
    # Create upload_batch_items table
    op.create_table(
        'upload_batch_items',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('batch_id', UUID(as_uuid=True), sa.ForeignKey('upload_batches.id'), nullable=False),
        sa.Column('filename', sa.String(500), nullable=False),
        sa.Column('original_filename', sa.String(500), nullable=False),
        sa.Column('file_size', sa.Integer, nullable=False),
        sa.Column('mime_type', sa.String(100), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, index=True),
        sa.Column('progress', sa.Float, nullable=False, default=0.0),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('document_id', UUID(as_uuid=True), sa.ForeignKey('documents.id'), nullable=True),
        sa.Column('processing_stages', JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('started_at', sa.DateTime, nullable=True),
        sa.Column('completed_at', sa.DateTime, nullable=True),
        sa.Column('celery_task_id', sa.String(255), nullable=True),
    )
    op.create_index('ix_upload_batch_items_batch_id', 'upload_batch_items', ['batch_id'])
    op.create_index('ix_upload_batch_items_status', 'upload_batch_items', ['status'])
    op.create_index('ix_upload_batch_items_document_id', 'upload_batch_items', ['document_id'])
    op.create_index('ix_upload_batch_items_celery_task_id', 'upload_batch_items', ['celery_task_id'])
    
    # Add columns to documents table for Phase 1B features
    op.add_column('documents', sa.Column('auto_category', sa.String(100), nullable=True))
    op.add_column('documents', sa.Column('category_confidence', sa.Float, nullable=True))
    op.add_column('documents', sa.Column('suggested_categories', JSONB, nullable=True))
    op.add_column('documents', sa.Column('has_tables', sa.Boolean, nullable=False, server_default='false'))
    op.add_column('documents', sa.Column('table_count', sa.Integer, nullable=False, server_default='0'))
    op.add_column('documents', sa.Column('is_scanned', sa.Boolean, nullable=False, server_default='false'))
    op.add_column('documents', sa.Column('ocr_confidence', sa.Float, nullable=True))
    op.add_column('documents', sa.Column('ocr_language', sa.String(10), nullable=True))
    
    # Create document_tables table
    op.create_table(
        'document_tables',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('document_id', UUID(as_uuid=True), sa.ForeignKey('documents.id'), nullable=False),
        sa.Column('page_number', sa.Integer, nullable=False),
        sa.Column('table_index', sa.Integer, nullable=False),
        sa.Column('data', JSONB, nullable=False),
        sa.Column('headers', sa.ARRAY(sa.Text), nullable=True),
        sa.Column('row_count', sa.Integer, nullable=False),
        sa.Column('column_count', sa.Integer, nullable=False),
        sa.Column('confidence', sa.Float, nullable=True),
        sa.Column('extraction_method', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
    )
    op.create_index('ix_document_tables_document_id', 'document_tables', ['document_id'])
    
    # Create document_versions table
    op.create_table(
        'document_versions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('document_id', UUID(as_uuid=True), sa.ForeignKey('documents.id'), nullable=False),
        sa.Column('previous_version_id', UUID(as_uuid=True), sa.ForeignKey('documents.id'), nullable=True),
        sa.Column('version_number', sa.Integer, nullable=False),
        sa.Column('change_summary', sa.Text, nullable=True),
        sa.Column('diff_stats', JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
    )
    op.create_index('ix_document_versions_document_id', 'document_versions', ['document_id'])
    op.create_index('ix_document_versions_previous_version_id', 'document_versions', ['previous_version_id'])
    
    # Create document_changes table
    op.create_table(
        'document_changes',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('version_id', UUID(as_uuid=True), sa.ForeignKey('document_versions.id'), nullable=False),
        sa.Column('change_type', sa.String(20), nullable=False),
        sa.Column('page_number', sa.Integer, nullable=True),
        sa.Column('chunk_id', UUID(as_uuid=True), nullable=True),
        sa.Column('before_text', sa.Text, nullable=True),
        sa.Column('after_text', sa.Text, nullable=True),
        sa.Column('semantic_impact', sa.String(20), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
    )
    op.create_index('ix_document_changes_version_id', 'document_changes', ['version_id'])


def downgrade():
    # Drop tables in reverse order
    op.drop_table('document_changes')
    op.drop_table('document_versions')
    op.drop_table('document_tables')
    
    # Drop columns from documents
    op.drop_column('documents', 'ocr_language')
    op.drop_column('documents', 'ocr_confidence')
    op.drop_column('documents', 'is_scanned')
    op.drop_column('documents', 'table_count')
    op.drop_column('documents', 'has_tables')
    op.drop_column('documents', 'suggested_categories')
    op.drop_column('documents', 'category_confidence')
    op.drop_column('documents', 'auto_category')
    
    op.drop_table('upload_batch_items')
    op.drop_table('upload_batches')
