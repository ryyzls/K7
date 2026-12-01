# Gap Analysis & Action Plan — CariSehat

## P0 — Persyaratan Wajib Belum Tersedia / Kritis

1. **Presentasi (PPT) & Paper Jurnal Belum Ada di Repository**
   - **Bukti:** Pencarian `*.ppt*`, `*.pdf`, `*.doc*`, `*.tex` di `D:\TI 26\Tubes WS MSBD\K7` mengembalikan 0 file.
   - **Dampak:** Bobot gabungan **50% (Presentasi 20% + Dokumentasi 30%)** belum dapat dinilai.
   - **Rekomendasi:** Susun slide presentasi dan naskah paper jurnal mengikuti checklist pada `12_PRESENTATION_READINESS.md` dan `13_JOURNAL_READINESS.md` menggunakan metrik aktual audit ini.

2. **Integrasi Live DBpedia Gagal/Timeout pada 4 dari 5 Wilayah Uji**
   - **Bukti:** Uji live `/api/external/city/{city}`: `Kota Medan` (13,58s `unavailable`), `Kota Binjai` (>15s timeout), `Kab. Deli Serdang` (2,88s `unavailable`), `Kab. Asahan` (8,38s `unavailable`); hanya `Kota Pematang Siantar` (`ok`, 7,78s).
   - **Penyebab Teknis:** `backend/app/services/dbpedia_service.py` tidak memiliki cache, timeout 8 detik terlalu singkat untuk endpoint publik DBpedia, dan tidak memakai triple `owl:sameAs` dari Fuseki.
   - **Rekomendasi:** Tambahkan TTL cache in-memory/disk untuk hasil DBpedia, perbaiki query fallback bahasa (`en`/`id` optional terpisah), gunakan `owl:sameAs` dari Fuseki, dan tampilkan kartu info wilayah DBpedia di `/rs/{id}` (`rs_detail.html`).
   - **Risiko Regresi:** Rendah.

---

## P1 — Kekurangan Penting yang Memengaruhi Penilaian

3. **Open Graph Protocol (OGP) Absen di Halaman Utama (`/`) & Pencarian (`/pencarian`)**
   - **Bukti:** `GET /` dan `GET /pencarian` mengembalikan `frontend/index.html` dengan **0 tag `og:*`**.
   - **Rekomendasi:** Tambahkan meta tag `og:title`, `og:type`, `og:url`, `og:image`, `og:description`, `og:site_name`, `og:locale` di `frontend/index.html`, dan perbaiki guard URL absolut pada `og:image` di `backend/app/templates/rs_detail.html` (L14).

4. **Layer Default Peta `/peta` Menggunakan Google Maps, Bukan OpenStreetMap**
   - **Bukti:** Hasil inspeksi browser pada `http://localhost:8000/peta` menampilkan tile `mt2.google.com` dan atribusi `"Leaflet | © Google Maps"`.
   - **Rekomendasi:** Jadikan `osmLayer` (`tile.openstreetmap.org`) sebagai layer default di `frontend/src/components/LeafletMap.jsx` agar sesuai persyaratan integrasi OpenStreetMap.

5. **Sinkronisasi Named Graph Enrichment & Ontologi OWL di Fuseki**
   - **Bukti:** `carisehat-enrichment-freeze.ttl` di disk memiliki **10.077 triple**, tetapi di Fuseki hanya **2.837 triple** karena `rdf_loader.py` (L61) melewati named graph yang sudah ada. Selain itu, `Kelompok7_CariSehat_KomB_Revisi.rdf` belum dimuat.
   - **Rekomendasi:** Perbarui mekanisme reload terukur pada `rdf_loader.py` (hanya saat diminta eksplisit dengan backup) dan pertimbangkan mengaktifkan RDFS/OWL reasoner di konfigurasi Fuseki jika ingin mendemonstrasikan inferensi formal.

6. **Perbaikan Edge Case Hybrid Search & NARA 3.0**
   - **Bukti:** Pada uji live, `"rs di medan tanpa icu"` (`hybrid_search`) mengembalikan 0 hasil; `"halo nara"`, `"cari rs di sibolga atau tarutung"`, dan `"nomor telepon yang pertama?"` pada NARA gagal resolusi.
   - **Rekomendasi:** Perbaiki kompilasi negasi fasilitas pada `hybrid_search.py`, tambahkan pemetaan ibu kota kabupaten (mis. `tarutung` -> `Kab. Tapanuli Utara`), dan perbaiki regex greeting/ordinal pada `chatbot/engine.py`.

---

## P2 — Penyempurnaan Kualitas Implementasi

7. **Penggunaan JSON Lokal pada `enrichment_service.py` vs Fuseki**
   - **Bukti:** `sparql_service.py` `to_hospital()` masih menimpa `telepon`/`website` dan membaca `direktur`, `email`, `jam_operasional` dari `backend/app/data/final_info_rs/*.json`.
   - **Rekomendasi:** Setelah named graph enrichment di Fuseki disinkronkan (10.077 triple), migrasikan pembacaan tersebut ke query SPARQL Fuseki.
8. **Perbaikan Minor UI & Keamanan Fuseki**
   - Perbaiki clipping tombol `"Lihat Detail"` di `/pencarian` (1280px) dan kontras badge `"Umum"` di `/rs/{id}`.
   - Nonaktifkan `--update` pada `fuseki/Dockerfile` untuk deployment baca-saja publik.

---

## P3 — Opsional / Pengembangan Lanjutan

9. **Kualitas Koordinat 65 RS `kabkota` & 9 RS Tanpa Koordinat:** Lengkapi geocoding spesifik agar marker tidak menumpuk di pusat kabupaten/kota.
10. **Pengisian `kuota_kamar` PostgreSQL:** Opsional untuk kebutuhan MSBD, tidak wajib untuk Web Semantik.
