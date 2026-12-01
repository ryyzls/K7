# Audit Kesiapan Paper Jurnal (Bobot 30%) — CariSehat

## 1. Status Ketersediaan Paper Jurnal
- **Status:** **NOT TESTED** (Tidak ditemukan file `.pdf`, `.docx`, `.doc`, atau `.tex` paper jurnal di repository `D:\TI 26\Tubes WS MSBD\K7`).

---

## 2. Checklist Struktur Paper Jurnal Wajib Sesuai Pedoman Dosen
1. [ ] **Judul & Identitas Penulis:** Jelas menyebut CariSehat, Web Semantik, Knowledge Graph/SPARQL, dan seluruh anggota Kelompok 7 Kom B.
2. [ ] **Abstrak:** Memuat masalah (pencarian RS Sumatera Utara), metode (OWL + SKOS + RDF + Fuseki + SPARQL + RDFa + DBpedia + OSM), hasil kuantitatif aktual (**206 RS, 33 Kab/Kota, 108.415 triple**), dan kesimpulan.
3. [ ] **Pendahuluan:** Latar belakang kebutuhan informasi RS terpadu di Sumatera Utara dan keterbatasan pencarian kata kunci konvensional.
4. [ ] **Tinjauan Pustaka:** Web Semantik, RDF/Turtle/RDF/XML, Ontologi OWL, SKOS, SPARQL, Linked Open Data (DBpedia), RDFa, Open Graph Protocol.
5. [ ] **Penelitian Terdahulu:** Perbandingan dengan sistem direktori kesehatan atau aplikasi semantik terdahulu (gunakan sitasi asli yang terverifikasi, jangan mengarang).
6. [ ] **Metodologi:**
   - Akuisisi data (CSV 206 RS, geocoding OSM/Nominatim, scraping SIRS Kemenkes, enrichment kontak/jam).
   - Pemodelan ontologi (`ontologi.ttl` 5 kelas, 6 object prop, 13 datatype prop + `enrichment-ontology.ttl` + SKOS `search-concepts.ttl`).
   - Arsitektur sistem (Fuseki TDB2 sebagai triple store utama, FastAPI, React/Leaflet, PostgreSQL sebagai pendukung transaksional).
   - Implementasi SPARQL, RDFa, OGP, DBpedia (`owl:sameAs`), dan Hybrid Semantic Search + NARA 3.0.
7. [ ] **Hasil dan Pembahasan:**
   - Statistik dataset aktual (206 RS: A=3, B=29, C=120, D=54; 108.415 triple di 5 graf).
   - Hasil uji SPARQL (22 query demonstrasi: 9,76–40,44 ms).
   - Hasil uji Hybrid Search (mean 60,31 ms, P95 123,62 ms) & NARA 3.0.
   - Hasil uji RDFa & OGP (`/rs/{id}`), DBpedia (jujur melaporkan tantangan timeout endpoint publik), dan keamanan SPARQL Guard.
8. [ ] **Kesimpulan & Saran:** Ringkasan pencapaian kepatuhan dan rencana perbaikan (cache DBpedia, reasoning OWL formal).
9. [ ] **Daftar Pustaka:** Format konsisten (IEEE / template jurnal yang ditentukan dosen).
10. [ ] **Hardcopy Paper:** Dicetak dan disiapkan sesuai instruksi presentasi dosen.

---

## 3. Peringatan Konsistensi Angka (Wajib Dijaga Saat Menulis Paper)
Agar tidak terjadi inkonsistensi klaim antara paper dan source code aktual:
- Gunakan angka **206 RS**, **33 Kab/Kota**, **108.415 triple** di Fuseki (bukan 102.564 dari laporan lama sebelum graph SKOS & Facilities dimuat).
- Laporkan secara jujur cakupan koordinat (**132 spesifik, 65 centroid `kabkota`, 9 kosong**) dan cakupan SIRS (**200/206 RS**).
- Jangan mengklaim Fuseki menjalankan OWL Reasoner otomatis (jelaskan menggunakan SPARQL Property Path + SKOS + Rule-based logic).
- Jangan mengklaim benchmark NARA 98,55% tanpa menyertakan skenario spesifik; benchmark 138 skenario di `docs/CHATBOT_BENCHMARK_SUMMARY.json` mencatat **54,35%**.
