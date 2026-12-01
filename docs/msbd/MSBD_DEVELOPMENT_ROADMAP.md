# Roadmap Pengembangan & Perbaikan MSBD — CariSehat

| Tahap | Prioritas | Item Pekerjaan | File Terdampak | Risiko Konflik | Manfaat Akademik / Nilai |
|---|---|---|---|---|---|
| **1. Perbaikan Bug Kritis** | **P0** | Validasi kapasitas aktif saat admin menurunkan `kuota_kamar` & reaktivasi `reservasi_konsultasi` (`fn_sisa_*` + advisory lock) | `backend/app/routers/admin.py` | Rendah | Menutup celah overbooking dari panel admin. |
| **1. Perbaikan Bug Kritis** | **P0** | Tambahkan pengecekan kuota & `scoped_rs_id` pada `rollback_audit_entry()` | `backend/app/routers/admin.py` (L815–916) | Rendah | Mencegah overbooking & lintas-RS saat 1-Click Rollback. |
| **1. Perbaikan Bug Kritis** | **P0** | Pindahkan DDL `status_igd_rs` & `admin_users.scoped_rs_id` ke migrasi SQL resmi (`005_*.up.sql`) | `database/migrations/`, `admin.py` | Rendah | Menjamin reproducibility penuh dari `docker compose up`. |
| **2. Penyelesaian Fitur** | **P1** | Restart backend & jalankan test integrasi `004` + drill `pg_dump`/`pg_restore` pasca-`004` | `tests/`, `docs/msbd/evidence/` | Rendah | Membuktikan 20 tabel & 6 view aktif di PostgreSQL. |
| **2. Penyelesaian Fitur** | **P1** | Tambahkan endpoint/cron pemanggil `CALL prc_tutup_antrean_kedaluwarsa()` | `backend/app/routers/admin.py` | Rendah | Stored procedure benar-benar dapat didemonstrasikan dari UI/API. |
| **3. Penguatan Keamanan** | **P1** | Buat role PostgreSQL aplikasi non-superuser (least privilege `SELECT, INSERT, UPDATE, DELETE, EXECUTE`) | `database/migrations/`, `.env` | Sedang | Menghilangkan risiko `SUPERUSER` pada akun backend. |
| **4. Optimasi & Pemulihan** | **P2** | Samakan iterasi PBKDF2 `auth_pasien.py` ke `210_000`, masking PII di `audit_log` atau batasi akses, + partial index `ulasan_rs` | `auth_pasien.py`, `004` | Rendah | Konsistensi keamanan & performa query peringkat. |
| **5. Fitur Tambahan Opsional** | **P3** | Native PostgreSQL RLS pada `booking_kamar`/`reservasi_konsultasi`, automated backup cron, database health panel | `database/migrations/`, `admin.py` | Sedang | Nilai tambah tinggi pada demonstrasi keamanan & operasional MSBD. |
