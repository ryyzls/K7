# Performa dan efisiensi

## Hasil validasi Gemini final

Provider nyata menghasilkan **14/14 respons sukses** pada tiga suite formal. Akurasi tetap **51/54** pada benchmark existing dan **55/55** pada held-out regression, sama dengan baseline lokal. Pada 24 kasus generalisasi yang dinilai, hybrid menghasilkan **20/24** dibanding lokal **18/24** (+8,33 poin), melalui dua plan yang diterima; dataset sintetis ini ditulis implementer dan tidak dibutakan independen. Total benchmark memakai **18.941 token**. Mean/median/P95 waktu skenario (ms): existing 392,92/184,68/1.446,67; held-out 332,84/106,93/602,37; generalisasi 705,47/164,75/1.977,24. Ini satu run per mode pada fixture RDFLib/SQLite, bukan latency production Fuseki.

Lima outage pada held-out sengaja disimulasikan agar tidak menghabiskan kuota untuk request berulang. Response generation adalah probe terpisah (1.447 token), bukan bagian dari 14 panggilan benchmark. Detail penerimaan plan, fallback, token, dan batas atribusi ada di `NARA_GEMINI_REAL_PROVIDER_RESULTS.json`.

## Pengukuran final sesudah tuning lokal

Existing 54 skenario lokal: 51/54 lulus; mean **289,27 ms**, median **164,75 ms**, P95 **596,97 ms**. Mock outage pada suite sama: 51/54; mean **291,14 ms**, median **166,22 ms**, P95 **607,69 ms**. Metrik mock bukan token/call model nyata.

Fase awal mencatat dua generation HTTP 403 dan satu GET metadata 200; hasil tersebut mendahului pembaruan akses dan telah disupersesi oleh pengukuran Gemini final di atas. Tidak ada perubahan billing.

Satu run per mode, cache/host load dan RDFLib fixture membatasi perbandingan latency. Peningkatan yang terukur hanya pada set generalisasi kecil; tidak ada kenaikan pada benchmark existing maupun held-out. Tabel di bawah menyimpan pengukuran fase awal.

## Pengukuran fase awal

Data sumber: `NARA_LLM_BENCHMARK_COMPARISON.json`. Semua angka di bawah adalah satu run suite 54 skenario yang sama pada RDFLib/SQLite, bukan pengukuran provider/Fuseki production. Waktu skenario multi-turn menjumlahkan beberapa respons.

| Mode | Lulus | Mean ms | Median ms | P95 ms |
|---|---:|---:|---:|---:|
| Baseline sebelum kode LLM | 40/54 | 345.09 | 202.51 | 578.19 |
| Sesudah, LLM off | 40/54 | 398.59 | 224.57 | 639.17 |
| Sesudah, mock provider outage | 40/54 | 332.40 | 198.00 | 572.97 |
| Provider nyata (fase awal, sebelum akses diperbarui) | BLOCKED | — | — | — |

Perbedaan runtime dipengaruhi proses, cache, dan workload host. Tidak layak menyimpulkan percepatan/perlambatan kausal dari satu run. Peningkatan akurasi lokal: **0 percentage points**. Peningkatan pemahaman kompleks oleh model: belum terukur.

## Batas sumber daya

- LLM hanya untuk residual parser/klarifikasi kompleks dan domain yang sesuai; bukan setiap pencarian atau hasil kosong.
- Maksimum satu interpretation + satu presentation opsional. Default presentation off. Tidak ada retry.
- Empat request provider bersamaan per process; circuit open 30 detik sesudah tiga kegagalan.
- Whole-call timeout 0,2–10 detik; default 6. Maximum output tokens 128–1600, default 900.
- Vocabulary input 96 entri relevan; tidak ada seluruh RDF, history teks, pasien, transaksi atau GPS.
- Snapshot/search cache existing dipertahankan; tidak ada cache jawaban LLM lintas pengguna.
- Structured plan dibatasi; setiap eksekusi lokal/shared engine maksimum 8 tool calls. Hybrid dapat melakukan dua eksekusi; worst case hingga 16 tool calls dan dua budget eksekusi 25 detik, ditambah provider. Belum ada single global request deadline lebih ketat.

## Metrik

`llm_provider.METRICS` berisi counter aggregate per-process: requests, local_only, routed, calls, accepted, fallback, generation_fallback, errors, prompt_tokens, completion_tokens, usage_unavailable, provider_ms, total_ms. Tidak berisi pesan, API key, IDs pengguna atau GPS. Tidak diekspos pada endpoint publik.

Rasio tanpa LLM = local_only / requests; fallback routing = fallback / routed; error provider = errors / calls. Counter prompt/completion tokens hanya bertambah jika provider mengirim usage yang valid; usage hilang tidak dianggap nol token. Metrik hilang saat process restart dan tidak menggantikan monitoring production.

Artifact fallback benchmark memuat counter aktual untuk mode mock. Mock tidak melewati transport sehingga `calls`/usage transport tidak mewakili panggilan model; routed/fallback tetap tercatat. Live test memuat satu request provider gagal (sekitar 5,27 ms provider, 34,38 ms keseluruhan pada run tersebut). Tidak ada token konsumsi nyata yang dapat dilaporkan. Angka token pada unit test hanyalah usage sintetis untuk memverifikasi pencatatan.

Pengukuran tambahan perlu mengulang kasus kritis dengan versi model/server, cache dan concurrency yang dicatat. Median/P95 latency provider per-call, biaya production, dan robustness akurasi per kategori belum ditetapkan.
