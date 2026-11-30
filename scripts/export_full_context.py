#!/usr/bin/env python3
"""
Export seluruh konteks proyek CariSehat (K7) ke dalam satu file teks terstruktur
(CariSehat_Full_Context.txt) agar mudah dibaca dan dipahami secara menyeluruh
oleh AI agent lain (MSBD, Semantik/RDF, Backend FastAPI, Frontend React/Vite,
Panel Admin, Infrastruktur Docker, Scripts, Tests, dan Dokumentasi Inti).

Pemakaian:
    python scripts/export_full_context.py
    python scripts/export_full_context.py --output CariSehat_Full_Context.txt
"""
from __future__ import annotations

import argparse
import os
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "CariSehat_Full_Context.txt"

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
    "CariSehat_Full_Context.txt",
}

SKIP_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg",
    ".pdf", ".zip", ".gz", ".tar", ".pyc", ".pyo",
    ".woff", ".woff2", ".ttf", ".eot", ".mp3", ".mp4", ".wav",
    ".db", ".sqlite", ".sqlite3", ".dump",
}

# File data RDF berukuran besar ditampilkan sebagai sampel agar struktur triple/URI/predikat
# terbaca jelas tanpa membuang puluhan ribu token pada entri RS yang repetitif.
SAMPLE_LINE_LIMITS: dict[str, int] = {
    "semantic/rdf/hospitals-sumut.ttl": 110,
    "semantic/rdf/hospital-websites.ttl": 50,
    "Kelompok7_CariSehat_KomB_Revisi.rdf": 120,
}

# Daftar file dokumentasi inti di folder docs/
CORE_DOCS = [
    "docs/PHASE1D_ROLLOUT_PLAN.md",
    "docs/CODEX_ASTRA_PHASE1E_HANDOFF.md",
    "docs/CARISEHAT_SEMANTIC_FINAL_FREEZE.md",
    "docs/SPARQL_SECURITY_FINAL_REPORT.md",
    "docs/SIRS_FINALIZATION_REPORT.md",
    "docs/CARISEHAT_2_FEATURES_REPORT.md",
]


def _run_git(args: list[str]) -> str:
    try:
        out = subprocess.check_output(
            ["git", *args], cwd=str(ROOT), stderr=subprocess.DEVNULL, text=True
        )
        return out.strip()
    except Exception:
        return "-"


def _collect_dir(rel_dir: str, *, recursive: bool = True, exclude_subdirs: set[str] | None = None, allowed_exts: set[str] | None = None) -> list[str]:
    base = ROOT / rel_dir
    if not base.is_dir():
        return []
    ex = SKIP_DIRS | (exclude_subdirs or set())
    found: list[str] = []
    if recursive:
        for root, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in ex)
            for fname in sorted(files):
                if fname in SKIP_FILENAMES:
                    continue
                ext = Path(fname).suffix.lower()
                if ext in SKIP_EXTS:
                    continue
                if allowed_exts is not None and ext not in allowed_exts:
                    continue
                p = Path(root) / fname
                found.append(p.relative_to(ROOT).as_posix())
    else:
        for item in sorted(base.iterdir()):
            if not item.is_file():
                continue
            if item.name in SKIP_FILENAMES:
                continue
            ext = item.suffix.lower()
            if ext in SKIP_EXTS:
                continue
            if allowed_exts is not None and ext not in allowed_exts:
                continue
            found.append(item.relative_to(ROOT).as_posix())
    return found


