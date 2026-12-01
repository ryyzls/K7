# P0 Database Security & Least Privilege — Laporan Implementasi

**Proyek:** CariSehat — Aplikasi Pencarian Rumah Sakit Sumatera Utara  
**Branch:** `feat/integrasi-msbd-ws`  
**Tanggal:** 2026-11-29  
**Dikerjakan oleh:** Backend Engineer / PostgreSQL DBA  
**Prasyarat:** P0 Transaction Integrity & Audit Rollback selesai (15/15 PASS)

---

## Ringkasan Eksekutif

Implementasi ini memisahkan kredensial administratif (`hospital_admin`) dari kredensial runtime aplikasi (`carisehat_app`) menggunakan prinsip **least privilege**. DDL yang sebelumnya dijalankan secara dinamis di dalam kode Python dipindahkan ke migrasi SQL resmi (005). Seluruh 25 pengujian keamanan lulus tanpa regresi pada 15 pengujian integritas transaksi P0 sebelumnya.

---

## 1. Inventaris Role — Sebelum dan Sesudah

### 1.1 Kondisi Role Sebelum Implementasi

| Role | SUPER | CREATEDB | CREATEROLE | BYPASSRLS | REPLICATION | LOGIN | Catatan |
|---|:---:|:---:|:---:|:---:|:---:|:---:|---|
| `hospital_admin` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | Akun bootstrap, digunakan sekaligus sebagai runtime |
| `carisehat_viewer` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | NOLOGIN; hanya SELECT pada 6 view |
| `phase1e_test_runtime` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | NOINHERIT, NOLOGIN; tidak aktif digunakan |

**Masalah utama:** `hospital_admin` adalah SUPERUSER yang sekaligus digunakan sebagai role koneksi runtime aplikasi. Aplikasi web dapat beroperasi dengan hak SUPERUSER tanpa pembatasan, sehingga celah XSS atau SQL injection berpotensi menyebabkan kerusakan total pada database.

### 1.2 Kondisi Role Sesudah Implementasi (Migrasi 005)

| Role | SUPER | CREATEDB | CREATEROLE | BYPASSRLS | REPLICATION | LOGIN | CONN LIMIT | Keterangan |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|---|
| `hospital_admin` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `-1` | Tetap sebagai akun bootstrap/migrasi/backup |
| `carisehat_app` | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | `50` | **Role runtime baru** — digunakan oleh FastAPI |
| `carisehat_viewer` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | `-1` | Tidak berubah; untuk keperluan pelaporan |
| `phase1e_test_runtime` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | `-1` | Dibiarkan; belum digunakan aktif |

---

## 2. Matriks Privilege

### 2.1 Tabel Base (19 tabel)

| Tabel | `hospital_admin` | `carisehat_app` | `carisehat_viewer` |
|---|:---:|:---:|:---:|
| `rumah_sakit` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `admin_users` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `admin_sessions` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `users` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `user_sessions` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `booking_kamar` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `booking_idempotency` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `kuota_kamar` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `poliklinik` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `jadwal_konsultasi` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `reservasi_konsultasi` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `ulasan_rs` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `favorit_rs` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `roles` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `role_permissions` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `audit_log` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `status_igd_rs` | ALL | SELECT, INSERT, UPDATE, DELETE | ❌ |
| `kabupaten_kota` | ALL | **SELECT** | ❌ |
| `provinsi` | ALL | **SELECT** | ❌ |
| `schema_migrations` | ALL | **SELECT** | ❌ |

> [!NOTE]
> `kabupaten_kota` dan `provinsi` adalah data wilayah statis yang tidak dimodifikasi oleh runtime.
> `schema_migrations` hanya dibaca oleh runtime untuk pemeriksaan versi; penulisan dilakukan oleh `hospital_admin`.

### 2.2 View (6 view)

| View | `carisehat_app` | `carisehat_viewer` |
|---|:---:|:---:|
| `v_okupansi_kamar` | SELECT | SELECT |
| `v_okupansi_poliklinik` | SELECT | SELECT |
| `v_peringkat_rs` | SELECT | SELECT |
| `v_ringkasan_aktivitas_user` | SELECT | SELECT |
| `v_ringkasan_booking_per_rs` | SELECT | SELECT |
| `v_statistik_dashboard` | SELECT | SELECT |

