"""Add search tables for Phase 1C

Revision ID: add_search_tables
Revises: add_phase1b_tables
Create Date: 2026-11-14 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'add_search_tables'
down_revision = 'add_phase1b_tables'
branch_labels = None
depends_on = None


def upgrade():
    # Create saved_searches table
    op.create_table(
        'saved_searches',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('query', sa.Text(), nullable=False),
        sa.Column('filters', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('is_public', sa.Boolean(), nullable=True, default=False),
        sa.Column('alert_enabled', sa.Boolean(), nullable=True, default=False),
        sa.Column('alert_frequency', sa.String(length=20), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('last_run', sa.DateTime(), nullable=True),
        sa.Column('result_count', sa.Integer(), nullable=True, default=0),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_saved_searches_user_id', 'saved_searches', ['user_id'])
    
    # Create search_alerts table
    op.create_table(
        'search_alerts',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('saved_search_id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('frequency', sa.String(length=20), nullable=False),
        sa.Column('notification_channels', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True, default=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('last_triggered', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['saved_search_id'], ['saved_searches.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_search_alerts_user_id', 'search_alerts', ['user_id'])
    
    # Create search_queries table (for analytics)
    op.create_table(
        'search_queries',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=True),
        sa.Column('query', sa.Text(), nullable=False),
        sa.Column('filters', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('search_mode', sa.String(length=20), nullable=True),
        sa.Column('result_count', sa.Integer(), nullable=True, default=0),
        sa.Column('query_time_ms', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_search_queries_user_id', 'search_queries', ['user_id'])
    op.create_index('ix_search_queries_created_at', 'search_queries', ['created_at'])
    
    # Create search_clicks table (for analytics)
    op.create_table(
        'search_clicks',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('query_id', sa.String(), nullable=True),
        sa.Column('user_id', sa.String(), nullable=True),
        sa.Column('document_id', sa.String(), nullable=False),
        sa.Column('result_position', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['query_id'], ['search_queries.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_search_clicks_user_id', 'search_clicks', ['user_id'])
    
    # Create search_metrics table (aggregated daily metrics)
    op.create_table(
        'search_metrics',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('date', sa.DateTime(), nullable=False),
        sa.Column('total_searches', sa.Integer(), nullable=True, default=0),
        sa.Column('unique_users', sa.Integer(), nullable=True, default=0),
        sa.Column('avg_results_per_query', sa.Integer(), nullable=True, default=0),
        sa.Column('avg_query_time_ms', sa.Integer(), nullable=True, default=0),
        sa.Column('p95_query_time_ms', sa.Integer(), nullable=True, default=0),
        sa.Column('zero_result_count', sa.Integer(), nullable=True, default=0),
        sa.Column('click_through_rate', sa.Integer(), nullable=True, default=0),
        sa.Column('popular_queries', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_search_metrics_date', 'search_metrics', ['date'])
    
    # Create full-text search index on documents.content
    op.execute("""
        CREATE INDEX IF NOT EXISTS documents_content_fts_idx 
        ON documents 
        USING GIN (to_tsvector('english', content))
    """)
    
    # Create vector index on documents.embedding (if pgvector is available)
    # Note: This requires pgvector extension to be enabled
    try:
        op.execute("""
            CREATE INDEX IF NOT EXISTS documents_embedding_idx 
            ON documents 
            USING ivfflat (embedding vector_cosine_ops)
            WITH (lists = 100)
        """)
    except:
        # pgvector might not be installed, skip silently
        pass


def downgrade():
    # Drop indexes
    op.drop_index('ix_search_metrics_date', table_name='search_metrics')
    op.drop_index('ix_search_clicks_user_id', table_name='search_clicks')
    op.drop_index('ix_search_queries_created_at', table_name='search_queries')
    op.drop_index('ix_search_queries_user_id', table_name='search_queries')
    op.drop_index('ix_search_alerts_user_id', table_name='search_alerts')
    op.drop_index('ix_saved_searches_user_id', table_name='saved_searches')
    
    # Drop tables
    op.drop_table('search_metrics')
    op.drop_table('search_clicks')
    op.drop_table('search_queries')
    op.drop_table('search_alerts')
    op.drop_table('saved_searches')
    
    # Drop search indexes on documents
    op.execute("DROP INDEX IF EXISTS documents_content_fts_idx")
    op.execute("DROP INDEX IF EXISTS documents_embedding_idx")
