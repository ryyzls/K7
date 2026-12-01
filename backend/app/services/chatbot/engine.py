"""NARA 3 deterministic orchestration. All hospital facts come from existing services."""
from __future__ import annotations

import asyncio
import copy
import json
import math
import re
import time
from collections import OrderedDict
from app.services import hybrid_search as hs, hospital_repo, sparql_service as sp
from app.services.chatbot.planning import (
    QueryPlan, Condition, normalize_message, is_emergency, parse_condition, leaves, prune, combine,
)
from app.services.chatbot.resolver import (
    resolve_hospital_name,
    clean_hospital_query,
    clean_attribute_hospital_query,
    extract_attribute,
    extract_attributes,
)
from app.services.chatbot.formatters import haversine_distance
from app.services.comparison_service import compare_hospitals
from app.services.alternatives_service import find_alternatives
from app.services.enrichment_service import get_hospital_enrichment
from app.services.dbpedia_service import get_dbpedia_info

TOOLS = {'search': hs.search, 'detail': sp.get_hospital, 'compare': compare_hospitals,
         'alternatives': find_alternatives, 'region': get_dbpedia_info}
QUICK = ['Cari RS di Medan', 'RS terdekat', 'Cari layanan jantung', 'Cari IGD']
_search_cache = OrderedDict()


async def search_plan(runner, plan, snap):
    # Cache only pre-distance evidence. Coordinates and conversation text are never cached.
    def canonical(c):
        if c is None: return None
        if c.op in ('and','or'):
            children=[]
            def flatten(node):
                if node.op==c.op:
                    for child in node.children: flatten(child)
                else: children.append(canonical(node))
            flatten(c)
            return [c.op, sorted(children,key=lambda v:json.dumps(v,sort_keys=True))]
        return [c.op,c.field,c.value,[canonical(child) for child in c.children]]
    key = (snap['time'], json.dumps([canonical(plan.condition),plan.sorting,plan.limit,sorted(plan.excluded_ids),plan.intent],sort_keys=True))
    cached = _search_cache.get(key)
    if cached and time.monotonic() - cached[0] < 30:
        return copy.deepcopy(cached[1])
    result = await runner.run('search', planned_tree=plan.condition.tree() if plan.condition else None, limit=500)
    _search_cache[key] = (time.monotonic(), copy.deepcopy(result))
    while len(_search_cache) > 64: _search_cache.popitem(last=False)
    return result


class ToolRunner:
    def __init__(self): self.calls = 0

    async def run(self, name, *args, **kwargs):
        self.calls += 1
        if self.calls > 8:
            raise ValueError('Tool budget exceeded')
        return await asyncio.wait_for(TOOLS[name](*args, **kwargs), timeout=15)


def reply(text, state, kind='text', hospitals=None, **extra):
    hospitals = hospitals or []
    quick = ['Nomor teleponnya?', 'Jam operasionalnya?', 'Ada alternatif lain?'] if len(hospitals) == 1 else ['Yang pertama tadi', 'Bandingkan yang pertama dan kedua', 'Tampilkan tiga saja'] if len(hospitals) > 1 else QUICK
    return dict(text=text, state=state, kind=kind, hospitals=hospitals,
                is_emergency=kind == 'emergency', quick_replies=quick,
                data_note='Data CariSehat; ketersediaan layanan bukan informasi real-time.', **extra)


def filters(condition):
    output = []
    seen = set()
    def walk(c, path='0', negative=False):
        if not c: return
        if c.op == 'atom':
            key = (c.field or 'hospital', c.value, negative)
            if key in seen:
                return
            seen.add(key)
            label = c.value
            if c.field == 'hours':
                parts = c.value.split(':')
                if parts[0] == 'day': label = ('Poliklinik ' if parts[1]=='poliklinik' else 'Pendaftaran ' if parts[1]=='pendaftaran' else 'Reguler ' if parts[1]=='reguler' else '') + 'buka hari ' + parts[-1]
                elif parts[0] == 'open_now': label = 'Buka sekarang'
                elif parts[0] == 'closes_ge': label = f'Poliklinik buka sampai jam {parts[-2]} {parts[-1]}'
                elif parts[0] == 'morning': label = 'Pendaftaran pagi'
            output.append({'id': path, 'field': c.field or 'hospital', 'value': c.value,
                           'label': ('Selain ' if negative else '') + label})
        for i, child in enumerate(c.children): walk(child, f'{path}.{i}', negative or c.op == 'not')
    walk(condition)
    return output


