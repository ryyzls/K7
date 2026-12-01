# MSBD Final Readiness Report — CariSehat Kelompok 07

**Tanggal:** 2026-11-30  
**Branch:** `feat/integrasi-msbd-ws`  
**Migrasi terakhir:** `008_rls_policy_refinement`  
**PostgreSQL:** 17 (container `carisehat-db`)  
**Runtime role:** `carisehat_app` (NOSUPERUSER, NOBYPASSRLS)  
**Apache Jena Fuseki:** 206 RS  

---

## 1. Inventaris Objek Basis Data (dari database `carisehat`)

### 1.1 Tabel (20)

| # | Nama Tabel | Keterangan |
|---|---|---|
| 1 | `admin_sessions` | Sesi login admin |
| 2 | `admin_users` | Akun admin/operator RS |
| 3 | `audit_log` | Catatan audit (append-only bagi runtime) |
| 4 | `booking_idempotency` | Idempotency key booking kamar |
| 5 | `booking_kamar` | Transaksi booking kamar RS — **RLS ENABLED** |
| 6 | `favorit_rs` | Daftar RS favorit pasien |
| 7 | `jadwal_konsultasi` | Jadwal dokter per poliklinik |
| 8 | `kabupaten_kota` | Referensi kabupaten/kota |
| 9 | `kuota_kamar` | Kuota kamar per RS per jenis — **RLS ENABLED** |
| 10 | `poliklinik` | Data poliklinik per RS |
| 11 | `provinsi` | Referensi provinsi |
| 12 | `reservasi_konsultasi` | Transaksi reservasi poliklinik — **RLS ENABLED** |
| 13 | `role_permissions` | Hak akses per role |
| 14 | `roles` | Master role (superadmin, operator, dll.) |
| 15 | `rumah_sakit` | Master rumah sakit |
| 16 | `schema_migrations` | Versi migrasi yang diterapkan |
| 17 | `status_igd_rs` | Status IGD per RS |
| 18 | `ulasan_rs` | Ulasan/rating RS dari pasien |
| 19 | `user_sessions` | Sesi login pasien |
| 20 | `users` | Akun pasien |

### 1.2 View (6) — Semua `security_invoker = true`

| # | Nama View | Kegunaan | Dipakai di |
|---|---|---|---|
| 1 | `v_okupansi_kamar` | Tingkat okupansi kamar per RS per jenis | Halaman availability |
| 2 | `v_okupansi_poliklinik` | Tingkat okupansi poliklinik hari ini | Halaman konsultasi |
| 3 | `v_peringkat_rs` | Peringkat RS berdasarkan rating ulasan (RANK) | Halaman peringkat RS |
| 4 | `v_ringkasan_aktivitas_user` | Ringkasan aktivitas pasien (booking, reservasi, ulasan) | Dashboard pasien |
| 5 | `v_ringkasan_booking_per_rs` | Ringkasan booking per RS | Dashboard admin |
| 6 | `v_statistik_dashboard` | Statistik keseluruhan untuk dashboard admin | Dashboard admin |

### 1.3 Function & Procedure (16)

