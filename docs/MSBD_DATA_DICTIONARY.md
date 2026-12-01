# Kamus Data dan Normalisasi

Audit 26 November 2026 (Asia/Jakarta). HEAD `2228ce44dd5565d2719df0b6c371689610fe52dd`. Katalog dan hitungan berasal dari database aktif `carisehat.public`; snapshot inventaris memakai REPEATABLE READ, READ ONLY. Data pribadi dan kredensial tidak diekspor ke laporan.

Definisi kolom dari information_schema database aktif. PK/UNIQUE/FK/CHECK tabel lengkap dicantumkan pada inventaris; nama constraint pada kolom di bawah mengacu ke inventaris tersebut.

| Nama tabel | Kolom | Tipe data | Constraint | Keterangan |
| --- | --- | --- | --- | --- |
| admin_sessions | token_hash | character(64) | NOT NULL; admin_sessions_pkey | Hash sesi SHA-256; tidak ditampilkan |
| admin_sessions | user_id | integer | NOT NULL; admin_sessions_user_id_fkey | Hash sesi admin |
| admin_sessions | created_at | timestamp with time zone | NOT NULL; DEFAULT now() | Hash sesi admin |
| admin_sessions | expires_at | timestamp with time zone | NOT NULL | Hash sesi admin |
| admin_users | id | integer | NOT NULL; DEFAULT nextval('admin_users_id_seq'::regclass); admin_users_pkey | Akun admin dan status login |
| admin_users | username | character varying(50) | NOT NULL; admin_users_username_check; admin_users_username_key | Akun admin dan status login |
| admin_users | password_hash | text | NOT NULL | Hash PBKDF2; tidak ditampilkan |
| admin_users | nama_lengkap | character varying(100) | NOT NULL | Akun admin dan status login |
| admin_users | role_kode | character varying(30) | NOT NULL; admin_users_role_kode_fkey | Akun admin dan status login |
| admin_users | aktif | boolean | NOT NULL; DEFAULT true | Akun admin dan status login |
| admin_users | failed_attempts | integer | NOT NULL; DEFAULT 0 | Akun admin dan status login |
| admin_users | locked_until | timestamp with time zone | NULL diizinkan | Akun admin dan status login |
| admin_users | last_login | timestamp with time zone | NULL diizinkan | Akun admin dan status login |
| admin_users | created_at | timestamp with time zone | NOT NULL; DEFAULT now() | Akun admin dan status login |
| admin_users | updated_at | timestamp with time zone | NOT NULL; DEFAULT now() | Akun admin dan status login |
| audit_log | id | bigint | NOT NULL; DEFAULT nextval('audit_log_id_seq'::regclass); audit_log_pkey | Snapshot perubahan oleh trigger |
| audit_log | waktu | timestamp with time zone | NOT NULL; DEFAULT now() | Snapshot perubahan oleh trigger |
| audit_log | aktor | character varying(50) | NULL diizinkan | Snapshot perubahan oleh trigger |
| audit_log | aksi | character varying(10) | NOT NULL | Snapshot perubahan oleh trigger |
| audit_log | tabel | character varying(50) | NOT NULL | Snapshot perubahan oleh trigger |
| audit_log | record_id | text | NULL diizinkan | Snapshot perubahan oleh trigger |
| audit_log | data_lama | jsonb | NULL diizinkan | Snapshot JSONB sebelum perubahan; berpotensi PII |
| audit_log | data_baru | jsonb | NULL diizinkan | Snapshot JSONB setelah perubahan; berpotensi PII |
| booking_idempotency | scope | character varying(32) | NOT NULL; booking_idempotency_pkey | Ledger idempotency booking |
| booking_idempotency | key_hash | character(64) | NOT NULL; booking_idempotency_pkey | Ledger idempotency booking |
| booking_idempotency | payload_hash | character(64) | NOT NULL | Ledger idempotency booking |
| booking_idempotency | booking_id | integer | NULL diizinkan; booking_idempotency_booking_id_fkey | Ledger idempotency booking |
| booking_kamar | id | integer | NOT NULL; DEFAULT nextval('booking_kamar_id_seq'::regclass); booking_kamar_pkey | Booking rawat inap |
| booking_kamar | kode_booking | character varying(20) | NOT NULL; booking_kamar_kode_booking_key | Booking rawat inap |
| booking_kamar | kode_rs | character varying(20) | NOT NULL | ID penghubung RDF; bukan FK ke rumah_sakit |
| booking_kamar | nama_rs | character varying(200) | NULL diizinkan | Legacy nullable; nama terbaru berasal dari RDF |
| booking_kamar | nama_pasien | character varying(100) | NOT NULL | Data pribadi |
| booking_kamar | no_telp | character varying(20) | NOT NULL | Data pribadi |
| booking_kamar | tanggal_masuk | date | NOT NULL | Booking rawat inap |
| booking_kamar | tanggal_keluar | date | NULL diizinkan | Booking rawat inap |
| booking_kamar | jenis_kamar | character varying(30) | NOT NULL; booking_kamar_jenis_kamar_check | Booking rawat inap |
| booking_kamar | catatan | character varying | NULL diizinkan | Dapat memuat informasi kesehatan |
| booking_kamar | status | character varying(15) | NOT NULL; DEFAULT 'menunggu'::character varying; booking_kamar_status_check | Booking rawat inap |
| booking_kamar | created_at | timestamp with time zone | NOT NULL; DEFAULT now() | Booking rawat inap |
| booking_kamar | updated_at | timestamp with time zone | NOT NULL; DEFAULT now() | Booking rawat inap |
| jadwal_konsultasi | id | integer | NOT NULL; DEFAULT nextval('jadwal_konsultasi_id_seq'::regclass); jadwal_konsultasi_pkey | Jadwal dokter dan kuota sesi |
| jadwal_konsultasi | rs_id | character varying(20) | NOT NULL | ID penghubung RDF; bukan FK ke rumah_sakit |
| jadwal_konsultasi | nama_dokter | character varying(120) | NOT NULL | Jadwal dokter dan kuota sesi |
| jadwal_konsultasi | spesialisasi | character varying(80) | NOT NULL | Jadwal dokter dan kuota sesi |
| jadwal_konsultasi | hari | smallint | NOT NULL; jadwal_konsultasi_hari_check | Jadwal dokter dan kuota sesi |
| jadwal_konsultasi | jam_mulai | time without time zone | NOT NULL; jadwal_konsultasi_check | Jadwal dokter dan kuota sesi |
| jadwal_konsultasi | jam_selesai | time without time zone | NOT NULL; jadwal_konsultasi_check | Jadwal dokter dan kuota sesi |
| jadwal_konsultasi | kuota_per_sesi | integer | NOT NULL; DEFAULT 10; jadwal_konsultasi_kuota_per_sesi_check | Jadwal dokter dan kuota sesi |
| jadwal_konsultasi | aktif | boolean | NOT NULL; DEFAULT true | Jadwal dokter dan kuota sesi |
| jadwal_konsultasi | created_at | timestamp with time zone | NOT NULL; DEFAULT now() | Jadwal dokter dan kuota sesi |
| jadwal_konsultasi | updated_at | timestamp with time zone | NOT NULL; DEFAULT now() | Jadwal dokter dan kuota sesi |
| kabupaten_kota | id | integer | NOT NULL; DEFAULT nextval('kabupaten_kota_id_seq'::regclass); kabupaten_kota_id_provinsi_fkey; kabupaten_kota_pkey | Referensi wilayah relasional |
| kabupaten_kota | id_provinsi | integer | NOT NULL; kabupaten_kota_id_provinsi_fkey; kabupaten_kota_id_provinsi_nama_key | Referensi wilayah relasional |
| kabupaten_kota | nama | character varying(100) | NOT NULL; kabupaten_kota_id_provinsi_nama_key | Referensi wilayah relasional |
| kabupaten_kota | jenis | character varying(10) | NOT NULL; kabupaten_kota_jenis_check | Referensi wilayah relasional |
| kuota_kamar | rs_id | character varying(20) | NOT NULL; kuota_kamar_pkey | ID penghubung RDF; bukan FK ke rumah_sakit |
| kuota_kamar | jenis_kamar | character varying(30) | NOT NULL; kuota_kamar_jenis_kamar_check; kuota_kamar_pkey | Kapasitas per RS dan jenis kamar |
| kuota_kamar | kapasitas | integer | NOT NULL; kuota_kamar_kapasitas_check | Kapasitas per RS dan jenis kamar |
| kuota_kamar | updated_at | timestamp with time zone | NOT NULL; DEFAULT now() | Kapasitas per RS dan jenis kamar |
| provinsi | id | integer | NOT NULL; DEFAULT nextval('provinsi_id_seq'::regclass); provinsi_pkey | Referensi provinsi; seed Sumatera Utara |
| provinsi | nama | character varying(100) | NOT NULL; provinsi_nama_key | Referensi provinsi; seed Sumatera Utara |
| reservasi_konsultasi | id | integer | NOT NULL; DEFAULT nextval('reservasi_konsultasi_id_seq'::regclass); reservasi_konsultasi_jadwal_id_fkey; reservasi_konsultasi_pkey | Reservasi pasien |
| reservasi_konsultasi | kode_reservasi | character varying(24) | NOT NULL; reservasi_konsultasi_kode_reservasi_key | Reservasi pasien |
| reservasi_konsultasi | jadwal_id | integer | NOT NULL; reservasi_konsultasi_jadwal_id_fkey | Reservasi pasien |
| reservasi_konsultasi | rs_id | character varying(20) | NOT NULL | ID penghubung RDF; bukan FK ke rumah_sakit |
| reservasi_konsultasi | nama_pasien | character varying(100) | NOT NULL | Data pribadi |
| reservasi_konsultasi | no_telp | character varying(20) | NOT NULL | Data pribadi |
| reservasi_konsultasi | tanggal | date | NOT NULL | Reservasi pasien |
| reservasi_konsultasi | keluhan | text | NULL diizinkan | Informasi kesehatan |
| reservasi_konsultasi | status | character varying(15) | NOT NULL; DEFAULT 'menunggu'::character varying; reservasi_konsultasi_status_check | Reservasi pasien |
| reservasi_konsultasi | idempotency_key | character varying(64) | NULL diizinkan; reservasi_konsultasi_idempotency_key_key | Reservasi pasien |
| reservasi_konsultasi | created_at | timestamp with time zone | NOT NULL; DEFAULT now() | Reservasi pasien |
| reservasi_konsultasi | updated_at | timestamp with time zone | NOT NULL; DEFAULT now() | Reservasi pasien |
| role_permissions | role_kode | character varying(30) | NOT NULL; role_permissions_pkey; role_permissions_role_kode_fkey | Izin per role aplikasi |
| role_permissions | permission | character varying(50) | NOT NULL; role_permissions_pkey | Izin per role aplikasi |
| roles | kode | character varying(30) | NOT NULL; roles_pkey | Role aplikasi |
| roles | deskripsi | text | NOT NULL | Role aplikasi |
| rumah_sakit | id | integer | NOT NULL; DEFAULT nextval('rumah_sakit_id_seq'::regclass); rumah_sakit_id_kabkota_fkey; rumah_sakit_pkey | Master relasional legacy; kosong |
| rumah_sakit | kode_rs | character varying(20) | NOT NULL; rumah_sakit_kode_rs_key | Kode master relasional |
| rumah_sakit | id_kabkota | integer | NOT NULL; rumah_sakit_id_kabkota_fkey | Master relasional legacy; kosong |
| rumah_sakit | nama | character varying(200) | NOT NULL | Master relasional legacy; kosong |
| rumah_sakit | jenis | character varying(20) | NOT NULL; rumah_sakit_jenis_check | Master relasional legacy; kosong |
| rumah_sakit | kelas | character(1) | NULL diizinkan; rumah_sakit_kelas_check | Master relasional legacy; kosong |
| rumah_sakit | alamat | text | NULL diizinkan | Master relasional legacy; kosong |
| rumah_sakit | telepon | character varying(30) | NULL diizinkan | Master relasional legacy; kosong |
| rumah_sakit | website | character varying(255) | NULL diizinkan | Master relasional legacy; kosong |
| rumah_sakit | latitude | numeric(10,7) | NULL diizinkan; rumah_sakit_latitude_check | Master relasional legacy; kosong |
| rumah_sakit | longitude | numeric(10,7) | NULL diizinkan; rumah_sakit_longitude_check | Master relasional legacy; kosong |
| rumah_sakit | status | character varying(10) | NOT NULL; DEFAULT 'aktif'::character varying | Master relasional legacy; kosong |
| schema_migrations | version | text | NOT NULL; schema_migrations_pkey | Riwayat migrasi otomatis |
| schema_migrations | applied_at | timestamp with time zone | NOT NULL; DEFAULT now() | Riwayat migrasi otomatis |

