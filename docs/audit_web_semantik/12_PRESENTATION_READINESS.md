# Audit Kesiapan Presentasi (Bobot 20%) — CariSehat

## 1. Status Ketersediaan Materi
- **Status:** **NOT TESTED** (File presentasi `.ppt` / `.pptx` / PDF slide tidak ditemukan di repository `D:\TI 26\Tubes WS MSBD\K7`).

## 2. Checklist Kebutuhan Slide Presentasi Sesuai Pedoman Dosen
1. [ ] **Judul Tugas Besar:** CariSehat — Aplikasi Pencarian Rumah Sakit Provinsi Sumatera Utara Berbasis Web Semantik.
2. [ ] **Nama Anggota & NIM:** Daftar lengkap 6 anggota Kelompok 7 Kom B beserta peran masing-masing.
3. [ ] **Deskripsi Singkat Aplikasi:** Latar belakang masalah pencarian RS di Sumatera Utara (206 RS, 33 Kab/Kota) dan peran Web Semantik.
4. [ ] **Arsitektur Umum:** Diagram aktual (React/Vite + FastAPI + Apache Jena Fuseki TDB2 108.415 triple + PostgreSQL pendukung + Leaflet/OSM + DBpedia).
5. [ ] **Demo Aplikasi & Fitur Utama (1–3 menit):** Alur demo terstruktur (lihat Bagian 4).
6. [ ] **Penjelasan Kode Program Utama:** Tunjukkan kode nyata yang membedakan Web Semantik:
   - `semantic/rdf/ontologi.ttl` & `semantic/search/search-concepts.ttl` (OWL + SKOS).
   - `backend/app/services/hybrid_search.py` (kompilasi query boolean ke SPARQL `FILTER` & `GRAPH`).
   - `backend/app/templates/rs_detail.html` (RDFa `schema.org` + OGP).
7. [ ] **Kesimpulan:** Capaian jumlah RS (206), triple (108.415), dan kontribusi Web Semantik.

## 3. Rekomendasi Urutan Demonstrasi (2–3 Menit)
1. **Beranda & Pencarian Semantik (`/pencarian`):** Demonstrasikan pencarian sinonim (`"dokter jantung"` -> 106 RS) dan konsep SKOS (`"pencitraan medis"` -> 177 RS) serta negasi (`"rumah sakit selain di medan"`).
2. **Peta Interaktif (`/peta`):** Pindahkan layer ke **OpenStreetMap** (atau pastikan default sudah OSM), tampilkan clustering 206 RS, dan tombol rute.
3. **Halaman Semantik RDFa + OGP (`/rs/rs-001` & `/rs/rs-001.ttl`):** Buka View Source untuk menunjukkan atribut RDFa `vocab="https://schema.org/"`, `typeof="Hospital"`, dan tag `og:*`, lalu buka `/rs/rs-001.ttl` untuk menunjukkan `CONSTRUCT` RDF.
4. **SPARQL Playground (`/sparql`):** Jalankan 2–3 query dari `06_SPARQL_DEMO_QUERIES.md` (misal Q02 distribusi kelas, Q07 multi-graph IGD+ICU, Q16 `owl:sameAs` DBpedia).
5. **Chatbot NARA 3.0:** Tunjukkan pencarian multi-turn, perbandingan 2 RS, dan guard keamanan medis.

## 4. 25 Kemungkinan Pertanyaan Dosen & Jawaban Berbasis Implementasi Aktual

1. **Mengapa memakai Apache Jena Fuseki, bukan langsung PostgreSQL untuk pencarian RS?**
   Karena data RS dimodelkan sebagai Knowledge Graph RDF/OWL (108.415 triple di 5 graf) yang mendukung relasi fleksibel, named graph SIRS/SKOS, `owl:sameAs`, dan query SPARQL; PostgreSQL murni dipakai untuk data transaksional (`booking_kamar`, `admin_users`), bahkan tabel `rumah_sakit` di PostgreSQL kosong (0 baris).
2. **Berapa jumlah RS dan triple aktual di Fuseki saat ini?**
   206 rumah sakit, 33 kabupaten/kota, 6.132 triple di Default Graph, dan total 108.415 triple termasuk 4 Named Graph.
3. **Apa fungsi Named Graph di CariSehat?**
   Memisahkan data kurasi agar tidak tercampur: Default Graph (master 206 RS), `sirs/2026-11-19` (93.595 triple layanan SIRS), `search/facilities/2026-11-25` (5.581 triple ICU/diagnostik), `search/concepts/2026-11-25` (270 triple SKOS), dan `enrichment/2026-11-20` (2.837 triple jam/kontak).
4. **Apakah pencarian utama benar-benar dieksekusi dengan SPARQL atau difilter di Python?**
   Dikompilasi menjadi query SPARQL `SELECT DISTINCT ?rs WHERE { ... FILTER(expr) }` dengan `EXISTS { GRAPH <...> }` dan `REGEX` yang dijalankan langsung di Fuseki (`hybrid_search.py` baris 829–836).
5. **Apa peran SKOS di aplikasi ini?**
   `search-concepts.ttl` memetakan konsep payung (`pencitraan medis`, `perawatan intensif`) ke `skos:narrower` dan `skos:altLabel` (sinonim seperti `"dokter jantung"` -> `"Jantung dan Pembuluh Darah"`).
6. **Apakah Fuseki menggunakan OWL/RDFS Reasoner?**
   Secara jujur: belum. Fuseki berjalan dengan `--tdb2` tanpa reasoner otomatis; reasoning saat ini dilakukan via traversal property path SPARQL, ekspansi hierarki SKOS, dan aturan aplikasi.
