"""RDF/resolver evidence for remaining benchmark discrepancies; no provider calls."""
import asyncio
import json
from pathlib import Path
from unittest.mock import patch
from run_nara_llm_benchmark import fixture_engine
with patch('sqlalchemy.create_engine', fixture_engine):
    from test_nara3 import oracle_ids
from app.config import settings
from app.services import hybrid_search as hs, hospital_repo
from app.services.chatbot.resolver import resolve_hospital_name
settings.nara_llm_enabled = False

async def main():
    await hs.snapshot()
    catalog = hospital_repo.get_all_hospitals()
    resolved = resolve_hospital_name('Murni Teguh', catalog)
    labels = ['Telinga Hidung Tenggorok - Bedah Kepala Leher', 'Telinga Hidung Tenggorok Kepala Leher',
              'Obstetri dan Ginekologi']
    evidence = {'provider_calls':0, 'service_counts':{label:len(oracle_ids(service=label)) for label in labels},
                'murni_resolution':resolved.get('status'),
                'murni_candidates':[{'id':h.get('id'), 'nama':h.get('nama')} for h in resolved.get('candidates', [])]}
    target = Path(__file__).resolve().parents[1]/'docs/nara/NARA_LLM_REMAINING_FAILURE_EVIDENCE.json'
    target.write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(evidence,ensure_ascii=False))

asyncio.run(main())
