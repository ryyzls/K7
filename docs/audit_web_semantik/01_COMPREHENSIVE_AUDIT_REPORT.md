# Laporan Audit Komprehensif Web Semantik — CariSehat

**Tanggal Audit:** 2026-11-26  
**Repository:** `D:\TI 26\Tubes WS MSBD\K7`  
**Mode:** READ-ONLY terhadap kode sumber, dataset, basis data, dan deployment aktual.

---

## 1. Ringkasan Eksekutif

CariSehat adalah aplikasi pencarian rumah sakit di Provinsi Sumatera Utara (Tugas Besar gabungan Web Semantik & MSBD). Audit langsung terhadap deployment Docker (`carisehat-api` di port `8000`, `carisehat-fuseki` di port `3030`, `carisehat-db` PostgreSQL di port `5433`) membuktikan bahwa **arsitektur inti Web Semantik benar-benar berjalan di atas Apache Jena Fuseki (TDB2)** sebagai sumber pengetahuan utama, bukan sekadar simulasi atau disandarkan pada database relasional.

### Fakta Terverifikasi Live
- **Dataset Aktual di Fuseki:** **206 rumah sakit** (Kelas A: 3, B: 29, C: 120, D: 54), **33 kabupaten/kota**, **1 provinsi**, dan **34 relasi `owl:sameAs`** ke DBpedia.
- **Total Triple Aktual di Fuseki:** **108.415 triple** tersebar di **Default Graph (6.132)** dan **4 Named Graph** (`sirs/2026-11-19`: 93.595; `search/facilities/2026-11-25`: 5.581; `enrichment/2026-11-20`: 2.837; `search/concepts/2026-11-25`: 270).
- **Peran PostgreSQL:** Terverifikasi melalui query read-only bahwa tabel `rumah_sakit` dan `kabupaten_kota` di PostgreSQL berisi **0 baris**. PostgreSQL murni dipakai untuk fitur transaksional pendukung (`booking_kamar`, `admin_users`, `roles`, `audit_log`).
- **SPARQL & Hybrid Search:** 22/22 query demonstrasi berjalan sukses di Fuseki (9,76–40,44 ms). Mesin pencarian utama (`hybrid_search.py`) mengompilasi pohon logika boolean (`AND`/`OR`/`NOT`/SKOS) ke query SPARQL `FILTER` + `GRAPH` dengan latency uji live **mean 60,31 ms** (P95 123,62 ms).
- **Keamanan SPARQL:** Endpoint `/sparql/query` dilindungi `sparql_guard.py` yang memblokir **6/6** payload berbahaya (`INSERT`, `DELETE`, `DROP`, `SERVICE`, `LOAD`, multi-statement) dengan HTTP 400.

---

## 2. Status Kepatuhan Tugas Besar (14 Persyaratan)

| Status | Jumlah | Persentase | Persyaratan |
|---|---|---|---|
| **PASS** | 8 | 57,14% | Aplikasi Web, File RDF, Laman RDFa, Dataset Buatan Sendiri, Fuseki + SPARQL Endpoint, Memaksimalkan SPARQL, RDBMS Hanya Pendukung, Aplikasi + Source Code |
| **PARTIAL** | 4 | 28,57% | Open Graph Protocol (hilang di `/` & `/pencarian`), DBpedia Endpoint (4/5 wilayah uji timeout/unavailable), Integrasi Internal-Eksternal (`owl:sameAs` tidak dipakai saat runtime), OpenStreetMap (default layer `/peta` Google Maps) |
| **FAIL** | 0 | 0,00% | - |
| **NOT TESTED** | 2 | 14,29% | Presentasi Aplikasi (PPT belum ada di repo), Paper Jurnal (belum ada di repo) |

---

## 3. Lima Kelebihan Utama CariSehat

1. **Arsitektur Polyglot Persistence yang Jujur:** Apache Jena Fuseki benar-benar menjadi sumber tunggal data rumah sakit (206 RS, 108.415 triple), sementara tabel `rumah_sakit` di PostgreSQL kosong (0 baris).
2. **Pemodelan Named Graph & Provenance yang Disiplin:** Memisahkan fakta SIRS Kemenkes (`sirs/2026-11-19`), bukti fasilitas (`facilities-evidence.ttl`), taksonomi SKOS (`search-concepts.ttl`), dan data rule-based lama tanpa mencampuradukkan kebenaran data.
3. **Hybrid Semantic Search Berbasis Kompilasi SPARQL + SKOS:** Query pencarian pengguna (sinonim, konsep payung SKOS `skos:narrower`, negasi `NOT`, boolean `AND`/`OR`) dikompilasi menjadi query SPARQL nyata ke Fuseki dengan latency rata-rata 60 ms.
4. **Halaman Semantik SSR Lengkap (`/rs/{id}`):** Merender RDFa (`schema.org` + `hf:` + `cs:`), Open Graph Protocol dinamis, serta ekspor RDF/Turtle & RDF/XML via `CONSTRUCT`.
5. **Keamanan & Guardrail Kuat:** `sparql_guard.py` memblokir injeksi/mutasi SPARQL & SSRF `SERVICE`, sementara NARA 3.0 memiliki guard keselamatan medis (arahan darurat 119/IGD) dan anti-halusinasi (`"Belum tersedia"`).