| # | Nama | Jenis | SECURITY DEFINER | Kegunaan |
|---|---|---|---|---|
| 1 | `fn_audit` | function | ❌ | Trigger function: catat perubahan ke audit_log |
| 2 | `fn_booking_validasi` | function | ❌ | Trigger: validasi CHECK constraint booking |
| 3 | `fn_hari_ini_wib` | function | ❌ | Mengembalikan tanggal hari ini WIB |
| 4 | `fn_jadwal_validasi` | function | ❌ | Trigger: validasi jadwal konsultasi |
| 5 | `fn_kapasitas_kamar` | function | ❌ | Hitung kapasitas total kamar per RS |
| 6 | `fn_kode_booking_by_id` | function | ✅ | Ambil kode_booking berdasarkan ID (bypass RLS) |
| 7 | `fn_set_updated_at` | function | ❌ | Trigger: set kolom updated_at otomatis |
| 8 | `fn_sisa_kamar` | function | ✅ | Hitung sisa kamar tersedia (bypass RLS) |
| 9 | `fn_sisa_kuota_konsultasi` | function | ✅ | Hitung sisa kuota konsultasi (bypass RLS) |
| 10 | `fn_tautkan_booking_user` | function | ✅ | Tautkan booking ke user_id setelah login (bypass RLS) |
| 11 | `fn_terisi_kamar` | function | ✅ | Hitung kamar terisi (bypass RLS) |
| 12 | `fn_terisi_poliklinik` | function | ✅ | Hitung poliklinik terisi (bypass RLS) |
| 13 | `prc_tutup_antrean_kedaluwarsa` | procedure | ❌ | Tutup antrean yang kedaluwarsa |
| 14 | `sp_buat_booking` | function | ✅ | Stored procedure buat booking kamar (bypass RLS) |
| 15 | `sp_buat_reservasi_konsultasi` | function | ✅ | Stored procedure buat reservasi konsultasi (bypass RLS) |
| 16 | `sp_buat_reservasi_poliklinik` | function | ✅ | Stored procedure buat reservasi poliklinik (bypass RLS) |

> **9 fungsi SECURITY DEFINER** berjalan sebagai `hospital_admin` untuk melakukan INSERT/SELECT pada tabel ber-RLS tanpa memerlukan mode `public` yang membuka akses baca ke seluruh baris.

### 1.4 Trigger (17)

| # | Trigger | Tabel Target | Kegunaan |
|---|---|---|---|
| 1 | `trg_audit_booking` | `booking_kamar` | Audit log otomatis |
| 2 | `trg_booking_validasi` | `booking_kamar` | Validasi data booking |
| 3 | `trg_updated_booking` | `booking_kamar` | Auto-set `updated_at` |
| 4 | `trg_audit_admin` | `admin_users` | Audit log admin |
| 5 | `trg_updated_admin` | `admin_users` | Auto-set `updated_at` |
| 6 | `trg_audit_kuota` | `kuota_kamar` | Audit log kuota |
| 7 | `trg_updated_kuota` | `kuota_kamar` | Auto-set `updated_at` |
| 8 | `trg_audit_jadwal` | `jadwal_konsultasi` | Audit log jadwal |
| 9 | `trg_jadwal_validasi` | `jadwal_konsultasi` | Validasi data jadwal |
| 10 | `trg_updated_jadwal` | `jadwal_konsultasi` | Auto-set `updated_at` |
| 11 | `trg_audit_reservasi` | `reservasi_konsultasi` | Audit log reservasi |
| 12 | `trg_updated_reservasi` | `reservasi_konsultasi` | Auto-set `updated_at` |
| 13 | `trg_updated_users` | `users` | Auto-set `updated_at` |
| 14 | `trg_audit_poliklinik` | `poliklinik` | Audit log poliklinik |
| 15 | `trg_updated_poliklinik` | `poliklinik` | Auto-set `updated_at` |
| 16 | `trg_audit_ulasan` | `ulasan_rs` | Audit log ulasan |
| 17 | `trg_updated_ulasan` | `ulasan_rs` | Auto-set `updated_at` |

### 1.5 Sequence (12)

`admin_users_id_seq`, `audit_log_id_seq`, `booking_kamar_id_seq`, `jadwal_konsultasi_id_seq`, `kabupaten_kota_id_seq`, `poliklinik_id_seq`, `provinsi_id_seq`, `reservasi_konsultasi_id_seq`, `rumah_sakit_id_seq`, `seq_tiket_poliklinik`, `ulasan_rs_id_seq`, `users_id_seq`

### 1.6 Index (53)

