-- =============================================================================
-- Migrasi 007 — Native PostgreSQL Row-Level Security (RLS)
-- =============================================================================
-- Mengaktifkan RLS pada tabel transaksional utama:
--   1. booking_kamar        (kolom cakupan: kode_rs)
--   2. kuota_kamar          (kolom cakupan: rs_id)
--   3. reservasi_konsultasi (kolom cakupan: rs_id)
--
-- Konteks sesi bersifat transaction-local (set_config(..., true)):
--   - app.rls_mode = 'admin_all' : superadmin / admin global
--   - app.rls_mode = 'operator'  : operator RS, wajib app.rls_rs_id = <rs_id>
--   - app.rls_mode = 'public'    : jalur publik & pasien (baca/buat reservasi)
--   - kosong / tidak diset       : DEFAULT DENY (0 baris / tolak DML)
--
-- Seluruh 6 view analitik diubah ke security_invoker = true (PostgreSQL 15+)
-- agar tidak melewati RLS melalui ownership view (hospital_admin).
-- =============================================================================

-- ---------------------------------------------------------------------------
-- 1. booking_kamar
-- ---------------------------------------------------------------------------
ALTER TABLE booking_kamar ENABLE ROW LEVEL SECURITY;
ALTER TABLE booking_kamar FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS rls_booking_select ON booking_kamar;
CREATE POLICY rls_booking_select ON booking_kamar
    FOR SELECT TO carisehat_app
    USING (
        current_setting('app.rls_mode', true) IN ('admin_all', 'public')
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

DROP POLICY IF EXISTS rls_booking_insert ON booking_kamar;
CREATE POLICY rls_booking_insert ON booking_kamar
    FOR INSERT TO carisehat_app
    WITH CHECK (
        current_setting('app.rls_mode', true) IN ('admin_all', 'public')
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

DROP POLICY IF EXISTS rls_booking_update ON booking_kamar;
CREATE POLICY rls_booking_update ON booking_kamar
    FOR UPDATE TO carisehat_app
    USING (
        current_setting('app.rls_mode', true) IN ('admin_all', 'public')
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    )
    WITH CHECK (
        current_setting('app.rls_mode', true) IN ('admin_all', 'public')
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

DROP POLICY IF EXISTS rls_booking_delete ON booking_kamar;
CREATE POLICY rls_booking_delete ON booking_kamar
    FOR DELETE TO carisehat_app
    USING (
        current_setting('app.rls_mode', true) = 'admin_all'
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

-- ---------------------------------------------------------------------------
-- 2. kuota_kamar
-- ---------------------------------------------------------------------------
ALTER TABLE kuota_kamar ENABLE ROW LEVEL SECURITY;
ALTER TABLE kuota_kamar FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS rls_kuota_select ON kuota_kamar;
CREATE POLICY rls_kuota_select ON kuota_kamar
    FOR SELECT TO carisehat_app
    USING (
        current_setting('app.rls_mode', true) IN ('admin_all', 'public')
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

DROP POLICY IF EXISTS rls_kuota_insert ON kuota_kamar;
CREATE POLICY rls_kuota_insert ON kuota_kamar
    FOR INSERT TO carisehat_app
    WITH CHECK (
        current_setting('app.rls_mode', true) = 'admin_all'
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

DROP POLICY IF EXISTS rls_kuota_update ON kuota_kamar;
CREATE POLICY rls_kuota_update ON kuota_kamar
    FOR UPDATE TO carisehat_app
    USING (
        current_setting('app.rls_mode', true) = 'admin_all'
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    )
    WITH CHECK (
        current_setting('app.rls_mode', true) = 'admin_all'
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

DROP POLICY IF EXISTS rls_kuota_delete ON kuota_kamar;
CREATE POLICY rls_kuota_delete ON kuota_kamar
    FOR DELETE TO carisehat_app
    USING (
        current_setting('app.rls_mode', true) = 'admin_all'
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

-- ---------------------------------------------------------------------------
-- 3. reservasi_konsultasi
-- ---------------------------------------------------------------------------
ALTER TABLE reservasi_konsultasi ENABLE ROW LEVEL SECURITY;
ALTER TABLE reservasi_konsultasi FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS rls_reservasi_select ON reservasi_konsultasi;
CREATE POLICY rls_reservasi_select ON reservasi_konsultasi
    FOR SELECT TO carisehat_app
    USING (
        current_setting('app.rls_mode', true) IN ('admin_all', 'public')
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

DROP POLICY IF EXISTS rls_reservasi_insert ON reservasi_konsultasi;
CREATE POLICY rls_reservasi_insert ON reservasi_konsultasi
    FOR INSERT TO carisehat_app
    WITH CHECK (
        current_setting('app.rls_mode', true) IN ('admin_all', 'public')
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

DROP POLICY IF EXISTS rls_reservasi_update ON reservasi_konsultasi;
CREATE POLICY rls_reservasi_update ON reservasi_konsultasi
    FOR UPDATE TO carisehat_app
    USING (
        current_setting('app.rls_mode', true) IN ('admin_all', 'public')
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    )
    WITH CHECK (
        current_setting('app.rls_mode', true) IN ('admin_all', 'public')
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

DROP POLICY IF EXISTS rls_reservasi_delete ON reservasi_konsultasi;
CREATE POLICY rls_reservasi_delete ON reservasi_konsultasi
    FOR DELETE TO carisehat_app
    USING (
        current_setting('app.rls_mode', true) = 'admin_all'
        OR (
            current_setting('app.rls_mode', true) = 'operator'
            AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
        )
    );

-- ---------------------------------------------------------------------------
-- 4. Views: pastikan security_invoker = true agar RLS tidak dilewati
-- ---------------------------------------------------------------------------
ALTER VIEW v_okupansi_kamar           SET (security_invoker = true);
ALTER VIEW v_okupansi_poliklinik      SET (security_invoker = true);
ALTER VIEW v_peringkat_rs             SET (security_invoker = true);
ALTER VIEW v_ringkasan_aktivitas_user SET (security_invoker = true);
ALTER VIEW v_ringkasan_booking_per_rs SET (security_invoker = true);
ALTER VIEW v_statistik_dashboard      SET (security_invoker = true);
