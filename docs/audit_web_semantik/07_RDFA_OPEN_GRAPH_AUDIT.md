# Audit RDFa & Open Graph Protocol — CariSehat

## 1. Audit Implementasi RDFa

### Lokasi & Mekanisme
- **Template:** `backend/app/templates/rs_detail.html` (baris 2, 430–542)
- **Router:** `backend/app/routers/semantic.py` (`GET /rs/{rs_id}`, baris 32–52)

### Elemen RDFa yang Terverifikasi pada HTML Hasil Render Server
Pengujian HTTP langsung (`GET http://127.0.0.1:8000/rs/rs-001` dan `GET http://127.0.0.1:8000/rs/rs-200`) membuktikan RDFa **benar-benar dirender oleh server (SSR Jinja2)** sebelum JavaScript berjalan:

| Atribut RDFa | Jumlah di `/rs/rs-001` | Jumlah di `/rs/rs-200` | Contoh Aktual pada HTML |
|---|---|---|---|
| `vocab` | 1 | 1 | `vocab="https://schema.org/"` pada `<body>` |
| `prefix` | 6 | 5 | `prefix="og: https://ogp.me/ns# hf: http://carisehat.id/ontology/"` pada `<html>` |
| `typeof` | 8 | 7 | `typeof="Hospital"`, `typeof="PostalAddress"`, `typeof="GeoCoordinates"`, `typeof="cs:PelayananTercatat"` |
| `resource` | 6 | 5 | `resource="http://localhost:8000/rs/rs-001"` |
| `property` | 36 | 34 | `property="name"`, `property="image"`, `property="url"`, `property="hf:kelas"`, `property="hf:jenis"`, `property="streetAddress"`, `property="telephone"`, `property="email"`, `property="cs:labelPelayanan"` |
| `about` | 10 | 8 | `about="http://localhost:8000/rs/rs-001"` |
| `rel` | 15 | 15 | `rel="cs:catatanPelayanan"`, `rel="cs:sumberProfil"` |
| `content` | 17 | 16 | `content="ID"`, `content="3.6114..."`, `content="2026-11-19..."` |
| `datatype` | 5 | 4 | `datatype="http://www.w3.org/2001/XMLSchema#dateTime"` |

### Evaluasi Kualitas RDFa
- **Kelebihan:** Menggunakan kombinasi standar `schema.org` (`Hospital`, `PostalAddress`, `GeoCoordinates`) dan vocabulary internal (`hf:`, `cs:`), bukan JSON-LD. Atribut yang kosong tetap aman (menggunakan guard `{% if h.lat is not none %}` sehingga tidak menghasilkan RDFa kosong yang salah).
- **Kekurangan:**
  1. `rdflib` di container backend tidak memasang plugin `pyRdfa` (`PluginException: No plugin registered for (rdfa)`), sehingga validasi ekstraksi triple RDFa membutuhkan parser eksternal (mis. `rdfa-play` atau `pyRdfa3`).
  2. Pada `rs_detail.html` baris 475, tautan website kedua tidak memakai `property="url"` (sudah ada di hero baris 453), dan blok `fasilitas` (baris 524) belum diberi `property="hf:memilikiFasilitas"` atau `schema:amenityFeature`.

---

## 2. Audit Open Graph Protocol (OGP)

### Hasil Pemeriksaan Raw HTML dari Server

| Halaman | Status HTTP | Jumlah Tag `og:*` | Detail Metadata |
|---|---|---|---|
| `/` (Landing Page) | 200 OK | **0 tag** | `frontend/index.html` **tidak memiliki tag `og:*` sama sekali**. |
| `/pencarian` (Search Page) | 200 OK | **0 tag** | SPA fallback mengembalikan `frontend/index.html` yang sama (0 tag `og:*`). |
| `/rs/rs-001` (Detail RS Lengkap) | 200 OK | **7 tag** | `og:title` (`Og Hospital`), `og:type` (`website`), `og:url` (`http://localhost:8000/rs/rs-001`), `og:image` (`http://localhost:8000/images/rs/rs-001/foto_1.jpg`), `og:description`, `og:locale` (`id_ID`), `og:site_name` (`CariSehat`). |
| `/rs/rs-200` (Detail RS) | 200 OK | **7 tag** | `og:title` (`RS Umum Wampu Norita`), `og:description` dinamis sesuai kelas & kab/kota. |

### Temuan & Kekurangan OGP
1. **Crawler Media Sosial pada Halaman Utama:** Karena `/` dan `/pencarian` adalah SPA React tanpa meta tag `og:*` di `frontend/index.html`, crawler media sosial (WhatsApp/Facebook/Twitter/LinkedIn) yang tidak mengeksekusi JavaScript tidak akan mendapatkan preview OGP untuk halaman utama.
2. **Bug Potensial `og:image` pada `rs_detail.html` (baris 14):** `<meta property="og:image" content="{{ base }}{{ h.foto or '/og-default.png' }}">` — jika `h.foto` suatu saat berupa URL eksternal (`https://...`), hasilnya akan menjadi `http://localhost:8000https://...`. (Saat ini foto lokal `/images/rs/...` sehingga aman, namun tetap berisiko).
3. **Kesimpulan Status OGP:** **PARTIAL** (berfungsi dinamis pada `/rs/{id}`, namun absen pada halaman utama `/` dan `/pencarian`).
