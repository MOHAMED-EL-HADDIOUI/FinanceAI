-- 007: Deactivate seeded demo accounts and revoke sessions from persistent databases
-- Preserves audit trail and foreign key integrity while preventing authentication.

-- 1. Revoke all active user sessions for demo users
UPDATE user_sessions
SET status = 'revoked', revoked_at = now()
WHERE user_id::text IN (
    SELECT id::text FROM users WHERE email IN (
        'admin@financeai.demo',
        'manager@financeai.demo',
        'reviewer@financeai.demo',
        'user@financeai.demo'
    )
) AND status = 'active';

-- 2. Deactivate demo user accounts: lock indefinitely and invalidate password hash
-- This prevents login while preserving foreign keys (e.g. conversations) and audit references (audit_events, activity_events)
UPDATE users
SET 
    password_hash = '!REVOKED_DEMO_ACCOUNT!',
    locked_until = '9999-12-31 23:59:59',
    failed_attempts = 999
WHERE email IN (
    'admin@financeai.demo',
    'manager@financeai.demo',
    'reviewer@financeai.demo',
    'user@financeai.demo'
);
