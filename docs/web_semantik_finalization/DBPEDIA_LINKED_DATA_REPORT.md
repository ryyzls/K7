# Laporan Finalisasi Integrasi DBpedia & Linked Data — CariSehat

## 1. Arsitektur Alur Linked Data Aktual

`Entitas Rumah Sakit (rs-xxx)` -> `hf:beradaDiKabupatenKota` -> `KabupatenKota` -> `owl:sameAs` (di Fuseki) -> `DBpedia URI` -> `https://dbpedia.org/sparql` (mengikuti `dbo:wikiPageRedirects`, timeout 6s, bounded retry 2x) -> `TTL Cache (24h/5m) + Persistent Snapshot (dbpedia_cache.json)` -> `Tampil di /rs/{id} & NARA`.

---

## 2. Fitur Keandalan & Provenance di `dbpedia_service.py`

1. **Resolusi `owl:sameAs` dari Fuseki:** `resolve_owl_same_as()` menanyakan Fuseki untuk triple `?ent owl:sameAs ?dbpedia`, disertai validasi regex URI `^http://dbpedia\.org/resource/[A-Za-z0-9_()%.-]+$`.
2. **Dukungan Redirect DBpedia:** Query SPARQL menggunakan `OPTIONAL { <uri> dbo:wikiPageRedirects ?redir } BIND(COALESCE(?redir, <uri>) AS ?target)` sehingga URI seperti `Padang_Sidempuan` -> `Padangsidimpuan` dan `Labuhan_Batu_Regency` -> `Labuhanbatu_Regency` otomatis terselesaikan.
3. **Caching & Negative Caching:**
   - Cache in-memory 24 jam (`POSITIVE_TTL_SECONDS = 86400`) dengan `source_mode: "cache"`.
   - Negative cache 5 menit (`NEGATIVE_TTL_SECONDS = 300`) untuk kegagalan sementara.
   - Persistent snapshot (`backend/app/data/dbpedia_cache.json`) menyimpan hasil asli DBpedia beserta `source` dan `retrieved_at` UTC (`source_mode: "snapshot_cache"` saat fallback, tidak pernah diklaim sebagai live).
4. **Pemisahan Fakta Wilayah vs Fakta Medis:** Pada `backend/app/templates/rs_detail.html`, informasi populasi, luas wilayah (`km²`), dan tautan DBpedia ditampilkan di bawah `Informasi Umum` sebagai `Info Wilayah (DBpedia Linked Data)`, terpisah dari spesialisasi, fasilitas, dan IGD rumah sakit.

---

## 3. Hasil Pengujian Seluruh 34 Entitas `owl:sameAs`

- **Total Entitas Diuji:** 34 (33 Kabupaten/Kota + 1 Provinsi Sumatera Utara).
- **Berhasil Live (Tahap 1 — langsung):** 29 / 34 (rata-rata **1.251,9 ms**).
- **Berhasil Live (Tahap 2 — setelah 1-hop `dbo:wikiPageRedirects`):** +4 / 5 (`Kab. Labuhan Batu`: pop 520.545; `Kab. Labuhan Batu Selatan`: pop 336.577; `Kab. Labuhan Batu Utara`: pop 408.749; `Kota Padang Sidempuan`: pop 236.217; rata-rata **1.532 ms**).
- **Total Berhasil Live:** **33 / 34 (97,1%)**.
- **Gagal (1 / 34):** `Kab. Batu Bara` (`http://dbpedia.org/resource/Batu_Bara_Regency`, 964,49 ms `unavailable` — entitas di DBpedia tidak memiliki properti target atau menggunakan penamaan berbeda tanpa redirect langsung).
- **Cache Hit Rate & Latency:** 4 / 5 cache hit positif pada uji ulang, rata-rata **18,33 ms** (turun ~98,5% dari 1.251,9 ms).
- **Bukti Penggunaan di Aplikasi:** `GET /rs/rs-001` (Kota Binjai) mengembalikan `dbpedia_block=True` pada HTML server.
