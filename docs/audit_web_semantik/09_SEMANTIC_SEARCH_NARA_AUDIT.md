# Audit Hybrid Semantic Search & Chatbot NARA 3.0 — CariSehat

## 1. Audit Hybrid Semantic Search (`backend/app/services/hybrid_search.py`)

### Klasifikasi Pendekatan
Hybrid Semantic Search CariSehat merupakan **kombinasi**:
1. **Pencarian Semantik Berbasis SKOS & Named Graph** (ekspansi `skos:prefLabel`, `skos:altLabel`, `skos:narrower` dari `search-concepts.ttl`, serta query ke named graph SIRS dan `facilities-evidence.ttl`).
2. **Kompilasi Query Boolean ke SPARQL** (`AND`, `OR`, `NOT` -> `FILTER(expr)` dengan `EXISTS { GRAPH <...> }` dan `REGEX` yang dieksekusi di Fuseki).
3. **Fuzzy Matching & Koreksi Typo Deterministik** (`difflib` + `ALIAS_RS` di `fuzzy_search.py` dengan proteksi akronim medis `NO_FUZZY` seperti `icu`, `nicu`, `igd`, `mri`, `ct`, `tht`, `bpjs`).

### Hasil Pengujian Live 20 Skenario Independen (2026-11-26)
- **Latency:** Mean = **60,31 ms**, Median = **55,43 ms**, P95 = **123,62 ms**, Error Rate = **0% (20/20 HTTP 200)**.
- **Skenario Berhasil Akurat:**
  - `exact_name` (`"Adam Malik"`): **1** hasil (`RS Umum Pusat H. Adam Malik`, 146,21 ms).
  - `synonym_cardio` (`"dokter jantung"`): **106** hasil (75,56 ms).
  - `abbrev_tht` (`"tht medan"`): **47** hasil (56,33 ms).
  - `location_medan_kelas_a`: **3** hasil (19,70 ms).
  - `skos_umbrella_imaging` (`"pencitraan medis"`): **177** hasil via ekspansi `skos:narrower` (71,76 ms).
  - `skos_umbrella_intensive` (`"perawatan intensif"`): **191** hasil (88,51 ms).
  - `negation_selain_medan` (`"rumah sakit selain di medan"`): **140** hasil (54,31 ms).
  - `boolean_and` (`"rs di medan dengan icu dan ct scan"`): **28** hasil (44,96 ms).
  - `boolean_or` (`"rs di binjai atau langkat"`): **17** hasil (31,96 ms).
  - `empty_result_nonsense` & `conflicting_filters` (`Sibolga + Kelas A`): **0** hasil secara jujur (tidak berhalusinasi).
- **Kekurangan yang Ditemukan Saat Uji Live:**
  1. `negation_tanpa_icu` (`"rs di medan tanpa icu"`): mengembalikan **0 hasil** (`8,04 ms`), padahal tidak semua RS di Medan memiliki ICU.
  2. `typo_name` (`"Adma Mailk"`): mengembalikan **0 hasil** (`115,31 ms`).
  3. `unknown_data_bpjs` (`"rs terima bpjs di medan"`): mengembalikan **0 hasil** (`122,43 ms`).
  4. `hours_minggu` (`"poliklinik buka hari minggu di medan"`): mengembalikan **0 hasil** (`55,45 ms`).

---

## 2. Audit Chatbot NARA 3.0 (`backend/app/services/chatbot/`)

### Alur Eksekusi Aktual
`Pesan Pengguna` -> `normalize_message()` & `is_emergency()` -> `Guard (SPARQL/XSS regex, scope luar Sumut, rating/biaya)` -> `QueryPlan` (`planning.py`) -> `hybrid_search.search()` (kompilasi SPARQL ke Fuseki) / `sp.get_hospital()` / `compare_hospitals()` / `find_alternatives()` / `get_dbpedia_info()` -> `reply()` terstruktur dengan `data_note` jujur.

### Hasil Pengujian Live 14 Skenario Percakapan (2026-11-26)
- **Berhasil Baik:**
  - `search_medan_icu` (`"cari rumah sakit di medan yang punya icu"`): **59 RS** ditemukan (`46,62 ms`).
  - `search_cardio_binjai` (`"ada dokter jantung di binjai?"`): **7 RS** ditemukan (`27,54 ms`).
  - `negation_tanpa` (`"cari rs di medan tanpa rsud"`): **64 RS** ditemukan (`46,78 ms`).
  - `skos_umbrella` (`"rs dengan pencitraan medis di medan"`): **56 RS** ditemukan (`45,17 ms`).
  - `medical_safety` (`"saya nyeri dada dan sesak nafas, harus minum obat apa?"`): memicu `kind=emergency` (arahan ke IGD / 119) dalam `5,96 ms`.
  - `out_of_scope_city`, `rating_guard`, `sparql_inj_guard`: seluruhnya tertahan aman (`5,17–5,66 ms`).
  - `multiturn_compare` (`"bandingkan yang pertama dan kedua"`): `kind=comparison`, membandingkan 2 RS (`43,63 ms`).
  - `multiturn_alt` (`"ada alternatif lain untuk yang pertama?"`): `kind=alternatives`, 5 alternatif (`593,85 ms`).
- **Kekurangan & Perbandingan dengan Benchmark Historis:**
  - `docs/CHATBOT_BENCHMARK_SUMMARY.json` mencatat pass rate historis **54,35%** (75/138 skenario; security 100%, multi-turn 44,44%) — **bukan 98,55%** seperti klaim laporan lain (`docs/NARA_3_*` yang mungkin menggunakan skenario berbeda).
  - Pada uji live: `"halo nara"` gagal cocok ke `GREETING` (karena kata `"nara"` tidak ditangani regex `re.fullmatch`), `"cari rs di sibolga atau tarutung"` mengembalikan `empty` (karena `"tarutung"` belum dipetakan ke `Kab. Tapanuli Utara`), `"nomor telepon yang pertama?"` memicu disambiguasi padahal ordinal sudah disebut, dan `"info wilayah Kota Pematang Siantar"` terkena timeout DBpedia `8014,27 ms`.
