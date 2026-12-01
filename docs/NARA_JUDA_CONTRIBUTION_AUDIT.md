# Audit Kontribusi Chatbot Juda Benhur Turnip (`93d3ef72`) & Analisis Integrasi dengan NARA 3.0

**Tanggal Audit:** 2026-11-28  
**Mode:** READ-ONLY Audit & Analisis (tidak ada modifikasi kode, merge, atau commit)  
**Target Commit:** `93d3ef724ec7732386f0eefc8e381a4ac1c26069`

---

## 1. Ringkasan Eksekutif

Kontribusi chatbot yang dikembangkan oleh **Juda Benhur Turnip** (`juda-rgb`) pada commit **`93d3ef724ec7732386f0eefc8e381a4ac1c26069`** (`"fitur chatbot advance"`, 19 November 2026) **benar-benar masuk ke branch `main` dan `origin/main`**, bukan hilang karena gagal merge.

Alasan utama fitur tersebut terasa "tidak lagi terlihat" di aplikasi saat ini adalah **pergantian entry point pada commit `2228ce44dd5565d2719df0b6c371689610fe52dd`** (25 November 2026, `"Update CariSehat and clean project artifacts"` oleh Dennis Pamungkas), di mana fungsi `process_chat_message` di `backend/app/services/chatbot_service.py` diganti namanya menjadi `process_chat_message_legacy`, lalu `process_chat_message` diarahkan ke arsitektur **NARA 3.0** (`backend/app/services/chatbot/engine.py`).

Meskipun demikian, **sebagian besar fondasi penting karya Juda tetap aktif dan dipakai langsung oleh NARA 3.0** (seperti `routers/chat.py`, `hospital_repo.py`, `fuzzy_search.py`, `chatbot/resolver.py`, dan `haversine_distance`), sementara modul NLU/formatter versi lama (`intents.py`, `scope.py`, `models.py`, `process_chat_message_legacy`) tersimpan di repository dalam kondisi tidak dipanggil oleh alur produksi. Beberapa komponen leksikon milik Juda—khususnya pemetaan lengkap 33 kabupaten/kota beserta singkatan & ibu kotanya (`KABKOTA_MAP`) serta filter anti-false-positive (`NON_HOSPITAL_PATTERNS`)—layak diadaptasi ke `hybrid_search.py` / `engine.py` untuk meningkatkan kualitas NARA 3.0 tanpa mengembalikan arsitektur lama.

---

## 2. Identitas Commit Juda

- **Commit Hash:** `93d3ef724ec7732386f0eefc8e381a4ac1c26069`
- **Author & Committer:** `juda-rgb <judabenhur3104@gmail.com>`
- **Tanggal:** Thu Nov 19 20:25:20 2026 +0700
- **Commit Message:** `fitur chatbot advance`
- **Parent Commit:** `6fccdf9f0c17e97e0b74d69d6ecc078854dfa157`
- **Branch yang Memuat Commit:** `main`, `remotes/origin/main`, `remotes/origin/feat/msbd-poliklinik-pasien-ulasan`
- **Cakupan Perubahan:** 25 file diubah (`+4.369` baris ditambahkan, `-308` baris dihapus).

---

## 3. Daftar Kontribusi Aktual pada Commit `93d3ef72`

Berdasarkan pemeriksaan diff aktual `93d3ef72`:

1. **Penghapusan Ketergantungan LLM Eksternal (`config.py`, `docker-compose.yml`):**
   - Menghapus `gemini_api_key` dan `gemini_model` sehingga chatbot menjadi 100% lokal, deterministik, dan bebas biaya/kuota API eksternal.
2. **Peningkatan API Router Chatbot (`backend/app/routers/chat.py`):**
   - Menambahkan validasi koordinat `lat`/`lon` (`@field_validator`), dukungan `history`, `state` (konteks multi-turn), `location_status`, serta endpoint `GET /api/chat/health`.
3. **Repositori Tunggal RS Fuseki + Fallback RDFLib (`backend/app/services/hospital_repo.py`, 308 baris):**
   - Menyediakan akses terpadu data 206 RS dari Fuseki dengan cache in-memory & fallback `.ttl` lokal.
