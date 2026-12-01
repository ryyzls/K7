# Transaksi dan Keamanan Database

Audit 26 November 2026 (Asia/Jakarta). HEAD `2228ce44dd5565d2719df0b6c371689610fe52dd`. Katalog dan hitungan berasal dari database aktif `carisehat.public`; snapshot inventaris memakai REPEATABLE READ, READ ONLY. Data pribadi dan kredensial tidak diekspor ke laporan.

## Mekanisme transaksi aktual

SQLAlchemy melakukan BEGIN implisit; `buat_booking()` menggabungkan ledger idempotency dan `SELECT sp_buat_booking(...)` sebelum COMMIT. Kegagalan DB memanggil ROLLBACK. `admin.tx()` membungkus mutasi, dan pembuatan booking admin memakai SAVEPOINT (`begin_nested`) untuk retry benturan kode. Isolation default server: READ COMMITTED; aplikasi tidak mengatur isolation eksplisit. Migrasi 001/002 memiliki BEGIN/COMMIT eksplisit; runner 003 commit/rollback melalui koneksi DBAPI.

`sp_buat_booking` mengambil `pg_advisory_xact_lock(hashtextextended(booking:RS:jenis,0))`, menghitung puncak okupansi dan INSERT. Kunci dilepas saat transaksi berakhir. Update booking admin memakai SELECT FOR UPDATE pada booking dan advisory lock tujuan bila tanggal/RS/kamar berubah. Konsultasi memakai advisory lock per jadwal/tanggal. Unique index parsial mencegah duplikat aktif berdasarkan key bisnis, bukan berdasarkan identitas pasien universal. Nomor telepon yang berbeda format atau nama berbeda dapat menghindari deteksi duplikat booking.

```sql
SELECT pg_advisory_xact_lock(hashtextextended('booking:' || p_rs || ':' || p_jenis, 0));
-- cek fn_sisa_kamar(...), kemudian INSERT dalam transaksi yang sama
```

Lokasi: `backend/app/routers/booking.py:141`, `backend/app/routers/admin.py:342`, `database/migrations/003_admin_core.up.sql:205`.

## Pengujian aman dan hasil

Database sintetis: `msbd_audit_1795674159348_test`, dibuat dari schema dump tanpa data utama. Dua koneksi independen menjalankan transaksi bersamaan; worker pertama memegang lock selama sekitar 0,7 detik untuk membuktikan worker kedua menunggu. Kondisi awal: kuota VIP 1, booking 0, RS sintetis, tanggal 2030-01-07. Tanpa serialisasi kedua permintaan dapat sama-sama melihat sisa 1.

| Uji | Hasil aktual | Kesimpulan |
| --- | --- | --- |
| Dua booking kamar terakhir | [{"worker":1,"result":"commit","seconds":0.706},{"worker":2,"result":"rollback","pgcode":"CS409","seconds":0.708}] | 1 commit, 1 rollback CS409; booking akhir 1, sisa 0 |
| Rollback setelah INSERT dan SELECT 1/0 | {"booking_absent":true,"audit_unchanged":true} | Booking dan audit trigger batal bersama transaksi; sequence dapat tetap maju |
| Admin menurunkan kapasitas | {"capacity":0,"occupied":1} | Celah terkonfirmasi: kapasitas 0 sementara terisi 1 |
| Reaktivasi reservasi dibatalkan | {"capacity":1,"active":2} | Celah terkonfirmasi: kuota 1 tetapi 2 reservasi aktif |
| Fingerprint database utama | true | Isi seluruh tabel dan metadata yang dibandingkan sama sebelum/sesudah pengujian |

Uji celah menjalankan SQL yang setara dengan mutasi endpoint admin, bukan uji HTTP end-to-end. Uji dua koneksi secara langsung membuktikan fungsi database pada isolation default, belum membuktikan seluruh variasi beban produksi. Pada akhir drill, database uji sengaja menyimpan 1 booking, kuota 0, satu jadwal, dan 2 reservasi aktif sebagai bukti sintetis. Database restore terpisah mempertahankan salinan data asli; tidak dipakai untuk race condition.

## Temuan yang perlu diperbaiki

