"""Update existing summaries from preserved Gemini-migration evidence; no network."""
import json
import statistics
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'docs/nara'
def read(name): return json.loads((D/name).read_text(encoding='utf-8-sig'))
def write(name, obj): (D/name).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf8')

baseline = read('NARA_LLM_BASELINE_RAW.json')
local = read('NARA_LLM_LOCAL_GEMINI_FINAL_RAW.json')
fallback = read('NARA_LLM_FALLBACK_GEMINI_VALIDATED_RAW.json')
held = read('NARA_LLM_HELDOUT_LOCAL_GEMINI_FINAL.json')
held_failure = read('NARA_LLM_HELDOUT_FAILURE_GEMINI_VALIDATED.json')
initial = read('NARA_LLM_HELDOUT_LOCAL_INITIAL.json')
real = {'status':'BLOCKED', 'configured_model':'gemini-3.5-flash-lite',
        'endpoint':'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions',
        'generation_attempts':2, 'generation_http_statuses':[403,403], 'accepted_real_plans':0,
        'first_smoke':read('NARA_GEMINI_SMOKE.json'), 'metadata_check':read('NARA_GEMINI_AUTH_CHECK.json'),
        'diagnostic_attempt':{'http_status':403,'diagnostic_parser_failed':True,
                             'reason':'Error envelope was list, not dict; parser fixed without further generation'},
        'model_list_note':'Old exact-ID match did not normalize models/ prefix; false is inconclusive. No model substitution based on this result.',
        'root_cause':'Generation authorization/access refused (403); precise Google reason not established. Metadata GET 200 does not prove generation authorization.',
        'free_tier':'User confirmed Free Tier project; model listed in official Free Tier pricing. Generation usability unverified.',
        'billing_enabled_by_agent':False, 'token_usage':None,
        'hybrid_benchmark':'NOT RUN: stopped after generation refusal',
        'response_generation':'NOT RUN; remains disabled',
        'sources':['https://ai.google.dev/gemini-api/docs/openai',
                   'https://ai.google.dev/gemini-api/docs/pricing',
                   'https://ai.google.dev/gemini-api/docs/structured-output']}
write('NARA_GEMINI_REAL_PROVIDER_RESULTS.json', real)

comparison = read('NARA_LLM_BENCHMARK_COMPARISON.json')
if 'initial_integration_comparison' not in comparison:
    comparison['initial_integration_comparison'] = dict(comparison)
comparison.update(local_after=local['summary'],provider_failure_mock=fallback['summary'],
                  failure_metrics=fallback['metrics'],hybrid_real=real,
                  local_delta_percentage_points=round(100*(local['summary']['passed']-baseline['summary']['passed'])/54,2))
comparison['changed_pass_fail_cases'] = [b['id'] for b,a in zip(baseline['rows'],local['rows']) if b['passed'] != a['passed']]
comparison['regressed_cases'] = [b['id'] for b,a in zip(baseline['rows'],local['rows']) if b['passed'] and not a['passed']]
comparison['remaining_failed_cases'] = [r['id'] for r in local['rows'] if not r['passed']]
comparison['attribution'] = 'Local parser/context repairs; NOT evidence of Gemini quality. Same oracle and dataset; original raw results preserved.'
comparison['limitations'] = [x for x in comparison['limitations'] if '14 existing failures' not in x]
comparison['limitations'].append('Three existing-suite failures remain; real Gemini evaluation blocked by HTTP 403.')
write('NARA_LLM_BENCHMARK_COMPARISON.json', comparison)

results = read('NARA_LLM_HELDOUT_RESULTS.json')
results['gemini_migration_regression'] = {
    'label':'After tuning, not a new held-out estimate', 'sha256':held['sha256'],
    'total':held['total'],'local_passed':held['passed'],'provider_failure_passed':held_failure['passed'],
    'improved_ids':[a['id'] for a,b in zip(initial['rows'],held['rows']) if not a['passed'] and b['passed']],
    'regressed_ids':[a['id'] for a,b in zip(initial['rows'],held['rows']) if a['passed'] and not b['passed']],
    'delta_percentage_points':round(100*(held['passed']-initial['passed'])/held['total'],2),
    'local_mean_ms':statistics.mean(r['ms'] for r in held['rows']),
    'failure_cases':[{'id':r['id'],'passed':r['passed'],'calls':r['provider_calls']} for r in held_failure['rows'] if r['category']=='provider_failure']}
results['hybrid_real'] = {'status':'BLOCKED','reason':'Generation HTTP 403','repeated_critical_cases':None}
results['regression_after_heldout_tuning'] = 'NARA_LLM_HELDOUT_LOCAL_GEMINI_FINAL.json'
write('NARA_LLM_HELDOUT_RESULTS.json', results)
additional = read('NARA_LLM_ADDITIONAL_CHECKS.json')
additional['browser_e2e'] = {'status':'PASS','method':'Chrome CDP, Node built-ins; no Playwright installation',
                           'evidence':'NARA_GEMINI_BROWSER_RESULTS.json','steps':3}
write('NARA_LLM_ADDITIONAL_CHECKS.json', additional)
print(json.dumps({'existing':local['summary'],'heldout':held['passed'],
                  'fallback':fallback['summary'],'metrics':fallback['metrics'],
                  'regression':read('NARA_LLM_GEMINI_REGRESSION.json')},ensure_ascii=False))