### 2.3 Sequence (12 sequence)

| Sequence | `carisehat_app` |
|---|:---:|
| `admin_users_id_seq` | USAGE, SELECT |
| `audit_log_id_seq` | USAGE, SELECT |
| `booking_kamar_id_seq` | USAGE, SELECT |
| `jadwal_konsultasi_id_seq` | USAGE, SELECT |
| `kabupaten_kota_id_seq` | USAGE, SELECT |
| `poliklinik_id_seq` | USAGE, SELECT |
| `provinsi_id_seq` | USAGE, SELECT |
| `reservasi_konsultasi_id_seq` | USAGE, SELECT |
| `rumah_sakit_id_seq` | USAGE, SELECT |
| `seq_tiket_poliklinik` | USAGE, SELECT |
| `ulasan_rs_id_seq` | USAGE, SELECT |
| `users_id_seq` | USAGE, SELECT |

### 2.4 Function & Procedure (13 objek)

| Objek | Jenis | Signature | `carisehat_app` |
|---|---|---|:---:|
| `fn_audit` | FUNCTION | `()` | EXECUTE |
| `fn_booking_validasi` | FUNCTION | `()` | EXECUTE |
| `fn_hari_ini_wib` | FUNCTION | `()` | EXECUTE |
| `fn_jadwal_validasi` | FUNCTION | `()` | EXECUTE |
| `fn_kapasitas_kamar` | FUNCTION | `(text, text)` | EXECUTE |
| `fn_set_updated_at` | FUNCTION | `()` | EXECUTE |
| `fn_sisa_kamar` | FUNCTION | `(text, text, date, date, integer)` | EXECUTE |
| `fn_sisa_kuota_konsultasi` | FUNCTION | `(integer, date)` | EXECUTE |
| `fn_terisi_kamar` | FUNCTION | `(text, text, date, date, integer)` | EXECUTE |
| `sp_buat_booking` | FUNCTION | `(text, text, text, text, date, date, text, text)` | EXECUTE |
| `sp_buat_reservasi_konsultasi` | FUNCTION | `(text, integer, text, text, date, text, text)` | EXECUTE |
| `sp_buat_reservasi_poliklinik` | FUNCTION | `(text, integer, integer, text, text, date, text, text)` | EXECUTE |
| `prc_tutup_antrean_kedaluwarsa` | PROCEDURE | `(date)` | EXECUTE |

### 2.5 Schema Public ACL

| Privilege | PUBLIC | `carisehat_app` | `hospital_admin` |
|---|:---:|:---:|:---:|
| USAGE | ❌ (dicabut) | ✅ | ✅ |
| CREATE | ❌ (dicabut) | ❌ | ✅ |

**ACL aktual setelah migrasi 005:**
```
{pg_database_owner=UC/pg_database_owner, carisehat_app=U/pg_database_owner}
```
PUBLIC tidak memiliki entry — tidak ada USAGE maupun CREATE untuk role anonim.

### 2.6 DDL Capability Summary

| Operasi | `hospital_admin` | `carisehat_app` |
|---|:---:|:---:|
| CREATE TABLE | ✅ | ❌ |
| DROP TABLE | ✅ | ❌ |
| ALTER TABLE | ✅ | ❌ |
| CREATE ROLE | ✅ | ❌ |
| GRANT privilege eskalasi | ✅ | ❌ |
| CREATE SCHEMA | ✅ | ❌ |
| SELECT / INSERT / UPDATE / DELETE | ✅ | ✅ |
| EXECUTE function/procedure | ✅ | ✅ |

---

## 3. DDL Runtime yang Dipindahkan ke Migrasi

Dua DDL yang sebelumnya dieksekusi secara dinamis di dalam kode Python dipindahkan ke migrasi SQL resmi (005):

### 3.1 `CREATE TABLE status_igd_rs`

