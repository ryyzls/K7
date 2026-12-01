# Audit Transaksi dan Konkurensi — CariSehat

## 1. Mekanisme Pengendalian Transaksi Aktual
1. **Booking Kamar (`booking.py`, `003` L205 `sp_buat_booking`):**
   - Idempotency ledger (`booking_idempotency`) menggunakan SHA-256 payload + key hash.
   - `pg_advisory_xact_lock(hashtextextended('booking:' || p_rs || ':' || p_jenis, 0))` mengunci slot `(rs_id, jenis_kamar)` selama transaksi berlangsung.
   - Pemeriksaan ulang kuota via `fn_sisa_kamar(...)` sebelum `INSERT` (melempar `CS409` bila habis).
   - Pembaruan booking di `admin.py` menggunakan `SELECT ... FOR UPDATE` + advisory lock.
2. **Reservasi Poliklinik & Antrean Atomik (`004` L148 `sp_buat_reservasi_poliklinik`):**
   - `pg_advisory_xact_lock(hashtextextended('poli_antrean:' || p_jadwal || ':' || p_tanggal, 0))`.
   - Validasi jadwal aktif, status aktif poliklinik, hari praktik (`ISODOW`), jam praktik WIB, kuota sesi dokter (`fn_sisa_kuota_konsultasi`), dan kuota harian `poliklinik`.
   - Nomor antrean `COALESCE(MAX(nomor_antrean), 0) + 1` dilindungi lock + `UNIQUE (jadwal_id, tanggal, nomor_antrean)` + `seq_tiket_poliklinik`.

---

## 2. Hasil Pengujian Konkurensi Aktual vs Keterbatasan Lingkungan
- **Bukti Teruji pada Deployment `2228ce44` (`docs/MSBD_TRANSACTION_SECURITY_REPORT.md`, DB sintetis `msbd_audit_1795674159348_test`):**
  - **2 worker memesan kamar terakhir bersamaan:** Worker 1 `COMMIT` (0,706s), Worker 2 menunggu lock lalu `ROLLBACK` dengan `pgcode=CS409` (0,708s). Total booking = 1, sisa = 0 (**0 overbooking**).
  - **Rollback transaksi (`INSERT` + `1/0`):** `booking_absent=true`, `audit_unchanged=true` (audit trigger ikut batal bersama transaksi).
- **Skenario Tambahan (`004` `sp_buat_reservasi_poliklinik`, 5–20 worker bersamaan):** **BELUM DIUJI LIVE** karena akses Docker/PostgreSQL terisolasi dari sandbox dan container `backend` belum di-restart.

---

## 3. Celah Transaksi & Audit Rollback yang Teridentifikasi (P0)
1. **P0 — `admin.py` Update Kuota Kamar & Reaktivasi Reservasi:** Penurunan kapasitas `kuota_kamar` dan pengaktifan ulang `reservasi_konsultasi` yang dibatalkan tidak memeriksa okupansi aktif (`capacity=0, occupied=1` dan `capacity=1, active=2` terkonfirmasi pada drill `2228ce44`).
2. **P0 — `admin.py` `rollback_audit_entry()` (L815–916):** 1-Click Rollback pada `booking_kamar` / `kuota_kamar` / `reservasi_konsultasi` menimpa baris langsung tanpa memeriksa `fn_sisa_kamar` atau `scoped_rs_id`, berisiko memunculkan overbooking saat pemulihan.
3. **P1 — `fn_jadwal_validasi`:** Memakai `EXISTS` tanpa `EXCLUDE USING gist` / lock serialisasi pada jadwal dokter.
