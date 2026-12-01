# Laporan Finalisasi Web Semantik — CariSehat

**Tanggal Finalisasi:** 2026-11-26  
**Repository:** `D:\TI 26\Tubes WS MSBD\K7`  
**Tujuan:** Menyelesaikan seluruh temuan teknis Web Semantik (P0 & P1) dari audit sebelumnya untuk memenuhi persyaratan Tugas Besar Web Semantik tanpa mengubah desain UI keseluruhan, ID/URI rumah sakit, maupun peran PostgreSQL.

---

## 1. Ringkasan Perubahan yang Dilakukan

| Prioritas | Komponen | Perubahan Teknis | File yang Diubah | Status |
|---|---|---|---|---|
| **P0** | **DBpedia & Linked Data** | Resolusi `owl:sameAs` langsung dari Fuseki, mengikuti `dbo:wikiPageRedirects`, timeout 6s + bounded retry (2x), TTL cache (24h positif, 5m negatif), persistent snapshot `dbpedia_cache.json` ber-provenance, dan tampilan info wilayah DBpedia di `/rs/{id}`. | `backend/app/services/dbpedia_service.py`, `backend/app/routers/semantic.py`, `backend/app/templates/rs_detail.html`, `backend/app/data/dbpedia_cache.json` | **SELESAI & TERUJI** |
| **P0** | **Sinkronisasi Enrichment Named Graph** | Backup graph lama (`2.837` triple) ke `scratch/enrichment-live-backup.ttl`, verifikasi diff & URI, lalu sinkronisasi atomik `<http://carisehat.id/graph/enrichment/2026-11-20>` dari `carisehat-enrichment-freeze.ttl` (**10.077 triple**). | Live Fuseki `<http://carisehat.id/graph/enrichment/2026-11-20>` (total triple Fuseki naik dari 108.415 -> **115.655**) | **SELESAI & TERUJI** |
| **P1** | **Open Graph Protocol (OGP)** | Menambahkan 7 meta tag `og:*` pada `frontend/index.html` (landing `/` & pencarian `/pencarian`) + memperbaiki guard URL absolut `og:image` pada `rs_detail.html`, lalu rebuild `frontend/dist`. | `frontend/index.html`, `backend/app/templates/rs_detail.html`, `frontend/dist/` | **SELESAI & TERUJI** |
| **P1** | **OpenStreetMap Default Layer** | Mengubah layer default `/peta` dari Google Maps ke `osmLayer` (`tile.openstreetmap.org`) dengan tetap mempertahankan layer switcher. | `frontend/src/components/LeafletMap.jsx`, `frontend/dist/` | **SELESAI & TERUJI** |
| **P1** | **Evaluasi Ontologi & Reasoning** | Eksperimen terisolasi `rdflib` (`rdfs:subClassOf`, `rdfs:subPropertyOf`, `owl:propertyChainAxiom`): **+2.108 triple inferensi** (6,59 ms). Diputuskan mempertahankan Fuseki `--tdb2` (property path + SKOS + OWA rules) demi stabilitas named graph & performa. | Laporan evaluasi di `ONTOLOGY_REASONING_REPORT.md` | **SELESAI** |
| **P1** | **Hybrid Search (`tanpa ICU` & OWA)** | Negasi fasilitas kritis (`tanpa ICU/NICU/PICU/HCU/ICCU`) kini memeriksa bukti eksplisit `kapasitasTerlapor = 0` (bukan ketiadaan triple) sesuai Open World Assumption, disertai notice OWA dan penambahan alias ibu kota kabupaten (`tarutung`, `balige`, `kisaran`, dll.). | `backend/app/services/hybrid_search.py` | **SELESAI & TERUJI** |
| **P1** | **NARA 3.0 Edge Cases** | Memperbaiki `Halo NARA`, resolusi ordinal (`Nomor telepon yang pertama?`, `Yang kedua saja`, `Bandingkan dengan yang terakhir`), `Tarutung`, `tanpa ICU`, serta menelusuri perbedaan benchmark historis 54,35% (NARA 2) vs NARA 3.0. | `backend/app/services/chatbot/engine.py`, `backend/app/services/hybrid_search.py` | **SELESAI & TERUJI** |

---

## 2. Statistik Sebelum vs Sesudah Finalisasi

| Metrik | Sebelum Finalisasi | Sesudah Finalisasi |
|---|---|---|
| **Kepatuhan Persyaratan Resmi (14 item)** | **8 PASS, 4 PARTIAL, 0 FAIL, 2 NOT TESTED** | **12 PASS, 0 PARTIAL, 0 FAIL, 2 NOT TESTED** (100% PASS untuk seluruh 12 item aplikasi!) |
| **Estimasi Skor Aplikasi (dari 50)** | **41,5 / 50,0** | **47,5 / 50,0** (95,0%) |
| **Total Triple di Fuseki** | 108.415 triple | **115.655 triple** (Enrichment Graph: 2.837 -> **10.077**) |
| **Rumah Sakit & Kab/Kota** | 206 RS, 33 Kab/Kota | **206 RS, 33 Kab/Kota** (tidak berubah, 100% terjaga) |
| **DBpedia Live `owl:sameAs` Success Rate** | 1 / 5 (20%) | **33 / 34 (97,1%)** + persistent cache (~18 ms cache hit) |
| **OGP pada `/` dan `/pencarian`** | 0 tag `og:*` | **7 tag `og:*`** di raw HTML server |
| **Default Layer `/peta`** | Google Maps (`© Google Maps`) | **OpenStreetMap (`© OpenStreetMap`)** |
| **Query SPARQL Demonstrasi** | 22 / 22 PASS | **22 / 22 PASS** (8,38–46,73 ms) |
