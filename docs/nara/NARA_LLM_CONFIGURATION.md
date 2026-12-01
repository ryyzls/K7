# Konfigurasi NARA LLM

## Konfigurasi Gemini yang sudah aktif pada backend

```dotenv
NARA_LLM_ENABLED=true
NARA_LLM_PROVIDER=openai_compatible
NARA_LLM_MODEL=gemini-3.5-flash-lite
NARA_LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
NARA_LLM_API_KEY=ISI_HANYA_DI_ENV_LOKAL
NARA_LLM_TIMEOUT=10
NARA_LLM_MAX_TOKENS=900
NARA_LLM_RESPONSE_ENABLED=false
```

Container sudah diverifikasi membaca konfigurasi tersebut; key hanya diperiksa keberadaannya. `.env.example` memakai Gemini dengan enabled=false dan key kosong. Default kelas Settings tanpa environment tetap Ollama/off agar aplikasi tidak membutuhkan koneksi eksternal.

Endpoint/auth mengikuti [OpenAI compatibility resmi Google](https://ai.google.dev/gemini-api/docs/openai). Provider nyata sekarang mengembalikan structured JSON; pada benchmark formal terdapat 14 respons provider sukses, 2 plan diterima, 8 penolakan plan terinstrumentasi, dan 1 permintaan klarifikasi. Provider tetap opsional; tidak ada billing berbayar yang diaktifkan. Kuota/rate limit bergantung project; tidak ada angka RPM/RPD yang diasumsikan.

Transport memakai system/user messages, bearer authentication, temperature 0, max_tokens 900 dan response_format json_schema. Provider receives the `Interpretation` schema; Pydantic validates and translates the result to the existing `QueryPlan`. Invalid structured output is rejected and falls back locally. See `NARA_GEMINI_REAL_PROVIDER_RESULTS.json` for measured outcomes and tokens.

Do not run repeated live generations solely to reproduce a passing status. Use the existing frozen benchmark artifacts for presentation; they separate provider success from plan acceptance, plan rejection, clarification, and fallback. Keep response generation disabled by default:

```dotenv
NARA_LLM_RESPONSE_ENABLED=false
```

The separate response-generation probe accepted one constrained introduction and preserved its evidence exactly. It is not enough to enable response generation permanently. If provider access or quota changes, stop on the first error; do not enable paid billing as a workaround.

## Opsi provider dan default dasar

Default tidak membutuhkan API key, model, atau internet. `.env` diabaikan Git. Jangan menaruh key di frontend, prompt, source, atau perintah yang akan dibagikan. Backend Compose meneruskan konfigurasi dari environment/.env; edit `.env` di laptop sendiri, bukan `.env.example` dengan rahasia.

| Variable | Default | Arti |
|---|---|---|
| NARA_LLM_ENABLED | false | Aktifkan selective routing |
| NARA_LLM_PROVIDER | ollama | `ollama` atau `openai_compatible` |
| NARA_LLM_MODEL | kosong | Model yang benar-benar tersedia pada server/account |
| NARA_LLM_API_KEY | kosong | Backend only; wajib untuk endpoint eksternal |
| NARA_LLM_BASE_URL | http://host.docker.internal:11434/v1 di Compose | Endpoint tetap, bukan dari request pengguna |
| NARA_LLM_TIMEOUT | 6 | Detik, clamp 0.2–10; whole-call timeout |
| NARA_LLM_MAX_TOKENS | 900 | Clamp 128–1600 |
| NARA_LLM_RESPONSE_ENABLED | false | Presentation extractive; maksimal panggilan kedua |

Ollama hanya menerima HTTP port 11434 pada localhost, 127.0.0.1, host.docker.internal atau service `ollama`. OpenAI-compatible menerima pasangan exact `https://api.openai.com/v1` atau `https://generativelanguage.googleapis.com/v1beta/openai`. Host/path lain ditolak; HTTPS port 443, tanpa userinfo/query/fragment/redirect. Tidak ada SDK/dependency tambahan. Gemini menggunakan adapter compatible yang sama, bukan jalur legacy prose bebas.

Protokol terpilih mengikuti dokumentasi [Ollama OpenAI compatibility](https://github.com/ollama/ollama/blob/main/docs/api/openai-compatibility.mdx) dan [structured outputs](https://github.com/ollama/ollama/blob/main/docs/capabilities/structured-outputs.mdx), diperiksa pada sesi ini. Endpoint Chat Completions dengan `response_format.json_schema` tetap diverifikasi dengan Pydantic di backend. Dukungan schema/parameter bervariasi menurut model/server; kegagalan menjadi fallback. Tidak ada model ID default yang diasumsikan tersedia.

## Git Bash: mode lokal dan Ollama

Jalankan dari root repository. Docker Desktop harus aktif.

```bash
# Lokal tanpa LLM; tidak memerlukan provider
export NARA_LLM_ENABLED=false
docker compose up -d --no-deps backend
curl -fsS http://localhost:8000/api/health
curl -fsS http://localhost:8000/api/chat \
  -H 'Content-Type: application/json' -d '{"text":"Cari RS di Medan"}'

# Periksa model yang SUDAH tersedia pada server Ollama lokal
curl -fsS http://localhost:11434/api/tags
read -r -p 'Nama model yang tersedia: ' NARA_LLM_MODEL
export NARA_LLM_MODEL NARA_LLM_ENABLED=true NARA_LLM_PROVIDER=ollama
export NARA_LLM_BASE_URL=http://host.docker.internal:11434/v1
export NARA_LLM_TIMEOUT=6 NARA_LLM_MAX_TOKENS=900
docker compose up -d --no-deps backend
curl -fsS http://localhost:8000/api/chat -H 'Content-Type: application/json' \
  -d '{"text":"tolong cari rs yg bisa periksa saraf tp jgn Adam Malik di medan klo bisa kelas B"}'
```

Compose dapat membuat ulang container backend saat environment berubah. Tidak perlu menghapus volume atau me-recreate PostgreSQL/Fuseki. Setelah demo, `export NARA_LLM_ENABLED=false` dan ulangi `docker compose up -d --no-deps backend`.

## API eksternal opsional

Gunakan hanya model yang tersedia untuk akun Anda dan mendukung Chat Completions/schema. Pertanyaan tertentu akan dikirim eksternal; seluruh semantic retrieval tetap lokal.

```bash
export NARA_LLM_PROVIDER=openai_compatible
export NARA_LLM_BASE_URL=https://api.openai.com/v1
read -r -p 'Model tersedia: ' NARA_LLM_MODEL
read -r -s -p 'API key (tidak ditampilkan): ' NARA_LLM_API_KEY
export NARA_LLM_MODEL NARA_LLM_API_KEY NARA_LLM_ENABLED=true
docker compose up -d --no-deps backend
unset NARA_LLM_API_KEY
```

Jangan membagikan hasil `docker compose config`, inspect environment, atau settings dump yang dapat mengungkap key. Integrasi Gemini nyata sudah diuji; hasil, batasan, dan metrik sesi final tercatat di `NARA_GEMINI_REAL_PROVIDER_RESULTS.json` dan `NARA_LLM_FINAL_ACCEPTANCE.md`.

## Pengujian terisolasi

```bash
# Git Bash/MSYS: cegah konversi path mount Linux
MSYS_NO_PATHCONV=1 docker run --rm --network none \
  -v "$(pwd -W):/workspace" -w /workspace k7-backend \
  python tests/run_nara_llm_regression.py

# Nama run baru agar tidak menimpa hasil baseline/initial
MSYS_NO_PATHCONV=1 docker run --rm --network none \
  -v "$(pwd -W):/workspace" -w /workspace k7-backend \
  python tests/run_nara_llm_benchmark.py local_manual

docker compose exec -T backend python - < tests/validate_nara_llm_live.py
```

Runner benchmark menolak overwrite artifact. Untuk pengukuran provider nyata gunakan mode `hybrid`, jaringan yang menjangkau provider, serta `-e NARA_LLM_MODEL -e NARA_LLM_PROVIDER -e NARA_LLM_BASE_URL -e NARA_LLM_API_KEY`; jangan memakai `--network none`. Mode `hybrid` tanpa model menulis BLOCKED. Fixture mengganti sumber data menjadi RDFLib/SQLite sehingga hasilnya bukan latency Fuseki. Jika mengulang pengukuran, catat model ID, konfigurasi nonrahasia, token, latency, serta hasil kasus kritis secara terpisah dan jangan menimpa artifact benchmark terdahulu.