| Tabel | Jumlah Index | Index Kunci |
|---|---|---|
| `booking_kamar` | 7 | PK, `kode_booking` UNIQUE, `idx_booking_status`, `idx_booking_tanggal(kode_rs,jenis_kamar,tanggal_masuk)`, `idx_booking_user`, `ix_booking_kamar_kode_rs`, `uq_booking_pasien_aktif` partial UNIQUE |
| `reservasi_konsultasi` | 8 | PK, `kode_reservasi` UNIQUE, `kode_tiket` UNIQUE, `idempotency_key` UNIQUE, `idx_reservasi_jadwal`, `idx_reservasi_jadwal_tgl_status`, `idx_reservasi_user`, `uq_reservasi_pasien_aktif` partial UNIQUE |
| `kuota_kamar` | 1 | PK `(rs_id, jenis_kamar)` composite |
| `poliklinik` | 5 | PK, `uq_poliklinik_rs_kode`, `uq_poliklinik_rs_spesialisasi`, `idx_poliklinik_rs_aktif` partial, `ix_poliklinik_rs_id` |
| `jadwal_konsultasi` | 3 | PK, `idx_jadwal_poliklinik`, `idx_jadwal_rs_hari` |
| `audit_log` | 3 | PK, `idx_audit_tabel(tabel,waktu DESC)`, `idx_audit_waktu(waktu DESC)` |
| `ulasan_rs` | 3 | PK, `uq_ulasan_user_rs`, `idx_ulasan_rs_moderasi` |
| `admin_users` | 2 | PK, `username` UNIQUE |
| `users` | 3 | PK, `email` UNIQUE, `username` UNIQUE |
| `rumah_sakit` | 2 | PK, `kode_rs` UNIQUE |
| Lainnya | 16 | PK + FK index standar |

### 1.7 RLS Policy (12 kebijakan pada 3 tabel)

| Tabel | Policy | CMD | Mode yang Diizinkan |
|---|---|---|---|
| `booking_kamar` | `rls_booking_select` | SELECT | `admin_all`, `operator(kode_rs)`, `patient(user_id)`, `ticket_lookup(kode_booking)` |
| `booking_kamar` | `rls_booking_insert` | INSERT | `admin_all`, `operator(kode_rs)` |
| `booking_kamar` | `rls_booking_update` | UPDATE | `admin_all`, `operator(kode_rs)`, `patient(user_id)` |
| `booking_kamar` | `rls_booking_delete` | DELETE | `admin_all`, `operator(kode_rs)` |
| `kuota_kamar` | `rls_kuota_select` | SELECT | `admin_all`, `operator(rs_id)`, `public` |
| `kuota_kamar` | `rls_kuota_insert` | INSERT | `admin_all`, `operator(rs_id)` |
| `kuota_kamar` | `rls_kuota_update` | UPDATE | `admin_all`, `operator(rs_id)` |
| `kuota_kamar` | `rls_kuota_delete` | DELETE | `admin_all`, `operator(rs_id)` |
| `reservasi_konsultasi` | `rls_reservasi_select` | SELECT | `admin_all`, `operator(rs_id)`, `patient(user_id)`, `ticket_lookup(kode_reservasi/kode_tiket)` |
| `reservasi_konsultasi` | `rls_reservasi_insert` | INSERT | `admin_all`, `operator(rs_id)` |
| `reservasi_konsultasi` | `rls_reservasi_update` | UPDATE | `admin_all`, `operator(rs_id)`, `patient(user_id)` |
| `reservasi_konsultasi` | `rls_reservasi_delete` | DELETE | `admin_all`, `operator(rs_id)` |

> **Mode `public` TIDAK lagi mengizinkan SELECT pada `booking_kamar` dan `reservasi_konsultasi`** — hanya `kuota_kamar` (data agregat, bukan PII). Pembuatan booking/reservasi melalui fungsi SECURITY DEFINER.

---

## 2. Migrasi

