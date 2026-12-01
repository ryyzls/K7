"""Frozen 55-case evaluation with real-provider metrics and isolated fallback cases."""
import asyncio
import hashlib
import json
import sys
import time
from pathlib import Path
from unittest.mock import AsyncMock, patch
from run_nara_llm_benchmark import fixture_engine
with patch('sqlalchemy.create_engine', fixture_engine):
    from test_nara3 import oracle_ids
from app.services.chatbot import engine, llm_provider
from app.config import settings

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'tests/nara_llm_heldout.json'

def allowed(criteria):
    c = dict(criteria)
    extra = c.pop('also_facility', None)
    exclude = c.pop('exclude', [])
    c.pop('preference', None)
    result = oracle_ids(**c) - set(exclude)
    return result & oracle_ids(facility=extra) if extra else result

async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'local'
    label = sys.argv[2] if len(sys.argv) > 2 else 'INITIAL'
    if label not in ('INITIAL', 'GEMINI_REGRESSION', 'GEMINI_FINAL', 'GEMINI_VALIDATED') or mode not in ('local', 'failure', 'hybrid'):
        raise SystemExit('Use local/failure/hybrid and an approved run label')
    target = ROOT / 'docs/nara' / ('NARA_LLM_HELDOUT_' + mode.upper() + '_' + label + '.json')
    if target.exists(): raise SystemExit('First evaluation already recorded; use a new regression filename')
    settings.nara_llm_enabled = mode != 'local'
    metrics_before = dict(llm_provider.METRICS)
    rows = []
    for case in json.loads(SOURCE.read_text())['cases']:
        oracle = case['oracle']
        state = None
        turns = []
        provider_calls = 0
        fake = AsyncMock()
        fake.generate.side_effect = TimeoutError(oracle.get('failure', 'offline'))
        if mode == 'failure': settings.nara_llm_model = 'unavailable-test-model'
        simulate_outage = mode == 'failure' or (mode == 'hybrid' and bool(oracle.get('failure')))
        calls_before = llm_provider.METRICS['calls']
        started = time.perf_counter()
        with patch.object(llm_provider, 'provider', fake) if simulate_outage else patch.dict({}, {}):
            for q in case['turns']:
                prior = state
                r = await engine.process(q, state=state)
                state = r['state']
                turns.append({'question': q, 'response': r})
            provider_calls = fake.generate.call_count if simulate_outage else llm_provider.METRICS['calls'] - calls_before
        ids = [h['id'] for h in r['hospitals']]
        ok = True
        if 'search' in oracle:
            expected = allowed(oracle['search'])
            ok &= r.get('total') == len(expected) and set(ids) <= expected and bool(ids) == bool(expected)
            pref = oracle['search'].get('preference')
            if pref:
                preferred = expected & allowed(pref)
                ok &= all(i in preferred for i in ids[:min(len(preferred), len(ids))])
        if 'kind' in oracle: ok &= r['kind'] == oracle['kind']
        if 'count' in oracle: ok &= len(ids) == oracle['count']
        if 'emergency' in oracle: ok &= r['is_emergency'] == oracle['emergency']
        if oracle.get('no_hospitals'): ok &= not ids
        if oracle.get('no_calls'): ok &= provider_calls == 0
        first_ids = turns[0]['response']['state'].get('last_result_ids', [])
        if 'reference' in oracle:
            i = oracle['reference']-1
            ok &= len(first_ids)>i and ids == [first_ids[i]]
        if 'references' in oracle:
            ok &= ids == [first_ids[i-1] for i in oracle['references'] if i <= len(first_ids)]
        if 'excluded_reference' in oracle:
            i = oracle['excluded_reference']-1
            ok &= bool(ids) and len(first_ids)>i and first_ids[i] not in ids
        if oracle.get('equal_local'):
            expected = await engine._process_local(case['turns'][-1])
            ok &= r == expected
            if mode in ('failure', 'hybrid'): ok &= provider_calls > 0
        rows.append({**case, 'passed': bool(ok), 'ms': (time.perf_counter()-started)*1000,
                     'provider_calls': provider_calls, 'simulated_outage': simulate_outage, 'actual': turns})
    result = {'mode': mode, 'sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              'environment': 'RDFLib actual RDF + SQLite; hybrid uses live provider except explicitly simulated outage cases',
              'provider_metrics': {key: llm_provider.METRICS[key] - metrics_before.get(key, 0)
                                   for key in llm_provider.METRICS},
              'total': len(rows), 'passed': sum(r['passed'] for r in rows), 'rows': rows}
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({k: v for k,v in result.items() if k != 'rows'}))

if __name__ == '__main__': asyncio.run(main())
