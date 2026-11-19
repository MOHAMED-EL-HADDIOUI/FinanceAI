"""add comments system

Revision ID: 005
Revises: 004
Create Date: 2024-11-14

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '005'
down_revision = '004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create comments table
    op.create_table(
        'comments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('parent_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('comment_type', sa.String(50), nullable=False, server_default='regular'),
        sa.Column('location_start', sa.Integer(), nullable=True),
        sa.Column('location_end', sa.Integer(), nullable=True),
        sa.Column('location_context', sa.Text(), nullable=True),
        sa.Column('is_resolved', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('resolved_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('resolved_at', sa.String(50), nullable=True),
        sa.Column('is_pinned', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['parent_id'], ['comments.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['resolved_by'], ['users.id']),
        sa.CheckConstraint(
            "(location_start IS NULL AND location_end IS NULL) OR "
            "(location_start IS NOT NULL AND location_end IS NOT NULL AND location_start <= location_end)",
            name='valid_location'
        ),
        sa.CheckConstraint(
            "comment_type IN ('regular', 'suggestion', 'question', 'issue')",
            name='valid_comment_type'
        ),
    )
    
    # Create indexes for comments
    op.create_index('idx_comments_document', 'comments', ['document_id', 'created_at'])
    op.create_index('idx_comments_parent', 'comments', ['parent_id'])
    op.create_index('idx_comments_user', 'comments', ['user_id'])
    op.create_index('idx_comments_resolved', 'comments', ['is_resolved', 'document_id'])
    
    # Create mentions table
    op.create_table(
        'mentions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('comment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('mentioned_by', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('is_read', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['comment_id'], ['comments.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['mentioned_by'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('comment_id', 'user_id', name='uq_comment_user_mention'),
    )
    
    # Create indexes for mentions
    op.create_index('idx_mentions_user', 'mentions', ['user_id', 'is_read'])
    op.create_index('idx_mentions_comment', 'mentions', ['comment_id'])
    
    # Create comment_reactions table
    op.create_table(
        'comment_reactions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('comment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('emoji', sa.String(10), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['comment_id'], ['comments.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('comment_id', 'user_id', 'emoji', name='uq_comment_user_emoji'),
    )
    
    # Create indexes for reactions
    op.create_index('idx_reactions_comment', 'comment_reactions', ['comment_id'])
    op.create_index('idx_reactions_user', 'comment_reactions', ['user_id'])
    
    # Create notifications table
    op.create_table(
        'notifications',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('notification_type', sa.String(50), nullable=False),
        sa.Column('comment_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('triggered_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('link', sa.String(500), nullable=True),
        sa.Column('is_read', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('read_at', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['comment_id'], ['comments.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['triggered_by'], ['users.id'], ondelete='CASCADE'),
        sa.CheckConstraint(
            "notification_type IN ('mention', 'reply', 'reaction', 'resolved', 'comment', 'document_shared')",
            name='valid_notification_type'
        ),
    )
    
    # Create indexes for notifications
    op.create_index('idx_notifications_user', 'notifications', ['user_id', 'is_read', 'created_at'])
    op.create_index('idx_notifications_document', 'notifications', ['document_id'])


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_index('idx_notifications_document')
    op.drop_index('idx_notifications_user')
    op.drop_table('notifications')
    
    op.drop_index('idx_reactions_user')
    op.drop_index('idx_reactions_comment')
    op.drop_table('comment_reactions')
    
    op.drop_index('idx_mentions_comment')
    op.drop_index('idx_mentions_user')
    op.drop_table('mentions')
    
    op.drop_index('idx_comments_resolved')
    op.drop_index('idx_comments_user')
    op.drop_index('idx_comments_parent')
    op.drop_index('idx_comments_document')
    op.drop_table('comments')
