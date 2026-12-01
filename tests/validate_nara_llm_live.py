"""Read-only runtime smoke checks; run inside backend container via stdin."""
import asyncio
import json
import time
import httpx
from sqlalchemy import text
from app.database.connection import engine
from app.config import settings
from app.services.chatbot import engine as nara, llm_provider

async def main():
    output = {'mode': 'actual Docker Compose; read-only', 'checks': {}, 'conversations': []}
    async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
        health = (await client.get('http://localhost:8000/api/health')).json()
        output['checks']['health'] = health
        output['checks']['chat_health'] = (await client.get('http://localhost:8000/api/chat/health')).json()
        output['checks']['frontend_http'] = (await client.get('http://localhost:8000/')).status_code
        query = 'SELECT ?g (COUNT(*) AS ?triples) WHERE { GRAPH ?g { ?s ?p ?o } } GROUP BY ?g'
        graphs = await client.post(settings.fuseki_url + '/query', data={'query': query}, headers={'Accept':'application/sparql-results+json'})
        output['checks']['named_graphs'] = graphs.json()['results']['bindings']
        state = None
        for q in ['Cari RS kelas B di Medan', 'Yang ada ICU juga', 'Yang kedua tadi', 'Nomor teleponnya?']:
            start = time.perf_counter()
            response = await client.post('http://localhost:8000/api/chat', json={'text':q,'state':state})
            data = response.json()
            state = data.get('state')
            output['conversations'].append({'question':q,'status':response.status_code,'ms':(time.perf_counter()-start)*1000,'response':data})
        emergency = (await client.post('http://localhost:8000/api/chat', json={'text':'Saya sesak napas sekarang'})).json()
        output['checks']['emergency'] = emergency.get('is_emergency') is True
    with engine.connect() as conn:
        role = conn.execute(text('SELECT current_user, rolsuper FROM pg_roles WHERE rolname=current_user')).first()
        output['checks']['postgres_role'] = {'name':role[0],'superuser':role[1]}
    # Real HTTP transport failure, against unavailable local Ollama; no test doubles.
    settings.nara_llm_enabled = True
    settings.nara_llm_model = 'unavailable-validation-model'
    settings.nara_llm_timeout = .5
    settings.nara_llm_base_url = 'http://127.0.0.1:11434/v1'
    question = 'tolong carikan rs yg periksa saraf tp jgn Adam Malik di medan klo bisa kelas B'
    local = await nara._process_local(question)
    result = await nara.process(question)
    output['checks']['real_transport_fallback'] = result == local
    output['checks']['llm_metrics'] = dict(llm_provider.METRICS)
    output['real_provider'] = {'status':'BLOCKED','reason':'No configured model/key; local Ollama unavailable'}
    print(json.dumps(output, ensure_ascii=False))

asyncio.run(main())
