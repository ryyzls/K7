# Penilaian Akhir & Estimasi Skor Tugas Besar Web Semantik — CariSehat

> [!IMPORTANT]
> Pembagian subskor di bawah ini merupakan **estimasi audit teknis dan kepatuhan** berdasarkan bobot resmi dosen (**Aplikasi 50%, Presentasi 20%, Dokumentasi 30%**). Rincian subbobot bukan rubrik resmi dosen. Bagian yang tidak tersedia di repository (`Presentasi` dan `Paper Jurnal`) dinilai **NOT TESTED (0)** dan tidak diberi nilai asumsi.

---

## 1. Evaluasi Komponen Aplikasi (Maksimal 50 Poin)

| Subkomponen | Bobot Estimasi | Skor Estimasi | Justifikasi Berbasis Bukti |
|---|---|---|---|
| **Dataset RDF & Kualitas Data (206 RS, 108.415 triple)** | 10,0 | 8,5 | 8 file TTL valid, 206 RS, 33 Kab/Kota, 4 Named Graph terpisah rapi; dikurangi 1,5 karena sinkronisasi enrichment TTL (10.077 vs 2.837) & 65 koordinat centroid. |
| **Ontologi OWL, SKOS & Semantic Reasoning** | 8,0 | 6,0 | `ontologi.ttl` (100% terpakai) + `enrichment-ontology.ttl` + SKOS `search-concepts.ttl`; dikurangi 2,0 karena Fuseki tanpa reasoner formal & `Kelompok7_CariSehat_KomB_Revisi.rdf` belum dimuat. |
| **Apache Jena Fuseki & Pemanfaatan SPARQL** | 10,0 | 9,0 | Fuseki TDB2 aktif, 22/22 query SPARQL sukses (9,76–40,44 ms), `hybrid_search` mengompilasi boolean AST ke SPARQL, SPARQL Guard memblokir 6/6 serangan; dikurangi 1,0 karena overlay JSON masih dipakai. |
| **RDFa & Open Graph Protocol** | 6,0 | 4,5 | RDFa lengkap di `/rs/{id}` (34–36 `property`, `schema.org` + `hf:` + `cs:`); OGP dinamis ada di `/rs/{id}`, namun **absen di `/` dan `/pencarian`**. |
| **Integrasi Eksternal (DBpedia & OpenStreetMap)** | 8,0 | 5,5 | `34 owl:sameAs` ada di Fuseki & `/api/external/city` terhubung DBpedia, namun 4/5 wilayah uji timeout/unavailable & tidak tampil di UI; OSM ada, namun default `/peta` Google Maps. |
| **Arsitektur Web Semantik & Peran PostgreSQL** | 8,0 | 8,0 | Pemisahan bersih: Fuseki sebagai sumber pengetahuan utama (206 RS), PostgreSQL murni pendukung transaksional (`rumah_sakit` = 0 rows), UI React + NARA 3.0 + Leaflet berjalan stabil. |
| **TOTAL APLIKASI** | **50,0** | **41,5 / 50,0** | **83,0% dari bobot aplikasi** (kuat di backend semantik, SPARQL, dan arsitektur). |

---

## 2. Evaluasi Presentasi (Maksimal 20 Poin) & Dokumentasi Paper Jurnal (Maksimal 30 Poin)

- **Presentasi (20 Poin):** **NOT TESTED (0 / 20)** — File slide PPT belum tersedia di repository.
- **Dokumentasi Paper Jurnal (30 Poin):** **NOT TESTED (0 / 30)** — File paper jurnal belum tersedia di repository.

---

## 3. Kesimpulan Kelulusan Persyaratan Saat Ini

- **Kepatuhan Persyaratan Resmi (14 item):** **8 PASS**, **4 PARTIAL**, **0 FAIL**, **2 NOT TESTED** (57,14% PASS penuh; 85,71% terpenuhi sebagian/penuh untuk sisi teknis aplikasi).
- **Status Saat Ini:** Dari sisi **implementasi aplikasi (50%)**, CariSehat sudah sangat kuat dan memenuhi fondasi utama Tugas Besar Web Semantik (Fuseki, SPARQL, RDF, OWL, SKOS, RDFa, PostgreSQL pendukung). Namun secara **keseluruhan Tugas Besar**, CariSehat **BELUM MEMENUHI SELURUH PERSYARATAN** karena **Presentasi (20%)** dan **Paper Jurnal (30%)** belum tersedia, serta **integrasi live DBpedia** dan **OGP halaman utama** masih perlu perbaikan.
