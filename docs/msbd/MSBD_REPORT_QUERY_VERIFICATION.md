# Verifikasi Tiga Query Lanjutan Laporan PDF MSBD

## 1. Query 1 — Analisis Tren Reservasi Harian (Hal. 10 PDF)
```sql
WITH days AS (
  SELECT generate_series(
    CURRENT_DATE - INTERVAL '6 days',
    CURRENT_DATE, '1 day')::date AS tgl
)
SELECT d.tgl AS tanggal,
  (SELECT COUNT(*) FROM booking_kamar b WHERE b.created_at::date = d.tgl) AS booking,
  (SELECT COUNT(*) FROM reservasi_konsultasi r WHERE r.created_at::date = d.tgl) AS poli
FROM days d
ORDER BY d.tgl;
```
- **Verifikasi Statis:** Query 100% valid di PostgreSQL (`booking_kamar` dan `reservasi_konsultasi` sama-sama memiliki `created_at TIMESTAMPTZ`).
- **Klaim Tabel 3.2 PDF (22–24 Nov 2026: `0/2`, `5/9`, `4/11`):** **NOT REPRODUCIBLE** dari `seed_msbd.py` saat ini (`seed_msbd.py` hanya mengisi `poliklinik`, `jadwal_konsultasi`, `users`, `ulasan_rs`, `favorit_rs`, bukan transaksi 22–24 Nov 2026) serta menggunakan `CURRENT_DATE` yang bergeser tiap hari.

---

## 2. Query 2 — Analisis Okupansi Kamar >= 85% (Hal. 10 PDF)
```sql
SELECT rs_id, jenis_kamar, kapasitas, terisi_hari_ini, sisa_hari_ini,
  ROUND(terisi_hari_ini::numeric / NULLIF(kapasitas, 0) * 100, 1) AS persen_okupansi
FROM v_okupansi_kamar
WHERE kapasitas > 0 AND terisi_hari_ini::numeric / kapasitas >= 0.85
ORDER BY persen_okupansi DESC, sisa_hari_ini ASC;
```
- **Verifikasi Statis:** View `v_okupansi_kamar` tersedia di `003_admin_core.up.sql` (L355) dengan kolom persis sama (`rs_id`, `jenis_kamar`, `kapasitas`, `terisi_hari_ini`, `sisa_hari_ini`).
- **Klaim Tabel 3.3 PDF (`rs-1275014` ICU 100%, `rs-1275036` Kelas III 90%):** **MISMATCH** — ID `rs-1275014` dan `rs-1275036` bukan ID CariSehat (`rs-001`..`rs-206`), melainkan contoh ilustrasi.

---

## 3. Query 3 — Pemeringkatan RS Berdasarkan Ulasan (Hal. 11 PDF)
```sql
SELECT rs_id, COUNT(*) AS total_ulasan,
  ROUND(AVG(rating)::numeric, 2) AS rata_rating,
  RANK() OVER (ORDER BY AVG(rating) DESC, COUNT(*) DESC) AS peringkat_rating
FROM ulasan_rs
WHERE status_moderasi = 'disetujui'
GROUP BY rs_id
ORDER BY peringkat_rating
LIMIT 5;
```
- **Verifikasi Statis:** Tabel `ulasan_rs` dan kolom `status_moderasi`, `rating`, `rs_id` tersedia di `004` L121; view `v_peringkat_rs` (`004` L302) mengimplementasikan logika `RANK()` ini secara langsung dan dipakai oleh halaman `/peringkat` (`RankingPage.jsx`).
- **Klaim Tabel 3.4 PDF (`rs-1275014` 14 ulasan, `rs-1275025` 9 ulasan):** **MISMATCH** — data contoh ilustrasi; `seed_msbd.py` mengisi 6 ulasan sampel pada 4 RS pertama (`rs-001`..`rs-004`).