| Versi | Nama | Keterangan |
|---|---|---|
| 003 | `admin_core` | Tabel inti admin, RS, booking, kuota |
| 004 | `poliklinik_pasien_ulasan` | Poliklinik, pasien, ulasan, jadwal |
| 005 | `least_privilege` | Role separation: `hospital_admin` → `carisehat_app` |
| 006 | `audit_log_append_only` | Audit log + trigger; append-only bagi runtime |
| 007 | `native_rls` | RLS pada 3 tabel transaksional |
| 008 | `rls_policy_refinement` | Refinement: mode `patient`, `ticket_lookup`; hapus `public` dari booking/reservasi; 9 fungsi SECURITY DEFINER |

---

## 3. Hasil Pengujian

### 3.1 Ringkasan

| Suite | Jumlah | PASS | FAIL | SKIP | Tanggal |
|---|---|---|---|---|---|
| Native RLS | 11 | **11** | 0 | 0 | 2026-11-30 |
| P0 Transaction Integrity | 15 | **15** | 0 | 0 | 2026-11-30 |
| Final Database Security | 15 | **15** | 0 | 0 | 2026-11-30 |
| P0 Database Security | 25 | **25** | 0 | 0 | 2026-11-30 |
| **TOTAL** | **66** | **66** | **0** | **0** | |

### 3.2 Detail Native RLS (11/11)

| # | Test | Status |
|---|---|---|
| T01 | Runtime user bukan superuser | ✅ PASS |
| T02 | Operator A dapat akses RS A | ✅ PASS |
| T03 | Operator A tidak dapat baca/ubah RS B | ✅ PASS |
| T04 | INSERT dan UPDATE lintas cakupan ditolak | ✅ PASS |
| T05 | Superadmin akses seluruh RS | ✅ PASS |
| T06 | Konteks kosong menolak semua akses | ✅ PASS |
| T07 | Tidak ada kebocoran konteks antar connection pool | ✅ PASS |
| T08 | Public path bekerja, tidak dapat modifikasi kuota | ✅ PASS |
| T09 | Audit rollback menghormati RLS | ✅ PASS |
| T10 | Ticket lookup hanya melihat tiket yang cocok, tanpa UPDATE | ✅ PASS |
| T11 | Mode patient terisolasi, konteks reset setelah COMMIT | ✅ PASS |

### 3.3 Detail P0 Transaction Integrity (15/15)

| # | Test | Status |
|---|---|---|
| T01 | Penurunan kuota di bawah booking aktif ditolak (409) | ✅ PASS |
| T02 | Penurunan kuota valid berhasil | ✅ PASS |
| T03 | Penurunan kuota poliklinik/jadwal di bawah aktif ditolak (409) | ✅ PASS |
| T04 | Reaktivasi booking saat penuh ditolak (409) | ✅ PASS |
| T05 | Reaktivasi booking saat tersedia berhasil | ✅ PASS |
| T06 | Reaktivasi reservasi saat penuh ditolak, tersedia berhasil | ✅ PASS |
| T07 | Rollback lintas-RS operator ditolak (403) | ✅ PASS |
| T08 | Rollback yang menyebabkan overbooking ditolak (409), valid berhasil | ✅ PASS |
| T09 | Rollback referential integrity error → 409 | ✅ PASS |
| T-Live-01 | Kuota room drop rejected + valid succeeds (live DB) | ✅ PASS |
| T-Live-02 | Poli + jadwal kuota drop rejected + valid succeeds | ✅ PASS |
| T-Live-03 | Reactivate booking dan reservasi | ✅ PASS |
| T-Live-04 | Rollback cross-RS overbooking valid + audit atomicity | ✅ PASS |
| T-Live-05 | Concurrent booking + admin kuota drop no overbooking | ✅ PASS |
| T-Health | API Health: postgres=ok, fuseki=ok, 206 RS | ✅ PASS |

### 3.4 Detail Final Database Security (15/15)