**Lokasi lama:** `backend/app/routers/admin.py` — fungsi `_ensure_igd_status_table()` menjalankan `CREATE TABLE IF NOT EXISTS` setiap aplikasi startup.

**Masalah:** Runtime DDL memerlukan hak DDL pada role koneksi, menghalangi penerapan least privilege.

**Solusi:** Tabel didefinisikan dalam `005_least_privilege.up.sql` bagian A. Fungsi `_ensure_igd_status_table()` diubah menjadi no-op dengan komentar rujukan ke migrasi 005.

### 3.2 `ALTER TABLE admin_users ADD COLUMN scoped_rs_id`

**Lokasi lama:** `backend/app/services/admin_auth.py` — fungsi `current_admin()` menjalankan `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` setiap request autentikasi admin.

**Masalah:** Sama seperti di atas; juga menambah latency pada setiap auth request.

**Solusi:** Kolom didefinisikan dalam `005_least_privilege.up.sql` bagian A. Blok DDL di `admin_auth.py` diganti dengan komentar no-op.

---

## 4. File yang Diubah

| File | Jenis Perubahan | Deskripsi |
|---|---|---|
| `database/migrations/005_least_privilege.up.sql` | **Baru** | Migrasi utama: DDL status_igd_rs + scoped_rs_id, buat carisehat_app, REVOKE PUBLIC CREATE, GRANT granular DML/EXECUTE/SEQUENCE, ALTER DEFAULT PRIVILEGES |
| `database/migrations/005_least_privilege.down.sql` | **Baru** | Rollback: REVOKE semua privilege carisehat_app, DROP ROLE carisehat_app |
| `backend/app/config.py` | Diubah | Tambah field `database_admin_url: str = ""` dan property `effective_admin_url` (fallback ke `database_url`) |
| `backend/app/database/connection.py` | Diubah | Tambah `admin_engine` (pool 2+0) untuk migrasi/DDL; `engine` (pool 10+20) untuk runtime |
| `backend/app/main.py` | Diubah | `models.Base.metadata.create_all` dan `run_migrations` menggunakan `admin_engine` |
| `backend/app/services/admin_auth.py` | Diubah | Hapus runtime `ALTER TABLE admin_users ADD COLUMN IF NOT EXISTS scoped_rs_id` (baris 89-93); diganti no-op |
| `backend/app/routers/admin.py` | Diubah | `_ensure_igd_status_table()` diubah menjadi no-op; tabel dibuat oleh migrasi 005 |
| `.env.example` | Diubah | Tambah `APP_DB_USER=carisehat_app` dan `APP_DB_PASSWORD=CHANGE_ME_APP_PASSWORD` dengan dokumentasi |
| `docker-compose.yml` | Diubah | `DATABASE_URL` backend menggunakan `${APP_DB_USER}:${APP_DB_PASSWORD}`; tambah `DATABASE_ADMIN_URL` |
| `tests/test_p0_database_security.py` | **Baru** | 25 test: role attributes (11), DML/DDL privileges (12), P0 regression (1), API health (1) |

---

## 5. Mekanisme Pemisahan Kredensial

### 5.1 Alur Koneksi

```
┌─────────────────────────────────────────────────────────────────┐
│  Docker Compose — backend service                                │
│                                                                  │
│  DATABASE_URL        = postgresql://carisehat_app:***@db/cs      │
│  DATABASE_ADMIN_URL  = postgresql://hospital_admin:***@db/cs     │
└────────────┬────────────────────────────────────┬───────────────┘
             │                                    │
     ┌───────▼───────┐                   ┌────────▼────────┐
     │  engine       │                   │  admin_engine   │
     │  pool 10+20   │                   │  pool 2+0       │
     │  runtime DML  │                   │  migrasi/DDL    │
     └───────┬───────┘                   └────────┬────────┘
             │                                    │
     ┌───────▼───────────────────────────────────▼────────┐
     │                  PostgreSQL 17                       │
     │                                                      │
     │  carisehat_app  ←─── DML, EXECUTE, SELECT view/seq  │
     │  hospital_admin ←─── DDL, migrasi, seed, backup     │
     └──────────────────────────────────────────────────────┘
```

