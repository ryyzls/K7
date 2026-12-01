# Executive Summary — Audit Sistem MSBD CariSehat

**Tanggal:** 2026-11-28 | **Branch:** `feat/integrasi-msbd-ws` | **Estimasi Kesiapan MSBD (Bobot Audit Internal):** **73,0 / 100**

---

## Ringkasan Kondisi Aktual & Cakupan Pengujian
- **Keterbatasan Lingkungan Audit:** Akses Docker Engine & jaringan ke `localhost:8000`/`5433` dibatasi oleh sandbox, sehingga bukti live mengacu pada drill `2228ce44` (pra-004), sedangkan migrasi `004` (`users`, `poliklinik`, `ulasan_rs`, `favorit_rs`, `v_okupansi_poliklinik`, `v_peringkat_rs`, `sp_buat_reservasi_poliklinik`, `prc_tutup_antrean_kedaluwarsa`) diverifikasi secara **statis penuh** dan menunggu `docker compose restart backend` di terminal host.
- **Inventaris Basis Data Aktual:** **20 tabel** (**16 tabel MSBD aktif**, 3 legacy kosong, 1 `schema_migrations`), **6 view**, **12 function**, **1 stored procedure**, **17 trigger**, **0 RLS policy**.
- **Fitur Utama MSBD:** 6 kelompok fitur (Autentikasi Pasien, Booking Kamar, Reservasi Poliklinik + E-Ticket, Ulasan & Peringkat, Favorit & Dashboard Pasien, Panel Admin + Audit Log Rollback) **seluruhnya tersedia di kode** dan frontend berhasil di-build (`dist/assets/index-CXl5bmFX.js`). Notifikasi WA/Email & Pelaporan kesalahan RS **belum tersedia**.
- **Konsep MSBD Diterapkan:** DDL/DML/DQL, 3NF + Denormalisasi terkendali, CTE, Subquery, `GROUP BY`/`HAVING`, `RANK()` Window Function, View, Function, Procedure, Trigger, Sequence, ACID, `SELECT FOR UPDATE`, `pg_advisory_xact_lock`, Idempotency, PBKDF2-SHA256, Parameterized SQL, `pg_dump`/`pg_restore`.
- **Konsep Belum Diterapkan:** Native PostgreSQL RLS, Least-Privilege DB Role (`hospital_admin` masih `SUPERUSER`), Materialized View, WAL/PITR, Auto-Scheduler Backup.

---

## Temuan Kritis & Lima Prioritas Berikutnya
1. **[P0] Celah Overbooking Admin & Rollback Audit:** Penurunan kuota kamar, reaktivasi reservasi dibatalkan, dan 1-Click Rollback di `admin.py` belum memvalidasi sisa kuota aktif.
2. **[P0] Role DB `SUPERUSER`:** Backend terhubung memakai `hospital_admin` (`SUPERUSER = true`).
3. **[P0] Restart & Verifikasi Live `004`:** Jalankan `docker compose restart backend` dan perintah verifikasi di `docs/msbd/evidence/MANUAL_VERIFICATION_COMMANDS.sh`.
4. **[P1] Sinkronisasi Skema `status_igd_rs` & `scoped_rs_id`:** Pindahkan DDL runtime dari `admin.py` ke migrasi SQL resmi.
5. **[P1] Sinkronisasi Klaim Laporan PDF vs Kode:** Siapkan penjelasan jujur untuk perbedaan 13 entitas PDF vs 16 tabel MSBD aktif, nama role `carisehat` vs `hospital_admin`, dan ID contoh `rs-1275014` vs `rs-001`.

---

## Jawaban Tegas 12 Pertanyaan Wajib Audit
1. **Seberapa siap CariSehat dari sisi MSBD?** Cukup siap secara arsitektur dan objek SQL (**73,0/100**), namun **wajib restart backend & uji live `004`** serta menutup 2 celah overbooking admin sebelum demo.
2. **Apakah seluruh fitur transaksional berfungsi?** Jalur publik `sp_buat_booking` & `sp_buat_reservasi_poliklinik` dirancang atomik; jalur admin penurunan kuota/reaktivasi bermasalah (P0).
3. **Apakah pengelolaan basis data sudah baik?** Baik dari sisi 3NF, indeks, trigger audit, dan idempotency, namun kurang pada DDL runtime `status_igd_rs` & role `SUPERUSER`.
4. **Apakah ada kesalahan desain / kelemahan keamanan?** Ada: `hospital_admin` berstatus `SUPERUSER`, `rollback_audit_entry` belum cek `scoped_rs_id`/kuota, dan PII ikut tersimpan di JSONB `audit_log`.
5. **Apakah mekanisme transaksi mencegah overbooking?** Ya pada jalur pembuatan booking (`sp_buat_booking` teruji CS409), tetapi tidak pada jalur admin ubah kuota / reaktivasi / rollback.
6. **Apakah ada fitur tersedia tetapi belum terintegrasi?** `prc_tutup_antrean_kedaluwarsa` belum dijadwalkan otomatis; `/api/emergency/radar` belum disambungkan ke header `SiteHeader.jsx` cabang integrasi.
7. **Materi MSBD yang sudah diterapkan?** 3NF, View, Function, Procedure, Trigger, Sequence, CTE, Window Function `RANK()`, `pg_advisory_xact_lock`, `SELECT FOR UPDATE`, Idempotency, PBKDF2, `pg_dump`/`pg_restore`.
8. **Materi yang masih layak ditambahkan?** Least-privilege DB role (`GRANT`/`REVOKE`), Native RLS, dan `EXPLAIN ANALYZE` pasca-`004`.
9. **Fitur tambahan bernilai akademik paling tinggi?** Native PostgreSQL RLS untuk isolasi `scoped_rs_id` dan penjadwalan `prc_tutup_antrean_kedaluwarsa`.
10. **Apakah memenuhi ketentuan tugas besar?** Memenuhi sebagian besar (**PARTIAL** pada keamanan role DB, beberapa ketidaksesuaian angka di PDF, dan uji live `004` yang tertunda).
11. **Apa yang wajib diperbaiki sebelum presentasi?** Restart backend + jalankan verifikasi `004`, perbaiki celah P0 kuota/rollback di `admin.py`, dan siapkan klarifikasi perbedaan PDF.
12. **Apakah sistem layak didemonstrasikan?** **Ya, layak dengan perbaikan minor & verifikasi live pasca-restart.**
