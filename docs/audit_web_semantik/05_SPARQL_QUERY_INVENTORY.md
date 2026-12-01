# Inventaris Query SPARQL & Analisis Konstruksi — CariSehat

## 1. Inventaris Query SPARQL di Repository

| File | Fungsi / Variabel | Tipe | Graph yang Diakses | Fitur Aplikasi |
|---|---|---|---|---|
| `backend/app/routers/api.py` (L27) | `health()` | `SELECT COUNT` | Default Graph | `/api/health` |
| `backend/app/services/rdf_loader.py` (L19, L49, L58) | `_wait()`, `load_all()` | `ASK` | Default + 4 Named Graph | Bootstrapping RDF ke Fuseki |
| `backend/app/services/sparql_service.py` (L63) | `build_search_query()` | `SELECT` + `GROUP_CONCAT` | Default + SIRS Named Graph | `/api/hospitals/{id}`, `/rs/{id}`, `compare`, `alternatives` |
| `backend/app/services/sparql_service.py` (L188-189) | `filter_options()` | `SELECT DISTINCT` | Default + SIRS Named Graph | `/api/filters` |
| `backend/app/services/sparql_service.py` (L195) | `build_construct_query()` | `CONSTRUCT` + `UNION` | Default + SIRS + Enrichment | `/rs/{id}.rdf`, `/rs/{id}.ttl`, `/data/hospitals.rdf` |
| `backend/app/services/sparql_service.py` (L264, L299) | `build_bpjs_query()`, `build_facility_query()` | `SELECT` + `FILTER EXISTS` | Default + SIRS | Helper SPARQL khusus |
| `backend/app/services/hybrid_search.py` (L93, L101, L110, L115) | `BASE`, `FACTS`, `HOURS`, `CONCEPTS` | `SELECT` + `UNION` + `BIND` | Default + SIRS + Enrichment + Facilities + Concepts | Snapshot 30s Hybrid Search & NARA |
| `backend/app/services/hybrid_search.py` (L830) | `search()` | `SELECT DISTINCT` + `FILTER(expr)` | Default + SIRS + Facilities | `/api/search` & NARA Search (kompilasi AST boolean) |
| `backend/app/services/dbpedia_service.py` (L67) | `get_dbpedia_info()` | `SELECT` + `OPTIONAL` | External (`dbpedia.org/sparql`) | `/api/external/city/{city}` & NARA `region` |

---

## 2. Audit Penggunaan Konstruksi SPARQL

| Konstruksi | Status di Aplikasi | Keterangan |
|---|---|---|
| `PREFIX`, `SELECT`, `DISTINCT`, `WHERE`, `OPTIONAL`, `FILTER`, `ORDER BY`, `LIMIT`, `OFFSET` | **Aktif di Produksi** | Digunakan di `sparql_service.py` dan `hybrid_search.py`. |
| `ASK` | **Aktif di Produksi** | Digunakan di `rdf_loader.py` untuk cek ketersediaan Fuseki & graph. |
| `CONSTRUCT` | **Aktif di Produksi** | Digunakan di `/rs/{id}.rdf`, `/rs/{id}.ttl`, dan `/data/hospitals.rdf`. |
| `UNION`, `GRAPH`, `BIND`, `VALUES`, `EXISTS`, `REGEX`, `GROUP BY`, `COUNT`, `GROUP_CONCAT` | **Aktif di Produksi** | Digunakan di `hybrid_search.py`, `sparql_service.py`, `api.py`. |
| `NOT` / negasi (`!EXISTS`) | **Aktif di Produksi** | Dikompilasi oleh `hybrid_search.py` untuk query `selain`/`tanpa`. |
| Property Path (`/`) | **Aktif di Produksi** | Contoh: `hf:beradaDiKabupatenKota/rdfs:label`, `hf:memilikiFasilitas/rdfs:label`. |
| `DESCRIBE` | **Didukung di Playground (`/sparql`)** | Diizinkan oleh `sparql_guard.py`, namun tidak dipakai oleh endpoint `/api/*`. |
| `MINUS`, `HAVING`, `SUM`, `AVG`, `MIN`, `MAX`, Subquery | **Demo / Playground** | Tidak dipakai oleh kode aplikasi inti, namun valid dijalankan di Fuseki & `/sparql/query`. |
| `SERVICE` (Federated Query) | **Diblokir di `/sparql/query`** | Diblokir oleh `sparql_guard.py` demi mencegah SSRF; `dbpedia_service.py` memakai HTTP GET terpisah. |

---

## 3. Evaluasi Kritis: SPARQL vs Python Filtering

- **Pencarian Utama (`/api/search`)**: **TIDAK** sekadar mengambil semua RDF lalu memfilter di Python. `hybrid_search.py` mengompilasi pohon logika boolean (`AND`, `OR`, `NOT`, `EXISTS`, `GRAPH`, `VALUES`, `REGEX`) menjadi query SPARQL `SELECT DISTINCT ?rs WHERE { ... FILTER(expr) }` yang dieksekusi langsung di Fuseki.
- **Peran Snapshot 30 Detik**: Snapshot SPARQL (`BASE`, `FACTS`, `HOURS`, `CONCEPTS`) digunakan untuk membangun indeks leksikon SKOS/sinonim, skor relevansi deterministik, dan pencocokan jam operasional yang membutuhkan parsing hari/jam Asia/Jakarta.
- **Kekurangan**: Pada `sparql_service.py` (`to_hospital()`), atribut `direktur`, `kepemilikan`, `luas_tanah`, `luas_bangunan`, `email`, dan `jam_operasional` masih dibaca dari file JSON lokal (`enrichment_service.py`), padahal data tersebut sebagian sudah dimodelkan di named graph enrichment Fuseki.
