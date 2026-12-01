"""Read-only checks inside backend; does not call Gemini or expose credentials."""
import json
import httpx
from sqlalchemy import text
from app.config import settings as s
from app.database.connection import engine

out = {'config':{name:getattr(s, 'nara_llm_'+name) for name in
                ('enabled','provider','model','base_url','timeout','max_tokens','response_enabled')}}
out['config']['key_present'] = bool(s.nara_llm_api_key)
with httpx.Client(timeout=10,trust_env=False) as client:
    out['health'] = client.get('http://localhost:8000/api/health').json()
    out['named_graphs'] = client.post(s.fuseki_url+'/query',data={
        'query':'SELECT ?g (COUNT(*) AS ?triples) WHERE { GRAPH ?g { ?s ?p ?o } } GROUP BY ?g'},
        headers={'Accept':'application/sparql-results+json'}).json()['results']['bindings']
with engine.connect() as conn:
    r = conn.execute(text('SELECT current_user, rolsuper FROM pg_roles WHERE rolname=current_user')).first()
    out['postgres'] = {'role':r[0],'superuser':r[1]}
out['provider_requests'] = 0
print(json.dumps(out,ensure_ascii=False))
