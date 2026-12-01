# Audit Arsitektur, Keamanan, Performa, dan Peran PostgreSQL — CariSehat

## 1. Diagram Arsitektur Aktual

```mermaid
flowchart TB
    User["Pengguna / Browser / Crawler"] -->|"HTTP :8000"| FastAPI["FastAPI Backend (carisehat-api)"]
    FastAPI -->|"Static SPA (/ , /pencarian , /peta)"| React["React + Vite + Leaflet/OSM"]
    FastAPI -->|"SSR Jinja2 (/rs/{id}, /sparql)"| SSR["HTML + RDFa + OGP + YASGUI"]
    
    FastAPI -->|"SPARQL SELECT / ASK / CONSTRUCT"| Fuseki["Apache Jena Fuseki 4.10.0 (:3030 TDB2)"]
    Fuseki --> DefaultG["Default Graph (6.132 triples: 206 RS, 33 Kab/Kota, 34 owl:sameAs)"]
    Fuseki --> SIRSG["Named Graph SIRS (93.595 triples)"]
    Fuseki --> FacG["Named Graph Facilities Evidence (5.581 triples)"]
    Fuseki --> SkosG["Named Graph SKOS Concepts (270 triples)"]
    Fuseki --> EnrichG["Named Graph Enrichment (2.837 triples)"]
    
    FastAPI -->|"Enrichment Overlay (to_hospital)"| JSONFiles["Local JSON Files (final_info_rs/*.json)"]
    FastAPI -->|"Booking, Konsultasi, Admin, RBAC"| PG["PostgreSQL 17 (:5433 -> :5432)"]
    FastAPI -->|"HTTP GET SPARQL (/api/external/city)"| DBpedia["DBpedia SPARQL Endpoint"]
    React -->|"Tiles & Routing"| MapSvc["Google Maps (Default /peta) & OpenStreetMap / OSRM"]
```

---

## 2. Matriks Sumber Data per Fitur Utama

| Fitur | Fuseki (SPARQL) | JSON Lokal (`final_info_rs` / SIRS) | PostgreSQL | Eksternal (DBpedia / OSM) |
|---|---|---|---|---|
| **Katalog & Pencarian (`/api/search`)** | **Utama** (kompilasi boolean SPARQL + snapshot) | Overlay kontak/jam di `to_hospital()` | Tidak | Tidak |
| **Detail Rumah Sakit (`/api/hospitals/{id}` & `/rs/{id}`)** | **Utama** (`build_search_query`) | Overlay direktur, email, website kandidat, jam | Opsional (`ketersediaan_kamar`, fallback `None`) | OSM link & mini-map di `/rs/{id}` |
| **Perbandingan (`/api/compare`) & Alternatif (`/alternatives`)** | **Utama** (`sp.get_hospital`) | Spesialisasi SIRS & overlay | Tidak | Tidak |
| **Chatbot NARA 3.0 (`/api/chat`)** | **Utama** (via `hybrid_search` & `sp`) | Jam operasional & overlay | Tidak | DBpedia (hanya intent `info wilayah`) |
| **Peta Interaktif (`/peta`)** | **Utama** (koordinat dari `/api/search`) | Tidak | Tidak | Google Maps (default) & OSM/OSRM |
| **Booking Kamar, Konsultasi, Admin RBAC** | Validasi ID/nama RS | Tidak | **Utama** (`booking_kamar`, `admin_users`, dll.) | Tidak |

---

## 3. Audit PostgreSQL terhadap Ketentuan Web Semantik

Query read-only langsung ke PostgreSQL (`carisehat-db`) membuktikan seluruh 17 tabel/view:
- **Tabel Semantik Kosong (0 rows):** `rumah_sakit` (**0 rows**), `kabupaten_kota` (**0 rows**), `kuota_kamar` (**0 rows**), `jadwal_konsultasi` (**0 rows**), `reservasi_konsultasi` (**0 rows**), `admin_sessions` (**0 rows**), `booking_idempotency` (**0 rows**).
- **Tabel Terisi:** `provinsi` (1), `roles` (3), `role_permissions` (26), `admin_users` (1), `booking_kamar` (1), `audit_log` (1), `schema_migrations` (1).
- **Penyebab Temuan `GROUP BY kelas HAVING COUNT(*) > 5` = 0 rows:** Karena tabel `rumah_sakit` di PostgreSQL memang **berisi 0 baris**! Seluruh 206 rumah sakit disimpan dan dilayani dari **Apache Jena Fuseki**, bukan PostgreSQL.
- **Kepatuhan Ketentuan Dosen:** **PASS** — PostgreSQL murni menjadi penyimpanan pendukung transaksional; fitur pencarian semantik dan profil RS tetap berfungsi 100% jika PostgreSQL tidak tersedia (sudah ada `try/except` fallback di `api.py` baris 81).

---

## 4. Audit Keamanan & Performa

- **SPARQL Guard (`/sparql/query`):** Memblokir **6/6** payload berbahaya (`INSERT DATA`, `DELETE WHERE`, `DROP ALL`, `SERVICE <http://169.254.169.254/...>`, `LOAD`, dan multi-statement `; DROP ALL`) dengan **HTTP 400**, serta membatasi payload maks 100 KB dan timeout 10 detik.
- **Risiko Keamanan Lokal:** `fuseki/Dockerfile` menjalankan Fuseki dengan `--update` tanpa autentikasi pada `127.0.0.1:3030` (hanya aman karena terikat `127.0.0.1`, bukan `0.0.0.0`, namun sebaiknya `--update` dinonaktifkan di produksi atau dilindungi Shiro).
- **Performa Aktual (Warm Cache):** `/api/hospitals/rs-001` mean **20,39 ms** (P95 21,51 ms); `/api/compare` mean **59,36 ms**; `/api/search` (20 skenario) mean **60,31 ms** (P95 123,62 ms); `/api/hospitals/rs-001/alternatives` mean **214,45 ms**.
