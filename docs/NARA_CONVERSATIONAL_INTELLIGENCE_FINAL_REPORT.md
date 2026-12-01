# NARA Hybrid — Conversational Intelligence Optimization Final Report

**Tanggal:** 2026-12-01  
**Branch:** `feat/integrasi-msbd-ws`  
**Konfigurasi Demo:** `NARA_LLM_ENABLED=true`, `NARA_LLM_RESPONSE_ENABLED=true`, Model: `gemini-3.5-flash-lite`  

---

## 1. Root Cause Analysis (7-Turn Percakapan Aktual)

| Turn | Input Pengguna | Sebelum Perbaikan | Root Cause Aktual |
|---|---|---|---|
| **T1** | *Aku mau bawa bapak periksa jantung, tapi jangan rumah sakit yang jauh kali dari Medan Johor. Kalau bisa kelas B dan menerima BPJS.* | `106` RS se-Sumut, #1 `RS Murni Teguh` (Kelas A, `bpjs=False`) | 1) `"jangan ... jauh dari Medan Johor"` diubah menjadi `NOT(text="rumah sakit yang jauh dari medan johor")` sehingga `Kota Medan` tidak masuk filter. 2) `BPJS` dan `Medan Johor` tidak diparse ke dalam `QueryPlan`. 3) `pref_node` gagal karena frasa `"dan menerima bpjs"` menyebabkan `pref_result` kosong, sehingga kelas B tidak memengaruhi ranking. |
| **T2** | *Medan Johor aja sebagai patokan.* | `kind: location_request`, filter & hasil T1 terhapus | `operation` jatuh ke `'new'` atau Gemini mengembalikan `SEARCH_NEARBY` tanpa koordinat GPS, lalu `location_request` menimpa `plan` sebelumnya dengan `QueryPlan()` kosong. |
| **T3** | *Kalau kelas A juga boleh sih, yang penting fasilitasnya lengkap.* | `kind: location_request` berulang | Mewarisi `plan` kosong dari T2 (`sorting='distance'`), dan belum ada operasi `EXPAND` kelas maupun ranking `facilities`. |
| **T4** | *Adam Malik jangan ya, cari alternatif lain.* | `alternatives` kosong (*"belum ada alternatif"*) | `plan` dan `ids` sudah kosong sejak T2–T3; selain itu kata `"alternatif"` memicu cabang `find_alternatives(source_id)` alih-alih mengecualikan Adam Malik dari pencarian aktif. |
| **T5** | *Coba bandingin dua pilihan teratas tadi.* | Membandingkan `rs-157` & `rs-171` (Adam Malik masih ikut) | Adam Malik gagal dikecualikan di T4; frasa `"dua pilihan teratas tadi"` tidak memiliki resolver khusus ke `last_successful_result_ids[:2]`. |
| **T6** | *Kayaknya aku lebih tertarik sama yang kedua. Fasilitasnya apa aja?* | Menampilkan Adam Malik | Mengikuti daftar perbandingan sebelumnya yang masih berisi Adam Malik. |
| **T7** | *Kasih nomor teleponnya.* | Nomor Adam Malik | Mengikuti `selected_hospital` dari T6. |

---

## 2. Verifikasi Kemampuan Aktual Dataset & Engine

Pemeriksaan langsung ke `hybrid_search.snapshot()` (206 RS di Fuseki):
- **BPJS (`hf:menerimaBPJS`):** Tersedia di dataset (`205` RS `true`, `1` RS `false` yaitu `rs-157` RS Umum Murni Teguh Memorial Hospital).
- **Kecamatan Medan Johor:** Belum ada sebagai entitas wilayah maupun titik koordinat patokan di `vocab` / dataset (hanya `Kota Medan`). Sistem kini memetakan sub-wilayah kecamatan Medan ke `Kota Medan` dan menyatakan secara jujur bahwa pengurutan jarak persis dari kecamatan tersebut belum didukung tanpa GPS perangkat.
- **EKG & Ekokardiografi:** Tidak ada di graph `diagnostics` (`0` entri), namun tercatat pada layanan SIRS RS tertentu (misal `RS Umum Siloam Dhirga Surya`). Validator NLG memastikan fasilitas ini **hanya boleh disebut** bila benar-benar ada di evidence RS terkait.

---

## 3. Keputusan Arsitektur & Perubahan File

| File | Keputusan Arsitektur |
|---|---|
| [planning.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/services/chatbot/planning.py) | Tambah `sorting='facilities'`, `operation='expand'`, `mandatory_bpjs`, `location_reference` pada `QueryPlan`. Perbaiki `normalize_message()` agar `"jangan ... jauh"` tidak diubah menjadi operator eksklusi `selain`. |
| [engine.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/services/chatbot/engine.py) | **Structured Conversation State:** Pisahkan `last_successful_plan`, `last_successful_result_ids`, `compared_hospital_ids`, `selected_hospital_id`, dan `pending`. Zero results / `location_request` tidak lagi menghapus konteks berhasil terakhir. Tambah operasi `EXPAND` (perluasan kelas `OR`/preferensi), ranking komposit (kelas preferensi + BPJS + kelengkapan fasilitas), pemetaan sub-wilayah Medan ke `Kota Medan` dengan catatan GPS jujur, serta rujukan ordinal pasca-perbandingan (`compared_hospital_ids`). |
| [llm.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/services/chatbot/llm.py) | **Entity-Grounded Validator:** Perketat `_validate_grounded_reply()` untuk memeriksa klaim per-entitas: larangan generalisasi BPJS (`semua/keduanya`) bila ada RS `bpjs != True`, larangan klaim EKG/Ekokardiografi jika tidak ada di evidence RS, larangan klaim jarak `km` tanpa `distance_km`, serta verifikasi nomor telepon terhadap evidence. |
| [test_nara_generalization.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/tests/test_nara_generalization.py) | Suite generalisasi baru yang dibekukan (Lokal vs Hybrid, zero-results recovery, sub-wilayah Medan Helvetia, topic switch/reset, validator anti-halusinasi, provider outage, medical safety). |

