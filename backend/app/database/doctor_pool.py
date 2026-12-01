"""Generator deterministik 650+ identitas dokter cadangan realistis Indonesia & Sumatera Utara.

Digunakan oleh `seed_msbd.py` hanya untuk:
1. Mengisi unit poliklinik aktif yang belum memiliki jadwal dokter asli hasil scraping.
2. Meng-upgrade baris dokter dummy lama (LEGACY_DUMMY_DOCTORS) secara in-place & idempoten.
"""
from __future__ import annotations

import hashlib
import random
from datetime import time

# Seluruh nama dokter dummy versi lama di seed_msbd.py (lowercase untuk pencocokan akurat)
LEGACY_DUMMY_DOCTORS: frozenset[str] = frozenset(
    name.strip().lower()
    for name in (
        # 4 sampel awal
        "dr. Andi Pratama, Sp.PD",
        "dr. Maya Sari Lubis, Sp.A",
        "dr. Hendra Gunawan, Sp.JP",
        "dr. Rina Nasution, Sp.OG",
        # Kamus lama berbasis spesialisasi
        "dr. Rahmat Hidayat, Sp.PD",
        "dr. Nurhayati Siregar, Sp.PD",
        "dr. Putri Kartika, Sp.A",
        "dr. Faisal Harahap, Sp.A",
        "dr. Irfan Hakim, Sp.JP",
        "dr. Sari Wulandari, Sp.JP",
        "dr. Dewi Sartika, Sp.OG",
        "dr. Fitriani Lubis, Sp.OG",
        "drg. Nadya Pratiwi",
        "drg. Fajar Ramadhan",
        "drg. Indah Permatasari",
        "dr. Reza Mahendra, Sp.BS",
        "dr. Antonius Sinaga, Sp.BS",
        "dr. Clarissa Wijaya, Sp.BP-RE",
        "dr. Rendy Pratama, Sp.BP-RE",
        "dr. Budi Santoso, Sp.B",
        "dr. Arif Wibowo, Sp.B",
        "dr. Surya Darma, Sp.B",
        "dr. Citra Lestari, Sp.M",
        "dr. Agus Salim, Sp.M",
        "dr. Dedi Kurniawan, Sp.P",
        "dr. Melati Kusuma, Sp.P",
        "dr. Eko Prasetyo, Sp.N",
        "dr. Nia Ramadhani, Sp.N",
        "dr. Farhan Lubis, Sp.THT-KL",
        "dr. Yulia Putri, Sp.THT-KL",
        "dr. Gita Savitri, Sp.KK",
        "dr. Dimas Anggara, Sp.KK",
        "dr. Hadi Wijaya, Sp.KJ",
        "dr. Laila Harahap, Sp.KJ",
        "dr. Ilham Saputra, Sp.OT",
        "dr. Kevin Hutapea, Sp.OT",
        "dr. Joko Susilo, Sp.U",
        "dr. Lukman Hakim, Sp.U",
        "dr. Kartini Siregar, Sp.KFR",
        "dr. Bayu Pratama, Sp.KFR",
        "dr. Arman Tanjung, Sp.An",
        "dr. Desi Ratnasari, Sp.An",
        "dr. Taufik Hidayat, Sp.Rad",
        "dr. Ratna Dewi, Sp.Rad",
        "dr. M. Ridwan, Sp.PK",
        "dr. Siska Amelia, Sp.PK",
        "dr. Yosephine Ginting, Sp.PA",
        "dr. Nanda Putra, Sp.PA",
        "dr. Marisa Lubis, Sp.GK",
        "dr. Vina Oktaviani, Sp.GK",
        "dr. Andre Simanjuntak, Sp.MK",
        "dr. Tiara Sari, Sp.MK",
        "dr. Bima Sakti, Sp.Ok",
        "dr. Rika Handayani, Sp.Ok",
        # Pool umum lama tanpa gelar belakang
        "dr. Bagus Setiawan",
        "dr. Karina Putri",
        "dr. Rizky Pratama",
        "dr. Aulia Rahman",
        "dr. Nadia Kusuma",
        "dr. Wahyu Hidayat",
        "dr. Sinta Dewi",
        "dr. Teguh Santoso",
        "dr. Mega Puspita",
        "dr. Yoga Pranata",
        "dr. Dian Anggraini",
        "dr. Aditya Nugroho",
    )
)


