"""Auto-seeder idempoten untuk skema MSBD CariSehat (Poliklinik, Jadwal, Pasien Demo, Ulasan)."""
from __future__ import annotations

import json
import logging
from datetime import date, timedelta
from pathlib import Path

from sqlalchemy import text

from app.database.connection import engine
from app.database.doctor_pool import LEGACY_DUMMY_DOCTORS, pick_fallback_schedule
from app.routers.auth_pasien import _hash_password
from app.services import hospital_repo

log = logging.getLogger("carisehat.seed_msbd")

DEMO_USERS = [
    ("pasien_demo", "pasien.demo@carisehat.id", "Budi Santoso", "081260001101", "Demo1234!"),
    ("rizal_medan", "rizal@carisehat.id", "Fahri Arizal", "081260001102", "Demo1234!"),
    ("siti_aminah", "siti.aminah@carisehat.id", "Siti Aminah Siregar", "081260001103", "Demo1234!"),
]

ULASAN_SAMPLES = [
    (0, 0, 5, "Pelayanan pendaftaran poliklinik cepat, nomor antrean jelas, dan dokter sangat komunikatif."),
    (1, 0, 4, "Fasilitas ruang tunggu rawat jalan bersih serta informasi jadwal dokter cukup akurat."),
    (0, 1, 5, "Proses reservasi online sangat membantu mengurangi waktu antre di loket rumah sakit."),
    (2, 1, 4, "Perawat ramah dan penanganan di poli spesialis berjalan tertib sesuai nomor tiket."),
    (1, 2, 5, "Lokasi mudah dijangkau dan informasi layanan spesialis sesuai dengan profil RS."),
    (2, 3, 4, "Pelayanan cukup baik, antrean poliklinik terpantau rapi dari pagi hingga siang."),
]


def _load_protected_scraped_doctors() -> set[tuple[str, str]]:
    """Muat daftar (rs_id, lower(nama_dokter)) asli hasil scraping agar tidak pernah disentuh."""
    app_dir = Path(__file__).resolve().parents[1]
    repo_root = Path(__file__).resolve().parents[3]
    candidates = (
        app_dir / "data" / "final_info_rs" / "dokter_asli_website_206.json",
        repo_root / "data" / "enrichment" / "final_info_rs" / "dokter_asli_website_206.json",
        Path("/tmp/etl/data/enrichment/final_info_rs/dokter_asli_website_206.json"),
    )

    protected: set[tuple[str, str]] = set()
    for path in candidates:
        if not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(payload, list):
                for entry in payload:
                    rs_id = str(entry.get("rs_id") or "").strip()
                    if not rs_id:
                        continue
                    for doc in entry.get("dokter") or []:
                        nama = str(doc.get("nama_dokter") or "").strip().lower()
                        if nama:
                            protected.add((rs_id, nama))
            break
        except Exception as exc:
            log.warning("Gagal membaca file dokter asli %s: %s", path, exc)
    return protected


