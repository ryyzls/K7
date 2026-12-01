# Laporan Perbaikan MSBD P0 — Integritas Transaksi & Audit Rollback

- **Branch:** `feat/integrasi-msbd-ws`
- **Tanggal Verifikasi:** 2026-11-29
- **Status Akhir:** Seluruh cakupan P0 selesai diimplementasikan dan lulus **15/15** pengujian unit, live PostgreSQL 17 terisolasi (`carisehat_p0_test`), serta health check API & Fuseki (`206` RS).

---

## 1. Temuan yang Diperbaiki

1. **Penurunan kapasitas kamar di bawah booking aktif (`kuota_kamar`):**
   - Sebelumnya `upsert_kuota` dan `step_kuota` langsung memperbarui/menghapus `kuota_kamar` tanpa mengunci slot kamar dan tanpa memeriksa jumlah booking aktif pada periode berjalan/mendatang.
   - Sekarang seluruh jalur perubahan kuota kamar memanggil `_check_room_quota_reduction` yang mengunci `booking:{rs_id}:{jenis_kamar}`, menghitung puncak okupansi aktif per hari (`status <> 'dibatalkan' AND COALESCE(tanggal_keluar, tanggal_masuk) >= fn_hari_ini_wib()`), dan menolak penurunan di bawah puncak aktif dengan **HTTP 409**.

2. **Penurunan kapasitas poliklinik & jadwal konsultasi (`poliklinik`, `jadwal_konsultasi`):**
   - Sebelumnya `update_poliklinik_admin` (`kuota_harian`) dan `update_jadwal` (`kuota_per_sesi`) tidak memeriksa reservasi aktif, sehingga dapat menyebabkan kuota lebih kecil dari jumlah pasien yang sudah terdaftar.
   - Sekarang masing-masing memanggil `_check_poli_quota_reduction` dan `_check_jadwal_quota_reduction` dengan advisory lock transaksi dan validasi puncak reservasi aktif (`status <> 'dibatalkan' AND tanggal >= fn_hari_ini_wib()`), menolak dengan **HTTP 409** bila kuota baru < reservasi aktif.

3. **Reaktivasi booking kamar & reservasi poliklinik yang dibatalkan:**
   - Sebelumnya admin dapat mengubah status `dibatalkan` menjadi status aktif pada `booking_kamar` (`update_booking`) maupun `reservasi_konsultasi` (`update_reservasi`) tanpa pemeriksaan kapasitas.
   - Sekarang `update_booking` memanggil `_check_room_booking_capacity` (menggunakan `fn_sisa_kamar` dan lock `booking:{kode_rs}:{jenis_kamar}`) dan `update_reservasi` memanggil `_check_reservasi_capacity` (memeriksa `kuota_per_sesi` dan `kuota_harian` dengan lock `poli_antrean:{jadwal_id}:{tanggal}`), menolak dengan **HTTP 409** jika kapasitas penuh.
   - *Catatan DB trigger:* Pada PostgreSQL aktual, `booking_kamar` juga memiliki trigger yang menolak reaktivasi booking berstatus `dibatalkan` (`CS422` → **HTTP 422**). Pemeriksaan kapasitas di aplikasi tetap berjalan lebih dulu untuk mencegah overbooking dengan **HTTP 409** saat penuh, sementara saat kapasitas tersedia trigger PostgreSQL tetap menegakkan **HTTP 422**.

4. **Celah otorisasi, cakupan RS, kapasitas, dan integritas referensial pada `rollback_audit_entry`:**
   - Sebelumnya `rollback_audit_entry` tidak memeriksa `scoped_rs_id` operator RS, tidak memvalidasi kapasitas saat memulihkan record/kuota, tidak mengunci baris target (`FOR UPDATE`), dan menangkap seluruh exception menjadi HTTP 400.
   - Sekarang `rollback_audit_entry`:
     - Berjalan atomik di dalam `with tx(db):` sehingga error integritas referensial (`IntegrityError` / FK / PK) otomatis dipetakan ke **HTTP 409** dan `audit_log` tidak mencatat entri yatim saat transaksi gagal.
     - Memvalidasi cakupan RS operator via `_resolve_rollback_rs_id` + `_enforce_rs_scope` (menolak rollback lintas RS maupun `admin_users` oleh operator dengan **HTTP 403**).
     - Mengunci baris target dengan `SELECT ... FOR UPDATE` pada `UPDATE` dan memanggil `_validate_rollback_restore_state` sebelum mutasi `UPDATE`/`DELETE`/`INSERT` (termasuk mengecek kapasitas default `5` saat membatalkan `INSERT` override `kuota_kamar`).

---

## 2. File yang Diubah / Ditambahkan

