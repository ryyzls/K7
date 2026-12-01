# Perbandingan Versi Repository vs Laporan PDF MSBD

| Aspek | Kondisi Commit Laporan (`9f7db1c`, 24 Nov 2026) | Kondisi Akhir Branch MSBD (`070a890`, 26 Nov 2026) | Kondisi Branch Aktif Sekarang (`feat/integrasi-msbd-ws`, 28 Nov 2026) |
|---|---|---|---|
| **Branch** | `feat/msbd-poliklinik-pasien-ulasan` | `feat/msbd-poliklinik-pasien-ulasan` | `feat/integrasi-msbd-ws` (basis `main` `2228ce44` + integrasi selektif 19 file MSBD + 5 file jembatan) |
| **Web Semantik & Chatbot** | Sebelum NARA 3.0 & sebelum finalisasi DBpedia/OGP/OSM | Sebelum NARA 3.0 & sebelum finalisasi DBpedia/OGP/OSM | **NARA 3.0 hijau emerald**, DBpedia 33/34 `owl:sameAs`, OGP lengkap, OSM default, Enrichment Graph 10.077 triple |
| **Skema PostgreSQL** | `003` + `004` (`users`, `poliklinik`, `ulasan_rs`, `favorit_rs`) | Sama + penyesuaian `models.py`, `admin.py` | Sama (`003` + `004` + `orm_models.py` + `seed_msbd.py` sudah masuk ke workspace) |
| **Deployment Docker Saat Ini** | - | - | Container `backend` perlu `docker compose restart backend` di host agar migrasi `004` & router baru aktif di runtime |
| **Perbedaan Lain** | - | Menambahkan `.github/skills/brag/` (file audio) & `CariSehat_MSBD_Context.txt` | File audio `.github/skills/brag/` tidak ikut ditarik agar repo tetap bersih |
