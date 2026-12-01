# NARA Hybrid — Final Architecture Optimization & Conversational Intelligence Report

**Tanggal:** 2026-12-02  
**Branch:** `feat/integrasi-msbd-ws`  
**Konfigurasi Demo:** `NARA_LLM_ENABLED=true`, `NARA_LLM_RESPONSE_ENABLED=true`, Model: `gemini-3.5-flash-lite`  
**Status Layanan:** `postgres=ok, fuseki=ok, jumlah_rs=206`  

---

## 1. Root Cause Analysis (Berdasarkan Execution Trace Aktual)

| Skenario | Turn | Gejala Sebelum Perbaikan | Root Cause Aktual |
|---|---|---|---|
| **A** | T1 (*...buat ibu periksa saraf. Di Medan aja, kalau bisa kelas B dan fasilitasnya banyak.*) | `0` RS ditemukan (`empty`), chip `['Saraf', 'Kota Medan', 'buat']`, pref `['B', 'Kesehatan anak']` | 1) Residual token preposisi `'buat'` menjadi `Condition(op='text', value='buat')` sehingga mencari RS bernama `"buat"`. 2) `hs.parse()` pada `pref_text` memicu `"banyak"` → `"Kesehatan anak"`. |
| **A** | T2 (*Kalau kelas A ternyata lebih lengkap, boleh juga.*) | Clarification (*"Sebutkan wilayah..."*) | Guard `"lebih lengkap"` di `engine.py` memblokir tanpa memeriksa apakah ada konteks pencarian aktif atau penyebutan kelas/fasilitas. |
| **A** | T3 (*Coba bandingin dua yang paling atas.*) | `OUT_OF_SCOPE` | Tidak mengenali frasa `"dua yang paling atas"` (serta `last_successful_result_ids` kosong akibat T1 gagal), sehingga sisa teks menjadi `text` node unknown. |
| **A** | T4 (*Aku tertarik sama pilihan kedua, kasih alamat sama nomor teleponnya dong.*) | Meminta nama RS | `extract_attribute()` hanya mengembalikan 1 atribut tunggal (`telepon` menimpa `alamat`), dan `"pilihan kedua"` tidak dikenali saat `last_successful_result_ids` kosong. |
| **B & C** | T2–T3 (*Yang punya fasilitas transplantasi jantung...* → *Kalau ga ada, balik ke pilihan sebelumnya aja.*) | Tetap `0` RS; chips: `['B', 'Kota Medan', 'Jantung...', 'Jantung...', 'transplantasi', 'balik pilihan sebelumnya']` | 1) `combine()` tidak melakukan deduplikasi atom identik (`Jantung` muncul 2x). 2) `filters()` menampilkan node `op='text'` yang tidak dikenal (`transplantasi`, `balik pilihan sebelumnya`) sebagai filter chip. 3) Belum ada operasi `RESTORE_PREVIOUS_SEARCH`. 4) Pencarian 0 hasil menimpa `current['plan']`. |
| **G13** | *Cari RS jantung di Surabaya.* (Hybrid) | Mengembalikan `106` RS Jantung di Sumut | `should_route()` di `llm.py` me-route query `OUT_OF_SCOPE` ke Gemini karena mengandung kata `rs` dan `jantung`, lalu Gemini menghapus kata `Surabaya`. |

---

## 2. Keputusan Arsitektur & File yang Diubah

Dipilih **Pendekatan B (Adaptive Hybrid)**: *Local-first* untuk permintaan deterministik yang tervalidasi, *Gemini-assisted* untuk percakapan kompleks/ambigu/NLG, dengan **Structured QueryPlan** dan **Semantic Engine (Fuseki + `hybrid_search`)** sebagai satu-satunya sumber kebenaran.