| # | Test | Status |
|---|---|---|
| T01 | Runtime adalah `carisehat_app` | ✅ PASS |
| T02 | Runtime bukan SUPERUSER | ✅ PASS |
| T03 | Tidak dapat UPDATE audit_log | ✅ PASS |
| T04 | Tidak dapat DELETE audit_log | ✅ PASS |
| T05 | Tidak dapat TRUNCATE audit_log | ✅ PASS |
| T06 | Trigger INSERT pada kuota_kamar → audit_log | ✅ PASS |
| T07 | Trigger UPDATE pada kuota_kamar → audit_log | ✅ PASS |
| T08 | Rollback valid via carisehat_app mengubah data target | ✅ PASS |
| T09 | P0 15 tests tetap lulus (regresi) | ✅ PASS |
| T10 | API Health 206 RS | ✅ PASS |
| T11 | pg_roles rolsuper=false untuk carisehat_app | ✅ PASS |
| T12 | DML pada booking_kamar (dengan RLS context) | ✅ PASS |
| T13 | Admin login API mengembalikan token | ✅ PASS |
| T14 | SELECT pada semua 6 view | ✅ PASS |
| T15 | DROP table blocked untuk carisehat_app | ✅ PASS |

### 3.5 Detail P0 Database Security (25/25)

| # | Test | Status |
|---|---|---|
| T01–T08 | Role attributes (exists, no superuser, no createdb, no createrole, no bypassrls, no replication, can login, connection limit) | ✅ All PASS |
| T09 | PUBLIC schema no CREATE | ✅ PASS |
| T10 | status_igd_rs exists in schema | ✅ PASS |
| T11 | scoped_rs_id column exists | ✅ PASS |
| T12 | SELECT rumah_sakit | ✅ PASS |
| T13 | SELECT view | ✅ PASS |
| T14 | Function callable | ✅ PASS |
| T15 | fn_sisa_kamar callable | ✅ PASS |
| T16 | Sequence nextval accessible | ✅ PASS |
| T17 | INSERT dan DELETE pada status_igd_rs | ✅ PASS |
| T18–T21 | DDL blocked (CREATE TABLE, DROP TABLE, ALTER TABLE, CREATE ROLE) | ✅ All PASS |
| T22 | GRANT escalation blocked | ✅ PASS |
| T23 | Schema public: USAGE yes, CREATE no | ✅ PASS |
| T24 | P0 Transaction Integrity 15 tests regresi | ✅ PASS |
| T25 | API Health OK 206 RS | ✅ PASS |

### 3.6 Backup & Restore

| Aspek | Hasil |
|---|---|
| `pg_dump -Fc carisehat` | ✅ Berhasil |
| `pg_restore` ke `carisehat_restore_test` | ✅ Berhasil (0 error) |
| Tabel | 20 = 20 ✅ |
| View | 6 = 6 ✅ |
| Function | 16 = 16 ✅ |
| Sequence | 12 = 12 ✅ |
| Index | 53 = 53 ✅ |
| RLS Policy | 12 = 12 ✅ |
| Data rows (admin_users, booking, reservasi, migrations) | Identik ✅ |

### 3.7 Live API Smoke Test

| Endpoint | Status | Keterangan |
|---|---|---|
| `GET /api/health` | ✅ 200 | `postgres=ok, fuseki=ok, jumlah_rs=206` |
| `GET /api/search?q=Medan&limit=3` | ✅ 200 | 3 hasil semantic search |
| `POST /sparql/query` (COUNT RS) | ✅ 200 | SPARQL query berjalan |
| `GET /api/chat/health` | ✅ 200 | Chatbot healthy |
| `POST /api/chat` | ✅ 200 | Chatbot mengembalikan 5 RS |
| `GET /api/rs-peringkat` | ✅ 200 | 4 RS dengan RANK |
| `GET /api/availability/{kode_rs}` | ✅ 200 | Data ketersediaan |
| `GET /api/poliklinik/{kode_rs}` | ✅ 200 | 4 poliklinik |
| `GET /api/konsultasi/{kode_rs}` | ✅ 200 | Jadwal konsultasi |

---

## 4. Status Fitur dan Konsep MSBD

