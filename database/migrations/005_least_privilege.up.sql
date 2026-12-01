-- =============================================================================
-- Migrasi 005 — Least-Privilege Role: carisehat_app
-- =============================================================================
-- Buat role runtime aplikasi yang terpisah dari akun administratif (hospital_admin).
-- Idempoten: seluruh pernyataan aman dijalankan berulang kali pada database existing
-- maupun instalasi baru.
-- =============================================================================

-- ---------------------------------------------------------------------------
-- A. Pindahkan DDL runtime ke skema resmi
--    (status_igd_rs — sebelumnya CREATE TABLE IF NOT EXISTS di dalam kode Python)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS status_igd_rs (
    rs_id        VARCHAR(20)  PRIMARY KEY,
    status_igd   VARCHAR(16)  NOT NULL DEFAULT 'normal'
                              CHECK (status_igd IN ('normal', 'siaga', 'penuh')),
    catatan      TEXT         NOT NULL DEFAULT '',
    updated_by   VARCHAR(60)  NOT NULL DEFAULT 'system',
    updated_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Kolom scoped_rs_id pada admin_users (sebelumnya ALTER TABLE di kode Python)
ALTER TABLE admin_users ADD COLUMN IF NOT EXISTS scoped_rs_id VARCHAR(20);

-- ---------------------------------------------------------------------------
-- B. Buat role runtime carisehat_app (idempoten)
-- ---------------------------------------------------------------------------
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'carisehat_app') THEN
        CREATE ROLE carisehat_app
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOINHERIT
            NOBYPASSRLS
            NOREPLICATION
            CONNECTION LIMIT 50;
    END IF;
END;
$$;

-- Password diatur via variabel environment pada database server saat deploy.
-- Blok berikut sengaja dikosongkan; password diatur di luar migrasi menggunakan
-- psql "\password carisehat_app" atau perintah ALTER ROLE ... PASSWORD di script
-- terpisah yang tidak masuk version control.

-- ---------------------------------------------------------------------------
-- C. Cabut PUBLIC privilege default pada schema public
--    (sejak PostgreSQL 15 PUBLIC sudah tidak mendapat CREATE, hanya USAGE; ini
--     dikembalikan ke definisi eksplisit agar eksplisit dan tidak bergantung versi)
-- ---------------------------------------------------------------------------
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL   ON SCHEMA public FROM PUBLIC;
GRANT  USAGE ON SCHEMA public TO carisehat_app;

-- ---------------------------------------------------------------------------
-- D. GRANT pada tabel BASE (DML: SELECT, INSERT, UPDATE, DELETE)
-- ---------------------------------------------------------------------------

-- Tabel read-write lengkap yang dibutuhkan runtime
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
    admin_sessions,
    admin_users,
    booking_idempotency,
    booking_kamar,
    favorit_rs,
    jadwal_konsultasi,
    kuota_kamar,
    poliklinik,
    reservasi_konsultasi,
    role_permissions,
    roles,
    rumah_sakit,
    status_igd_rs,
    ulasan_rs,
    user_sessions,
    users,
    audit_log
TO carisehat_app;

-- Referensi: hanya SELECT (data wilayah statis)
GRANT SELECT ON TABLE
    kabupaten_kota,
    provinsi
TO carisehat_app;

-- schema_migrations: runtime hanya perlu SELECT (pengecekan versi)
-- Migrasi sendiri berjalan melalui hospital_admin atau akun administratif.
GRANT SELECT ON TABLE schema_migrations TO carisehat_app;

-- ---------------------------------------------------------------------------
-- E. GRANT pada VIEW (SELECT saja)
-- ---------------------------------------------------------------------------
GRANT SELECT ON TABLE
    v_okupansi_kamar,
    v_okupansi_poliklinik,
    v_peringkat_rs,
    v_ringkasan_aktivitas_user,
    v_ringkasan_booking_per_rs,
    v_statistik_dashboard
TO carisehat_app;

-- ---------------------------------------------------------------------------
-- F. GRANT pada SEQUENCE (USAGE + SELECT agar currval/nextval berfungsi)
-- ---------------------------------------------------------------------------
GRANT USAGE, SELECT ON SEQUENCE
    admin_users_id_seq,
    audit_log_id_seq,
    booking_kamar_id_seq,
    jadwal_konsultasi_id_seq,
    kabupaten_kota_id_seq,
    poliklinik_id_seq,
    provinsi_id_seq,
    reservasi_konsultasi_id_seq,
    rumah_sakit_id_seq,
    seq_tiket_poliklinik,
    ulasan_rs_id_seq,
    users_id_seq
TO carisehat_app;

-- ---------------------------------------------------------------------------
-- G. GRANT EXECUTE pada function dan procedure yang digunakan runtime
-- ---------------------------------------------------------------------------
GRANT EXECUTE ON FUNCTION
    fn_audit(),
    fn_booking_validasi(),
    fn_hari_ini_wib(),
    fn_jadwal_validasi(),
    fn_kapasitas_kamar(text, text),
    fn_set_updated_at(),
    fn_sisa_kamar(text, text, date, date, integer),
    fn_sisa_kuota_konsultasi(integer, date),
    fn_terisi_kamar(text, text, date, date, integer),
    sp_buat_reservasi_poliklinik(text, integer, integer, text, text, date, text, text),
    sp_buat_reservasi_konsultasi(text, integer, text, text, date, text, text),
    sp_buat_booking(text, text, text, text, date, date, text, text)
TO carisehat_app;

GRANT EXECUTE ON PROCEDURE
    prc_tutup_antrean_kedaluwarsa(date)
TO carisehat_app;

-- ---------------------------------------------------------------------------
-- H. DEFAULT PRIVILEGES: tabel/sequence/function baru yang dibuat oleh hospital_admin
--    secara otomatis diberikan grant ke carisehat_app
-- ---------------------------------------------------------------------------
ALTER DEFAULT PRIVILEGES FOR ROLE hospital_admin IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO carisehat_app;

ALTER DEFAULT PRIVILEGES FOR ROLE hospital_admin IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO carisehat_app;

ALTER DEFAULT PRIVILEGES FOR ROLE hospital_admin IN SCHEMA public
    GRANT EXECUTE ON FUNCTIONS TO carisehat_app;

-- ---------------------------------------------------------------------------
-- I. Cabut privilege yang tidak diperlukan runtime
--    (carisehat_viewer hanya punya SELECT pada views — tidak ada perubahan)
-- ---------------------------------------------------------------------------
-- Pastikan carisehat_app tidak memiliki SUPERUSER atau privilege DDL apa pun.
-- Pemeriksaan ini dilakukan di bagian pengujian, bukan di SQL DDL.

-- ---------------------------------------------------------------------------
-- J. Catat versi migrasi (ditangani oleh migrate.py, bukan di sini)
-- ---------------------------------------------------------------------------