| File | Perubahan |
| :--- | :--- |
| [backend/app/routers/admin.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/routers/admin.py) | Penambahan helper locking & validasi (`_lock_room`, `_check_room_quota_reduction`, `_check_room_booking_capacity`, `_lock_poli_slot`, `_check_poli_quota_reduction`, `_check_jadwal_quota_reduction`, `_check_reservasi_capacity`, `_resolve_rollback_rs_id`, `_validate_rollback_restore_state`) serta integrasi ke `update_booking`, `upsert_kuota`, `step_kuota`, `update_jadwal`, `update_reservasi`, `update_poliklinik_admin`, dan `rollback_audit_entry`. |
| [tests/test_p0_transaction_integrity.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/tests/test_p0_transaction_integrity.py) | Suite uji terisolasi (9 unit test + 5 live PostgreSQL test + 1 live health/Fuseki check). |
| [docs/msbd/evidence/P0_TRANSACTION_INTEGRITY_REPORT.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/msbd/evidence/P0_TRANSACTION_INTEGRITY_REPORT.md) | Laporan hasil perbaikan dan bukti verifikasi P0. |

*(Tidak ada perubahan pada frontend, RDF, ontology, SPARQL, Fuseki, chatbot NARA, migrasi `003`/`004`, maupun RLS/role baru.)*

---

## 3. Mekanisme Locking & Validasi

| Jalur | Advisory Lock Key | Validasi Utama | Kode HTTP Penolakan |
| :--- | :--- | :--- | :--- |
| Booking & Kuota Kamar (`sp_buat_booking`, `upsert_kuota`, `step_kuota`, `update_booking`, rollback `kuota_kamar`/`booking_kamar`) | `pg_advisory_xact_lock(hashtextextended('booking:' \|\| rs_id \|\| ':' \|\| jenis_kamar, 0))` | Puncak booking aktif harian (`_check_room_quota_reduction`) & `fn_sisa_kamar` (`_check_room_booking_capacity`) | `409` konflik kapasitas, `403` lintas RS, `422` tanggal/trigger invalid |
| Reservasi & Slot Poliklinik (`sp_buat_reservasi_poliklinik`, `update_reservasi`, rollback `reservasi_konsultasi`) | `pg_advisory_xact_lock(hashtextextended('poli_antrean:' \|\| jadwal_id \|\| ':' \|\| tanggal, 0))` | Batas `kuota_per_sesi` & `kuota_harian` (`_check_reservasi_capacity`) | `409` kuota penuh, `403` lintas RS |
| Kapasitas Poliklinik (`update_poliklinik_admin`, rollback `poliklinik`) | `pg_advisory_xact_lock(hashtextextended('poli_cap:' \|\| pid, 0))` | Puncak reservasi aktif harian (`_check_poli_quota_reduction`) | `409` kuota < reservasi aktif, `403` lintas RS |
| Kapasitas Jadwal (`update_jadwal`, rollback `jadwal_konsultasi`) | `pg_advisory_xact_lock(hashtextextended('jadwal_cap:' \|\| jid, 0))` | Puncak reservasi aktif harian (`_check_jadwal_quota_reduction`) | `409` kuota < reservasi aktif, `403` lintas RS |
| Audit Rollback (`rollback_audit_entry`) | Lock spesifik entitas + `SELECT ... FOR UPDATE` | Permission tabel, `_enforce_rs_scope`, `_validate_rollback_restore_state`, `with tx(db)` | `403` scope/izin, `409` overbooking/FK, `404` target hilang |

---

## 4. Hasil Pengujian (PASS / FAIL / NOT RUN)

Pengujian dijalankan langsung di dalam container `carisehat-api` terhadap database kloningan terisolasi `carisehat_p0_test` pada PostgreSQL 17 (`carisehat-db`), kemudian `carisehat_p0_test` dihapus kembali setelah pengujian selesai sehingga database utama `carisehat` tetap utuh.

| Skenario Uji | Mode Uji | Status |
| :--- | :--- | :--- |
| Penurunan kapasitas kamar di bawah booking aktif ditolak (`409`) | Unit + Live PostgreSQL (`test_01`, `test_live_01`) | **PASS** |
| Penurunan kapasitas kamar yang valid berhasil | Unit + Live PostgreSQL (`test_02`, `test_live_01`) | **PASS** |
| Penurunan kapasitas poliklinik & jadwal di bawah reservasi aktif ditolak (`409`) & valid berhasil | Unit + Live PostgreSQL (`test_03`, `test_live_02`) | **PASS** |
| Reaktivasi booking kamar / reservasi poliklinik saat kapasitas penuh ditolak (`409`) | Unit + Live PostgreSQL (`test_04`, `test_06`, `test_live_03`) | **PASS** |
| Reaktivasi saat kapasitas tersedia (`reservasi_konsultasi` berhasil; `booking_kamar` ditahan trigger DB `422` tanpa overbooking) | Unit + Live PostgreSQL (`test_05`, `test_06`, `test_live_03`) | **PASS** |
| Rollback lintas RS oleh operator ditolak (`403`) | Unit + Live PostgreSQL (`test_07`, `test_live_04`) | **PASS** |
| Rollback yang menyebabkan overbooking ditolak (`409`) & jumlah `audit_log` tetap konsisten | Unit + Live PostgreSQL (`test_08`, `test_live_04`) | **PASS** |
| Rollback yang valid berhasil & konflik integritas referensial dipetakan ke `409` | Unit + Live PostgreSQL (`test_08`, `test_09`, `test_live_04`) | **PASS** |
| Race condition `sp_buat_booking` paralel + penurunan kuota admin tidak menghasilkan overbooking | Live PostgreSQL (`test_live_05`) | **PASS** |
| Regresi `sp_buat_booking`, `sp_buat_reservasi_poliklinik`, dan `audit_log` | Live PostgreSQL (`test_live_01`, `test_live_02`, `test_live_04`) | **PASS** |
| API Health (`postgres: ok`, `fuseki: ok`) dan dataset Fuseki tetap `206` RS | Live HTTP (`TestP0LiveHealth` & `curl /api/health`) | **PASS** |

