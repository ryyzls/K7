# NARA Hybrid: arsitektur pengembangan lanjutan

## Pembaruan implementasi Gemini

Adapter yang sama kini menerima endpoint resmi `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` dengan allowlist exact host/path. Konfigurasi runtime target adalah `gemini-3.5-flash-lite`; external language processing belum berhasil karena generation HTTP 403.

Planner lokal kini menormalisasi framing/singkatan, mengenali nomor hasil secara terpisah dari telepon, menyimpan pengecualian referensi, membaca pencarian fasilitas singkat dan perbandingan nama berkomma. Mandatory filters dan entity linker tetap. Routing melakukan casefold dan mempertimbangkan residual pendek tanpa mengirim semua pesan. Tidak ada perubahan arsitektur retrieval atau sumber fakta.

Tanggal: 1 Desember 2026. Semantic engine tetap lokal. Jika operator memilih API OpenAI-compatible, pemrosesan bahasa tertentu berlangsung di provider eksternal. Ollama diarahkan hanya ke server lokal yang diizinkan. Default LLM nonaktif.

## Audit sebelum integrasi

| Komponen | Lokasi dan perilaku existing |
|---|---|
| Entry point | `backend/app/routers/chat.py`, POST `/api/chat`; validasi payload dan rate limit |
| Service | `chatbot_service.process_chat_message` adalah alias `chatbot/engine.process`; implementasi legacy tetap disimpan |
| Understanding | `planning.normalize_message`, `parse_condition`; legacy `intents.py` dan `scope.py` |
| Entity linking | `resolver.py`, katalog `hospital_repo.py`; exact/alias/fuzzy dan disambiguasi |
| Query planner | Pydantic `Condition`, `QueryPlan`; AND/OR/NOT, new/add/remove/replace/select |
| Semantic retrieval | `hybrid_search.py`: snapshot RDF, REGEX/fuzzy, vocabulary SKOS, concept hierarchy, dynamic SPARQL |
| Conversation | State publik berisi plan, last_hospital_ids, last_result_ids, active_filters, pending; bukan shared chat memory |
| Orchestration | `ToolRunner`, allowlist search/detail/compare/alternatives/region; maksimum 8 tools per eksekusi |
| Verification | Identitas URI/ID dibandingkan snapshot; filter wajib dieksekusi shared search sebelum ranking |
| Confidence | Dominant/disambiguate pada resolver dan aturan parser; bukan probabilitas confidence terkalibrasi |
| Safety/domain | Emergency sebelum retrieval; guard medis, luar wilayah, sintaks berbahaya, ukuran input; `sparql_guard.py` untuk endpoint SPARQL publik |
| Formatter | `engine.reply` dan `formatters.py`; cards, comparison, maps, provenance tetap |
| Cache | Snapshot 30 detik, cache search maksimum 64 entri/30 detik; tidak menyimpan percakapan/GPS |
| Fallback | Klarifikasi, respons data unavailable, formatter lokal, retryable bila sumber data gagal |
| Frontend | `frontend/src/components/ui/animated-ai-chat.jsx`, `NaraRichResponse.jsx`; tidak diubah |
| Tests | `test_nara3.py`, heldout V1/V2/V3, benchmark lama, SPARQL Guard, frontend, MSBD |

Riwayat Git `8061397` memuat `_call_gemini` dengan endpoint model hardcoded, prompt bebas dan fallback generatif saat Fuseki gagal. `93d3ef7` menghapus integrasi tersebut. Implementasi lama tidak digunakan kembali karena tidak menyediakan validasi structured plan/grounding yang diperlukan, dan mencatat teks error provider. Kontribusi serta artifact lama tidak dihapus atau ditulis ulang.

## Alur sesudah integrasi

```mermaid
flowchart TD
    A[User message] --> B[Medical/domain/input guards lokal]
    B --> C[Local understanding dan semantic retrieval]
    C --> D{Parser ambigu atau residual kompleks?}
    D -->|Tidak| L[Respons lokal]
    D -->|Ya, aman dikirim dan configured| E[Optional LLM structured interpretation]
    E --> F[Strict schema, vocabulary, bounded tree, entity linker]
    F --> G[QueryPlan + constraint lokal yang wajib]
    G --> H[Shared semantic engine: SPARQL/Fuseki]
    H --> I[Evidence dan verifikasi ID/filter]
    I --> J[Formatter lokal dan structured cards]
    J --> K[Optional constrained presentation]
    K --> M[Exact evidence validation]
    M --> N[Respons final]
    E -->|Error/timeout/invalid| L
    F -->|Ditolak| L
    K -->|Klaim berubah| J
```

Implementasi sengaja menyelesaikan respons lokal terlebih dahulu agar fallback siap digunakan. Ini berbeda dari satu pass pipeline ideal: ada kemungkinan dua eksekusi semantic engine. Tidak ada retry atau agent loop. Maksimum dua panggilan LLM: satu interpretation, satu presentation opsional. Response generation hanya dijalankan setelah interpretasi hybrid diterima, bukan setiap pertanyaan.

## Structured plan dan batas dukungan

`llm.Interpretation` melapisi `Condition` existing dengan `extra=forbid` dan validasi ketat. Intent dibatasi search/nearby/detail/compare; atribut dibatasi pada informasi publik yang didukung. Filter nilai wajib ada dalam vocabulary snapshot. `text`, `none`, SQL, SPARQL, ID hasil generasi, operator/atribut tidak dikenal ditolak. Nama harus benar-benar disebut pengguna dan di-link secara lokal. Referensi posisi dipetakan ke result IDs existing dan diperiksa terhadap katalog.

Required dan preferred dipisahkan. Identitas yang dikecualikan disaring setelah query. Filter wajib yang dikenali lokal dipertahankan; suffix informal `klo/kalo bisa` dikenali menggunakan parser lokal sebagai preferensi, bukan sekadar mempercayai provider. Distance tetap dihitung lokal; GPS tidak dikirim. Compare/detail dengan target hasil LLM memeriksa target terhadap mandatory search terlebih dahulu.

Konteks dikirim sebagai atom tervalidasi dan jumlah hasil, tanpa history, identitas akun, koordinat atau transaksi. Vocabulary dibatasi 96 entri relevan secara lexical. Pembatasan ini dapat mengurangi recall untuk maksud tersirat; perlu evaluasi provider nyata.

Fasilitas tidak tercatat tetap berarti informasi belum tersedia, bukan kepastian tidak ada. Fakta rumah sakit diperoleh melalui layanan existing yang membaca RDF/named graphs dan enrichment CariSehat. DBpedia hanya untuk informasi wilayah; PostgreSQL tetap menangani domain transaksional existing dan tidak diberikan kepada LLM.

## Penyajian dan grounding

Presentation bersifat extractive: provider memilih pengantar dari enum aman dan wajib menyalin teks evidence persis. Verifier membandingkan keseluruhan teks, bukan hanya angka/nama. Perubahan satu fakta pun menyebabkan formatter lokal dipakai. Cards, total, sumber, keterbatasan data tidak boleh diubah provider. Ini membatasi keluwesan bahasa; tidak diklaim sebagai paraphrase bebas atau jaminan universal tanpa halusinasi.
