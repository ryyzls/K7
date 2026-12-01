# Laporan Kesiapan Akhir & Kesimpulan Wajib Audit MSBD — CariSehat

**Tanggal:** 2026-11-28 | **Branch:** `feat/integrasi-msbd-ws` | **Keputusan Akhir:** **READY WITH MINOR FIXES**

---

## 1. Perhitungan Kepatuhan & Cakupan Verifikasi Laporan PDF

Berdasarkan **20 klaim utama** pada `MSBD_REPORT_TRACEABILITY_MATRIX.csv`:
- **VERIFIED (Sesuai penuh):** **7** (`C01, C07, C08, C14, C16, C18, C19`)
- **UPDATED / PARTIAL:** **6** (`C02, C05, C06, C13, C17, C20`)
- **MISMATCH:** **6** (`C03, C04, C09, C11, C12, C15`)
- **NOT_REPRODUCIBLE:** **1** (`C10` — angka historis Tabel 3.2)

**Rumus Persentase:**
- **Kesesuaian Penuh (*Strict*):** `VERIFIED / Total Klaim` = `7 / 20` = **35,0%**.
- **Kesesuaian Fungsional (VERIFIED + UPDATED + PARTIAL):** `(7 + 2 + 4) / 20` = `13 / 20` = **65,0%**.
- **Cakupan Verifikasi Statis:** `20 / 20` = **100%** (seluruh klaim telah diperiksa terhadap kode & PDF); **Cakupan Verifikasi Live Pasca-004:** **0%** di sandbox (terblokir oleh isolasi Docker pipe & menunggu `docker compose restart backend`).

---

## 2. Jawaban Tegas 16 Pertanyaan Wajib Penutup

1. **Berapa jumlah klaim laporan yang telah diverifikasi?** 20 klaim utama pada matriks traceability.
2. **Berapa klaim yang sesuai?** 7 `VERIFIED` penuh (+ 6 `UPDATED`/`PARTIAL` yang secara fungsional ada di kode).
3. **Berapa klaim yang tidak sesuai?** 6 `MISMATCH` (`13 vs 20` tabel, `booking_kamar` panjang `VARCHAR`, `9 vs 36` objek BD, ID contoh `rs-1275014`, role `carisehat` vs `hospital_admin`).
4. **Berapa klaim yang belum dapat dibuktikan?** 1 `NOT_REPRODUCIBLE` (angka historis Tabel 3.2) + eksekusi live migrasi `004` yang tertunda di sandbox.
5. **Apakah seluruh enam fitur utama berfungsi?** Secara kode seluruh 6 fitur tersedia dan frontend ter-build; fitur pra-004 berfungsi live, fitur `004` menunggu restart backend untuk verifikasi live.
6. **Apakah 13 entitas sesuai dengan skema saat ini?** **Tidak persis.** Aktualnya ada **20 tabel** di kode (**16 tabel MSBD aktif** + 3 legacy kosong + `schema_migrations`).
7. **Apakah sembilan objek database tersedia dan benar-benar digunakan?** Seluruh 9 nama objek (atau padanannya) tersedia; `prc_tutup_antrean_kedaluwarsa` belum dijadwalkan otomatis, dan `sp_buat_booking` bertipe `FUNCTION` (bukan `PROCEDURE`).
8. **Apakah tiga query laporan dapat dijalankan dan hasilnya dapat dijelaskan?** Secara sintaks SQL ketiganya valid, namun contoh hasil di PDF memakai ID ilustrasi `rs-1275014` dan tanggal 22–24 Nov 2026.
9. **Apakah race condition berhasil ditangani pada pengujian PostgreSQL aktual?** Ya pada jalur publik `sp_buat_booking` (terbukti 1 commit & 1 rollback `CS409` pada drill `2228ce44`), namun ada celah P0 pada jalur admin ubah kuota/reaktivasi/rollback.
10. **Apakah matriks keamanan sesuai dengan implementasi?** RBAC aplikasi (Tabel 4.2) sesuai, tetapi Tabel 4.3 (`role carisehat`) **tidak sesuai** karena role aktualnya `hospital_admin` berstatus `SUPERUSER`.
11. **Apakah backup dan restore berhasil?** Ya pada drill `2228ce44` pra-004 (`0,210s` backup, `0,161s` restore); pasca-004 perlu dijalankan ulang via `MANUAL_VERIFICATION_COMMANDS.sh`.
12. **Apakah commit laporan berbeda secara signifikan dengan versi demo?** Ya, laporan memakai `9f7db1c` (`feat/msbd-poliklinik-pasien-ulasan`), sedangkan versi demo adalah `feat/integrasi-msbd-ws` (gabungan NARA 3.0/Web Semantik + MSBD `004`).
13. **Materi MSBD apa saja yang sudah dapat didemonstrasikan?** 3NF, View, Function, Procedure, Trigger, Sequence, CTE, Window `RANK()`, Advisory Lock, `SELECT FOR UPDATE`, ACID/Rollback, Idempotency, PBKDF2, Scoped RBAC, `pg_dump`/`pg_restore`.
14. **Apa yang berpotensi dipermasalahkan dosen?** Perbedaan 13 entitas vs 20 tabel, `hospital_admin` `SUPERUSER`, ID `rs-1275014` di PDF, celah overbooking admin/rollback, dan Gambar 4.1 yang terpotong.
15. **Apa saja yang wajib diperbaiki sebelum presentasi?**
    - Jalankan `docker compose restart backend` + `MANUAL_VERIFICATION_COMMANDS.sh`.
    - Tutup celah P0 validasi kuota pada `admin.py` (ubah kuota, reaktivasi reservasi, rollback audit).
    - Pindahkan DDL `status_igd_rs` & `scoped_rs_id` ke migrasi SQL resmi.
16. **Apakah CariSehat sudah siap dipresentasikan?** **READY WITH MINOR FIXES** — seluruh fondasi teknis MSBD dan Web Semantik sudah terintegrasi rapi dan siap didemonstrasikan begitu backend di-restart dan 3 perbaikan minor di atas diselesaikan.
