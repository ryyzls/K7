-- =============================================================================
-- Rollback Migrasi 006 — Kembalikan UPDATE dan DELETE pada audit_log
-- =============================================================================
-- PERINGATAN: Mengembalikan hak ini memungkinkan runtime memodifikasi riwayat audit.
-- Jalankan hanya jika rollback benar-benar diperlukan.
-- =============================================================================

GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE audit_log TO carisehat_app;