def seed_msbd_data() -> dict[str, int]:
    """Isi data awal MSBD secara idempoten dari repositori RDF ke PostgreSQL."""
    hospitals = hospital_repo.get_all_hospitals()
    if not hospitals:
        log.warning("Data rumah sakit RDF kosong; auto-seed MSBD dilewati.")
        return {
            "poliklinik": 0,
            "jadwal": 0,
            "jadwal_upgraded": 0,
            "users": 0,
            "ulasan": 0,
            "favorit": 0,
        }

    poli_inserted = 0
    jadwal_inserted = 0
    jadwal_upgraded = 0
    users_inserted = 0
    ulasan_inserted = 0
    favorit_inserted = 0

    protected_scraped = _load_protected_scraped_doctors()

    with engine.begin() as conn:
        conn.execute(text("SELECT set_config('app.aktor', 'system_seed', true)"))

        # 1. Seed master poliklinik dari layanan/spesialisasi RDF HANYA untuk RS
        #    yang belum memiliki poliklinik sama sekali (agar tidak menumpuk di atas data Kemenkes).
        for rs in hospitals:
            rs_id = rs.get("id")
            if not rs_id:
                continue

            has_poli = conn.execute(
                text("SELECT 1 FROM poliklinik WHERE rs_id = :rs_id LIMIT 1"),
                {"rs_id": rs_id},
            ).scalar_one_or_none()
            if has_poli:
                continue

            raw_layanan = rs.get("layanan") or ["Poli Umum"]
            seen_spec: set[str] = set()
            unique_specs: list[str] = []
            for item in raw_layanan:
                spec = str(item).strip()[:120]
                key = spec.lower()
                if spec and key not in seen_spec:
                    seen_spec.add(key)
                    unique_specs.append(spec)
                if len(unique_specs) >= 4:
                    break

            if not unique_specs:
                unique_specs = ["Poli Umum"]

            kuota_harian = 30 if rs.get("kelas") in ("A", "B") else 20

            for idx, spec in enumerate(unique_specs, start=1):
                kode_poli = f"POL-{idx:02d}"
                nama_poli = (
                    spec
                    if spec.lower().startswith(("poli", "pelayanan", "klinik"))
                    else f"Poliklinik {spec}"
                )[:120]
                lokasi = f"Gedung Rawat Jalan Lt. {(idx - 1) // 2 + 1}, Ruang {100 + idx}"

                res = conn.execute(
                    text("""
                        INSERT INTO poliklinik (
                            rs_id, kode_poli, nama_poli, spesialisasi,
                            lokasi_ruangan, jam_operasional, kuota_harian, aktif
                        )
                        VALUES (
                            :rs_id, :kode_poli, :nama_poli, :spesialisasi,
                            :lokasi, 'Senin-Sabtu, 08:00-16:00 WIB', :kuota, TRUE
                        )
                        ON CONFLICT (rs_id, spesialisasi) DO NOTHING
                        RETURNING id
                    """),
                    {
                        "rs_id": rs_id,
                        "kode_poli": kode_poli,
                        "nama_poli": nama_poli,
                        "spesialisasi": spec,
                        "lokasi": lokasi,
                        "kuota": kuota_harian,
                    },
                ).scalar_one_or_none()
                if res is not None:
                    poli_inserted += 1

        # 2. Pastikan seluruh jadwal dokter asli yang poliklinik_id-nya masih NULL
        #    otomatis tertaut ke unit poliklinik yang sesuai pada RS yang sama.
        conn.execute(
            text("""
                UPDATE jadwal_konsultasi j
                SET poliklinik_id = p.id
                FROM poliklinik p
                WHERE j.rs_id = p.rs_id
                  AND lower(trim(j.spesialisasi)) = lower(trim(p.spesialisasi))
                  AND j.poliklinik_id IS NULL
            """)
        )

        # Muat seluruh nama dokter yang sudah ada per RS untuk mencegah bentrok trg_jadwal_validasi
        existing_doc_rows = conn.execute(
            text("SELECT rs_id, lower(trim(nama_dokter)) FROM jadwal_konsultasi")
        ).all()
        used_doctors_by_rs: dict[str, set[str]] = {}
        for ex_rs, ex_doc in existing_doc_rows:
            used_doctors_by_rs.setdefault(ex_rs, set()).add(ex_doc)

        # 3A. Upgrade otomatis & aman (in-place) baris dokter dummy lama ke pool 650+ dokter baru
        #     tanpa menyentuh dokter asli hasil scraping & tanpa melanggar ON DELETE RESTRICT.
        legacy_rows = conn.execute(
            text("""
                SELECT id, rs_id, poliklinik_id, spesialisasi, nama_dokter, hari
                FROM jadwal_konsultasi
                WHERE lower(trim(nama_dokter)) = ANY(:legacy_names)
                ORDER BY rs_id, poliklinik_id NULLS LAST, spesialisasi, id
            """),
            {"legacy_names": list(LEGACY_DUMMY_DOCTORS)},
        ).all()

        legacy_groups: dict[tuple[str, int | None, str], list[tuple[int, int]]] = {}
        for jid, rs_id, poli_id, spesialisasi, nama_dokter, hari in legacy_rows:
            doc_norm = str(nama_dokter or "").strip().lower()
            if (rs_id, doc_norm) in protected_scraped:
                continue
            legacy_groups.setdefault((rs_id, poli_id, spesialisasi), []).append((jid, hari))

        for (rs_id, poli_id, spesialisasi), rows in legacy_groups.items():
            rs_used = used_doctors_by_rs.setdefault(rs_id, set())
            seed_poli_key = poli_id if poli_id is not None else rows[0][0]
            sched = pick_fallback_schedule(rs_id, seed_poli_key, spesialisasi, rs_used)
            rs_used.add(sched["nama_dokter"].lower())

            seen_hari: set[int] = set()
            for jid, hari in rows:
                row_sched = sched
                if hari in seen_hari:
                    # Jika ada 2 baris dummy lama pada hari yang sama di poli yg sama, beri dokter lain
                    row_sched = pick_fallback_schedule(rs_id, jid, spesialisasi, rs_used)
                    rs_used.add(row_sched["nama_dokter"].lower())
                else:
                    seen_hari.add(hari)

                conn.execute(
                    text("""
                        UPDATE jadwal_konsultasi
                        SET nama_dokter = :nama,
                            jam_mulai = :mulai,
                            jam_selesai = :selesai,
                            kuota_per_sesi = :kuota
                        WHERE id = :id
                    """),
                    {
                        "id": jid,
                        "nama": row_sched["nama_dokter"],
                        "mulai": row_sched["jam_mulai"],
                        "selesai": row_sched["jam_selesai"],
                        "kuota": row_sched["kuota_per_sesi"],
                    },
                )
                jadwal_upgraded += 1

        # 3B. Isi dokter cadangan (fallback) HANYA untuk unit poliklinik aktif yang
        #     belum memiliki jadwal dokter sama sekali (fresh clone & RS tanpa dokter asli).
        all_active_polis = conn.execute(
            text("""
                SELECT id, rs_id, spesialisasi
                FROM poliklinik
                WHERE aktif = TRUE
                ORDER BY rs_id, id
            """)
        ).all()

        for poli_id, rs_id, spesialisasi in all_active_polis:
            exists = conn.execute(
                text("""
                    SELECT 1
                    FROM jadwal_konsultasi
                    WHERE aktif = TRUE
                      AND (
                        poliklinik_id = :pid
                        OR (rs_id = :rs_id AND lower(trim(spesialisasi)) = lower(trim(:spes)))
                      )
                    LIMIT 1
                """),
                {"pid": poli_id, "rs_id": rs_id, "spes": spesialisasi},
            ).scalar_one_or_none()
            if exists:
                continue

            rs_used = used_doctors_by_rs.setdefault(rs_id, set())
            sched = pick_fallback_schedule(rs_id, poli_id, spesialisasi, rs_used)
            rs_used.add(sched["nama_dokter"].lower())

            for hari in sched["hari"]:
                conn.execute(
                    text("""
                        INSERT INTO jadwal_konsultasi (
                            rs_id, poliklinik_id, nama_dokter, spesialisasi,
                            hari, jam_mulai, jam_selesai, kuota_per_sesi, aktif
                        )
                        VALUES (
                            :rs_id, :poliklinik_id, :nama_dokter, :spesialisasi,
                            :hari, :jam_mulai, :jam_selesai, :kuota, TRUE
                        )
                    """),
                    {
                        "rs_id": rs_id,
                        "poliklinik_id": poli_id,
                        "nama_dokter": sched["nama_dokter"],
                        "spesialisasi": spesialisasi,
                        "hari": hari,
                        "jam_mulai": sched["jam_mulai"],
                        "jam_selesai": sched["jam_selesai"],
                        "kuota": sched["kuota_per_sesi"],
                    },
                )
                jadwal_inserted += 1

        # 4. Seed akun pasien demo
        for uname, email, nama, telp, raw_pwd in DEMO_USERS:
            uid = conn.execute(
                text("""
                    INSERT INTO users (username, email, password_hash, nama_lengkap, no_telp, aktif)
                    VALUES (:u, :e, :p, :n, :t, TRUE)
                    ON CONFLICT (username) DO NOTHING
                    RETURNING id
                """),
                {
                    "u": uname,
                    "e": email,
                    "p": _hash_password(raw_pwd),
                    "n": nama,
                    "t": telp,
                },
            ).scalar_one_or_none()
            if uid is not None:
                users_inserted += 1

        user_ids = conn.execute(
            text("SELECT id FROM users WHERE username = ANY(:unames) ORDER BY id"),
            {"unames": [u[0] for u in DEMO_USERS]},
        ).scalars().all()

        top_rs_ids = [rs["id"] for rs in hospitals[:6] if rs.get("id")]

        # 5. Seed favorit & ulasan awal
        if user_ids and top_rs_ids:
            for u_idx, uid in enumerate(user_ids):
                for offset in range(2):
                    rs_target = top_rs_ids[(u_idx + offset) % len(top_rs_ids)]
                    fav = conn.execute(
                        text("""
                            INSERT INTO favorit_rs (user_id, rs_id, catatan)
                            VALUES (:uid, :rs_id, 'Rumah sakit rujukan pilihan')
                            ON CONFLICT (user_id, rs_id) DO NOTHING
                            RETURNING user_id
                        """),
                        {"uid": uid, "rs_id": rs_target},
                    ).scalar_one_or_none()
                    if fav is not None:
                        favorit_inserted += 1

            for u_idx, rs_idx, rating, komentar in ULASAN_SAMPLES:
                if u_idx < len(user_ids) and rs_idx < len(top_rs_ids):
                    rev = conn.execute(
                        text("""
                            INSERT INTO ulasan_rs (
                                user_id, rs_id, rating, komentar, status_moderasi, dimoderasi_oleh
                            )
                            VALUES (:uid, :rs_id, :rating, :komentar, 'disetujui', 'system_seed')
                            ON CONFLICT (user_id, rs_id) DO NOTHING
                            RETURNING id
                        """),
                        {
                            "uid": user_ids[u_idx],
                            "rs_id": top_rs_ids[rs_idx],
                            "rating": rating,
                            "komentar": komentar,
                        },
                    ).scalar_one_or_none()
                    if rev is not None:
                        ulasan_inserted += 1

            # 6. Seed 1 contoh reservasi poliklinik via stored function jika tabel masih kosong
            total_res = conn.execute(text("SELECT COUNT(*) FROM reservasi_konsultasi")).scalar_one()
            if total_res == 0:
                sample_jadwal = conn.execute(
                    text("SELECT id, hari FROM jadwal_konsultasi WHERE aktif = TRUE ORDER BY id LIMIT 1")
                ).first()
                if sample_jadwal:
                    jid, target_hari = sample_jadwal
                    besok = date.today() + timedelta(days=1)
                    while besok.isoweekday() != target_hari:
                        besok += timedelta(days=1)
                    conn.execute(
                        text("""
                            SELECT * FROM sp_buat_reservasi_poliklinik(
                                CAST(:kode AS text), :jid, :uid,
                                CAST(:nama AS text), CAST(:telp AS text),
                                :tgl, CAST(:keluhan AS text), CAST(:idem AS text)
                            )
                        """),
                        {
                            "kode": "RSV-SEED-001",
                            "jid": jid,
                            "uid": user_ids[0],
                            "nama": "Budi Santoso",
                            "telp": "081260001101",
                            "tgl": besok,
                            "keluhan": "Kontrol rutin tekanan darah dan konsultasi poli spesialis",
                            "idem": "seed-initial-reservasi-001",
                        },
                    )

    summary = {
        "poliklinik": poli_inserted,
        "jadwal": jadwal_inserted,
        "jadwal_upgraded": jadwal_upgraded,
        "users": users_inserted,
        "ulasan": ulasan_inserted,
        "favorit": favorit_inserted,
    }
    log.info("Auto-seed MSBD selesai: %s", summary)
    return summary