def _extract_base_name(full_doctor_name: str) -> str:
    s = full_doctor_name.strip().lower()
    for prefix in ("drg. ", "dr. "):
        if s.startswith(prefix):
            s = s[len(prefix) :]
            break
    if "," in s:
        s = s.split(",", 1)[0]
    return " ".join(s.split())


LEGACY_BASE_NAMES: frozenset[str] = frozenset(
    _extract_base_name(name) for name in LEGACY_DUMMY_DOCTORS
)

# ---------------------------------------------------------------------------
# A. Bank Nama Realistis Berbasis Gender (Sumatera Utara + Nasional)
# ---------------------------------------------------------------------------
MALE_FIRST_NAMES: tuple[str, ...] = (
    "Ahmad",
    "Akbar",
    "Alamsyah",
    "Aldi",
    "Alfin",
    "Alvin",
    "Amir",
    "Ananda",
    "Andika",
    "Anwar",
    "Arief",
    "Arif",
    "Armansyah",
    "Asri",
    "Azhar",
    "Bagas",
    "Bambang",
    "Bastian",
    "Chairul",
    "Daniel",
    "Darmawan",
    "David",
    "Dedy",
    "Denny",
    "Dicky",
    "Doni",
    "Edi",
    "Edward",
    "Edwin",
    "Erwin",
    "Fadli",
    "Fadlan",
    "Fahmi",
    "Faisal",
    "Fakhri",
    "Fauzan",
    "Ferdinand",
    "Fikri",
    "Galih",
    "Gerry",
    "Gilang",
    "Hafiz",
    "Hamdan",
    "Hanif",
    "Haris",
    "Hasan",
    "Hendra",
    "Hendri",
    "Herry",
    "Ibrahim",
    "Ichsan",
    "Idris",
    "Ikhwan",
    "Imam",
    "Iqbal",
    "Irwan",
    "Iskandar",
    "Ivan",
    "Johan",
    "Jonathan",
    "Kamil",
    "Khairul",
    "Kurnia",
    "Luthfi",
    "Mahmud",
    "Malik",
    "Marwan",
    "Maulana",
    "Michael",
    "Muamar",
    "Naufal",
    "Nico",
    "Nizar",
    "Novan",
    "Pangeran",
    "Panji",
    "Rafi",
    "Rahmad",
    "Raka",
    "Rama",
    "Rasyid",
    "Raymond",
    "Reinaldo",
    "Reyhan",
    "Ricky",
    "Ridho",
    "Rifqi",
    "Rizal",
    "Rizki",
    "Robert",
    "Romi",
    "Ronald",
    "Rudi",
    "Rusdi",
    "Salman",
    "Samuel",
    "Satria",
    "Stefanus",
    "Syahrizal",
    "Syamsul",
    "Tarmizi",
    "Tengku",
    "Yudi",
    "Yusuf",
    "Zainal",
    "Zaki",
    "Zulfikar",
)

MALE_MIDDLE_NAMES: tuple[str, ...] = (
    "Aditya",
    "Alfarizi",
    "Anugrah",
    "Ardiansyah",
    "Bakti",
    "Chandra",
    "Darma",
    "Fadillah",
    "Fajar",
    "Fauzi",
    "Hakim",
    "Hidayat",
    "Imanuel",
    "Kurnia",
    "Maulana",
    "Mulia",
    "Nugraha",
    "Pahlevi",
    "Perdana",
    "Pranata",
    "Putra",
    "Ramadhan",
    "Reza",
    "Rivaldi",
    "Sakti",
    "Saputra",
    "Syah",
    "Tama",
    "Wahyudi",
    "Wicaksono",
    "Yudha",
)

