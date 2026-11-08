-- 005: bind access JWTs to sessions (jti) for immediate logout revocation
ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS jti text DEFAULT '';
CREATE INDEX IF NOT EXISTS idx_user_sessions_jti ON user_sessions(jti);
CREATE INDEX IF NOT EXISTS idx_user_sessions_status ON user_sessions(status);
-- Down: DROP INDEX idx_user_sessions_jti, idx_user_sessions_status; ALTER TABLE user_sessions DROP COLUMN jti;
