-- =============================================================================
-- Rollback Migrasi 007 — Nonaktifkan Native PostgreSQL Row-Level Security
-- =============================================================================

ALTER VIEW v_okupansi_kamar           RESET (security_invoker);
ALTER VIEW v_okupansi_poliklinik      RESET (security_invoker);
ALTER VIEW v_peringkat_rs             RESET (security_invoker);
ALTER VIEW v_ringkasan_aktivitas_user RESET (security_invoker);
ALTER VIEW v_ringkasan_booking_per_rs RESET (security_invoker);
ALTER VIEW v_statistik_dashboard      RESET (security_invoker);

DROP POLICY IF EXISTS rls_booking_select ON booking_kamar;
DROP POLICY IF EXISTS rls_booking_insert ON booking_kamar;
DROP POLICY IF EXISTS rls_booking_update ON booking_kamar;
DROP POLICY IF EXISTS rls_booking_delete ON booking_kamar;
ALTER TABLE booking_kamar NO FORCE ROW LEVEL SECURITY;
ALTER TABLE booking_kamar DISABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS rls_kuota_select ON kuota_kamar;
DROP POLICY IF EXISTS rls_kuota_insert ON kuota_kamar;
DROP POLICY IF EXISTS rls_kuota_update ON kuota_kamar;
DROP POLICY IF EXISTS rls_kuota_delete ON kuota_kamar;
ALTER TABLE kuota_kamar NO FORCE ROW LEVEL SECURITY;
ALTER TABLE kuota_kamar DISABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS rls_reservasi_select ON reservasi_konsultasi;
DROP POLICY IF EXISTS rls_reservasi_insert ON reservasi_konsultasi;
DROP POLICY IF EXISTS rls_reservasi_update ON reservasi_konsultasi;
DROP POLICY IF EXISTS rls_reservasi_delete ON reservasi_konsultasi;
ALTER TABLE reservasi_konsultasi NO FORCE ROW LEVEL SECURITY;
ALTER TABLE reservasi_konsultasi DISABLE ROW LEVEL SECURITY;
