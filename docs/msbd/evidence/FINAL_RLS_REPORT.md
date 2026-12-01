# Laporan Finalisasi Native PostgreSQL RLS — CariSehat MSBD

**Tanggal:** 2026-11-30 (diperbarui dari 2026-11-29)  
**Branch:** `feat/integrasi-msbd-ws`  
**Migrasi:** `007_native_rls` + `008_rls_policy_refinement`  
**Status:** ✅ **11/11 PASS** — Siap presentasi

---

## 1. Latar Belakang

Tahap ini mengimplementasikan Row-Level Security (RLS) native PostgreSQL untuk mengisolasi akses data antar-operator rumah sakit pada tabel transaksional, tanpa mengandalkan validasi aplikasi semata. RLS diintegrasikan dengan mekanisme autentikasi yang sudah ada (JWT + `scoped_rs_id`) menggunakan `transaction-local SET LOCAL` / `set_config(..., true)`.

**Migrasi 008** memperbaiki kerentanan pada migrasi 007:
- Mode `public` dihapus dari `booking_kamar` dan `reservasi_konsultasi` (mencegah kebocoran PII).
- Ditambahkan mode `patient` (akses berdasarkan `user_id`) dan `ticket_lookup` (akses berdasarkan kode booking/reservasi/tiket).
- 9 fungsi dijadikan `SECURITY DEFINER` agar operasi publik (booking, reservasi) tetap berjalan melalui bypass RLS yang terkontrol.

---

## 2. Tabel yang Dilindungi RLS

| Tabel | Kolom Cakupan | RLS ENABLED | FORCE RLS |
|---|---|---|---|
| `booking_kamar` | `kode_rs` | ✅ | ✅ |
| `kuota_kamar` | `rs_id` | ✅ | ✅ |
| `reservasi_konsultasi` | `rs_id` | ✅ | ✅ |

> **FORCE ROW LEVEL SECURITY** diterapkan agar owner tabel (`hospital_admin`) pun terikat RLS jika terhubung sebagai `carisehat_app`, menghilangkan bypass lewat ownership.

---

## 3. Matriks Kebijakan RLS

### 3.1 Mode Konteks (5 mode, diperbarui migrasi 008)

| `app.rls_mode` | Ditetapkan oleh | Deskripsi |
|---|---|---|
| `admin_all` | `set_rls_context()` jika `scoped_rs_id` NULL | Superadmin — akses seluruh RS |
| `operator` | `set_rls_context()` jika `scoped_rs_id` ada | Operator RS — akses satu RS saja |
| `patient` | `set_patient_rls(db, user_id)` | Pasien login — akses data milik sendiri (berdasarkan `user_id`) |
| `ticket_lookup` | `set_ticket_lookup_rls(db, ticket_code)` | Cek tiket — akses baris yang cocok kode booking/reservasi/tiket |
| `public` | `set_public_rls(db)` | Jalur publik — hanya `kuota_kamar` SELECT (data agregat) |
| *(kosong)* | Koneksi baru tanpa context set | Default deny — tidak ada akses |

### 3.2 Policy per Operasi per Tabel (setelah migrasi 008)

| CMD | `admin_all` | `operator` | `patient` | `ticket_lookup` | `public` | *(kosong)* |
|---|---|---|---|---|---|---|
| SELECT `booking_kamar` | ✅ semua | ✅ `kode_rs` | ✅ `user_id` | ✅ `kode_booking` | ❌ DENY | ❌ DENY |
| INSERT `booking_kamar` | ✅ | ✅ `kode_rs` | ❌ | ❌ | ❌ | ❌ |
| UPDATE `booking_kamar` | ✅ | ✅ `kode_rs` | ✅ `user_id` | ❌ | ❌ | ❌ |
| DELETE `booking_kamar` | ✅ | ✅ `kode_rs` | ❌ | ❌ | ❌ | ❌ |
| SELECT `kuota_kamar` | ✅ semua | ✅ `rs_id` | ❌ | ❌ | ✅ semua | ❌ DENY |
| INSERT `kuota_kamar` | ✅ | ✅ `rs_id` | ❌ | ❌ | ❌ | ❌ |
| UPDATE `kuota_kamar` | ✅ | ✅ `rs_id` | ❌ | ❌ | ❌ | ❌ |
| DELETE `kuota_kamar` | ✅ | ✅ `rs_id` | ❌ | ❌ | ❌ | ❌ |
| SELECT `reservasi_konsultasi` | ✅ semua | ✅ `rs_id` | ✅ `user_id` | ✅ `kode_reservasi`/`kode_tiket` | ❌ DENY | ❌ DENY |
| INSERT `reservasi_konsultasi` | ✅ | ✅ `rs_id` | ❌ | ❌ | ❌ | ❌ |
| UPDATE `reservasi_konsultasi` | ✅ | ✅ `rs_id` | ✅ `user_id` | ❌ | ❌ | ❌ |
| DELETE `reservasi_konsultasi` | ✅ | ✅ `rs_id` | ❌ | ❌ | ❌ | ❌ |