FEMALE_FIRST_NAMES: tuple[str, ...] = (
    "Adelia",
    "Afifah",
    "Agnes",
    "Aisyah",
    "Alifah",
    "Amalia",
    "Amanda",
    "Amelia",
    "Andini",
    "Anggia",
    "Anggun",
    "Anisa",
    "Anita",
    "Annisa",
    "Astri",
    "Astrid",
    "Aulia",
    "Ayu",
    "Bella",
    "Berliana",
    "Bunga",
    "Cahaya",
    "Celine",
    "Chintya",
    "Cindy",
    "Clara",
    "Cut",
    "Dahlia",
    "Debora",
    "Della",
    "Desi",
    "Desy",
    "Devina",
    "Dhea",
    "Dina",
    "Dinda",
    "Dini",
    "Eka",
    "Elisa",
    "Elvira",
    "Endah",
    "Erika",
    "Erna",
    "Ester",
    "Eva",
    "Fadhilah",
    "Farah",
    "Fatimah",
    "Febrianti",
    "Felicia",
    "Feni",
    "Fika",
    "Fitri",
    "Fransiska",
    "Gaby",
    "Ghina",
    "Grace",
    "Hana",
    "Hani",
    "Hanna",
    "Hasnah",
    "Helena",
    "Hilda",
    "Ika",
    "Inayah",
    "Indri",
    "Intan",
    "Irene",
    "Irma",
    "Jessica",
    "Jihan",
    "Kartika",
    "Khairunnisa",
    "Kirana",
    "Laras",
    "Latifah",
    "Lestari",
    "Lia",
    "Lidya",
    "Lina",
    "Livia",
    "Mardiah",
    "Maria",
    "Marlina",
    "Maulina",
    "Meilani",
    "Melisa",
    "Miftahul",
    "Mira",
    "Monica",
    "Mutiara",
    "Nabila",
    "Nadhira",
    "Nadia",
    "Nadira",
    "Naila",
    "Natasha",
    "Niken",
    "Nila",
    "Novita",
    "Nurul",
    "Olivia",
    "Patricia",
    "Priska",
    "Puspita",
    "Qonita",
    "Rahma",
    "Rahmawati",
    "Raisa",
    "Rani",
    "Ratu",
    "Regina",
    "Renata",
    "Reny",
    "Resti",
    "Reza",
    "Riani",
    "Rina",
    "Rini",
    "Riska",
    "Risma",
    "Rosa",
    "Rosita",
    "Ruth",
    "Sabrina",
    "Salsabila",
    "Sari",
    "Selvi",
    "Septiani",
    "Shinta",
    "Silvia",
    "Siti",
    "Sonia",
    "Sri",
    "Stefani",
    "Suci",
    "Syifa",
    "Tania",
    "Tasha",
    "Tasya",
    "Theresia",
    "Tri",
    "Ulfa",
    "Utami",
    "Vania",
    "Veronica",
    "Widia",
    "Wina",
    "Winda",
    "Wulan",
    "Yanti",
    "Yenni",
    "Yolanda",
    "Yulia",
    "Yuliana",
    "Yuni",
    "Zahra",
    "Zakia",
)

FEMALE_MIDDLE_NAMES: tuple[str, ...] = (
    "Aisyah",
    "Amalia",
    "Anggraini",
    "Anindita",
    "Ayu",
    "Azzahra",
    "Cahyani",
    "Damayanti",
    "Dewi",
    "Fadilah",
    "Febriana",
    "Fitria",
    "Handayani",
    "Indah",
    "Kartika",
    "Khairani",
    "Kumala",
    "Kusuma",
    "Larasati",
    "Lestari",
    "Maharani",
    "Maulida",
    "Melati",
    "Mutiara",
    "Nabila",
    "Nur",
    "Oktaviani",
    "Permata",
    "Pratiwi",
    "Puspita",
    "Putri",
    "Rahmadani",
    "Ramadhani",
    "Safitri",
    "Sari",
    "Utami",
    "Wulandari",
    "Yuliana",
)

