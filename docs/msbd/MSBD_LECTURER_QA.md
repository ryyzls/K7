# Simulasi Tanya Jawab Dosen Penguji MSBD (22 Pertanyaan + Jawaban Teknis)

1. **Mengapa menggunakan PostgreSQL?**  
   Karena data pemesanan kamar, antrean poliklinik, akun pasien, RBAC, dan audit log membutuhkan transaksi ACID, foreign key, constraint CHECK, serta locking konkurensi.
2. **Mengapa menggunakan dua sistem basis data (PostgreSQL + Fuseki)?**  
   Polyglot persistence: Fuseki menyimpan Knowledge Graph 206 RS berbasis RDF/OWL/SPARQL (Web Semantik), sedangkan PostgreSQL menyimpan data transaksional MSBD.
3. **Apakah seluruh tabel sudah memenuhi 3NF?**  
   Ya pada tabel inti seperti `poliklinik` -> `jadwal_konsultasi` -> `reservasi_konsultasi` (`004`) dan `kuota_kamar` (2NF/3NF), dengan 2 denormalisasi terkendali yang disengaja.
4. **Mengapa `rs_id` didenormalisasi ke `jadwal_konsultasi` & `reservasi_konsultasi`?**  
   Agar filter antrean dan pembatasan akses operator per rumah sakit (`scoped_rs_id`) dapat dilakukan langsung tanpa join tambahan, sementara `rs_id` dijaga konsisten terhadap `poliklinik`.
5. **Apa perbedaan Primary Key dan Foreign Key pada proyek ini?**  
   PK menjamin keunikan baris (`id`, `(rs_id, jenis_kamar)`, `(user_id, rs_id)`), FK menjaga integritas referensial antar-tabel PostgreSQL; sedangkan `rs_id`/`kode_rs` ke Fuseki adalah kunci federasi logis (bukan FK SQL).
6. **Constraint apa saja yang digunakan?**  
   `PRIMARY KEY`, `FOREIGN KEY` (`ON DELETE RESTRICT/CASCADE/SET NULL`), `UNIQUE` (termasuk partial unique `uq_booking_pasien_aktif`), `CHECK` (`rating 1..5`, `hari 1..7`, `kapasitas 0..1000`, `jam_selesai > jam_mulai`), dan `NOT NULL`.
7. **Apa perbedaan View, Function, Stored Procedure, dan Trigger di proyek ini?**  
   View (`v_okupansi_kamar`, `v_peringkat_rs`, dll.) menyederhanakan query baca; Function (`fn_sisa_kamar`, `sp_buat_booking`, `sp_buat_reservasi_poliklinik`) mengembalikan nilai/tabel; Procedure (`prc_tutup_antrean_kedaluwarsa`) menjalankan tugas operasional tanpa return value; Trigger (`trg_audit_*`, `trg_updated_*`) berjalan otomatis saat `INSERT/UPDATE/DELETE`.
8. **Di mana objek database tersebut digunakan di website?**  
   `v_statistik_dashboard` & `v_okupansi_kamar` di `/admin`; `v_peringkat_rs` di `/peringkat`; `sp_buat_booking` di form booking `/rs/{id}`; `sp_buat_reservasi_poliklinik` di `PoliklinikSection`; `trg_audit_*` di menu Audit Log `/admin`.
9. **Bagaimana mencegah overbooking?**  
   Menggunakan `pg_advisory_xact_lock` per `(rs_id, jenis_kamar)` atau `(jadwal_id, tanggal)`, lalu memeriksa ulang `fn_sisa_kamar` / `fn_sisa_kuota_konsultasi` sebelum `INSERT` (dan membatalkan dengan `CS409` bila penuh). *(Catatan jujur: jalur admin ubah kuota/rollback masih perlu ditambah validasi kapasitas aktif).*
10. **Mengapa menggunakan Advisory Lock dan `SELECT FOR UPDATE`?**  
    `SELECT FOR UPDATE` mengunci baris yang sudah ada (saat admin mengubah booking), sedangkan `pg_advisory_xact_lock` mengunci slot virtual sebelum baris baru di-`INSERT` agar dua transaksi bersamaan tidak sama-sama membaca sisa kuota 1.
