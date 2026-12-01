# Audit Konsistensi Laporan PDF MSBD vs Repository & Implementasi

**Dokumen Referensi:** `Laporan_TugasBesar_MSBD_Kelompok07 (1).pdf` (16 halaman; isi BAB I–VI = 12 halaman pas)  
**Commit Tercantum di Laporan:** `9f7db1c` (`feat/msbd-poliklinik-pasien-ulasan`)  
**Branch Aktif Saat Ini:** `feat/integrasi-msbd-ws` (basis `main` `2228ce44` + integrasi selektif MSBD `004`)

---

## 1. Ringkasan Audit per Bab PDF

- **BAB I — Pendahuluan (hal. 4–5):** Klaim 206 RS Sumut di Fuseki, transaksi di PostgreSQL, simulasi booking/poli, 3 kelompok pengguna (pasien, operator, superadmin), serta 6 fitur utama (Tabel 1.1) **TERVERIFIKASI** pada source code.
- **BAB II — Desain Basis Data (hal. 5–8):**
  - **MISMATCH Entitas (13 vs 16 aktif / 20 total):** ERD Gambar 2.1 menyebut **13 entitas**, tetapi tidak mencantumkan 3 tabel aktif (`booking_idempotency`, `admin_sessions`, `favorit_rs`), 3 tabel legacy kosong (`provinsi`, `kabupaten_kota`, `rumah_sakit`), dan `schema_migrations`. Sementara `status_igd_rs` ada di ERD, tetapi di repo dibuat dinamis oleh `admin.py` L516, bukan migrasi SQL.
  - **MISMATCH Kamus Data (Tabel 2.1):**
    - `booking_kamar.kode_booking` di PDF `VARCHAR(24)`, di `schema.sql` `VARCHAR(20)`.
    - `booking_kamar.jenis_kamar` di PDF `VARCHAR(20)`, di `schema.sql` `VARCHAR(30)`.
    - `booking_kamar.tanggal_keluar` di PDF `CHECK >= tanggal_masuk`, di `schema.sql` tidak ada CHECK tersebut (ditangani trigger `fn_booking_validasi()`).
    - `poliklinik.kuota_harian` di PDF `CHECK > 0`, di `004` `CHECK (kuota_harian BETWEEN 0 AND 1000)`.
    - `admin_users.role_kode` di PDF `VARCHAR(32)`, di `003` `VARCHAR(30)`.
  - **Normalisasi 1NF–3NF & Denormalisasi:** Penjelasan 3NF (`poliklinik` -> `jadwal_konsultasi` -> `reservasi_konsultasi`) dan denormalisasi `rs_id` + `audit_log` JSONB **AKURAT**.
- **BAB III — Implementasi (hal. 8–11):**
  - **Arsitektur (Gambar 3.1):** React, Vite, Tailwind, Python, FastAPI, SQLAlchemy, psycopg2, PostgreSQL, Fuseki, Docker Compose **TERVERIFIKASI**.
  - **Objek Basis Data (Tabel 3.1):** PDF menyebut **9 objek** (5 View, 1 Function `fn_sisa_kamar`, 2 Stored Procedure `sp_buat_booking` & `prc_tutup_antrean_kedaluwarsa`, 1 Trigger `trg_audit_log`). Aktualnya ada **6 View** (+`v_ringkasan_aktivitas_user`), **12 Function** (`sp_buat_booking` sebenarnya adalah `FUNCTION`, bukan `PROCEDURE`), **1 Procedure** (`prc_tutup_antrean_kedaluwarsa`), dan **17 Trigger** (`trg_audit_*` terpisah per tabel, tidak bernama `trg_audit_log`).
  - **Query Lanjutan (Tabel 3.2–3.4):** Sintaks ke-3 query valid PostgreSQL, namun angka Tabel 3.2 (22–24 Nov 2026) serta ID RS `rs-1275014`, `rs-1275036`, `rs-1275025` di Tabel 3.3 & 3.4 merupakan **data ilustrasi**, bukan hasil `seed_msbd.py` (dataset CariSehat memakai `rs-001`..`rs-206`).
- **BAB IV — Transaksi & Keamanan (hal. 11–13):**
  - **Race Condition:** Mekanisme `pg_advisory_xact_lock`, `SELECT FOR UPDATE`, `fn_sisa_kamar`, `CS409` **TERVERIFIKASI** di `sp_buat_booking` & `admin.py`. Namun Gambar 4.1 PDF hanya menampilkan Transaksi 2 menunggu lock (belum sampai selesai/ditolak), dan jalur admin penurunan kuota/reaktivasi masih punya celah P0.
  - **RBAC & Privilege (Tabel 4.2 & 4.3):** PDF menyebut role PostgreSQL **`carisehat`** untuk 13 tabel; aktualnya adalah **`hospital_admin`** yang berstatus **`SUPERUSER = true`**!
  - **Perlindungan Data Pribadi:** PBKDF2-SHA256 (`210k` admin / `120k` pasien), SHA-256 token, parameterized SQL, RBAC, audit log **TERVERIFIKASI**.
- **BAB V — Pencadangan & Pemulihan (hal. 14–15):**
  - Perintah `pg_dump -U carisehat -d carisehat -Fc` di PDF berbeda user/format dengan `docker-compose.yml` (`hospital_admin`) dan `scripts/backup_db.sh` (`.sql.gz`), walau drill `-Fc` terbukti berhasil di `2228ce44` (dengan 14 tabel, 3 view pra-004, bukan 13 tabel / 5 view).
- **BAB VI & Lampiran (hal. 15–16):** Keterbatasan jujur **SESUAI**. Ketentuan maksimal 12 halaman isi **TERPENUHI** (hal. 4–15 = 12 halaman).

---

## 2. Estimasi Penilaian Laporan PDF (Bobot Resmi 15 Poin)
*(Estimasi audit berbasis bukti, bukan rubrik resmi dosen)*:
- **Kelengkapan Isi (maks 6 poin):** **5,5 / 6,0** (seluruh 6 bab + lampiran wajib lengkap).
- **Bukti & Konsistensi (maks 5 poin):** **3,0 / 5,0** (dikurangi mismatch 13 vs 16/20 tabel, `carisehat` vs `hospital_admin`, `rs-1275014` vs `rs-001`, dan Gambar 4.1 terpotong).
- **Keringkasan & Kejelasan (maks 4 poin):** **3,8 / 4,0** (tepat 12 halaman isi, struktur rapi).
- **Total Estimasi Laporan:** **12,3 / 15,0 (82,0%)**.
