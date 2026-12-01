# Audit Keamanan PostgreSQL & Aplikasi — CariSehat

## 1. Keamanan Lapisan Aplikasi
- **Password Hashing:** `PBKDF2-HMAC-SHA256` dengan salt acak 16 byte (`admin_auth.py`: `210.000` iterasi; `auth_pasien.py`: `120.000` iterasi).
- **Session Management:** Token acak di-hash dengan `SHA-256` sebelum disimpan di `admin_sessions` / `user_sessions`, memiliki `expires_at`, dan dicabut saat logout.
- **SQL Injection Prevention:** Seluruh query pada `admin.py`, `booking.py`, `konsultasi.py`, `auth_pasien.py`, dan `poliklinik_ulasan.py` memakai SQLAlchemy `text()` dengan bind parameter (`:param`).
- **RBAC Aplikasi:** 3 role (`superadmin`, `operator`, `viewer`) + pasien (`users`). Operator dibatasi per RS menggunakan `admin_users.scoped_rs_id` (`admin.py` L697).
- **Temuan Keamanan Aplikasi:**
  1. `auth_pasien.py` memakai `120.000` iterasi (lebih rendah dari standar admin `210.000`).
  2. `rollback_audit_entry` (`admin.py` L815) hanya mengecek `audit.read` + `_ROLLBACK_TABLE_PERM`, belum memvalidasi `scoped_rs_id` apabila operator diberi izin `audit.read`.
  3. Data pribadi pasien (`nama_pasien`, `no_telp`, `email`) terekam pada `audit_log` JSONB (`data_lama`/`data_baru`) karena `fn_audit()` menyalin `to_jsonb(OLD/NEW)` secara utuh.

---

## 2. Keamanan Lapisan Database (PostgreSQL Roles & Privileges)

> [!WARNING]
> **Ketidaksesuaian dengan Laporan PDF Tabel 4.3:** Laporan menyebut role PostgreSQL `carisehat`, padahal role aktual di `.env` / `docker-compose.yml` adalah **`hospital_admin`** yang berstatus **`SUPERUSER = true`**, **`CREATEDB = true`**, **`CREATEROLE = true`**, **`BYPASSRLS = true`** (terbukti pada `docs/MSBD_TRANSACTION_SECURITY_REPORT.md`).

| Role PostgreSQL | LOGIN | SUPERUSER | Tabel / Objek | SELECT | INSERT | UPDATE | DELETE | Keterangan |
|---|---|---|---|---|---|---|---|---|
| `hospital_admin` | Ya | **Ya** | Seluruh tabel (`public`) | Ya | Ya | Ya | Ya | Akun koneksi utama backend — **hak akses berlebihan (melanggar least privilege)**. |
| `carisehat_viewer` | Tidak (`NOLOGIN`) | Tidak | Tabel admin/booking | Terbatas | Tidak | Tidak | Tidak | Role non-login yang tercatat pada DB aktif `2228ce44`. |
| **Native RLS** | - | - | Seluruh tabel | - | - | - | - | **Tidak aktif (`0` policy RLS)**; isolasi RS mengandalkan backend (`scoped_rs_id`). |
