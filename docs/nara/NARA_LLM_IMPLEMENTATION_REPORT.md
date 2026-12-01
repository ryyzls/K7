# NARA Hybrid Semantic Assistant — final implementation report

**Date:** 1 December 2026  
**Status:** Partial acceptance. The Gemini provider was exercised through NARA and the browser; it improved two of 24 new generalization cases, but failed to improve either existing or regression suites. Response generation remains disabled by default.

## 1. Architecture and responsibilities

The existing local path remains authoritative:

1. NARA applies local emergency, privacy, domain, context, and routing checks.
2. For selected residual/ambiguous language, the backend sends the message, validated public filter context, a bounded vocabulary, and a structured schema to Gemini.
3. Gemini returns an `Interpretation` object. The backend validates it and builds the existing typed `QueryPlan`; malformed or unsupported proposals are rejected.
4. The semantic engine validates mandatory constraints, entity links, references, and vocabulary, then constructs and executes the existing RDF/SPARQL search.
5. CariSehat services and the active RDF graph provide the facts and hospital cards. Gemini is not a hospital-data source, query executor, or replacement for the semantic engine.
6. Any provider, schema, plan, or grounding failure falls back to the local answer.

The provider receives the `Interpretation` JSON Schema, which is translated into the existing `QueryPlan` locally. No SQL, SPARQL, code, hospital IDs, administrative data, tool calls, or database credentials are sent to Gemini. Response generation is a distinct, optional second call; the current presenter allows only an approved introduction and exact evidence.

## 2. Real provider validation

The active backend used `gemini-3.5-flash-lite` via Google’s OpenAI-compatible Chat Completions endpoint. The API key was checked for presence only; it was not printed or saved. The user separately reported a native Gemini API HTTP 200 smoke test (4 input, 1 output token); that result is marked user-provided, not counted as an agent-run request.

Formal real-provider runs made **14 calls**, all returned structured JSON successfully, with **0 provider errors**:

| Suite | Calls / provider success | Accepted plans | Rejected plans | Clarifications | Fallbacks |
|---|---:|---:|---:|---:|---:|
| Existing 54 cases | 3 / 3 | 0 | Not separately instrumented in this run | Not separately instrumented | 3 |
| Held-out 55 regression | 2 / 2 | 0 | 2 | 0 | 7, including 5 mocked outages |
| New generalization, 24 scored | 9 / 9 | 2 | 6 | 1 | 7 |

This distinction matters: an HTTP/JSON provider success does not imply a valid, accepted, or executed plan. The new generalization set demonstrated two accepted plans, both oracle-correct; invalid proposals and clarification requests preserved local output.

## 3. Benchmark results and attribution

| Evaluation | Latest local | Gemini hybrid | Change attributable to Gemini |
|---|---:|---:|---:|
| Existing 54-case suite | 51/54 (94.44%) | 51/54 (94.44%) | 0 cases |
| Frozen 55-case regression after local tuning | 55/55 (100%) | 55/55 (100%) | 0 cases |
| New generalization set | 18/24 (75%) | 20/24 (83.33%) | +2 cases, +8.33 points |

The two verified gains are G07 (exclude Adam Malik) and G08 (prefer ICU in Binjai); no regressions occurred in the 24 scored cases. G02 was used during diagnostics before formal scoring and was excluded. The scenarios are synthetic, authored by the implementer, and not independently blinded.

Existing failures are preserved:

- **V3-16:** “bersalin” is not an evidenced dataset service mapping.
- **V3-19:** the THT oracle label does not match the label in the dataset and has no exact records.
- **V3-30:** Murni Teguh has multiple candidates; clarification is safer than forced identity selection.

The new generalization failures G01, G03, G04, and G05 also remain failures. No oracle was changed to force a pass.

## 4. Token usage and latency

| Suite | Input tokens | Output tokens | Total tokens | Scenario mean / median / P95 (ms) |
|---|---:|---:|---:|---:|
| Existing 54, Gemini | 3,667 | 459 | 4,126 | 392.92 / 184.68 / 1,446.67 |
| Held-out 55, Gemini hybrid | 2,448 | 274 | 2,722 | 332.84 / 106.93 / 602.37 |
| Generalization 24, Gemini hybrid | 11,050 | 1,043 | 12,093 | 705.47 / 164.75 / 1,977.24 |
| Response-generation probe | 1,285 | 162 | 1,447 | 5,822.83 end-to-end |

Formal benchmark usage totals 18,941 tokens; the separate response-generation probe adds 1,447 tokens. These scenario timings are from RDFLib/SQLite fixtures and one run per mode; they are not production Fuseki latency or causal performance evidence. No paid billing was enabled.

## 5. Separate response-generation probe

On G08, with `NARA_LLM_RESPONSE_ENABLED=true` only in the isolated probe, Gemini accepted one plan and one constrained presentation. The fixed Indonesian introduction was followed by exact semantic-engine evidence; evidence text and hospital cards were unchanged. The example was relevant and grounded, but it does not evaluate comparison explanations, free-form paraphrase, broad naturalness, or multi-turn language generation. Hallucination risk is bounded by exact-evidence validation for this mode, not proven zero across all content.

**Decision:** keep `NARA_LLM_RESPONSE_ENABLED=false`. The evidence is too narrow to justify permanent activation.

## 6. Security, privacy, and fallback

- Privacy, emergency, security, and out-of-domain gates run before provider routing. Fifteen held-out emergency/domain/security cases made no provider calls.
- No patient details or sensitive health narratives were deliberately sent. Provider data is restricted to public search criteria and canonical public filter context.
- Endpoint host/path allowlisting, HTTPS, no redirects/proxy, bounded timeouts/tokens/body, schema validation, circuit breaker, and local fallback remain active.
- There are no provider retries. Five repeated failure-regression cases used a test mock instead of consuming live quota.
- The provider’s structured JSON response, accepted `QueryPlan`, and semantic result are separate tracked outcomes; fallbacks are not counted as successful plans.
- No key, authorization header, billing activation, UI change, dataset change, ontology/RDF/OWL/SKOS/SPARQL change, or PostgreSQL schema change was made.

## 7. Verification

- Focused offline provider/NARA contract tests: **16/16 passed**.
- Full offline NARA, SPARQL Guard, and MSBD suite: **75 passed, 6 skipped, 0 failures/errors**.
- Runtime health: PostgreSQL OK, Fuseki OK, 206 hospitals.
- Browser E2E with active Gemini returned 10 Binjai results for the ICU-preference case. With a separate backend configured `NARA_LLM_ENABLED=false`, the browser returned the local Saraf/Binjai result (`rs-084`).
- No commit or push was created.

## 8. Journal alignment and readiness

RDF, OWL, SKOS, named graphs, SPARQL Guard, PostgreSQL/MSBD, and existing NARA services remain the source of evidence and execution. This is an optional language-understanding extension, not a methodological replacement. The journal PDF was unavailable, so page/citation-level compliance cannot be claimed.

**Presentation:** a technical demo is ready if it clearly distinguishes provider success, accepted plan, rejected plan, and local fallback. **Full acceptance:** not yet. Report the two generalization gains and the 0-point changes on the existing and 55-case regression suites, preserve all failures, and leave response generation off.

Detailed evidence: `NARA_GEMINI_REAL_PROVIDER_RESULTS.json`, `NARA_LLM_BENCHMARK_COMPARISON.json`, `NARA_LLM_HELDOUT_RESULTS.json`, `NARA_LLM_GENERALIZATION_RESULTS.json`, and `NARA_LLM_FINAL_ACCEPTANCE.md`.
