"""Add AI insights tables

Revision ID: 008_add_insights
Revises: 007_add_versioning
Create Date: 2026-11-14 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '008_add_insights'
down_revision = '007_add_versioning'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create document_insights table
    op.create_table(
        'document_insights',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=False),
        
        # Summary fields
        sa.Column('summary_short', sa.Text(), nullable=True),
        sa.Column('summary_medium', sa.Text(), nullable=True),
        sa.Column('summary_long', sa.Text(), nullable=True),
        sa.Column('key_points', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        
        # Sentiment fields
        sa.Column('sentiment_score', sa.Float(), nullable=True),
        sa.Column('sentiment_label', sa.String(length=20), nullable=True),
        sa.Column('sentiment_confidence', sa.Float(), nullable=True),
        sa.Column('tone', sa.String(length=50), nullable=True),
        sa.Column('emotions', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        
        # Topics fields
        sa.Column('topics', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('categories', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('entities', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('keywords', postgresql.ARRAY(sa.String()), nullable=True),
        
        # Quality fields
        sa.Column('quality_score', sa.Float(), nullable=True),
        sa.Column('readability_score', sa.Float(), nullable=True),
        sa.Column('complexity_score', sa.Float(), nullable=True),
        sa.Column('completeness_score', sa.Float(), nullable=True),
        sa.Column('seo_score', sa.Float(), nullable=True),
        sa.Column('engagement_score', sa.Float(), nullable=True),
        
        # Statistics fields
        sa.Column('word_count', sa.Integer(), nullable=True),
        sa.Column('sentence_count', sa.Integer(), nullable=True),
        sa.Column('paragraph_count', sa.Integer(), nullable=True),
        sa.Column('reading_time_minutes', sa.Integer(), nullable=True),
        sa.Column('avg_sentence_length', sa.Float(), nullable=True),
        sa.Column('vocabulary_richness', sa.Float(), nullable=True),
        
        # Cache management
        sa.Column('content_hash', sa.String(length=64), nullable=False),
        sa.Column('analyzed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        
        # AI model info
        sa.Column('model_version', sa.String(length=50), nullable=True),
        sa.Column('processing_time_ms', sa.Integer(), nullable=True),
        
        # Metadata
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('document_id')
    )
    
    # Indexes for document_insights
    op.create_index('idx_document_insights_document_id', 'document_insights', ['document_id'])
    op.create_index('idx_document_insights_content_hash', 'document_insights', ['content_hash'])
    op.create_index('idx_document_insights_expires_at', 'document_insights', ['expires_at'])
    op.create_index('idx_document_insights_analyzed_at', 'document_insights', ['analyzed_at'])
    
    # Create document_suggestions table
    op.create_table(
        'document_suggestions',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('insight_id', postgresql.UUID(as_uuid=True), nullable=False),
        
        # Suggestion details
        sa.Column('suggestion_type', sa.String(length=50), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=True),
        
        # Text context
        sa.Column('original_text', sa.Text(), nullable=False),
        sa.Column('suggested_text', sa.Text(), nullable=True),
        sa.Column('explanation', sa.Text(), nullable=True),
        
        # Position
        sa.Column('position_start', sa.Integer(), nullable=False),
        sa.Column('position_end', sa.Integer(), nullable=False),
        sa.Column('line_number', sa.Integer(), nullable=True),
        
        # User actions
        sa.Column('applied', sa.Boolean(), default=False, nullable=False),
        sa.Column('dismissed', sa.Boolean(), default=False, nullable=False),
        sa.Column('applied_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('dismissed_at', sa.DateTime(timezone=True), nullable=True),
        
        # Confidence
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('impact_score', sa.Float(), nullable=True),
        
        # Metadata
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['insight_id'], ['document_insights.id'], ondelete='CASCADE')
    )
    
    # Indexes for document_suggestions
    op.create_index('idx_document_suggestions_insight_id', 'document_suggestions', ['insight_id'])
    op.create_index('idx_document_suggestions_type', 'document_suggestions', ['suggestion_type'])
    op.create_index('idx_document_suggestions_severity', 'document_suggestions', ['severity'])
    op.create_index('idx_document_suggestions_applied', 'document_suggestions', ['applied'])
    
    # Create topic_tags table
    op.create_table(
        'topic_tags',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        
        # Topic details
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('slug', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', sa.String(length=50), nullable=True),
        sa.Column('color', sa.String(length=7), nullable=True),
        sa.Column('icon', sa.String(length=50), nullable=True),
        
        # Statistics
        sa.Column('document_count', sa.Integer(), default=0, nullable=False),
        sa.Column('trending_score', sa.Float(), default=0.0, nullable=False),
        sa.Column('last_used_at', sa.DateTime(timezone=True), nullable=True),
        
        # Source
        sa.Column('source', sa.String(length=20), default='ai', nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        
        # Metadata
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.UniqueConstraint('name'),
        sa.UniqueConstraint('slug')
    )
    
    # Indexes for topic_tags
    op.create_index('idx_topic_tags_name', 'topic_tags', ['name'])
    op.create_index('idx_topic_tags_slug', 'topic_tags', ['slug'])
    op.create_index('idx_topic_tags_category', 'topic_tags', ['category'])
    op.create_index('idx_topic_tags_trending', 'topic_tags', ['trending_score'])
    op.create_index('idx_topic_tags_document_count', 'topic_tags', ['document_count'])
    
    # Create insight_cache table
    op.create_table(
        'insight_cache',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        
        # Cache key
        sa.Column('content_hash', sa.String(length=64), nullable=False),
        sa.Column('insight_type', sa.String(length=50), nullable=False),
        sa.Column('cache_key', sa.String(length=128), nullable=False),
        
        # Cached result
        sa.Column('result', postgresql.JSON(astext_type=sa.Text()), nullable=False),
        
        # Cache management
        sa.Column('hit_count', sa.Integer(), default=0, nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        
        # Metadata
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('last_accessed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('cache_key')
    )
    
    # Indexes for insight_cache
    op.create_index('idx_insight_cache_key', 'insight_cache', ['cache_key'])
    op.create_index('idx_insight_cache_content_hash', 'insight_cache', ['content_hash'])
    op.create_index('idx_insight_cache_expires_at', 'insight_cache', ['expires_at'])


def downgrade() -> None:
    # Drop indexes and tables in reverse order
    op.drop_index('idx_insight_cache_expires_at', table_name='insight_cache')
    op.drop_index('idx_insight_cache_content_hash', table_name='insight_cache')
    op.drop_index('idx_insight_cache_key', table_name='insight_cache')
    op.drop_table('insight_cache')
    
    op.drop_index('idx_topic_tags_document_count', table_name='topic_tags')
    op.drop_index('idx_topic_tags_trending', table_name='topic_tags')
    op.drop_index('idx_topic_tags_category', table_name='topic_tags')
    op.drop_index('idx_topic_tags_slug', table_name='topic_tags')
    op.drop_index('idx_topic_tags_name', table_name='topic_tags')
    op.drop_table('topic_tags')
    
    op.drop_index('idx_document_suggestions_applied', table_name='document_suggestions')
    op.drop_index('idx_document_suggestions_severity', table_name='document_suggestions')
    op.drop_index('idx_document_suggestions_type', table_name='document_suggestions')
    op.drop_index('idx_document_suggestions_insight_id', table_name='document_suggestions')
    op.drop_table('document_suggestions')
    
    op.drop_index('idx_document_insights_analyzed_at', table_name='document_insights')
    op.drop_index('idx_document_insights_expires_at', table_name='document_insights')
    op.drop_index('idx_document_insights_content_hash', table_name='document_insights')
    op.drop_index('idx_document_insights_document_id', table_name='document_insights')
    op.drop_table('document_insights')
