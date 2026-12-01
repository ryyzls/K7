# NARA Gemini — demo guide

## Status to present

The real provider and browser flow work for selected language requests, but full acceptance is **partial**. Show both an accepted Gemini plan and a local-only fallback. Do not describe every provider response as a successful plan.

## 1. Check runtime

From the repository root:

```powershell
docker compose ps
Invoke-RestMethod http://localhost:8000/api/health
```

Expected health: PostgreSQL `ok`, Fuseki `ok`, 206 hospitals. Do not display `docker compose config`, container environment dumps, API keys, or authorization headers.

## 2. Browser demonstration — Gemini accepted

Open the existing CariSehat app and NARA. Submit:

> Temukan rs di Binjai, kalau bisa ada ICU

Observed result in the real browser: 10 Binjai hospitals, with ICU treated as a preference rather than a mandatory filter. The validated plan was executed by the existing semantic engine; result facts and hospital cards came from CariSehat RDF/SPARQL services. The same case passed its frozen oracle.

Explain the stages separately:

1. Provider returned structured JSON successfully.
2. NARA validated and accepted the proposal.
3. The semantic engine executed it and returned evidence-backed results.

The constrained response-generation probe additionally showed an allowlisted Indonesian introduction followed by unchanged evidence. Its setting remains off by default.

## 3. Browser demonstration — LLM disabled fallback

For a temporary local-only run, override the variable only for the backend restart. Do not edit or print the API key:

```powershell
$env:NARA_LLM_ENABLED = 'false'
docker compose up -d --no-deps backend
Remove-Item Env:NARA_LLM_ENABLED
```

In the browser, submit:

> cari rumah sakit spesialis saraf daerah Binjai

Observed local result: one matching hospital (`rs-084`, RS Umum Daerah Dr. R. M. Djoelham Binjai). This demonstrates that NARA and the semantic engine continue working without Gemini. Restore the normal `.env` configuration with:

```powershell
docker compose up -d --no-deps backend
```

Only the backend is restarted; no database, dataset, schema, or provider migration is needed. Verify health again.

## 4. Explain the limits

- Existing benchmark: 51/54 locally and 51/54 with Gemini; no measured Gemini gain.
- Held-out regression after local tuning: 55/55 locally and 55/55 hybrid; no added accuracy.
- New scored generalization set: 18/24 local and 20/24 hybrid. G07 and G08 improved through accepted Gemini plans; G01/G03/G04/G05 remain failures.
- V3-16 (`bersalin`), V3-19 (oracle/dataset THT label mismatch), and V3-30 (ambiguous Murni Teguh) remain unresolved. Do not force a pass.
- The new cases were synthetic and authored by the implementer. G02 was excluded after a diagnostic probe; the set was not independently blinded.
- Five held-out provider-failure rows used mocks to avoid redundant live requests; do not present those as model calls.

## 5. Grounding and safety

Gemini proposes language interpretation only. It does not write or execute SPARQL, access PostgreSQL, or generate hospital facts. Emergency, privacy, security, and out-of-domain gates block provider routing. Show that provider success, accepted plan, rejected plan, clarification, and fallback are separate outcomes.

The response-generation feature is constrained to exact evidence plus an allowlisted introduction. One probe passed exact-evidence and card-integrity checks; it is not enough to enable response generation permanently or claim comparison explanations and multi-turn fluency.

## 6. Evidence to open

- `NARA_GEMINI_REAL_PROVIDER_RESULTS.json`
- `NARA_LLM_BENCHMARK_COMPARISON.json`
- `NARA_LLM_HELDOUT_RESULTS.json`
- `NARA_LLM_GENERALIZATION_RESULTS.json`
- `NARA_LLM_FINAL_ACCEPTANCE.md`
- `NARA_LLM_JOURNAL_COMPLIANCE.md`

The full offline NARA/SPARQL Guard/MSBD regression was **75 passed, 6 skipped, 0 failures/errors**. The journal PDF was unavailable, so do not claim page-level citation verification.
