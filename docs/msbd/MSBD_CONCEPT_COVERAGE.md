# Matriks Cakupan Materi MSBD — CariSehat

| Kategori | Konsep MSBD | Status Implementasi | Lokasi Kode | Fitur yang Menggunakan | Bukti / Keterangan |
|---|---|---|---|---|---|
| **Dasar BD** | DDL, DML, DQL, Constraint (PK, FK, UNIQUE, CHECK, DEFAULT) | **Diterapkan** | `schema.sql`, `003`, `004` | Seluruh tabel MSBD | 42 constraint tervalidasi pada drill `2228ce44` + constraint baru di `004`. |
| **Dasar BD** | DCL (`GRANT` / `REVOKE`) | **Minimal / Belum Optimal** | `003` (tidak ada DCL khusus) | Role PostgreSQL | Aplikasi memakai 1 role `hospital_admin` berstatus `SUPERUSER`. |
| **Dasar BD** | Normalisasi (1NF–3NF) & Denormalisasi terkendali | **Diterapkan** | `004` (`poliklinik` dipisah dari `jadwal_konsultasi`), `rs_id`, `audit_log` JSONB | Poliklinik, Audit Log | `rs_id` didenormalisasi ke `reservasi_konsultasi`; snapshot JSONB di `audit_log`. |
| **SQL Lanjutan** | JOIN, Subquery, Correlated Subquery, GROUP BY, HAVING, Aggregate | **Diterapkan** | `003`, `004`, `admin.py`, `poliklinik_ulasan.py` | Okupansi, Peringkat RS, Dashboard | Terlihat di `v_okupansi_poliklinik`, `v_peringkat_rs`, `v_ringkasan_booking_per_rs`. |
| **SQL Lanjutan** | CTE (`WITH`), `generate_series`, `CASE WHEN`, `EXISTS`, `JSONB` | **Diterapkan** | `003` (`fn_audit`, `fn_jadwal_validasi`), `admin.py`, `docs/MSBD_ADVANCED_QUERIES.sql` | Validasi jadwal, Audit Diff | `to_jsonb(OLD)` / `to_jsonb(NEW)` pada `fn_audit()`. |
| **SQL Lanjutan** | Window Function (`RANK()`, `DENSE_RANK()`) | **Diterapkan** | `004` (`v_peringkat_rs` L302–329), `poliklinik_ulasan.py` | Peringkat Rumah Sakit | `RANK()` & `DENSE_RANK()` atas rata-rata rating & jumlah ulasan. |
| **Objek BD** | View, Function, Procedure, Trigger, Sequence | **Diterapkan** | `003`, `004` | Booking, Antrean, Audit, Peringkat | 6 View, 12 Function, 1 Procedure (`004`), 17 Trigger, 1 Sequence eksplisit. |
| **Objek BD** | Materialized View | **Belum diterapkan** | - | - | Data masih kecil; view biasa sudah cukup cepat. |
| **Transaksi** | ACID, `COMMIT`/`ROLLBACK`, `SAVEPOINT`, `SELECT FOR UPDATE`, `pg_advisory_xact_lock` | **Diterapkan** | `booking.py`, `admin.py`, `003`, `004` | Booking kamar & Antrean poli | Teruji race condition 2 worker pada `sp_buat_booking` (`CS409`). |
| **Keamanan** | PBKDF2-SHA256, SHA-256 Token, Parameterized SQL, Scoped RBAC | **Diterapkan di Aplikasi** | `auth_pasien.py`, `admin_auth.py`, `admin.py` | Login Pasien & Admin | Semua query pakai `text()` + bind parameter. |
| **Keamanan** | Native PostgreSQL Row-Level Security (RLS) | **Belum diterapkan** | - | - | Dinyatakan jujur di laporan; pembatasan di backend via `scoped_rs_id`. |
| **Performa** | Index (B-Tree, Partial Index), Connection Pool (`pool_pre_ping`) | **Diterapkan** | `003`, `004`, `connection.py` | Pencarian jadwal, antrean, ulasan | Partial index `uq_booking_pasien_aktif`, `idx_poliklinik_rs_aktif`. |
| **Pemulihan** | `pg_dump` / `pg_restore`, Retention script | **Diterapkan (Manual)** | `scripts/backup_db.sh`, `backup_db.ps1` | Pemulihan DB | Drill `-Fc` sukses 0,21s backup / 0,16s restore pada `2228ce44`. |
| **Pemulihan** | WAL Archiving, PITR, Replication, Auto-Scheduler | **Belum diterapkan** | - | - | Cron di `backup_db.sh` hanya contoh komentar. |
