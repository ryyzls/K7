# NARA Gemini — final acceptance status

Date: 1 December 2026. **PARTIAL ACCEPTANCE.** The real Gemini adapter, structured response validation, semantic execution, browser flow, and disabled-provider fallback were exercised. Quality is not sufficient to enable response generation permanently or claim full acceptance.

## Measured outcomes

| Evaluation | Local | Gemini hybrid | Attribution |
|---|---:|---:|---|
| Existing benchmark, 54 same cases/oracle | 51/54 | 51/54 | 0-point Gemini gain; 3 calls succeeded, 0 plans accepted, 3 fell back |
| Held-out regression, 55 frozen cases | 55/55 | 55/55 | 0-point gain; 2 calls succeeded, both plans rejected; five outage cases used mocks |
| New generalization, 24 scored cases | 18/24 | 20/24 | +8.33 points; G07 and G08 improved through 2 accepted plans, no regressions |

The 25-case source file is `tests/nara_gemini_generalization.json`; G02 was used in a diagnostic probe before formal scoring and was excluded. The 24 scored cases are synthetic, authored by the implementer, and not independently blinded. The SHA-256 and per-case outcomes are recorded in `NARA_LLM_HELDOUT_RESULTS.json` and `NARA_LLM_GENERALIZATION_RESULTS.json`.

Across the three formal real-provider suites: **14 calls, 14 successful structured provider responses, 0 provider errors, 2 accepted plans, 8 instrumented plan rejections, 1 clarification, and 17 fallbacks**. The fallback total includes five deliberately simulated outages; the existing 54-case run predates plan-outcome counters, so its three fallback causes are not individually classified. Response generation was a separate two-call probe and is not included in the 14-call benchmark total.

Formal benchmark token use: **17,165 input + 1,776 output = 18,941 tokens**. Separate response-generation probe: **1,285 input + 162 output = 1,447 tokens**. Scenario-level latency (RDFLib/SQLite): 54-case 392.92/184.68/1,446.67 ms mean/median/P95; held-out 332.84/106.93/602.37 ms; generalization 705.47/164.75/1,977.24 ms. These are one-run scenario timings, not production-Fuseki latency or causal performance evidence.

## Integration and grounding

- The adapter sent the `Interpretation` JSON Schema with OpenAI-compatible `json_schema` output. NARA validates the returned structure and translates it to the existing `QueryPlan`; invalid plans are rejected.
- Two accepted Gemini plans passed the same RDF oracle: excluding Adam Malik (G07) and preferring ICU for Binjai (G08). The latter returned 10 semantic results and was observed in the real browser.
- The model proposes filters only. Result IDs, counts, hospital cards, and facts are obtained by the existing CariSehat semantic engine and RDF/SPARQL services.
- A separate `NARA_LLM_RESPONSE_ENABLED=true` probe on G08 accepted one constrained introduction and preserved the evidence text and hospital cards exactly. This is one public-directory example, not evidence for comparison explanations, free-form Indonesian quality, or multi-turn generation.
- `NARA_LLM_RESPONSE_ENABLED` remains **false** by default. The limited presentation result does not justify permanent activation.

## Failures and safety

Existing failures are retained without changing the oracle:

- **V3-16:** `bersalin` is not mapped to a proven dataset service; do not infer delivery service from unrelated records.
- **V3-19:** the oracle’s exact THT label has no matching records; the actual dataset label differs.
- **V3-30:** Murni Teguh has multiple candidate entities; request clarification rather than force a match.

The new-suite failures G01/G03/G04/G05 remain failures. No unsupported model claim is accepted to improve the score.

Emergency, out-of-domain, security, and privacy scenarios were blocked from provider egress in the regression suites; 15 held-out emergency/domain/security cases made no provider calls. No personal or sensitive health data was deliberately sent. Provider errors do not retry; fallback and circuit breaker remain active. No API key, authorization header, billing change, or paid fallback was recorded.

## Regression, runtime, and journal

- Focused offline contract tests: **16/16 passed**.
- Full NARA, SPARQL Guard, and MSBD suite: **75 passed, 6 skipped, 0 failures/errors**.
- Runtime health: PostgreSQL OK, Fuseki OK, 206 hospitals.
- Browser E2E: real-provider G08 returned 10 Binjai results with ICU preference; a separate temporary backend with `NARA_LLM_ENABLED=false` returned the local Saraf/Binjai result (`rs-084`).
- No UI, dataset, ontology, RDF, OWL, SKOS, SPARQL, or PostgreSQL schema changes.
- Web Semantics/MSBD architecture remains intact. Journal PDF was not present, so page-level or citation-level compliance cannot be certified.
- No commit or push was created.

## Readiness decision

**Technical demo: ready with disclosed limitations. Full research/production acceptance: not yet.** The demo may show the two accepted generalization examples and must also show local fallback. Do not claim Gemini improves the existing suite, generalizes broadly, or can safely paraphrase facts. Keep response generation disabled, report the three existing failures and four generalization failures, and describe this as an optional language-understanding aid—not a replacement for the semantic engine.

Detailed evidence: `NARA_GEMINI_REAL_PROVIDER_RESULTS.json`, `NARA_LLM_BENCHMARK_COMPARISON.json`, `NARA_LLM_HELDOUT_RESULTS.json`, `NARA_LLM_GENERALIZATION_RESULTS.json`, and `NARA_LLM_GEMINI_REGRESSION.json`.
