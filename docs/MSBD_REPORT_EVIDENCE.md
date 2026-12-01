# Bahan Laporan MSBD — CariSehat

Audit 26 November 2026 (Asia/Jakarta). HEAD `2228ce44dd5565d2719df0b6c371689610fe52dd`. Katalog dan hitungan berasal dari database aktif `carisehat.public`; snapshot inventaris memakai REPEATABLE READ, READ ONLY. Data pribadi dan kredensial tidak diekspor ke laporan.

Dokumen ini merupakan ringkasan bukti untuk laporan maksimum 12 halaman, bukan klaim jumlah halaman hasil render. Usulan alokasi: Pendahuluan 1, Desain 3, Implementasi 2, Transaksi/Keamanan 3, Backup/Restore 2, Penutup beserta lampiran ringkas 1 halaman. Bukti rinci disertakan sebagai tautan repository.

## 1. Pendahuluan

CariSehat memisahkan katalog semantik rumah sakit dan data transaksi. PostgreSQL mendukung pemesanan rawat inap, konsultasi, kuota, administrasi dan audit, sedangkan RDF/Fuseki mendukung katalog rumah sakit. Audit dilakukan terhadap commit `2228ce44dd5565d2719df0b6c371689610fe52dd` dan PostgreSQL aktif pada 26 November 2026. Metode: inspeksi source, katalog read-only, lima query agregat, transaksi paralel pada DB sintetis, dan backup/restore ke DB baru.

Endpoint /api/health melaporkan PostgreSQL dan Fuseki ok serta 206 RS. PostgreSQL justru berisi 0 baris rumah_sakit; angka 206 tidak boleh disebut jumlah rumah sakit relasional. Jumlah data kecil membatasi generalisasi kinerja dan analitik.

## 2. Desain Basis Data

Database carisehat, schema public, memiliki 14 tabel.

| Kelompok | Tabel dan baris aktual |
| --- | --- |
| Referensi | provinsi 1; kabupaten_kota 0; rumah_sakit 0 |
| Booking | booking_kamar 1; booking_idempotency 0; kuota_kamar 0 |
| Konsultasi | jadwal_konsultasi 0; reservasi_konsultasi 0 |
| Keamanan | roles 3; role_permissions 26; admin_users 1; admin_sessions 0 |
| Pendukung | audit_log 1; schema_migrations 1 |

Gunakan [ERD SVG](MSBD_ERD.svg) atau [Mermaid](MSBD_ERD.mmd). Terdapat tujuh FK: provinsi→kabupaten_kota→rumah_sakit, roles→role_permissions dan admin_users→admin_sessions, booking_kamar→booking_idempotency, serta jadwal_konsultasi→reservasi_konsultasi. Relasi induk ke anak 1:0..N; booking_id ledger nullable sehingga satu ledger dapat belum menunjuk booking dalam transaksi. kuota_kamar/audit_log/schema_migrations tidak memiliki FK.

Key dan pemisahan role/permission mendukung normalisasi. Tabel utama umumnya memenuhi 3NF berdasarkan FD yang diketahui; pengecualian: nama_rs legacy pada booking, rs_id redundan pada reservasi, dan snapshot JSONB audit. Jadwal dokter belum memiliki entitas master dokter sehingga klaim 3NF bergantung asumsi FD spesialisasi. Denormalisasi reservasi mempercepat akses RS tetapi dapat tidak konsisten jika jadwal dipindah RS. Kamus seluruh kolom dan analisis per tabel: [MSBD_DATA_DICTIONARY.md](MSBD_DATA_DICTIONARY.md).

## 3. Implementasi

Alur: React/Vite → FastAPI → SQLAlchemy 2.1.8 + psycopg2 2.9.13 → PostgreSQL 17.11. Schema awal berasal database/schema.sql; migrasi 003_admin_core tercatat aktif. Ada 42 constraint, 31 index, 3 view, 11 function, 12 trigger, 8 sequence, tanpa materialized view, identity, atau procedure PostgreSQL. Nama sp_buat_booking/sp_buat_reservasi_konsultasi tidak mengubah fakta bahwa keduanya function RETURNS integer, dipanggil melalui SELECT.

Lima query dan hasil aktual: Q1 rekap booking RS menghasilkan 1 baris (rs-042: total 1, menunggu 1); Q2 jenis kamar aktif menghasilkan 1 baris (Kelas I:1); Q3 dashboard menghasilkan 1 baris (total booking 1, admin aktif 1, lainnya sesuai JSON); Q4 okupansi konfigurasi menghasilkan 0 baris; Q5 ranking konsultasi menghasilkan 0 baris. Q1–Q4 dipakai dashboard; Q5 adalah tambahan audit berbasis CTE, LEFT JOIN dan DENSE_RANK. Definisi view mencakup agregasi FILTER, subquery serta fungsi okupansi generate_series/LEFT JOIN/GROUP BY/MAX. Tidak tersedia tabel ulasan. SQL lengkap dan output: [MSBD_QUERY_RESULTS.md](MSBD_QUERY_RESULTS.md).

Compose memiliki PostgreSQL/Fuseki volume persisten dan healthcheck hanya untuk PostgreSQL. Startup memakai migrasi otomatis; clean deployment dari nol belum diuji.

