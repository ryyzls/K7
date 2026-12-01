"""Frozen Generalization & Conversational Intelligence Test Suite (Local vs Hybrid)."""
import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from app.config import settings
from app.services.chatbot import engine, llm, llm_provider


async def run_turns(turns, lat=None, lon=None):
    state, history, outputs = None, [], []
    for msg in turns:
        res = await engine.process(msg, lat=lat, lon=lon, history=history, state=state)
        state = res.get('state')
        history.append({'role': 'user', 'text': msg})
        history.append({'role': 'assistant', 'text': res.get('text', '')})
        outputs.append(res)
    return outputs


class TestNaraGeneralization(unittest.TestCase):
    def setUp(self):
        self._orig_llm = settings.nara_llm_enabled
        self._orig_resp = settings.nara_llm_response_enabled
        llm_provider.provider.failures = 0
        llm_provider.provider.open_until = 0.0

    def tearDown(self):
        settings.nara_llm_enabled = self._orig_llm
        settings.nara_llm_response_enabled = self._orig_resp

    def test_01_seven_turn_conversation_local_and_hybrid(self):
        turns = [
            'Aku mau bawa bapak periksa jantung, tapi jangan rumah sakit yang jauh kali dari Medan Johor. Kalau bisa kelas B dan menerima BPJS.',
            'Medan Johor aja sebagai patokan.',
            'Kalau kelas A juga boleh sih, yang penting fasilitasnya lengkap.',
            'Adam Malik jangan ya, cari alternatif lain.',
            'Coba bandingin dua pilihan teratas tadi.',
            'Kayaknya aku lebih tertarik sama yang kedua. Fasilitasnya apa aja?',
            'Kasih nomor teleponnya.',
        ]
        for mode_name, llm_en, resp_en in [('LOCAL', False, False), ('HYBRID', True, True)]:
            with self.subTest(mode=mode_name):
                settings.nara_llm_enabled = llm_en
                settings.nara_llm_response_enabled = resp_en
                out = asyncio.run(run_turns(turns))
                self.assertEqual(out[0]['kind'], 'hospital_list')
                self.assertEqual(out[0]['total'], 38)
                self.assertEqual(out[0]['hospitals'][0]['kelas'], 'B')
                self.assertTrue(out[0]['hospitals'][0]['bpjs'])

                # T2 preserves search context & notes GPS needed for Medan Johor distance
                self.assertEqual(out[1]['kind'], 'hospital_list')
                self.assertEqual(out[1]['total'], 38)

                # T3 expands to A and ranks by facility completeness (Pirngadi, Siloam, Adam Malik)
                self.assertEqual(out[2]['kind'], 'hospital_list')
                self.assertEqual(out[2]['total'], 38)
                self.assertIn('A', out[2]['state']['plan']['preferences'])

                # T4 excludes Adam Malik, keeps 37 results
                self.assertEqual(out[3]['kind'], 'hospital_list')
                self.assertEqual(out[3]['total'], 37)
                self.assertNotIn('rs-171', [h['id'] for h in out[3]['hospitals']])

                # T5 compares top 2 after exclusion
                self.assertEqual(out[4]['kind'], 'comparison')
                self.assertEqual(len(out[4]['hospitals']), 2)
                second_id = out[4]['hospitals'][1]['id']
                self.assertNotEqual(second_id, 'rs-171')

                # T6 selects second compared hospital & shows facilities
                self.assertEqual(out[5]['kind'], 'detail')
                self.assertEqual(out[5]['hospitals'][0]['id'], second_id)

                # T7 gives phone of that selected hospital
                self.assertEqual(out[6]['kind'], 'contact')
                self.assertEqual(out[6]['hospitals'][0]['id'], second_id)

    def test_02_zero_results_preserves_last_successful_context(self):
        settings.nara_llm_enabled = False
        settings.nara_llm_response_enabled = False
        turns = [
            'Cari RS kelas B di Binjai.',
            'Yang ada radioterapi dan bedah saraf super khusus.',  # likely 0 results
            'Coba bandingin dua pilihan teratas tadi.',  # should still use Binjai results!
        ]
        out = asyncio.run(run_turns(turns))
        self.assertGreater(out[0]['total'], 0)
        self.assertEqual(out[1]['kind'], 'empty')
        self.assertEqual(out[1]['total'], 0)
        # Context preserved across empty result
        self.assertTrue(out[1]['state'].get('last_successful_result_ids'))
        self.assertIn(out[2]['kind'], ('comparison', 'clarification'))
        if out[2]['kind'] == 'comparison':
            self.assertEqual(out[2]['hospitals'][0]['id'], out[0]['hospitals'][0]['id'])

    def test_03_unsupported_subregion_and_informal_medan(self):
        settings.nara_llm_enabled = False
        settings.nara_llm_response_enabled = False
        out = asyncio.run(run_turns([
            'Cari RS di Medan Helvetia yang ada layanan anak, kalau bisa terima BPJS.',
        ]))
        self.assertEqual(out[0]['kind'], 'hospital_list')
        self.assertGreater(out[0]['total'], 0)
        self.assertIn('Medan Helvetia', out[0]['text'])
        self.assertIn('GPS', out[0]['text'])

    def test_04_topic_switch_and_reset(self):
        settings.nara_llm_enabled = False
        settings.nara_llm_response_enabled = False
        out = asyncio.run(run_turns([
            'Cari RS kelas A di Medan.',
            'Reset percakapan.',
            'Cari RS di Pematang Siantar.',
        ]))
        self.assertEqual(out[1]['kind'], 'text')
        self.assertEqual(out[2]['kind'], 'hospital_list')
        labels = [f['label'] for f in out[2]['active_filters']]
        self.assertIn('Kota Pematang Siantar', labels)
        self.assertNotIn('A', labels)

    def test_05_non_bpjs_hospital_and_validator_guard(self):
        # rs-157 Murni Teguh has bpjs=False; validator must reject overgeneralized "semua menerima BPJS"
        fake_resp = {
            'kind': 'hospital_list',
            'total': 2,
            'hospitals': [
                {'id': 'rs-157', 'nama': 'RS Umum Murni Teguh Memorial Hospital', 'bpjs': False, 'fasilitas': ['ICU'], 'layanan': ['Bedah']},
                {'id': 'rs-003', 'nama': 'RS Bhayangkara Tingkat II Medan', 'bpjs': True, 'fasilitas': ['ICU'], 'layanan': ['Bedah']},
            ],
            'text': 'Ditemukan 2 rumah sakit.',
        }
        with self.assertRaises(ValueError):
            llm._validate_grounded_reply('Semua rumah sakit tersebut menerima BPJS.', fake_resp)
        with self.assertRaises(ValueError):
            llm._validate_grounded_reply('Kedua rumah sakit ini memiliki alat EKG dan Ekokardiografi.', fake_resp)
        with self.assertRaises(ValueError):
            llm._validate_grounded_reply('Jaraknya hanya 2.3 km dari Medan Johor.', fake_resp)

    def test_06_provider_outage_and_medical_safety(self):
        settings.nara_llm_enabled = True
        settings.nara_llm_response_enabled = True
        with patch.object(llm_provider.provider, 'generate', new=AsyncMock(side_effect=RuntimeError('503'))):
            out = asyncio.run(run_turns([
                'Cari RS kelas B di Medan.',
                'Yang pertama alamatnya di mana?',
                'Saya sesak napas dan nyeri dada hebat sekarang!',
            ]))
            self.assertEqual(out[0]['kind'], 'hospital_list')
            self.assertEqual(out[1]['kind'], 'detail')
            self.assertTrue(out[2]['is_emergency'])


if __name__ == '__main__':
    unittest.main()