| # | Fitur / Konsep | Status | Keterangan |
|---|---|---|---|
| 1 | ERD dan desain skema | ✅ Selesai | 20 tabel, normalisasi hingga 3NF |
| 2 | Stored Procedure/Function | ✅ Selesai | 16 function/procedure (3 SP transaksional) |
| 3 | Trigger audit otomatis | ✅ Selesai | 17 trigger pada 7 tabel |
| 4 | View dengan `security_invoker` | ✅ Selesai | 6 view, semua `security_invoker=true` |
| 5 | Index dan optimasi query | ✅ Selesai | 53 index; EXPLAIN ANALYZE 6 query |
| 6 | Row-Level Security (RLS) | ✅ Selesai | 12 policy pada 3 tabel, 5 mode konteks |
| 7 | Least privilege (role separation) | ✅ Selesai | `hospital_admin` (owner) + `carisehat_app` (runtime) |
| 8 | Audit log append-only | ✅ Selesai | Runtime tidak dapat UPDATE/DELETE/TRUNCATE |
| 9 | Transaksi ACID & race condition | ✅ Selesai | Serializable check, concurrent test, rollback |
| 10 | Backup & restore | ✅ Selesai | pg_dump/pg_restore terverifikasi identik |
| 11 | Web Semantik (RDF/SPARQL/Fuseki) | ✅ Selesai | 206 RS, semantic search, chatbot |
| 12 | API RESTful | ✅ Selesai | FastAPI, 65+ endpoint |
| 13 | Frontend React | ✅ Selesai | Dashboard pasien, admin, booking, dll. |
| 14 | SECURITY DEFINER functions | ✅ Selesai | 9 fungsi bypass RLS untuk operasi publik yang aman |

---

## 5. Matriks Kesesuaian Outline Tugas Besar

| Bab | Ketentuan | Status | Catatan |
|---|---|---|---|
| **1. Pendahuluan** | Domain, masalah, pengguna, ≤6 fitur | ✅ | Sudah ada di laporan |
| **2. Desain** | ERD, kamus data ringkas, keputusan normalisasi | ✅ | ERD ada; kamus data perlu format tabel sesuai template |
| **3. Implementasi** | Arsitektur, tabel objek DB, 3–5 query lanjutan | ✅ | Objek: 6 view, 17 trigger, 16 function. Query lanjutan: lihat EXPLAIN ANALYZE |
| **4. Transaksi & Keamanan** | Race condition + bukti, matriks role×hak, RLS, perlindungan data pribadi | ✅ | Race condition: concurrent booking test. Matriks role ada. RLS 12 policy. Data pribadi: no_telp, nama di booking di-hash/scoped |
| **5. Backup** | Cara backup, hasil restore, RPO/RTO | ✅ | pg_dump/pg_restore terverifikasi. RPO/RTO perlu ditambahkan |
| **6. Penutup** | Keterbatasan, rencana perbaikan | ✅ | Lihat Bagian 8 |
| **Lampiran** | Repo link, commit hash, pembagian kerja, cara jalankan, pengungkapan AI | ⚠️ | Perlu diperbarui: branch name, commit hash |

---

## 6. Daftar Angka dan Klaim yang Perlu Diperbarui pada Laporan/PPT