---

## 4. Transkrip Aktual: Sebelum vs Sesudah Perbaikan (7-Turn)

### Sebelum Perbaikan
- **T1:** `106` RS, #1 `RS Murni Teguh` (`Kelas A`, `bpjs=False`)
- **T2:** `location_request` (filter T1 hilang)
- **T3:** `location_request`
- **T4:** `alternatives` kosong
- **T5:** Membandingkan `Murni Teguh` & `Adam Malik`
- **T6:** Memilih `Adam Malik`
- **T7:** Nomor `Adam Malik`

### Sesudah Perbaikan (`NARA_LLM_ENABLED=true`, `NARA_LLM_RESPONSE_ENABLED=true`)
- **T1 (`...periksa jantung, jangan jauh dari Medan Johor. Kalau bisa kelas B dan menerima BPJS.`):** `hospital_list (total=38)` — Kota Medan, Jantung, `prefs=['B', 'BPJS']`. 5 teratas semuanya Kelas B & `bpjs=True` (`RS Bhayangkara`, `Columbia Asia Aksara`, `Columbia Asia Medan`, `Putri Hijau`, `Bina Kasih`), disertai penjelasan jujur bahwa jarak persis dari Medan Johor belum didukung tanpa GPS.
- **T2 (`Medan Johor aja sebagai patokan.`):** `hospital_list (total=38)` — Konteks tetap terjaga; menjelaskan pengurutan jarak persis dari Medan Johor belum didukung tanpa GPS.
- **T3 (`Kalau kelas A juga boleh sih, yang penting fasilitasnya lengkap.`):** `hospital_list (total=38)` — `prefs=['B', 'BPJS', 'A', 'Kelengkapan fasilitas']`. Peringkat teratas: `#1 RSUD Dr. Pirngadi (B)`, `#2 RS Siloam Dhirga Surya (B)`, `#3 RSUP H. Adam Malik (A)`.
- **T4 (`Adam Malik jangan ya, cari alternatif lain.`):** `hospital_list (total=37)` — Adam Malik (`rs-171`) dikecualikan; seluruh filter & preferensi tetap utuh.
- **T5 (`Coba bandingin dua pilihan teratas tadi.`):** `comparison` — Membandingkan `RSUD Dr. Pirngadi` dan `RS Siloam Dhirga Surya`.
- **T6 (`Kayaknya aku lebih tertarik sama yang kedua. Fasilitasnya apa aja?`):** `detail` — Memilih `#2 RS Siloam Dhirga Surya` (`rs-185`) dan menampilkan seluruh fasilitas & layanan jantung tercatat.
- **T7 (`Kasih nomor teleponnya.`):** `contact` — *"Tentu, nomor telepon RS Umum Siloam Dhirga Surya di Kota Medan adalah 061-88881900."*

---

## 5. Hasil Pengujian & Audit Suite Lama

- **`tests/test_nara_generalization.py` + `tests/test_nara_real_conversation.py`:** **12/12 PASS (0 FAIL, 0 SKIP)** dalam 41.1s (mencakup Mode Lokal & Mode Hybrid NLG Aktif).
- **API Health Live (PostgreSQL + Fuseki):** `{"postgres":"ok","fuseki":"ok","jumlah_rs":206}` ✅.
- **Audit Suite Lama (`test_chatbot_scenarios.py`, `test_chat_integration.py`):** Gagal pada environment NARA v3 karena suite lama masih mem-mock fungsi NARA v1/v2 (`sp.search_hospitals` sinkron / `chat_endpoint` tanpa `Request` / `rdflib` single graph), bukan regresi dari perubahan ini.
- **Browser Subagent:** Terkena quota `RESOURCE_EXHAUSTED (429)` pada model `flash` dan Playwright belum terpasang di host; verifikasi dilakukan langsung melalui endpoint HTTP `/api/chat` yang sama dengan UI React.

---

## 6. Keterbatasan yang Tersisa

1. **Pengurutan Jarak Kecamatan:** Dataset memiliki koordinat per RS dan entitas `KabupatenKota`, namun belum memiliki koordinat patokan tingkat kecamatan (seperti `Medan Johor`) tanpa input GPS browser pengguna.
2. **Quota Free Tier Gemini:** Penggunaan burst berturut-turut dapat memicu `429 Too Many Requests`, yang telah dimitigasi oleh circuit breaker dan fallback otomatis ke respons lokal deterministik.