# 75 nama belakang / marga (43 marga Sumatera Utara + 32 nama keluarga Indonesia/Melayu/Tionghoa)
SURNAMES: tuple[str, ...] = (
    # Marga Sumatera Utara
    "Nasution",
    "Lubis",
    "Siregar",
    "Harahap",
    "Ritonga",
    "Hasibuan",
    "Daulay",
    "Dalimunthe",
    "Batubara",
    "Tanjung",
    "Pane",
    "Simanjuntak",
    "Siahaan",
    "Hutabarat",
    "Hutapea",
    "Sianturi",
    "Sinaga",
    "Manurung",
    "Panggabean",
    "Tambunan",
    "Sitorus",
    "Situmorang",
    "Nababan",
    "Pasaribu",
    "Tobing",
    "Tarigan",
    "Ginting",
    "Sembiring",
    "Sitepu",
    "Bangun",
    "Purba",
    "Saragih",
    "Damanik",
    "Simarmata",
    "Banurea",
    "Boangmanalu",
    "Telaumbanua",
    "Zebua",
    "Gea",
    "Mendrofa",
    "Harefa",
    "Lase",
    "Hia",
    # Nama keluarga nasional / Melayu / Tionghoa-Indonesia
    "Pratama",
    "Wijaya",
    "Santoso",
    "Kusuma",
    "Hidayat",
    "Setiawan",
    "Gunawan",
    "Saputra",
    "Nugroho",
    "Wibowo",
    "Firmansyah",
    "Ramadhan",
    "Syahputra",
    "Kurniawan",
    "Halim",
    "Salim",
    "Hartono",
    "Chandra",
    "Tanuwijaya",
    "Utomo",
    "Mahendra",
    "Permana",
    "Hakim",
    "Fauzi",
    "Rahman",
    "Purnama",
    "Syahrial",
    "Lumbantobing",
    "Pardede",
    "Marpaung",
    "Silalahi",
    "Nadapdap",
)

MALE_INITIALS: tuple[str, ...] = ("M.", "R.", "H.", "A.", "F.")
FEMALE_INITIALS: tuple[str, ...] = ("S.", "N.", "R.", "D.", "A.")


def _generate_base_pool(target_count: int = 720) -> tuple[str, ...]:
    """Bangun pool deterministik 720 identitas dasar (360 pria + 360 wanita), 100% unik."""
    rng = random.Random(20261201)
    half = target_count // 2
    seen: set[str] = set()
    pool: list[str] = []

    def _build_gender(
        firsts: tuple[str, ...],
        middles: tuple[str, ...],
        initials: tuple[str, ...],
        quota: int,
    ) -> list[str]:
        items: list[str] = []
        attempts = 0
        while len(items) < quota and attempts < quota * 40:
            attempts += 1
            mode = rng.random()
            f = rng.choice(firsts)
            s = rng.choice(SURNAMES)
            if f.lower() == s.lower():
                continue

            if mode < 0.42:
                # Format 2 kata: "Fauzan Nasution"
                candidate = f"{f} {s}"
            elif mode < 0.86:
                # Format 3 kata: "Fauzan Hakim Nasution"
                m = rng.choice(middles)
                if m.lower() in (f.lower(), s.lower()):
                    continue
                candidate = f"{f} {m} {s}"
            else:
                # Format inisial wajar: "M. Fauzan Nasution"
                ini = rng.choice(initials)
                candidate = f"{ini} {f} {s}"

            norm = " ".join(candidate.lower().split())
            if norm in seen or norm in LEGACY_BASE_NAMES:
                continue
            seen.add(norm)
            items.append(candidate)
        return items

    male_names = _build_gender(MALE_FIRST_NAMES, MALE_MIDDLE_NAMES, MALE_INITIALS, half)
    female_names = _build_gender(FEMALE_FIRST_NAMES, FEMALE_MIDDLE_NAMES, FEMALE_INITIALS, target_count - len(male_names))

    # Gabung selang-seling pria & wanita lalu acak deterministik
    for m_name, f_name in zip(male_names, female_names):
        pool.append(m_name)
        pool.append(f_name)
    if len(male_names) > len(female_names):
        pool.extend(male_names[len(female_names) :])
    elif len(female_names) > len(male_names):
        pool.extend(female_names[len(male_names) :])

    rng.shuffle(pool)
    return tuple(pool)


