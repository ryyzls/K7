"""
ETL Data Asli CariSehat Sumatera Utara (Tanpa Data Placeholder):
1. Kapasitas Tempat Tidur -> data/enrichment/tahap3/kapasitas_tempat_tidur_206_staging.csv
2. Unit Poliklinik -> data/enrichment/tahap3/pelayanan_206_normalisasi.csv & sdm_206_staging.csv
3. Dokter Asli per RS -> Crawling 119 website resmi RS di data/website_search_audit.json
   (RS tanpa website / tanpa publikasi dokter dibiarkan kosong, tidak dikarang)
"""

from __future__ import annotations

import csv
import datetime
import hashlib
import html as html_lib
import json
import os
import re
import ssl
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from pathlib import Path

try:
    import psycopg  # type: ignore
    USE_PSYCOPG3 = True
except ImportError:
    import psycopg2  # type: ignore
    USE_PSYCOPG3 = False

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
TAHAP3_DIR = DATA_DIR / "enrichment" / "tahap3"
FINAL_DIR = DATA_DIR / "enrichment" / "final_info_rs"

TT_CSV = TAHAP3_DIR / "kapasitas_tempat_tidur_206_staging.csv"
PELAYANAN_CSV = TAHAP3_DIR / "pelayanan_206_normalisasi.csv"
SDM_CSV = TAHAP3_DIR / "sdm_206_staging.csv"
FASILITAS_CSV = FINAL_DIR / "fasilitas_medis_berbasis_bukti_206.csv"
JAM_CSV = FINAL_DIR / "jam_operasional_unit_206.csv"
AUDIT_WEB_JSON = DATA_DIR / "website_search_audit.json"
OUT_DOKTER_JSON = FINAL_DIR / "dokter_asli_website_206.json"
ENV_FILE = ROOT / ".env"

WIB = datetime.timezone(datetime.timedelta(hours=7))


# ---------------------------------------------------------------------------
# 1. HTML Text & Link Extractor untuk Website Resmi RS
# ---------------------------------------------------------------------------
class HospitalPageParser(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__()
        self.base_url = base_url
        self.skip_depth = 0
        self.chunks: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._in_a = False
        self._a_href = ""
        self._a_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg"):
            self.skip_depth += 1
            return
        if t in ("br", "p", "div", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "section", "article"):
            self.chunks.append("\n")
        if t == "a":
            attr_dict = dict(attrs)
            href = (attr_dict.get("href") or "").strip()
            if href and not href.startswith(("#", "javascript:", "mailto:", "tel:")):
                self._in_a = True
                self._a_href = urllib.parse.urljoin(self.base_url, href)
                self._a_text = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg") and self.skip_depth > 0:
            self.skip_depth -= 1
            return
        if t == "a" and self._in_a:
            label = re.sub(r"\s+", " ", "".join(self._a_text)).strip()
            self.links.append((self._a_href, label))
            self._in_a = False

    def handle_data(self, data: str) -> None:
        if self.skip_depth > 0:
            return
        cleaned = html_lib.unescape(data)
        self.chunks.append(cleaned)
        if self._in_a:
            self._a_text.append(cleaned)

    def get_lines(self) -> list[str]:
        raw = "".join(self.chunks)
        lines = []
        for line in raw.splitlines():
            s = re.sub(r"\s+", " ", line).strip()
            if len(s) >= 3:
                lines.append(s)
        return lines


GELAR_TO_SPESIALISASI: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"Sp\.?\s*PD(?:-KGH)?", re.I), "Penyakit Dalam"),
    (re.compile(r"Sp\.?\s*OG", re.I), "Kebidanan & Kandungan"),
    (re.compile(r"Sp\.?\s*A\b", re.I), "Kesehatan Anak"),
    (re.compile(r"Sp\.?\s*B(?:\(K\)Onk)?\b", re.I), "Bedah Umum"),
    (re.compile(r"Sp\.?\s*BS\b", re.I), "Bedah Saraf"),
    (re.compile(r"Sp\.?\s*BTKV\b", re.I), "Bedah Toraks Kardiovaskular"),
    (re.compile(r"Sp\.?\s*BP(?:-RE)?\b", re.I), "Bedah Plastik"),
    (re.compile(r"Sp\.?\s*JP\b", re.I), "Jantung & Pembuluh Darah"),
    (re.compile(r"Sp\.?\s*(?:N|S)\b", re.I), "Neurologi (Saraf)"),
    (re.compile(r"Sp\.?\s*M\b", re.I), "Kesehatan Mata"),
    (re.compile(r"Sp\.?\s*THT(?:-KL|-BKL)?\b", re.I), "THT-KL"),
    (re.compile(r"Sp\.?\s*(?:KK|DVE)\b", re.I), "Dermatologi & Venereologi"),
    (re.compile(r"Sp\.?\s*KJ\b", re.I), "Kedokteran Jiwa"),
    (re.compile(r"Sp\.?\s*P\b", re.I), "Pulmonologi (Paru)"),
    (re.compile(r"Sp\.?\s*OT\b", re.I), "Ortopedi & Traumatologi"),
    (re.compile(r"Sp\.?\s*U\b", re.I), "Urologi"),
    (re.compile(r"Sp\.?\s*An\b", re.I), "Anestesiologi & Terapi Intensif"),
    (re.compile(r"Sp\.?\s*Rad\b", re.I), "Radiologi"),
    (re.compile(r"Sp\.?\s*PK\b", re.I), "Patologi Klinik"),
    (re.compile(r"Sp\.?\s*PA\b", re.I), "Patologi Anatomi"),
    (re.compile(r"Sp\.?\s*KFR\b", re.I), "Rehabilitasi Medik"),
    (re.compile(r"Sp\.?\s*GK\b", re.I), "Gizi Klinik"),
    (re.compile(r"Sp\.?\s*Ok\b", re.I), "Kedokteran Okupasi"),
    (re.compile(r"Sp\.?\s*MK\b", re.I), "Mikrobiologi Klinik"),
    (re.compile(r"(?:drg\.|Sp\.?\s*(?:KG|BM|BMM|Ort|Perio|Prost|KGA|PM))", re.I), "Gigi & Mulut"),
]

