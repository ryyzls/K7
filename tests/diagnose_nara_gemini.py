"""One metadata-only auth check; emit only allowlisted error categories, never raw errors."""
import json
import re
import sys
from pathlib import Path
import httpx
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.config import settings
from app.services.chatbot.llm_provider import CompatibleProvider

target = ROOT / 'docs/nara/NARA_GEMINI_AUTH_CHECK.json'
if target.exists(): raise SystemExit('Diagnostic already recorded')
endpoint = CompatibleProvider().endpoint().removesuffix('/chat/completions') + '/models'
out = {'operation': 'GET models metadata; no generation', 'generation_requests': 0}
try:
    with httpx.Client(timeout=10, trust_env=False, follow_redirects=False) as client:
        response = client.get(endpoint, headers={'Authorization': 'Bearer ' + settings.nara_llm_api_key})
    out['http_status'] = response.status_code
    data = response.json()
    error = data.get('error', {})
    out['status'] = error.get('status') if error.get('status') in ('PERMISSION_DENIED','UNAUTHENTICATED','RESOURCE_EXHAUSTED','INVALID_ARGUMENT') else 'OTHER'
    message = str(error.get('message', '')).lower()
    categories = {'leaked': 'KEY_REPORTED_LEAKED', 'expired': 'KEY_EXPIRED',
                  'api key not valid': 'KEY_INVALID', 'blocked': 'KEY_BLOCKED',
                  'disabled': 'API_DISABLED', 'location': 'LOCATION_RESTRICTED',
                  'quota': 'QUOTA', 'referer': 'REFERRER_RESTRICTION'}
    out['categories'] = [v for k,v in categories.items() if k in message]
    out['model_list_accessible'] = response.status_code == 200
    if response.status_code == 200:
        out['configured_model_listed'] = any(m.get('id', '').removeprefix('models/') == settings.nara_llm_model for m in data.get('data', []))
except Exception as exc:
    out['error_type'] = type(exc).__name__
target.write_text(json.dumps(out, indent=2), encoding='utf8')
print(json.dumps(out))