### 5.2 Fallback Development

Apabila `APP_DB_USER` dan `APP_DB_PASSWORD` tidak diset dalam `.env`, `effective_admin_url` jatuh kembali ke `database_url` (dengan `hospital_admin`). Ini memungkinkan developer menjalankan aplikasi tanpa konfigurasi tambahan. **Produksi wajib mengatur kedua variabel tersebut.**

### 5.3 Default Privileges

Migrasi 005 menetapkan `ALTER DEFAULT PRIVILEGES FOR ROLE hospital_admin IN SCHEMA public` sehingga tabel, sequence, dan function baru yang dibuat oleh `hospital_admin` secara otomatis mendapat grant ke `carisehat_app` tanpa harus menambahkan GRANT manual di setiap migrasi berikutnya.

---

## 6. Hasil Pengujian

### 6.1 Test Suite P0 Database Security (25 Pengujian)

Dijalankan di dalam container `carisehat-api` terhadap database terisolasi `carisehat_sec_test`.

```
Ran 25 tests in 4.256s

OK
```

| # | Test | Kategori | Status |
|---|---|---|:---:|
| 01 | `test_01_role_exists` | Role Attributes | **PASS** |
| 02 | `test_02_no_superuser` | Role Attributes | **PASS** |
| 03 | `test_03_no_createdb` | Role Attributes | **PASS** |
| 04 | `test_04_no_createrole` | Role Attributes | **PASS** |
| 05 | `test_05_no_bypassrls` | Role Attributes | **PASS** |
| 06 | `test_06_no_replication` | Role Attributes | **PASS** |
| 07 | `test_07_can_login` | Role Attributes | **PASS** |
| 08 | `test_08_connection_limit` | Role Attributes | **PASS** |
| 09 | `test_09_public_schema_no_create` | Role Attributes | **PASS** |
| 10 | `test_10_status_igd_rs_table_exists_in_schema` | Role Attributes | **PASS** |
| 11 | `test_11_scoped_rs_id_column_exists` | Role Attributes | **PASS** |
| 12 | `test_12_select_rumah_sakit` | App Role Privileges | **PASS** |
| 13 | `test_13_select_view` | App Role Privileges | **PASS** |
| 14 | `test_14_function_callable` | App Role Privileges | **PASS** |
| 15 | `test_15_fn_sisa_kamar_callable` | App Role Privileges | **PASS** |
| 16 | `test_16_sequence_nextval_accessible` | App Role Privileges | **PASS** |
| 17 | `test_17_insert_and_delete_on_status_igd_rs` | App Role Privileges | **PASS** |
| 18 | `test_18_create_table_blocked` | DDL Blocked | **PASS** |
| 19 | `test_19_drop_table_blocked` | DDL Blocked | **PASS** |
| 20 | `test_20_alter_table_blocked` | DDL Blocked | **PASS** |
| 21 | `test_21_create_role_blocked` | DDL Blocked | **PASS** |
| 22 | `test_22_grant_escalation_blocked` | DDL Blocked | **PASS** |
| 23 | `test_23_schema_public_privilege` | DDL Blocked | **PASS** |
| 24 | `test_24_p0_transaction_integrity_15_tests_pass` | Regresi P0 | **PASS** |
| 25 | `test_25_api_health_ok_206_rs` | API Health | **PASS** |

**Total: 25/25 PASS — 0 FAIL — 0 ERROR — 0 SKIP**

### 6.2 Regresi P0 Transaction Integrity (15 Pengujian)

Test 24 di atas menjalankan ulang seluruh 15 pengujian dari `test_p0_transaction_integrity.py` terhadap database `carisehat_p0_test`.

