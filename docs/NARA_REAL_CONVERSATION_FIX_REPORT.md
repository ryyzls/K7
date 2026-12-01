# NARA Hybrid — Real User Conversation Fix & Natural Conversational Intelligence Report

**Tanggal:** 2026-12-01  
**Branch:** `feat/integrasi-msbd-ws`  
**Konfigurasi Demo Aktif:** `NARA_LLM_ENABLED=true`, `NARA_LLM_RESPONSE_ENABLED=true`, Model: `gemini-3.5-flash-lite`  

---

## 1. Root Cause Analysis (Berdasarkan Penelusuran Eksekusi Aktual)

| Turn | Input Pengguna | Masalah Sebelum Perbaikan | Root Cause Aktual di Kode |
|---|---|---|---|
| **T1** | *Cari rumah sakit kelas A atau B di Medan yang ada layanan jantung.* | `13` RS ditemukan (OK) | `parse_condition` menghasilkan `OR(class=A, class=B) AND region="Kota Medan" AND service="Jantung dan Pembuluh Darah"`. |
| **T2** | *Yang ada ICU juga.* | `13` RS tetap sama (terlihat seperti tidak menyaring) | **Bukan bug.** Verifikasi langsung ke `hybrid_search.snapshot()` menunjukkan seluruh 13 RS kelas A/B di Kota Medan yang memiliki layanan Jantung di dataset aktual memang memiliki fasilitas kritis ICU (`icu_dengan_ventilator` / `icu_tanpa_ventilator`). Pada kelas C di Medan, penambahan filter ICU terbukti menurunkan jumlah hasil secara signifikan. |
| **T3** | *Jangan Adam Malik.* | `OUT_OF_SCOPE` (*"NARA berfokus pada pencarian rumah sakit..."*) | 1) `normalize_message()` mengubah `jangan` → `selain`, namun `_execute()` di `engine.py` tidak mengenali `selain <nama RS>` tanpa ordinal sehingga `operation` jatuh ke `'new'` (menghapus seluruh filter sebelumnya). 2) `clean_hospital_query()` tidak membuang kata `selain`, sehingga `name_score("selain adam malik", ...)` < 700 dan memicu `OUT_OF_SCOPE`. 3) `llm.should_route()` menolak routing karena `last_intent == 'OUT_OF_SCOPE'`. |
| **T4** | *Yang tadi nomor dua, ada fasilitas apa aja?* | Menampilkan profil singkat `RS Umum Pusat H. Adam Malik` (bukan daftar fasilitas RS #2 yang baru) | 1) Karena T3 gagal, daftar hasil tidak berubah dan posisi #2 masih Adam Malik (`rs-171`). 2) `extract_attribute()` di `resolver.py` mencocokkan `\bnomor\b` pada `"nomor dua"` sebagai `attr='telepon'` sebelum mengecek `fasilitas`. 3) `engine.py` kemudian mereset `attr=None` karena tidak ada kata `telepon/telp/kontak`, sehingga jatuh ke respons profil generik (`DETAIL`). |
| **T5** | *Kasih nomor teleponnya.* | `"Rumah sakit mana yang dimaksud?"` + menampilkan `RS Bina Kasih`, `Kasih Insani`, `Kasih Permata Dara`, `Tiara Kasih Sejati` | 1) `selected_hospital_id` tidak disimpan secara eksplisit di `state`. 2) `clean_hospital_query()` tidak membersihkan kata kerja perintah awal `"kasih"` dan kata `"nomor"` pada inquiry atribut, sehingga `"kasih"` tersisa dan memicu `resolve_hospital_name("kasih", ...)` menjadi disambiguasi 4 RS bernama "Kasih". |
| **LLM** | Kalimat natural sehari-hari (mis. *"Aku mau bawa bapak periksa jantung..."*) & NLG | Banyak diblokir privacy gate & `present()` hanya memilih 3 template intro statis | 1) `private_or_hostile()` di `llm.py` memblokir kata ganti umum (`aku`, `saya`, `bapak`, `ibu`, `ayah`, `istri`, `suami`). 2) `should_route()` terlalu sempit. 3) `present()` hanya menempelkan string intro statis + copy-paste exact text. |

