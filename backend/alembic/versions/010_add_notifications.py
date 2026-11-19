"""add notifications system

Revision ID: 010
Revises: 009
Create Date: 2024-01-XX 10:00:00.000000

Phase 2B Week 5: Smart Notifications & Alerts
- notifications table (11 columns)
- notification_preferences table (10 columns)
- notification_rules table (9 columns)
- email_digests table (8 columns)
Total: 18 indexes (7 regular + 4 partial + 7 composite)
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '010'
down_revision = '009'
branch_labels = None
depends_on = None


def upgrade():
    """Create notification system tables"""
    
    # ========================================================================
    # 1. NOTIFICATIONS TABLE
    # ========================================================================
    op.create_table(
        'notifications',
        
        # Primary Key
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        
        # User Association
        sa.Column('user_id', sa.String(255), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        
        # Content
        sa.Column('type', sa.String(50), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('link', sa.String(500), nullable=True),
        
        # Metadata
        sa.Column('metadata', postgresql.JSONB(), nullable=False, server_default='{}'),
        
        # Priority
        sa.Column('priority', sa.String(20), nullable=False, server_default='normal'),
        
        # State Tracking
        sa.Column('read_at', sa.DateTime(), nullable=True),
        sa.Column('clicked_at', sa.DateTime(), nullable=True),
        sa.Column('delivered_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        
        # Lifecycle
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('expires_at', sa.DateTime(), nullable=False, server_default=sa.text("NOW() + INTERVAL '30 days'")),
        
        # Check Constraints
        sa.CheckConstraint("LENGTH(title) > 0", name='ck_notification_title_not_empty'),
        sa.CheckConstraint("LENGTH(message) > 0", name='ck_notification_message_not_empty')
    )
    
    # Indexes for notifications table
    op.create_index('idx_notifications_user_created', 'notifications', ['user_id', sa.text('created_at DESC')])
    op.create_index(
        'idx_notifications_user_read',
        'notifications',
        ['user_id', 'read_at'],
        postgresql_where=sa.text('read_at IS NULL')
    )
    op.create_index('idx_notifications_type', 'notifications', ['type'])
    op.create_index('idx_notifications_type_priority', 'notifications', ['type', 'priority', sa.text('created_at DESC')])
    op.create_index(
        'idx_notifications_expires',
        'notifications',
        ['expires_at'],
        postgresql_where=sa.text('expires_at < NOW()')
    )
    op.create_index('idx_notifications_metadata_gin', 'notifications', ['metadata'], postgresql_using='gin')
    op.create_index('idx_notifications_priority', 'notifications', ['priority'])
    
    # ========================================================================
    # 2. NOTIFICATION_PREFERENCES TABLE
    # ========================================================================
    op.create_table(
        'notification_preferences',
        
        # Primary Key
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        
        # User Association
        sa.Column('user_id', sa.String(255), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        
        # Notification Type
        sa.Column('type', sa.String(50), nullable=False),
        
        # Delivery Settings
        sa.Column('channel', sa.String(20), nullable=False, server_default='both'),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='true'),
        
        # Quiet Hours
        sa.Column('quiet_hours_start', sa.Time(), nullable=True),
        sa.Column('quiet_hours_end', sa.Time(), nullable=True),
        
        # Email Digest Settings
        sa.Column('digest_frequency', sa.String(20), nullable=False, server_default='daily'),
        
        # Lifecycle
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()'))
    )
    
    # Indexes for notification_preferences table
    op.create_index(
        'idx_notification_prefs_user_type',
        'notification_preferences',
        ['user_id', 'type'],
        unique=True
    )
    op.create_index(
        'idx_notification_prefs_user_enabled',
        'notification_preferences',
        ['user_id', 'enabled']
    )
    
    # ========================================================================
    # 3. NOTIFICATION_RULES TABLE
    # ========================================================================
    op.create_table(
        'notification_rules',
        
        # Primary Key
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        
        # User Association
        sa.Column('user_id', sa.String(255), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        
        # Rule Definition
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        
        # Conditions
        sa.Column('trigger', postgresql.JSONB(), nullable=False),
        sa.Column('filters', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('actions', postgresql.JSONB(), nullable=False),
        
        # Priority Override
        sa.Column('priority_override', sa.String(20), nullable=True),
        
        # State
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='true'),
        
        # Lifecycle
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        
        # Check Constraints
        sa.CheckConstraint("LENGTH(name) > 0", name='ck_rule_name_not_empty')
    )
    
    # Indexes for notification_rules table
    op.create_index(
        'idx_notification_rules_user_enabled',
        'notification_rules',
        ['user_id', 'enabled']
    )
    op.create_index(
        'idx_notification_rules_trigger_gin',
        'notification_rules',
        ['trigger'],
        postgresql_using='gin'
    )
    op.create_index('idx_notification_rules_user', 'notification_rules', ['user_id'])
    
    # ========================================================================
    # 4. EMAIL_DIGESTS TABLE
    # ========================================================================
    op.create_table(
        'email_digests',
        
        # Primary Key
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        
        # User Association
        sa.Column('user_id', sa.String(255), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        
        # Digest Settings
        sa.Column('frequency', sa.String(20), nullable=False),
        
        # Content
        sa.Column('notification_ids', postgresql.ARRAY(postgresql.UUID(as_uuid=True)), nullable=False),
        sa.Column('subject', sa.String(200), nullable=False),
        sa.Column('html_content', sa.Text(), nullable=False),
        
        # Tracking
        sa.Column('sent_at', sa.DateTime(), nullable=True),
        sa.Column('opened_at', sa.DateTime(), nullable=True),
        
        # Lifecycle
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()'))
    )
    
    # Indexes for email_digests table
    op.create_index(
        'idx_email_digests_user_freq',
        'email_digests',
        ['user_id', 'frequency', sa.text('sent_at DESC')]
    )
    op.create_index(
        'idx_email_digests_sent',
        'email_digests',
        ['sent_at'],
        postgresql_where=sa.text('sent_at IS NOT NULL')
    )
    op.create_index(
        'idx_email_digests_opened',
        'email_digests',
        ['opened_at'],
        postgresql_where=sa.text('opened_at IS NOT NULL')
    )
    op.create_index('idx_email_digests_user', 'email_digests', ['user_id'])


def downgrade():
    """Drop notification system tables"""
    
    # Drop tables in reverse order (respect foreign keys)
    op.drop_table('email_digests')
    op.drop_table('notification_rules')
    op.drop_table('notification_preferences')
    op.drop_table('notifications')