4. **Fuzzy Search & Alias (`backend/app/services/fuzzy_search.py`, +199/-...):**
   - Penambahan normalisasi teks dan alias nama rumah sakit.
5. **Helper Query SPARQL (`backend/app/services/sparql_service.py`, +138 baris):**
   - Menambahkan `build_emergency_query`, `build_bpjs_query`, `build_facility_query` beserta helper async-nya.
6. **Paket Modular `backend/app/services/chatbot/`:**
   - `models.py` (397 baris): `KABKOTA_MAP` (33 kab/kota + ibu kota + singkatan seperti `taput`, `tapteng`, `tapsel`, `madina`, `labura`, `labusel`, `nisel`), `LAYANAN_SYNONYMS`, `FASILITAS_SYNONYMS`, `EMERGENCY_KEYWORDS`, `EMPATHY_TRIGGERS`, quick replies (`QR_*`), disclaimer medis.
   - `intents.py` (262 baris): `classify_message_intent()`, `extract_search_entities()`.
   - `resolver.py` (224 baris): `resolve_hospital_name()`, `clean_hospital_query()`, `extract_attribute()`.
   - `scope.py` (215 baris): Whitelist scope classifier, `NON_HOSPITAL_PATTERNS` (mencegah false positive domain non-medis seperti cuaca, kuliner, otomotif, dan kata jebakan seperti `matahari` -> `mata`), `STOPWORDS_CITY`, `match_city()`.
   - `formatters.py` (546 baris): Formatter Markdown per intent (`DETAIL`, `ATRIBUT`, `LIST_FILTER`, `NEARBY`, `COMPARE`, `DISAMBIGUASI`, `NOT_FOUND`, `EMERGENCY`, `OUT_OF_SCOPE`, `CLINIC_EXPLAIN`) + `haversine_distance()` + `pick_template()` anti-pengulangan.
7. **Orkestrator Chatbot (`backend/app/services/chatbot_service.py`, 880+ baris):**
   - Mengelola `process_chat_message()` lengkap dengan state multi-turn, paginasi, disambiguasi, dan GPS hanya untuk pertanyaan kedekatan.
8. **Suite Pengujian & Skrip Bantu:**
   - Menambahkan `tests/test_chatbot_rdf_local.py` (579 baris), `tests/test_chatbot_scenarios.py` (366 baris), `tests/test_intent_quick.py` (85 baris), `tests/run_tests.py`, `backend/debug_intents.py`, dan 6 skrip `scratch/test_*.py`.

---

## 4. Perbandingan dengan NARA 3.0 Saat Ini

Pada arsitektur aktif saat ini, `POST /api/chat` (`backend/app/routers/chat.py`) memanggil `process_chat_message` dari `chatbot_service.py`, yang sejak commit `2228ce4` langsung mereferensikan `app.services.chatbot.engine.process` (**NARA 3.0**).

Perbedaan mendasar NARA 3.0 dibanding NARA 2.0 (Juda):
- **Query Planning & Search:** NARA 3.0 menggunakan `QueryPlan` (`planning.py`) + kompilasi boolean AST (`AND`, `OR`, `NOT`, SKOS `skos:narrower`, named graph SIRS/Facilities) via `hybrid_search.py` langsung ke Fuseki, menggantikan pencocokan filter datar pada `intents.py`.
- **Response Format:** NARA 3.0 mengembalikan JSON terstruktur (`kind`, `hospitals`, `comparison`, `regional_info`, `quick_replies`) yang dirender oleh `NaraRichResponse.jsx`, menggantikan output Markdown panjang di `formatters.py`.
- **Kebijakan Fakta & Keamanan:** NARA 3.0 membatasi klaim BPJS/fasilitas yang belum terverifikasi (`sirs.py` & OWA), menambahkan rate limiter (`check_rate`), serta `is_emergency()` berbasis klausa (mengabaikan kalimat negasi/hipotetis seperti *"saya tidak sesak napas"* atau *"apa itu stroke?"*).

