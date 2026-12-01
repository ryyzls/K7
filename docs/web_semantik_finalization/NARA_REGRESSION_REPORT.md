# Laporan Regresi NARA 3.0 & Hybrid Semantic Search — CariSehat

## 1. Rekonsiliasi Perbedaan Benchmark (54,35% vs 98,55%)

- **`docs/CHATBOT_BENCHMARK_SUMMARY.json` (54,35% / 75 dari 138):** Merupakan hasil benchmark **NARA 2 (legacy)** (`process_chat_message_legacy`), bukan engine NARA 3.0 yang berjalan di produksi (`backend/app/services/chatbot/engine.py`).
- **Deployment Aktual:** Container `carisehat-api` menjalankan **NARA 3.0** (`chatbot/engine.py` + `planning.py` + `hybrid_search.py`).

---

## 2. Perbaikan Edge Case & Hasil Uji Live Pasca-Finalisasi

| Skenario Uji | Sebelum Finalisasi | Sesudah Finalisasi | Bukti Output Aktual |
|---|---|---|---|
| `"Halo NARA"` | Gagal ke fallback FAQ | **PASS (`GREETING`)** | `"Halo, saya NARA. Cari rumah sakit, layanan medis, atau informasi rumah sakit di Sumatera Utara."` |
| `"cari rs di tarutung"` | 0 hasil (`tarutung` tidak dikenal) | **PASS (`hospital_list`, 2 RS)** | Terpetakan ke `Kab. Tapanuli Utara` (19,20 ms di `/api/search`). |
| `"Nomor telepon yang pertama?"` | Gagal ke disambiguasi | **PASS (`contact`)** | `"Telepon: 061-8360542."` |
| `"Yang kedua saja"` | Belum diuji | **PASS (`detail`)** | `"RS Umum Murni Teguh Memorial Hospital — Kota Medan, kelas A."` |
| `"Bandingkan dengan yang terakhir"` | Belum diuji | **PASS (`comparison`, 2 RS)** | `"Perbandingan berdasarkan data yang tercatat."` |
| `"rumah sakit di medan tanpa icu"` | Error / 0 tanpa penjelasan OWA | **PASS (OWA-safe `empty`)** | Di `/api/search`: `total=0` dengan notice OWA eksplisit (`kapasitas ICU = 0` vs status belum tercatat). Di NARA: `kind=empty` tanpa crash. |
| `"info wilayah Kota Medan"` | Timeout 8s (`unavailable`) | **PASS (`region`)** | `"Informasi wilayah dari DBpedia."` (memakai cache + `owl:sameAs` + `dbo:wikiPageRedirects`). |

---

## 3. Verifikasi Grounding & Keamanan

- Seluruh jawaban fakta rumah sakit NARA 3.0 bersumber dari `hybrid_search.search()` (Fuseki SPARQL), `sp.get_hospital()` (Fuseki), `compare_hospitals()`, `find_alternatives()`, `enrichment_service`, dan `dbpedia_service` (untuk info wilayah).
- Tidak ada LLM/embedding/vector DB yang ditambahkan; gejala darurat tetap langsung ditangani oleh `is_emergency()`.