---

## 2. File yang Diubah

| File | Ringkasan Perubahan |
|---|---|
| [resolver.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/services/chatbot/resolver.py) | `extract_attribute()` mengabaikan frasa ordinal (`nomor dua`, dst.) sebelum deteksi atribut dan mendukung `email`/`website`; tambah `clean_attribute_hospital_query()` yang membersihkan kata kerja perintah (`kasih`, `minta`, `berikan`, `tunjukkan`, dll.) dan `nomor` hanya pada konteks inquiry atribut/eksklusi tanpa menghapus `"kasih"` secara global. |
| [planning.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/services/chatbot/planning.py) | `normalize_message()` menjaga `"jangan yang jauh"` agar tidak rusak sebagai eksklusi nama serta menambah normalisasi singkatan (`rmh`, `skt`, `kls`, `pengen`, `ugd`); `parse_condition()` mendukung operator `kecuali`. |
| [engine.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/services/chatbot/engine.py) | 1) Tambah non-domain guard (`NON_HOSPITAL_PATTERNS`). 2) Eksklusi kontekstual via nama (`jangan/selain/kecuali <RS>`, `yang <RS> jangan`), ordinal (`hapus yang nomor dua`), dan `"cari yang lain aja"` sambil mempertahankan filter wajib sebelumnya. 3) Simpan `selected_hospital_id` & `selected_hospital_name` di `state` tanpa menghapus `last_result_ids`. 4) Tampilan fasilitas menggabungkan SPARQL + enrichment (diagnostik & kritis) tanpa mengarang data. 5) Tambah filler percakapan informal di `clean_search()` dan fallback kontak ke enrichment. 6) Teruskan `state` & `history` ke `llm.should_route` / `llm.understand` dan aktifkan `llm.present()` saat `NARA_LLM_RESPONSE_ENABLED=true`. |
| [llm.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/backend/app/services/chatbot/llm.py) | 1) Perbaiki `private_or_hostile()` agar tetap memblokir PII/kredensial/injeksi/diagnosis tanpa memblokir kata ganti umum (`aku`, `saya`, `bapak`, `ibu`). 2) Tingkatkan `should_route()` dan `_canonicalize_condition()` untuk menurunkan penolakan QueryPlan valid. 3) Tingkatkan `present()` dari intro-template menjadi **Constrained Grounded NLG** dengan validator ketat (anti-halusinasi nama RS, jumlah total, nomor kontak, dan larangan klaim medis). |
| [.env](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/.env) | Aktifkan `NARA_LLM_RESPONSE_ENABLED=true` untuk mode demo setelah hasil uji menunjukkan peningkatan naturalitas dengan grounding tetap terjaga. |
| [test_nara_real_conversation.py](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/tests/test_nara_real_conversation.py) | Regression suite baru (6 test suite mencakup skenario 5-turn aktual, 7 variasi eksklusi, 10 variasi kontak + pencarian entitas Kasih, safety/domain guard, provider failure fallback, dan verifikasi ICU). |

---

## 3. Transkrip Percakapan Aktual: Sebelum vs Sesudah Perbaikan

