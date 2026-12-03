#!/usr/bin/env python3
"""
Export konteks proyek CariSehat (K7) berfokus pada Manajemen Sistem Basis Data (MSBD)
serta jembatan Web Semantik Polyglot ke dalam satu file teks terstruktur
(`CariSehat_MSBD_Full_Context.txt`).

Pemakaian:
    python scripts/export_full_context.py
    python scripts/export_full_context.py --output CariSehat_MSBD_Full_Context.txt
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "CariSehat_MSBD_Full_Context.txt"

SKIP_DIRS = {
    ".git",
    "node_modules",
    "dist",
    "__pycache__",
    ".venv",
    "venv",
    "backups",
    ".agents",
    ".claude",
    ".pytest_cache",
    ".github",
    "semantic-audit-output",
    "coordinate-review",
    "sirs-tests",
    "CariSehat_Patch01_Audit_Semantik",
}

SKIP_FILENAMES = {
    ".env",
    "package-lock.json",
    "pnpm-lock.yaml",
    "skills-lock.json",
    "index.legacy.html",
    "routeTree.gen.ts",
    "sidebar-sponsors.tsx",
    "coming-soon.tsx",
}

SKIP_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg",
    ".pdf", ".zip", ".gz", ".tar", ".pyc", ".pyo",
    ".woff", ".woff2", ".ttf", ".eot", ".mp3", ".mp4", ".wav",
    ".db", ".sqlite", ".sqlite3", ".dump",
}

# Sampel baris untuk file RDF berukuran besar
SAMPLE_LINE_LIMITS: dict[str, int] = {
    "semantic/rdf/hospitals-sumut.ttl": 80,
}

# Daftar router & service Backend yang terkait MSBD & jembatan Polyglot (rs_id <-> Fuseki)
MSBD_BACKEND_ROUTERS = [
    "backend/app/routers/admin.py",
    "backend/app/routers/api.py",
    "backend/app/routers/auth_pasien.py",
    "backend/app/routers/booking.py",
    "backend/app/routers/konsultasi.py",
    "backend/app/routers/poliklinik_ulasan.py",
    "backend/app/routers/semantic.py",
]

MSBD_BACKEND_SERVICES = [
    "backend/app/services/admin_auth.py",
    "backend/app/services/availability_service.py",
    "backend/app/services/alternatives_service.py",
    "backend/app/services/hospital_repo.py",
    "backend/app/services/sparql_service.py",
    "backend/app/services/sparql_guard.py",
    "backend/app/services/rdf_loader.py",
]

# Daftar file Frontend Portal Pasien yang berinteraksi dengan API PostgreSQL/MSBD & direktori RS
MSBD_FRONTEND_FILES = [
    "frontend/package.json",
    "frontend/vite.config.js",
    "frontend/index.html",
    "frontend/src/api.js",
    "frontend/src/App.jsx",
    "frontend/src/context/AppContext.jsx",
    "frontend/src/constants.js",
    "frontend/src/components/BookingForm.jsx",
    "frontend/src/components/ETicketModal.jsx",
    "frontend/src/components/LoginModal.jsx",
    "frontend/src/components/PoliklinikSection.jsx",
    "frontend/src/components/UlasanSection.jsx",
    "frontend/src/components/SearchFilterPanel.jsx",
    "frontend/src/components/SiteHeader.jsx",
    "frontend/src/components/HospitalCard.jsx",
    "frontend/src/pages/DashboardPage.jsx",
    "frontend/src/pages/DetailPage.jsx",
    "frontend/src/pages/RankingPage.jsx",
    "frontend/src/pages/SearchPage.jsx",
    "frontend/src/pages/HomePage.jsx",
]

# Daftar skrip backup/restore, pengujian & dokumentasi inti MSBD
MSBD_OPS_AND_TESTS = [
    "scripts/backup_db.sh",
    "scripts/backup_db.ps1",
    "scripts/restore_db.sh",
    "scripts/scrape_dan_seed_kemenkes.py",
    "backend/tests/test_msbd_poliklinik_pasien.py",
    "backend/tests/test_sparql_guard.py",
    "tests/phase1e_postgres.py",
    "tests/phase1f-booking.cjs",
    "tests/test_backend.py",
    "docs/CODEX_ASTRA_PHASE1E_HANDOFF.md",
    "docs/PHASE1D_ROLLOUT_PLAN.md",
    "docs/SPARQL_SECURITY_FINAL_REPORT.md",
]


def _is_forbidden_file(rel_path: str) -> bool:
    name = Path(rel_path).name
    if name in SKIP_FILENAMES:
        return True
    if name.startswith(".env") and name != ".env.example":
        return True
    if re.fullmatch(r"CariSehat_.*Context.*\.txt", name, re.IGNORECASE):
        return True
    if Path(rel_path).suffix.lower() in SKIP_EXTS:
        return True
    return False


def _run_git(args: list[str]) -> str:
    try:
        out = subprocess.check_output(
            ["git", *args], cwd=str(ROOT), stderr=subprocess.DEVNULL, text=True
        )
        return out.strip()
    except Exception:
        return "-"


def _collect_dir(
    rel_dir: str,
    *,
    recursive: bool = True,
    exclude_subdirs: set[str] | None = None,
    allowed_exts: set[str] | None = None,
) -> list[str]:
    base = ROOT / rel_dir
    if not base.is_dir():
        return []
    ex = SKIP_DIRS | (exclude_subdirs or set())
    found: list[str] = []
    if recursive:
        for root, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in ex)
            for fname in sorted(files):
                p = Path(root) / fname
                rel = p.relative_to(ROOT).as_posix()
                if _is_forbidden_file(rel):
                    continue
                ext = p.suffix.lower()
                if allowed_exts is not None and ext not in allowed_exts:
                    continue
                if fname.endswith((".test.ts", ".test.tsx")):
                    continue
                found.append(rel)
    else:
        for item in sorted(base.iterdir()):
            if not item.is_file():
                continue
            rel = item.relative_to(ROOT).as_posix()
            if _is_forbidden_file(rel):
                continue
            ext = item.suffix.lower()
            if allowed_exts is not None and ext not in allowed_exts:
                continue
            if item.name.endswith((".test.ts", ".test.tsx")):
                continue
            found.append(rel)
    return found


def _existing(paths: list[str]) -> list[str]:
    return [p for p in paths if not _is_forbidden_file(p) and (ROOT / p).is_file()]


def gather_ordered_files() -> list[tuple[str, list[str]]]:
    """Mengelompokkan seluruh file MSBD & jembatan Polyglot ke dalam BAGIAN 1..7."""
    groups: list[tuple[str, list[str]]] = []

    # BAGIAN 1 — Infrastruktur, Docker & Konfigurasi Root
    b1 = _existing([
        "README.md",
        "docker-compose.yml",
        ".env.example",
        "backend/Dockerfile",
        "backend/requirements.txt",
        "fuseki/Dockerfile",
    ])
    groups.append(("1 — INFRASTRUKTUR, DOCKER & KONFIGURASI ROOT", b1))

    # BAGIAN 2 — Skema & Seluruh Migrasi SQL PostgreSQL (Deteksi Dinamis)
    b2: list[str] = []
    if (ROOT / "database/schema.sql").is_file():
        b2.append("database/schema.sql")
    b2.extend(_collect_dir("database/migrations", recursive=False, allowed_exts={".sql"}))
    groups.append(("2 — SKEMA & SELURUH MIGRASI SQL POSTGRESQL", b2))

    # BAGIAN 3 — Backend Inti MSBD
    b3_core = _existing(["backend/app/config.py", "backend/app/main.py"])
    b3_db = _collect_dir("backend/app/database", recursive=True, allowed_exts={".py"})
    b3_routers = _existing(MSBD_BACKEND_ROUTERS)
    b3_services = _existing(MSBD_BACKEND_SERVICES)
    groups.append((
        "3 — BACKEND INTI MSBD (CONFIG, DATABASE/ORM/SEEDER, ROUTERS & SERVICES POLYGLOT)",
        b3_core + b3_db + b3_routers + b3_services,
    ))

    # BAGIAN 4 — Panel Operasional Admin (Hanya File Aktif Terkait MSBD)
    b4: list[str] = []
    if (ROOT / "backend/app/templates/admin.html").is_file():
        b4.append("backend/app/templates/admin.html")

    if (ROOT / "admin-ui").is_dir():
        b4.extend(_existing([
            "admin-ui/package.json",
            "admin-ui/vite.config.ts",
            "admin-ui/index.html",
            "admin-ui/src/main.tsx",
        ]))
        b4.extend(_collect_dir("admin-ui/src/styles", recursive=True, allowed_exts={".css"}))
        b4.extend(_existing([
            "admin-ui/src/lib/admin-api.ts",
            "admin-ui/src/lib/admin-helpers.ts",
            "admin-ui/src/lib/handle-server-error.ts",
            "admin-ui/src/stores/auth-store.ts",
            "admin-ui/src/components/layout/data/sidebar-data.ts",
            "admin-ui/src/components/server-pagination.tsx",
            "admin-ui/src/components/hospital-select.tsx",
        ]))

        # Fitur MSBD di admin-ui/src/features/
        for feat_dir in [
            "admin-ui/src/features/dashboard",
            "admin-ui/src/features/booking",
            "admin-ui/src/features/kuota",
            "admin-ui/src/features/poliklinik",
            "admin-ui/src/features/jadwal",
            "admin-ui/src/features/reservasi",
            "admin-ui/src/features/ulasan",
            "admin-ui/src/features/users",
            "admin-ui/src/features/audit",
            "admin-ui/src/features/auth/sign-in",
        ]:
            b4.extend(_collect_dir(feat_dir, recursive=True, allowed_exts={".ts", ".tsx", ".css"}))

        # Rute MSBD di admin-ui/src/routes/
        b4.extend(_existing([
            "admin-ui/src/routes/__root.tsx",
            "admin-ui/src/routes/_authenticated/route.tsx",
            "admin-ui/src/routes/_authenticated/index.tsx",
            "admin-ui/src/routes/_authenticated/booking.tsx",
            "admin-ui/src/routes/_authenticated/kuota.tsx",
            "admin-ui/src/routes/_authenticated/poliklinik.tsx",
            "admin-ui/src/routes/_authenticated/jadwal.tsx",
            "admin-ui/src/routes/_authenticated/reservasi.tsx",
            "admin-ui/src/routes/_authenticated/ulasan.tsx",
            "admin-ui/src/routes/_authenticated/audit.tsx",
        ]))
        b4.extend(
            _collect_dir(
                "admin-ui/src/routes/_authenticated/users",
                recursive=True,
                allowed_exts={".ts", ".tsx"},
            )
        )

    groups.append(("4 — PANEL OPERASIONAL ADMIN (HANYA FILE AKTIF TERKAIT MSBD)", b4))

    # BAGIAN 5 — Frontend Portal Pasien Terkait MSBD
    b5 = _existing(MSBD_FRONTEND_FILES)
    groups.append(("5 — FRONTEND PORTAL PASIEN TERKAIT MSBD", b5))

    # BAGIAN 6 — Backup, Restore, Pengujian & Dokumentasi Inti MSBD
    b6 = _existing(MSBD_OPS_AND_TESTS)
    groups.append(("6 — BACKUP, RESTORE, PENGUJIAN & DOKUMENTASI INTI MSBD", b6))

    # BAGIAN 7 — Jembatan Web Semantik & Ringkasan Dataset Seeder
    b7 = _existing([
        "semantic/rdf/ontologi.ttl",
        "semantic/rdf/hospitals-sumut.ttl",
    ])
    groups.append(("7 — JEMBATAN WEB SEMANTIK & RINGKASAN DATASET SEEDER", b7))

    # Deduplikasi sambil menjaga urutan
    seen: set[str] = set()
    cleaned: list[tuple[str, list[str]]] = []
    for title, flist in groups:
        uniq = []
        for f in flist:
            if f not in seen:
                seen.add(f)
                uniq.append(f)
        if uniq:
            cleaned.append((title, uniq))
    return cleaned


def build_doctor_dataset_summary() -> str | None:
    """Bangun ringkasan otomatis dataset dokter asli hasil scraping tanpa mencetak seluruh file."""
    candidates = [
        ROOT / "backend/app/data/final_info_rs/dokter_asli_website_206.json",
        ROOT / "data/enrichment/final_info_rs/dokter_asli_website_206.json",
    ]
    found_path = next((p for p in candidates if p.is_file()), None)
    if not found_path:
        return None

    rel = found_path.relative_to(ROOT).as_posix()
    size_kb = found_path.stat().st_size / 1024.0
    try:
        payload = json.loads(found_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return f"Ringkasan dataset dokter ({rel}): gagal membaca JSON ({exc})."

    if not isinstance(payload, list):
        return f"Ringkasan dataset dokter ({rel}): format non-list ({size_kb:.1f} KB)."

    total_rs = len(payload)
    rs_with_docs = [x for x in payload if isinstance(x, dict) and x.get("dokter")]
    total_docs = sum(len(x.get("dokter") or []) for x in rs_with_docs)

    sample_obj = None
    for entry in rs_with_docs:
        docs = entry.get("dokter") or []
        if docs:
            sample_obj = {
                "rs_id": entry.get("rs_id"),
                "nama": entry.get("nama"),
                "website_resmi": entry.get("website_resmi"),
                "status_scrape": entry.get("status_scrape"),
                "jumlah_dokter_rs_ini": len(docs),
                "contoh_dokter_pertama": docs[0],
            }
            break

    lines = [
        f"\n{'=' * 80}",
        f"RINGKASAN OTOMATIS DATASET DOKTER ASLI: {rel}  |  UKURAN ASLI: {size_kb:.1f} KB  |  MODE: RINGKASAN",
        f"{'=' * 80}",
        f"- Lokasi file          : {rel}",
        f"- Total entri RS       : {total_rs} RS",
        f"- RS punya dokter asli : {len(rs_with_docs)} RS",
        f"- Total dokter asli    : {total_docs} dokter terverifikasi dari website resmi RS",
        "- Catatan hybrid seed  : Unit poliklinik yang belum memiliki jadwal dokter asli otomatis diisi",
        "                         oleh seeder cadangan deterministik (`backend/app/database/doctor_pool.py`).",
    ]
    if sample_obj is not None:
        lines.append("- Contoh 1 objek ringkas:")
        lines.append(json.dumps(sample_obj, indent=2, ensure_ascii=False))
    return "\n".join(lines) + "\n"


def detect_dynamic_architecture(all_files: list[str]) -> dict[str, str]:
    """Deteksi fakta arsitektur secara dinamis dari file aktual di repositori."""
    mig_files = sorted(
        f for f in all_files if f.startswith("database/migrations/") and f.endswith(".up.sql")
    )
    mig_names = [Path(f).name.removesuffix(".up.sql") for f in mig_files]
    mig_range = (
        f"{mig_names[0][:3]}..{mig_names[-1][:3]} ({len(mig_names)} migrasi up/down)"
        if mig_names
        else "tidak terdeteksi"
    )

    # Cek keberadaan RLS / Google Auth secara dinamis dari isi file
    has_rls = any(
        "ROW LEVEL SECURITY" in (ROOT / f).read_text(encoding="utf-8", errors="ignore").upper()
        for f in mig_files
    )
    auth_file = ROOT / "backend/app/routers/auth_pasien.py"
    has_google_auth = (
        auth_file.is_file()
        and "/auth/google" in auth_file.read_text(encoding="utf-8", errors="ignore")
    )
    has_doctor_pool = (ROOT / "backend/app/database/doctor_pool.py").is_file()
    has_admin_spa = (ROOT / "admin-ui/src/main.tsx").is_file()
    routers_count = sum(1 for f in all_files if f.startswith("backend/app/routers/"))

    return {
        "mig_list": ", ".join(mig_names) if mig_names else "-",
        "mig_range": mig_range,
        "has_rls": "Ya (Row-Level Security aktif)" if has_rls else "Tidak",
        "auth_mode": (
            "Autentikasi lokal (username/email + PBKDF2-SHA256) + Google Auth"
            if has_google_auth
            else "Autentikasi lokal murni (username/email + PBKDF2-SHA256, sesi Bearer token)"
        ),
        "seeder_mode": (
            "Hybrid Seeder (data asli Kemenkes/scraping prioritas utama + pool 720 nama dokter cadangan di doctor_pool.py)"
            if has_doctor_pool
            else "Seeder MSBD standar (seed_msbd.py)"
        ),
        "admin_ui_mode": (
            "SPA React/TS/Tailwind (`admin-ui/dist`) pada `/admin` dengan fallback `backend/app/templates/admin.html`"
            if has_admin_spa
            else "Template tunggal `backend/app/templates/admin.html`"
        ),
        "routers_count": str(routers_count),
    }


def build_tree(rel_paths: list[str], root_label: str) -> str:
    tree: dict = {}
    for p in sorted(rel_paths):
        parts = p.split("/")
        cur = tree
        for part in parts[:-1]:
            cur = cur.setdefault(part, {})
        cur[parts[-1]] = None

    lines = [f"{root_label}/"]

    def _walk(node: dict, prefix: str = "") -> None:
        keys = sorted(node.keys(), key=lambda k: (node[k] is None, k.lower()))
        for idx, k in enumerate(keys):
            last = idx == len(keys) - 1
            branch = "└── " if last else "├── "
            if node[k] is None:
                lines.append(f"{prefix}{branch}{k}")
            else:
                lines.append(f"{prefix}{branch}{k}/")
                _walk(node[k], prefix + ("    " if last else "│   "))

    _walk(tree)
    return "\n".join(lines)


def read_file_content(rel_path: str) -> tuple[str, int, float, str]:
    full = ROOT / rel_path
    size_kb = full.stat().st_size / 1024.0
    raw = full.read_text(encoding="utf-8", errors="replace")
    all_lines = raw.splitlines()
    total_lines = len(all_lines)

    limit = SAMPLE_LINE_LIMITS.get(rel_path)
    if limit is not None and total_lines > limit:
        snippet = "\n".join(all_lines[:limit])
        snippet += (
            f"\n\n# ... [DITAMPILKAN SAMPEL {limit} DARI {total_lines:,} BARIS "
            f"UNTUK MENGHEMAT KONTEKS; POLA ENTRI BERIKUTNYA IDENTIK] ..."
        )
        mode = f"SAMPEL ({limit}/{total_lines:,} baris)"
        return snippet, total_lines, size_kb, mode

    return raw.rstrip("\n"), total_lines, size_kb, "UTUH"


def generate_export(output_path: Path) -> None:
    groups = gather_ordered_files()
    all_files = [f for _, flist in groups for f in flist]
    arch = detect_dynamic_architecture(all_files)
    doctor_summary = build_doctor_dataset_summary()

    rendered_sections: list[str] = []
    total_lines_orig = 0
    full_count = 0
    sample_count = 0

    for section_title, flist in groups:
        rendered_sections.append(
            f"\n{'#' * 80}\n# BAGIAN {section_title}\n{'#' * 80}"
        )
        for rel in flist:
            content, line_count, size_kb, mode = read_file_content(rel)
            total_lines_orig += line_count
            if mode == "UTUH":
                full_count += 1
            else:
                sample_count += 1
            header = (
                f"\n{'=' * 80}\n"
                f"FILE: {rel}  |  UKURAN: {size_kb:.1f} KB  |  BARIS: {line_count:,}  |  MODE: {mode}\n"
                f"{'=' * 80}\n"
            )
            rendered_sections.append(header + content + "\n")

        # Tambahkan ringkasan otomatis dataset dokter pada akhir BAGIAN 7
        if section_title.startswith("7 —") and doctor_summary:
            rendered_sections.append(doctor_summary)

    body_text = "\n".join(rendered_sections)

    repo_url = _run_git(["remote", "get-url", "origin"])
    branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"])
    commit_hash = _run_git(["rev-parse", "HEAD"])
    commit_msg = _run_git(["log", "-1", "--pretty=%s"])
    main_hash = _run_git(["rev-parse", "main"])
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tree_str = build_tree(all_files, ROOT.name)

    prelim_header = (
        f"{'=' * 80}\n"
        f"CARISEHAT (K7) — MSBD FULL CONTEXT EXPORT UNTUK AI AGENT & PRESENTASI\n"
        f"{'=' * 80}\n"
        f"Waktu Export    : {generated_at}\n"
        f"Migrasi SQL     : {arch['mig_range']} [{arch['mig_list']}]\n"
        f"Cakupan         : Arsitektur MSBD PostgreSQL 17 (Skema, seluruh migrasi SQL dinamis,\n"
        f"                  ORM/seeder/router/service inti, Panel Admin MSBD, Portal Pasien MSBD,\n"
        f"                  script backup/restore, pengujian MSBD/keamanan, dokumentasi inti,\n"
        f"                  serta jembatan Web Semantik Polyglot rs_id <-> Fuseki).\n"
        f"Dikecualikan    : .env & rahasia, .git/, node_modules/, frontend/dist/, admin-ui/dist/,\n"
        f"                  media/biner, dump massal data/ & backend/app/data/, semantic/backups/,\n"
        f"                  boilerplate template admin-ui (components/ui, demo apps/chats/tasks,\n"
        f"                  settings/errors/forgot-password/otp/sign-up), modul semantik murni\n"
        f"                  (chatbot, dbpedia, fuzzy_search, sirs, enrichment), serta file *Context*.txt.\n"
        f"Jumlah File     : {len(all_files)} file ({full_count} UTUH, {sample_count} SAMPEL)\n"
        f"Total Baris Asli: {total_lines_orig:,} baris\n"
    )

    meta_block = (
        f"\n--- METADATA REPOSITORI & ARSITEKTUR TERKINI ---\n"
        f"1. Repositori Git:\n"
        f"   - Repository URL : {repo_url}\n"
        f"   - Active Branch  : {branch}\n"
        f"   - Commit Hash    : {commit_hash}\n"
        f"     (Message: \"{commit_msg}\")\n"
        f"   - Branch main    : {main_hash}\n\n"
        f"2. Ringkasan Arsitektur Terdeteksi Otomatis:\n"
        f"   - Polyglot Persistence : Data deskriptif 206 RS Sumut di Apache Jena Fuseki (RDF)\n"
        f"                            terhubung ke PostgreSQL 17 via kunci federasi rs_id (rs-001..rs-206).\n"
        f"   - Relational MSBD      : PostgreSQL 17 + SQLAlchemy 2.0 + migrasi SQL {arch['mig_range']}.\n"
        f"                            Row-Level Security (RLS): {arch['has_rls']}.\n"
        f"                            Router MSBD disertakan: {arch['routers_count']} modul.\n"
        f"   - Autentikasi Pasien   : {arch['auth_mode']}.\n"
        f"   - Seeder Jadwal Dokter : {arch['seeder_mode']}.\n"
        f"   - Panel Operasional    : {arch['admin_ui_mode']}.\n\n"
        f"--- POHON STRUKTUR FOLDER ({len(all_files)} FILE) ---\n"
        f"{tree_str}\n\n"
        f"--- ISI LENGKAP KODE, SKEMA SQL, JEMBATAN SEMANTIK & DOKUMENTASI MSBD ---\n"
    )

    full_text_prelim = prelim_header + meta_block + body_text
    est_tokens = len(full_text_prelim) // 4
    size_kb_est = len(full_text_prelim.encode("utf-8")) / 1024.0
    final_header = (
        prelim_header
        + f"Ukuran Output   : ~{size_kb_est:.1f} KB\n"
        + f"Estimasi Token  : ~{est_tokens:,} token\n"
    )
    final_text = final_header + meta_block + body_text

    output_path.write_text(final_text, encoding="utf-8")
    actual_kb = output_path.stat().st_size / 1024.0
    print(f"BERHASIL: {output_path}")
    print(f"Jumlah file   : {len(all_files)} ({full_count} UTUH, {sample_count} SAMPEL)")
    print(f"Total baris   : {total_lines_orig:,}")
    print(f"Ukuran output : {actual_kb:.1f} KB")
    print(f"Estimasi token: ~{len(final_text) // 4:,} token")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export konteks lengkap MSBD proyek CariSehat (K7)."
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Path file output .txt (default: CariSehat_MSBD_Full_Context.txt di root proyek)",
    )
    args = parser.parse_args()
    generate_export(args.output)


if __name__ == "__main__":
    main()
