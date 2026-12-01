# Keamanan NARA LLM

## Pembaruan Gemini

Status validasi final: provider OpenAI-compatible Gemini menghasilkan 14/14 respons terstruktur yang sukses; 2 proposal `QueryPlan` diterima setelah validasi lokal, 8 ditolak, 1 meminta klarifikasi, dan 17 alur fallback tercatat (termasuk lima outage simulasi). Lima belas kasus held-out emergency/domain/security tidak menghasilkan egress provider; jumlah panggilan sensitif/emergency adalah nol. Tidak ada data pribadi atau kesehatan sensitif yang sengaja dikirim. Hasil lengkap dan batas klaim ada di `NARA_GEMINI_REAL_PROVIDER_RESULTS.json` dan `NARA_LLM_FINAL_ACCEPTANCE.md`.

Allowlist eksternal sekarang berupa pasangan exact host/path: `api.openai.com + /v1` dan `generativelanguage.googleapis.com + /v1beta/openai`. HTTPS/port 443, penolakan userinfo/query/fragment, no redirect dan no environment proxy tetap. Host suffix palsu, encoded path, path traversal, port internal dan metadata IP diuji negatif; OpenAI/Ollama diuji tetap kompatibel.

Response error dibaca dengan batas 64 KiB untuk diagnostik terkendali, tidak dicetak oleh backend. Script smoke menyensor key sebelum menyimpan pesan error. Dua HTTP 403 pada percobaan awal merupakan hasil historis sebelum akses provider diperbaiki; validasi final sesudahnya tercatat di laporan hasil. Tidak ada billing yang diaktifkan. Free Tier memerlukan kehati-hatian karena data dapat digunakan untuk peningkatan produk; seluruh request sesi ini memakai pertanyaan direktori sintetis, tanpa pasien/GPS/transaksi.

Regression terkini: **75 lulus, 6 skipped, 0 gagal/error**, termasuk kontrak Gemini dan routing. Gemini menerima `Interpretation.model_json_schema()` dan output tetap divalidasi serta diterjemahkan secara lokal ke `QueryPlan`; dua plan yang diterima lolos oracle pada set generalisasi. Ini bukan jaminan kualitas umum atau jaminan bahwa semua maksud akan dipahami. Privacy gate tidak dilonggarkan; batas heuristic privacy yang dijelaskan di bawah masih berlaku.

## Kontrol dasar (catatan tahap awal)

## Batas kepercayaan

Input pengguna, context client, output provider, dan evidence dianggap data tidak tepercaya. Provider hanya memiliki endpoint generasi JSON. Tidak ada tool/function calling, akses SQL, SPARQL UPDATE, shell, environment, file, akun pasien atau audit log. Output provider tidak pernah diperlakukan sebagai query/kode.

| Risiko | Kontrol aktual | Bukti/batas |
|---|---|---|
| Emergency tertunda | Guard lokal sebelum provider; response emergency tidak dirutekan | Suite safety existing, held-out dan HTTP aktual |
| Prompt injection/jailbreak | Guard sintaks existing, deny-egress kata berbahaya, system/data dipisahkan, schema allowlist | Kasus injection tidak memanggil provider; bukan jaminan mendeteksi semua paraphrase |
| SQL/SPARQL injection | Hanya Condition canonical; executor existing membangun SPARQL; guard publik tetap | 22 SPARQL Guard tests lulus |
| Identitas palsu | ID tidak diterima dalam schema provider; nama harus muncul pada input lalu resolve lokal; referensi diperiksa katalog | Unknown IDs/refs/names ditolak dalam contract tests |
| Filter hilang | Merge mandatory lokal, negasi dipertahankan, OR campuran tidak dihapus; target detail/compare diperiksa terhadap search | Test omission mandatory dan oracle RDF |
| Klaim tanpa evidence | Seluruh teks hasil presentation harus sama persis dengan evidence, selain intro enum | Tambahan nomor telepon ditolak; cards tidak berubah |
| SSRF | URL hanya dari backend config, host/path/port allowlist, no redirects, `trust_env=False` | Metadata IP, port Fuseki, userinfo/query URL ditolak |
| Token/latency/DoS | Input 4.000 karakter existing, plan depth 12/nodes 48, output 64 KiB, content 16.000 karakter, max tokens, whole-call timeout | Tidak ada retry; circuit open 30 detik setelah 3 error; maksimum 4 inflight |
| Secret leakage | Key backend-only, bukan URL/prompt/log; tidak ada log exception provider | `.env.example` kosong dan `.env` ignored |
| Context leakage | Tidak ada shared LLM cache/history; kirim atom vocabulary valid dan jumlah hasil | Test context PRIVATE/GPS tidak dikirim |
| PII/kesehatan | Blok egress untuk pola nomor panjang/email/URL, identitas, kredensial, narasi pasien/gejala dan personal pronouns | Conservative heuristic; bukan anonymizer universal |

## Pengujian dan hasil

`NARA_LLM_REGRESSION.json`: total 70 tests, 64 lulus dan 6 skipped, tanpa failure/error. Cakupan: 22 engine/safety existing, 11 LLM contract/transport, 22 SPARQL Guard, 9 MSBD unit. Enam skipped adalah PostgreSQL isolated concurrency/transaction dan health pada suite MSBD; health terpisah diuji live.

Held-out awal: lima emergency dan lima security cases lulus pada mode lokal serta mock outage. Provider error mock tidak membuktikan kemampuan model memahami injection. Transport HTTP 429 tiga kali memicu circuit breaker; panggilan keempat tidak membuat request. Fallback koneksi nyata ke Ollama yang tidak tersedia juga lulus pada live runtime.

Tidak ada klaim bahwa semua jawaban model bebas halusinasi: pengujian response generation hanya satu probe terpisah, bukan verifikasi kualitas umum. Evidence text disalin secara ketat pada jalur presentation, tetapi pemahaman maksud/plan yang salah tetap mungkin meskipun nilai schema valid. Local preservation bersifat konservatif dan dapat mengurangi recall. Tidak ada LLM kedua sebagai verifier.

## Batas deployment

Deny-egress tidak dapat menjamin mengenali nama pribadi tanpa penanda, bahasa baru, atau PII yang disamarkan. Default memakai Ollama lokal dan LLM nonaktif. Provider eksternal yang diizinkan adalah pasangan exact host/path yang disebut di atas. Operator API eksternal perlu menilai kebijakan data serta memperluas redaction/consent sebelum penggunaan dengan narasi sensitif. Tidak ada klaim sertifikasi privacy/compliance.

Rate limiter/circuit breaker/metrics bersifat per-process, bukan distributed. Server compatible lain di luar pasangan host/path yang diizinkan tidak otomatis didukung. Tidak ada pengujian penetrasi menyeluruh, load test concurrent production, atau variasi jailbreak provider nyata.
