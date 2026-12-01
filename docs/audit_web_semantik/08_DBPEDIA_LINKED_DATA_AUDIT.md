# Audit Integrasi Dataset Eksternal (DBpedia) & OpenStreetMap — CariSehat

## 1. Audit Integrasi DBpedia (`dbpedia_service.py`)

### Implementasi di Kode Sumber
- **Endpoint Eksternal:** `https://dbpedia.org/sparql` (`backend/app/services/dbpedia_service.py`, baris 10).
- **Pemetaan Wilayah:** Dictionary statis `DBPEDIA_CITY_MAPPING` (baris 13–46), bukan membaca triple `owl:sameAs` yang sudah ada di Fuseki (`34` triple `owl:sameAs` pada `KabupatenKota` dan `Provinsi`).
- **Endpoint API:** `GET /api/external/city/{city_name}` (`backend/app/routers/chat.py`, baris 96–100).
- **Konsumsi di Aplikasi:** Hanya dipanggil oleh **Chatbot NARA** (`backend/app/services/chatbot/engine.py`, baris 146–153 untuk intent `info|profil|tentang wilayah|kota|kabupaten ...`). **Frontend React (`frontend/src/`) dan halaman detail `/rs/{id}` TIDAK memanggil endpoint ini sama sekali.**

### Hasil Pengujian Live terhadap 5 Wilayah Sumatera Utara (2026-11-26)

| Wilayah Uji | Status HTTP | Latency | `status` | `dbpedia_resource` | `population` | `abstract` |
|---|---|---|---|---|---|---|
| `Kota Medan` | 200 | 13.579,67 ms | `unavailable` | `None` | `None` | 0 char |
| `Kota Binjai` | **Timeout** | >15.022,19 ms | - | - | - | - |
| `Kota Pematang Siantar` | 200 | 7.781,73 ms | **`ok`** | `http://dbpedia.org/resource/Pematangsiantar` | `277054` | 0 char |
| `Kab. Deli Serdang` | 200 | 2.878,83 ms | `unavailable` | `None` | `None` | 0 char |
| `Kab. Asahan` | 200 | 8.381,79 ms | `unavailable` | `None` | `None` | 0 char |

### Analisis Penyebab & Kekurangan DBpedia
1. **Tingkat Kegagalan Tinggi saat Live (4/5 gagal/kosong):** Endpoint publik `dbpedia.org/sparql` sering lambat (>8 detik sehingga terkena `timeout=8.0` di `httpx.AsyncClient`), atau `FILTER(lang(?abstract) = 'id' || lang(?abstract) = 'en')` + `dbr:Deli_Serdang_Regency` tidak mengembalikan binding.
2. **Tidak Ada Caching:** Setiap permintaan melakukan query HTTP langsung ke `dbpedia.org/sparql` tanpa TTL cache atau fallback snapshot lokal.
3. **`owl:sameAs` Tidak Terpakai di Runtime:** 34 triple `owl:sameAs` di Fuseki tidak digunakan oleh `dbpedia_service.py` maupun query `SERVICE`.
4. **Tidak Terlihat di UI Utama:** Tidak ada kartu informasi wilayah DBpedia di `/rs/{id}` maupun di `/peta`.

---

## 2. Audit Integrasi OpenStreetMap & Leaflet

### Implementasi di Kode Sumber & Browser Aktual
- **Halaman Peta (`/peta` — `frontend/src/components/LeafletMap.jsx`):**
  - Menggunakan Leaflet 1.9.4 + MarkerCluster + `L.control.locate` (GPS pengguna) + `Leaflet Routing Machine` (`https://routing.openstreetmap.de/routed-foot/route/v1` dan OSRM default).
  - **Temuan Penting Browser Audit:** Layer peta **default** pada `/peta` saat pertama kali dibuka adalah **Google Maps** (`https://mt{s}.google.com/vt/lyrs=m...`) dengan atribusi `"Leaflet | © Google Maps"`, sementara OpenStreetMap (`tile.openstreetmap.org`) hanya menjadi salah satu pilihan di *layer switcher*.
- **Halaman Detail (`/rs/{id}` & `DetailPage.jsx`):**
  - Menggunakan tile layer `https://tile.openstreetmap.org/{z}/{x}/{y}.png` dengan atribusi `&copy; OpenStreetMap`, serta tautan navigasi eksternal `https://www.openstreetmap.org/?mlat=...&mlon=...`.
- **Kualitas Koordinat:** Dari 206 RS, **132 RS** memiliki koordinat spesifik (`osm`: 39, `nama`: 52, `jalan`: 41), **65 RS** masih menggunakan perkiraan titik pusat `kabkota`, dan **9 RS** tidak memiliki koordinat (`NONE`).
