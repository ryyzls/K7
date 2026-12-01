# Matriks kesesuaian dengan substansi jurnal

## Pembaruan Gemini — 1 Desember 2026

Konfigurasi runtime menggunakan `gemini-3.5-flash-lite` melalui API eksternal Google. **Semantic engine tetap lokal; Gemini hanya membantu interpretasi bahasa yang terpilih.** Dari 14 panggilan pada tiga benchmark formal, 14 menghasilkan structured JSON, dua plan diterima dan dieksekusi, delapan ditolak, satu meminta klarifikasi, dan seluruh kegagalan memakai fallback lokal. Lima fallback tambahan merupakan outage mock.

Existing benchmark tetap 51/54 dengan atau tanpa Gemini. Held-out regression tetap 55/55 dengan atau tanpa Gemini. Pada 24 skenario generalisasi yang dinilai, hasil lokal 18/24 dan Gemini hybrid 20/24; G07 dan G08 lulus setelah plan Gemini diterima. G02 dikeluarkan karena digunakan dalam diagnosis. Detail dan batas atribusi ada di `NARA_LLM_BENCHMARK_COMPARISON.json` serta `NARA_LLM_HELDOUT_RESULTS.json`.

Response generation diuji terpisah pada satu kasus dengan evidence dan cards tetap persis; hasil tunggal ini tidak cukup untuk mengaktifkan fitur permanen, sehingga default tetap false. Tidak mengubah RDF/OWL/SKOS/SPARQL, dataset/ID, UI, atau schema PostgreSQL.

Integrasi ini adalah **pengembangan lanjutan**, bukan penggantian metode penelitian atau perubahan hasil historis. PDF jurnal tidak tersedia di workspace, sehingga verifikasi halaman/kutipan belum dapat diklaim.

| Komponen jurnal | Sebelum LLM | Sesudah LLM | Status | Bukti |
|---|---|---|---|---|
| Dataset 206 RS | Dataset Sumatera Utara | File/URI/ID tidak berubah | Dipertahankan | `semantic/rdf/hospitals-sumut.ttl`; live `/api/health` = 206 |
| RDF | Default dan named graphs | Sumber fakta tetap | Dipertahankan | `NARA_LLM_LIVE_RESULTS.json`: empat named graph |
| OWL | `ontologi.ttl`, enrichment ontology | Tidak diganti model | Dipertahankan pada source | `semantic/rdf/ontologi.ttl`, `enrichment-ontology.ttl` |
| SKOS | Konsep, label/alias dan hubungan | Vocabulary tetap dibangun semantic engine | Dipertahankan | `semantic/search/search-concepts.ttl`, `hybrid_search.snapshot` |
| Ontologi/reasoning | Struktur relasi dan ekspansi konsep tingkat aplikasi | Digunakan kembali | Dipertahankan | `hybrid_search.py` concept_children; tidak mengklaim full OWL-DL inference |
| SPARQL internal | Query dinamis typed tree | QueryPlan LLM diterjemahkan engine yang sama | Dipertahankan | `engine.search_plan`, `hybrid_search.atom_expr`, `sparql_service.py` |
| SPARQL eksternal | DBpedia service dan aturan akses | Jalur existing tetap | Source dipertahankan; external live tidak diuji | `dbpedia_service.py` |
| Apache Jena Fuseki | Penyimpanan graf | Tetap berjalan | Live sehat | Healthcheck + query GROUP BY named graph |
| DBpedia | Profil wilayah dan linked data | Tidak menjadi sumber fakta rumah sakit LLM | Dipertahankan | `dbpedia_service.py`, owl:sameAs dataset |
| RDFa | Detail HTML server-rendered | Template tidak berubah | Source dipertahankan | `backend/app/templates/rs_detail.html` |
| Open Graph Protocol | Meta og:title/type/url/description | Tidak berubah | Source dipertahankan | Template detail yang sama |
| SPARQL Guard | Blok mutasi/SERVICE/internal IRI | Tetap aktif | 22/22 tests lulus | `backend/tests/test_sparql_guard.py` |
| Pencarian semantik | Filter, regex/fuzzy, SKOS, ranking | LLM hanya memberi rencana tervalidasi | Dipertahankan | Existing suite 51/54 lokal dan 51/54 hybrid; dua gain hanya pada set generalisasi baru |
| Perbandingan RS | `comparison_service.py` | Service yang sama, target divalidasi | Dipertahankan | Regression test selection/contact/comparison |
| Rekomendasi alternatif | Filter wajib + alternatives_service | Jalur lokal tidak diganti | Dipertahankan | `test_alternatives_preserve_filters` |
| Chatbot semantik | NARA lokal | NARA lokal + optional language provider | Pengembangan baru | `engine.process`, `llm.py`, `llm_provider.py` |
| PostgreSQL/MSBD | Transaksi/RBAC/audit | Tidak ada perubahan schema/router transaksi | Dipertahankan | Live role carisehat_app non-superuser; 9 unit integrity tests lulus |

## Penjelasan akademik

NARA tetap menggunakan Knowledge Graph CariSehat untuk mengambil fakta rumah sakit. LLM mengusulkan interpretasi bahasa dalam struktur terbatas, bukan menjalankan query bebas. Struktur diperiksa menggunakan vocabulary graf, entity linker, batas QueryPlan, dan aturan mandatory filters, kemudian semantic engine membangun serta mengeksekusi SPARQL. Jawaban diturunkan dari evidence layanan existing. LLM tidak menambah fakta ke dataset.

Jika menggunakan Ollama pada komputer/server lokal, pemrosesan bahasa juga lokal. Jika memakai API eksternal, deskripsi yang tepat adalah: **semantic engine berjalan lokal, sedangkan pemrosesan bahasa tertentu menggunakan provider LLM eksternal**. Jangan menyebut seluruh chatbot 100% lokal untuk konfigurasi eksternal.

Provider nyata diuji; keberhasilan provider tidak disamakan dengan penerimaan plan atau peningkatan akurasi. Baseline 40/54 dan hasil lokal terbaru 51/54 adalah evaluasi baru pada suite yang dijelaskan dalam laporan dan tidak mengganti hasil penelitian lama. Tidak ada perubahan dataset atau skema PostgreSQL.

## Jawaban untuk dosen

“Implementasi Web Semantiknya berada pada QueryPlan dan semantic search yang menghasilkan SPARQL ke Fuseki. Lihat `engine.search_plan`, `hybrid_search.atom_expr` dan `semantic/rdf/ontologi.ttl`. Relasi SKOS pada `search-concepts.ttl` tetap digunakan untuk vocabulary dan ekspansi konsep. Model bahasa hanya mengusulkan struktur filter; semua ID dan nilai diperiksa, lalu fakta diambil dari graf. Saat LLM dimatikan, pencarian dan percakapan existing tetap berjalan. Bukti runtime mencatat 206 rumah sakit dan empat named graph aktif.”
