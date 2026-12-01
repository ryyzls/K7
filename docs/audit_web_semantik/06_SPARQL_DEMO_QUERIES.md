# 22 Query SPARQL Demonstrasi Dosen (Teruji Live di Fuseki)

Seluruh query di bawah dieksekusi langsung ke `http://fuseki:3030/hospital/query` pada **2026-11-26** dan menghasilkan output aktual tanpa modifikasi.

## Q01 — Total Rumah Sakit di Sumatera Utara

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `1` | **Waktu Eksekusi:** `27.91 ms`
- **Hubungan Fitur CariSehat:** Health check & statistik dashboard (/api/health)
- **Materi Kuliah Relevan:** Modul 8: Query Web Semantik (SPARQL Agregasi COUNT)

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT (COUNT(DISTINCT ?rs) AS ?totalRS) WHERE { ?rs a hf:RumahSakit }
```

**Hasil Aktual (Sample):**
```json
[
  {
    "totalRS": "206"
  }
]
```

---

## Q02 — Distribusi Rumah Sakit per Kelas (A/B/C/D)

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `4` | **Waktu Eksekusi:** `11.74 ms`
- **Hubungan Fitur CariSehat:** Distribusi kelas rumah sakit
- **Materi Kuliah Relevan:** Modul 8: GROUP BY & COUNT

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?kelas (COUNT(DISTINCT ?rs) AS ?jumlah) WHERE { ?rs a hf:RumahSakit ; hf:kelas ?kelas } GROUP BY ?kelas ORDER BY ?kelas
```

**Hasil Aktual (Sample):**
```json
[
  {
    "kelas": "A",
    "jumlah": "3"
  },
  {
    "kelas": "B",
    "jumlah": "29"
  },
  {
    "kelas": "C",
    "jumlah": "120"
  },
  {
    "kelas": "D",
    "jumlah": "54"
  }
]
```

---

## Q03 — Kabupaten/Kota dengan >= 10 Rumah Sakit

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `4` | **Waktu Eksekusi:** `12.77 ms`
- **Hubungan Fitur CariSehat:** Statistik wilayah kepadatan RS
- **Materi Kuliah Relevan:** Modul 8: GROUP BY & HAVING

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?kabkota (COUNT(DISTINCT ?rs) AS ?jumlah) WHERE { ?rs a hf:RumahSakit ; hf:beradaDiKabupatenKota ?kk . ?kk rdfs:label ?kabkota } GROUP BY ?kabkota HAVING (COUNT(DISTINCT ?rs) >= 10) ORDER BY DESC(?jumlah)
```

**Hasil Aktual (Sample):**
```json
[
  {
    "kabkota": "Kota Medan",
    "jumlah": "66"
  },
  {
    "kabkota": "Kab. Deli Serdang",
    "jumlah": "26"
  },
  {
    "kabkota": "Kota Binjai",
    "jumlah": "10"
  },
  {
    "kabkota": "Kota Pematang Siantar",
    "jumlah": "10"
  }
]
```

---

## Q04 — Rumah Sakit Kelas A atau B di Kota Medan

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `17` | **Waktu Eksekusi:** `10.27 ms`
- **Hubungan Fitur CariSehat:** Pencarian multi-kriteria (Medan + Kelas A/B)
- **Materi Kuliah Relevan:** Modul 8: FILTER, IN, Property Path

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?rs ?nama ?kelas ?alamat WHERE { ?rs a hf:RumahSakit ; schema:name ?nama ; hf:kelas ?kelas ; hf:alamat ?alamat ; hf:beradaDiKabupatenKota/rdfs:label "Kota Medan" . FILTER(?kelas IN ("A", "B")) } ORDER BY ?kelas ?nama
```

