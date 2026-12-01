# Inventaris Database CariSehat

Audit 26 November 2026 (Asia/Jakarta). HEAD `2228ce44dd5565d2719df0b6c371689610fe52dd`. Katalog dan hitungan berasal dari database aktif `carisehat.public`; snapshot inventaris memakai REPEATABLE READ, READ ONLY. Data pribadi dan kredensial tidak diekspor ke laporan.

| Komponen | Bukti aktual |
| --- | --- |
| Server | PostgreSQL 17.11 (Debian 17.11-1.pgdg13+2) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit |
| Database / schema / login | carisehat / public / hospital_admin |
| Isolation default | read committed |
| Driver / ORM terpasang | {"SQLAlchemy":"2.1.8","psycopg2-binary":"2.9.13","fastapi":"0.162.2"} |
| Tabel / constraint / index | 14 / 42 / 31 |
| View / materialized view | 3 / 0 |
| Function / procedure | 11 / 0 |
| Trigger / sequence | 12 / 8 |
| Identity | 0; kolom SERIAL/BIGSERIAL memakai sequence dan DEFAULT nextval |
| RLS | Tidak aktif pada seluruh 14 tabel; 0 policy |

## Tabel dan jumlah baris

| Tabel | Baris aktual | Kegunaan | Lokasi source |
| --- | --- | --- | --- |
| admin_sessions | 0 | Hash sesi admin | `database/migrations/003_admin_core.up.sql:83` |
| admin_users | 1 | Akun admin dan status login | `database/migrations/003_admin_core.up.sql:69` |
| audit_log | 1 | Snapshot perubahan oleh trigger | `database/migrations/003_admin_core.up.sql:157` |
| booking_idempotency | 0 | Ledger idempotency booking | `database/migrations/003_admin_core.up.sql:47` |
| booking_kamar | 1 | Booking rawat inap | `database/schema.sql:31` |
| jadwal_konsultasi | 0 | Jadwal dokter dan kuota sesi | `database/migrations/003_admin_core.up.sql:119` |
| kabupaten_kota | 0 | Referensi wilayah relasional | `database/schema.sql:7` |
| kuota_kamar | 0 | Kapasitas per RS dan jenis kamar | `database/migrations/003_admin_core.up.sql:111` |
| provinsi | 1 | Referensi provinsi; seed Sumatera Utara | `database/schema.sql:3` |
| reservasi_konsultasi | 0 | Reservasi pasien | `database/migrations/003_admin_core.up.sql:135` |
| role_permissions | 26 | Izin per role aplikasi | `database/migrations/003_admin_core.up.sql:63` |
| roles | 3 | Role aplikasi | `database/migrations/003_admin_core.up.sql:58` |
| rumah_sakit | 0 | Master relasional legacy; kosong | `database/schema.sql:14` |
| schema_migrations | 1 | Riwayat migrasi otomatis | `backend/app/database/migrate.py:55` |

## Constraint aktif

NOT NULL dan DEFAULT tiap kolom ada pada kamus data. Seluruh 42 constraint katalog tervalidasi.