1. **P0 — reaktivasi reservasi**: `update_reservasi()` langsung UPDATE status, tanpa cek kuota/lock konsultasi; tidak ada trigger pelindung seperti pada booking. Terbukti overbooking.
2. **P0 — perubahan kapasitas**: upsert kuota dan update jadwal tidak berbagi lock serta validasi kapasitas terhadap okupansi aktif. Pengurangan kuota di bawah beban terbukti pada kamar.
3. **P1 — konflik jadwal**: `fn_jadwal_validasi` memakai EXISTS tanpa exclusion constraint/serialisasi. Risiko dua INSERT jadwal bersamaan lolos pemeriksaan; belum diuji konkurensinya.
4. **P1 — jalur SQL langsung**: advisory lock bekerja bagi penulis yang ikut protokol. INSERT langsung oleh superuser dapat melewati pemeriksaan kuota stored function.
5. **P1 — periode rawat**: create API membatasi 365 hari, fungsi okupansi membatasi rentang; patch admin tidak menegakkan batas maksimum yang sama. Risiko periode lebih panjang terhitung sebagian; belum diuji.

## Pemeriksaan kegagalan NARA

`docs/NARA_3_IMPLEMENTATION_REPORT.md:107` melaporkan 6/7 test dan error mock booking. `tests/test_backend.py` memasang kegagalan pada `db.flush`, padahal implementasi sekarang memanggil `db.execute(...).scalar_one()` dan `db.get()`, bukan flush. Mock tidak bertipe masuk ke BookingResponse dan menyebabkan ValidationError sebelum COMMIT. Reproduksi audit: {"exception_type":"ValidationError","flush_calls":0,"rollback_calls":0}. Injeksi OperationalError pada db.execute: {"http_status":503,"rollback_calls":1,"commit_calls":0}. Jadi kegagalan test tersebut berasal dari fixture usang, bukan bukti kegagalan rollback DB. Test source tidak diubah. Ini tidak meniadakan celah aplikasi lain yang ditemukan.

## Role PostgreSQL aktual

| Role | LOGIN | SUPERUSER | CREATEDB | CREATEROLE | BYPASSRLS |
| --- | --- | --- | --- | --- | --- |
| carisehat_viewer | false | false | false | false | false |
| hospital_admin | true | true | true | true | true |
| phase1e_test_runtime | false | false | false | false | false |

Role bawaan PostgreSQL tetap tercatat pada JSON inventaris. `phase1e_test_runtime` juga ada, tetapi bukan login aplikasi saat audit. Berikut hak tabel/view efektif, berbeda dari sekadar daftar GRANT eksplisit.

| Role | Tabel/Objek | SELECT | INSERT | UPDATE | DELETE |
| --- | --- | --- | --- | --- | --- |
| carisehat_viewer | admin_sessions | false | false | false | false |
| carisehat_viewer | admin_users | false | false | false | false |
| carisehat_viewer | audit_log | false | false | false | false |
| carisehat_viewer | booking_idempotency | false | false | false | false |
| carisehat_viewer | booking_kamar | false | false | false | false |
| carisehat_viewer | jadwal_konsultasi | false | false | false | false |
| carisehat_viewer | kabupaten_kota | false | false | false | false |
| carisehat_viewer | kuota_kamar | false | false | false | false |
| carisehat_viewer | provinsi | false | false | false | false |
| carisehat_viewer | reservasi_konsultasi | false | false | false | false |
| carisehat_viewer | role_permissions | false | false | false | false |
| carisehat_viewer | roles | false | false | false | false |
| carisehat_viewer | rumah_sakit | false | false | false | false |
| carisehat_viewer | schema_migrations | false | false | false | false |
| carisehat_viewer | v_okupansi_kamar | true | false | false | false |
| carisehat_viewer | v_ringkasan_booking_per_rs | true | false | false | false |
| carisehat_viewer | v_statistik_dashboard | true | false | false | false |
| hospital_admin | admin_sessions | true | true | true | true |
| hospital_admin | admin_users | true | true | true | true |
| hospital_admin | audit_log | true | true | true | true |
| hospital_admin | booking_idempotency | true | true | true | true |
| hospital_admin | booking_kamar | true | true | true | true |
| hospital_admin | jadwal_konsultasi | true | true | true | true |
| hospital_admin | kabupaten_kota | true | true | true | true |
| hospital_admin | kuota_kamar | true | true | true | true |
| hospital_admin | provinsi | true | true | true | true |
| hospital_admin | reservasi_konsultasi | true | true | true | true |
| hospital_admin | role_permissions | true | true | true | true |
| hospital_admin | roles | true | true | true | true |
| hospital_admin | rumah_sakit | true | true | true | true |
| hospital_admin | schema_migrations | true | true | true | true |
| hospital_admin | v_okupansi_kamar | true | true | true | true |
| hospital_admin | v_ringkasan_booking_per_rs | true | true | true | true |
| hospital_admin | v_statistik_dashboard | true | true | true | true |
| phase1e_test_runtime | admin_sessions | false | false | false | false |
| phase1e_test_runtime | admin_users | false | false | false | false |
| phase1e_test_runtime | audit_log | false | false | false | false |
| phase1e_test_runtime | booking_idempotency | false | false | false | false |
| phase1e_test_runtime | booking_kamar | false | false | false | false |
| phase1e_test_runtime | jadwal_konsultasi | false | false | false | false |
| phase1e_test_runtime | kabupaten_kota | false | false | false | false |
| phase1e_test_runtime | kuota_kamar | false | false | false | false |
| phase1e_test_runtime | provinsi | false | false | false | false |
| phase1e_test_runtime | reservasi_konsultasi | false | false | false | false |
| phase1e_test_runtime | role_permissions | false | false | false | false |
| phase1e_test_runtime | roles | false | false | false | false |
| phase1e_test_runtime | rumah_sakit | false | false | false | false |
| phase1e_test_runtime | schema_migrations | false | false | false | false |
| phase1e_test_runtime | v_okupansi_kamar | false | false | false | false |
| phase1e_test_runtime | v_ringkasan_booking_per_rs | false | false | false | false |
| phase1e_test_runtime | v_statistik_dashboard | false | false | false | false |

