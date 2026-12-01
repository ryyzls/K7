"""Bounded JSON transport; no tools, retries, conversation logs or dynamic endpoints."""
from __future__ import annotations

import asyncio
import json
import re
import time
from collections import Counter
from typing import Protocol
from urllib.parse import urlsplit

import httpx
from app.config import settings

METRICS = Counter()


class LanguageProvider(Protocol):
    async def generate(self, system: str, data: dict, schema: dict) -> dict: ...


class CompatibleProvider:
    """Ollama / explicitly configured OpenAI-compatible Chat Completions API."""
    def __init__(self):
        self.failures = 0
        self.open_until = 0.0
        self.inflight = 0

    def endpoint(self):
        base = settings.nara_llm_base_url.rstrip('/')
        url = urlsplit(base)
        if url.username or url.password or url.query or url.fragment:
            raise ValueError('Invalid provider endpoint')
        if settings.nara_llm_provider == 'ollama':
            # Local server only. No user-supplied host, redirect, proxy or arbitrary path.
            if url.scheme != 'http' or url.hostname not in ('localhost', '127.0.0.1', 'host.docker.internal', 'ollama') or url.port != 11434 or url.path != '/v1':
                raise ValueError('Ollama endpoint must be local')
        elif settings.nara_llm_provider == 'openai_compatible':
            # Explicit allowlist avoids arbitrary egress/SSRF. Extend in code after review.
            allowed = {('api.openai.com', '/v1'),
                       ('generativelanguage.googleapis.com', '/v1beta/openai')}
            if url.scheme != 'https' or (url.hostname, url.path) not in allowed or url.port not in (None, 443):
                raise ValueError('Provider host not allowed')
            if not settings.nara_llm_api_key:
                raise ValueError('Missing provider key')
        else:
            raise ValueError('Unsupported provider')
        if not re.fullmatch(r'[a-zA-Z0-9_.:/-]{1,100}', settings.nara_llm_model):
            raise ValueError('Configure an available model')
        return base + '/chat/completions'

    async def generate(self, system, data, schema):
        if time.monotonic() < self.open_until or self.inflight >= 4:
            raise ValueError('Provider temporarily unavailable')
        endpoint = self.endpoint()
        payload = {'model': settings.nara_llm_model, 'temperature': 0,
                   'max_tokens': max(128, min(1600, settings.nara_llm_max_tokens)),
                   'messages': [{'role': 'system', 'content': system},
                                {'role': 'user', 'content': json.dumps(data, ensure_ascii=False)}],
                   'response_format': {'type': 'json_schema', 'json_schema': {
                       'name': 'nara', 'schema': schema, 'strict': False}}}
        headers = {'Content-Type': 'application/json'}
        if settings.nara_llm_api_key:
            headers['Authorization'] = 'Bearer ' + settings.nara_llm_api_key
        started = time.monotonic()
        self.inflight += 1
        METRICS['calls'] += 1
        try:
            async def request():
                async with httpx.AsyncClient(follow_redirects=False, trust_env=False,
                                            timeout=max(.2, min(10., settings.nara_llm_timeout))) as client:
                    async with client.stream('POST', endpoint, json=payload, headers=headers) as response:
                        body = bytearray()
                        async for chunk in response.aiter_bytes():
                            body.extend(chunk)
                            if len(body) > 65536:
                                raise ValueError('Provider output too large')
                        if response.is_error:
                            # Retain bounded error body for controlled diagnostics only.
                            # Do not log exception, headers, body, or credential-bearing request.
                            response._content = bytes(body)
                            response.raise_for_status()
                return json.loads(body)
            result = await asyncio.wait_for(request(), max(.2, min(10., settings.nara_llm_timeout)))
            content = result['choices'][0]['message']['content']
            if len(content) > 16000:
                raise ValueError('Output too large')
            output = json.loads(content)
            if not isinstance(output, dict):
                raise ValueError('Expected JSON object')
            METRICS['provider_success'] += 1
            usage = result.get('usage') or {}
            for key in ('prompt_tokens', 'completion_tokens'):
                value = usage.get(key)
                if isinstance(value, int) and 0 <= value <= 100000:
                    METRICS[key] += value
            if not usage:
                METRICS['usage_unavailable'] += 1
            self.failures = 0
            return output
        except Exception:
            METRICS['errors'] += 1
            self.failures += 1
            if self.failures >= 3:
                self.open_until = time.monotonic() + 30
            raise
        finally:
            self.inflight -= 1
            METRICS['provider_ms'] += (time.monotonic()-started)*1000


provider: LanguageProvider = CompatibleProvider()
