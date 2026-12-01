# Compliance Matrix Ketentuan Tugas Besar MSBD — CariSehat

| Kategori | Persyaratan Dosen | Status | Bukti Implementasi | Kekurangan / Catatan |
|---|---|---|---|---|
| **Desain BD** | ERD, Kamus Data, Constraint, Normalisasi 3NF, Denormalisasi beralasan | **PARTIAL** | PDF Bab II + `003`/`004` + `MSBD_ERD.mmd` | Jumlah entitas PDF (13) berbeda dari aktual (16 aktif + 3 legacy + `schema_migrations`); `status_igd_rs` belum di migrasi SQL; `booking_kamar` panjang `VARCHAR` di PDF tidak persis sama. |
| **Implementasi** | Arsitektur Polyglot, PostgreSQL + SQLAlchemy/psycopg, Objek BD, 3–5 Query Lanjutan | **PASS** | `connection.py`, `003`, `004`, 6 View, 12 Function, 1 Procedure, 17 Trigger | ID contoh Tabel 3.3 & 3.4 di PDF (`rs-1275014`) perlu disesuaikan ke `rs-001`..`rs-206` saat demo. |
| **Transaksi & Keamanan** | Race condition + bukti, Matriks Role & Privilege, RLS (opsional), Perlindungan Data Pribadi | **PARTIAL** | `sp_buat_booking`, `sp_buat_reservasi_poliklinik`, PBKDF2-SHA256, `scoped_rs_id` | Celah P0 admin penurunan kuota & reaktivasi reservasi; akun DB `hospital_admin` berstatus `SUPERUSER`; nama role di PDF (`carisehat`) berbeda. |
| **Backup & Restore** | Mekanisme backup, Hasil uji restore, Target RPO & RTO | **PARTIAL** | `backup_db.sh`/`.ps1`, drill `2228ce44` (-Fc) | Belum ada auto-scheduler; drill ulang pasca-`004` masih `BLOCKED` di sandbox. |
| **Pengumpulan** | Docker Compose, README, Reproducibility, Repo URL, Hash Commit, Kontribusi, AI Disclosure | **PASS** | `docker-compose.yml`, `README.md`, Lampiran A–D PDF | Hash commit laporan `9f7db1c` tertinggal dari branch integrasi `feat/integrasi-msbd-ws` (perlu dijelaskan saat demo). |