---

## 5. Penyebab Fitur Hilang atau Tergantikan (Bukti Riwayat Git)

Penelusuran `git log 93d3ef72..HEAD` membuktikan perubahan terjadi secara bertahap dan wajar akibat evolusi arsitektur (bukan konflik merge yang menghapus paksa):

1. **`93d3ef72` (19 Nov 2026, Juda Benhur Turnip):** Memperkenalkan NARA 2.0 modular (`chatbot/` + `chatbot_service.py`).
2. **`86c9e78` (21 Nov 2026, Dennis Pamungkas):** Menyesuaikan `formatters.py`, `intents.py`, `models.py`, `resolver.py`, `scope.py`, dan `chatbot_service.py` dengan data SIRS terbaru.
3. **`587fe9e` (24 Nov 2026, Dennis Pamungkas):** Penyesuaian minor `formatters.py` dan `chatbot_service.py`.
4. **`2228ce4` (25 Nov 2026, Dennis Pamungkas):** Memperkenalkan **NARA 3.0** (`engine.py` + `planning.py`). Di `chatbot_service.py` baris 194, fungsi milik Juda diubah namanya menjadi `process_chat_message_legacy`, dan pada baris 660 ditambahkan `from app.services.chatbot.engine import process as process_chat_message`.

---

## 6. Matriks Integrasi & Analisis Kompatibilitas

| Fitur Juda | Bukti Commit / File | Status pada NARA Sekarang | Implementasi NARA Terkait | Potensi Konflik | Manfaat Integrasi | Rekomendasi |
|---|---|---|---|---|---|---|
| **Router `/api/chat` (`lat`, `lon`, `state`, `history`, `/chat/health`)** | `93d3ef72` / `backend/app/routers/chat.py` | **MASIH AKTIF** | `chat.py` (L26-L93) | Rendah (sudah menyatu) | Tinggi | **Pertahankan implementasi sekarang** |
| **Repositori Tunggal `hospital_repo.py` & `fuzzy_search.py`** | `93d3ef72` / `hospital_repo.py`, `fuzzy_search.py` | **MASIH AKTIF** | `engine.py` (L11, L173, L227), `hybrid_search.py` (L19) | Rendah | Tinggi | **Pertahankan implementasi sekarang** |
| **Entity & Name Resolver (`resolve_hospital_name`, `clean_hospital_query`, `extract_attribute`)** | `93d3ef72` / `chatbot/resolver.py` | **MASIH AKTIF** | `engine.py` (L15, L154, L177, L181) | Rendah | Tinggi | **Pertahankan implementasi sekarang** |
| **Perhitungan Jarak (`haversine_distance`)** | `93d3ef72` / `chatbot/formatters.py` (L54) | **MASIH AKTIF** | `engine.py` (L16, L218) | Rendah | Tinggi | **Pertahankan implementasi sekarang** |
| **Kamus Wilayah Lengkap 33 Kab/Kota + Ibu Kota + Singkatan (`KABKOTA_MAP`)** | `93d3ef72` / `chatbot/models.py` (L18-L130) | **TERSIMPAN TETAPI TIDAK AKTIF** (hanya sebagian kecil ada di `hybrid_search.py`) | `hybrid_search.py` (L190-L225) | **Rendah** (penambahan dictionary region di `snapshot()`) | **Tinggi** (menutup singkatan seperti `taput`, `tapteng`, `tapsel`, `madina`, `labura`, `labusel`, `nisel`, `pandan`, `sipirok`, `aek kanopan`) | **Adaptasi fitur ke arsitektur NARA** |
| **Whitelist Scope & Anti-False-Positive (`NON_HOSPITAL_PATTERNS`, `STOPWORDS_CITY`)** | `93d3ef72` / `chatbot/scope.py` (L51-L76) | **TERSIMPAN TETAPI TIDAK AKTIF** | `engine.py` (L125-L134) & `hybrid_search.py` | **Sedang** (jangan memblokir kata yang sah dalam konteks RS) | **Sedang-Tinggi** (mencegah pertanyaan cuaca/kuliner/otomotif/jebakan kata `"matahari"` salah masuk ke pencarian) | **Adaptasi fitur ke arsitektur NARA** |
| **Klasifikasi Intent & Ekstraksi Datar (`classify_message_intent`, `extract_search_entities`)** | `93d3ef72` / `chatbot/intents.py` | **TERGANTIKAN** | `planning.py` (`QueryPlan`) + `hybrid_search.py` (`parse`) | **Tinggi** (konflik logika: tidak mendukung boolean `AND`/`OR`/`NOT` & SKOS) | Rendah | **Tidak perlu diintegrasikan karena redundan** |
| **Orkestrator `process_chat_message_legacy`** | `93d3ef72` / `chatbot_service.py` (L194) | **TERSIMPAN TETAPI TIDAK AKTIF** | `chatbot/engine.py` | **Tinggi** (konflik state, schema respons, & kebijakan SIRS) | Rendah | **Pertahankan implementasi sekarang** |
| **Formatter Markdown (`format_detail_rs`, `format_list_filter`, dll.)** | `93d3ef72` / `chatbot/formatters.py` | **TERGANTIKAN** | `engine.py` + `NaraRichResponse.jsx` | **Tinggi** (merusak UI kartu React & memunculkan klaim BPJS lama yang belum terverifikasi) | Rendah | **Tidak perlu diintegrasikan karena redundan** |
| **Query Helper `build_bpjs_query`, `build_facility_query`** | `93d3ef72` / `sparql_service.py` | **TERSIMPAN TETAPI TIDAK AKTIF** | `hybrid_search.py` (`FACTS`, `atom_expr`) | Sedang (memakai predikat legacy `hf:memilikiFasilitas`, bukan named graph `facilities-evidence`) | Rendah | **Tidak perlu diintegrasikan karena redundan** |

