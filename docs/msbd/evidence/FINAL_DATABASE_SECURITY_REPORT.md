# Finalisasi Database Security & Audit Log — CariSehat

**Proyek:** CariSehat — Aplikasi Pencarian Rumah Sakit Sumatera Utara  
**Branch:** `feat/integrasi-msbd-ws`  
**Tanggal:** 2026-11-29  
**Target:** Kesiapan presentasi Tugas Besar MSBD

---

## Ringkasan Eksekutif

1. **Runtime Aktual Menggunakan `carisehat_app`:** Fallback runtime ke `hospital_admin` (SUPERUSER) pada `docker-compose.yml` dan `backend/app/config.py` telah dihilangkan. Container `carisehat-api` kini terhubung ke PostgreSQL 17 menggunakan role `carisehat_app` (`NOSUPERUSER`), sedangkan migrasi dan seeder tetap menggunakan `admin_engine` (`hospital_admin`).
2. **Audit Log Append-Only (Migrasi 006):** Hak `UPDATE`, `DELETE`, dan `TRUNCATE` pada tabel `audit_log` telah dicabut dari `carisehat_app`. Role runtime hanya memiliki `SELECT` dan `INSERT`. Trigger audit (`fn_audit`) dan fitur rollback admin (`rollback_audit_entry`) tetap berfungsi normal karena rollback mengubah tabel target (yang memicu `INSERT` baru pada `audit_log`), bukan memanipulasi riwayat audit.
3. **Seluruh Pengujian Lulus:** 15/15 Final Security tests, 25/25 P0 Database Security tests, 15/15 P0 Transaction Integrity tests, serta `/api/health` (`postgres=ok`, `fuseki=ok`, `jumlah_rs=206`).

---

## 1. Perubahan File

| File | Perubahan | Keterangan |
|---|---|---|
| `database/migrations/006_audit_log_append_only.up.sql` | **Baru** | `REVOKE UPDATE, DELETE, TRUNCATE ON TABLE audit_log FROM carisehat_app; GRANT INSERT, SELECT ON TABLE audit_log TO carisehat_app;` |
| `database/migrations/006_audit_log_append_only.down.sql` | **Baru** | Rollback migrasi 006 (mengembalikan `UPDATE, DELETE` pada `audit_log`) |
| `docker-compose.yml` | Diubah | `DATABASE_URL` menggunakan `${APP_DB_USER:-carisehat_app}:${APP_DB_PASSWORD:?...}` tanpa fallback ke `POSTGRES_USER`/`hospital_admin` |
| `backend/app/config.py` | Diubah | Default `database_url` diubah dari `hospital_admin` ke `carisehat_app` (tanpa fallback SUPERUSER) |
| `.env` | Diubah (lokal, untracked) | Menambahkan `APP_DB_USER=carisehat_app` dan `APP_DB_PASSWORD` (kredensial tidak dicetak di laporan) |
| `tests/test_final_database_security.py` | **Baru** | 15 pengujian finalisasi: identitas runtime, non-superuser, audit_log append-only, trigger audit, rollback, regresi P0, API health, privilege & fitur |

---

## 2. Bukti SQL & Verifikasi Aktual

### 2.1 Identitas Koneksi Runtime vs Admin (`carisehat-api`)

Hasil eksekusi langsung dari SQLAlchemy `engine` (runtime) dan `admin_engine` (migrasi/seeder) di dalam container `carisehat-api`:

```text
runtime: {'current_user': 'carisehat_app', 'session_user': 'carisehat_app', 'current_database': 'carisehat'}
admin:   {'current_user': 'hospital_admin', 'session_user': 'hospital_admin', 'current_database': 'carisehat'}
```

### 2.2 Privilege `audit_log` pada Database `carisehat`

```sql
SELECT grantee, privilege_type, is_grantable
FROM information_schema.role_table_grants
WHERE table_name = 'audit_log'
  AND grantee IN ('carisehat_app', 'hospital_admin', 'PUBLIC')
ORDER BY grantee, privilege_type;
```

Output aktual:

| `grantee` | `privilege_type` | `is_grantable` |
|---|---|---|
| `carisehat_app` | `INSERT` | `NO` |
| `carisehat_app` | `SELECT` | `NO` |
| `hospital_admin` | `DELETE`, `INSERT`, `REFERENCES`, `SELECT`, `TRIGGER`, `TRUNCATE`, `UPDATE` | `YES` |

### 2.3 Atribut Role `carisehat_app`

```text
    rolname    | rolsuper | rolcreatedb | rolcreaterole | rolbypassrls | rolreplication | rolcanlogin | rolconnlimit 
---------------+----------+-------------+---------------+--------------+----------------+-------------+--------------
 carisehat_app | f        | f           | f             | f            | f              | t           |           50
```

### 2.4 Riwayat Migrasi (`schema_migrations`)

| `version` | `applied_at` |
|---|---|
| `003_admin_core` | `2026-11-23 07:09:17.687549+00` |
| `004_poliklinik_pasien_ulasan` | `2026-11-28 11:20:07.557119+00` |
| `005_least_privilege` | `2026-11-29 09:13:12.085959+00` |
| `006_audit_log_append_only` | `2026-11-29 09:26:28+00` |

---

## 3. Hasil Pengujian (PASS / FAIL / NOT RUN)