BASE_DOCTOR_POOL: tuple[str, ...] = _generate_base_pool(720)

# ---------------------------------------------------------------------------
# B. Pemetaan Gelar Resmi Kedokteran Indonesia per Spesialisasi
# ---------------------------------------------------------------------------
# Urutan sangat penting: spesialisasi spesifik (mis. bedah saraf, bedah mulut,
# onkologi radiasi) dicek lebih dulu sebelum kata kunci umum (bedah, radiologi).
SPECIALTY_TITLE_RULES: tuple[tuple[tuple[str, ...], str, tuple[str, ...]], ...] = (
    # Gigi & Mulut (awalan drg.)
    (
        ("gigi", "mulut", "odontologi", "ortodonti", "bedah mulut", "konservasi gigi", "periodonti", "prostodonsi"),
        "drg.",
        ("Sp.KG", "Sp.BM", "Sp.Ort", "Sp.Perio", "Sp.KGA", "Sp.Pros", "M.Kes", "M.K.G"),
    ),
    # Bedah Subspesialis (sebelum Bedah Umum)
    (
        ("bedah saraf", "neurosurg"),
        "dr.",
        ("Sp.BS", "M.Ked(Neurosurg), Sp.BS"),
    ),
    (
        ("bedah plastik",),
        "dr.",
        ("Sp.BP-RE",),
    ),
    (
        ("bedah toraks", "toraks kardiovaskular", "btkv"),
        "dr.",
        ("Sp.BTKV",),
    ),
    (
        ("bedah anak",),
        "dr.",
        ("Sp.BA",),
    ),
    # Bedah Umum
    (
        ("bedah",),
        "dr.",
        ("Sp.B", "M.Ked(Surg), Sp.B", "Sp.B, FINACS"),
    ),
    # Onkologi Radiasi (sebelum Radiologi)
    (
        ("onkologi radiasi", "radioterapi"),
        "dr.",
        ("Sp.Onk.Rad",),
    ),
    # Patologi Klinik & Anatomi
    (
        ("patologi klinik", "laboratorium"),
        "dr.",
        ("Sp.PK", "M.Ked(ClinPath), Sp.PK"),
    ),
    (
        ("patologi anatomi",),
        "dr.",
        ("Sp.PA", "M.Ked(PA), Sp.PA"),
    ),
    # Penyakit Dalam & Subspesialis Interna
    (
        ("penyakit dalam", "interna", "internis", "nefrologi", "ginjal", "hemodialisa", "hemodialisis", "endokrin", "gastroenterologi", "hematologi"),
        "dr.",
        ("Sp.PD", "M.Ked(PD), Sp.PD", "Sp.PD, FINASIM", "Sp.PD-KGH", "Sp.PD-KGEH", "Sp.PD-KEMD"),
    ),
    # Kesehatan Anak
    (
        ("anak", "pediatri", "perinatologi", "tumbuh kembang", "neonatologi"),
        "dr.",
        ("Sp.A", "M.Ked(Ped), Sp.A", "Sp.A(K)"),
    ),
    # Kebidanan & Kandungan
    (
        ("kebidanan", "kandungan", "obstetri", "ginekologi", "kia"),
        "dr.",
        ("Sp.OG", "M.Ked(OG), Sp.OG", "Sp.OG, Subsp. K.Fm"),
    ),
    # Jantung & Pembuluh Darah
    (
        ("jantung", "pembuluh darah", "kardiologi", "kardiovaskular"),
        "dr.",
        ("Sp.JP", "Sp.JP, FIHA", "M.Ked(Cardio), Sp.JP"),
    ),
    # Paru / Pulmonologi
    (
        ("paru", "pulmonologi", "respirasi", "tb ", "tuberkulosis"),
        "dr.",
        ("Sp.P", "M.Ked(Paru), Sp.P", "Sp.P, FISR"),
    ),
    # Saraf / Neurologi
    (
        ("saraf", "neurologi"),
        "dr.",
        ("Sp.N", "M.Ked(Neu), Sp.N"),
    ),
    # Mata / Oftalmologi
    (
        ("mata", "oftalmologi"),
        "dr.",
        ("Sp.M", "M.Ked(Oph), Sp.M"),
    ),
    # THT-BKL
    (
        ("tht", "telinga", "hidung", "tenggorok", "bera", "audiometri"),
        "dr.",
        ("Sp.THT-BKL", "M.Ked(ORL-HNS), Sp.THT-BKL"),
    ),
    # Kulit & Kelamin / Dermatologi
    (
        ("kulit", "kelamin", "dermatologi", "venereologi"),
        "dr.",
        ("Sp.D.V.E", "M.Ked(DV), Sp.D.V.E"),
    ),
    # Kedokteran Jiwa / Psikiatri
    (
        ("jiwa", "psikiatri", "psikologi", "napza", "kesehatan mental"),
        "dr.",
        ("Sp.KJ", "M.Ked(KJ), Sp.KJ"),
    ),
    # Ortopedi & Traumatologi
    (
        ("ortopedi", "orthopedi", "tulang", "traumatologi"),
        "dr.",
        ("Sp.OT", "M.Ked(OT), Sp.OT"),
    ),
    # Urologi
    (
        ("urologi",),
        "dr.",
        ("Sp.U", "M.Ked(U), Sp.U"),
    ),
    # Anestesi & Terapi Intensif
    (
        ("anestesi", "terapi intensif", "icu", "iccu", "nicu", "picu"),
        "dr.",
        ("Sp.An-TI", "M.Ked(An), Sp.An-TI"),
    ),
    # Radiologi
    (
        ("radiologi", "ct scan", "mri", "usg", "rontgen"),
        "dr.",
        ("Sp.Rad", "M.Ked(Rad), Sp.Rad"),
    ),
    # Mikrobiologi
    (
        ("mikrobiologi",),
        "dr.",
        ("Sp.MK", "M.Ked(Mik), Sp.MK"),
    ),
    # Rehabilitasi Medik
    (
        ("rehabilitasi", "fisioterapi", "kfr"),
        "dr.",
        ("Sp.KFR", "M.Ked(KFR), Sp.KFR"),
    ),
    # Gizi Klinik
    (
        ("gizi",),
        "dr.",
        ("Sp.GK", "M.Gizi, Sp.GK"),
    ),
    # Forensik
    (
        ("forensik",),
        "dr.",
        ("Sp.FM", "M.Ked(For), Sp.FM"),
    ),
    # Okupasi
    (
        ("okupasi",),
        "dr.",
        ("Sp.Ok", "M.K.K, Sp.Ok"),
    ),
    # Pelayanan Medik Umum / MCU / IGD / Home Care (WAJIB bergelar belakang)
    (
        ("medik umum", "poli umum", "medik dasar", "medical check up", "mcu", "igd", "gawat darurat", "home care", "umum"),
        "dr.",
        ("M.Ked", "M.Kes", "MARS", "MMRS", "M.K.M", "Sp.KKLP"),
    ),
)