def gather_ordered_files() -> list[tuple[str, list[str]]]:
    """Mengelompokkan seluruh file penting proyek secara logis per lapisan arsitektur."""
    groups: list[tuple[str, list[str]]] = []

    # 1. Konfigurasi Root & Infrastruktur Docker
    root_files = [
        p for p in [
            "README.md",
            "docker-compose.yml",
            ".env.example",
            "fuseki/Dockerfile",
            "backend/Dockerfile",
            "backend/requirements.txt",
        ]
        if (ROOT / p).is_file()
    ]
    groups.append(("1. INFRASTRUKTUR, DOCKER & KONFIGURASI ROOT", root_files))

    # 2. Manajemen Sistem Basis Data (SQL Schema & Migrasi 001..005)
    db_files = []
    if (ROOT / "database/schema.sql").is_file():
        db_files.append("database/schema.sql")
    db_files.extend(_collect_dir("database/migrations", recursive=False, allowed_exts={".sql"}))
    groups.append(("2. MANAJEMEN SISTEM BASIS DATA (SCHEMA & MIGRASI SQL)", db_files))

    # 3. Semantik & Ontologi (RDF / Turtle / OWL)
    sem_files = [
        p for p in [
            "semantic/rdf/ontologi.ttl",
            "semantic/rdf/hospitals-sumut.ttl",
            "semantic/rdf/hospital-websites.ttl",
            "Kelompok7_CariSehat_KomB_Revisi.rdf",
        ]
        if (ROOT / p).is_file()
    ]
    groups.append(("3. WEB SEMANTIK, ONTOLOGI & SAMPEL DATASET RDF", sem_files))

    # 4. Backend FastAPI (Database Layer, Config, Services, Routers, Panel Admin)
    be_core = [p for p in ["backend/app/config.py", "backend/app/main.py"] if (ROOT / p).is_file()]
    be_db = _collect_dir("backend/app/database", recursive=True, allowed_exts={".py"})
    be_services = _collect_dir("backend/app/services", recursive=True, allowed_exts={".py"})
    be_routers = _collect_dir("backend/app/routers", recursive=True, allowed_exts={".py"})
    be_templates = _collect_dir("backend/app/templates", recursive=True, allowed_exts={".html", ".css", ".js"})
    groups.append((
        "4. BACKEND FASTAPI (CONFIG, ORM, SERVICES, ROUTERS & PANEL ADMIN)",
        be_core + be_db + be_services + be_routers + be_templates,
    ))

    # 5. Frontend Portal Pasien (React/Vite)
    fe_cfg = [
        p for p in [
            "frontend/package.json",
            "frontend/vite.config.js",
            "frontend/tailwind.config.js",
            "frontend/postcss.config.js",
            "frontend/index.html",
        ]
        if (ROOT / p).is_file()
    ]
    fe_src = _collect_dir(
        "frontend/src",
        recursive=True,
        allowed_exts={".js", ".jsx", ".ts", ".tsx", ".css"},
    )
    groups.append(("5. FRONTEND PORTAL PASIEN (REACT / VITE / TAILWIND UI/UX)", fe_cfg + fe_src))

    # 6. Panel Operasional Admin SPA (admin-ui: React + TypeScript + TanStack Router + Tailwind)
    adm_cfg = [
        p for p in [
            "admin-ui/package.json",
            "admin-ui/vite.config.ts",
            "admin-ui/index.html",
            "admin-ui/components.json",
            "admin-ui/src/main.tsx",
        ]
        if (ROOT / p).is_file()
    ]
    adm_core_dirs = [
        "admin-ui/src/styles",
        "admin-ui/src/config",
        "admin-ui/src/lib",
        "admin-ui/src/stores",
        "admin-ui/src/context",
        "admin-ui/src/hooks",
        "admin-ui/src/routes",
        "admin-ui/src/components/layout",
    ]
    adm_src: list[str] = []
    for d in adm_core_dirs:
        adm_src.extend(_collect_dir(d, recursive=True, allowed_exts={".ts", ".tsx", ".css"}))

    # Komponen kustom admin-ui (kecualikan 30 primitive shadcn ui/ & *.test.tsx)
    for p in _collect_dir("admin-ui/src/components", recursive=False, allowed_exts={".ts", ".tsx"}):
        if not p.endswith((".test.ts", ".test.tsx")):
            adm_src.append(p)

    # Fitur operasional CariSehat di admin-ui/src/features (kecualikan demo bawaan template)
    adm_features = [
        "dashboard", "booking", "kuota", "jadwal", "reservasi",
        "poliklinik", "ulasan", "users", "audit", "auth", "errors", "settings",
    ]
    for feat in adm_features:
        for p in _collect_dir(f"admin-ui/src/features/{feat}", recursive=True, allowed_exts={".ts", ".tsx", ".css"}):
            if not p.endswith((".test.ts", ".test.tsx")):
                adm_src.append(p)

    if adm_cfg or adm_src:
        groups.append(("6. PANEL OPERASIONAL ADMIN SPA (admin-ui: REACT / TS / SHADCN)", adm_cfg + adm_src))

    # 7. Pengujian & Script Operasional (Backup/Restore, Integrasi, Race Condition)
    ops_scripts = [
        p for p in [
            "scripts/backup_db.sh",
            "scripts/backup_db.ps1",
            "scripts/restore_db.sh",
        ]
        if (ROOT / p).is_file()
    ]
    be_tests = _collect_dir("backend/tests", recursive=True, allowed_exts={".py"})
    root_tests = _collect_dir("tests", recursive=False, allowed_exts={".py", ".js", ".cjs"})
    groups.append(("7. SCRIPT OPERASIONAL (BACKUP/RESTORE) & PENGUJIAN", ops_scripts + be_tests + root_tests))

    # 8. Dokumentasi Teknis & Laporan Arsitektur Inti
    doc_files = [p for p in CORE_DOCS if (ROOT / p).is_file()]
    groups.append(("8. DOKUMENTASI TEKNIS & LAPORAN ARSITEKTUR", doc_files))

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