GRANT eksplisit migrasi memberikan SELECT pada tiga view kepada `carisehat_viewer` (NOLOGIN); membership dan ACL aktual tersedia di JSON inventaris. Database ACL: `[{"datname":"carisehat","datacl":null}]`; schema ACL: `[{"nspname":"public","nspacl":"{pg_database_owner=UC/pg_database_owner,=U/pg_database_owner}"}]`. Tidak ditemukan REVOKE khusus di source. Tidak ada RLS/policy; jangan menyamakan role frontend/backend `superadmin/operator/viewer` dengan role PostgreSQL. Ketiganya adalah baris tabel RBAC; semua operasi backend memakai login PostgreSQL `hospital_admin`.

**P0: least privilege belum terpenuhi.** Login aplikasi adalah superuser dan pemilik seluruh tabel. Pisahkan role migrasi/pemilik dari login runtime terbatas; berikan hak minimum yang diperlukan dan atur EXECUTE function. Audit hanya memberi rekomendasi, tidak mengubah role/GRANT. Function aktif bukan SECURITY DEFINER.

## Autentikasi, SQL injection, kredensial, dan PII

Password admin memakai PBKDF2-HMAC-SHA256, 210.000 iterasi, salt acak 16 byte; token acak 32 byte disimpan sebagai hash SHA-256. Bearer session diperiksa bersama expiry dan status akun; `require_perm` memeriksa izin DB. Login gagal memakai increment atomik dan lock sementara. SQL router memakai bind parameter; fragmen SQL dinamis berasal dari konstanta source, bukan interpolasi langsung input pengguna. Tidak dilakukan penetration test lengkap.

Endpoint status booking memerlukan kode dan telepon atau kunci operator; telepon dalam URL query berpotensi tercatat di log. Kredensial Compose berasal dari environment/.env, tetapi source menyertakan fallback password admin/database yang diketahui publik; nilainya sengaja tidak ditulis di laporan. `.env` diabaikan Git dan tidak tercatat pada HEAD. Jangan memuat secret pada bukti, dump publik, maupun log. Backup disimpan pada folder `backups/` yang diabaikan Git, tetapi belum terenkripsi.

PII terdapat pada nama/telepon pasien, catatan rawat, keluhan konsultasi, nama dokter, identitas admin, serta salinannya di audit JSONB. `fn_audit` hanya menghapus password_hash, bukan PII lain. Diperlukan pembatasan akses audit, retensi dan perlindungan backup. Ini temuan teknis, bukan penilaian kepatuhan hukum.

Bukti eksekusi: [MSBD_TEST_EVIDENCE.json](MSBD_TEST_EVIDENCE.json); runner: [msbd_runtime_tests.py](msbd_runtime_tests.py).