| Tabel | Nama | Jenis | Definisi |
| --- | --- | --- | --- |
| admin_sessions | admin_sessions_pkey | p | `PRIMARY KEY (token_hash)` |
| admin_sessions | admin_sessions_user_id_fkey | f | `FOREIGN KEY (user_id) REFERENCES admin_users(id) ON DELETE CASCADE` |
| admin_users | admin_users_pkey | p | `PRIMARY KEY (id)` |
| admin_users | admin_users_role_kode_fkey | f | `FOREIGN KEY (role_kode) REFERENCES roles(kode)` |
| admin_users | admin_users_username_check | c | `CHECK (((username)::text ~ '^[A-Za-z0-9_.-]{3,50}$'::text))` |
| admin_users | admin_users_username_key | u | `UNIQUE (username)` |
| audit_log | audit_log_pkey | p | `PRIMARY KEY (id)` |
| booking_idempotency | booking_idempotency_booking_id_fkey | f | `FOREIGN KEY (booking_id) REFERENCES booking_kamar(id) ON DELETE RESTRICT` |
| booking_idempotency | booking_idempotency_pkey | p | `PRIMARY KEY (scope, key_hash)` |
| booking_kamar | booking_kamar_jenis_kamar_check | c | `CHECK (((jenis_kamar)::text = ANY ((ARRAY['VIP'::character varying, 'Kelas I'::character varying, 'Kelas II'::character varying, 'Kelas III'::character varying, 'ICU'::character varying])::text[])))` |
| booking_kamar | booking_kamar_kode_booking_key | u | `UNIQUE (kode_booking)` |
| booking_kamar | booking_kamar_pkey | p | `PRIMARY KEY (id)` |
| booking_kamar | booking_kamar_status_check | c | `CHECK (((status)::text = ANY ((ARRAY['menunggu'::character varying, 'dikonfirmasi'::character varying, 'dibatalkan'::character varying])::text[])))` |
| jadwal_konsultasi | jadwal_konsultasi_check | c | `CHECK ((jam_selesai > jam_mulai))` |
| jadwal_konsultasi | jadwal_konsultasi_hari_check | c | `CHECK (((hari >= 1) AND (hari <= 7)))` |
| jadwal_konsultasi | jadwal_konsultasi_kuota_per_sesi_check | c | `CHECK (((kuota_per_sesi >= 1) AND (kuota_per_sesi <= 500)))` |
| jadwal_konsultasi | jadwal_konsultasi_pkey | p | `PRIMARY KEY (id)` |
| kabupaten_kota | kabupaten_kota_id_provinsi_fkey | f | `FOREIGN KEY (id_provinsi) REFERENCES provinsi(id)` |
| kabupaten_kota | kabupaten_kota_id_provinsi_nama_key | u | `UNIQUE (id_provinsi, nama)` |
| kabupaten_kota | kabupaten_kota_jenis_check | c | `CHECK (((jenis)::text = ANY ((ARRAY['Kabupaten'::character varying, 'Kota'::character varying])::text[])))` |
| kabupaten_kota | kabupaten_kota_pkey | p | `PRIMARY KEY (id)` |
| kuota_kamar | kuota_kamar_jenis_kamar_check | c | `CHECK (((jenis_kamar)::text = ANY ((ARRAY['VIP'::character varying, 'Kelas I'::character varying, 'Kelas II'::character varying, 'Kelas III'::character varying, 'ICU'::character varying])::text[])))` |
| kuota_kamar | kuota_kamar_kapasitas_check | c | `CHECK (((kapasitas >= 0) AND (kapasitas <= 1000)))` |
| kuota_kamar | kuota_kamar_pkey | p | `PRIMARY KEY (rs_id, jenis_kamar)` |
| provinsi | provinsi_nama_key | u | `UNIQUE (nama)` |
| provinsi | provinsi_pkey | p | `PRIMARY KEY (id)` |
| reservasi_konsultasi | reservasi_konsultasi_idempotency_key_key | u | `UNIQUE (idempotency_key)` |
| reservasi_konsultasi | reservasi_konsultasi_jadwal_id_fkey | f | `FOREIGN KEY (jadwal_id) REFERENCES jadwal_konsultasi(id) ON DELETE RESTRICT` |
| reservasi_konsultasi | reservasi_konsultasi_kode_reservasi_key | u | `UNIQUE (kode_reservasi)` |
| reservasi_konsultasi | reservasi_konsultasi_pkey | p | `PRIMARY KEY (id)` |
| reservasi_konsultasi | reservasi_konsultasi_status_check | c | `CHECK (((status)::text = ANY ((ARRAY['menunggu'::character varying, 'dikonfirmasi'::character varying, 'selesai'::character varying, 'dibatalkan'::character varying])::text[])))` |
| role_permissions | role_permissions_pkey | p | `PRIMARY KEY (role_kode, permission)` |
| role_permissions | role_permissions_role_kode_fkey | f | `FOREIGN KEY (role_kode) REFERENCES roles(kode) ON DELETE CASCADE` |
| roles | roles_pkey | p | `PRIMARY KEY (kode)` |
| rumah_sakit | rumah_sakit_id_kabkota_fkey | f | `FOREIGN KEY (id_kabkota) REFERENCES kabupaten_kota(id)` |
| rumah_sakit | rumah_sakit_jenis_check | c | `CHECK (((jenis)::text = ANY ((ARRAY['Umum'::character varying, 'Khusus'::character varying])::text[])))` |
| rumah_sakit | rumah_sakit_kelas_check | c | `CHECK ((kelas = ANY (ARRAY['A'::bpchar, 'B'::bpchar, 'C'::bpchar, 'D'::bpchar])))` |
| rumah_sakit | rumah_sakit_kode_rs_key | u | `UNIQUE (kode_rs)` |
| rumah_sakit | rumah_sakit_latitude_check | c | `CHECK (((latitude >= ('-90'::integer)::numeric) AND (latitude <= (90)::numeric)))` |
| rumah_sakit | rumah_sakit_longitude_check | c | `CHECK (((longitude >= ('-180'::integer)::numeric) AND (longitude <= (180)::numeric)))` |
| rumah_sakit | rumah_sakit_pkey | p | `PRIMARY KEY (id)` |
| schema_migrations | schema_migrations_pkey | p | `PRIMARY KEY (version)` |