7. **Di mana letak RDFa-nya? Bukan JSON-LD kan?**
   Bukan JSON-LD. RDFa murni ada di `rs_detail.html` (endpoint `/rs/{id}`) dengan `vocab="https://schema.org/"`, `typeof="Hospital"`, `property`, `about`, `rel`, `content`, dan `datatype`.
8. **Bagaimana implementasi Open Graph Protocol (OGP)?**
   7 meta tag `og:*` dinamis ada di `/rs/{id}` (`rs_detail.html`), namun saat ini belum dipasang di `frontend/index.html` untuk halaman `/` dan `/pencarian`.
9. **Bagaimana integrasi dengan DBpedia?**
   Terdapat 34 `owl:sameAs` ke DBpedia di Fuseki, dan `dbpedia_service.py` mengeksekusi query SPARQL ke `https://dbpedia.org/sparql` lewat `/api/external/city/{city}` dan NARA.
10. **Mengapa DBpedia sering lambat atau unavailable?**
    Endpoint publik `dbpedia.org/sparql` memiliki latensi tinggi dan `dbpedia_service.py` belum memakai caching dengan timeout 8 detik (saat uji live, Pematangsiantar berhasil 7,78 detik dengan populasi 277.054, sedangkan 4 wilayah lain timeout/unavailable).
11. **Bagaimana integrasi OpenStreetMap digunakan?**
    Leaflet memakai tile OSM (`tile.openstreetmap.org`) di halaman detail `/rs/{id}` dan sebagai opsi layer di `/peta`, serta OSRM (`routing.openstreetmap.de`) untuk rute. (Catatan: layer default `/peta` saat ini masih Google Maps dan perlu dikembalikan ke OSM).
12. **Apakah semua koordinat RS akurat?**
    Tidak diklaim 100% akurat: 132 RS berkoordinat spesifik (`osm`/`nama`/`jalan`), 65 RS masih perkiraan centroid `kabkota`, dan 9 RS belum memiliki koordinat.
13. **Bagaimana menangani data yang tidak diketahui (misalnya website atau email)?**
    Mengikuti Open World Assumption & zero hallucination: ditampilkan jujur sebagai `"Belum tersedia"` tanpa mengarang nilai.
14. **Bagaimana keamanan endpoint `/sparql` terhadap SPARQL Injection atau Update?**
    `sparql_guard.py` memvalidasi AST/token query dan memblokir `INSERT`, `DELETE`, `DROP`, `LOAD`, `SERVICE`, serta multi-statement dengan HTTP 400.
15. **Apa perbedaan `CONSTRUCT` dan `SELECT` di aplikasi ini?**
    `SELECT` dipakai untuk pencarian dan filter API JSON, sedangkan `CONSTRUCT` dipakai di `/rs/{id}.rdf`, `/rs/{id}.ttl`, dan `/data/hospitals.rdf` untuk mengekspor subgraf RDF valid.
16. **Apa peran `Kelompok7_CariSehat_KomB_Revisi.rdf`?**
    File ontologi RDF/XML hasil desain Protégé yang memuat `owl:inverseOf` dan `owl:propertyChainAxiom`, namun saat ini belum dimuat ke Fuseki oleh `rdf_loader.py`.
17. **Bagaimana jika Fuseki mati?**
    `hospital_repo.py` memiliki mekanisme fallback `rdflib` in-memory dari file `.ttl`, meskipun fitur pencarian kompleks utama bergantung pada Fuseki.
18. **Bagaimana jika PostgreSQL mati?**
    Pencarian semantik, peta, chatbot NARA, dan halaman RDFa `/rs/{id}` tetap berjalan normal; hanya fitur transaksional (`booking_kamar`, `admin`) yang terdampak.
19. **Mengapa `fasilitas` di Default Graph ditandai `legacy_unverified`?**
    Karena `hospitals-sumut.ttl` menurunkannya secara rule-based dari Permenkes 3/2020, sehingga `sirs.py` memisahkannya dari fakta observasi SIRS Kemenkes (`facilities-evidence.ttl`).
20. **Bagaimana NARA 3.0 menerjemahkan bahasa alami ke SPARQL?**
    Melalui `planning.py` (deteksi intent + `Condition` AST boolean) -> `hybrid_search.search()` -> kompilasi SPARQL `FILTER` ke Fuseki.
21. **Apakah NARA menggunakan LLM eksternal?**
    Tidak. NARA 3.0 deterministik dan berbasis aturan/SKOS/SPARQL sehingga bebas halusinasi medis.
22. **Bagaimana NARA menjaga keamanan medis?**
    Query gejala darurat (nyeri dada, sesak nafas) langsung diarahkan ke IGD/119 tanpa menunggu hasil pencarian, dan pertanyaan rating/biaya/diagnosis ditolak secara terkendali.
23. **Apa kegunaan `owl:sameAs` di dataset CariSehat?**
    Menghubungkan URI lokal `KabupatenKota` dan `Provinsi` ke URI kanonik DBpedia (`http://dbpedia.org/resource/...`) sesuai prinsip Linked Open Data.
24. **Mengapa `carisehat-enrichment-freeze.ttl` di disk lebih besar dari Fuseki?**
    Karena `rdf_loader.py` melewati named graph yang sudah ada di Fuseki meskipun `--force` dijalankan, sehingga pembaruan manual belum dimuat ulang ke TDB2.
25. **Apa perbaikan prioritas sebelum pengumpulan final?**
    Menyiapkan PPT & Paper Jurnal, menambahkan OGP di `frontend/index.html`, menambah caching/stabilitas DBpedia, menyinkronkan named graph enrichment, dan menjadikan OSM layer default di `/peta`.