async def _process_local(user_text, lat=None, lon=None, history=None, state=None, location_status=None, seed=None):
    # No shared conversation memory or raw-message logging. Client state contains public filters/IDs only.
    if not isinstance(user_text, str) or not user_text.strip() or len(user_text) > 4000:
        return reply('NARA membantu mencari rumah sakit. Masukkan pesan antara 1 dan 4000 karakter.', {}, 'error')
    text = normalize_message(user_text)
    if is_emergency(text):
        return reply('Segera cari pertolongan medis melalui IGD atau hubungi layanan darurat 119. Jangan menunggu hasil pencarian rumah sakit.',
                     {'last_intent': 'EMERGENCY'}, 'emergency')
    if re.search(r'[<>"\\{}\[\]*+$^|;\']|\b(select|union|where|insert|delete|drop|construct)\b', text):
        return reply('Masukkan pertanyaan pencarian rumah sakit atau layanan medis.', {}, 'clarification')
    try:
        if len(json.dumps(state or {})) > 24000: raise ValueError('State too large')
        previous = QueryPlan.model_validate((state or {}).get('plan', {}))
        last_ok_plan_raw = (state or {}).get('last_successful_plan')
        last_ok_plan = QueryPlan.model_validate(last_ok_plan_raw) if isinstance(last_ok_plan_raw, dict) else previous
        prev_ok_plan_raw = (state or {}).get('prev_successful_plan')
        prev_ok_plan = QueryPlan.model_validate(prev_ok_plan_raw) if isinstance(prev_ok_plan_raw, dict) else None
    except (ValueError, TypeError, AttributeError):
        return reply('Konteks tidak valid. Mulai percakapan baru.', {}, 'error')
    current = {
        'plan': previous.model_dump(),
        'last_successful_plan': last_ok_plan.model_dump(),
        'prev_successful_plan': prev_ok_plan.model_dump() if prev_ok_plan else None,
        'last_hospital_ids': [],
        'active_filters': filters(previous.condition),
    }
    # Accept identifiers only; never accept client-supplied hospital facts.
    ids = (state or {}).get('last_hospital_ids', [])
    if not isinstance(ids, list) or len(ids) > 20 or any(not isinstance(x, str) or not re.fullmatch(r'rs-\d{3}', x) for x in ids):
        return reply('Konteks rumah sakit tidak valid.', {}, 'error')
    current['last_hospital_ids'] = ids[:]
    result_ids = (state or {}).get('last_result_ids', ids)
    if not isinstance(result_ids, list) or len(result_ids)>20 or any(not isinstance(x,str) or not re.fullmatch(r'rs-\d{3}',x) for x in result_ids):
        return reply('Konteks hasil tidak valid.', {}, 'error')
    current['last_result_ids'] = result_ids[:]
    ok_result_ids = (state or {}).get('last_successful_result_ids', result_ids)
    if not isinstance(ok_result_ids, list) or len(ok_result_ids) > 20 or any(not isinstance(x, str) or not re.fullmatch(r'rs-\d{3}', x) for x in ok_result_ids):
        return reply('Konteks hasil berhasil tidak valid.', {}, 'error')
    current['last_successful_result_ids'] = ok_result_ids[:]
    compared_ids = (state or {}).get('compared_hospital_ids', [])
    if not isinstance(compared_ids, list) or len(compared_ids) > 3 or any(not isinstance(x, str) or not re.fullmatch(r'rs-\d{3}', x) for x in compared_ids):
        return reply('Konteks perbandingan tidak valid.', {}, 'error')
    current['compared_hospital_ids'] = compared_ids[:]
    sel_id = (state or {}).get('selected_hospital_id')
    if sel_id is not None:
        if not isinstance(sel_id, str) or not re.fullmatch(r'rs-\d{3}', sel_id):
            return reply('Konteks pilihan rumah sakit tidak valid.', {}, 'error')
        current['selected_hospital_id'] = sel_id
        if isinstance((state or {}).get('selected_hospital_name'), str):
            current['selected_hospital_name'] = (state or {}).get('selected_hospital_name')[:160]
    if isinstance((state or {}).get('pending'), str):
        current['pending'] = (state or {}).get('pending')[:40]
    if re.search(r'\b(reset|mulai ulang|percakapan baru|hapus semua filter)\b', text):
        return reply('Percakapan baru. Sebutkan rumah sakit, wilayah, atau layanan yang dicari.', {}, 'text')
    if re.fullmatch(r'(?:halo|hai|hi|helo|hello|selamat (?:pagi|siang|sore|malam))(?:\s+nara)?[!. ]*', text):
        return reply('Halo, saya NARA. Cari rumah sakit, layanan medis, atau informasi rumah sakit di Sumatera Utara.', {**current, 'last_intent': 'GREETING'})
    if re.search(r'^(terima kasih|makasih|thanks|thank you)\b', text):
        return reply('Sama-sama.', {**current, 'last_intent': 'GRATITUDE'})
    if re.fullmatch(r'(bye|dadah|sampai jumpa|selamat tinggal)[!. ]*', text):
        return reply('Sampai jumpa.', {**current, 'last_intent': 'FAREWELL'})
    if text in ('bantuan', '/bantuan') or re.search(r'cara (pakai|menggunakan|mencari)|kamu (siapa|bisa.*apa)|apa itu carisehat', text):
        return reply('Saya NARA, asisten pencarian rumah sakit CariSehat. Coba “RS di Medan dengan ICU”, pilih hasil, lalu tanyakan kontak atau jadwalnya. Gunakan / untuk melihat perintah.', {**current, 'last_intent': 'FAQ'})
    if 'terbaik' in text or 'rating' in text:
        return reply('Kriteria apa yang Anda perlukan: layanan, fasilitas, kelas, atau lokasi? CariSehat tidak memuat rating kualitas pelayanan.', {**current, 'last_intent': 'RATING_INQUIRY'}, 'clarification')
    if re.search(r'\b(jakarta|bandung|surabaya|luar sumatera utara)\b', text):
        return reply('Cakupan CariSehat hanya rumah sakit di Sumatera Utara.', {**current, 'last_intent': 'OUT_OF_SCOPE'})
    # Guard: hanya untuk murah/bagus standalone (bukan "lebih bagus kalau ada X" yang merupakan preferensi)
    if re.search(r'\b(murah|saya butuh dokter)\b', text) or (re.search(r'\bbagus\b', text) and not re.search(r'\blebih bagus kalau\b', text)):
        return reply('Sebutkan wilayah dan layanan yang Anda perlukan. Data biaya dan rating kualitas belum tersedia.', {**current, 'last_intent': 'KLARIFIKASI'}, 'clarification')
    if re.search(r'lebih lengkap|sesuai dengan kebutuhan|mau berobat', text) and not (previous.condition or last_ok_plan.condition or re.search(r'\b(kelas [abcd]|fasilitas|layanan|medan|saraf|jantung)\b', text)):
        return reply('Sebutkan wilayah, layanan, atau fasilitas yang diperlukan. Untuk membandingkan fasilitas, pilih dua atau tiga rumah sakit.', {**current, 'last_intent':'KLARIFIKASI'}, 'clarification')
    # Guard non-domain topics (weather, recipes, politics, etc.) unless explicit RS context is present
    from app.services.chatbot.scope import NON_HOSPITAL_PATTERNS
    if any(re.search(p, text) for p in NON_HOSPITAL_PATTERNS) and not re.search(r'\b(rs|rumah sakit|rsud|rsup|rsu|rsia|rsk|faskes)\b', text):
        return reply('NARA berfokus pada pencarian rumah sakit dan layanan kesehatan di Sumatera Utara.', {**current, 'last_intent': 'OUT_OF_SCOPE'})
    # Symptoms already past/negative/hypothetical must never fall through to legacy emergency matching.
    if re.search(r'nyeri|sesak|stroke|pingsan|obat|dosis|diagnos|demam|sakit kepala|apakah saya', text) and not re.search(r'\b(rs|rumah sakit|cari|dokter|layanan|poli)\b', text):
        return reply('NARA membantu mencari rumah sakit dan layanan, bukan menentukan diagnosis atau obat. Sebutkan wilayah atau layanan yang Anda cari.', {**current, 'last_intent': 'OUT_OF_SCOPE'})
    runner = ToolRunner()
    try:
        return await asyncio.wait_for(_execute(text, current, previous, runner, lat, lon), 25)
    except ValueError as exc:
        # Validation messages are controlled; no stacktrace or source data in user response.
        return reply(str(exc) if str(exc).startswith(('Gunakan', 'Tanda', 'Data', 'Masukkan')) else 'Kriteria belum dapat diproses. Sederhanakan pertanyaan tanpa menghapus kebutuhan utama.', current, 'clarification')
    except Exception:
        return reply('Sumber data rumah sakit sedang tidak dapat diakses. Coba kembali; filter Anda tetap tersimpan.', current, 'error', retryable=True)