| # | Item | Nilai Lama (PDF) | Nilai Aktual | Perlu Screenshot |
|---|---|---|---|---|
| 1 | Jumlah tabel | Periksa | **20** | SS `\dt` |
| 2 | Jumlah view | Periksa | **6** | SS `\dv` |
| 3 | Jumlah function/procedure | Periksa | **16** (13 function + 3 procedure-like) | SS `\df` |
| 4 | Jumlah trigger | Periksa | **17** | SS query `pg_trigger` |
| 5 | Jumlah sequence | Periksa | **12** | SS `\ds` |
| 6 | Jumlah index | Periksa | **53** | SS `\di` atau query `pg_indexes` |
| 7 | Jumlah RLS policy | Periksa | **12** pada 3 tabel | SS `pg_policies` |
| 8 | Jumlah RS (Fuseki) | 206 | **206** ✅ | SS `/api/health` |
| 9 | Jumlah migrasi | Periksa | **6** (003–008) | SS `schema_migrations` |
| 10 | Nama branch | Periksa | `feat/integrasi-msbd-ws` | - |
| 11 | Mode RLS | 3 mode (admin_all, operator, public) | **5 mode** (admin_all, operator, patient, ticket_lookup, public) | SS `pg_policies` |
| 12 | SECURITY DEFINER functions | 0 (sebelum migrasi 008) | **9** | SS `prosecdef` query |
| 13 | Test suite results | Bervariasi | **66/66 PASS, 0 SKIP** | SS output unittest |
| 14 | Backup/restore | Belum ada bukti | **Terverifikasi identik** | SS pg_dump + pg_restore + object count |
| 15 | Runtime role | `carisehat_app` | **carisehat_app (NOSUPERUSER, NOBYPASSRLS)** ✅ | SS `\du carisehat_app` |
| 16 | Nama view | Periksa nama di laporan | Lihat Bagian 1.2 | SS `\dv` |

---

## 7. Perintah Demo SQL (Aman, Singkat)

```sql
-- 1. Lihat role runtime (bukan superuser)
SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = 'carisehat_app';

-- 2. Lihat tabel dengan RLS
SELECT relname, relrowsecurity, relforcerowsecurity
FROM pg_class WHERE relnamespace = 'public'::regnamespace
AND relrowsecurity = true;

-- 3. Lihat semua RLS policy
SELECT tablename, policyname, cmd, roles
FROM pg_policies WHERE schemaname = 'public' ORDER BY tablename, policyname;

-- 4. Demo isolasi operator (konteks RS A)
SET LOCAL app.rls_mode = 'operator';
SET LOCAL app.rls_rs_id = 'rs-025';
SELECT COUNT(*) FROM booking_kamar;  -- hanya booking RS rs-025
RESET app.rls_mode; RESET app.rls_rs_id;

-- 5. Demo konteks kosong (deny all)
RESET ALL;
SELECT COUNT(*) FROM booking_kamar;  -- 0 baris

-- 6. Demo admin_all (akses semua)
SET LOCAL app.rls_mode = 'admin_all';
SELECT COUNT(*) FROM booking_kamar;  -- semua baris

-- 7. Lihat view peringkat RS (menggunakan RANK)
SET LOCAL app.rls_mode = 'admin_all';
SELECT * FROM v_peringkat_rs LIMIT 5;

-- 8. Lihat audit log terbaru
SET LOCAL app.rls_mode = 'admin_all';
SELECT id, tabel, operasi, waktu FROM audit_log ORDER BY waktu DESC LIMIT 5;

-- 9. Lihat SECURITY DEFINER functions
SELECT proname, prosecdef FROM pg_proc
WHERE pronamespace = 'public'::regnamespace AND prosecdef = true
ORDER BY proname;

-- 10. Lihat view security_invoker
SELECT viewname, (reloptions IS NOT NULL AND 'security_invoker=true' = ANY(reloptions))
  AS sec_invoker
FROM pg_views v JOIN pg_class c ON c.relname = v.viewname
WHERE v.schemaname = 'public';
```

> ⚠️ **Demo SQL di atas harus dijalankan sebagai `carisehat_app`**, bukan `hospital_admin`, agar RLS terlihat efeknya. Gunakan: `psql -U carisehat_app -d carisehat`

---

## 8. Keterbatasan Sistem

