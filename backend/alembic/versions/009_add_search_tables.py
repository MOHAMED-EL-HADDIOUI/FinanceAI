"""add_search_tables

Revision ID: 009
Revises: 008
Create Date: 2025-01-20

Phase 2B Week 4: Advanced Search & Filtering
Creates tables and indexes for full-text search, saved searches, and analytics.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '009'
down_revision = '008'
branch_labels = None
depends_on = None


def upgrade():
    """Create search tables and full-text search indexes."""
    
    # ============================================================================
    # Table 1: saved_searches
    # ============================================================================
    op.create_table(
        'saved_searches',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('query_text', sa.Text),
        sa.Column('filters', postgresql.JSONB, default={}),
        sa.Column('sort_by', sa.String(50), default='relevance'),
        sa.Column('is_public', sa.Boolean, default=False),
        sa.Column('shared_with_team_id', postgresql.UUID(as_uuid=True)),
        sa.Column('execution_count', sa.Integer, default=0),
        sa.Column('last_executed_at', sa.TIMESTAMP),
        sa.Column('created_at', sa.TIMESTAMP, default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP, default=sa.func.now(), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['shared_with_team_id'], ['teams.id'], ondelete='SET NULL'),
        sa.CheckConstraint('execution_count >= 0', name='check_execution_count_non_negative')
    )
    
    # Indexes for saved_searches
    op.create_index('idx_saved_searches_user', 'saved_searches', ['user_id'])
    op.create_index('idx_saved_searches_team', 'saved_searches', ['shared_with_team_id'])
    op.create_index(
        'idx_saved_searches_public', 
        'saved_searches', 
        ['is_public'], 
        postgresql_where=sa.text('is_public = true')
    )
    op.create_index('idx_saved_searches_name', 'saved_searches', ['name'])
    op.create_index('idx_saved_searches_execution_count', 'saved_searches', ['execution_count'])
    
    # ============================================================================
    # Table 2: search_analytics
    # ============================================================================
    op.create_table(
        'search_analytics',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True)),
        sa.Column('query_text', sa.Text, nullable=False),
        sa.Column('filters', postgresql.JSONB, default={}),
        sa.Column('results_count', sa.Integer),
        sa.Column('execution_time_ms', sa.Integer),
        sa.Column('clicked_document_id', postgresql.UUID(as_uuid=True)),
        sa.Column('clicked_position', sa.Integer),
        sa.Column('search_context', sa.String(50)),
        sa.Column('source', sa.String(50)),
        sa.Column('created_at', sa.TIMESTAMP, default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['clicked_document_id'], ['documents.id'], ondelete='SET NULL'),
        sa.CheckConstraint('results_count >= 0', name='check_results_count_non_negative'),
        sa.CheckConstraint('execution_time_ms >= 0', name='check_execution_time_non_negative'),
        sa.CheckConstraint('clicked_position > 0', name='check_clicked_position_positive')
    )
    
    # Indexes for search_analytics
    op.create_index('idx_search_analytics_user', 'search_analytics', ['user_id', 'created_at'])
    op.create_index('idx_search_analytics_created_at', 'search_analytics', ['created_at'])
    op.create_index('idx_search_analytics_results_count', 'search_analytics', ['results_count'])
    op.create_index(
        'idx_search_analytics_zero_results',
        'search_analytics',
        ['results_count'],
        postgresql_where=sa.text('results_count = 0')
    )
    op.create_index('idx_search_analytics_source', 'search_analytics', ['source'])
    
    # GIN index for query_text trigram search (for autocomplete)
    op.execute('CREATE EXTENSION IF NOT EXISTS pg_trgm')
    op.create_index(
        'idx_search_analytics_query_fts',
        'search_analytics',
        ['query_text'],
        postgresql_using='gin',
        postgresql_ops={'query_text': 'gin_trgm_ops'}
    )
    
    # ============================================================================
    # Table 3: search_indexes
    # ============================================================================
    op.create_table(
        'search_indexes',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('index_name', sa.String(100), unique=True, nullable=False),
        sa.Column('index_type', sa.String(50)),
        sa.Column('table_name', sa.String(100)),
        sa.Column('column_name', sa.String(100)),
        sa.Column('document_count', sa.Integer, default=0),
        sa.Column('index_size_bytes', sa.Integer),
        sa.Column('avg_query_time_ms', sa.Float),
        sa.Column('last_rebuilt_at', sa.TIMESTAMP),
        sa.Column('last_vacuumed_at', sa.TIMESTAMP),
        sa.Column('rebuild_required', sa.Boolean, default=False),
        sa.Column('created_at', sa.TIMESTAMP, default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP, default=sa.func.now(), onupdate=sa.func.now()),
        sa.CheckConstraint('document_count >= 0', name='check_document_count_non_negative'),
        sa.CheckConstraint('index_size_bytes >= 0', name='check_index_size_non_negative'),
        sa.CheckConstraint('avg_query_time_ms >= 0', name='check_avg_query_time_non_negative')
    )
    
    # Indexes for search_indexes
    op.create_index('idx_search_indexes_name', 'search_indexes', ['index_name'])
    op.create_index('idx_search_indexes_table', 'search_indexes', ['table_name'])
    op.create_index(
        'idx_search_indexes_rebuild_required',
        'search_indexes',
        ['rebuild_required'],
        postgresql_where=sa.text('rebuild_required = true')
    )
    
    # ============================================================================
    # Full-Text Search Indexes on Existing Tables
    # ============================================================================
    
    # GIN index for documents full-text search
    op.execute("""
        CREATE INDEX idx_documents_fts ON documents 
        USING gin(to_tsvector('english', 
            coalesce(title, '') || ' ' || 
            coalesce(content, '') || ' ' || 
            coalesce(description, '')
        ))
    """)
    
    # GIN index for comments full-text search
    op.execute("""
        CREATE INDEX idx_comments_fts ON comments 
        USING gin(to_tsvector('english', content))
    """)
    
    # GIN index for document_insights full-text search
    op.execute("""
        CREATE INDEX idx_insights_fts ON document_insights 
        USING gin(to_tsvector('english', 
            coalesce(summary, '') || ' ' || 
            coalesce(key_points::text, '')
        ))
    """)
    
    # ============================================================================
    # Composite Indexes for Filtered Searches
    # ============================================================================
    
    # Multi-column index for common filter combinations on documents
    op.create_index(
        'idx_documents_search_filters',
        'documents',
        ['created_by', 'created_at', 'status', 'workspace_id']
    )
    
    # GIN index for tags array search
    op.create_index(
        'idx_documents_tags',
        'documents',
        ['tags'],
        postgresql_using='gin'
    )
    
    # Index for document type filtering
    op.create_index('idx_documents_type', 'documents', ['document_type'])
    
    # Index for document status filtering
    op.create_index('idx_documents_status', 'documents', ['status'])
    
    # Index for workspace filtering
    op.create_index('idx_documents_workspace', 'documents', ['workspace_id'])
    
    # Index for author filtering
    op.create_index('idx_documents_author', 'documents', ['created_by'])
    
    # Index for date range queries
    op.create_index('idx_documents_created_at', 'documents', ['created_at'])
    op.create_index('idx_documents_updated_at', 'documents', ['updated_at'])
    
    # ============================================================================
    # Initialize search_indexes Table with Metadata
    # ============================================================================
    
    # Insert metadata for the indexes we just created
    op.execute("""
        INSERT INTO search_indexes (id, index_name, index_type, table_name, column_name, created_at, updated_at)
        VALUES 
            (gen_random_uuid(), 'idx_documents_fts', 'gin', 'documents', 'tsvector', NOW(), NOW()),
            (gen_random_uuid(), 'idx_comments_fts', 'gin', 'comments', 'content', NOW(), NOW()),
            (gen_random_uuid(), 'idx_insights_fts', 'gin', 'document_insights', 'summary', NOW(), NOW()),
            (gen_random_uuid(), 'idx_documents_search_filters', 'btree', 'documents', 'multi', NOW(), NOW()),
            (gen_random_uuid(), 'idx_documents_tags', 'gin', 'documents', 'tags', NOW(), NOW())
    """)


def downgrade():
    """Drop search tables and indexes."""
    
    # Drop full-text search indexes on existing tables
    op.drop_index('idx_documents_fts', 'documents')
    op.drop_index('idx_comments_fts', 'comments')
    op.drop_index('idx_insights_fts', 'document_insights')
    
    # Drop composite indexes
    op.drop_index('idx_documents_search_filters', 'documents')
    op.drop_index('idx_documents_tags', 'documents')
    op.drop_index('idx_documents_type', 'documents')
    op.drop_index('idx_documents_status', 'documents')
    op.drop_index('idx_documents_workspace', 'documents')
    op.drop_index('idx_documents_author', 'documents')
    op.drop_index('idx_documents_created_at', 'documents')
    op.drop_index('idx_documents_updated_at', 'documents')
    
    # Drop search_indexes table
    op.drop_index('idx_search_indexes_rebuild_required', 'search_indexes')
    op.drop_index('idx_search_indexes_table', 'search_indexes')
    op.drop_index('idx_search_indexes_name', 'search_indexes')
    op.drop_table('search_indexes')
    
    # Drop search_analytics table
    op.drop_index('idx_search_analytics_query_fts', 'search_analytics')
    op.drop_index('idx_search_analytics_source', 'search_analytics')
    op.drop_index('idx_search_analytics_zero_results', 'search_analytics')
    op.drop_index('idx_search_analytics_results_count', 'search_analytics')
    op.drop_index('idx_search_analytics_created_at', 'search_analytics')
    op.drop_index('idx_search_analytics_user', 'search_analytics')
    op.drop_table('search_analytics')
    
    # Drop saved_searches table
    op.drop_index('idx_saved_searches_execution_count', 'saved_searches')
    op.drop_index('idx_saved_searches_name', 'saved_searches')
    op.drop_index('idx_saved_searches_public', 'saved_searches')
    op.drop_index('idx_saved_searches_team', 'saved_searches')
    op.drop_index('idx_saved_searches_user', 'saved_searches')
    op.drop_table('saved_searches')
    
    # Drop pg_trgm extension (only if no other indexes use it)
    # op.execute('DROP EXTENSION IF EXISTS pg_trgm')
