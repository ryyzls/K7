"""Offline Gemini transport/SSRF contract tests: no network or real credentials."""
import asyncio
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import httpx
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.config import settings
from app.services.chatbot.llm_provider import CompatibleProvider, METRICS
from app.services.chatbot.llm import Interpretation
from app.services.chatbot.planning import QueryPlan

BASE = 'https://generativelanguage.googleapis.com/v1beta/openai'

class GeminiTransport(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.patches = [patch.object(settings, field, value) for field, value in {
            'nara_llm_provider':'openai_compatible', 'nara_llm_base_url':BASE,
            'nara_llm_api_key':'synthetic-test-only', 'nara_llm_model':'gemini-3.5-flash-lite',
            'nara_llm_timeout':1, 'nara_llm_max_tokens':900}.items()]
        for p in self.patches: p.start()

    def tearDown(self):
        for p in reversed(self.patches): p.stop()

    def test_exact_host_path_pairs(self):
        for url in [BASE, BASE+'/', 'https://generativelanguage.googleapis.com:443/v1beta/openai']:
            settings.nara_llm_base_url = url
            self.assertTrue(CompatibleProvider().endpoint().endswith('/chat/completions'))
        for url in [BASE.replace('https:', 'http:'), BASE.replace('.com', '.com.attacker.test'),
                    BASE.replace('/v1beta/openai', '/v1'), BASE+'/../models', BASE+'?x=1',
                    BASE+'#fragment', BASE.replace('.com', '.com:3030'),
                    BASE.replace('https://', 'https://user:pass@'),
                    'https://169.254.169.254/v1beta/openai',
                    'https://api.openai.com/v1beta/openai',
                    'https://generativelanguage.googleapis.com/%76%31beta/openai']:
            settings.nara_llm_base_url = url
            with self.assertRaises(ValueError): CompatibleProvider().endpoint()

    def test_existing_providers_remain_supported(self):
        settings.nara_llm_base_url = 'https://api.openai.com/v1'
        self.assertEqual(CompatibleProvider().endpoint(), 'https://api.openai.com/v1/chat/completions')
        settings.nara_llm_provider = 'ollama'
        settings.nara_llm_base_url = 'http://localhost:11434/v1'
        self.assertEqual(CompatibleProvider().endpoint(), 'http://localhost:11434/v1/chat/completions')

    async def test_schema_auth_parameters_and_queryplan(self):
        schema = Interpretation.model_json_schema()
        output = {'condition':{'op':'atom','field':'region','value':'Kota Medan'}, 'limit':3}
        successes_before = METRICS['provider_success']
        def handle(request):
            self.assertEqual(str(request.url), BASE+'/chat/completions')
            self.assertEqual(request.headers['authorization'], 'Bearer synthetic-test-only')
            body = json.loads(request.content)
            self.assertEqual(body['max_tokens'], 900)
            self.assertEqual(body['model'], 'gemini-3.5-flash-lite')
            self.assertEqual(body['response_format']['json_schema']['schema'], schema)
            self.assertNotIn('tools', body)
            return httpx.Response(200, json={'choices':[{'message':{'content':json.dumps(output)}}]})
        original = httpx.AsyncClient
        def client(**kwargs):
            self.assertFalse(kwargs['follow_redirects'])
            self.assertFalse(kwargs['trust_env'])
            return original(transport=httpx.MockTransport(handle), **kwargs)
        with patch('app.services.chatbot.llm_provider.httpx.AsyncClient', client):
            parsed = Interpretation.model_validate(await CompatibleProvider().generate('test', {}, schema))
        self.assertEqual(METRICS['provider_success'] - successes_before, 1)
        plan = QueryPlan(condition=parsed.condition, limit=parsed.limit)
        self.assertEqual(plan.condition.value, 'Kota Medan')
        self.assertEqual(plan.limit, 3)

    async def test_forbidden_response_is_not_retried(self):
        calls = []
        def handle(request):
            calls.append(True)
            return httpx.Response(403, json=[{'error':{'message':'Denied'}}])
        original = httpx.AsyncClient
        with patch('app.services.chatbot.llm_provider.httpx.AsyncClient',
                   lambda **kwargs: original(transport=httpx.MockTransport(handle), **kwargs)):
            with self.assertRaises(httpx.HTTPStatusError):
                await CompatibleProvider().generate('test', {}, {})
        self.assertEqual(len(calls), 1)

if __name__ == '__main__': unittest.main(verbosity=2)
