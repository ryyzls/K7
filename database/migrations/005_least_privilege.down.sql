-- =============================================================================
-- Rollback Migrasi 005 — Cabut least-privilege role carisehat_app
-- =============================================================================
-- Jalankan HANYA untuk rollback konfigurasi ke kondisi sebelum migrasi 005.
-- Urutan: cabut privilege → hapus role → kembalikan PUBLIC schema privilege.
-- =============================================================================

-- Kembalikan DEFAULT PRIVILEGES ke default (tidak ada default khusus untuk carisehat_app)
ALTER DEFAULT PRIVILEGES FOR ROLE hospital_admin IN SCHEMA public
    REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM carisehat_app;

ALTER DEFAULT PRIVILEGES FOR ROLE hospital_admin IN SCHEMA public
    REVOKE USAGE, SELECT ON SEQUENCES FROM carisehat_app;

ALTER DEFAULT PRIVILEGES FOR ROLE hospital_admin IN SCHEMA public
    REVOKE EXECUTE ON FUNCTIONS FROM carisehat_app;

-- Cabut EXECUTE pada functions & procedure
REVOKE EXECUTE ON ALL FUNCTIONS  IN SCHEMA public FROM carisehat_app;
REVOKE EXECUTE ON ALL PROCEDURES IN SCHEMA public FROM carisehat_app;

-- Cabut privilege tabel, view, sequence
REVOKE ALL ON ALL TABLES    IN SCHEMA public FROM carisehat_app;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM carisehat_app;

-- Cabut schema USAGE
REVOKE USAGE ON SCHEMA public FROM carisehat_app;

-- Kembalikan PUBLIC CREATE pada schema public (hanya jika diperlukan untuk kompatibilitas PG < 15)
-- GRANT CREATE ON SCHEMA public TO PUBLIC;  -- uncomment jika diperlukan

-- Hapus role (gagal jika masih ada koneksi aktif — pastikan backend sudah berhenti)
DROP ROLE IF EXISTS carisehat_app;

-- Catatan: status_igd_rs dan kolom scoped_rs_id TIDAK dihapus di rollback ini
-- karena mungkin sudah berisi data. Hapus manual jika memang diperlukan.
