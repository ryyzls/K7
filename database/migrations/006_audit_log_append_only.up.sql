-- =============================================================================
-- Migrasi 006 — Audit Log Append-Only untuk carisehat_app
-- =============================================================================
-- Cabut hak UPDATE, DELETE, dan TRUNCATE pada audit_log dari role runtime.
-- Trigger fn_audit() berjalan sebagai SECURITY DEFINER (pemilik = hospital_admin)
-- sehingga tetap dapat melakukan INSERT ke audit_log tanpa terpengaruh pembatasan ini.
--
-- Idempoten: REVOKE pada hak yang tidak dimiliki tidak menghasilkan error.
-- =============================================================================

-- Cabut UPDATE, DELETE, TRUNCATE pada audit_log dari carisehat_app
REVOKE UPDATE, DELETE, TRUNCATE ON TABLE audit_log FROM carisehat_app;

-- Pastikan INSERT tetap diberikan (mungkin sudah dari migrasi 005, tapi eksplisit)
GRANT INSERT, SELECT ON TABLE audit_log TO carisehat_app;

-- ---------------------------------------------------------------------------
-- Perbaiki DEFAULT PRIVILEGES: migrasi 005 memberi SELECT+INSERT+UPDATE+DELETE
-- pada tabel baru yang dibuat hospital_admin. Override khusus untuk audit_log
-- tidak memengaruhi tabel lain, tetapi catat niat agar migrasi berikutnya sadar.
-- ---------------------------------------------------------------------------
-- Catatan: ALTER DEFAULT PRIVILEGES hanya berlaku pada objek yang dibuat SETELAH
-- pernyataan ini. audit_log sudah ada, jadi REVOKE di atas sudah cukup.
-- Jika ada tabel audit_log baru di masa mendatang, tambahkan REVOKE secara eksplisit
-- pada migrasi yang bersangkutan.

-- Verifikasi (untuk debugging manual, bukan bagian eksekusi)
-- SELECT grantee, privilege_type, is_grantable
-- FROM   information_schema.role_table_grants
-- WHERE  table_name = 'audit_log' AND grantee = 'carisehat_app'
-- ORDER  BY privilege_type;