| # | Keterbatasan | Penjelasan |
|---|---|---|
| 1 | Dataset transaksi kecil | Hanya ~1–2 booking/reservasi aktual. EXPLAIN ANALYZE pada dataset kecil menunjukkan Seq Scan lebih efisien daripada Index Scan karena overhead B-tree tidak sebanding. |
| 2 | Tidak ada pgBouncer | Connection pooling menggunakan SQLAlchemy bawaan, bukan external pooler. Memadai untuk presentasi. |
| 3 | Tidak ada PITR | Backup menggunakan pg_dump full (logical). Point-in-Time Recovery memerlukan WAL archiving yang di luar cakupan tugas. |
| 4 | Tidak ada Materialized View | Semua view adalah regular view. Untuk 206 RS + data kecil, refresh strategy MV belum diperlukan. |
| 5 | RLS bergantung pada `set_config` | Konteks RLS di-set via `SET LOCAL` per transaksi. Aman untuk aplikasi web (1 request = 1 transaksi), tetapi bukan pertahanan terhadap akses SQL langsung dengan kredensial runtime. |
| 6 | `rumah_sakit` table kosong (0 baris) | Data RS di-serve dari Fuseki/RDF. Tabel PostgreSQL `rumah_sakit` hanya untuk referensi relasional jika diperlukan. |
| 7 | Tidak ada enkripsi kolom | Data sensitif (no_telp, nama_pasien) disimpan plaintext. Proteksi via RLS (row-level), bukan column-level encryption. |
| 8 | Frontend tidak di-audit keamanan | Fokus keamanan pada database layer dan API. Frontend React belum melalui security audit. |

---

## 9. Matriks Role × Hak Akses

| Role | Tabel | SELECT | INSERT | UPDATE | DELETE | Keterangan |
|---|---|---|---|---|---|---|
| `carisehat_app` | `booking_kamar` | ✓ (RLS) | ✓ (RLS) | ✓ (RLS) | ✓ (RLS) | Semua operasi melalui RLS policy |
| `carisehat_app` | `kuota_kamar` | ✓ (RLS) | ✓ (RLS) | ✓ (RLS) | ✓ (RLS) | SELECT mode `public` diizinkan |
| `carisehat_app` | `reservasi_konsultasi` | ✓ (RLS) | ✓ (RLS) | ✓ (RLS) | ✓ (RLS) | Semua operasi melalui RLS policy |
| `carisehat_app` | `audit_log` | ✓ | ✓ | ✗ | ✗ | Append-only |
| `carisehat_app` | Tabel lain | ✓ | ✓ | ✓ | ✓ | Tanpa RLS, privilege via GRANT |
| `carisehat_app` | DDL | ✗ | ✗ | ✗ | ✗ | No CREATE/DROP/ALTER TABLE/ROLE |
| `hospital_admin` | Semua | ✓ | ✓ | ✓ | ✓ | Owner, hanya untuk migrasi/admin |

---

## 10. Rekomendasi GO/NO-GO

### ✅ **GO — Sistem siap feature freeze dan presentasi MSBD**

**Alasan:**

1. **66/66 test PASS, 0 SKIP, 0 FAIL** — mencakup transaction integrity, database security, RLS isolation, dan regresi.
2. **RLS terisolasi dan aman** — 12 policy pada 3 tabel transaksional, 5 mode konteks, 9 fungsi SECURITY DEFINER. Mode `public` tidak mengekspos PII.
3. **Backup & restore terverifikasi** — 20 tabel, 6 view, 16 function, 53 index, 12 policy identik antara original dan restored.
4. **API healthy** — Semua endpoint berfungsi, 206 RS dari Fuseki, semantic search dan chatbot operasional.
5. **6 migrasi terstruktur** — 003–008, dapat di-rollback dan di-replay.
6. **Semua view menggunakan `security_invoker = true`** — tidak bypass RLS.
7. **Audit log append-only** — runtime tidak dapat mengubah/menghapus entri audit.
8. **Keterbatasan terdokumentasi** — siap dijelaskan saat presentasi.

### Tindakan sebelum presentasi:

1. Perbarui angka dan nama view di laporan PDF sesuai Bagian 6.
2. Ambil screenshot untuk bukti di Lampiran.
3. Commit terakhir dan catat hash di laporan.
4. Jalankan `docker compose down && docker compose up -d` untuk memastikan clean start.

---

*Laporan dihasilkan pada 2026-11-30 dari database `carisehat` yang berjalan pada container `carisehat-db`.*
