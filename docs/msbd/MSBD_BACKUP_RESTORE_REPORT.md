# Audit Backup dan Restore — CariSehat

## 1. Mekanisme di Repository
- `scripts/backup_db.sh` & `scripts/backup_db.ps1`: menjalankan `pg_dump --no-owner --clean --if-exists | gzip -9` ke folder `backups/` dengan retensi 14 hari + arsip `semantic/rdf` & `semantic/named_graphs`.
- `scripts/restore_db.sh`: menarget database utama secara default (berisiko bila dijalankan tanpa parameter terpisah).
- **Scheduler Otomatis, WAL Archiving, PITR, & Replication:** **Belum diterapkan** (cron pada `backup_db.sh` hanya komentar contoh).

## 2. Bukti Drill Aktual (`2228ce44`, Pra-004) & Status Pasca-004
- **Drill Pra-004 (`docs/MSBD_BACKUP_EVIDENCE.json`):**
  - `pg_dump -Fc` -> `54.904 byte` dalam `0,210 s`; `pg_restore` ke `msbd_audit_1795674159348_restore` dalam `0,161 s`.
  - 14/14 tabel, 3/3 view, 11/11 function, 12/12 trigger, 31/31 index, 8/8 sequence pulih dan terverifikasi.
- **Status Pasca-004:** Drill restore setelah migrasi `004` (20 tabel, 6 view, 12 function, 1 procedure, 17 trigger) **BELUM DIUJI** karena akses Docker dibatasi di sandbox.
- **Keterbatasan Backup PostgreSQL terhadap Fuseki:** `pg_dump` **tidak mencadangkan** data 206 RS dan 115.655 triple di TDB2 Fuseki; pemulihan penuh membutuhkan sinkronisasi ulang Fuseki (`/semantic/`).
- **Evaluasi RPO 24 jam & RTO 30 menit:** Target RPO 24 jam realistis jika cron backup harian diaktifkan (saat ini masih manual); target RTO 30 menit realistis untuk skala dataset saat ini bila mencakup restore DB + restart Docker + reload RDF.