## Index aktif

Termasuk index otomatis PK/UNIQUE. Index parsial `uq_booking_pasien_aktif` benar-benar ada; migrasi dapat melewatinya bila data lama duplikat, sehingga keberadaan runtime perlu diperiksa.

| Tabel | Index | Definisi | Source |
| --- | --- | --- | --- |
| admin_sessions | admin_sessions_pkey | `CREATE UNIQUE INDEX admin_sessions_pkey ON public.admin_sessions USING btree (token_hash)` | `database/migrations/003_admin_core.up.sql:83` |
| admin_sessions | idx_admin_sessions_user | `CREATE INDEX idx_admin_sessions_user ON public.admin_sessions USING btree (user_id)` | `database/migrations/003_admin_core.up.sql:89` |
| admin_users | admin_users_pkey | `CREATE UNIQUE INDEX admin_users_pkey ON public.admin_users USING btree (id)` | `database/migrations/003_admin_core.up.sql:69` |
| admin_users | admin_users_username_key | `CREATE UNIQUE INDEX admin_users_username_key ON public.admin_users USING btree (username)` | `database/migrations/003_admin_core.up.sql:69` |
| audit_log | audit_log_pkey | `CREATE UNIQUE INDEX audit_log_pkey ON public.audit_log USING btree (id)` | `database/migrations/003_admin_core.up.sql:157` |
| audit_log | idx_audit_tabel | `CREATE INDEX idx_audit_tabel ON public.audit_log USING btree (tabel, waktu DESC)` | `database/migrations/003_admin_core.up.sql:168` |
| audit_log | idx_audit_waktu | `CREATE INDEX idx_audit_waktu ON public.audit_log USING btree (waktu DESC)` | `database/migrations/003_admin_core.up.sql:167` |
| booking_idempotency | booking_idempotency_pkey | `CREATE UNIQUE INDEX booking_idempotency_pkey ON public.booking_idempotency USING btree (scope, key_hash)` | `database/migrations/003_admin_core.up.sql:47` |
| booking_kamar | booking_kamar_kode_booking_key | `CREATE UNIQUE INDEX booking_kamar_kode_booking_key ON public.booking_kamar USING btree (kode_booking)` | `database/schema.sql:31` |
| booking_kamar | booking_kamar_pkey | `CREATE UNIQUE INDEX booking_kamar_pkey ON public.booking_kamar USING btree (id)` | `database/schema.sql:31` |
| booking_kamar | idx_booking_status | `CREATE INDEX idx_booking_status ON public.booking_kamar USING btree (status)` | `database/schema.sql:46` |
| booking_kamar | idx_booking_tanggal | `CREATE INDEX idx_booking_tanggal ON public.booking_kamar USING btree (kode_rs, jenis_kamar, tanggal_masuk)` | `database/migrations/003_admin_core.up.sql:29` |
| booking_kamar | ix_booking_kamar_kode_rs | `CREATE INDEX ix_booking_kamar_kode_rs ON public.booking_kamar USING btree (kode_rs)` | `database/schema.sql:31` |
| booking_kamar | uq_booking_pasien_aktif | `CREATE UNIQUE INDEX uq_booking_pasien_aktif ON public.booking_kamar USING btree (kode_rs, jenis_kamar, lower((nama_pasien)::text), no_telp, tanggal_masuk) WHERE ((status)::text <> 'dibatalkan'::text)` | `database/migrations/003_admin_core.up.sql:39` |
| jadwal_konsultasi | idx_jadwal_rs_hari | `CREATE INDEX idx_jadwal_rs_hari ON public.jadwal_konsultasi USING btree (rs_id, hari)` | `database/migrations/003_admin_core.up.sql:133` |
| jadwal_konsultasi | jadwal_konsultasi_pkey | `CREATE UNIQUE INDEX jadwal_konsultasi_pkey ON public.jadwal_konsultasi USING btree (id)` | `database/migrations/003_admin_core.up.sql:119` |
| kabupaten_kota | kabupaten_kota_id_provinsi_nama_key | `CREATE UNIQUE INDEX kabupaten_kota_id_provinsi_nama_key ON public.kabupaten_kota USING btree (id_provinsi, nama)` | `database/schema.sql:7` |
| kabupaten_kota | kabupaten_kota_pkey | `CREATE UNIQUE INDEX kabupaten_kota_pkey ON public.kabupaten_kota USING btree (id)` | `database/schema.sql:7` |
| kuota_kamar | kuota_kamar_pkey | `CREATE UNIQUE INDEX kuota_kamar_pkey ON public.kuota_kamar USING btree (rs_id, jenis_kamar)` | `database/migrations/003_admin_core.up.sql:111` |
| provinsi | provinsi_nama_key | `CREATE UNIQUE INDEX provinsi_nama_key ON public.provinsi USING btree (nama)` | `database/schema.sql:3` |
| provinsi | provinsi_pkey | `CREATE UNIQUE INDEX provinsi_pkey ON public.provinsi USING btree (id)` | `database/schema.sql:3` |
| reservasi_konsultasi | idx_reservasi_jadwal | `CREATE INDEX idx_reservasi_jadwal ON public.reservasi_konsultasi USING btree (jadwal_id, tanggal)` | `database/migrations/003_admin_core.up.sql:150` |
| reservasi_konsultasi | reservasi_konsultasi_idempotency_key_key | `CREATE UNIQUE INDEX reservasi_konsultasi_idempotency_key_key ON public.reservasi_konsultasi USING btree (idempotency_key)` | `database/migrations/003_admin_core.up.sql:135` |
| reservasi_konsultasi | reservasi_konsultasi_kode_reservasi_key | `CREATE UNIQUE INDEX reservasi_konsultasi_kode_reservasi_key ON public.reservasi_konsultasi USING btree (kode_reservasi)` | `database/migrations/003_admin_core.up.sql:135` |
| reservasi_konsultasi | reservasi_konsultasi_pkey | `CREATE UNIQUE INDEX reservasi_konsultasi_pkey ON public.reservasi_konsultasi USING btree (id)` | `database/migrations/003_admin_core.up.sql:135` |
| reservasi_konsultasi | uq_reservasi_pasien_aktif | `CREATE UNIQUE INDEX uq_reservasi_pasien_aktif ON public.reservasi_konsultasi USING btree (jadwal_id, tanggal, no_telp) WHERE ((status)::text <> 'dibatalkan'::text)` | `database/migrations/003_admin_core.up.sql:151` |
| role_permissions | role_permissions_pkey | `CREATE UNIQUE INDEX role_permissions_pkey ON public.role_permissions USING btree (role_kode, permission)` | `database/migrations/003_admin_core.up.sql:63` |
| roles | roles_pkey | `CREATE UNIQUE INDEX roles_pkey ON public.roles USING btree (kode)` | `database/migrations/003_admin_core.up.sql:58` |
| rumah_sakit | rumah_sakit_kode_rs_key | `CREATE UNIQUE INDEX rumah_sakit_kode_rs_key ON public.rumah_sakit USING btree (kode_rs)` | `database/schema.sql:14` |
| rumah_sakit | rumah_sakit_pkey | `CREATE UNIQUE INDEX rumah_sakit_pkey ON public.rumah_sakit USING btree (id)` | `database/schema.sql:14` |
| schema_migrations | schema_migrations_pkey | `CREATE UNIQUE INDEX schema_migrations_pkey ON public.schema_migrations USING btree (version)` | `backend/app/database/migrate.py:55` |