> **Perbaikan migrasi 008:** Mode `public` dihapus dari `booking_kamar` dan `reservasi_konsultasi`. INSERT publik ditangani oleh fungsi `SECURITY DEFINER` (`sp_buat_booking`, `sp_buat_reservasi_konsultasi`, `sp_buat_reservasi_poliklinik`).

---

## 4. Fungsi SECURITY DEFINER (9 fungsi, migrasi 008)

| Fungsi | Kegunaan | Mengapa SECURITY DEFINER |
|---|---|---|
| `sp_buat_booking` | Buat booking kamar | INSERT ke `booking_kamar` tanpa mode admin/operator |
| `sp_buat_reservasi_konsultasi` | Buat reservasi konsultasi | INSERT ke `reservasi_konsultasi` tanpa mode admin/operator |
| `sp_buat_reservasi_poliklinik` | Buat reservasi poliklinik | INSERT ke `reservasi_konsultasi` tanpa mode admin/operator |
| `fn_sisa_kamar` | Hitung sisa kamar | SELECT agregat `booking_kamar` dari jalur publik |
| `fn_terisi_kamar` | Hitung kamar terisi | SELECT agregat `booking_kamar` dari jalur publik |
| `fn_terisi_poliklinik` | Hitung poliklinik terisi | SELECT agregat `reservasi_konsultasi` dari view |
| `fn_sisa_kuota_konsultasi` | Hitung sisa kuota konsultasi | SELECT agregat `reservasi_konsultasi` dari jalur publik |
| `fn_tautkan_booking_user` | Tautkan booking ke user setelah login | UPDATE `booking_kamar.user_id` tanpa mode patient |
| `fn_kode_booking_by_id` | Ambil kode booking berdasarkan ID | SELECT `booking_kamar` untuk idempotency replay |

> Semua fungsi SECURITY DEFINER dimiliki oleh `hospital_admin` dan berjalan sebagai owner, melewati RLS secara internal. Ini aman karena fungsi melakukan operasi terbatas dan tervalidasi.

---

## 5. SQL Policy Aktual (setelah migrasi 008)

```sql
-- booking_kamar: SELECT
CREATE POLICY rls_booking_select ON booking_kamar
  FOR SELECT TO carisehat_app USING (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), ''))
    OR (current_setting('app.rls_mode', true) = 'patient'
        AND user_id IS NOT NULL
        AND user_id = NULLIF(current_setting('app.rls_user_id', true), '')::int)
    OR (current_setting('app.rls_mode', true) = 'ticket_lookup'
        AND kode_booking = NULLIF(current_setting('app.rls_ticket_code', true), ''))
  );

-- booking_kamar: INSERT (admin_all + operator only)
CREATE POLICY rls_booking_insert ON booking_kamar
  FOR INSERT TO carisehat_app WITH CHECK (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), ''))
  );

-- booking_kamar: UPDATE (admin_all + operator + patient)
CREATE POLICY rls_booking_update ON booking_kamar
  FOR UPDATE TO carisehat_app USING (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), ''))
    OR (current_setting('app.rls_mode', true) = 'patient'
        AND user_id IS NOT NULL
        AND user_id = NULLIF(current_setting('app.rls_user_id', true), '')::int)
  ) WITH CHECK (/* same conditions */);

-- booking_kamar: DELETE (admin_all + operator only)
CREATE POLICY rls_booking_delete ON booking_kamar
  FOR DELETE TO carisehat_app USING (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), ''))
  );
```