| # | Skenario | Status |
|---|---|:---:|
| T01 | Penurunan kapasitas kamar di bawah booking aktif ditolak | **PASS** |
| T02 | Penurunan kapasitas kamar yang valid berhasil | **PASS** |
| T03 | Penurunan kapasitas poliklinik di bawah reservasi aktif ditolak | **PASS** |
| T04 | Penurunan kapasitas poliklinik yang valid berhasil | **PASS** |
| T05 | Reaktivasi booking kamar saat kapasitas penuh ditolak (overbooking) | **PASS** |
| T06 | Reaktivasi booking kamar saat ada kapasitas berhasil | **PASS** |
| T07 | Reaktivasi reservasi poliklinik saat kuota penuh ditolak | **PASS** |
| T08 | Reaktivasi reservasi poliklinik saat ada kuota berhasil | **PASS** |
| T09 | Rollback lintas rumah sakit oleh operator ditolak (HTTP 403) | **PASS** |
| T10 | Rollback yang menyebabkan overbooking ditolak (HTTP 409) | **PASS** |
| T11 | Rollback yang valid berhasil | **PASS** |
| T12 | Race condition booking publik dan perubahan admin tidak menghasilkan overbooking | **PASS** |
| T13 | Regresi booking kamar end-to-end | **PASS** |
| T14 | Regresi reservasi poliklinik end-to-end | **PASS** |
| T15 | Audit log tetap konsisten jika transaksi gagal | **PASS** |

**Total: 15/15 PASS**

### 6.3 API Health

```json
{"postgres": "ok", "fuseki": "ok", "jumlah_rs": 206}
```

**Status: PASS** — Fuseki tetap 206 RS, PostgreSQL sehat.

---

## 7. Perintah Verifikasi Manual

```bash
# 1. Verifikasi atribut role
docker exec carisehat-db psql -U hospital_admin -d carisehat \
  -c "SELECT rolname, rolsuper, rolcreatedb, rolcreaterole, rolbypassrls,
             rolreplication, rolcanlogin, rolconnlimit
      FROM pg_roles
      WHERE rolname IN ('hospital_admin','carisehat_app','carisehat_viewer')
      ORDER BY rolname;"

# 2. Verifikasi DML berhasil (harus mengembalikan jumlah baris)
docker exec carisehat-db psql -U carisehat_app -d carisehat \
  -c "SELECT COUNT(*) AS total_rs FROM rumah_sakit;"

# 3. Verifikasi DDL diblokir (harus ERROR: permission denied)
docker exec carisehat-db psql -U carisehat_app -d carisehat \
  -c "CREATE TABLE forbidden_test (id serial);"

# 4. Verifikasi schema public ACL
docker exec carisehat-db psql -U hospital_admin -d carisehat \
  -c "SELECT nspacl FROM pg_namespace WHERE nspname = 'public';"

# 5. Verifikasi carisehat_app tidak dapat CREATE pada schema public
docker exec carisehat-db psql -U hospital_admin -d carisehat \
  -c "SELECT has_schema_privilege('carisehat_app', 'public', 'CREATE') AS can_create,
             has_schema_privilege('carisehat_app', 'public', 'USAGE')  AS can_usage;"

# 6. Verifikasi function dapat dipanggil oleh carisehat_app
docker exec carisehat-db psql -U carisehat_app -d carisehat \
  -c "SELECT fn_hari_ini_wib();"

# 7. API Health Check
curl -s http://localhost:8000/api/health

# 8. Verifikasi migrasi 005 tercatat
docker exec carisehat-db psql -U hospital_admin -d carisehat \
  -c "SELECT version, applied_at FROM schema_migrations ORDER BY version;"
```

---

## 8. Risiko yang Tersisa