Pengujian dijalankan di dalam container `carisehat-api` terhadap database pengujian terisolasi `carisehat_final_test` (hasil clone `carisehat`) dan endpoint API live (`http://localhost:8000`). Database pengujian telah dihapus setelah pengujian selesai.

### 3.1 Final Database Security Suite (`tests/test_final_database_security.py`) — **15/15 PASS**

| # | Test | Deskripsi | Status |
|---|---|---|---|
| T1 | `test_01_runtime_is_carisehat_app` | Runtime engine menggunakan `carisehat_app` | **PASS** |
| T2 | `test_02_runtime_not_superuser` | Runtime bukan SUPERUSER | **PASS** |
| T3 | `test_03_no_update_on_audit_log` | `carisehat_app` tidak dapat `UPDATE audit_log` | **PASS** |
| T4 | `test_04_no_delete_on_audit_log` | `carisehat_app` tidak dapat `DELETE audit_log` | **PASS** |
| T5 | `test_05_no_truncate_on_audit_log` | `carisehat_app` tidak dapat `TRUNCATE audit_log` | **PASS** |
| T6 | `test_06_trigger_on_insert` | Trigger audit mencatat `INSERT` pada `kuota_kamar` | **PASS** |
| T7 | `test_07_trigger_on_update` | Trigger audit mencatat `UPDATE` pada `kuota_kamar` | **PASS** |
| T8 | `test_08_rollback_valid_via_app_role` | `rollback_audit_entry` via `carisehat_app` memulihkan data tabel target | **PASS** |
| T9 | `test_09_p0_15_tests_pass` | Regresi 15/15 P0 Transaction Integrity tests | **PASS** |
| T10 | `test_10_health_206_rs` | `/api/health` → `postgres=ok`, `fuseki=ok`, `jumlah_rs=206` | **PASS** |
| T11 | `test_11_no_superuser_pg_roles` | `pg_roles.rolsuper = false` untuk `carisehat_app` | **PASS** |
| T12 | `test_12_dml_on_booking_kamar` | `carisehat_app` dapat `SELECT booking_kamar` | **PASS** |
| T13 | `test_13_admin_login_api` | `/api/admin/login` mengembalikan token dengan runtime `carisehat_app` | **PASS** |
| T14 | `test_14_select_all_views` | `carisehat_app` dapat `SELECT` pada semua 6 view | **PASS** |
| T15 | `test_15_drop_table_blocked` | `carisehat_app` tidak dapat `DROP TABLE` | **PASS** |

```text
Ran 15 tests in 5.385s — OK
```

### 3.2 Regresi P0 Database Security (`tests/test_p0_database_security.py`) — **25/25 PASS**

```text
Ran 25 tests in 4.190s — OK
```

### 3.3 Endpoint API Live dengan Runtime `carisehat_app`

- `GET /api/health` → `HTTP 200` (`{"postgres":"ok","fuseki":"ok","jumlah_rs":206}`)
- `GET /api/rs` → `HTTP 200`
- `GET /api/poliklinik/rs-001` → `HTTP 200`
- `POST /api/admin/login` → `HTTP 200` (token terbit)

---

## 4. Risiko yang Tersisa

1. **Native RLS belum diterapkan (sesuai batasan scope):** Isolasi data antar operator rumah sakit (`scoped_rs_id`) saat ini ditegakkan pada lapisan aplikasi dan transaksi SQLAlchemy, belum menggunakan PostgreSQL Row-Level Security.
2. **Default Privileges tabel baru:** `ALTER DEFAULT PRIVILEGES FOR ROLE hospital_admin` pada migrasi 005 masih memberikan `SELECT, INSERT, UPDATE, DELETE` untuk tabel *baru* yang dibuat oleh `hospital_admin` di masa depan. Jika dibuat tabel audit baru di migrasi mendatang, `REVOKE UPDATE, DELETE, TRUNCATE` harus ditambahkan secara eksplisit pada migrasi tersebut.
3. **Kredensial `.env` lokal:** Variabel `APP_DB_PASSWORD` wajib diisi di `.env` sebelum menjalankan `docker compose up` karena fallback ke `hospital_admin` telah dihapus.

---

## 5. Perintah Verifikasi Manual

```powershell
# 1. Verifikasi koneksi runtime & admin dari dalam container backend
docker exec carisehat-api python -c "from app.database.connection import engine, admin_engine; from sqlalchemy import text; print('runtime:', dict(engine.connect().execute(text('SELECT current_user, session_user, current_database()')).fetchone()._mapping)); print('admin:', dict(admin_engine.connect().execute(text('SELECT current_user, session_user, current_database()')).fetchone()._mapping))"

# 2. Verifikasi privilege audit_log untuk carisehat_app
docker exec carisehat-db psql -U hospital_admin -d carisehat -c "SELECT grantee, privilege_type FROM information_schema.role_table_grants WHERE table_name = 'audit_log' AND grantee = 'carisehat_app' ORDER BY privilege_type;"

# 3. Verifikasi UPDATE/DELETE/TRUNCATE pada audit_log ditolak untuk carisehat_app
docker exec carisehat-db psql -U carisehat_app -d carisehat -c "DELETE FROM audit_log WHERE id = 0;"

# 4. Verifikasi API Health & Fuseki 206 RS
docker exec carisehat-api python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8000/api/health', timeout=5).read().decode())"
```