**Ringkasan eksekusi:** `Ran 15 tests in 3.332s — OK` (`0` failed, `0` errors, `0` skipped).

---

## 5. Bukti Sebelum & Sesudah Perbaikan

- **Sebelum perbaikan:**
  - `upsert_kuota` dan `step_kuota` dapat menurunkan `kuota_kamar.kapasitas` menjadi `0` atau `1` meskipun terdapat `2+` booking aktif (`status <> 'dibatalkan'`).
  - `update_poliklinik_admin` dan `update_jadwal` dapat menurunkan `kuota_harian` / `kuota_per_sesi` di bawah reservasi aktif.
  - `update_reservasi` dapat mengaktifkan kembali reservasi `dibatalkan` walaupun kuota sesi/harian sudah penuh.
  - `rollback_audit_entry` tidak memvalidasi `scoped_rs_id`, tidak mengecek kapasitas pasca-pemulihan, dan mengembalikan `HTTP 400` untuk error FK/integritas.
- **Sesudah perbaikan:**
  - Seluruh jalur admin dan rollback menggunakan advisory lock yang seragam dengan jalur publik (`booking:{rs}:{jenis}`, `poli_antrean:{jadwal}:{tanggal}`) dalam `with tx(db):`.
  - Penurunan kapasitas dan reaktivasi/rollback yang memicu overbooking atau pelanggaran FK ditolak dengan `HTTP 409`, pelanggaran cakupan RS operator ditolak dengan `HTTP 403`, dan transaksi gagal di-rollback tanpa meninggalkan entri audit yatim.
  - Terverifikasi oleh `15/15` test (`TestP0UnitIntegrity`, `TestP0LivePostgres`, `TestP0LiveHealth`) serta `/api/health` returning `{"postgres":"ok","fuseki":"ok","jumlah_rs":206}`.

---

## 6. Risiko yang Masih Tersisa

1. **Akses `DEFAULT` kuota kamar (`5`) saat baris `kuota_kamar` belum dibuat:** Fungsi `fn_sisa_kamar` mengasumsikan kapasitas default `5` bila belum ada baris di `kuota_kamar`; `rollback_audit_entry` pada aksi `INSERT` `kuota_kamar` sudah memvalidasi terhadap kapasitas default `5`.
2. **Konflik jadwal dokter vs kuota harian poliklinik:** Lock `poli_antrean:{jadwal_id}:{tanggal}` mengunci per jadwal dokter; apabila satu poliklinik memiliki beberapa jadwal dokter pada tanggal yang sama yang berbagi `kuota_harian`, pemeriksaan `used_poli` tetap berjalan, namun pada konkurensi ekstrem lintas-jadwal dalam poliklinik yang sama dapat dipertimbangkan lock tambahan `poli_day:{poliklinik_id}:{tanggal}` pada iterasi berikutnya.
3. **Database role & RLS:** Sesuai batasan tahap P0, pembatasan RLS dan least-privilege DB role belum diaktifkan pada tahap ini.

---

## 7. Perintah Verifikasi Manual (Reproducible)

Jika ingin mengulang verifikasi penuh menggunakan Git Bash / PowerShell terhadap database terisolasi:

```bash
# 1. Buat database pengujian terisolasi dari database utama
docker exec carisehat-db psql -U hospital_admin -d postgres -c "DROP DATABASE IF EXISTS carisehat_p0_test;"
docker exec carisehat-db psql -U hospital_admin -d postgres -c "CREATE DATABASE carisehat_p0_test;"
docker exec carisehat-db pg_dump -U hospital_admin carisehat | docker exec -i carisehat-db psql -U hospital_admin -d carisehat_p0_test -q

# 2. Salin & jalankan suite pengujian P0 di dalam container API
docker cp tests/test_p0_transaction_integrity.py carisehat-api:/tmp/test_p0_transaction_integrity.py
docker exec carisehat-api python -c "import os, subprocess; url = os.environ['DATABASE_URL'].rsplit('/', 1)[0] + '/carisehat_p0_test'; env = dict(os.environ, P0_LIVE_PG_URL=url, P0_API_BASE_URL='http://127.0.0.1:8000', PYTHONPATH='/code'); raise SystemExit(subprocess.call(['python', '-m', 'unittest', 'discover', '-s', '/tmp', '-p', 'test_p0_transaction_integrity.py', '-v'], env=env))"

# 3. Hapus database pengujian terisolasi & cek health
docker exec carisehat-db psql -U hospital_admin -d postgres -c "DROP DATABASE IF EXISTS carisehat_p0_test;"
curl -s http://localhost:8000/api/health
```