## Objek dan pemakaian

| Nama objek | Jenis | Kegunaan / fitur | Lokasi implementasi |
| --- | --- | --- | --- |
| fn_hari_ini_wib | function (f) | Tanggal WIB untuk view okupansi | `database/migrations/003_admin_core.up.sql:173` |
| fn_kapasitas_kamar | function (f) | Kapasitas konfigurasi atau default 5 | `database/migrations/003_admin_core.up.sql:177` |
| fn_terisi_kamar | function (f) | Puncak okupansi harian; generate_series + LEFT JOIN + GROUP BY + MAX | `database/migrations/003_admin_core.up.sql:183` |
| fn_sisa_kamar | function (f) | Sisa kamar dengan batas minimum nol | `database/migrations/003_admin_core.up.sql:198` |
| sp_buat_booking | function (f) | Booking atomik; advisory lock, cek kapasitas, INSERT | `database/migrations/003_admin_core.up.sql:205` |
| fn_sisa_kuota_konsultasi | function (f) | Subquery COUNT reservasi aktif per sesi/tanggal | `database/migrations/003_admin_core.up.sql:222` |
| sp_buat_reservasi_konsultasi | function (f) | Reservasi atomik dan validasi sesi | `database/migrations/003_admin_core.up.sql:232` |
| fn_set_updated_at | function (f) | Timestamp perubahan | `database/migrations/003_admin_core.up.sql:264` |
| fn_audit | function (f) | Snapshot JSONB perubahan, tanpa password_hash | `database/migrations/003_admin_core.up.sql:267` |
| fn_booking_validasi | function (f) | Rentang tanggal dan larangan reaktivasi booking | `database/migrations/003_admin_core.up.sql:280` |
| fn_jadwal_validasi | function (f) | Pemeriksaan jadwal dokter tumpang tindih | `database/migrations/003_admin_core.up.sql:291` |
| v_ringkasan_booking_per_rs | view | Dashboard/kuota: backend/app/routers/admin.py | `database/migrations/003_admin_core.up.sql:347` |
| v_okupansi_kamar | view | Dashboard/kuota: backend/app/routers/admin.py | `database/migrations/003_admin_core.up.sql:355` |
| v_statistik_dashboard | view | Dashboard/kuota: backend/app/routers/admin.py | `database/migrations/003_admin_core.up.sql:361` |
| trg_booking_validasi | trigger | booking_kamar | `database/migrations/003_admin_core.up.sql:305` |
| trg_updated_booking | trigger | booking_kamar | `database/migrations/003_admin_core.up.sql:313` |
| trg_audit_booking | trigger | booking_kamar | `database/migrations/003_admin_core.up.sql:329` |
| trg_updated_admin | trigger | admin_users | `database/migrations/003_admin_core.up.sql:325` |
| trg_audit_admin | trigger | admin_users | `database/migrations/003_admin_core.up.sql:341` |
| trg_jadwal_validasi | trigger | jadwal_konsultasi | `database/migrations/003_admin_core.up.sql:309` |
| trg_updated_jadwal | trigger | jadwal_konsultasi | `database/migrations/003_admin_core.up.sql:319` |
| trg_audit_jadwal | trigger | jadwal_konsultasi | `database/migrations/003_admin_core.up.sql:335` |
| trg_updated_reservasi | trigger | reservasi_konsultasi | `database/migrations/003_admin_core.up.sql:322` |
| trg_audit_reservasi | trigger | reservasi_konsultasi | `database/migrations/003_admin_core.up.sql:338` |
| trg_updated_kuota | trigger | kuota_kamar | `database/migrations/003_admin_core.up.sql:316` |
| trg_audit_kuota | trigger | kuota_kamar | `database/migrations/003_admin_core.up.sql:332` |
| provinsi_id_seq | sequence | ID otomatis; bukan identity | `database/schema.sql:3` |
| kabupaten_kota_id_seq | sequence | ID otomatis; bukan identity | `database/schema.sql:7` |
| rumah_sakit_id_seq | sequence | ID otomatis; bukan identity | `database/schema.sql:14` |
| booking_kamar_id_seq | sequence | ID otomatis; bukan identity | `database/schema.sql:31` |
| admin_users_id_seq | sequence | ID otomatis; bukan identity | `database/migrations/003_admin_core.up.sql:69` |
| jadwal_konsultasi_id_seq | sequence | ID otomatis; bukan identity | `database/migrations/003_admin_core.up.sql:119` |
| reservasi_konsultasi_id_seq | sequence | ID otomatis; bukan identity | `database/migrations/003_admin_core.up.sql:135` |
| audit_log_id_seq | sequence | ID otomatis; bukan identity | `database/migrations/003_admin_core.up.sql:157` |

