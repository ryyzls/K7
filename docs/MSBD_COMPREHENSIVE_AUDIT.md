# Audit Komprehensif MSBD CariSehat

Audit 26 November 2026 (Asia/Jakarta). HEAD `2228ce44dd5565d2719df0b6c371689610fe52dd`. Katalog dan hitungan berasal dari database aktif `carisehat.public`; snapshot inventaris memakai REPEATABLE READ, READ ONLY. Data pribadi dan kredensial tidak diekspor ke laporan.

## Ringkasan hasil

PostgreSQL 17.11 aktif dengan 14 tabel dan hanya satu booking. Tabel rumah_sakit kosong; endpoint kesehatan melaporkan 206 RS pada layanan RDF. Backup/restore berhasil dan pengujian booking serentak mempertahankan kuota. Dua celah operasional dikonfirmasi di database sintetis: penurunan kapasitas di bawah okupansi serta reaktivasi reservasi yang menyebabkan overbooking. Login aplikasi merupakan superuser.

Audit tidak mengubah source aplikasi, skema/data utama, UI atau dataset. Penulisan hanya berupa artefak audit, backup, dan dua database uji. Tidak dilakukan commit, push, reset, checkout atau penghapusan volume. Fingerprint data/objek utama sama sebelum/sesudah drill.

## Arsitektur dan tanggung jawab

React 18/Vite (frontend/package.json) → FastAPI → SQLAlchemy 2.1.8 / psycopg2 2.9.13 → PostgreSQL 17.11. PostgreSQL menyimpan transaksi booking, kuota, konsultasi, admin, RBAC dan audit. FastAPI juga mengakses Apache Jena Fuseki untuk katalog RDF; hospital_repo menyediakan pembacaan data semantik lokal. `rs_id`/`kode_rs` adalah ID penghubung aplikasi, bukan foreign key antar-storage. Tiga tabel wilayah/rumah_sakit legacy tetap ada, tetapi tidak menjadi bukti bahwa 206 RS disimpan di PostgreSQL.

## Docker Compose dan kesiapan README

`postgres:17` healthy; backend dan Fuseki running tanpa healthcheck. PostgreSQL dan Fuseki memiliki named volume persisten. Port service terikat loopback. Backend menunggu PostgreSQL service_healthy, tetapi Fuseki hanya service_started sehingga kesiapan query belum dijamin. Bind mount SQL read-only dimuat entrypoint hanya saat volume awal; migrasi >=003 dijalankan backend startup, lalu admin seed. Runner menangkap kegagalan migrasi dan berhenti pada file gagal; startup dapat tetap berjalan dengan fitur admin/kuota tidak siap.

README menyediakan .env dan docker compose up --build, tetapi belum merupakan bukti clean start. Bootstrap Fuseki mengunduh dependency jaringan; versi dependency Python memakai batas minimum tanpa lock. Frontend build dan migrasi legacy perlu diperiksa pada deployment bersih. Perintah README yang menghapus volume tidak dijalankan. Healthcheck aktif bukan bukti konsistensi seluruh fitur. Python .venv host tidak dapat dijalankan karena pyvenv.cfg hilang; audit memakai Python di backend aktif. CLI Docker tidak ditemukan, named pipe awalnya dibatasi sandbox dan berhasil diakses melalui eksekusi berizin.

## Gap analysis

*Dokumen rubric MSBD dosen asli tidak tersedia dalam berkas permintaan. Tabel berikut memakai persyaratan yang pengguna berikan; PANDUAN_TUGAS_KELOMPOK.md membahas Web Semantik, bukan bukti rubric MSBD resmi. Status Terpenuhi berarti bukti yang disebut tersedia, bukan jaminan bebas bug.