**Hasil Aktual (Sample):**
```json
[
  {
    "rs": "http://localhost:8000/rs/rs-025",
    "nama": "RS Jiwa Prof. Dr. Muhammad Ildrem",
    "kelas": "A",
    "alamat": "Jl. Tali Air No. 21"
  },
  {
    "rs": "http://localhost:8000/rs/rs-157",
    "nama": "RS Umum Murni Teguh Memorial Hospital",
    "kelas": "A",
    "alamat": "Jalan Jawa Nomor 2"
  },
  {
    "rs": "http://localhost:8000/rs/rs-171",
    "nama": "RS Umum Pusat H. Adam Malik",
    "kelas": "A",
    "alamat": "Jl Bunga Lau No. 17"
  },
  {
    "rs": "http://localhost:8000/rs/rs-003",
    "nama": "RS Bhayangkara Tingkat II Medan",
    "kelas": "B",
    "alamat": "JL KH Wahid Hasyim No 1"
  },
  {
    "rs": "http://localhost:8000/rs/rs-007",
    "nama": "RS Columbia Asia Aksara",
    "kelas": "B",
    "alamat": "Jl. Letda Sujono, LK.X No. 90"
  }
]
```

---

## Q05 — Pencarian Nama/Alamat RS dengan REGEX (Adam Malik / Putri Hijau)

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `2` | **Waktu Eksekusi:** `10.56 ms`
- **Hubungan Fitur CariSehat:** Pencarian kata kunci nama/alamat
- **Materi Kuliah Relevan:** Modul 8: FILTER REGEX & LCASE

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?rs ?nama ?kabkota WHERE { ?rs a hf:RumahSakit ; schema:name ?nama ; hf:beradaDiKabupatenKota/rdfs:label ?kabkota . FILTER(REGEX(STR(?nama), "adam malik|putri hijau", "i")) } ORDER BY ?nama
```

**Hasil Aktual (Sample):**
```json
[
  {
    "rs": "http://localhost:8000/rs/rs-053",
    "nama": "RS Tk. II Putri Hijau Medan",
    "kabkota": "Kota Medan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-171",
    "nama": "RS Umum Pusat H. Adam Malik",
    "kabkota": "Kota Medan"
  }
]
```

---

## Q06 — RS dengan Layanan Spesialis Jantung (Named Graph SIRS)

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `15` | **Waktu Eksekusi:** `24.99 ms`
- **Hubungan Fitur CariSehat:** Filter spesialisasi klinis SIRS
- **Materi Kuliah Relevan:** Modul 8: Named Graph (GRAPH <...>)

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?rs ?nama ?kabkota WHERE { ?rs a hf:RumahSakit ; schema:name ?nama ; hf:beradaDiKabupatenKota/rdfs:label ?kabkota . GRAPH <http://carisehat.id/graph/sirs/2026-11-19> { ?rs cs:catatanPelayanan ?obs . ?obs cs:labelPelayanan "Jantung dan Pembuluh Darah" . } } ORDER BY ?nama LIMIT 15
```

**Hasil Aktual (Sample):**
```json
[
  {
    "rs": "http://localhost:8000/rs/rs-003",
    "nama": "RS Bhayangkara Tingkat II Medan",
    "kabkota": "Kota Medan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-005",
    "nama": "RS Bhayangkara Tk.iii Kota Tebing Tinggi",
    "kabkota": "Kota Tebing Tinggi"
  },
  {
    "rs": "http://localhost:8000/rs/rs-006",
    "nama": "RS Chevani",
    "kabkota": "Kota Tebing Tinggi"
  },
  {
    "rs": "http://localhost:8000/rs/rs-007",
    "nama": "RS Columbia Asia Aksara",
    "kabkota": "Kota Medan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-008",
    "nama": "RS Columbia Asia Medan",
    "kabkota": "Kota Medan"
  }
]
```

---

