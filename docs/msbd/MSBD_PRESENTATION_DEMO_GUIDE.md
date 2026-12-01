# Panduan Demo Presentasi MSBD — CariSehat

> [!IMPORTANT]
> Sebelum memulai demo di depan dosen, jalankan **`docker compose restart backend`** dan verifikasi seluruh query di `docs/msbd/evidence/MANUAL_VERIFICATION_COMMANDS.sh`.

| Urutan | Materi MSBD | Fitur / Objek | Langkah Demo & Perintah | Hasil yang Diharapkan | Risiko |
|---|---|---|---|---|---|
| 1 | **Arsitektur & Docker** | Docker Compose Polyglot | Jalankan `docker compose ps`, buka `http://localhost:8000/api/health` | 3 container (`carisehat-db`, `carisehat-api`, `carisehat-fuseki`) sehat | Rendah |
| 2 | **Desain DB & Relasi** | ERD, PK, FK, Composite PK, CHECK | Buka `\d+ booking_kamar`, `\d+ kuota_kamar`, `\d+ poliklinik`, `\d+ reservasi_konsultasi` di `psql` | Terlihat PK, FK `ON DELETE RESTRICT/CASCADE`, Composite PK, & CHECK | Rendah |
| 3 | **View & Query Lanjutan** | 6 View, CTE, Window `RANK()` | Jalankan 3 query di `MANUAL_VERIFICATION_COMMANDS.sh` + buka `/peringkat` di browser | Tabel tren 7 hari, okupansi kamar, & peringkat `RANK()` tampil | Sedang (ID PDF vs `rs-001`) |
| 4 | **Function, Procedure, Trigger** | `fn_sisa_kamar`, `sp_buat_booking`, `sp_buat_reservasi_poliklinik`, `prc_tutup_antrean_kedaluwarsa`, `trg_audit_*` | Buat 1 booking kamar di `/rs/rs-001`, buat 1 reservasi poliklinik (muncul E-Ticket), lalu buka `/admin` -> Audit Log | Trigger otomatis merekam `INSERT` + JSONB `data_baru` | Sedang (perlu restart backend dulu) |
| 5 | **Race Condition & ACID** | `pg_advisory_xact_lock`, `SELECT FOR UPDATE`, `ROLLBACK` | Gunakan 2 terminal `psql` pada DB uji terisolasi (atau tunjukkan hasil drill `MSBD_TRANSACTION_SECURITY_REPORT.md`: Worker 1 `COMMIT`, Worker 2 `CS409` `ROLLBACK`) | 0 overbooking; sisa kuota akhir = 0 | Sedang |
| 6 | **RBAC & Privilege** | Scoped RBAC vs Role DB | Login `/admin` sebagai operator vs superadmin; jalankan query `table_privileges` di `psql` | Operator dibatasi `scoped_rs_id`; akui jujur akun DB masih `hospital_admin` | Sedang |
| 7 | **Backup & Restore** | `pg_dump -Fc` & `pg_restore` | Jalankan blok #4 di `MANUAL_VERIFICATION_COMMANDS.sh` ke DB baru `msbd_restore_*` | Seluruh 20 tabel & 6 view pulih utuh tanpa mengganggu DB utama | Rendah |