def build_tree(rel_paths: list[str], root_label: str) -> str:
    tree: dict = {}
    for p in sorted(rel_paths):
        parts = p.split("/")
        cur = tree
        for part in parts[:-1]:
            cur = cur.setdefault(part, {})
        cur[parts[-1]] = None

    lines = [f"{root_label}/"]

    def _walk(node: dict, prefix: str = ""):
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
        f"CARISEHAT (K7) — FULL PROJECT CONTEXT EXPORT UNTUK AI AGENT\n"
        f"{'=' * 80}\n"
        f"Waktu Export    : {generated_at}\n"
        f"Cakupan         : Arsitektur Lengkap Polyglot CariSehat (PostgreSQL 17 MSBD,\n"
        f"                  Migrasi 001-005, Apache Jena Fuseki / RDF / Ontologi, FastAPI\n"
        f"                  Backend, Panel Operasional Admin SPA admin-ui/ + fallback\n"
        f"                  admin.html, Frontend React/Vite/Tailwind Portal Pasien,\n"
        f"                  Google Auth, Script Backup/Restore, Pengujian, dan Dok Inti).\n"
        f"Dikecualikan    : .env (kredensial), node_modules/, frontend/dist/, admin-ui/dist/,\n"
        f"                  admin-ui/src/components/ui/ (shadcn primitives) & demo bawaan\n"
        f"                  template (apps/chats/tasks), data/ & backend/app/data/ (dump\n"
        f"                  CSV/JSON massal), semantic/backups/, services-reviewed.ttl,\n"
        f"                  .git/, dan media/biner.\n"
        f"Jumlah File     : {len(all_files)} file ({full_count} UTUH, {sample_count} SAMPEL RDF)\n"
        f"Total Baris Asli: {total_lines_orig:,} baris\n"
    )

    meta_block = (
        f"\n--- METADATA REPOSITORI & ARSITEKTUR ---\n"
        f"1. Repositori Git:\n"
        f"   - Repository URL : {repo_url}\n"
        f"   - Active Branch  : {branch}\n"
        f"   - Commit Hash    : {commit_hash}\n"
        f"     (Message: \"{commit_msg}\")\n"
        f"   - Branch main    : {main_hash}\n\n"
        f"2. Ringkasan Stack & Prinsip Arsitektur:\n"
        f"   - Polyglot Persistence : Data deskriptif 206 RS Sumut (nama, kelas, layanan,\n"
        f"                            koordinat, BPJS) bersumber dari Apache Jena Fuseki (RDF)\n"
        f"                            dengan rs_id (rs-001..rs-206) sebagai kunci federasi.\n"
        f"   - Relational MSBD      : PostgreSQL 17 + SQLAlchemy 2.0 + migrasi SQL idempotent\n"
        f"                            001..005 (booking kamar, kuota, poliklinik 3NF, jadwal,\n"
        f"                            reservasi & antrean atomik, akun pasien + Google Auth,\n"
        f"                            favorit, ulasan, RBAC admin, audit_log + 1-click rollback).\n"
        f"   - Backend & Panel Admin: FastAPI (port 8000) menyajikan API publik/pasien/admin,\n"
        f"                            endpoint semantik, SPA Panel Operasional admin-ui/dist\n"
        f"                            (Clinical Command Center berbasis React/TS/TanStack Router)\n"
        f"                            pada /admin (dengan fallback admin.html), serta SPA Portal\n"
        f"                            Pasien (frontend/dist) pada /.\n"
        f"   - Frontend Portal      : React + Vite + Tailwind CSS (tema hijau medis --toba #0F766E),\n"
        f"                            Leaflet peta & rute, Radar Darurat IGD, Cek E-Ticket QR,\n"
        f"                            Perbandingan RS, Peringkat RS, Dashboard Pasien & Google Sign-In.\n\n"
        f"--- STRUKTUR FILE YANG DISERTAKAN ({len(all_files)} FILE) ---\n"
        f"{tree_str}\n\n"
        f"--- ISI LENGKAP KODE, SKEMA SQL, SEMANTIK, UI/UX & DOKUMENTASI ---\n"
    )

    full_text_prelim = prelim_header + meta_block + body_text
    est_tokens = len(full_text_prelim) // 4
    final_header = prelim_header + f"Estimasi Token  : ~{est_tokens:,} token (~{len(full_text_prelim)/1024:.1f} KB)\n"
    final_text = final_header + meta_block + body_text

    output_path.write_text(final_text, encoding="utf-8")
    print(f"BERHASIL: {output_path}")
    print(f"Jumlah file   : {len(all_files)} ({full_count} UTUH, {sample_count} SAMPEL)")
    print(f"Total baris   : {total_lines_orig:,}")
    print(f"Ukuran output : {output_path.stat().st_size / 1024:.1f} KB")
    print(f"Estimasi token: ~{est_tokens:,} token")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export konteks lengkap proyek CariSehat (K7).")
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Path file output .txt (default: CariSehat_Full_Context.txt di root proyek)",
    )
    args = parser.parse_args()
    generate_export(args.output)


if __name__ == "__main__":
    main()
