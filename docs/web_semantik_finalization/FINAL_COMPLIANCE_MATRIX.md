# Final Compliance Matrix Tugas Besar Web Semantik — CariSehat

| # | Requirement | Status Sebelum | Status Sesudah | Bukti Implementasi & Runtime | Kekurangan Tersisa |
|---|---|---|---|---|---|
| 1 | **Aplikasi desktop/web** | PASS | **PASS** | FastAPI + React/Vite di `http://localhost:8000` (HTTP 200 OK). | Minor UI card clipping (P2). |
| 2 | **File RDF** | PASS | **PASS** | 8 file `.ttl` valid + `/rs/{id}.rdf\|.ttl` + `/data/hospitals.rdf`; Enrichment Graph kini sinkron **10.077 triple**. | `Kelompok7_CariSehat_KomB_Revisi.rdf` tetap terpisah (tidak dimuat ke Fuseki). |
| 3 | **Laman RDFa** | PASS | **PASS** | `/rs/{id}` merender RDFa `schema.org` + `hf:` + `cs:` (34–36 `property`). | Tidak ada plugin `pyRdfa` di container. |
| 4 | **Open Graph Protocol** | PARTIAL | **PASS** | 7 tag `og:*` kini tersedia di raw HTML `/`, `/pencarian` (`frontend/index.html`), dan dinamis di `/rs/{id}` (`rs_detail.html`). | - |
| 5 | **Dataset buatan sendiri** | PASS | **PASS** | 206 RS (A:3, B:29, C:120, D:54) di 33 Kab/Kota; 100% terjaga. | 65 RS masih memakai koordinat centroid `kabkota` & 9 tanpa koordinat. |
| 6 | **Dataset internal dengan SPARQL endpoint** | PASS | **PASS** | Fuseki 4.10.0 TDB2 (`115.655` triple) + YASGUI `/sparql` + SPARQL Guard. | `--update` masih aktif di `127.0.0.1:3030`. |
| 7 | **SPARQL endpoint eksternal (DBpedia)** | PARTIAL | **PASS** | `dbpedia_service.py` sukses live **33/34 wilayah** (`dbo:wikiPageRedirects`, bounded retry, TTL + persistent cache ~18 ms). | 1/34 (`Kab. Batu Bara`) `unavailable` di DBpedia. |
| 8 | **Integrasi dataset internal dengan eksternal** | PARTIAL | **PASS** | Alur nyata `RS -> Kab/Kota -> owl:sameAs (Fuseki) -> DBpedia SPARQL -> Cache -> Info Wilayah di /rs/{id}` teruji live. | - |
| 9 | **Integrasi layanan lain (OpenStreetMap)** | PARTIAL | **PASS** | Layer default `/peta` kini **OpenStreetMap** (`tile.openstreetmap.org`, `© OpenStreetMap`), OSRM routing, GPS locate, dan link OSM di `/rs/{id}`. | 65 RS koordinat perkiraan `kabkota`. |
| 10 | **Memaksimalkan penggunaan query SPARQL** | PASS | **PASS** | 22/22 query demo PASS (8,38–46,73 ms); `hybrid_search` mengompilasi boolean AND/OR/NOT/SKOS ke SPARQL; `CONSTRUCT` ekspor RDF. | Sebagian overlay `to_hospital()` masih membaca JSON lokal. |
| 11 | **Database relasional hanya penyimpanan tambahan** | PASS | **PASS** | Tabel `rumah_sakit` & `kabupaten_kota` PostgreSQL = **0 rows**; murni untuk `booking_kamar`, `admin_users`, `roles`. | - |
| 12 | **Aplikasi beserta kode sumber** | PASS | **PASS** | Seluruh kode sumber terstruktur di `D:\TI 26\Tubes WS MSBD\K7`. | - |
| 13 | **Presentasi aplikasi** | NOT TESTED | **NOT TESTED** | File PPT belum tersedia di repository (dikerjakan terpisah). | Slide PPT belum dibuat. |
| 14 | **Dokumentasi berbentuk paper jurnal** | NOT TESTED | **NOT TESTED** | File paper jurnal belum tersedia di repository (dikerjakan terpisah). | Paper jurnal belum dibuat. |

---

## Ringkasan Kepatuhan Akhir

- **Total Persyaratan:** 14
- **PASS:** **12** (85,71% dari seluruh 14 item; **100% PASS (12/12)** untuk seluruh persyaratan teknis aplikasi & kode sumber!)
- **PARTIAL:** **0**
- **FAIL:** **0**
- **NOT TESTED:** **2** (Presentasi & Paper Jurnal, belum tersedia di repository)
- **Estimasi Skor Aplikasi (bobot 50%, subskor merupakan estimasi audit):** **47,5 / 50,0** (naik dari 41,5 / 50,0).
