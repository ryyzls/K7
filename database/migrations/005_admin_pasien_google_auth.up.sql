-- ============================================================================
-- 005_admin_pasien_google_auth.up.sql (CariSehat - Tubes MSBD)
-- Migrasi IDEMPOTENT untuk:
--   1. Perluasan tabel users (role, auth_provider, google_sub, avatar_url)
--   2. Trigger audit_log otomatis pada tabel users
--   3. Kolom scoped_rs_id pada admin_users (jaminan skema konsisten)
-- ============================================================================

-- 1. Perluas tabel users secara idempotent
ALTER TABLE users
  ADD COLUMN IF NOT EXISTS role VARCHAR(30) NOT NULL DEFAULT 'pasien',
  ADD COLUMN IF NOT EXISTS auth_provider VARCHAR(20) NOT NULL DEFAULT 'local',
  ADD COLUMN IF NOT EXISTS google_sub VARCHAR(128),
  ADD COLUMN IF NOT EXISTS avatar_url TEXT;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_users_role') THEN
    ALTER TABLE users ADD CONSTRAINT ck_users_role
      CHECK (role IN ('pasien', 'viewer', 'operator', 'superadmin'));
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_users_auth_provider') THEN
    ALTER TABLE users ADD CONSTRAINT ck_users_auth_provider
      CHECK (auth_provider IN ('local', 'google'));
  END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_users_google_sub
  ON users (google_sub)
  WHERE google_sub IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_users_role ON users (role);
CREATE INDEX IF NOT EXISTS idx_users_auth_provider ON users (auth_provider);

-- Pastikan admin_users memiliki kolom scoped_rs_id
ALTER TABLE admin_users
  ADD COLUMN IF NOT EXISTS scoped_rs_id VARCHAR(20);

-- 2. Pasang trigger audit pada tabel users (fn_audit otomatis menyensor password_hash)
DROP TRIGGER IF EXISTS trg_audit_users ON users;
CREATE TRIGGER trg_audit_users AFTER INSERT OR UPDATE OR DELETE ON users
  FOR EACH ROW EXECUTE FUNCTION fn_audit('username');