## Role, GRANT, REVOKE, migration, dan seed

Role aktual dan matriks hak efektif terdapat pada laporan transaksi/keamanan. Source membuat `carisehat_viewer NOLOGIN`, dengan SELECT pada tiga view. Role ini benar-benar ada. Tidak ditemukan REVOKE atau CREATE POLICY dalam SQL repository. Tidak ada procedure atau materialized view di katalog maupun DDL saat ini.

Migrasi tercatat: [{"version":"003_admin_core","applied_at":"2026-11-23 07:09:17.687549+00:00"}]. Runner hanya otomatis menjalankan nomor >=003, dengan session advisory lock dan satu transaksi per file. 001/002 merupakan jalur manual lama dan tidak aman diterapkan ulang sembarangan. Seed source: satu provinsi, tiga role, 26 permission; admin awal dibuat oleh `ensure_default_admin()` hanya bila tabel admin kosong. Runtime konsisten dengan jumlah itu, tetapi kesamaan jumlah tidak membuktikan identitas seluruh seed. Tidak ada seed SQL 206 rumah sakit.

Tabel ulasan, pasien, favorit, staging dan log pencarian tidak ada pada katalog saat audit; komentar starter atau pesan commit tidak membuktikan implementasi saat ini. Model ORM hanya mencakup empat tabel awal; DDL migrasi adalah sumber objek tambahan. `updated_at` booking nullable pada ORM, tetapi NOT NULL pada database aktif.

Bukti mentah: [MSBD_RUNTIME_EVIDENCE.json](MSBD_RUNTIME_EVIDENCE.json), [MSBD_RUNTIME_VERSIONS.json](MSBD_RUNTIME_VERSIONS.json).