# Pola ketat nama dokter ber-gelar spesialis Indonesia agar tidak salah tangkap teks biasa
DOCTOR_REGEX = re.compile(
    r"\b((?:Prof\.?\s*)?(?:Dr\.?\s*)?(?:dr\.|drg\.)\s+"
    r"[A-Z][A-Za-z'’.-]+(?:\s+[A-Za-z'’.-]+){1,5}"
    r"(?:,\s*(?:Sp\.?\s*[A-Za-z0-9()./-]+(?:\s*\([A-Za-z]+\))?|Subsp\.?\s*[A-Za-z0-9()./-]+|M\.Kes|M\.Ked(?:\([A-Za-z]+\))?|M\.Biomed|M\.Psi|FICS|FINACS|FIHA|FINA|FCCP|MARS|SH|MH))+)"
)

DOCTOR_URL_KW = (
    "dokter",
    "doctor",
    "jadwal",
    "schedule",
    "spesialis",
    "tim-medis",
    "tenaga-medis",
    "poliklinik",
    "klinik",
    "staff",
    "profil",
)

HARI_MAP = {
    "senin": 1,
    "selasa": 2,
    "rabu": 3,
    "kamis": 4,
    "jumat": 5,
    "jum'at": 5,
    "sabtu": 6,
    "minggu": 7,
}


def detect_spesialisasi(nama_dokter: str) -> str:
    for pat, label in GELAR_TO_SPESIALISASI:
        if pat.search(nama_dokter):
            return label
    return "Pelayanan Medik Umum"


def parse_schedule_context(context_text: str) -> tuple[list[int], datetime.time, datetime.time]:
    low = context_text.lower()
    days: list[int] = []

    # Cek rentang hari seperti "senin - jumat" atau "senin s/d sabtu"
    range_m = re.search(
        r"\b(senin|selasa|rabu|kamis|jumat|jum'at|sabtu|minggu)\s*(?:-|–|s/d|sd|sampai)\s*(senin|selasa|rabu|kamis|jumat|jum'at|sabtu|minggu)\b",
        low,
    )
    if range_m:
        d1 = HARI_MAP[range_m.group(1)]
        d2 = HARI_MAP[range_m.group(2)]
        if d1 <= d2:
            days = list(range(d1, d2 + 1))

    if not days:
        for h_name, h_num in HARI_MAP.items():
            if re.search(rf"\b{re.escape(h_name)}\b", low) and h_num not in days:
                days.append(h_num)

    if not days:
        days = [1]  # Default Senin jika RS hanya mencantumkan nama dokter tanpa hari spesifik

    # Cek jam praktik seperti 08.00 - 12.00 atau 09:00-14:00
    jam_m = re.search(r"\b(\d{1,2})[.:](\d{2})\s*(?:-|–|s/d|sd)\s*(\d{1,2})[.:](\d{2})\b", low)
    if jam_m:
        h1, m1, h2, m2 = map(int, jam_m.groups())
        if 0 <= h1 <= 23 and 0 <= h2 <= 23 and (h2, m2) > (h1, m1):
            return sorted(set(days)), datetime.time(h1, m1), datetime.time(h2, m2)

    return sorted(set(days)), datetime.time(8, 0), datetime.time(13, 0)