---

## 7. Fitur yang Layak Diintegrasikan (Nilai Tambah Terukur)

1. **Kelengkapan Pemetaan Wilayah (`KABKOTA_MAP` dari `chatbot/models.py`):**
   - **Nilai Tambah:** NARA 3.0 saat ini belum mengenali banyak singkatan & pusat kecamatan/kabupaten populer di Sumatera Utara (`taput`, `tapteng`, `tapsel`, `madina`, `labura`, `labusel`, `nisel`, `pandan`, `sipirok`, `teluk dalam`, `aek kanopan`, `kotapinang`, `pematang raya`, `limapuluh`, `salak`). Memasukkan pemetaan ini ke `hybrid_search.py` meningkatkan akurasi pemahaman lokasi secara langsung tanpa mengubah arsitektur.
2. **Guard Topik Non-Medis & Kata Jebakan (`NON_HOSPITAL_PATTERNS` dari `chatbot/scope.py`):**
   - **Nilai Tambah:** Pada NARA 3.0 (`engine.py` L125-L134), guard out-of-scope baru mencakup kota luar Sumut, rating/biaya, dan gejala medis. Mengadaptasi pola non-medis yang jelas (mis. resep masakan, prakiraan cuaca, lelucon, puisi, tebak-tebakan) mencegah NARA 3.0 melakukan pencarian RS yang tidak relevan saat pengguna bertanya di luar domain.

---

## 8. Rencana Integrasi Aman (Jika Disetujui)

1. **Adaptasi Singkatan & Ibu Kota Wilayah ke `hybrid_search.py` (Prioritas 1 — Risiko Rendah):**
   - **Lokasi:** `backend/app/services/hybrid_search.py` (fungsi `snapshot()`, blok `# Regions (33 Kab/Kota)`).
   - **Mekanisme:** Tambahkan singkatan resmi dan ibu kota kabupaten dari `KABKOTA_MAP` (`chatbot/models.py`) ke dictionary `vocabulary` di `snapshot()`, dengan tetap mengecualikan kata ambigu bila berdiri sendiri tanpa konteks lokasi.
   - **Pengujian:** Jalankan uji pencarian `/api/search` dan `/api/chat` untuk `"cari rs di taput"`, `"rs di madina"`, `"rs di labura"`, `"rs di tapteng"` serta regresi `tests/test_nara3.py`.
