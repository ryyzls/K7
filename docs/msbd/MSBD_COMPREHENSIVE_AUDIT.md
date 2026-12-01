# Laporan Audit Menyeluruh Sistem MSBD — CariSehat

**Tanggal Audit:** 2026-11-28 | **Branch:** `feat/integrasi-msbd-ws` | **Mode:** READ-ONLY

---

## 1. Arsitektur & Pembagian Tanggung Jawab (Polyglot Persistence)
CariSehat menerapkan arsitektur layanan berbasis Docker Compose (`carisehat-api`, `carisehat-db` PostgreSQL 17, `carisehat-fuseki` Jena Fuseki 4.10.0):
- **Apache Jena Fuseki:** Sumber tunggal data master 206 rumah sakit (`rs-001`..`rs-206`), 33 kab/kota, layanan SIRS, fasilitas, dan jadwal statis.
- **PostgreSQL 17:** Sumber tunggal data transaksional & operasional (`booking_kamar`, `kuota_kamar`, `poliklinik`, `jadwal_konsultasi`, `reservasi_konsultasi`, `users`, `user_sessions`, `favorit_rs`, `ulasan_rs`, `admin_users`, `roles`, `audit_log`, `status_igd_rs`).
- **Kunci Federasi:** Kolom `rs_id` / `kode_rs` (`VARCHAR(20)`) menghubungkan baris PostgreSQL ke URI RDF `<http://localhost:8000/rs/{rs_id}>` di Fuseki tanpa FK lintas sistem.
- **Koneksi & Migrasi:** SQLAlchemy `create_engine(..., pool_pre_ping=True)` + `psycopg2`, runner migrasi `migrate.py` ber-advisory lock (`_LOCK_ID = 727001`), dan `seed_msbd.py` yang membaca 206 RS dari `hospital_repo` untuk mengisi `poliklinik`, `jadwal_konsultasi`, `users` demo, dan `ulasan_rs`.

---

## 2. Evaluasi Desain Basis Data & Normalisasi
- **1NF–3NF:** Terpenuhi pada pemisahan `poliklinik` -> `jadwal_konsultasi` -> `reservasi_konsultasi` (`004`) dan `kuota_kamar` dengan Composite PK `(rs_id, jenis_kamar)`.
- **Denormalisasi Terkendali:** `rs_id` disimpan ulang di `jadwal_konsultasi` & `reservasi_konsultasi` untuk menyederhanakan filter operator (`scoped_rs_id`), serta `data_lama`/`data_baru` JSONB di `audit_log` untuk menjaga keutuhan snapshot riwayat.
- **Temuan Desain:** Tabel `provinsi`, `kabupaten_kota`, dan `rumah_sakit` di `schema.sql` berstatus legacy kosong (`rumah_sakit = 0 rows`), sedangkan `status_igd_rs` dibuat lewat DDL runtime di `admin.py` L516, bukan migrasi SQL.

---

## 3. Ringkasan Gap Analysis & Skor Audit Internal (73,0 / 100)

| Komponen | Bobot | Skor | Temuan Utama |
|---|---|---|---|
| Desain & Integritas BD | 15% | 11,5 | 3NF solid + 16 tabel aktif; dikurangi karena `status_igd_rs` di luar migrasi & 3 tabel legacy kosong. |
| Implementasi SQL & Objek BD | 20% | 17,5 | 6 View, 12 Function, 1 Procedure, 17 Trigger; dikurangi karena `prc_tutup_antrean_kedaluwarsa` belum dijadwalkan & `004` belum diuji live. |
| Transaksi & Konkurensi | 20% | 14,0 | `pg_advisory_xact_lock` + `SELECT FOR UPDATE` + idempotency teruji; dikurangi celah P0 kuota admin, reaktivasi reservasi, & rollback audit. |
| Keamanan | 15% | 10,5 | PBKDF2-SHA256, SHA-256 session, parameterized SQL, Scoped RBAC; dikurangi karena role DB `hospital_admin` berstatus `SUPERUSER` & belum ada native RLS. |
| Performa & Optimasi | 10% | 6,5 | Indeks & partial index baik; uji beban 5/10/20 & `EXPLAIN ANALYZE` pasca-`004` terblokir di sandbox. |
| Backup & Restore | 10% | 6,5 | Drill `-Fc` pra-`004` sukses 0,21s/0,16s; belum ada scheduler otomatis & belum drill ulang pasca-`004`. |
| Integrasi & Kesiapan Operasional | 10% | 6,5 | `npm run build` sukses & integrasi `004` rapi; container `backend` perlu restart manual di host untuk verifikasi live. |
| **TOTAL (Bobot Audit Internal)** | **100%** | **73,0** | *(Bukan rubrik resmi dosen).* |
