"""One real, synthetic schema request. Never logs secrets or activates billing."""
import asyncio
import json
import sys
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.config import settings
from app.services.chatbot.llm import Interpretation
from app.services.chatbot.planning import QueryPlan
from app.services.chatbot.llm_provider import CompatibleProvider, METRICS

async def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else 'SMOKE'
    if tag not in ('SMOKE', 'SMOKE_DIAGNOSTIC', 'SMOKE_REPAIRED'):
        raise SystemExit('Unsupported run label')
    target = ROOT / 'docs/nara' / ('NARA_GEMINI_' + tag + '.json')
    if target.exists(): raise SystemExit('Preserve existing smoke result; archive explicitly before retry')
    result = {'model': settings.nara_llm_model, 'key_present': bool(settings.nara_llm_api_key),
              'billing_changes': False, 'data': 'Synthetic public hospital-directory criteria only'}
    try:
        provider = CompatibleProvider()
        result['endpoint'] = provider.endpoint()
        raw = await provider.generate(
            'Return only JSON according to schema. Use SEARCH_FILTER, condition atom region Kota Medan, limit 3. No other criteria.',
            {'message': 'Cari tiga RS di Medan'}, Interpretation.model_json_schema())
        parsed = Interpretation.model_validate(raw)
        plan = QueryPlan(intent=parsed.intent, condition=parsed.condition, limit=parsed.limit)
        assert plan.condition.field == 'region' and plan.condition.value == 'Kota Medan' and plan.limit == 3
        result.update(status='PASS', query_plan=plan.model_dump())
    except httpx.HTTPStatusError as exc:
        result.update(status='BLOCKED', http_status=exc.response.status_code, error_type=type(exc).__name__)
        # Some gateways return an array of errors. Do not fail or print raw bodies.
        def messages(value):
            if isinstance(value, list):
                return [m for child in value for m in messages(child)]
            if isinstance(value, dict):
                if isinstance(value.get('message'), str): return [value['message']]
                return messages(value.get('error', {})) if 'error' in value else []
            return []
        try:
            message = '; '.join(messages(exc.response.json()))
        except ValueError:
            message = 'Non-JSON error body (not retained)'
        # Redact before retaining even the error message; never persist full body/headers/URL.
        if settings.nara_llm_api_key:
            message = message.replace(settings.nara_llm_api_key, '[REDACTED]')
        import re
        message = re.sub(r'AIza[\w-]+|sk-[\w-]+', '[REDACTED]', message)
        result['sanitized_message'] = message[:700]
    except Exception as exc:
        result.update(status='BLOCKED', error_type=type(exc).__name__)
    result['metrics'] = dict(METRICS)
    target.write_text(json.dumps(result, indent=2), encoding='utf8')
    print(json.dumps(result))

asyncio.run(main())