| Persyaratan dosen* | Status | Bukti | Kekurangan | Prioritas |
| --- | --- | --- | --- | --- |
| ERD aktual | Terpenuhi | Katalog 14 tabel, 7 FK; Mermaid + SVG | Tidak ada FK lintas PostgreSQL–RDF | P2 |
| Normalisasi | Terpenuhi | Analisis seluruh tabel pada kamus data | Denormalisasi reservasi.rs_id belum dijaga saat jadwal berubah | P1 |
| Advanced query | Terpenuhi | 5 query dieksekusi; 4 aplikasi, 1 tambahan | Data kuota/jadwal kosong; analisis ulasan tidak tersedia | P2 |
| Constraint/index/view/function/trigger | Terpenuhi | 42 constraint,31 index,3 view,11 function,12 trigger | Cakupan aturan bisnis belum menyeluruh | P1 |
| Stored procedure PostgreSQL | Belum tersedia | prokind=p berjumlah 0 | sp_* adalah function; bila dosen meminta procedure literal belum terpenuhi | P1 |
| Race condition booking | Terpenuhi | 2 transaksi: 1 commit, 1 CS409 | Bukan bukti semua jalur mutasi aman | P1 |
| Pencegahan overbooking keseluruhan | Parsial | Uji pengurangan kuota dan reaktivasi reservasi | Overbooking reaktivasi terkonfirmasi | P0 |
| Role dan least privilege | Parsial | Role viewer dan GRANT ada; login backend superuser | Pisahkan role runtime dari owner/migrator | P0 |
| Keamanan aplikasi | Parsial | Hash password/token, RBAC, bind SQL | Fallback kredensial; audit PII; backup belum terenkripsi | P0/P1 |
| RLS | Belum tersedia | 0 policy; rowsecurity=false seluruh tabel | Jika diwajibkan dosen, perlu implementasi terpisah | P2 |
| Backup dan restore | Terpenuhi | pg_dump/pg_restore + isi dan objek diperiksa | Belum cluster baru, off-host, penjadwalan aktif, atau Fuseki restore | P1 |
| Docker clean start | Belum diuji | Container aktif sehat; Compose ditelaah | Belum membangun deployment bersih terisolasi | P1 |
| Kontribusi | Terpenuhi | Riwayat commit reachable HEAD | Alias penulis belum dipetakan ke identitas anggota | P2 |

## Peta bukti

| Bagian | Dokumen |
| --- | --- |
| Inventaris | [MSBD_DATABASE_INVENTORY.md](MSBD_DATABASE_INVENTORY.md) |
| Desain | [MSBD_ERD.mmd](MSBD_ERD.mmd), [MSBD_ERD.svg](MSBD_ERD.svg), [MSBD_DATA_DICTIONARY.md](MSBD_DATA_DICTIONARY.md) |
| SQL | [MSBD_ADVANCED_QUERIES.sql](MSBD_ADVANCED_QUERIES.sql), [MSBD_QUERY_RESULTS.md](MSBD_QUERY_RESULTS.md) |
| Transaksi/keamanan | [MSBD_TRANSACTION_SECURITY_REPORT.md](MSBD_TRANSACTION_SECURITY_REPORT.md) |
| Pemulihan | [MSBD_BACKUP_RESTORE_REPORT.md](MSBD_BACKUP_RESTORE_REPORT.md) |
| Bahan laporan 12 halaman | [MSBD_REPORT_EVIDENCE.md](MSBD_REPORT_EVIDENCE.md) |

## Repository dan kontribusi

Remote: https://github.com/ryyzls/K7.git

HEAD: `2228ce44dd5565d2719df0b6c371689610fe52dd`. Status awal bersih. Berkas baru hasil audit belum di-commit; daftar akhir tersedia di MSBD_FINAL_GIT_STATUS.txt. Enam hash file runtime terpilih dibandingkan dengan workspace: seluruhnya cocok. Tidak dilakukan pemeriksaan hash seluruh source.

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

Hitungan berasal dari commit reachable HEAD, termasuk merge; bukan persentase kontribusi atau ukuran kualitas kerja. Nama alias berbeda tidak otomatis anggota berbeda. Riwayat lengkap tersedia pada [MSBD_REPOSITORY_EVIDENCE.json](MSBD_REPOSITORY_EVIDENCE.json). Pesan commit terkait fitur yang telah hilang tidak membuktikan keberadaan fitur sekarang.