11. **Bagaimana implementasi ACID?**  
    Atomicity via satu transaksi (`COMMIT`/`ROLLBACK` otomatis bila gagal); Consistency via `CHECK`/`FK`/trigger validasi; Isolation via advisory lock & `READ COMMITTED`; Durability via PostgreSQL WAL & volume `pgdata`.
12. **Apa yang terjadi apabila transaksi gagal di tengah proses?**  
    Seluruh perubahan `INSERT`/`UPDATE` termasuk entri `audit_log` dari trigger otomatis di-`ROLLBACK` (terbukti pada uji `1/0` di `MSBD_TRANSACTION_SECURITY_REPORT.md`).
13. **Bagaimana nomor antrean dibentuk secara atomik?**  
    `sp_buat_reservasi_poliklinik` mengunci `(jadwal_id, tanggal)` dengan `pg_advisory_xact_lock`, menghitung `COALESCE(MAX(nomor_antrean), 0) + 1`, mengambil `nextval('seq_tiket_poliklinik')`, dan dilindungi `UNIQUE (jadwal_id, tanggal, nomor_antrean)`.
14. **Apa perbedaan RBAC dan native PostgreSQL RLS?**  
    RBAC (`roles`, `role_permissions`, `scoped_rs_id`) memeriksa hak akses di lapisan aplikasi FastAPI; native RLS menegakkan filter baris langsung di mesin PostgreSQL (belum diaktifkan di proyek ini).
15. **Mengapa backend memakai satu role PostgreSQL (`hospital_admin`)?**  
    Untuk menyederhanakan koneksi pool SQLAlchemy; kekurangannya, role default di `.env` masih `SUPERUSER` sehingga ke depan perlu diganti role aplikasi non-superuser (least privilege).
16. **Apakah `GRANT` dan `REVOKE` diterapkan?**  
    Belum diterapkan secara granular untuk role aplikasi utama (`hospital_admin` masih superuser), hanya terdapat `carisehat_viewer` `NOLOGIN`.
17. **Bagaimana melindungi data pribadi?**  
    Password di-hash `PBKDF2-HMAC-SHA256`, token sesi di-hash `SHA-256`, semua query memakai parameterized SQL (`text()` + bind), dan akses dibatasi RBAC. *(Catatan jujur: snapshot JSONB `audit_log` masih menyimpan nama/telepon).*
18. **Bagaimana backup dilakukan?**  
    Melalui `scripts/backup_db.sh` / `.ps1` (`pg_dump` + gzip retensi 14 hari) serta `pg_dump -Fc` (custom archive) untuk uji restore cepat.
19. **Apakah restore benar-benar berhasil?**  
    Ya, terbukti pada drill `2228ce44` (pra-004): 14/14 tabel & 3/3 view pulih dalam `0,161 detik`; drill pasca-004 siap dijalankan via `MANUAL_VERIFICATION_COMMANDS.sh`.
20. **Mengapa target RPO 24 jam dan RTO 30 menit?**  
    Sesuai skenario proyek akademik dengan backup harian (maksimal kehilangan data 1 hari) dan waktu pemulihan 30 menit termasuk restore DB + restart Docker + sinkronisasi RDF Fuseki.
21. **Mengapa jumlah tabel di PDF (13) dan nama role (`carisehat`) berbeda dengan repo aktual?**  
    PDF merangkum 13 entitas bisnis utama dan memakai nama role/ID ilustrasi (`carisehat`, `rs-1275014`), sedangkan kode aktual memakai 16 tabel MSBD aktif (+3 legacy kosong + `schema_migrations`), role `hospital_admin`, dan ID `rs-001`..`rs-206`.
22. **Bagaimana aplikasi dijalankan dari kondisi bersih?**  
    Salin `.env.example` ke `.env`, isi `POSTGRES_PASSWORD`, lalu jalankan `docker compose up --build` (migrasi `003` & `004` + seeder berjalan otomatis saat backend start).