FALLBACK_SUFFIXES: tuple[str, ...] = ("M.Ked, Sp.PD", "M.Kes, MARS")


def format_doctor_name(base_name: str, spesialisasi: str, variant_idx: int) -> str:
    """Pasangkan awalan (dr./drg.) dan gelar belakang resmi sesuai spesialisasi."""
    spec_low = f" {spesialisasi.strip().lower()} "
    prefix = "dr."
    suffixes = FALLBACK_SUFFIXES

    for keywords, rule_prefix, rule_suffixes in SPECIALTY_TITLE_RULES:
        if any(kw in spec_low for kw in keywords):
            prefix = rule_prefix
            suffixes = rule_suffixes
            break

    suffix = suffixes[abs(variant_idx) % len(suffixes)]
    full_name = f"{prefix} {base_name.strip()}, {suffix}"
    return full_name[:120]


# ---------------------------------------------------------------------------
# C. Pemilih Deterministik & Variasi Shift/Kuota Realistis
# ---------------------------------------------------------------------------
DAY_PATTERNS: tuple[tuple[int, int, int], ...] = (
    (1, 3, 5),
    (2, 4, 6),
    (1, 2, 4),
    (2, 3, 5),
    (1, 3, 4),
    (2, 4, 5),
)

TIME_WINDOWS: tuple[tuple[time, time], ...] = (
    (time(8, 0), time(11, 30)),
    (time(8, 0), time(12, 0)),
    (time(8, 30), time(12, 30)),
    (time(9, 0), time(13, 0)),
    (time(10, 0), time(14, 0)),
    (time(13, 0), time(16, 0)),
    (time(13, 30), time(16, 30)),
    (time(14, 0), time(17, 0)),
    (time(16, 0), time(19, 0)),
)

