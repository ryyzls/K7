# Inventaris Objek Basis Data PostgreSQL — CariSehat

**Sumber Audit:** `database/schema.sql`, `database/migrations/001`–`004`, `backend/app/routers/admin.py`, `backend/app/database/migrate.py`, serta snapshot katalog `docs/MSBD_BACKUP_RESTORE_REPORT.md` (database aktif pra-004).

---

## 1. Ringkasan Jumlah Objek (Sebelum vs Sesudah Migrasi 004)

| Kategori Objek | Pra-004 (Teruji Live `2228ce44`) | Tambahan Migrasi 004 + Runtime | Total Aktual di Kode |
|---|---|---|---|
| **Tabel** | 14 (termasuk 3 legacy kosong + `schema_migrations`) | +5 (`users`, `user_sessions`, `poliklinik`, `favorit_rs`, `ulasan_rs`) + `status_igd_rs` (dinamis di `admin.py`) | **20 tabel** (**16 tabel MSBD aktif**) |
| **View** | 3 | +3 (`v_okupansi_poliklinik`, `v_peringkat_rs`, `v_ringkasan_aktivitas_user`) | **6 view** |
| **Function** | 11 (7 bisnis + 4 trigger fn) | +1 (`sp_buat_reservasi_poliklinik`) | **12 function** |
| **Stored Procedure** | 0 | +1 (`prc_tutup_antrean_kedaluwarsa`) | **1 procedure** |
| **Trigger** | 12 | +5 (`trg_updated_*` x3, `trg_audit_*` x2) | **17 trigger** |
| **Sequence** | 8 (termasuk serial) | +1 (`seq_tiket_poliklinik`) + serial baru | **12+ sequence** |
| **Materialized View / RLS** | 0 / 0 | 0 / 0 | **0 / 0** |

---

## 2. Inventaris Tabel Lengkap

| # | Nama Tabel | Lokasi Definisi | Primary Key | Foreign Key / Referensi | Status Penggunaan Aplikasi |
|---|---|---|---|---|---|
| 1 | `provinsi`, `kabupaten_kota`, `rumah_sakit` | `database/schema.sql` (L3–27) | `id` (SERIAL) | `id_provinsi`, `id_kabkota` | **Legacy tidak dipakai** (0 baris RS; data RS di Fuseki). |
| 2 | `schema_migrations` | `migrate.py` (L55) | `version` (TEXT) | - | Aktif otomatis oleh migration runner. |
| 3 | `booking_kamar` | `schema.sql` (L31), `003`, `004` | `id` (SERIAL) | `user_id -> users(id)` (`ON DELETE SET NULL`), `kode_rs -> Fuseki` | **Aktif** (`booking.py`, `admin.py`, `auth_pasien.py`). |
| 4 | `booking_idempotency` | `003` (L47) | `(scope, key_hash)` | `booking_id -> booking_kamar(id)` (`ON DELETE RESTRICT`) | **Aktif** (`booking.py`). |
| 5 | `kuota_kamar` | `003` (L111) | `(rs_id, jenis_kamar)` | `rs_id -> Fuseki` | **Aktif** (`availability_service.py`, `admin.py`). |
| 6 | `status_igd_rs` | `admin.py` (L516, DDL dinamis) | `rs_id` | `rs_id -> Fuseki` | **Aktif di `admin.py`**, namun **tidak ada di migrasi SQL** (risiko tidak terbentuk sebelum `/admin/igd` dipanggil). |
| 7 | `roles` | `003` (L58) | `kode` (VARCHAR 30) | - | **Aktif** (`superadmin`, `operator`, `viewer`). |
| 8 | `role_permissions` | `003` (L63), `004` (L139) | `(role_kode, permission)` | `role_kode -> roles(kode)` (`ON DELETE CASCADE`) | **Aktif** (`admin_auth.py`). |
| 9 | `admin_users` | `003` (L69), `admin.py` | `id` (SERIAL) | `role_kode -> roles(kode)` | **Aktif** (`admin_auth.py`, `admin.py`). |
| 10 | `admin_sessions` | `003` (L83) | `token_hash` (CHAR 64) | `user_id -> admin_users(id)` (`ON DELETE CASCADE`) | **Aktif** (`admin_auth.py`). |
| 11 | `poliklinik` | `004` (L38) | `id` (SERIAL) | `UNIQUE(rs_id, kode_poli)`, `UNIQUE(rs_id, spesialisasi)` | **Aktif** (`poliklinik_ulasan.py`, `seed_msbd.py`). |
| 12 | `jadwal_konsultasi` | `003` (L119), `004` (L59) | `id` (SERIAL) | `poliklinik_id -> poliklinik(id)` (`ON DELETE RESTRICT`) | **Aktif** (`konsultasi.py`, `poliklinik_ulasan.py`, `admin.py`). |
| 13 | `reservasi_konsultasi` | `003` (L135), `004` (L91) | `id` (SERIAL) | `jadwal_id -> jadwal_konsultasi(id)`, `user_id -> users(id)` | **Aktif** (`konsultasi.py`, `poliklinik_ulasan.py`, `admin.py`). |
| 14 | `users` | `004` (L15) | `id` (SERIAL) | `UNIQUE(username)`, `UNIQUE(email)` | **Aktif** (`auth_pasien.py`). |
| 15 | `user_sessions` | `004` (L27) | `token_hash` (CHAR 64) | `user_id -> users(id)` (`ON DELETE CASCADE`) | **Aktif** (`auth_pasien.py`). |
| 16 | `favorit_rs` | `004` (L112) | `(user_id, rs_id)` | `user_id -> users(id)` (`ON DELETE CASCADE`) | **Aktif** (`poliklinik_ulasan.py`). |
| 17 | `ulasan_rs` | `004` (L121) | `id` (SERIAL) | `user_id -> users(id)`, `UNIQUE(user_id, rs_id)` | **Aktif** (`poliklinik_ulasan.py`, `admin.py`). |
| 18 | `audit_log` | `003` (L157) | `id` (BIGSERIAL) | - | **Aktif** (`fn_audit` trigger + `admin.py`). |

---

## 3. Inventaris View, Function, Procedure, & Trigger

- **6 View:** `v_ringkasan_booking_per_rs` (`003`), `v_okupansi_kamar` (`003`), `v_statistik_dashboard` (`003`), `v_okupansi_poliklinik` (`004`), `v_peringkat_rs` (`004`), `v_ringkasan_aktivitas_user` (`004`).
- **8 Routine Bisnis:** `fn_hari_ini_wib`, `fn_kapasitas_kamar`, `fn_terisi_kamar`, `fn_sisa_kamar`, `sp_buat_booking` (Function), `fn_sisa_kuota_konsultasi`, `sp_buat_reservasi_konsultasi` (Function), `sp_buat_reservasi_poliklinik` (`004` Function), `prc_tutup_antrean_kedaluwarsa` (`004` Procedure — **tersedia di DB, belum dijadwalkan cron otomatis**).
- **4 Trigger Function & 17 Trigger:** `fn_set_updated_at` (5 trigger `003` + 3 trigger `004`), `fn_audit` (5 trigger `003` + 2 trigger `004`), `fn_booking_validasi`, `fn_jadwal_validasi`.
