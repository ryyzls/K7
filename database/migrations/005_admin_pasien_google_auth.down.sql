-- ============================================================================
-- 005_admin_pasien_google_auth.down.sql (CariSehat - Tubes MSBD)
-- Rollback migrasi 005 secara idempotent
-- ============================================================================

DROP TRIGGER IF EXISTS trg_audit_users ON users;

DROP INDEX IF EXISTS idx_users_auth_provider;
DROP INDEX IF EXISTS idx_users_role;
DROP INDEX IF EXISTS uq_users_google_sub;

ALTER TABLE users
  DROP CONSTRAINT IF EXISTS ck_users_auth_provider,
  DROP CONSTRAINT IF EXISTS ck_users_role;

ALTER TABLE users
  DROP COLUMN IF EXISTS avatar_url,
  DROP COLUMN IF EXISTS google_sub,
  DROP COLUMN IF EXISTS auth_provider,
  DROP COLUMN IF EXISTS role;