HIGH_VOLUME_KEYWORDS: tuple[str, ...] = (
    "umum",
    "medik dasar",
    "penyakit dalam",
    "interna",
    "anak",
    "pediatri",
    "kebidanan",
    "kandungan",
    "mcu",
    "medical check up",
)

HIGH_VOLUME_QUOTAS: tuple[int, ...] = (15, 20, 25)
SPECIALIST_QUOTAS: tuple[int, ...] = (10, 12, 15)


def pick_fallback_schedule(
    rs_id: str,
    poli_id: int,
    spesialisasi: str,
    used_doctors_in_rs: set[str],
) -> dict:
    """Pilih dokter cadangan, pola hari, jam praktik, dan kuota secara deterministik & anti-bentrok."""
    seed_bytes = hashlib.sha256(f"{rs_id}:{poli_id}:{spesialisasi}".encode("utf-8")).digest()
    h0 = int.from_bytes(seed_bytes[0:4], "big")
    h1 = int.from_bytes(seed_bytes[4:8], "big")
    h2 = int.from_bytes(seed_bytes[8:12], "big")
    h3 = int.from_bytes(seed_bytes[12:16], "big")

    pool_len = len(BASE_DOCTOR_POOL)
    start_idx = h0 % pool_len
    selected_name = ""

    # Linear probing agar nama dokter unik di dalam RS tersebut dan bebas dari nama dummy lama
    for offset in range(pool_len):
        idx = (start_idx + offset) % pool_len
        base_name = BASE_DOCTOR_POOL[idx]
        candidate = format_doctor_name(base_name, spesialisasi, h1 + offset)
        cand_key = candidate.lower()
        if cand_key not in used_doctors_in_rs and cand_key not in LEGACY_DUMMY_DOCTORS:
            selected_name = candidate
            break

    if not selected_name:
        # Pengaman ekstrem jika satu RS memiliki > 720 unit poliklinik
        fallback_base = BASE_DOCTOR_POOL[start_idx]
        selected_name = format_doctor_name(f"{fallback_base} {poli_id}", spesialisasi, h1)

    hari = DAY_PATTERNS[h2 % len(DAY_PATTERNS)]
    jam_mulai, jam_selesai = TIME_WINDOWS[h3 % len(TIME_WINDOWS)]

    spec_low = spesialisasi.strip().lower()
    if any(kw in spec_low for kw in HIGH_VOLUME_KEYWORDS):
        kuota = HIGH_VOLUME_QUOTAS[(h1 + h2) % len(HIGH_VOLUME_QUOTAS)]
    else:
        kuota = SPECIALIST_QUOTAS[(h1 + h2) % len(SPECIALIST_QUOTAS)]

    return {
        "nama_dokter": selected_name,
        "hari": hari,
        "jam_mulai": jam_mulai,
        "jam_selesai": jam_selesai,
        "kuota_per_sesi": kuota,
    }