## Q07 — RS dengan IGD 24 Jam (SIRS) dan ICU > 0 (Facilities Evidence)

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `15` | **Waktu Eksekusi:** `39.81 ms`
- **Hubungan Fitur CariSehat:** Pencarian kompleks multi-graph (IGD + ICU)
- **Materi Kuliah Relevan:** Modul 8: Multi-GRAPH Join & FILTER numerik

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?rs ?nama ?kabkota ?cap WHERE { ?rs a hf:RumahSakit ; schema:name ?nama ; hf:beradaDiKabupatenKota/rdfs:label ?kabkota . GRAPH <http://carisehat.id/graph/sirs/2026-11-19> { ?rs cs:catatanPelayanan ?obs . ?obs cs:layakPencarian true ; cs:labelPelayanan "Pelayanan Gawat Darurat Umum 24 jam & 7 hari seminggu" . } GRAPH <http://carisehat.id/graph/search/facilities/2026-11-25> { ?rs hf:fasilitasKritis ?f . ?f cs:jenisFasilitas ?j ; cs:kapasitasTerlapor ?cap . FILTER(?j IN ("icu_dengan_ventilator", "icu_tanpa_ventilator") && ?cap > 0) } } ORDER BY DESC(?cap) ?nama LIMIT 15
```

**Hasil Aktual (Sample):**
```json
[
  {
    "rs": "http://localhost:8000/rs/rs-171",
    "nama": "RS Umum Pusat H. Adam Malik",
    "kabkota": "Kota Medan",
    "cap": "68"
  },
  {
    "rs": "http://localhost:8000/rs/rs-066",
    "nama": "RS Umum Bidadari Batubara",
    "kabkota": "Kab. Batu Bara",
    "cap": "36"
  },
  {
    "rs": "http://localhost:8000/rs/rs-025",
    "nama": "RS Jiwa Prof. Dr. Muhammad Ildrem",
    "kabkota": "Kota Medan",
    "cap": "26"
  },
  {
    "rs": "http://localhost:8000/rs/rs-182",
    "nama": "RS Umum Sembiring Deli Tua",
    "kabkota": "Kab. Deli Serdang",
    "cap": "25"
  },
  {
    "rs": "http://localhost:8000/rs/rs-044",
    "nama": "RS Rasyida Siantar",
    "kabkota": "Kota Pematang Siantar",
    "cap": "22"
  }
]
```

---

## Q08 — RS dengan Fasilitas Diagnostik CT Scan atau MRI (VALUES)

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `20` | **Waktu Eksekusi:** `15.8 ms`
- **Hubungan Fitur CariSehat:** Filter fasilitas diagnostik (CT Scan / MRI)
- **Materi Kuliah Relevan:** Modul 8: VALUES & Named Graph

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?rs ?nama ?kabkota ?diag WHERE { ?rs a hf:RumahSakit ; schema:name ?nama ; hf:beradaDiKabupatenKota/rdfs:label ?kabkota . GRAPH <http://carisehat.id/graph/search/facilities/2026-11-25> { ?rs hf:memilikiFasilitasDiagnostik ?diag . VALUES ?diag { "CT Scan" "MRI" } } } ORDER BY ?diag ?nama LIMIT 20
```

**Hasil Aktual (Sample):**
```json
[
  {
    "rs": "http://localhost:8000/rs/rs-002",
    "nama": "RS AL Dr. Komang Makes Belawan",
    "kabkota": "Kota Medan",
    "diag": "CT Scan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-003",
    "nama": "RS Bhayangkara Tingkat II Medan",
    "kabkota": "Kota Medan",
    "diag": "CT Scan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-005",
    "nama": "RS Bhayangkara Tk.iii Kota Tebing Tinggi",
    "kabkota": "Kota Tebing Tinggi",
    "diag": "CT Scan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-006",
    "nama": "RS Chevani",
    "kabkota": "Kota Tebing Tinggi",
    "diag": "CT Scan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-008",
    "nama": "RS Columbia Asia Medan",
    "kabkota": "Kota Medan",
    "diag": "CT Scan"
  }
]
```

---

## Q09 — Ekspansi Konsep SKOS Pencitraan Medis ke Fasilitas RS

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `15` | **Waktu Eksekusi:** `12.54 ms`
- **Hubungan Fitur CariSehat:** Ekspansi konsep payung SKOS pada Hybrid Search
- **Materi Kuliah Relevan:** Modul 3 & 8: SKOS skos:narrower + BIND

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?rs ?nama ?konsepLabel ?diag WHERE { GRAPH <http://carisehat.id/graph/search/concepts/2026-11-25> { ?payung skos:prefLabel "pencitraan medis"@id ; skos:narrower ?anak . ?anak skos:prefLabel ?konsepLabel . } BIND(STR(?konsepLabel) AS ?diag) GRAPH <http://carisehat.id/graph/search/facilities/2026-11-25> { ?rs hf:memilikiFasilitasDiagnostik ?diag } ?rs schema:name ?nama } ORDER BY ?diag ?nama LIMIT 15
```

**Hasil Aktual (Sample):**
```json
[
  {
    "rs": "http://localhost:8000/rs/rs-002",
    "nama": "RS AL Dr. Komang Makes Belawan",
    "konsepLabel": "CT Scan",
    "diag": "CT Scan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-003",
    "nama": "RS Bhayangkara Tingkat II Medan",
    "konsepLabel": "CT Scan",
    "diag": "CT Scan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-005",
    "nama": "RS Bhayangkara Tk.iii Kota Tebing Tinggi",
    "konsepLabel": "CT Scan",
    "diag": "CT Scan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-006",
    "nama": "RS Chevani",
    "konsepLabel": "CT Scan",
    "diag": "CT Scan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-008",
    "nama": "RS Columbia Asia Medan",
    "konsepLabel": "CT Scan",
    "diag": "CT Scan"
  }
]
```

---

## Q10 — RS yang Tidak Tercatat Memiliki Layanan Kesehatan Anak (FILTER NOT EXISTS)

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `16` | **Waktu Eksekusi:** `23.3 ms`
- **Hubungan Fitur CariSehat:** Pencarian negasi (RS tanpa layanan tertentu)
- **Materi Kuliah Relevan:** Modul 8 & 9: Negasi FILTER NOT EXISTS (Closed-World filter)

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?rs ?nama ?jenis ?kelas WHERE { ?rs a hf:RumahSakit ; schema:name ?nama ; hf:jenis ?jenis ; hf:kelas ?kelas . FILTER NOT EXISTS { GRAPH <http://carisehat.id/graph/sirs/2026-11-19> { ?rs cs:catatanPelayanan ?obs . ?obs cs:labelPelayanan "Kesehatan anak" . } } } ORDER BY ?nama LIMIT 20
```

**Hasil Aktual (Sample):**
```json
[
  {
    "rs": "http://localhost:8000/rs/rs-012",
    "nama": "RS Gigi Dan Mulut Prima",
    "jenis": "Khusus",
    "kelas": "C"
  },
  {
    "rs": "http://localhost:8000/rs/rs-023",
    "nama": "RS Jiwa Bina Karsa Medan",
    "jenis": "Khusus",
    "kelas": "C"
  },
  {
    "rs": "http://localhost:8000/rs/rs-024",
    "nama": "RS Jiwa Bina Karsa Tuntungan",
    "jenis": "Khusus",
    "kelas": "C"
  },
  {
    "rs": "http://localhost:8000/rs/rs-026",
    "nama": "RS Khusus Bedah Accuplast",
    "jenis": "Khusus",
    "kelas": "C"
  },
  {
    "rs": "http://localhost:8000/rs/rs-027",
    "nama": "RS Khusus Bedah Setia Budi",
    "jenis": "Khusus",
    "kelas": "C"
  }
]
```

---

## Q11 — Kelengkapan Foto dan Telepon RS (OPTIONAL + BOUND)

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `1` | **Waktu Eksekusi:** `11.67 ms`
- **Hubungan Fitur CariSehat:** Audit kelengkapan atribut opsional
- **Materi Kuliah Relevan:** Modul 8: OPTIONAL, BOUND, SUM(IF(...))

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT (COUNT(DISTINCT ?rs) AS ?total) (SUM(IF(BOUND(?img), 1, 0)) AS ?punyaFoto) (SUM(IF(BOUND(?tel), 1, 0)) AS ?punyaTelepon) WHERE { ?rs a hf:RumahSakit . OPTIONAL { ?rs schema:image ?img } OPTIONAL { ?rs schema:telephone ?tel } }
```

**Hasil Aktual (Sample):**
```json
[
  {
    "total": "206",
    "punyaFoto": "269",
    "punyaTelepon": "272"
  }
]
```

---

## Q12 — Klasifikasi Akurasi Koordinat RS (BIND + IF)

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `3` | **Waktu Eksekusi:** `10.82 ms`
- **Hubungan Fitur CariSehat:** Audit kualitas koordinat peta
- **Materi Kuliah Relevan:** Modul 8 & 9: BIND + IF + BOUND

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?kategoriKoordinat (COUNT(DISTINCT ?rs) AS ?jumlah) WHERE { ?rs a hf:RumahSakit . OPTIONAL { ?rs hf:sumberKoordinat ?src } BIND(IF(!BOUND(?src), "Tidak Ada Koordinat", IF(?src = "kabkota", "Perkiraan Pusat Kab/Kota", "Koordinat Spesifik (OSM/Nama/Jalan)")) AS ?kategoriKoordinat) } GROUP BY ?kategoriKoordinat ORDER BY DESC(?jumlah)
```

**Hasil Aktual (Sample):**
```json
[
  {
    "kategoriKoordinat": "Koordinat Spesifik (OSM/Nama/Jalan)",
    "jumlah": "132"
  },
  {
    "kategoriKoordinat": "Perkiraan Pusat Kab/Kota",
    "jumlah": "65"
  },
  {
    "kategoriKoordinat": "Tidak Ada Koordinat",
    "jumlah": "9"
  }
]
```

---

## Q13 — ASK: Apakah Ada RS Kelas A di Kota Medan?

- **Tipe:** `ASK` | **Status:** `OK` | **Jumlah Hasil:** `1` | **Waktu Eksekusi:** `10.03 ms`
- **Hubungan Fitur CariSehat:** Pengecekan eksistensi cepat (ASK)
- **Materi Kuliah Relevan:** Modul 8: Query Form ASK

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
ASK { ?rs a hf:RumahSakit ; hf:kelas "A" ; hf:beradaDiKabupatenKota/rdfs:label "Kota Medan" }
```

**Hasil Aktual (Sample):**
```json
[
  {
    "boolean": true
  }
]
```

---

## Q14 — CONSTRUCT: Ekstraksi Subgraf Profil RDF RS Adam Malik (rs-001)

- **Tipe:** `CONSTRUCT` | **Status:** `OK` | **Jumlah Hasil:** `19` | **Waktu Eksekusi:** `10.88 ms`
- **Hubungan Fitur CariSehat:** Ekspor RDF per rumah sakit (/rs/{id}.ttl)
- **Materi Kuliah Relevan:** Modul 5 & 8: Query Form CONSTRUCT

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
CONSTRUCT { <http://localhost:8000/rs/rs-001> ?p ?o . ?kk rdfs:label ?kkLabel } WHERE { <http://localhost:8000/rs/rs-001> ?p ?o . OPTIONAL { <http://localhost:8000/rs/rs-001> hf:beradaDiKabupatenKota ?kk . ?kk rdfs:label ?kkLabel } } LIMIT 30
```

**Hasil Aktual (Sample):**
```turtle
@prefix cs:     <http://carisehat.id/ontology/sirs/> .
@prefix csc:    <http://carisehat.id/search/concept/> .
@prefix geo:    <http://www.w3.org/2003/01/geo/wgs84_pos#> .
@prefix hf:     <http://carisehat.id/ontology/> .
@prefix owl:    <http://www.w3.org/2002/07/owl#> .
@prefix rdfs:   <http://www.w3.org/2000/01/rdf-schema#> .
@prefix schema: <https://schema.org/> .
@prefix skos:   <http://www.w3.org/2004/02/skos/core#> .
@prefix xsd:    <http://www.w3.org/2001/XMLSchema#> .

<http://localhost:8000/kabkota/kota-binjai>
        rdfs:label  "Kota Binjai" .

<http://localhost:8000/rs/rs-001>
        a                         hf:RumahSakit;
        hf:alamat                 "Jl. Olahraga No. 1";
        hf:beradaDiKabupatenKota  <http://localhost:8000/kabkota/kota-binjai>;
        hf:jenis  
```

---

## Q15 — DESCRIBE: Deskripsi Entitas Wilayah Kota Medan

- **Tipe:** `DESCRIBE` | **Status:** `OK` | **Jumlah Hasil:** `5` | **Waktu Eksekusi:** `12.56 ms`
- **Hubungan Fitur CariSehat:** Eksplorasi entitas Linked Data
- **Materi Kuliah Relevan:** Modul 8: Query Form DESCRIBE

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
DESCRIBE <http://localhost:8000/kabkota/kota-medan>
```

**Hasil Aktual (Sample):**
```turtle
@prefix cs:     <http://carisehat.id/ontology/sirs/> .
@prefix csc:    <http://carisehat.id/search/concept/> .
@prefix geo:    <http://www.w3.org/2003/01/geo/wgs84_pos#> .
@prefix hf:     <http://carisehat.id/ontology/> .
@prefix owl:    <http://www.w3.org/2002/07/owl#> .
@prefix rdfs:   <http://www.w3.org/2000/01/rdf-schema#> .
@prefix schema: <https://schema.org/> .
@prefix skos:   <http://www.w3.org/2004/02/skos/core#> .
@prefix xsd:    <http://www.w3.org/2001/XMLSchema#> .

<http://localhost:8000/kabkota/kota-medan>
        a                      hf:KabupatenKota;
        rdfs:label             "Kota Medan";
        hf:bagianDariProvinsi  <http://localhost:8000/provinsi/sumut>;
        owl:sameAs             <http://dbpedia.org/resource/Medan> .

```

---

## Q16 — Integrasi Linked Data: Pemetaan owl:sameAs Wilayah ke DBpedia

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `33` | **Waktu Eksekusi:** `9.76 ms`
- **Hubungan Fitur CariSehat:** Penautan wilayah ke DBpedia
- **Materi Kuliah Relevan:** Modul 2 & 3: Linked Open Data (owl:sameAs)

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?kabkota ?label ?dbpediaURI WHERE { ?kabkota a hf:KabupatenKota ; rdfs:label ?label ; owl:sameAs ?dbpediaURI } ORDER BY ?label
```

**Hasil Aktual (Sample):**
```json
[
  {
    "kabkota": "http://localhost:8000/kabkota/kab-asahan",
    "label": "Kab. Asahan",
    "dbpediaURI": "http://dbpedia.org/resource/Asahan_Regency"
  },
  {
    "kabkota": "http://localhost:8000/kabkota/kab-batu-bara",
    "label": "Kab. Batu Bara",
    "dbpediaURI": "http://dbpedia.org/resource/Batu_Bara_Regency"
  },
  {
    "kabkota": "http://localhost:8000/kabkota/kab-dairi",
    "label": "Kab. Dairi",
    "dbpediaURI": "http://dbpedia.org/resource/Dairi_Regency"
  },
  {
    "kabkota": "http://localhost:8000/kabkota/kab-deli-serdang",
    "label": "Kab. Deli Serdang",
    "dbpediaURI": "http://dbpedia.org/resource/Deli_Serdang_Regency"
  },
  {
    "kabkota": "http://localhost:8000/kabkota/kab-humbang-hasundutan",
    "label": "Kab. Humbang Hasundutan",
    "dbpediaURI": "http://dbpedia.org/resource/Humbang_Hasundutan_Regency"
  }
]
```

---

## Q17 — Agregasi Kapasitas ICU Terlapor per Kelas RS (SUM, AVG, MAX)

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `4` | **Waktu Eksekusi:** `20.07 ms`
- **Hubungan Fitur CariSehat:** Analitik kapasitas ICU per kelas RS
- **Materi Kuliah Relevan:** Modul 8: Agregasi SUM, AVG, MAX, ROUND

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?kelas (COUNT(DISTINCT ?rs) AS ?jumlahRS) (SUM(?cap) AS ?totalBedICU) (ROUND(AVG(?cap)) AS ?rataRata) (MAX(?cap) AS ?maksimal) WHERE { ?rs a hf:RumahSakit ; hf:kelas ?kelas . GRAPH <http://carisehat.id/graph/search/facilities/2026-11-25> { ?rs hf:fasilitasKritis ?f . ?f cs:jenisFasilitas ?j ; cs:kapasitasTerlapor ?cap . FILTER(?j IN ("icu_dengan_ventilator", "icu_tanpa_ventilator") && ?cap > 0) } } GROUP BY ?kelas ORDER BY ?kelas
```

**Hasil Aktual (Sample):**
```json
[
  {
    "kelas": "A",
    "jumlahRS": "3",
    "totalBedICU": "127",
    "rataRata": "32.0",
    "maksimal": "68"
  },
  {
    "kelas": "B",
    "jumlahRS": "28",
    "totalBedICU": "432",
    "rataRata": "9.0",
    "maksimal": "36"
  },
  {
    "kelas": "C",
    "jumlahRS": "112",
    "totalBedICU": "812",
    "rataRata": "5.0",
    "maksimal": "17"
  },
  {
    "kelas": "D",
    "jumlahRS": "44",
    "totalBedICU": "184",
    "rataRata": "3.0",
    "maksimal": "22"
  }
]
```

---

## Q18 — Property Path Traversal: RS -> Kab/Kota -> Provinsi (2-hop)

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `10` | **Waktu Eksekusi:** `19.37 ms`
- **Hubungan Fitur CariSehat:** Navigasi hierarki wilayah 2-hop
- **Materi Kuliah Relevan:** Modul 8: Property Path Traversal (/)

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?rs ?nama ?provinsi WHERE { ?rs a hf:RumahSakit ; schema:name ?nama ; hf:beradaDiKabupatenKota/hf:bagianDariProvinsi/rdfs:label ?provinsi } ORDER BY ?nama LIMIT 10
```

**Hasil Aktual (Sample):**
```json
[
  {
    "rs": "http://localhost:8000/rs/rs-001",
    "nama": "Og Hospital",
    "provinsi": "Sumatera Utara"
  },
  {
    "rs": "http://localhost:8000/rs/rs-002",
    "nama": "RS AL Dr. Komang Makes Belawan",
    "provinsi": "Sumatera Utara"
  },
  {
    "rs": "http://localhost:8000/rs/rs-003",
    "nama": "RS Bhayangkara Tingkat II Medan",
    "provinsi": "Sumatera Utara"
  },
  {
    "rs": "http://localhost:8000/rs/rs-004",
    "nama": "RS Bhayangkara Tk. IV Batangtoru",
    "provinsi": "Sumatera Utara"
  },
  {
    "rs": "http://localhost:8000/rs/rs-005",
    "nama": "RS Bhayangkara Tk.iii Kota Tebing Tinggi",
    "provinsi": "Sumatera Utara"
  }
]
```

---

## Q19 — Subquery: Top 3 Kab/Kota Terbanyak Beserta Jumlah RS Kelas A/B

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `3` | **Waktu Eksekusi:** `19.35 ms`
- **Hubungan Fitur CariSehat:** Peringkat wilayah beserta proporsi RS rujukan
- **Materi Kuliah Relevan:** Modul 8: Subquery + OPTIONAL + GROUP BY

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?kabkota ?totalRS (COUNT(DISTINCT ?rsAB) AS ?jumlahAB) WHERE { { SELECT ?kk ?kabkota (COUNT(DISTINCT ?rs) AS ?totalRS) WHERE { ?rs a hf:RumahSakit ; hf:beradaDiKabupatenKota ?kk . ?kk rdfs:label ?kabkota } GROUP BY ?kk ?kabkota ORDER BY DESC(?totalRS) LIMIT 3 } OPTIONAL { ?rsAB a hf:RumahSakit ; hf:beradaDiKabupatenKota ?kk ; hf:kelas ?k . FILTER(?k IN ("A", "B")) } } GROUP BY ?kabkota ?totalRS ORDER BY DESC(?totalRS)
```

**Hasil Aktual (Sample):**
```json
[
  {
    "kabkota": "Kota Medan",
    "totalRS": "66",
    "jumlahAB": "17"
  },
  {
    "kabkota": "Kab. Deli Serdang",
    "totalRS": "26",
    "jumlahAB": "4"
  },
  {
    "kabkota": "Kota Binjai",
    "totalRS": "10",
    "jumlahAB": "1"
  }
]
```

---

## Q20 — RS dengan Jam Operasional Tercatat di Graph Enrichment

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `15` | **Waktu Eksekusi:** `14.45 ms`
- **Hubungan Fitur CariSehat:** Jam operasional per-unit dari Graph Enrichment
- **Materi Kuliah Relevan:** Modul 8: Named Graph Enrichment

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?rs ?nama ?unit ?days ?opens ?closes WHERE { ?rs a hf:RumahSakit ; schema:name ?nama . GRAPH <http://carisehat.id/graph/enrichment/2026-11-20> { ?rs schema:openingHoursSpecification ?o . ?o rdfs:label ?unit ; schema:description ?days ; schema:opens ?opens ; schema:closes ?closes . } } ORDER BY ?nama LIMIT 15
```

**Hasil Aktual (Sample):**
```json
[
  {
    "rs": "http://localhost:8000/rs/rs-001",
    "nama": "Og Hospital",
    "unit": "Poliklinik Rawat Jalan",
    "days": "Senin - Jumat 08:00 - 16:00 WIB",
    "opens": "08:00",
    "closes": "16:00"
  },
  {
    "rs": "http://localhost:8000/rs/rs-003",
    "nama": "RS Bhayangkara Tingkat II Medan",
    "unit": "Poliklinik Rawat Jalan",
    "days": "Senin-Jumat 07:00 - 14:00 WIB",
    "opens": "07:00",
    "closes": "14:00"
  },
  {
    "rs": "http://localhost:8000/rs/rs-009",
    "nama": "RS Dhillon",
    "unit": "Poliklinik Rawat Jalan",
    "days": "Senin - Jumat 08:00 - 16:00 WIB",
    "opens": "08:00",
    "closes": "16:00"
  },
  {
    "rs": "http://localhost:8000/rs/rs-013",
    "nama": "RS Grand Medica",
    "unit": "Poliklinik Rawat Jalan",
    "days": "Senin - Jumat 08:00 - 16:00 WIB",
    "opens": "08:00",
    "closes": "16:00"
  },
  {
    "rs": "http://localhost:8000/rs/rs-017",
    "nama": "RS Ibu Dan Anak Grand Fatimah",
    "unit": "Poliklinik Rawat Jalan",
    "days": "Senin - Jumat 08:00 - 16:00 WIB",
    "opens": "08:00",
    "closes": "16:00"
  }
]
```

---

## Q21 — Deteksi RS Tanpa Koordinat Geografis (Data Quality Audit)

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `9` | **Waktu Eksekusi:** `13.69 ms`
- **Hubungan Fitur CariSehat:** Deteksi RS tanpa koordinat geografis
- **Materi Kuliah Relevan:** Modul 9: Aturan Validasi Data via SPARQL

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?rs ?nama ?kabkota WHERE { ?rs a hf:RumahSakit ; schema:name ?nama ; hf:beradaDiKabupatenKota/rdfs:label ?kabkota . FILTER NOT EXISTS { ?rs geo:lat ?lat ; geo:long ?lon } } ORDER BY ?nama
```

**Hasil Aktual (Sample):**
```json
[
  {
    "rs": "http://localhost:8000/rs/rs-043",
    "nama": "RS Pratama Lologolu Soguna Ba Zato",
    "kabkota": "Kab. Nias Barat"
  },
  {
    "rs": "http://localhost:8000/rs/rs-050",
    "nama": "RS Sri Pamela Torgamba",
    "kabkota": "Kab. Labuhan Batu Selatan"
  },
  {
    "rs": "http://localhost:8000/rs/rs-060",
    "nama": "RS Umum Armina Madina Panyabungan",
    "kabkota": "Kab. Mandailing Natal"
  },
  {
    "rs": "http://localhost:8000/rs/rs-075",
    "nama": "RS Umum Daerah Cerah Medika Kab. Nias Barat",
    "kabkota": "Kab. Nias Barat"
  },
  {
    "rs": "http://localhost:8000/rs/rs-081",
    "nama": "RS Umum Daerah Dr. Husni Thamrin",
    "kabkota": "Kab. Mandailing Natal"
  }
]
```

---

## Q22 — Inventaris Seluruh Named Graph dan Jumlah Triple di Fuseki

- **Tipe:** `SELECT` | **Status:** `OK` | **Jumlah Hasil:** `4` | **Waktu Eksekusi:** `40.44 ms`
- **Hubungan Fitur CariSehat:** Monitoring named graph di Fuseki
- **Materi Kuliah Relevan:** Modul 7 & 8: Manajemen Dataset TDB2 & GRAPH ?g

```sparql
PREFIX hf: <http://carisehat.id/ontology/>
PREFIX cs: <http://carisehat.id/ontology/sirs/>
PREFIX schema: <https://schema.org/>
PREFIX geo: <http://www.w3.org/2003/01/geo/wgs84_pos#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?graph (COUNT(*) AS ?triples) WHERE { GRAPH ?graph { ?s ?p ?o } } GROUP BY ?graph ORDER BY DESC(?triples)
```

**Hasil Aktual (Sample):**
```json
[
  {
    "graph": "http://carisehat.id/graph/sirs/2026-11-19",
    "triples": "93595"
  },
  {
    "graph": "http://carisehat.id/graph/search/facilities/2026-11-25",
    "triples": "5581"
  },
  {
    "graph": "http://carisehat.id/graph/enrichment/2026-11-20",
    "triples": "2837"
  },
  {
    "graph": "http://carisehat.id/graph/search/concepts/2026-11-25",
    "triples": "270"
  }
]
```

---