| File | Perubahan Arsitektural |
|---|---|
| [resolver.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/services/chatbot/resolver.py) | Tambah `extract_attributes(text) -> list[str]` untuk multi-attribute inquiry (mis. `['alamat', 'telepon']`); perbarui `clean_attribute_hospital_query()` agar membersihkan ordinal (`pilihan kedua`, `opsi ke-2`, `nomor dua`) dan kata kerja perintah tanpa menghapus `"kasih"` secara global. |
| [planning.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/services/chatbot/planning.py) | Tambah `operation='restore'` pada `QueryPlan`, normalisasi `bandingin` → `bandingkan`, serta **atom deduplication** pada `combine(..., 'and')` untuk mencegah filter chip ganda tanpa mengubah makna Boolean. |
| [engine.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/services/chatbot/engine.py) | 1) `filters()` hanya memancarkan atom tervalidasi (`c.op == 'atom'`) yang telah dideduplikasi. 2) Guard `"lebih lengkap"` dilonggarkan bila ada konteks pencarian atau menyebut kelas/fasilitas. 3) Implementasi **`RESTORE_PREVIOUS_SEARCH`** (`last_successful_plan` + `prev_successful_plan`). 4) Preservasi `last_successful_plan` & `active_filters` saat `total == 0` (`empty`). 5) Multi-attribute scalar formatting (`alamat` + `telepon`). 6) `COMPARE` teratas (`dua yang paling atas` / `tiga teratas`). 7) Pembersihan preposisi residual (`buat`, `banyak`, `lengkap`, `ternyata`) dan penanganan ordinal 1-turn tanpa membatalkan pencarian awal. |
| [llm.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/services/chatbot/llm.py) | Perluas `Interpretation.requested_attributes` (`max_length=4`) & `operation='restore'`; tambahkan kota luar Sumatera Utara (`jakarta`, `bandung`, `surabaya`, dll.) ke `_NON_DOMAIN_GUARD_RE` pada `should_route()` agar permintaan luar wilayah tidak bocor ke Gemini. |
| [test_nara_frozen_15.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/tests/test_nara_frozen_15.py) | Suite baru menguji Skenario A, Skenario B & C, serta **15 skenario generalisasi yang dibekukan** (Mode Lokal vs Mode Hybrid NLU+NLG). |

---

## 3. Audit Provenance BPJS & Data

- Verifikasi langsung pada `scripts/build_provenance_overlay.py`, `scripts/enrich_dataset.py`, dan `hybrid_search.snapshot()`:
  - **205 dari 206 RS** bernilai `hf:menerimaBPJS = true`, dan hanya **1 RS** (`rs-157` RS Umum Murni Teguh Memorial Hospital) bernilai `false`.
  - Nilai tersebut berasal dari aturan heuristik kepemilikan/kelas (`owner_class_rule_not_hospital_verified`, `hospital_level_bpjs_verification = not_provided`), **bukan** verifikasi individual per rumah sakit.
  - Dataset tidak diubah sesuai batasan; NARA selalu menyertakan catatan konfirmasi langsung ke rumah sakit dan validator melarang klaim generalisasi BPJS tanpa basis evidence.

---

## 4. Transkrip Aktual & Filter Chips: Sebelum vs Sesudah

### Skenario A (Sesudah Perbaikan, `/api/chat` Live)
- **T1:** `hospital_list (total=49)` — Chips: `[('service','Saraf'), ('region','Kota Medan')]`, Prefs: `['B', 'Kelengkapan fasilitas']`. #1 `RSUD Dr. Pirngadi`, #2 `RS Siloam Dhirga Surya`, #3 `RS Bhayangkara Tingkat II Medan`.
- **T2 (`Kalau kelas A ternyata lebih lengkap, boleh juga.`):** `hospital_list (total=49)` — Prefs: `['B', 'Kelengkapan fasilitas', 'A']`. `RS Murni Teguh (A)` dan `RSUP H. Adam Malik (A)` naik ke #3 dan #4.
- **T3 (`Coba bandingin dua yang paling atas.`):** `comparison` — Membandingkan `RSUD Dr. Pirngadi` dan `RS Siloam Dhirga Surya`.
- **T4 (`Aku tertarik sama pilihan kedua, kasih alamat sama nomor teleponnya dong.`):** `contact` — *"Tentu, untuk RS Umum Siloam Dhirga Surya yang ada di Kota Medan, alamatnya berada di Jl. Imam Bonjol No.6 dengan nomor telepon 061-88881900. Silakan langsung dihubungi ya!"*