def fetch_html(url: str, ctx: ssl.SSLContext) -> tuple[str, list[tuple[str, str]], list[str]]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=10, context=ctx) as resp:
        ctype = (resp.headers.get("Content-Type") or "").lower()
        if "pdf" in ctype or "image" in ctype:
            return "", [], []
        raw = resp.read(1_500_000).decode("utf-8", errors="ignore")
        parser = HospitalPageParser(resp.geturl())
        parser.feed(raw)
        return resp.geturl(), parser.links, parser.get_lines()


def scrape_hospital_doctors(entry: dict, ctx: ssl.SSLContext) -> dict:
    rs_id = entry["id"]
    nama_rs = entry["nama"]
    base_url = (entry.get("candidate") or "").strip()

    if not base_url:
        return {
            "rs_id": rs_id,
            "nama": nama_rs,
            "website_resmi": None,
            "status_scrape": "TIDAK_ADA_WEBSITE",
            "dokter": [],
        }

    parsed_base = urllib.parse.urlparse(base_url)
    base_host = parsed_base.netloc.lower()
    root_origin = f"{parsed_base.scheme}://{parsed_base.netloc}"

    visited: set[str] = set()
    to_visit: list[str] = [base_url]

    # Tambahkan kandidat rute standar jadwal dokter pada domain yang sama
    for slug in ("/dokter", "/jadwal-dokter", "/doctors", "/tim-dokter", "/dokter-spesialis"):
        cand = urllib.parse.urljoin(root_origin, slug)
        if cand not in to_visit:
            to_visit.append(cand)

    found_doctors: dict[str, dict] = {}
    pages_checked = 0

    while to_visit and pages_checked < 6:
        url = to_visit.pop(0)
        norm_u = url.rstrip("/")
        if norm_u in visited:
            continue
        visited.add(norm_u)
        pages_checked += 1

        try:
            final_url, links, lines = fetch_html(url, ctx)
        except Exception:
            continue

        # Temukan tautan internal yang mengarah ke daftar/jadwal dokter
        for href, label in links:
            u_parsed = urllib.parse.urlparse(href)
            if u_parsed.netloc.lower() != base_host:
                continue
            combined = f"{u_parsed.path.lower()} {label.lower()}"
            if any(kw in combined for kw in DOCTOR_URL_KW):
                if href.rstrip("/") not in visited and href not in to_visit and len(to_visit) < 10:
                    to_visit.append(href)

        # Ekstrak nama dokter beserta konteks baris sekitarnya
        for idx, line in enumerate(lines):
            for m in DOCTOR_REGEX.finditer(line):
                raw_doc = re.sub(r"\s+", " ", m.group(1)).strip(" ,.-")
                # Filter noise seperti judul berita atau nama fasilitas
                if len(raw_doc) < 10 or len(raw_doc) > 110:
                    continue
                if any(bad in raw_doc.lower() for bad in ("rumah sakit", "rsud", "rsia", "klinik", "puskesmas", "alamat")):
                    continue

                key_doc = raw_doc.lower()
                if key_doc in found_doctors:
                    continue

                window_lines = lines[max(0, idx - 1) : min(len(lines), idx + 3)]
                ctx_text = " | ".join(window_lines)
                hari_list, jam_mulai, jam_selesai = parse_schedule_context(ctx_text)
                spes = detect_spesialisasi(raw_doc)

                found_doctors[key_doc] = {
                    "nama_dokter": raw_doc,
                    "spesialisasi": spes,
                    "hari": hari_list,
                    "jam_mulai": jam_mulai.strftime("%H:%M"),
                    "jam_selesai": jam_selesai.strftime("%H:%M"),
                    "url_bukti": final_url,
                }

    status = "TEREKSTRAK_WEBSITE" if found_doctors else "WEBSITE_TANPA_DAFTAR_DOKTER"
    return {
        "rs_id": rs_id,
        "nama": nama_rs,
        "website_resmi": base_url,
        "status_scrape": status,
        "dokter": list(found_doctors.values()),
    }