---

## 6. Mekanisme Integrasi Backend

### 6.1 Set Konteks (transaction-local)

```python
# backend/app/services/admin_auth.py
def set_rls_context(db: Session, user: dict):
    if user.get("scoped_rs_id"):
        db.execute(text(
            "SELECT set_config('app.rls_mode', 'operator', true),"
            "       set_config('app.rls_rs_id', :rs, true)"
        ), {"rs": user["scoped_rs_id"]})
    else:
        db.execute(text(
            "SELECT set_config('app.rls_mode', 'admin_all', true),"
            "       set_config('app.rls_rs_id', '', true)"
        ))

# backend/app/database/connection.py (baru di migrasi 008)
def set_patient_rls(db: Session, user_id: int):
    db.execute(text(
        "SELECT set_config('app.rls_mode', 'patient', true),"
        "       set_config('app.rls_user_id', :uid, true)"
    ), {"uid": str(user_id)})

def set_ticket_lookup_rls(db: Session, ticket_code: str):
    db.execute(text(
        "SELECT set_config('app.rls_mode', 'ticket_lookup', true),"
        "       set_config('app.rls_ticket_code', :code, true)"
    ), {"code": ticket_code})

def set_public_rls(db: Session):
    db.execute(text(
        "SELECT set_config('app.rls_mode', 'public', true),"
        "       set_config('app.rls_rs_id', '', true)"
    ))
```

### 6.2 Alur per Jalur (diperbarui migrasi 008)

| Jalur | Mekanisme | Context Diset |
|---|---|---|
| Admin route | `Depends(current_admin)` → `set_rls_context()` | `admin_all` atau `operator` |
| Pasien login | `get_optional_user()` → `set_patient_rls()` | `patient` |
| Cek booking (kode) | `set_ticket_lookup_rls()` | `ticket_lookup` |
| Cek reservasi (kode) | `set_ticket_lookup_rls()` | `ticket_lookup` |
| Cek tiket universal | `set_ticket_lookup_rls()` | `ticket_lookup` |
| Booking publik (buat) | `set_public_rls()` + `sp_buat_booking` (SECURITY DEFINER) | `public` → bypass via function |
| Availability check | `set_public_rls()` + `fn_sisa_kamar` (SECURITY DEFINER) | `public` → bypass via function |
| Koneksi baru/pool | Tanpa set_config | *(kosong)* → DENY |

### 6.3 Tidak Ada Context Leak antar Request

`set_config('app.rls_mode', ..., true)` menggunakan flag `is_local = true` → setting bersifat **transaction-local**. Setelah transaksi commit/rollback dan koneksi dikembalikan ke pool, setting otomatis hilang. Diverifikasi pada T07.

### 6.4 Views — `security_invoker = true`

Semua 6 view menggunakan `security_invoker = true` agar RLS pada tabel underlying tetap berlaku:

| View | security_invoker |
|---|---|
| `v_okupansi_kamar` | ✅ true |
| `v_okupansi_poliklinik` | ✅ true |
| `v_peringkat_rs` | ✅ true |
| `v_ringkasan_aktivitas_user` | ✅ true |
| `v_ringkasan_booking_per_rs` | ✅ true |
| `v_statistik_dashboard` | ✅ true |

---

## 7. File yang Diubah

### Migrasi 007 (RLS dasar)

| File | Perubahan |
|---|---|
| `database/migrations/007_native_rls.up.sql` | ENABLE/FORCE RLS + 12 policy (4 tiap tabel) + 6 view security_invoker |
| `database/migrations/007_native_rls.down.sql` | DROP semua policy + DISABLE RLS + reset view |

### Migrasi 008 (Refinement)

| File | Perubahan |
|---|---|
| `database/migrations/008_rls_policy_refinement.up.sql` | DROP+CREATE policy dengan mode `patient`/`ticket_lookup`; hapus `public` dari booking/reservasi; 6 ALTER FUNCTION SET SECURITY DEFINER; 3 CREATE FUNCTION baru |
| `database/migrations/008_rls_policy_refinement.down.sql` | Rollback ke policy migrasi 007 |

