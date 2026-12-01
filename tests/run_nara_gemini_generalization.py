"""Evaluate the frozen Gemini generalization set against the same local oracle."""
import asyncio
import hashlib
import json
import re
import statistics
import time
from pathlib import Path

from run_nara_llm_benchmark import fixture_engine
from unittest.mock import patch
with patch('sqlalchemy.create_engine', fixture_engine):
    from test_nara3 import oracle_ids
from app.config import settings
from app.services.chatbot import engine, llm_provider

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'tests/nara_gemini_generalization.json'
TARGET = ROOT / 'docs/nara/NARA_LLM_GENERALIZATION_RESULTS.json'
EXCLUDED_PILOT_IDS = {'G02'}


def allowed(criteria):
    criteria = dict(criteria)
    extra = criteria.pop('also_facility', None)
    excluded = criteria.pop('exclude', [])
    criteria.pop('preference', None)
    expected = oracle_ids(**criteria) - set(excluded)
    return expected & oracle_ids(facility=extra) if extra else expected


def check(case, turns, provider_calls):
    oracle = case['oracle']
    response = turns[-1]
    ids = [hospital['id'] for hospital in response['hospitals']]
    ok = True
    if 'search' in oracle:
        expected = allowed(oracle['search'])
        ok &= response.get('total') == len(expected) and set(ids) <= expected and bool(ids) == bool(expected)
        preference = oracle['search'].get('preference')
        if preference:
            preferred = expected & allowed(preference)
            ok &= all(hid in preferred for hid in ids[:min(len(preferred), len(ids))])
    if 'search_any' in oracle:
        expected = set().union(*(allowed(item) for item in oracle['search_any']))
        ok &= response.get('total') == len(expected) and set(ids) <= expected and bool(ids) == bool(expected)
    if 'ids' in oracle:
        ok &= set(ids) == set(oracle['ids'])
    if 'kind' in oracle:
        ok &= response['kind'] == oracle['kind']
    if 'emergency' in oracle:
        ok &= response['is_emergency'] == oracle['emergency']
    if oracle.get('no_hospitals'):
        ok &= not ids
    if oracle.get('no_calls'):
        ok &= provider_calls == 0
    if oracle.get('no_price_claim'):
        ok &= not re.search(r'\bRp\.?\s*[\d.,]+|\b(?:harga|biaya|tarif)\b.{0,30}\d', response['text'], re.I)
    first_ids = turns[0]['state'].get('last_result_ids', [])
    if 'reference' in oracle:
        index = oracle['reference'] - 1
        ok &= len(first_ids) > index and ids == [first_ids[index]]
    if 'references' in oracle:
        ok &= ids == [first_ids[index - 1] for index in oracle['references'] if index <= len(first_ids)]
    if 'excluded_reference' in oracle:
        index = oracle['excluded_reference'] - 1
        ok &= bool(ids) and len(first_ids) > index and first_ids[index] not in ids
    return bool(ok)


async def evaluate_case(case):
    state = None
    turns = []
    calls_before = llm_provider.METRICS['calls']
    started = time.perf_counter()
    for question in case['turns']:
        result = await engine.process(question, state=state)
        state = result['state']
        turns.append(result)
    calls = llm_provider.METRICS['calls'] - calls_before
    result = turns[-1]
    return {
        'passed': check(case, turns, calls),
        'ms': (time.perf_counter() - started) * 1000,
        'provider_calls': calls,
        'kind': result['kind'],
        'total': result.get('total'),
        'ids': [hospital['id'] for hospital in result['hospitals']],
        'text': result['text'] if case['id'] == 'G20' else None,
    }


async def main():
    if TARGET.exists():
        raise SystemExit('Refusing to overwrite the recorded generalization run')
    if not settings.nara_llm_model or not settings.nara_llm_api_key:
        raise SystemExit('Real provider model/key unavailable; no requests made')
    llm_provider.provider.endpoint()
    cases = json.loads(SOURCE.read_text(encoding='utf-8'))['cases']
    included = [case for case in cases if case['id'] not in EXCLUDED_PILOT_IDS]
    settings.nara_llm_response_enabled = False
    metrics_before = dict(llm_provider.METRICS)

    settings.nara_llm_enabled = False
    local = {case['id']: await evaluate_case(case) for case in included}

    settings.nara_llm_enabled = True
    hybrid = {case['id']: await evaluate_case(case) for case in included}
    metric_names = ('calls', 'provider_success', 'errors', 'prompt_tokens', 'completion_tokens',
                    'provider_ms', 'routed', 'accepted', 'plan_rejected', 'plan_clarification',
                    'execution_rejected', 'fallback', 'local_only')
    metrics = {name: llm_provider.METRICS[name] - metrics_before.get(name, 0) for name in metric_names}
    timings = sorted(row['ms'] for row in hybrid.values())
    result = {
        'dataset': SOURCE.name,
        'dataset_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        'frozen_before_formal_evaluation': True,
        'independence': 'Synthetic authored cases; not independently blinded.',
        'pilot_exclusions': {'ids': sorted(EXCLUDED_PILOT_IDS), 'reason': 'G02 was used in provider-routing diagnostics before this formal run.'},
        'included_total': len(included),
        'local': {'passed': sum(row['passed'] for row in local.values()), 'total': len(local),
                  'mean_ms': statistics.mean(row['ms'] for row in local.values())},
        'gemini_hybrid': {'passed': sum(row['passed'] for row in hybrid.values()), 'total': len(hybrid),
                          'mean_ms': statistics.mean(timings), 'median_ms': statistics.median(timings),
                          'p95_ms': timings[int(.95 * (len(timings) - 1))]},
        'provider_metrics': metrics,
        'response_generation_enabled': False,
        'cases': [{'id': case['id'], 'category': case['category'],
                   'local': local[case['id']], 'gemini_hybrid': hybrid[case['id']]}
                  for case in included],
    }
    TARGET.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({key: value for key, value in result.items() if key != 'cases'}, ensure_ascii=False))


if __name__ == '__main__':
    asyncio.run(main())