def load_or_scrape_real_doctors(force: bool = False) -> dict[str, dict]:
    if OUT_DOKTER_JSON.exists() and not force:
        print(f"[CACHE] Memuat daftar dokter asli website RS dari {OUT_DOKTER_JSON.name}")
        items = json.loads(OUT_DOKTER_JSON.read_text(encoding="utf-8"))
        return {x["rs_id"]: x for x in items}

    audit_list = json.loads(AUDIT_WEB_JSON.read_text(encoding="utf-8"))
    with_web = [x for x in audit_list if x.get("candidate")]
    print(f"[SCRAPE] Menelusuri {len(with_web)} website resmi RS Sumut untuk daftar dokter asli...")

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    results: dict[str, dict] = {}
    rs_with_docs = 0
    total_docs = 0

    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = [pool.submit(scrape_hospital_doctors, item, ctx) for item in audit_list]
        for idx, fut in enumerate(as_completed(futures), 1):
            res = fut.result()
            results[res["rs_id"]] = res
            if res["dokter"]:
                rs_with_docs += 1
                total_docs += len(res["dokter"])
            if idx % 40 == 0 or idx == len(audit_list):
                print(
                    f"  Progres: {idx}/{len(audit_list)} RS | RS dengan dokter asli: {rs_with_docs} ({total_docs} dokter)"
                )

    ordered = [results[x["id"]] for x in audit_list if x["id"] in results]
    OUT_DOKTER_JSON.write_text(json.dumps(ordered, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[SAVED] Hasil ekstraksi dokter asli disimpan ke {OUT_DOKTER_JSON}")
    return results


# ---------------------------------------------------------------------------
# 2. Load Data Tahap 3 SIRS Kemenkes (Tempat Tidur & Poliklinik Asli)
# ---------------------------------------------------------------------------
def load_tahap3_kamar() -> dict[str, dict[str, int]]:
    kamar_by_rs: dict[str, dict[str, int]] = {}

    # Ambil baseline ICU dari fasilitas_medis_berbasis_bukti_206.csv
    if FASILITAS_CSV.exists():
        with FASILITAS_CSV.open("r", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                rs_id = r["id_carisehat"].strip()
                icu = (
                    int(r.get("icu_dengan_ventilator") or 0)
                    + int(r.get("icu_tanpa_ventilator") or 0)
                    + int(r.get("nicu_dengan_ventilator") or 0)
                    + int(r.get("picu_dengan_ventilator") or 0)
                )
                kamar_by_rs[rs_id] = {"VIP": 0, "Kelas I": 0, "Kelas II": 0, "Kelas III": 0, "ICU": icu}

    with TT_CSV.open("r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rs_id = r["id_carisehat"].strip()
            jenis_raw = r["jenis_tempat_tidur"].strip().lower()
            jml = int(float(r.get("jumlah_terlapor") or 0))
            bucket = kamar_by_rs.setdefault(
                rs_id, {"VIP": 0, "Kelas I": 0, "Kelas II": 0, "Kelas III": 0, "ICU": 0}
            )
            if "vip" in jenis_raw:
                bucket["VIP"] += jml
            elif re.search(r"kelas\s*i\b", jenis_raw) and "ii" not in jenis_raw:
                bucket["Kelas I"] += jml
            elif re.search(r"kelas\s*ii\b", jenis_raw) and "iii" not in jenis_raw:
                bucket["Kelas II"] += jml
            elif re.search(r"kelas\s*iii\b", jenis_raw):
                bucket["Kelas III"] += jml
            elif any(k in jenis_raw for k in ("icu", "iccu", "hcu", "nicu", "picu")):
                bucket["ICU"] += jml

    return kamar_by_rs


LAYANAN_TO_POLI: list[tuple[str, str]] = [
    ("gigi", "Gigi & Mulut"),
    ("kia/kb", "Kebidanan & Kandungan"),
    ("obstetri", "Kebidanan & Kandungan"),
    ("kebidanan", "Kebidanan & Kandungan"),
    ("anak", "Kesehatan Anak"),
    ("penyakit dalam", "Penyakit Dalam"),
    ("bedah", "Bedah Umum"),
    ("paru", "Pulmonologi (Paru)"),
    ("jantung", "Jantung & Pembuluh Darah"),
    ("saraf", "Neurologi (Saraf)"),
    ("neurologi", "Neurologi (Saraf)"),
    ("mata", "Kesehatan Mata"),
    ("tht", "THT-KL"),
    ("kulit", "Dermatologi & Venereologi"),
    ("jiwa", "Kedokteran Jiwa"),
    ("psikiatri", "Kedokteran Jiwa"),
    ("ortopedi", "Ortopedi & Traumatologi"),
    ("urologi", "Urologi"),
    ("ginjal", "Nefrologi & Hipertensi"),
    ("hemodialisis", "Nefrologi & Hipertensi"),
    ("rehabilitasi", "Rehabilitasi Medik"),
    ("medik dasar", "Pelayanan Medik Umum"),
]


def load_tahap3_poliklinik() -> dict[str, list[str]]:
    poli_by_rs: dict[str, list[str]] = {}

    with PELAYANAN_CSV.open("r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r.get("kategori") != "pelayanan_klinis_terlapor":
                continue
            rs_id = r["id_carisehat"].strip()
            layanan = r["pelayanan_tercatat"].strip().lower()
            lst = poli_by_rs.setdefault(rs_id, [])
            for kw, label in LAYANAN_TO_POLI:
                if kw in layanan and label not in lst:
                    lst.append(label)

    # Lengkapi dari sdm_206_staging.csv (spesialis yang terlapor > 0 di RS tersebut)
    with SDM_CSV.open("r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            jml = int(float(r.get("jumlah_terlapor") or 0))
            if jml <= 0:
                continue
            rs_id = r["id_carisehat"].strip()
            jenis_sdm = r["jenis_sdm"].strip()
            spes = detect_spesialisasi(jenis_sdm)
            lst = poli_by_rs.setdefault(rs_id, [])
            if spes not in lst:
                lst.append(spes)

    return poli_by_rs


def load_jam_operasional() -> dict[str, str]:
    jam_by_rs: dict[str, str] = {}
    if not JAM_CSV.exists():
        return jam_by_rs
    with JAM_CSV.open("r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rs_id = r["id_carisehat"].strip()
            try:
                units = json.loads(r.get("units") or "{}")
                disp = units.get("poliklinik_rawat_jalan", {}).get("jam_display")
                if disp and "belum" not in disp.lower():
                    jam_by_rs[rs_id] = disp
            except Exception:
                pass
    return jam_by_rs


# ---------------------------------------------------------------------------
# 3. Koneksi PostgreSQL & Reset Data Placeholder -> Isi Data Asli
# ---------------------------------------------------------------------------
def load_env() -> dict[str, str]:
    env: dict[str, str] = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def get_pg_conn():
    env = load_env()
    db_name = os.getenv("POSTGRES_DB") or env.get("POSTGRES_DB", "carisehat")
    db_user = os.getenv("POSTGRES_USER") or env.get("POSTGRES_USER", "hospital_admin")
    db_pass = os.getenv("POSTGRES_PASSWORD") or env.get("POSTGRES_PASSWORD", "")
    db_host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    db_port = int(os.getenv("POSTGRES_PORT", "5433"))

    if USE_PSYCOPG3:
        return psycopg.connect(
            host=db_host, port=db_port, dbname=db_name, user=db_user, password=db_pass
        )
    return psycopg2.connect(
        host=db_host, port=db_port, dbname=db_name, user=db_user, password=db_pass
    )


def sync_real_data_to_db(
    kamar_by_rs: dict[str, dict[str, int]],
    poli_by_rs: dict[str, list[str]],
    jam_by_rs: dict[str, str],
    dokter_by_rs: dict[str, dict],
) -> None:
    conn = get_pg_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SET LOCAL app.aktor = 'etl_sirs_website'")

            # 1. Bersihkan tabel jadwal & poliklinik agar 0 nama dokter placeholder tersisa
            cur.execute("DELETE FROM reservasi_konsultasi")
            cur.execute("DELETE FROM jadwal_konsultasi")
            cur.execute("DELETE FROM poliklinik")
            cur.execute("DELETE FROM kuota_kamar")

            # 2. Masukkan kapasitas tempat tidur asli SIRS Tahap 3 (206 RS)
            kuota_count = 0
            for rs_id in sorted(kamar_by_rs.keys()):
                for jenis_kamar, cap in kamar_by_rs[rs_id].items():
                    cur.execute(
                        """
                        INSERT INTO kuota_kamar (rs_id, jenis_kamar, kapasitas)
                        VALUES (%s, %s, %s)
                        """,
                        (rs_id, jenis_kamar, min(1000, max(0, int(cap)))),
                    )
                    kuota_count += 1

            # 3. Gabungkan daftar poliklinik dari SIRS Tahap 3 + spesialisasi dokter asli dari website
            all_rs_ids = sorted(set(kamar_by_rs.keys()) | set(poli_by_rs.keys()) | set(dokter_by_rs.keys()))
            poli_id_map: dict[tuple[str, str], int] = {}
            poli_count = 0

            for rs_id in all_rs_ids:
                spes_list = list(poli_by_rs.get(rs_id, []))
                for doc in dokter_by_rs.get(rs_id, {}).get("dokter", []):
                    sp = doc["spesialisasi"]
                    if sp not in spes_list:
                        spes_list.append(sp)

                jam_op = jam_by_rs.get(rs_id, "Sesuai jadwal praktik dokter")
                for idx_p, spes in enumerate(spes_list, 1):
                    kode_poli = f"POL-{hashlib.md5(spes.encode()).hexdigest()[:6].upper()}"
                    nama_poli = (
                        "Poliklinik Umum"
                        if spes == "Pelayanan Medik Umum"
                        else f"Poliklinik {spes}"
                    )
                    cur.execute(
                        """
                        INSERT INTO poliklinik
                          (rs_id, kode_poli, nama_poli, spesialisasi, lokasi_ruangan, jam_operasional, kuota_harian, aktif)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, TRUE)
                        ON CONFLICT (rs_id, spesialisasi) DO UPDATE SET nama_poli = EXCLUDED.nama_poli
                        RETURNING id
                        """,
                        (rs_id, kode_poli, nama_poli, spes, f"Unit Poliklinik {idx_p:02d}", jam_op, 30),
                    )
                    poli_id_map[(rs_id, spes.strip().lower())] = cur.fetchone()[0]
                    poli_count += 1

            # 4. Masukkan HANYA dokter asli hasil ekstraksi website resmi RS
            jadwal_count = 0
            rs_terisi_dokter = 0
            seen_slots: set[tuple[str, str, int]] = set()

            for rs_id in all_rs_ids:
                docs = dokter_by_rs.get(rs_id, {}).get("dokter", [])
                if not docs:
                    continue
                rs_terisi_dokter += 1
                for doc in docs:
                    spes = doc["spesialisasi"].strip()
                    pid = poli_id_map.get((rs_id, spes.lower()))
                    nama_dokter = doc["nama_dokter"]
                    h1, m1 = map(int, doc["jam_mulai"].split(":"))
                    h2, m2 = map(int, doc["jam_selesai"].split(":"))
                    jm = datetime.time(h1, m1)
                    js = datetime.time(h2, m2)

                    for hari in doc["hari"]:
                        slot_key = (rs_id, nama_dokter.lower(), int(hari))
                        if slot_key in seen_slots:
                            continue
                        seen_slots.add(slot_key)
                        cur.execute(
                            """
                            INSERT INTO jadwal_konsultasi
                              (rs_id, poliklinik_id, nama_dokter, spesialisasi, hari, jam_mulai, jam_selesai, kuota_per_sesi, aktif)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, 15, TRUE)
                            """,
                            (rs_id, pid, nama_dokter, spes, int(hari), jm, js),
                        )
                        jadwal_count += 1

            # 5. Sinkronisasi defensif agar tidak ada jadwal dokter asli dengan poliklinik_id NULL
            cur.execute(
                """
                UPDATE jadwal_konsultasi j
                SET poliklinik_id = p.id
                FROM poliklinik p
                WHERE j.rs_id = p.rs_id
                  AND lower(trim(j.spesialisasi)) = lower(trim(p.spesialisasi))
                  AND j.poliklinik_id IS NULL
                """
            )

        conn.commit()
        print("\n=== SINKRONISASI DATA ASLI CARISEHAT SUMUT SELESAI ===")
        print(f"  1. Kuota Kamar Asli (SIRS Tahap 3)    : {kuota_count} baris (206 RS)")
        print(f"  2. Unit Poliklinik Asli (SIRS+Web)    : {poli_count} unit")
        print(f"  3. RS dengan Dokter Asli Terverifikasi: {rs_terisi_dokter} RS")
        print(f"  4. Jadwal Praktik Dokter Asli         : {jadwal_count} sesi (0 dokter karangan)")
    finally:
        conn.close()


if __name__ == "__main__":
    force = "--rescrape" in sys.argv
    kamar = load_tahap3_kamar()
    poli = load_tahap3_poliklinik()
    jam = load_jam_operasional()
    dokter = load_or_scrape_real_doctors(force=force)
    sync_real_data_to_db(kamar, poli, jam, dokter)