## Analisis per tabel

Analisis memakai ketergantungan fungsional (FD) yang dapat diturunkan dari key dan aturan source; bukan pembuktian seluruh aturan domain yang tidak didokumentasikan.

| Tabel | FD utama | Penilaian 1NF–3NF |
| --- | --- | --- |
| provinsi | id → nama; nama unik | 1NF: atribut skalar; 2NF: key tunggal; 3NF: tanpa dependensi transitif yang teridentifikasi. |
| kabupaten_kota | id → id_provinsi,nama,jenis; (id_provinsi,nama) unik | 1NF; seluruh atribut bergantung pada key; provinsi dipisah sehingga tidak menggandakan nama provinsi. 3NF berdasarkan FD yang diketahui. |
| rumah_sakit | id / kode_rs → atribut RS | 1NF/2NF; referensi wilayah dipisahkan. 3NF berdasarkan FD yang diketahui; tabel kosong dan tidak menjadi katalog RS aplikasi. |
| booking_kamar | id / kode_booking → transaksi | 1NF/2NF. nama_rs legacy berpotensi dependensi transitif kode_rs → nama_rs sehingga bukan 3NF ketat bila nama adalah master. Penulisan baru tidak mengisinya; baca mengutamakan RDF. Nama/telepon pasien merupakan snapshot transaksi, bukan master pasien. |
| booking_idempotency | (scope,key_hash) → payload_hash,booking_id | 1NF/2NF/3NF: payload dan hasil bergantung pada pasangan kunci; booking_id nullable saat reservasi kunci dalam transaksi. |
| roles | kode → deskripsi | 1NF/2NF/3NF; deskripsi role tidak diulang pada akun. |
| role_permissions | (role_kode,permission) | Tabel penghubung dengan key gabungan tanpa atribut non-key; 1NF hingga 3NF. |
| admin_users | id / username → atribut akun | 1NF/2NF/3NF dengan role terpisah. Username unik case-sensitive sedangkan login lower(username): potensi ambiguitas kasus huruf, bukan pelanggaran 3NF. |
| admin_sessions | token_hash → user_id,created_at,expires_at | 1NF/2NF/3NF; detail akun disimpan pada admin_users. |
| kuota_kamar | (rs_id,jenis_kamar) → kapasitas,updated_at | 1NF/2NF/3NF: kapasitas bergantung pada seluruh key; tidak mengulang deskripsi rumah sakit. |
| jadwal_konsultasi | id → dokter,spesialisasi,sesi,kuota | 1NF/2NF. 3NF bersyarat: bila dokter → spesialisasi merupakan aturan bisnis, spesialisasi berulang dan perlu entitas dokter. Saat ini nama dokter bukan identitas unik; FD itu tidak ditegakkan. |
| reservasi_konsultasi | id / kode_reservasi → jadwal_id,rs_id,...; jadwal_id → rs_id | 1NF/2NF tetapi denormalisasi terhadap 3NF karena rs_id disalin dari jadwal. Memudahkan filter dan snapshot, berisiko basi bila rs_id jadwal diubah; tidak ada trigger sinkronisasi. |
| audit_log | id → waktu,aktor,aksi,tabel,record_id,snapshot | Key tunggal, metadata bergantung pada id; JSONB sengaja menyimpan snapshot terstruktur, sehingga bukan model atribut atomik 1NF klasik untuk isi dokumen. Jangan mengklaim seluruh isi JSONB ternormalisasi 3NF. |
| schema_migrations | version → applied_at | 1NF/2NF/3NF; satu waktu penerapan per versi. |

## Pengendalian denormalisasi

`nama_rs` dipertahankan untuk kompatibilitas data lama; backend mengambil nama RDF saat baca. `reservasi_konsultasi.rs_id` diisi stored function saat INSERT tetapi tidak dijaga ketika admin mengubah RS jadwal: usulan perbaikan adalah melarang pemindahan jadwal yang sudah digunakan atau menetapkan kebijakan snapshot eksplisit. Audit JSONB mempertahankan riwayat setelah data operasional berubah; biaya penyimpanan dan PII harus dikelola melalui retensi serta pembatasan akses. Tidak ada perbaikan skema dilakukan dalam audit.