### Backend

| File | Perubahan |
|---|---|
| `backend/app/database/connection.py` | Tambah `set_patient_rls()`, `set_ticket_lookup_rls()` |
| `backend/app/routers/booking.py` | Gunakan `set_patient_rls`, `set_ticket_lookup_rls`, `fn_tautkan_booking_user` |
| `backend/app/routers/konsultasi.py` | Gunakan `set_ticket_lookup_rls` |
| `backend/app/routers/poliklinik_ulasan.py` | Gunakan `set_ticket_lookup_rls` |
| `backend/app/routers/auth_pasien.py` | Gunakan `set_patient_rls` |
| `tests/test_final_rls.py` | Diperluas ke 11 test (T10: ticket_lookup, T11: patient mode) |

---

## 8. Hasil Pengujian RLS — 11/11 PASS

**Database uji:** `carisehat_final_test`  
**Role runtime:** `carisehat_app` (NOSUPERUSER, NOBYPASSRLS)  
**Tanggal uji:** 2026-11-30

| ID | Nama Test | Hasil |
|---|---|---|
| T01 | Runtime bukan SUPERUSER dan bukan BYPASSRLS | ✅ PASS |
| T02 | Operator RS A dapat membaca data RS A | ✅ PASS |
| T03 | Operator RS A tidak dapat membaca atau mengubah data RS B | ✅ PASS |
| T04 | INSERT dan UPDATE lintas cakupan ditolak | ✅ PASS |
| T05 | Superadmin (`admin_all`) dapat akses semua RS | ✅ PASS |
| T06 | Context kosong menolak semua akses | ✅ PASS |
| T07 | Tidak ada kebocoran context antar-koneksi pool | ✅ PASS |
| T08 | Public path: SELECT kuota_kamar OK, UPDATE kuota_kamar DENY | ✅ PASS |
| T09 | Rollback audit menghormati RLS | ✅ PASS |
| T10 | Ticket lookup: hanya melihat tiket yang cocok, tanpa UPDATE | ✅ PASS |
| T11 | Mode patient terisolasi, konteks reset setelah COMMIT | ✅ PASS |

```
Ran 11 tests in 0.813s
OK
```

---

## 9. Regresi Penuh Pasca Migrasi 008

| Suite | Hasil |
|---|---|
| P0 Transaction Integrity (15 test) | **15/15 PASS** |
| P0 Database Security (25 test) | **25/25 PASS, 0 SKIP** |
| Final Database Security (15 test) | **15/15 PASS, 0 SKIP** |
| Final RLS (11 test) | **11/11 PASS** |
| Backup & Restore | ✅ Terverifikasi identik (20 tabel, 6 view, 16 fungsi, 53 index, 12 policy) |
| API Health | `postgres=ok, fuseki=ok, jumlah_rs=206` ✅ |
| **TOTAL** | **66/66 PASS, 0 SKIP, 0 FAIL** |

---

## 10. Risiko & Keterbatasan

| Risiko | Status |
|---|---|
| Tabel non-transaksional (`rumah_sakit`, `poliklinik`, dll.) tidak dilindungi RLS | ✅ Disengaja — isolasi hanya pada data transaksional |
| SQL injection via kredensial runtime masih perlu validasi aplikasi | ✅ Diatasi oleh prepared statements SQLAlchemy |
| `hospital_admin` bypass RLS jika terhubung langsung (bukan via app) | ✅ Risiko diterima — admin DB adalah privileged role |
| `FORCE ROW LEVEL SECURITY` tidak melindungi jika koneksi menggunakan `hospital_admin` langsung | ✅ Mitigasi: runtime hanya menggunakan `carisehat_app` |
| `set_config` bukan pertahanan terhadap akses SQL langsung dengan kredensial runtime | ✅ Didokumentasikan sebagai keterbatasan; bukan tujuan utama RLS dalam konteks ini |

---

*Laporan ini diperbarui berdasarkan hasil pengujian aktual pada 2026-11-30 setelah migrasi 008.*
