"""Same existing benchmark/oracle; isolate SQLite pool compatibility in the harness."""
import json
import runpy
import sys
from pathlib import Path
from unittest.mock import patch, AsyncMock
import sqlalchemy
import asyncio
import time
import statistics

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
original_create_engine = sqlalchemy.create_engine


def fixture_engine(url, **kwargs):
    if str(url) == 'sqlite://':
        kwargs.pop('max_overflow', None)
    return original_create_engine(url, **kwargs)


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'local'
    label = sys.argv[2] if len(sys.argv) > 2 else ''
    if label not in ('', 'GEMINI_REGRESSION', 'GEMINI_FINAL', 'GEMINI_VALIDATED'): raise SystemExit('Unknown run label')
    out = ROOT / 'docs/nara' / ('NARA_LLM_' + mode.upper() + ('_' + label if label else '') + '_RAW.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise SystemExit('Refusing to overwrite recorded run: ' + str(out))
    with patch('sqlalchemy.create_engine', fixture_engine):
        import test_nara3_heldout_v3 as benchmark
        from app.config import settings
        if hasattr(settings, 'nara_llm_enabled'):
            settings.nara_llm_enabled = mode in ('hybrid', 'fallback')
        if mode == 'hybrid' and not settings.nara_llm_model:
            out.write_text(json.dumps({'status':'BLOCKED','reason':'No configured real provider model'}), encoding='utf8')
            raise SystemExit('BLOCKED: configure a real model before hybrid evaluation')
        async def evaluate():
            rows = []
            for cid, category, inp, check in benchmark.CASES:
                state = None
                turns = []
                start = time.perf_counter()
                for question in inp if isinstance(inp, list) else [inp]:
                    prior = state
                    response = await benchmark.process(question, state=state)
                    state = response['state']
                    turns.append({'question': question, 'response': response})
                try:
                    passed = bool(check(response, prior))
                except Exception:
                    passed = False
                rows.append({'id': cid, 'category': category, 'passed': passed,
                             'ms': (time.perf_counter()-start)*1000, 'turns': turns})
            return rows
        if mode == 'fallback':
            from app.services.chatbot import llm_provider
            settings.nara_llm_model = 'unavailable-test-model'
            fake = AsyncMock()
            fake.generate.side_effect = TimeoutError('simulated outage')
            with patch.object(llm_provider, 'provider', fake):
                rows = asyncio.run(evaluate())
        else:
            rows = asyncio.run(evaluate())
    timings = sorted(r['ms'] for r in rows)
    result = {'environment': 'RDFLib named graphs + SQLite; isolated Docker image k7-backend',
              'mode': mode, 'summary': {'total': len(rows), 'passed': sum(r['passed'] for r in rows),
              'mean_ms': statistics.mean(timings), 'median_ms': statistics.median(timings),
              'p95_ms': timings[int(.95*(len(timings)-1))]}, 'rows': rows}
    from app.services.chatbot.llm_provider import METRICS
    result['metrics'] = dict(METRICS)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(result['summary']))
