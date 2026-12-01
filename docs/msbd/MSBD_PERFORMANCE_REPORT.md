# Audit Performa & Optimasi PostgreSQL — CariSehat

## 1. Konfigurasi Koneksi & Indexing
- **Connection Pooling (`backend/app/database/connection.py`):** Menggunakan SQLAlchemy `create_engine(settings.database_url, pool_pre_ping=True)` dengan pool default (5 koneksi + max_overflow 10).
- **Indeks Terpasang (`003` & `004`):** `idx_booking_status`, `idx_booking_tanggal`, `uq_booking_pasien_aktif` (partial unique), `idx_jadwal_rs_hari`, `idx_reservasi_jadwal`, `uq_reservasi_pasien_aktif`, `idx_audit_waktu`, `idx_audit_tabel`, `idx_poliklinik_rs_aktif` (partial index), `idx_jadwal_poliklinik`, `idx_booking_user`, `idx_reservasi_user`, `idx_reservasi_jadwal_tgl_status`, `idx_favorit_rs_id`, `idx_ulasan_rs_moderasi`.

## 2. Hasil Pengukuran & Keterbatasan Pengujian
- **Pengukuran Aktual yang Tersedia (`docs/MSBD_QUERY_RESULTS.md` / `2228ce44`):**
  - Query analitik pada database kecil (`1` booking, `0` kuota) dieksekusi dalam sub-milidetik hingga beberapa milidetik, sehingga **tidak merepresentasikan beban produksi**.
- **Pengujian Beban 5 / 10 / 20 Konkurensi & `EXPLAIN ANALYZE` Pasca-004:**
  - **BLOCKED di sandbox** karena Docker Engine & port `5433` tidak dapat diakses dari sandbox.
  - Perintah `EXPLAIN (ANALYZE, BUFFERS)` manual untuk verifikasi pasca-restart telah disediakan di `docs/msbd/evidence/MANUAL_VERIFICATION_COMMANDS.sh`.
- **Potensi Optimasi:**
  1. Pada `seed_msbd.py` & `poliklinik_ulasan.py`, pastikan query halaman `/peringkat` membaca `v_peringkat_rs` dengan indeks `idx_ulasan_rs_moderasi (rs_id, status_moderasi, created_at DESC)` — saat ini `v_peringkat_rs` melakukan `GROUP BY rs_id` pada ulasan `disetujui`, yang akan terbantu oleh partial index `WHERE status_moderasi = 'disetujui'`.
  2. `v_ringkasan_aktivitas_user` memakai 4 correlated subquery per user; untuk jumlah user besar, `LEFT JOIN` agregasi terkelompok lebih efisien.
