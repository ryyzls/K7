"""Summarize recorded runs without modifying baseline or first held-out results."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'docs/nara'
if (D / 'NARA_LLM_FALLBACK_GEMINI_VALIDATED_RAW.json').exists():
    # Do not replace current Gemini-migration summaries with the initial report.
    import runpy
    runpy.run_path(str(ROOT / 'scripts/report_nara_gemini.py'), run_name='__main__')
    raise SystemExit(0)
def read(name): return json.loads((D / name).read_text(encoding='utf-8-sig'))
def write(name, data): (D / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
before = read('NARA_LLM_BASELINE_RAW.json')
after = read('NARA_LLM_LOCAL_RAW.json')
fallback = read('NARA_LLM_FALLBACK_RAW.json')
diff = [b['id'] for b,a in zip(before['rows'], after['rows']) if b['passed'] != a['passed']]
write('NARA_LLM_BENCHMARK_COMPARISON.json', {
    'date': '2026-12-01', 'baseline_head': '17dd839',
    'suite': 'tests/test_nara3_heldout_v3.py: 54 existing cases, same RDF oracle',
    'environment': before['environment'], 'baseline': before['summary'], 'local_after': after['summary'],
    'provider_failure_mock': fallback['summary'], 'failure_metrics': fallback.get('metrics'),
    'changed_pass_fail_cases': diff, 'local_delta_percentage_points': 100*(after['summary']['passed']-before['summary']['passed'])/54,
    'hybrid_real': {'status':'BLOCKED','reason':'No model/key configured; Ollama not reachable'},
    'real_llm_improvement': None, 'unsupported_claim_rate_real_llm': None,
    'separate_intent_entity_plan_accuracy': None,
    'limitations': ['138-case runner unavailable: missing scratch/chatbot_benchmark.py',
        'SQLite fixture pool compatibility shim applied identically before/after',
        'Latency is one process run per mode, scenario-level including multi-turn; no causal performance conclusion',
        'No fine-grained intent/entity metrics invented from composite pass/fail',
        '14 existing failures retained; no claim of full acceptance']})
local = read('NARA_LLM_HELDOUT_LOCAL_INITIAL.json')
failed = read('NARA_LLM_HELDOUT_FAILURE_INITIAL.json')
categories = {}
for row in local['rows']:
    cat = categories.setdefault(row['category'], {'total':0,'passed':0})
    cat['total'] += 1
    cat['passed'] += row['passed']
write('NARA_LLM_HELDOUT_RESULTS.json', {
    'frozen_sha256': local['sha256'], 'total':local['total'], 'initial_local_passed':local['passed'],
    'initial_failure_mode_passed':failed['passed'], 'categories_local':categories,
    'failed_ids':[r['id'] for r in local['rows'] if not r['passed']],
    'first_results':['NARA_LLM_HELDOUT_LOCAL_INITIAL.json','NARA_LLM_HELDOUT_FAILURE_INITIAL.json'],
    'failure_mode_fallback_cases': [{'id':r['id'],'passed':r['passed'],'calls':r['provider_calls']} for r in failed['rows'] if r['category']=='provider_failure'],
    'hybrid_real': {'status':'BLOCKED','repeated_critical_cases':None},
    'independence':'Frozen after initial implementation before evaluation, authored by implementer; not independently blinded.',
    'regression_after_heldout_tuning':None})
write('NARA_LLM_ADDITIONAL_CHECKS.json', {
    'frontend_build': {'status':'PASS','command':'node node_modules/vite/bin/vite.js build --outDir ../scratch/nara-llm-dist','warning':'bundle above 500 kB'},
    'legacy_frontend_script':{'status':'FAIL','command':'node tests/test_chat_frontend.cjs','error':'Cannot read properties of undefined (reading handler)','note':'Targets old inline HTML; frontend source unchanged'},
    'browser_e2e':{'status':'BLOCKED','reason':'Playwright not installed in this workspace; existing runner targets fixture port 8765'},
    'journal_pdf':{'status':'BLOCKED','reason':'Kelompok7_Jurnal_TubesWebSemantik..pdf not present'},
    'dataset_changes':False, 'postgres_schema_changes':False, 'frontend_source_changes':False})
print('Reports generated from preserved artifacts')