2. **Adaptasi Guard Out-of-Scope Non-Medis ke `engine.py` (Prioritas 2 — Risiko Rendah-Sedang):**
   - **Lokasi:** `backend/app/services/chatbot/engine.py` (sekitar baris 125–134).
   - **Mekanisme:** Tambahkan pengecekan regex terbatas untuk topik non-rumah-sakit yang jelas (cuaca, resep, lelucon, puisi, coding) **hanya jika** tidak ada kata kunci RS/medis (`\b(rs|rumah sakit|dokter|poli|igd|ugd|icu)\b`) agar tidak memicu false positive.
   - **Pengujian:** Uji pertanyaan out-of-scope (`"resep nasi goreng"`, `"cuaca medan"`, `"ceritakan lelucon"`) serta pastikan pertanyaan valid yang mengandung kata mirip (`"rs mata"`, `"rs di pandan"`) tetap lolos.

---

## 9. Rekomendasi Akhir & Jawaban Tegas

- **Apa saja yang sebenarnya dikembangkan Juda?**  
  Juda membangun fondasi chatbot lokal rule-based CariSehat (NARA 2.0) pada commit `93d3ef72`: menghapus ketergantungan Gemini API, memperbarui `routers/chat.py`, membuat `hospital_repo.py`, `resolver.py`, `intents.py`, `scope.py`, `models.py`, `formatters.py`, `chatbot_service.py`, serta menambahkan suite uji lokal.
- **Apakah fitur tersebut benar-benar hilang?**  
  **Tidak hilang.** Seluruh file tetap ada di repository `main`, dan **4 komponen inti karya Juda (`routers/chat.py`, `hospital_repo.py`, `fuzzy_search.py`, `chatbot/resolver.py`, plus `haversine_distance`) masih aktif dipakai langsung oleh NARA 3.0**.
- **Mengapa fitur tersebut tidak terlihat pada versi sekarang?**  
  Karena pada commit `2228ce4`, orkestrator `process_chat_message` di `chatbot_service.py` diganti namanya menjadi `process_chat_message_legacy` dan entry point-nya dialihkan ke `chatbot/engine.py` (NARA 3.0) yang memakai `QueryPlan` + `hybrid_search.py` + respons kartu JSON.
- **Apakah kontribusi Juda dapat dikolaborasikan dengan NARA saat ini?**  
  **Ya, secara selektif pada level komponen/data leksikon**, bukan dengan mengembalikan `process_chat_message_legacy` secara utuh.
- **Apa saja yang berpotensi bertabrakan?**  
  Menggabungkan kembali `intents.py`, `formatters.py` (Markdown + klaim BPJS lama), atau `process_chat_message_legacy` akan bertabrakan langsung dengan `QueryPlan`, `hybrid_search.py` (boolean/SKOS/OWA), schema JSON `NaraRichResponse.jsx`, dan kebijakan verifikasi data SIRS Kemenkes.
- **Bagian mana yang sebaiknya diintegrasikan?**  
  Pemetaan singkatan & ibu kota 33 kabupaten/kota (`KABKOTA_MAP` di `models.py`) ke `hybrid_search.py`, serta pola guard non-medis (`NON_HOSPITAL_PATTERNS` di `scope.py`) ke `engine.py`.
- **Bagian mana yang sebaiknya tidak diintegrasikan?**  
  `process_chat_message_legacy`, `intents.py`, `format_detail_rs`/`format_list_filter` di `formatters.py`, dan query helper `build_bpjs_query`/`build_facility_query` di `sparql_service.py` karena sudah tergantikan oleh arsitektur NARA 3.0 yang lebih akurat dan aman.
- **Apakah integrasi berpotensi meningkatkan kualitas chatbot?**  
  **Ya.** Adaptasi `KABKOTA_MAP` dan guard non-medis ke NARA 3.0 akan meningkatkan akurasi pemahaman lokasi Sumatera Utara dan ketepatan penolakan topik di luar domain tanpa menimbulkan regresi UI maupun keamanan.
