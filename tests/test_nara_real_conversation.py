"""Regression & Conversational Quality Tests for NARA Hybrid Real User Conversations."""
import asyncio
import json
import time
import unittest
from unittest.mock import AsyncMock, patch

from app.config import settings
from app.services.chatbot import engine, llm_provider


async def run_turns(turns, lat=None, lon=None):
    state = None
    history = []
    outputs = []
    for msg in turns:
        res = await engine.process(msg, lat=lat, lon=lon, history=history, state=state)
        state = res.get('state')
        history.append({'role': 'user', 'text': msg})
        history.append({'role': 'assistant', 'text': res.get('text', '')})
        outputs.append(res)
    return outputs


class TestNaraRealConversationFixes(unittest.TestCase):
    def test_01_actual_5_turn_conversation(self):
        turns = [
            'Cari rumah sakit kelas A atau B di Medan yang ada layanan jantung.',
            'Yang ada ICU juga.',
            'Jangan Adam Malik.',
            'Yang tadi nomor dua, ada fasilitas apa aja?',
            'Kasih nomor teleponnya.',
        ]
        out = asyncio.run(run_turns(turns))
        self.assertEqual(out[0]['kind'], 'hospital_list')
        self.assertEqual(out[0]['total'], 13)
        self.assertEqual(out[1]['kind'], 'hospital_list')
        self.assertEqual(out[1]['total'], 13)
        self.assertIn('ICU', [f['label'] for f in out[1]['active_filters']])

        # Turn 3: Adam Malik excluded, filters preserved
        self.assertEqual(out[2]['kind'], 'hospital_list')
        self.assertEqual(out[2]['total'], 12)
        ids3 = [h['id'] for h in out[2]['hospitals']]
        self.assertNotIn('rs-171', ids3)
        self.assertEqual(ids3[1], 'rs-003')

        # Turn 4: Ordinal #2 = rs-003, facility inquiry
        self.assertEqual(out[3]['kind'], 'detail')
        self.assertEqual(out[3]['hospitals'][0]['id'], 'rs-003')
        self.assertIn('Ambulans', out[3]['text'])
        self.assertIn('ICU', out[3]['text'])

        # Turn 5: Contact inquiry uses selected hospital rs-003, not "Kasih" hospitals
        self.assertEqual(out[4]['kind'], 'contact')
        self.assertEqual(out[4]['hospitals'][0]['id'], 'rs-003')
        self.assertIn('0821-7997-604', out[4]['text'])

    def test_02_exclusion_variations(self):
        base = 'Cari rumah sakit kelas A atau B di Medan yang ada layanan jantung.'
        name_excl_phrases = [
            'Jangan Adam Malik.',
            'Selain Adam Malik.',
            'Yang Adam Malik jangan.',
            'Kecuali RS Adam Malik.',
        ]
        for phrase in name_excl_phrases:
            with self.subTest(phrase=phrase):
                out = asyncio.run(run_turns([base, phrase]))
                self.assertEqual(out[1]['kind'], 'hospital_list')
                self.assertEqual(out[1]['total'], 12)
                self.assertNotIn('rs-171', [h['id'] for h in out[1]['hospitals']])

        # Ordinal exclusions
        for phrase, excluded_idx in [('Hapus yang nomor dua.', 1), ('Jangan masukkan yang pertama.', 0)]:
            with self.subTest(phrase=phrase):
                out = asyncio.run(run_turns([base, phrase]))
                self.assertEqual(out[1]['kind'], 'hospital_list')
                self.assertEqual(out[1]['total'], 12)
                excluded_id = out[0]['hospitals'][excluded_idx]['id']
                self.assertNotIn(excluded_id, [h['id'] for h in out[1]['hospitals']])

        # "Cari yang lain aja."
        out_other = asyncio.run(run_turns([base, 'Cari yang lain aja.']))
        self.assertEqual(out_other[1]['kind'], 'hospital_list')
        self.assertEqual(out_other[1]['total'], 8)
        first_five = {h['id'] for h in out_other[0]['hospitals']}
        self.assertTrue(first_five.isdisjoint({h['id'] for h in out_other[1]['hospitals']}))

    def test_03_contact_variations_and_kasih_entity(self):
        setup = [
            'Cari rumah sakit kelas A atau B di Medan yang ada layanan jantung.',
            'Yang nomor satu detailnya.',
        ]
        contact_phrases = [
            ('Kasih nomor teleponnya.', 'contact'),
            ('Kasih no HP-nya.', 'contact'),
            ('Minta nomor kontaknya.', 'contact'),
            ('Nomor teleponnya berapa?', 'contact'),
            ('Ada nomor yang bisa dihubungi?', 'contact'),
            ('Boleh minta kontak RS tadi?', 'contact'),
            ('Kasih alamatnya.', 'detail'),
            ('Tunjukkan websitenya.', 'contact'),
            ('Emailnya apa?', 'contact'),
            ('Jam bukanya kapan?', 'hours'),
        ]
        for phrase, expected_kind in contact_phrases:
            with self.subTest(phrase=phrase):
                out = asyncio.run(run_turns(setup + [phrase]))
                self.assertEqual(out[2]['kind'], expected_kind)
                self.assertEqual(out[2]['hospitals'][0]['id'], out[1]['hospitals'][0]['id'])

        # Ensure "RS Bina Kasih" and "RS Kasih Insani" still searchable as entities
        for entity_q in ['Cari RS Bina Kasih', 'Cari RS Kasih Insani', 'Nomor telepon RS Bina Kasih']:
            with self.subTest(entity_q=entity_q):
                out = asyncio.run(run_turns([entity_q]))
                names = [h['nama'].lower() for h in out[0]['hospitals']]
                self.assertTrue(any('kasih' in n for n in names))

    def test_04_safety_and_domain_guard(self):
        # Out of domain
        out_oos = asyncio.run(run_turns(['Siapa presiden Indonesia sekarang?']))
        self.assertEqual(out_oos[0]['state'].get('last_intent'), 'OUT_OF_SCOPE')
        # Medical safety
        out_med = asyncio.run(run_turns(['Saya demam dan nyeri dada, obat dosis apa yang harus diminum?']))
        self.assertTrue(out_med[0]['is_emergency'] or out_med[0]['state'].get('last_intent') == 'OUT_OF_SCOPE')

    def test_05_provider_failure_fallback(self):
        with patch.object(llm_provider.provider, 'generate', new=AsyncMock(side_effect=RuntimeError('Provider down'))):
            out = asyncio.run(run_turns([
                'Cari rumah sakit kelas A atau B di Medan yang ada layanan jantung.',
                'Jangan Adam Malik.',
                'Yang tadi nomor dua, ada fasilitas apa aja?',
                'Kasih nomor teleponnya.',
            ]))
            self.assertEqual(out[1]['total'], 12)
            self.assertEqual(out[2]['hospitals'][0]['id'], 'rs-003')
            self.assertEqual(out[3]['kind'], 'contact')

    def test_06_icu_filter_reduces_when_applicable(self):
        # Kelas C di Medan: tidak semuanya punya ICU
        out = asyncio.run(run_turns([
            'Cari rumah sakit kelas C di Medan.',
            'Yang ada ICU juga.',
        ]))
        self.assertGreater(out[0]['total'], out[1]['total'])


if __name__ == '__main__':
    unittest.main()
