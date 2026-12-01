# Backup dan Restore

Audit 26 November 2026 (Asia/Jakarta). HEAD `2228ce44dd5565d2719df0b6c371689610fe52dd`. Katalog dan hitungan berasal dari database aktif `carisehat.public`; snapshot inventaris memakai REPEATABLE READ, READ ONLY. Data pribadi dan kredensial tidak diekspor ke laporan.

## Mekanisme repository

`scripts/backup_db.sh` membuat SQL plain terkompresi gzip dengan --no-owner --clean --if-exists, arsip file RDF, validasi gzip, dan retensi 14 hari. Cron hanya contoh komentar; jadwal aktif belum dibuktikan. `scripts/backup_db.ps1` menggunakan dump/gzip dalam container; tidak sekuat Bash dalam pemeriksaan exit code pipeline. Arsip file semantic bukan bukti backup seluruh state TDB2 Fuseki.

`scripts/restore_db.sh` menarget database utama dari .env secara default dan memakai dump berisi DROP. Skrip itu **tidak dijalankan** pada audit ini.

## Drill aktual

Backup custom dibuat dengan pg_dump dalam container postgres; restore hanya ke database baru dari template0.

```bash
# Di container postgres; variabel disediakan environment container, tanpa mencetak secret
pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f /tmp/msbd_audit_1795674159348.dump
createdb -U "$POSTGRES_USER" -T template0 msbd_audit_1795674159348_restore
pg_restore -U "$POSTGRES_USER" -d msbd_audit_1795674159348_restore --exit-on-error --single-transaction /tmp/msbd_audit_1795674159348.dump
```

| Pengukuran | Hasil |
| --- | --- |
| Format | Custom archive PGDMP (-Fc) |
| Ukuran | 54904 byte |
| Durasi backup | 0.210 detik |
| Durasi restore | 0.161 detik |
| Cakupan waktu | Wall-clock panggilan Docker exec; termasuk overhead transport, tidak termasuk pembuatan DB |
| Tabel sebelum / sesudah | 14 / 14 |
| Isi semua tabel | Sama berdasarkan digest privat di memori; nilai pasien tidak dicetak |
| Constraint | 42 / 42 tervalidasi; invalid status ditolak SQLSTATE 23514 |
| View | 3; ketiga hasil SELECT sama |
| Trigger / function / index / sequence | 12 / 11 / 31 / 8; definisi trigger/function/index dan nilai sequence sama |
| Status | Backup dan restore berhasil; keterbatasan perbandingan teks dijelaskan di bawah |
| File lokal | `backups/msbd_audit_1795674159348.dump` (gitignored) |
| SHA-256 | c3c85d08f68de30d7fbd33b433ffaf1aad9c450c9c8097afd67ab9ecc15bb121 |

| Tabel | Sebelum | Sesudah |
| --- | --- | --- |
| admin_sessions | 0 | 0 |
| admin_users | 1 | 1 |
| audit_log | 1 | 1 |
| booking_idempotency | 0 | 0 |
| booking_kamar | 1 | 1 |
| jadwal_konsultasi | 0 | 0 |
| kabupaten_kota | 0 | 0 |
| kuota_kamar | 0 | 0 |
| provinsi | 1 | 1 |
| reservasi_konsultasi | 0 | 0 |
| role_permissions | 26 | 26 |
| roles | 3 | 3 |
| rumah_sakit | 0 | 0 |
| schema_migrations | 1 | 1 |

Perbandingan string mentah menemukan perbedaan pada enam CHECK berbasis ARRAY dan satu definisi view: cast seluruh array menjadi text[] di sumber direkonstruksi menjadi cast tiap elemen ke text saat restore. Karena itu `object_comparison.constraints/views` bernilai false pada bukti mentah, bukan disembunyikan menjadi true. Tinjauan definisi menunjukkan daftar nilai yang sama; jumlah/validasi constraint sama, uji nilai status ilegal gagal sesuai harapan, dan hasil ketiga view sama. Ini bukan pembuktian ekuivalensi formal semua ekspresi. Tidak ada procedure atau materialized view untuk diverifikasi.

Dump satu database tidak mencakup definisi role cluster. Restore berhasil pada cluster yang sama dengan role yang sudah tersedia; pemulihan ke cluster baru perlu prosedur role/ownership terpisah. Tidak ada pengujian kehilangan host atau pemulihan Fuseki. Database restore `msbd_audit_1795674159348_restore` dan database sintetis `msbd_audit_1795674159348_test` sengaja dipertahankan untuk pemeriksaan; tidak ada database utama/volume dihapus. File /tmp di container bersifat sementara; salinan lokal tersedia pada backups.

## Target usulan, bukan SLA terukur

Untuk simulasi tugas: RPO ≤24 jam dengan backup harian terverifikasi dan RTO ≤30 menit termasuk restore PostgreSQL, konfigurasi, RDF/Fuseki dan pemeriksaan aplikasi. Untuk layanan booking nyata: usulan RPO ≤15 menit memakai strategi WAL/PITR dan salinan off-host; RTO ≤60 menit yang harus dibuktikan melalui drill menyeluruh. Cadangan harian saja tidak memenuhi RPO 15 menit. Durasi subdetik pada database kecil ini bukan RTO produksi.

## Perintah Git Bash untuk verifikasi manual

CLI Docker tidak ada di PATH lingkungan audit, tetapi Docker Engine dapat diakses melalui named pipe dengan izin eksekusi. Perintah berikut dapat dijalankan pada Git Bash yang memiliki docker CLI.

```bash
set -euo pipefail
docker compose ps
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT version(), current_database();"'
# Nama unik mencegah menimpa database; createdb gagal jika nama sudah ada.
TEST_DB="msbd_restore_$(date +%Y%m%d_%H%M%S)"
docker compose exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" -T template0 "$1"' sh "$TEST_DB"
# Stream custom dump; target hanya database uji yang baru dibuat.
docker compose exec -T postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d "$1" --exit-on-error --single-transaction' sh "$TEST_DB" < backups/msbd_audit_1795674159348.dump
```

Bukti: [MSBD_BACKUP_EVIDENCE.json](MSBD_BACKUP_EVIDENCE.json), [MSBD_RESTORE_CHECK.json](MSBD_RESTORE_CHECK.json), [MSBD_TEST_EVIDENCE.json](MSBD_TEST_EVIDENCE.json).