## 4. Transaksi dan Keamanan

Isolation default READ COMMITTED. Stored function booking memakai advisory transaction lock per RS/jenis, validasi sisa kapasitas dan INSERT dalam transaksi yang sama. Ledger idempotency dan unique index parsial melindungi request berulang/duplikat aktif. Backend melakukan commit atau rollback; update booking memakai SELECT FOR UPDATE.

Dua transaksi untuk kapasitas satu: worker pertama commit, worker kedua menunggu lalu rollback SQLSTATE CS409. Kondisi akhir booking 1, sisa 0. Forced failure setelah INSERT membatalkan booking dan audit. Fingerprint database utama tetap sama. Kegagalan test NARA direproduksi: fixture menginjeksikan error pada flush yang tidak dipanggil; Mock menyebabkan ValidationError. Injeksi pada execute membuktikan HTTP 503 dan satu rollback.

Dua celah nyata ditemukan pada DB sintetis: kapasitas dapat diturunkan ke 0 meski okupansi 1; reservasi dibatalkan dapat diaktifkan kembali sehingga kuota 1 berisi 2 reservasi aktif. Perbaikan prioritas: semua perubahan kuota/status harus mengikuti lock dan validasi kapasitas yang sama. Konflik jadwal serentak masih berisiko menurut inspeksi source dan belum diuji.

PostgreSQL memiliki role carisehat_viewer NOLOGIN dengan SELECT pada tiga view, hospital_admin superuser, dan phase1e_test_runtime NOLOGIN. Role aplikasi superadmin/operator/viewer bukan login PostgreSQL. Backend memakai superuser sehingga least privilege belum terpenuhi; seluruh tabel tanpa RLS. Password admin di-hash PBKDF2-HMAC-SHA256 (210.000 iterasi, salt acak), token sesi disimpan sebagai SHA-256, otorisasi melalui permission DB, dan SQL menggunakan bind parameter. PII meliputi identitas/kontak pasien dan data kesehatan, termasuk audit JSONB; nilai individu tidak disertakan.

Matriks privileges dan bukti: [MSBD_TRANSACTION_SECURITY_REPORT.md](MSBD_TRANSACTION_SECURITY_REPORT.md).

## 5. Pencadangan dan Pemulihan

Backup aktual memakai pg_dump -Fc, ukuran 54904 byte; durasi 0.210 detik. pg_restore ke database uji baru selesai 0.161 detik. Durasi termasuk overhead Docker exec, bukan ukuran RTO menyeluruh. Tabel sebelum/sesudah 14, jumlah baris setiap tabel dan digest isinya sama. Trigger/function/index dan sequence cocok; 42 constraint tervalidasi, 3 view menghasilkan hasil sama. Cast ARRAY direpresentasikan berbeda pada enam CHECK dan satu view setelah restore; selisih teks dan verifikasi tambahan dilaporkan terbuka.

Backup tidak memuat definisi role cluster, dan restore Fuseki/off-host belum diuji. Target usulan untuk simulasi: RPO 24 jam, RTO 30 menit. Untuk operasional nyata, usulan RPO 15 menit memerlukan WAL/PITR, dan RTO 60 menit harus diuji menyeluruh. Target ini bukan hasil pengukuran atau jaminan.

Perintah, waktu, hash backup dan verifikasi: [MSBD_BACKUP_RESTORE_REPORT.md](MSBD_BACKUP_RESTORE_REPORT.md).

## 6. Penutup

Implementasi menyediakan bukti PostgreSQL yang substansial: constraint, view, stored function, trigger, transaksi, RBAC aplikasi dan backup/restore. Kesiapan belum penuh karena superuser runtime, celah mutasi kuota/status, absence procedure literal, serta belum ada clean-start/cluster recovery drill. Prioritas tindak lanjut adalah memperbaiki dua celah yang terbukti dan memisahkan privilege runtime; perubahan tersebut tidak dilakukan dalam audit.

## Lampiran ringkas

Repository: https://github.com/ryyzls/K7.git

Commit: `2228ce44dd5565d2719df0b6c371689610fe52dd`. Working tree awal bersih; hasil audit belum di-commit. Bukti kontribusi (jumlah commit reachable HEAD; bukan persentase):

```text
25	Muhammad Lukman Toro
    13	Dennis Pamungkas
     4	abdullahzufar2107-droid
     2	Reynald
     2	Rizal
     2	juda-rgb
     2	ryyzls
     1	Copilot
```

Riwayat commit penuh: [MSBD_REPOSITORY_EVIDENCE.json](MSBD_REPOSITORY_EVIDENCE.json). Alias belum dipetakan ke identitas resmi anggota.

**Pengungkapan AI:** audit ini disusun dengan bantuan OpenAI Codex untuk inspeksi source, eksekusi katalog/query, penyusunan runner uji, dan dokumentasi. Riwayat Git juga memuat satu author bernama Copilot, tetapi nama author saja tidak membuktikan cakupan penggunaan AI sebelumnya. Model, prompt, dan persentase kontribusi AI pada pengembangan lama tidak dapat ditentukan dari bukti yang tersedia. Kelompok perlu meninjau fakta dan melengkapi pengungkapan berdasarkan catatan mereka sendiri.