async def _execute(text, current, previous, runner, lat, lon, proposal=None):
    regional = re.match(r'^(?:info|profil|tentang) (?:wilayah|kota|kabupaten) (.+?)[?.]*$', text)
    if regional:
        try:
            info = await runner.run('region', regional[1])
        except Exception:
            info = None
        available = info and info.get('status') == 'ok'
        return reply('Informasi wilayah dari DBpedia.' if available else 'Informasi wilayah belum dapat diakses. Pencarian rumah sakit tetap dapat digunakan.', current, 'region', regional_info=info if available else None)
    attrs = extract_attributes(text)
    search_request = bool(re.search(r'\b(cari|tambah|hapus|ganti|ubah|maksud saya|kelas [abcd]|yang (?:punya|ada|memiliki)|ada dokter|di .*yang|(?:rumah sakit|rs) (?:di|dengan|untuk|selain|kecuali))\b', text))
    if search_request or re.search(r'24 jam|buka sekarang|buka hari|terdekat|paling dekat', text):
        attrs = []
    if re.search(r'spesialisasi', text) and 'layanan' not in attrs:
        attrs.append('layanan')
    if re.match(r'^apakah rs .+buka sekarang', text):
        attrs = ['jam_buka']
    if proposal and proposal[0].requested_attributes:
        attrs = list(proposal[0].requested_attributes)
    attr = attrs[0] if attrs else None
    ids = current['last_hospital_ids']
    if not ids and attrs and not proposal:
        if re.match(r'^(?:poli|layanan|fasilitas)\b', text):
            attrs, attr = [], None
        elif len(text.split()) == 1:
            vocabulary = (await hs.snapshot())['vocab']
            match = vocabulary.get(hs.norm(text))
            if match and match[0] in ('service', 'facility', 'concept'):
                attrs, attr = [], None
    ordinals = {'pertama': 0, 'kedua': 1, 'ketiga': 2, 'keempat': 3, 'kelima': 4}
    compared_ids = current.get('compared_hospital_ids') or []
    result_ids = current.get('last_successful_result_ids') or current.get('last_result_ids') or ids
    ordinal_pool = compared_ids if (compared_ids and not re.search(r'\b(daftar|pencarian|hasil|hapus|jangan|kecuali|selain)\b', text)) else result_ids
    selected = [ordinal_pool[index] for word, index in ordinals.items() if re.search(r'\b'+word+r'\b', text) and index < len(ordinal_pool)]
    position_words = {'satu': 1, 'dua': 2, 'tiga': 3, 'empat': 4, 'lima': 5,
                      'enam': 6, 'tujuh': 7, 'delapan': 8, 'sembilan': 9, 'sepuluh': 10}
    references = re.findall(r'\b(?:nomor|pilihan|opsi|urutan)\s+(\d{1,2}|satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh)\b', text)
    if references:
        indexes = [int(word) if word.isdigit() else position_words[word] for word in references]
        if ordinal_pool and any(index < 1 or index > len(ordinal_pool) for index in indexes):
            return reply('Nomor hasil tersebut belum tersedia. Pilih nomor dari hasil pencarian terakhir.', current, 'clarification')
        if ordinal_pool:
            selected = list(dict.fromkeys(selected + [ordinal_pool[index-1] for index in indexes]))
            if attrs == ['telepon'] and not re.search(r'telepon|telp|kontak|no\s*hp|no\s*telp', text):
                attrs, attr = [], None
        else:
            attrs, attr = [], None
    if re.search(r'\bterakhir\b', text) and ordinal_pool:
        selected.append(ordinal_pool[-1])
    explicit_id = re.fullmatch(r'(?:detail|bandingkan) (rs-\d{3})(?: (rs-\d{3}))?(?: (rs-\d{3}))?', text)
    if explicit_id: selected = [x for x in explicit_id.groups() if x]
    all_hospitals = hospital_repo.get_all_hospitals()
    excluded_references = []
    is_exclusion_phrase = bool(re.match(r'^(?:selain|kecuali|bukan|jangan|hapus|hilangkan)\b', text) or re.search(r'\b(?:yang\s+.+?\s+selain|masukkan\s+yang)\b', text))
    if selected and (is_exclusion_phrase or re.search(r'\b(?:hapus|keluarkan|buang)\b', text)):
        excluded_references, selected, attr = selected, [], None
    elif not selected and not proposal and (previous.condition or result_ids or current.get('last_successful_plan', {}).get('condition')):
        # Cek eksklusi berbasis nama RS ("jangan adam malik", "selain adam malik", "kecuali rs adam malik", "yang adam malik jangan", "adam malik jangan ya, cari alternatif lain")
        excl_name_match = (
            re.match(r'^(?:selain|kecuali|bukan|jangan|hapus|hilangkan)(?:\s+masukkan)?\s+(.+?)[?.! ]*$', text)
            or re.match(r'^yang\s+(.+?)\s+(?:selain|jangan|hapus|tidak\s+usah|ga\s+usah)[?.! ]*$', text)
            or re.match(r'^(.+?)\s+(?:selain|jangan)(?:\s+ya)?(?:\s*,\s*.*)?$', text)
        )
        if excl_name_match:
            candidate_excl = clean_attribute_hospital_query(excl_name_match.group(1))
            if candidate_excl and not re.fullmatch(r'kelas\s+[abcd]', candidate_excl) and not re.search(r'\bjauh\b', excl_name_match.group(1)):
                res_excl = resolve_hospital_name(candidate_excl, all_hospitals)
                if res_excl.get('status') == 'dominant':
                    excluded_references = [res_excl['target_rs']['id']]
                    attr = None
                elif res_excl.get('status') == 'disambiguate':
                    return reply('Rumah sakit mana yang ingin dikecualikan?', current, 'clarification', res_excl.get('candidates', [])[:5])
        elif re.fullmatch(r'(?:cari\s+)?(?:yang\s+)?lain(?:\s+saja)?[?.! ]*', text) and (ids or current.get('selected_hospital_id')):
            to_excl = ids if len(ids) > 1 else ([current['selected_hospital_id']] if current.get('selected_hospital_id') else ids)
            excluded_references = [x for x in to_excl if x]
            attr = None
    compare = bool(re.search(r'banding|perbandingan|\bvs\b', text))
    # Jika user berkata "bandingkan dua yang paling atas" / "dua pilihan teratas" -> ambil N teratas
    top_cmp = re.search(r'\b(dua|2|tiga|3)\s+(?:pilihan\s+)?(?:yang\s+)?(?:paling\s+)?(?:teratas|atas|pertama)\b|\bpilihan\s+teratas\b', text)
    if compare and not selected and result_ids and (top_cmp or re.search(r'\byang\s+tadi\b', text)):
        n_top = 3 if (top_cmp and top_cmp.group(1) in ('tiga', '3')) else 2
        selected = result_ids[:n_top]
    alternative = bool(re.search(r'alternatif|yang mirip|bukan yang itu|selain rumah sakit ini', text)) and not excluded_references
    if not excluded_references and re.search(r'\byang lain\b', text) and (len(ids) == 1 or current.get('selected_hospital_id')) and not previous.condition:
        alternative = True
    if proposal:
        selected = proposal[0].hospital_ids[:]
        excluded_references = list(dict.fromkeys(excluded_references + proposal[0].excluded_ids))
        compare = proposal[0].intent == 'COMPARE'
        alternative = False
    # Resolve names only for attribute/detail/comparison requests. Search criteria go to shared search first.
    if compare and len(selected) == 1 and len(ids) == 1 and ids[0] != selected[0]:
        selected = [ids[0], selected[0]]
    elif compare and not selected:
        chunks = re.split(r'\s*,\s*(?:dan\s+)?|\s+(?:dan|dengan|vs)\s+', re.sub(r'^.*?(?:bandingkan|banding|perbandingan)\s*', '', text).strip(' .?!'))
        for chunk in chunks[:3]:
            resolved = resolve_hospital_name(chunk.strip(' .?!'), all_hospitals)
            if resolved.get('status') == 'dominant':
                selected.append(resolved['target_rs']['id'])
            elif resolved.get('status') == 'disambiguate' and resolved.get('candidates'):
                selected.append(resolved['candidates'][0]['id'])
    resolved = None
    if not proposal and (not selected) and (not excluded_references) and (attr or alternative or re.match(r'^(detail|profil|info)\b', text)):
        cleaned = clean_attribute_hospital_query(text)
        if cleaned:
            resolved = resolve_hospital_name(cleaned, all_hospitals)
            if resolved.get('status') == 'dominant': selected = [resolved['target_rs']['id']]
            elif resolved.get('status') == 'disambiguate':
                choices = resolved.get('candidates', [])[:5]
                return reply('Rumah sakit mana yang dimaksud?', current, 'clarification', choices)
        if not selected and current.get('selected_hospital_id'):
            selected = [current['selected_hospital_id']]
        elif not selected and len(ids) == 1:
            selected = ids[:]
    if proposal and selected:
        candidate_plan = proposal[0]
        snap = await hs.snapshot()
        evidence = await search_plan(runner, candidate_plan, snap)
        allowed = {h['id'] for h in evidence['items']} - set(candidate_plan.excluded_ids)
        if any(hid not in allowed for hid in selected):
            raise ValueError('Selected entity violates mandatory filters')
    if compare and selected:
        if len(set(selected)) < 2:
            return reply('Pilih dua atau tiga rumah sakit untuk dibandingkan.', current, 'clarification')
        data = await runner.run('compare', selected[:3])
        current.update(
            last_intent='COMPARE',
            last_hospital_ids=selected[:3],
            compared_hospital_ids=selected[:3],
        )
        return reply('Perbandingan berdasarkan data yang tercatat.', current, 'comparison', data['hospitals'], comparison=data)
    if selected and not compare and not alternative:
        h = await runner.run('detail', selected[0])
        if not h: return reply('Rumah sakit tidak ditemukan.', current, 'empty')
        current.update(
            last_intent='ATRIBUT' if attr else 'DETAIL',
            last_hospital_ids=[h['id']],
            selected_hospital_id=h['id'],
            selected_hospital_name=h['nama'],
        )
        enrichment = get_hospital_enrichment(h['id'])
        if re.search(r'punya|memiliki|ada', text) and attr not in ('telepon','email','website','alamat','jam_buka'):
            snap = await hs.snapshot()
            _, atoms, _, _, _ = hs.parse(text.strip('?.'), snap)
            requirements = [a for a in atoms if a.field in ('service','facility','concept')]
            if requirements:
                condition = None
                for atom in requirements: condition = combine(condition, Condition(op='atom',field=atom.field,value=atom.value))
                evidence = await runner.run('search', planned_tree=condition.tree(), limit=500)
                known = h['id'] in {item['id'] for item in evidence['items']}
                labels = ', '.join(a.value for a in requirements)
                answer = f'{labels} tercatat dalam data rumah sakit ini.' if known else f'{labels}: Belum tersedia bukti yang memenuhi kriteria di data CariSehat; bukan berarti layanan tersebut tidak ada.'
                return reply(answer,current,'detail',[h])
        if attr in ('jarak', 'rute'):
            if lat is None or lon is None:
                return reply('Aktifkan lokasi untuk menghitung jarak garis lurus ke rumah sakit ini.', current, 'location_request', [h])
            if h.get('lat') is None or h.get('lon') is None or h.get('sumber_koordinat') not in ('osm','jalan','nama'):
                return reply('Koordinat rumah sakit belum memadai untuk menghitung jarak.', current, 'detail', [h])
            distance = haversine_distance(lat,lon,h['lat'],h['lon'])
            h = {**h, 'distance_km': distance}
            return reply(f'Jarak garis lurus ke {h["nama"]}: {distance:.1f} km; bukan jarak perjalanan.',current,'detail',[h])
        if attr == 'jam_buka':
            return reply('Jadwal operasional tercatat per unit (WIB).', current, 'hours', [h], hours=enrichment.get('jam_operasional', {}))
        if len(attrs) > 1 or any(a in ('telepon', 'email', 'website', 'alamat', 'kelas', 'pemilik', 'jenis', 'bpjs', 'direktur') for a in attrs):
            scalar_attrs = [a for a in attrs if a in ('telepon', 'email', 'website', 'alamat', 'kelas', 'pemilik', 'jenis', 'bpjs', 'direktur')]
            if scalar_attrs:
                repo_h = hospital_repo.get_hospital_by_id(h['id'])
                kw = enrichment.get('kontak_dan_website') or {}
                label_map = {'telepon': 'Nomor telepon', 'email': 'Email', 'website': 'Website', 'alamat': 'Alamat', 'bpjs': 'BPJS'}
                parts = []
                for a in scalar_attrs:
                    val = h.get(a)
                    if a == 'bpjs' and isinstance(val, bool):
                        val = 'Tercatat menerima BPJS (perlu konfirmasi RS)' if val else 'Tidak tercatat menerima BPJS'
                    if val in (None, '') and a in ('telepon', 'email', 'website'):
                        if repo_h:
                            val = repo_h.get(a)
                        if val in (None, ''):
                            key_map = {'telepon': 'telepon', 'email': 'email', 'website': 'website_resmi'}
                            val = kw.get(key_map[a]) or kw.get(a)
                    prefix = label_map.get(a, a.capitalize())
                    parts.append(f"{prefix}: {val if val not in (None, '') else 'Belum tersedia pada data CariSehat'}")
                is_contact = any(a in ('telepon', 'email', 'website') for a in scalar_attrs)
                return reply(
                    f"{h['nama']} — " + '; '.join(parts) + ".",
                    current,
                    'contact' if is_contact else 'detail',
                    [h],
                )
        if attr in ('layanan', 'fasilitas', 'icu'):
            if attr == 'layanan':
                values = list(dict.fromkeys(h.get('layanan', []) or []))
                label = f"Layanan tercatat di {h['nama']}"
            else:
                base_fac = list(h.get('fasilitas', []) or [])
                fb = enrichment.get('fasilitas_medis_berbukti') or {}
                diag = list(fb.get('diagnostik') or [])
                crit = [
                    k.replace('_', ' ').upper() if 'icu' in k.lower() or 'hcu' in k.lower() else k.replace('_', ' ').title()
                    for k, v in (fb.get('kritis') or {}).items()
                    if isinstance(v, (int, float)) and v > 0
                ]
                values = list(dict.fromkeys(base_fac + diag + crit))
                label = f"Fasilitas tercatat di {h['nama']} (perlu konfirmasi rumah sakit)"
            return reply(f"{label}: {', '.join(values) or 'Belum tersedia'}.", current, 'detail', [h])
        return reply(f"{h['nama']} — {h.get('kabkota') or 'Belum tersedia'}, kelas {h.get('kelas') or 'Belum tersedia'}.", current, 'detail', [h])
    if attr and not selected and not re.search(r'\b(cari|yang punya|yang ada)\b', text):
        return reply('Pilih rumah sakit atau sebutkan namanya terlebih dahulu untuk melihat informasi '+('jam/jadwal yang tercatat.' if attr=='jam_buka' else 'yang diminta.'), {**current,'last_intent':'JAM_BUKA_INQUIRY' if attr=='jam_buka' else 'KLARIFIKASI'}, 'clarification')

    snap = await hs.snapshot()
    last_ok_plan = QueryPlan.model_validate(current.get('last_successful_plan') or {})
    plan = previous.model_copy(deep=True)
    if not plan.condition and not plan.excluded_ids and last_ok_plan.condition:
        plan = last_ok_plan.model_copy(deep=True)
    nearest = bool(re.search(r'terdekat|paling dekat|dekat (saya|sini)|sekitar saya', text))
    limit_match = re.search(r'\b(\d{1,2}|satu|dua|tiga|empat|lima|sepuluh)\s*(?:rs|rumah sakit|saja|hasil)', text)
    numbers = {'satu':1,'dua':2,'tiga':3,'empat':4,'lima':5,'sepuluh':10}
    limit = min(20, max(1, numbers.get(limit_match[1], int(limit_match[1]) if limit_match[1].isdigit() else 5))) if limit_match else None

    # --- Preference & Expansion detection ---
    pref_match = re.search(
        r'\b(?:kalau bisa|lebih bagus kalau ada|lebih bagus kalau|utamakan|lebih baik kalau ada|lebih baik kalau|yang penting)\b(.+)$',
        text
    )
    pref_text = pref_match.group(1).strip() if pref_match else None
    mandatory_text = text[:pref_match.start()].strip() if pref_match else text

    is_restore = bool(
        (proposal and proposal[0].operation == 'restore')
        or re.search(
            r'\b(?:balik|kembali|ulang(?:i)?)\s+(?:ke\s+)?(?:pilihan|hasil|pencarian)\s+(?:sebelumnya|tadi|awal)\b'
            r'|\bpakai\s+(?:yang\s+)?(?:sebelumnya|tadi)\s+saja\b',
            text,
        )
    )
    if is_restore and (last_ok_plan.condition or (current.get('prev_successful_plan') or {}).get('condition')):
        prev_ok_raw = current.get('prev_successful_plan')
        if prev_ok_raw and last_ok_plan.model_dump() == previous.model_dump():
            plan = QueryPlan.model_validate(prev_ok_raw)
        else:
            plan = last_ok_plan.model_copy(deep=True)
        plan.operation = 'restore'
        result = await search_plan(runner, plan, snap)
        restored_all = [h for h in result['items'] if h.get('uri') in snap['rows'] and h['id'] == h['uri'].rsplit('/', 1)[-1] and h['id'] not in plan.excluded_ids]
        restored_total = len(restored_all)
        restored_shown = restored_all[:plan.limit]
        current.update(
            plan=plan.model_dump(),
            last_successful_plan=plan.model_dump(),
            active_filters=filters(plan.condition),
            last_intent='SEARCH_FILTER',
            last_hospital_ids=[h['id'] for h in restored_shown],
            last_result_ids=[h['id'] for h in restored_shown],
            last_successful_result_ids=[h['id'] for h in restored_all[:20]],
            compared_hospital_ids=[],
            pending=None,
        )
        labels = [c.value for c in leaves(plan.condition) if c.op == 'atom' and c.field in ('service', 'facility', 'region')]
        msg = f'Kembali ke pencarian sebelumnya. Ditemukan {restored_total} rumah sakit sesuai kriteria. Menampilkan {len(restored_shown)}.'
        if labels:
            msg += ' Kriteria: ' + ', '.join(dict.fromkeys(labels)) + '.'
        return reply(msg, current, 'hospital_list', restored_shown, total=restored_total, active_filters=filters(plan.condition))

    is_expand = bool(re.search(r'\bjuga\s+boleh\b|\batau\s+kelas\b|\bboleh\s+juga\b', text))
    operation = (
        'remove' if re.match(r'^(hapus|hilangkan|tanpa filter|gausah)', text)
        else 'expand' if is_expand
        else 'replace' if re.search(r'\b(ganti|ubah|maksud saya|bukan medan)\b', text)
        else 'add' if re.match(r'^(yang|kelas|tambah|kalau|dan|urutkan|tampilkan|\d|tiga|dua|lima|ada yang)', text)
        else 'new'
    )
    if (nearest and len(text.split()) < 8) or (limit_match and len(text.split()) < 6):
        operation = 'add'

    # Deteksi sub-wilayah kecamatan di Medan (mis. Medan Johor) yang belum ada di vocab sebagai entitas kota
    subregion_m = re.search(
        r'\b(medan\s+(?:johor|helvetia|marelan|sunggal|denai|area|tembung|amplas|baru|barat|timur|kota|labuhan|belawan|deli|maimun|perjuangan|petisah|polonia|selayang|tuntungan))\b',
        text,
    )
    detected_subregion = subregion_m.group(1).title() if subregion_m else None
    if detected_subregion and len(text.split()) <= 6 and re.search(r'\b(patokan|acuan|dari|sekitar)\b', text):
        operation = 'add'

    wants_complete_facilities = bool(re.search(r'\bfasilitas(?:nya)?\s+(?:yang\s+)?(?:lengkap|banyak)\b|\b(?:paling|lebih)\s+lengkap\b', text))
    wants_bpjs_pref = bool(pref_text and re.search(r'\bbpjs\b', pref_text))
    wants_bpjs_mand = bool(re.search(r'\b(?:menerima|terima|pakai)\s+bpjs\b|\bbpjs\b', mandatory_text))

    def clean_search(raw):
        # Strip request framing, not arbitrary hospital-name tokens.
        raw = re.sub(r'^(?:mohon|tolong)(?:\s+bantuannya)?\s+', '', raw)
        raw = re.sub(r'^saya(?:\s+(?:sedang|orang tua|yang|perlu|ingin|butuh))*\s+(?:mencari|cari)(?:\s+informasi)?\b', 'cari', raw)
        raw = re.sub(r'^kalau ada\s+(?=rs\b|rumah sakit\b)', '', raw)
        raw = re.sub(r'\btunjukkan\s+(?=yang\b)', '', raw)
        raw = re.sub(r'^(?:(?:mohon|tolong)\s+)?(?:daftar\s+|butuh\s+(?:tempat\s+)?(?:periksa\s+)?|mohon\s+)', '', raw)
        raw = re.sub(r'\b(?:buat periksa|berupa rs|wilayah(?=\s)|periksa(?=\s))\b', ' ', raw)
        raw = re.sub(r'\b(?:jangan\s+(?:rs\s+|rumah\s+sakit\s+)?(?:yang\s+)?(?:terlalu\s+)?jauh(?:\s+kali)?(?:\s+dari)?)\b', ' ', raw)
        raw = re.sub(r'\b(?:sebagai\s+patokan|patokan|acuan|menerima\s+bpjs|terima\s+bpjs|bpjs|fasilitas(?:nya)?\s+(?:yang\s+)?(?:lengkap|banyak)|lebih\s+lengkap|ternyata|juga\s+boleh|boleh\s+juga|yang\s+penting)\b', ' ', raw)
        if detected_subregion:
            raw = re.sub(r'\b' + re.escape(detected_subregion.lower()) + r'\b', ' ', raw)
        raw = re.sub(r'\b(?:dong(?:\s+ya)?|ya)[?.! ]*$', '', raw)
        t = re.sub(r'\b(?:carikan|tolong|dong|dong ya|ga|gak|bisa|saja|berapa|eh|ganti|ubah|ke|tambah|tambahkan|juga|hapus|hilangkan|tampilkan|urutkan|paling|terdekat|dekat|dari lokasi saya|lokasi saya|nomor teleponnya|terus kasih)\b', ' ', raw)
        t = re.sub(r'\b(?:satu|dua|tiga|empat|lima|sepuluh|\d{1,2})\s*(?=rs|rumah sakit|hasil|$)', '', t.strip())
        t = re.sub(r'\b(?:bandingkan fasilitasnya|bandingkan|kasih kontaknya|hasil)\b', ' ', t)
        t = re.sub(r'\b(?:aku|saya|mau|ingin|butuh|buat|cari|cariin|rekomendasikan|untuk|pemeriksaan|fasilitas(?:nya)?|banyak|lengkap|apa|jadi|maksud|sekitar|bawa|bapak|ibu|ayah|suami|istri|anak\s+saya|ada|lagi|nih|sih|deh|kok|kali|terlalu|bisa|kalau|boleh|aja|saja|dari|tapi|alamat(?:nya)?|nomor(?:\s+(?:satu|dua|tiga|empat|lima|\d{1,2}))?|telepon(?:nya)?)\b', ' ', t)
        t = re.sub(r'\s+', ' ', t).strip(' .,?!')
        if limit_match:
            t = re.sub(r'\b(?:satu|dua|tiga|empat|lima|sepuluh|\d{1,2})\b', '', t).strip()
        return t

    search_text = clean_search(mandatory_text)
    if excluded_references:
        operation, search_text = 'add', ''
    elif current.get('pending') == 'location' and not nearest and len(text.split()) <= 5:
        operation = 'add'
        plan.sorting = 'relevance'

    if operation == 'replace' and previous.sorting == 'distance' and (current.get('pending') == 'location' or not (lat is not None and lon is not None)):
        plan.sorting = 'relevance'
    if alternative:
        source_id = (selected or ids or result_ids or [None])[0]
        if not source_id: return reply('Pilih rumah sakit sebagai acuan alternatif.', current, 'clarification')
        if plan.condition and plan.condition.op == 'text': plan.condition = None
        result = await search_plan(runner, plan, snap)
        allowed = {h['id'] for h in result['items']}
        alternatives = await runner.run('alternatives', source_id, limit=5, allowed_ids=allowed)
        candidates = alternatives.get('alternatives', [])
        hospitals = [h for h in candidates if h.get('id') in allowed and h.get('id') != source_id][:plan.limit]
        current.update(last_intent='ALTERNATIVES', last_hospital_ids=[h['id'] for h in hospitals])
        return reply(f'Ditemukan {len(hospitals)} alternatif yang sesuai filter aktif.', current, 'alternatives', hospitals)
    if operation == 'new':
        plan = QueryPlan()
    plan.operation = operation
    if excluded_references:
        plan.excluded_ids = list(dict.fromkeys(plan.excluded_ids + excluded_references))
    if detected_subregion:
        plan.location_reference = detected_subregion
        plan.sorting = 'relevance' if lat is None else plan.sorting
    if wants_complete_facilities:
        plan.sorting = 'facilities'
    if wants_bpjs_mand and not wants_bpjs_pref:
        plan.mandatory_bpjs = True
    plan.intent = 'COMPARE' if compare else 'SEARCH_NEARBY' if nearest else 'SEARCH_FILTER'
    if limit: plan.limit = limit
    if nearest: plan.sorting = 'distance'
    if re.search(r'urut.*nama|abjad', text): plan.sorting = 'name'; search_text = ''
    node = None
    if not proposal and search_text not in ('', 'rs', 'rumah sakit', 'yang', 'yang saja', 'yang dekat', 'cari rs', 'cari rumah sakit', 'cari'):
        node = parse_condition(search_text, snap)
    if detected_subregion:
        # Map sub-wilayah Medan ke Kota Medan sebagai kota induk yang didukung dataset
        if not any(c.field == 'region' for c in leaves(plan.condition) + leaves(node)):
            node = combine(node, Condition(op='atom', field='region', value='Kota Medan'))
    if operation == 'remove':
        values = {(c.field, c.value) for c in leaves(node)}
        plan.condition = prune(plan.condition, lambda c: (c.field, c.value) in values)
    elif operation == 'expand':
        # Perluas kelas ("kalau kelas A juga boleh") sebagai preferensi/OR, bukan AND kontradiktif
        new_classes = [c.value for c in leaves(node) if c.op == 'atom' and c.field == 'class']
        non_class_node = prune(node, lambda c: c.op == 'atom' and c.field == 'class')
        if non_class_node:
            plan.condition = combine(plan.condition, non_class_node)
        if new_classes:
            existing_classes = [c.value for c in leaves(plan.condition) if c.op == 'atom' and c.field == 'class']
            if existing_classes:
                class_or = None
                for cl in dict.fromkeys(existing_classes + new_classes):
                    class_or = combine(class_or, Condition(op='atom', field='class', value=cl), 'or')
                plan.condition = combine(prune(plan.condition, lambda c: c.op == 'atom' and c.field == 'class'), class_or)
            else:
                plan.preferences = list(dict.fromkeys(plan.preferences + new_classes))
    elif operation == 'replace':
        fields = {c.field for c in leaves(node)}
        plan.condition = combine(prune(plan.condition, lambda c: c.field in fields), node)
    else:
        plan.condition = combine(plan.condition, node)

    # Store parsed preferences in plan for downstream ranking & oracle checks
    pref_labels: list[str] = list(plan.preferences) if operation in ('add', 'expand', 'replace') else []
    pref_node = None
    if pref_text:
        pref_search = clean_search(pref_text)
        if pref_search:
            try:
                pref_node = parse_condition(pref_search, snap)
                if pref_node:
                    pref_labels.extend([c.value for c in leaves(pref_node) if c.op == 'atom'])
            except Exception:
                pref_node = None
    if wants_bpjs_pref:
        pref_labels.append('BPJS')
    if wants_complete_facilities:
        pref_labels.append('Kelengkapan fasilitas')
    plan.preferences = list(dict.fromkeys(pref_labels))

    if proposal:
        plan, pref_node = proposal
        if detected_subregion and not plan.location_reference:
            plan.location_reference = detected_subregion
        if wants_complete_facilities:
            plan.sorting = 'facilities'
            if 'Kelengkapan fasilitas' not in plan.preferences:
                plan.preferences.append('Kelengkapan fasilitas')
        if wants_bpjs_pref and 'BPJS' not in plan.preferences:
            plan.preferences.append('BPJS')
        pref_labels = plan.preferences
    plan = QueryPlan.model_validate(plan.model_dump())
    current.update(plan=plan.model_dump(), active_filters=filters(plan.condition), last_intent='SEARCH_NEARBY' if plan.sorting == 'distance' else 'SEARCH_FILTER')
    if plan.sorting == 'distance' and not (lat is not None and lon is not None and math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        # Jika ada filter wilayah/kriteria aktif, tetap tampilkan hasil dengan catatan jujur daripada membuang konteks
        if not plan.condition:
            current['pending'] = 'location'
            return reply('Aktifkan lokasi dengan tombol Lokasi, atau ketik wilayah secara manual. Jarak memerlukan posisi Anda.', current, 'location_request')
        plan.sorting = 'relevance'
    if not plan.condition and not nearest and not limit and operation == 'new':
        return reply('Sebutkan nama rumah sakit, wilayah, layanan, atau fasilitas yang dicari.', current, 'clarification')
    if plan.condition and all(c.op == 'text' for c in leaves(plan.condition)) and not re.search(r'\b(rs|rumah sakit|cari|layanan|dokter)\b', text):
        cleaned = clean_hospital_query(search_text)
        if not any(hs.name_score(cleaned, row) >= 700 for row in snap['rows'].values()):
            return reply('NARA berfokus pada pencarian rumah sakit dan layanan kesehatan di Sumatera Utara.', {**current, 'last_intent':'OUT_OF_SCOPE'})
    result = await search_plan(runner, plan, snap)
    hospitals = result['items']
    # Identity verification against source snapshot, after the shared SPARQL mandatory filter execution.
    hospitals = [h for h in hospitals if h.get('uri') in snap['rows'] and h['id'] == h['uri'].rsplit('/',1)[-1] and h['id'] not in plan.excluded_ids]
    if plan.mandatory_bpjs:
        hospitals = [h for h in hospitals if h.get('bpjs') is True]
    note = ''
    if plan.sorting == 'distance':
        valid = []
        for h in hospitals:
            if h.get('lat') is not None and h.get('lon') is not None and h.get('sumber_koordinat') in ('osm', 'jalan', 'nama'):
                h = dict(h); h['distance_km'] = haversine_distance(lat, lon, h['lat'], h['lon']); valid.append(h)
        hospitals = sorted(valid, key=lambda h: h['distance_km'])
        note = ' Jarak garis lurus, hanya di antara rumah sakit dengan koordinat memadai; bukan jarak perjalanan.'
    elif plan.sorting == 'name':
        hospitals.sort(key=lambda h: h['nama'].casefold())

    if plan.location_reference and lat is None:
        note += f' Pencarian difokuskan di Kota Medan; pengurutan jarak persis dari {plan.location_reference} belum didukung tanpa lokasi GPS perangkat.'

    # --- Preference-based composite re-ranking (class, BPJS, facility completeness) ---
    pref_classes = [p for p in plan.preferences if p in ('A', 'B', 'C', 'D')]
    if (pref_node or plan.preferences or plan.sorting == 'facilities') and hospitals:
        pref_atom_ids: set[str] = set()
        if pref_node:
            pref_result = await search_plan(runner, QueryPlan(condition=pref_node), snap)
            pref_atom_ids = {h['id'] for h in pref_result['items'] if h.get('uri') in snap['rows']}

        def _rank_key(h):
            score = 0.0
            if h['id'] in pref_atom_ids:
                score += 20.0
            if pref_classes and h.get('kelas') in pref_classes:
                # Earlier preferred class gets tiny tie-break, both rank above non-preferred
                score += 15.0 - pref_classes.index(h.get('kelas')) * 0.5
            if 'BPJS' in plan.preferences and h.get('bpjs') is True:
                score += 12.0
            if plan.sorting == 'facilities' or 'Kelengkapan fasilitas' in plan.preferences:
                row = snap['rows'].get(h.get('uri'), {})
                fac_count = len(row.get('diagnostics') or ()) + len(row.get('criticals') or ()) + len(row.get('services') or ())
                score += min(10.0, fac_count * 0.25)
            return -score

        hospitals = sorted(hospitals, key=_rank_key)
        if plan.preferences:
            note += f' Diutamakan: {", ".join(plan.preferences)}.'

    total = len(hospitals)
    shown_hospitals = hospitals[:plan.limit]
    if total > 0:
        current.update(
            prev_successful_plan=last_ok_plan.model_dump() if last_ok_plan.condition else None,
            last_successful_plan=plan.model_dump(),
            last_successful_result_ids=[h['id'] for h in hospitals[:20]],
            last_hospital_ids=[h['id'] for h in shown_hospitals],
            last_result_ids=[h['id'] for h in shown_hospitals],
            compared_hospital_ids=[],
            selected_hospital_id=shown_hospitals[0]['id'] if len(shown_hospitals) == 1 else None,
            selected_hospital_name=shown_hospitals[0]['nama'] if len(shown_hospitals) == 1 else None,
            pending=None,
        )
    else:
        # Zero results: preserve last_successful_plan & active_filters so failed attempt does not pollute next turn!
        safe_plan = last_ok_plan.model_dump() if last_ok_plan.condition else plan.model_dump()
        current.update(
            plan=safe_plan,
            active_filters=filters(last_ok_plan.condition) if last_ok_plan.condition else [],
            last_hospital_ids=[],
            pending=None,
        )
    hospitals = shown_hospitals
    if compare and len(hospitals) >= 2:
        data = await runner.run('compare', [h['id'] for h in hospitals[:3]])
        current['last_intent'] = 'COMPARE'
        return reply(f'Perbandingan {min(3, len(hospitals))} rumah sakit sesuai kriteria.'+note, current, 'comparison', hospitals, comparison=data)
    name_query = plan.condition and any(c.op == 'text' for c in leaves(plan.condition)) and not any(c.field in ('service','facility','class','hours','owner') for c in leaves(plan.condition)) and not re.search(r'\b(selain|bukan|jalan|johor)\b', text)
    if hospitals and name_query and len(hospitals) == 1:
        current['last_intent'] = 'DETAIL'
    if not hospitals and name_query: current['last_intent'] = 'NOT_FOUND'
    message = f'Ditemukan {total} rumah sakit sesuai kriteria. Menampilkan {len(hospitals)}.' if total else 'Rumah sakit tidak ditemukan untuk seluruh kriteria tersebut. Pilih filter yang ingin dihapus atau diubah.'
    labels = [c.value for c in leaves(plan.condition) if c.op=='atom' and c.field in ('service','facility','region')]
    if labels: message += ' Kriteria: '+', '.join(dict.fromkeys(labels))+'.'
    if re.search(r'\bjalan\b', text): message += ' Lokasi berdasarkan alamat yang tercatat; jarak memerlukan posisi Anda.'
    if hospitals and name_query:
        message = '\n'.join(h['nama'] for h in hospitals)
        if len(hospitals) > 1:
            current['last_intent'] = 'DISAMBIGUASI'
            message = 'Pilih rumah sakit yang dimaksud:\n' + message
    return reply(message+note, current, 'hospital_list' if total else 'empty', hospitals, total=total,
                 active_filters=filters(plan.condition))


async def process(user_text, lat=None, lon=None, history=None, state=None, location_status=None, seed=None):
    """Local guards/parser first; optional bounded assistance, unchanged fallback response."""
    from app.config import settings
    from app.services.chatbot import llm, llm_provider
    started = time.monotonic()
    metrics = llm_provider.METRICS
    metrics['requests'] += 1
    attempted = False
    local = await _process_local(user_text, lat, lon, history, state, location_status, seed)
    result = local
    try:
        if llm.should_route(user_text, local, state, history):
            attempted = True
            metrics['routed'] += 1
            snap = await hs.snapshot()
            proposal = await asyncio.wait_for(llm.understand(user_text, state, local, snap, history),
                                              max(.2, min(10., settings.nara_llm_timeout)) + .5)
            if proposal is None:
                metrics['plan_clarification'] += 1
                metrics['fallback'] += 1
            else:
                previous = QueryPlan.model_validate((state or {}).get('plan', {}))
                current = {'plan': previous.model_dump(),
                           'last_successful_plan': (state or {}).get('last_successful_plan', previous.model_dump()),
                           'last_hospital_ids': (state or {}).get('last_hospital_ids', []),
                           'last_result_ids': (state or {}).get('last_result_ids', []),
                           'last_successful_result_ids': (state or {}).get('last_successful_result_ids', (state or {}).get('last_result_ids', [])),
                           'compared_hospital_ids': (state or {}).get('compared_hospital_ids', []),
                           'selected_hospital_id': (state or {}).get('selected_hospital_id'),
                           'selected_hospital_name': (state or {}).get('selected_hospital_name'),
                           'active_filters': filters(previous.condition)}
                candidate = await asyncio.wait_for(_execute(normalize_message(user_text), current, previous,
                                                            ToolRunner(), lat, lon, proposal), 25)
                if candidate['kind'] in ('error', 'clarification'):
                    metrics['execution_rejected'] += 1
                    metrics['fallback'] += 1
                else:
                    metrics['accepted'] += 1
                    result = candidate
        if (
            settings.nara_llm_enabled
            and settings.nara_llm_response_enabled
            and not result.get('is_emergency')
            and result.get('state', {}).get('last_intent') not in ('GREETING', 'GRATITUDE', 'FAREWELL', 'FAQ', 'OUT_OF_SCOPE')
            and result['kind'] in ('hospital_list', 'comparison', 'detail', 'contact', 'hours', 'alternatives', 'empty', 'clarification')
            and not llm.private_or_hostile(user_text)
        ):
            try:
                result = await asyncio.wait_for(
                    llm.present(result, user_text=user_text),
                    max(.2, min(10., settings.nara_llm_timeout)) + .5,
                )
                metrics['generation_accepted'] += 1
            except Exception:
                metrics['generation_fallback'] += 1
        return result
    except llm.PlanRejected:
        metrics['plan_rejected'] += 1
        metrics['fallback'] += 1
        return local
    except Exception:
        metrics['fallback'] += 1
        return local
    finally:
        if not attempted:
            metrics['local_only'] += 1
        metrics['total_ms'] += (time.monotonic()-started)*1000