| Risiko | Tingkat | Mitigasi |
|---|:---:|---|
| `carisehat_app` password tidak diset secara default → dev masih menggunakan `hospital_admin` sebagai runtime | Rendah | Didokumentasikan di `.env.example`; fallback bersifat intentional untuk kemudahan dev |
| `hospital_admin` tetap SUPERUSER — diperlukan untuk migrasi, seed, backup | Diterima | Diperlukan untuk bootstrap; tidak diekspos ke internet; gunakan `admin_engine` yang terpisah |
| `phase1e_test_runtime` belum digunakan — tujuan tidak diketahui | Rendah | Dibiarkan tanpa perubahan; perlu dikonfirmasi dengan anggota kelompok yang membuat role ini |
| Belum ada connection pooler (pgBouncer) — batas 50 koneksi `carisehat_app` perlu ditinjau untuk produksi | Sedang | Di luar scope P0; rekomendasikan sebagai P1 improvement |
| Native RLS belum diimplementasikan — data isolation antara operator berbeda RS bergantung pada validasi aplikasi | Sedang | Diimplementasikan pada P0 Transaction Integrity; RLS adalah langkah berikutnya |
| `carisehat_app` dapat GRANT privilege yang dimilikinya ke PUBLIC (WARNING, bukan ERROR) | Rendah | PostgreSQL mencegah eskalasi nyata: grant hanya subset dari yang dipunyai, tidak termasuk DDL |

---

## 9. Rencana Rollback

Gunakan `005_least_privilege.down.sql` untuk membatalkan seluruh perubahan privilege:

```bash
# 1. Hentikan backend agar tidak ada koneksi aktif dari carisehat_app
docker compose stop api

# 2. Jalankan rollback migrasi 005
docker exec -i carisehat-db psql -U hospital_admin -d carisehat \
  < database/migrations/005_least_privilege.down.sql

# 3. Kembalikan DATABASE_URL di docker-compose.yml / .env ke hospital_admin
# 4. Restart backend
docker compose start api
```

> [!WARNING]
> Rollback `005_least_privilege.down.sql` **tidak** menghapus tabel `status_igd_rs` maupun kolom `admin_users.scoped_rs_id` untuk mencegah kehilangan data. Data yang ada akan tetap terpelihara. Apabila penghapusan tabel/kolom diperlukan, tambahkan pernyataan DROP secara manual setelah konfirmasi.

Konten `005_least_privilege.down.sql`:

```sql
-- Cabut seluruh privilege carisehat_app
REVOKE ALL ON ALL TABLES    IN SCHEMA public FROM carisehat_app;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM carisehat_app;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA public FROM carisehat_app;
REVOKE EXECUTE ON PROCEDURE prc_tutup_antrean_kedaluwarsa(date) FROM carisehat_app;
REVOKE USAGE ON SCHEMA public FROM carisehat_app;

-- Pulihkan PUBLIC privilege pada schema public (default PostgreSQL < 15)
GRANT USAGE, CREATE ON SCHEMA public TO PUBLIC;

-- Hapus default privilege overrides
ALTER DEFAULT PRIVILEGES FOR ROLE hospital_admin IN SCHEMA public
    REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES    FROM carisehat_app;
ALTER DEFAULT PRIVILEGES FOR ROLE hospital_admin IN SCHEMA public
    REVOKE USAGE, SELECT                  ON SEQUENCES FROM carisehat_app;
ALTER DEFAULT PRIVILEGES FOR ROLE hospital_admin IN SCHEMA public
    REVOKE EXECUTE                        ON FUNCTIONS FROM carisehat_app;

-- Hapus role (hanya jika tidak ada koneksi aktif)
DROP ROLE IF EXISTS carisehat_app;
```

---

## 10. Daftar Migrasi Aktif

| Versi | File | Deskripsi | Diterapkan Pada |
|---|---|---|---|
| 001 | `001_initial_schema.up.sql` | Skema awal, tabel dasar | main (sebelum branch) |
| 002 | `002_seed_data.up.sql` | Data awal (provinsi, kabupaten, RS) | main (sebelum branch) |
| 003 | `003_audit_rbac.up.sql` | Audit log, RBAC, trigger, function, stored procedure | feat/integrasi-msbd-ws |
| 004 | `004_views_queries.up.sql` | 6 view analitik, Q1/Q2/Q3 query support | feat/integrasi-msbd-ws |
| **005** | **`005_least_privilege.up.sql`** | **Least privilege: carisehat_app, DDL runtime → migrasi** | **feat/integrasi-msbd-ws** |

---

*Laporan ini dihasilkan berdasarkan pengujian aktual pada database live menggunakan Docker Compose. Tidak ada hasil yang dikarang atau diasumsikan.*
