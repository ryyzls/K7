# Panduan Demo Presentasi Tugas Besar Web Semantik — CariSehat

## Urutan Demo Efektif (2–3 Menit)

1. **Pencarian Semantik & SKOS (`/pencarian`):**
   - Ketik `"dokter jantung"` (sinonim -> 106 RS), lalu `"pencitraan medis"` (konsep payung SKOS `skos:narrower` -> 177 RS), lalu `"rs di tarutung"` (2 RS di Kab. Tapanuli Utara).
   - Ketik `"rs di medan tanpa icu"` untuk mendemonstrasikan **Open World Assumption (OWA)** — sistem tidak menyimpulkan ketiadaan triple sebagai tidak ada ICU.
2. **Peta OpenStreetMap (`/peta`):**
   - Tunjukkan layer default **OpenStreetMap** (`© OpenStreetMap`), clustering 206 RS, dan tombol rute OSRM.
3. **Halaman Detail RDFa + OGP + DBpedia (`/rs/rs-001` & `/rs/rs-001.ttl`):**
   - Tunjukkan blok **Info Wilayah (DBpedia Linked Data)** di bawah Informasi Umum (`Kota Binjai`, populasi, luas wilayah, tautan DBpedia via `owl:sameAs`).
   - Buka *View Page Source* untuk menunjukkan RDFa (`vocab="https://schema.org/"`, `typeof="Hospital"`, `property`, `cs:`) dan 7 meta tag `og:*`.
   - Buka `/rs/rs-001.ttl` untuk menunjukkan ekspor RDF dinamis via SPARQL `CONSTRUCT`.
4. **SPARQL Playground (`/sparql`):**
   - Jalankan Q02 (distribusi kelas), Q07 (multi-graph SIRS + Facilities), dan Q16 (`owl:sameAs` ke DBpedia).
5. **Chatbot NARA 3.0:**
   - Tunjukkan alur multi-turn: `"Halo NARA"` -> `"cari rs di medan yang punya icu"` -> `"Nomor telepon yang pertama?"` -> `"Bandingkan dengan yang terakhir"` -> `"info wilayah Kota Medan"`.