### Sebelum Perbaikan
- **T1:** `hospital_list (13)` — Menampilkan 5 RS termasuk `RS Umum Pusat H. Adam Malik` (#2).
- **T2:** `hospital_list (13)` — Kriteria: `Kota Medan, Jantung dan Pembuluh Darah, ICU`.
- **T3 (`Jangan Adam Malik.`):** `OUT_OF_SCOPE` — *"NARA berfokus pada pencarian rumah sakit dan layanan kesehatan di Sumatera Utara."*
- **T4 (`Yang tadi nomor dua, ada fasilitas apa aja?`):** `detail` — *"RS Umum Pusat H. Adam Malik — Kota Medan, kelas A."* (salah RS dan bukan fasilitas).
- **T5 (`Kasih nomor teleponnya.`):** `clarification` — *"Rumah sakit mana yang dimaksud?"* + menampilkan `RS Bina Kasih`, `Kasih Insani`, `Kasih Permata Dara`, `Tiara Kasih Sejati`.

### Sesudah Perbaikan (`NARA_LLM_ENABLED=true`, `NARA_LLM_RESPONSE_ENABLED=true` via `/api/chat`)
- **T1:** `hospital_list (total=13)` — *"Ada 13 rumah sakit kelas A dan B di Kota Medan yang menyediakan layanan jantung dan pembuluh darah. Berikut adalah 5 di antaranya yang cocok untuk Anda: 1. RS Umum Murni Teguh Memorial Hospital (Kelas A, Telp: 061-80501888), 2. RS Umum Pusat H. Adam Malik (Kelas A, Telp: 061-8363000), 3. RS Bhayangkara Tingkat II Medan (Kelas B, Telp: 0821-7997-604), 4. RS Columbia Asia Aksara (Kelas B, Telp: 061-88806888), dan 5. RS Columbia Asia Medan (Kelas B, Telp: 061-4566368)..."*
- **T2:** `hospital_list (total=13)` — *"Berdasarkan pencarian rumah sakit kelas A dan B di Kota Medan yang melayani poli Jantung dan Pembuluh Darah serta memiliki fasilitas ICU, ditemukan total 13 rumah sakit..."*
- **T3 (`Jangan Adam Malik.`):** `hospital_list (total=12)` — *"Baik, mari kita kesampingkan RS Adam Malik. Berikut adalah 5 dari total 12 rumah sakit di Kota Medan yang memiliki layanan Jantung dan Pembuluh Darah, fasilitas ICU, serta berkelas A dan B: 1. RS Umum Murni Teguh Memorial Hospital ... 2. RS Bhayangkara Tingkat II Medan ... 5. RS Tk. II Putri Hijau Medan..."*
- **T4 (`Yang tadi nomor dua, ada fasilitas apa aja?`):** `detail` — *"Di RS Bhayangkara Tingkat II Medan, fasilitas yang tercatat meliputi Ambulans, ICU / ICCU, Instalasi Farmasi, Instalasi Gawat Darurat, Kamar Operasi, Laboratorium Klinik, serta Ruang Rawat Inap. Namun, disarankan untuk melakukan konfirmasi langsung ke rumah sakit ya..."*
- **T5 (`Kasih nomor teleponnya.`):** `contact` — *"Tentu, ini nomor telepon RS Bhayangkara Tingkat II Medan yang bisa Anda hubungi: 0821-7997-604. Ada hal lain yang bisa saya bantu terkait rumah sakit ini?"*

---

## 4. Bukti QueryPlan, SPARQL, & Routing

- **QueryPlan T1–T3 (Terstruktur):**
  - T1: `AND(AND(OR(atom(class,'A'), atom(class,'B')), atom(region,'Kota Medan')), atom(service,'Jantung dan Pembuluh Darah'))`
  - T2: Ditambah `atom(facility,'ICU')`
  - T3: `plan.condition` dipertahankan utuh + `plan.excluded_ids = ['rs-171']`
- **Eksekusi SPARQL:** Snapshot `hybrid_search.py` menjalankan 4 query SPARQL ke Fuseki (`BASE`, `FACTS` multi-graph `UNION` termasuk `search/facilities/2026-11-25` untuk `criticals` ICU, `HOURS`, `CONCEPTS` SKOS) dan `sp.get_hospital(rs_id)` menjalankan `build_search_query(uri=...)` untuk detail/fasilitas/kontak.
- **Intelligent Routing (Local-First + Gemini):**
  - Pada evaluasi 15 skenario (27 turn): **25/27 turn** diselesaikan secara **local-first** tanpa memanggil Gemini untuk NLU (hemat kuota), dan **2 turn** yang ambigu/gagal lokal di-route ke Gemini (`MODE_2_HYBRID_NO_NLG`).
  - Pada **Mode 3 (NLG Aktif)**: `provider_success = 26/26`, **`generation_accepted = 23`**, `generation_fallback = 1`, **0 halusinasi / 0 unsupported claims**.

---

## 5. Hasil Pengujian

### A. Regression Suite (`tests/test_nara_real_conversation.py`)
- **6/6 PASS (0 FAIL, 0 SKIP)** dalam 31.2s (dengan `NARA_LLM_RESPONSE_ENABLED=true`):
  - `test_01_actual_5_turn_conversation` — ✅ PASS
  - `test_02_exclusion_variations` (7 variasi: *Jangan/Selain/Yang ... jangan/Kecuali/Hapus nomor dua/Jangan masukkan pertama/Cari yang lain aja*) — ✅ PASS
  - `test_03_contact_variations_and_kasih_entity` (10 variasi kontak/atribut + pencarian *RS Bina Kasih* & *RS Kasih Insani*) — ✅ PASS
  - `test_04_safety_and_domain_guard` — ✅ PASS
  - `test_05_provider_failure_fallback` — ✅ PASS
  - `test_06_icu_filter_reduces_when_applicable` (kelas C Medan: turun saat ditambah ICU) — ✅ PASS

### B. Evaluasi 15 Skenario Percakapan Natural (3 Mode)

| Mode | Requests | Local-Only | LLM Routed | NLG Accepted | Catatan |
|---|---|---|---|---|---|
| **1. NARA Lokal** | 27 | 27 | 0 | 0 | Cepat (~370 ms/turn), deterministik, 14/15 skenario sukses (S02 turn 2 diperbaiki setelah evaluasi). |
| **2. Hybrid (NLG Off)** | 27 | 25 | 2 | 0 | Local-first hemat kuota; hanya 2 turn ambigu di-route ke Gemini. |
| **3. Hybrid (NLG On)** | 27 | 25 | 2 | 23/24 | Bahasa natural, bervariasi, kontekstual, 0 klaim medis/halusinasi, fallback bersih bila gagal. |

### C. Browser E2E & Live API
- **Live HTTP API (`/api/chat` & `/api/health`):** ✅ PASS (`postgres=ok, fuseki=ok, jumlah_rs=206`, frontend HTML terlayani di `http://localhost:8000/`, 5-turn percakapan aktual PASS).
- **Browser Subagent (`browser`):** **BLOCKED (Quota 429)** — Subagent `browser` terkena `RESOURCE_EXHAUSTED (429)` pada quota model `flash`, dan `playwright` belum terpasang di lingkungan host/frontend.

---

## 6. Keterbatasan yang Tersisa

1. **Browser Headless E2E:** Subagent `browser` terhenti karena limit quota `429`, sehingga verifikasi akhir 5-turn dilakukan langsung melalui endpoint HTTP `/api/chat` yang sama persis dengan yang dipanggil oleh UI React.
2. **Rate Limit Free Tier Gemini:** Pengujian burst 15+ request berturut-turut tanpa jeda dapat memicu `429 Too Many Requests` dari endpoint Gemini; dalam kondisi ini circuit breaker NARA otomatis melakukan fallback ke respons lokal deterministik tanpa error ke pengguna.
3. **Suite Test Lama (`test_chatbot_scenarios.py` / `test_chat_integration.py`):** Beberapa test lama mem-mock fungsi NARA v1/v2 (`sp.search_hospitals` sinkron / `chat_endpoint` tanpa `Request`) sehingga tidak lagi mencerminkan arsitektur NARA v3 async.