---

## 4. Lima Kekurangan Utama CariSehat

1. **Presentasi (20%) & Paper Jurnal (30%) Belum Tersedia di Repository:** Mengakibatkan 50% bobot penilaian belum dapat diuji.
2. **Integrasi Live DBpedia Tidak Stabil & Tidak Terlihat di UI:** 4 dari 5 wilayah Sumatera Utara gagal/timeout saat diuji live ke `dbpedia.org/sparql`, belum ada caching, `owl:sameAs` di Fuseki tidak dipakai saat runtime, dan UI frontend tidak menampilkan info DBpedia.
3. **Open Graph Protocol Tidak Lengkap:** Tag `og:*` hanya ada di `/rs/{id}`, sedangkan halaman utama `/` dan `/pencarian` (`frontend/index.html`) memiliki **0 tag `og:*`**.
4. **Layer Default Peta `/peta` Menggunakan Google Maps:** Meskipun layer OSM tersedia di switcher dan di `/rs/{id}`, tampilan awal `/peta` memuat tile Google Maps (`© Google Maps`).
5. **Sinkronisasi Named Graph & Tidak Adanya OWL Reasoner:** `carisehat-enrichment-freeze.ttl` (10.077 triple) belum tersinkron ke Fuseki (2.837 triple), sebagian data enrichment masih dibaca dari JSON lokal, dan Fuseki tidak menjalankan reasoner OWL/RDFS formal.

---

## 5. Bukti Runtime & Lampiran Audit

Seluruh rincian bukti, query SPARQL, hasil uji HTTP, dan rencana aksi tersedia pada dokumen di folder `docs/audit_web_semantik/`:
- [02_TUBES_COMPLIANCE_MATRIX.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/02_TUBES_COMPLIANCE_MATRIX.md)
- [03_RDF_DATASET_AUDIT.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/03_RDF_DATASET_AUDIT.md)
- [04_ONTOLOGY_AND_REASONING_AUDIT.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/04_ONTOLOGY_AND_REASONING_AUDIT.md)
- [05_SPARQL_QUERY_INVENTORY.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/05_SPARQL_QUERY_INVENTORY.md)
- [06_SPARQL_DEMO_QUERIES.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/06_SPARQL_DEMO_QUERIES.md)
- [07_RDFA_OPEN_GRAPH_AUDIT.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/07_RDFA_OPEN_GRAPH_AUDIT.md)
- [08_DBPEDIA_LINKED_DATA_AUDIT.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/08_DBPEDIA_LINKED_DATA_AUDIT.md)
- [09_SEMANTIC_SEARCH_NARA_AUDIT.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/09_SEMANTIC_SEARCH_NARA_AUDIT.md)
- [10_ARCHITECTURE_DATABASE_AUDIT.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/10_ARCHITECTURE_DATABASE_AUDIT.md)
- [11_COURSE_MATERIAL_MAPPING.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/11_COURSE_MATERIAL_MAPPING.md)
- [12_PRESENTATION_READINESS.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/12_PRESENTATION_READINESS.md)
- [13_JOURNAL_READINESS.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/13_JOURNAL_READINESS.md)
- [14_GAP_ANALYSIS_ACTION_PLAN.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/14_GAP_ANALYSIS_ACTION_PLAN.md)
- [15_FINAL_ASSESSMENT.md](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/15_FINAL_ASSESSMENT.md)
- [AUDIT_RESULTS.json](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/docs/audit_web_semantik/AUDIT_RESULTS.json)
- Screenshot verifikasi browser (detail RS `/rs/rs-001`): [final_step_14.png](file:///C:/Users/User/.gemini/antigravity/brain/41af918b-760d-4cea-b66d-4bfc81f656f4/browser_evidence/38f7efd0-3581-49d6-95ce-282b9ecd0cfd/final_step_14.png)