### Skenario B & C (Sesudah Perbaikan, `/api/chat` Live)
- **T1:** `hospital_list (total=11)` — Chips: `[('class','B'), ('region','Kota Medan'), ('service','Jantung dan Pembuluh Darah')]`.
- **T2 (`Yang punya fasilitas transplantasi jantung juga.`):** `empty (total=0)` — Chips tetap bersih (3 item di atas, tanpa duplikasi & tanpa `'transplantasi'`).
- **T3 (`Kalau ga ada, balik ke pilihan sebelumnya aja.`):** `hospital_list (total=11)` — Memulihkan 11 RS sebelumnya dengan chips persis 3 item: `B`, `Kota Medan`, `Jantung dan Pembuluh Darah` (tanpa `'balik pilihan sebelumnya'`).
- **T4:** `comparison` — `RS Bhayangkara Tingkat II Medan` vs `RS Columbia Asia Aksara`.
- **T5:** `contact` — `061-88806888` (`RS Columbia Asia Aksara`).

---

## 5. Hasil Pengujian & Statistik Gemini

### A. Total Suite NARA (3 File Test, 15 Test Cases)
- **`tests/test_nara_frozen_15.py` + `tests/test_nara_generalization.py` + `tests/test_nara_real_conversation.py`:** **15/15 PASS (0 FAIL, 0 SKIP)** dalam 61.99s.

### B. Perbandingan 15 Skenario Generalisasi Beku (Local vs Hybrid NLG)

| Metrik | Mode Lokal | Mode Hybrid (NLU + NLG) |
|---|---|---|
| **Skor Kelulusan** | **15/15 PASS** (24/24 turn) | **15/15 PASS** (24/24 turn) |
| **Total Latency (24 turn)** | `1,201 ms` (~50 ms/turn) | `9,987 ms` (~416 ms/turn) |
| **Gemini Calls** | `0` | `12` (`provider_success=8`, `errors=4` akibat burst 429) |
| **Token Consumption** | `0` | `7,494` prompt + `545` completion |
| **NLG Accepted / Fallback** | N/A | `8` NLG accepted, fallback bersih saat 429 |
| **Unsupported Claims** | `0` | `0` |

### C. Live API & Audit Suite Lama
- **Live API (`/api/health` + `/api/chat`):** `postgres=ok, fuseki=ok, jumlah_rs=206` ✅; Skenario A (4/4) & B/C (5/5) PASS.
- **Suite Lama (`test_chatbot_scenarios.py`, `test_chat_integration.py`):** Gagal bukan karena regresi, melainkan kontrak test usang (mem-mock `sp.search_hospitals` sinkron NARA v1/v2 dan `chat_endpoint` tanpa objek `Request`).
- **Browser Subagent:** Terkena limit quota `RESOURCE_EXHAUSTED (429)` pada model `flash`; seluruh payload/state UI diverifikasi langsung via HTTP `/api/chat` pada container yang melayani React frontend di `http://localhost:8000/`.

---

## 6. Panduan Demo Singkat (Pertanyaan Baru di Luar Tuning)

1. *"Carikan rumah sakit di Binjai yang punya layanan mata dan UGD 24 jam."*
2. *"Kalau ada ICU lebih bagus lagi."*
3. *"Coba bandingkan dua pilihan teratas."*
4. *"Yang pertama alamat sama nomor teleponnya apa?"*
5. *"Tambah filter bedah saraf super khusus."* → (0 hasil, konteks tetap aman) → *"Balik ke pencarian sebelumnya aja."*
