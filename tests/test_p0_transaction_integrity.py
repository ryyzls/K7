"""
P0 Transaction Integrity & Audit Rollback Test Suite.

Supports two execution modes:
1. Unit / Isolated Mock Mode (default, no live PostgreSQL required):
   Verifies authorization, scope checks, locking calls, capacity checks,
   HTTP 403/409/422 status codes, and rollback atomicity in backend/app/routers/admin.py.
2. Live Isolated PostgreSQL Mode (set P0_LIVE_PG_URL or P0_API_BASE_URL):
   Runs against an isolated PostgreSQL test database (never main DB) to verify
   real advisory locks, concurrent race conditions, sp_buat_booking,
   sp_buat_reservasi_poliklinik, audit_log triggers, and /api/health + Fuseki 206 RS.
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import threading
import unittest
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

# Support running from repo root (./backend) or inside container (/code)
_ROOT = Path(__file__).resolve().parents[1]
_BACKEND = _ROOT / "backend"
if _BACKEND.is_dir() and str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))
elif str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from fastapi import HTTPException  # noqa: E402
from sqlalchemy import create_engine, text as sa_text  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.routers import admin as admin_router  # noqa: E402


class _FakeResult:
    def __init__(self, *, scalar=None, first=None, all_rows=None, rowcount=1):
        self._scalar = scalar
        self._first = first
        self._all_rows = all_rows or []
        self.rowcount = rowcount

    def scalar_one(self):
        return self._scalar

    def scalar_one_or_none(self):
        return self._scalar

    def first(self):
        return self._first

    def fetchall(self):
        return self._all_rows

    def mappings(self):
        return self


class _FakeSession:
    """Minimal SQLAlchemy Session stub recording SQL calls & transaction lifecycle."""

    def __init__(self, handler, get_obj=None):
        self.handler = handler
        self._get_obj = get_obj
        self.calls: list[tuple[str, dict]] = []
        self.committed = 0
        self.rolled_back = 0

    def get(self, model, pk):
        return self._get_obj

    def execute(self, stmt, params=None):
        sql = str(stmt)
        p = dict(params or {})
        self.calls.append((sql, p))
        return self.handler(sql, p, self.calls)

    def commit(self):
        self.committed += 1

    def rollback(self):
        self.rolled_back += 1


def _admin_user(scoped_rs_id: str = "", perms: list[str] | None = None) -> dict:
    return {
        "id": 1,
        "username": "tester",
        "role": "operator_rs" if scoped_rs_id else "superadmin",
        "scoped_rs_id": scoped_rs_id,
        "permissions": perms
        or [
            "booking.write",
            "kuota.write",
            "jadwal.write",
            "reservasi.write",
            "poliklinik.write",
            "ulasan.moderate",
            "audit.read",
            "user.manage",
        ],
    }


class TestP0UnitIntegrity(unittest.TestCase):
    """Deterministic unit tests for P0 fixes in app.routers.admin."""

    def test_01_room_quota_reduction_below_active_bookings_rejected_409(self):
        def handler(sql, params, calls):
            if "pg_advisory_xact_lock" in sql:
                return _FakeResult()
            if "FROM booking_kamar" in sql:
                return _FakeResult(scalar=3)
            return _FakeResult()

        db = _FakeSession(handler)
        body = admin_router.KuotaIn(rs_id="RS001", jenis_kamar="VIP", kapasitas=2)
        with patch.object(admin_router, "_need_rs", return_value="RS001"):
            with self.assertRaises(HTTPException) as ctx:
                admin_router.upsert_kuota(body=body, user=_admin_user(), db=db)

        self.assertEqual(ctx.exception.status_code, 409)
        self.assertEqual(db.rolled_back, 1)
        self.assertEqual(db.committed, 0)
        self.assertTrue(any("pg_advisory_xact_lock" in sql for sql, _ in db.calls))

    def test_02_room_quota_valid_reduction_succeeds(self):
        def handler(sql, params, calls):
            if "pg_advisory_xact_lock" in sql:
                return _FakeResult()
            if "FROM booking_kamar" in sql:
                return _FakeResult(scalar=2)
            return _FakeResult()

        db = _FakeSession(handler)
        body = admin_router.KuotaIn(rs_id="RS001", jenis_kamar="VIP", kapasitas=2)
        with patch.object(admin_router, "_need_rs", return_value="RS001"):
            res = admin_router.upsert_kuota(body=body, user=_admin_user(), db=db)

        self.assertIn("message", res)
        self.assertEqual(db.committed, 1)
        self.assertEqual(db.rolled_back, 0)

    def test_03_poliklinik_and_jadwal_quota_reduction_below_active_rejected_409(self):
        def poli_handler(sql, params, calls):
            if "pg_advisory_xact_lock" in sql:
                return _FakeResult()
            if "FROM reservasi_konsultasi r" in sql and "GROUP BY" in sql:
                return _FakeResult(scalar=5)
            return _FakeResult()

        fake_poli = SimpleNamespace(
            id=10, rs_id="RS001", kode_poli="ANAK", nama_poli="Poli Anak",
            spesialisasi="Anak", lokasi_ruangan=None, jam_operasional=None,
            kuota_harian=20, aktif=True,
        )
        db_poli = _FakeSession(poli_handler, get_obj=fake_poli)
        poli_body = admin_router.PoliklinikIn(
            rs_id="RS001", kode_poli="ANAK", nama_poli="Poli Anak",
            spesialisasi="Anak", kuota_harian=4, aktif=True,
        )
        with patch.object(admin_router, "_need_rs", return_value="RS001"):
            with self.assertRaises(HTTPException) as ctx1:
                admin_router.update_poliklinik_admin(pid=10, body=poli_body, user=_admin_user(), db=db_poli)
        self.assertEqual(ctx1.exception.status_code, 409)
        self.assertEqual(db_poli.rolled_back, 1)

        def jadwal_handler(sql, params, calls):
            if "FROM jadwal_konsultasi WHERE id = :id FOR UPDATE" in sql:
                return _FakeResult(first={"id": 20, "rs_id": "RS001"})
            if "pg_advisory_xact_lock" in sql:
                return _FakeResult()
            if "FROM reservasi_konsultasi" in sql and "GROUP BY" in sql:
                return _FakeResult(scalar=6)
            return _FakeResult()

        db_jadwal = _FakeSession(jadwal_handler)
        jadwal_body = admin_router.JadwalIn(
            rs_id="RS001",
            nama_dokter="dr. Test",
            spesialisasi="Anak",
            hari=1,
            jam_mulai=datetime.time(8, 0),
            jam_selesai=datetime.time(12, 0),
            kuota_per_sesi=5,
            aktif=True,
        )
        with patch.object(admin_router, "_need_rs", return_value="RS001"):
            with self.assertRaises(HTTPException) as ctx2:
                admin_router.update_jadwal(jid=20, body=jadwal_body, user=_admin_user(), db=db_jadwal)
        self.assertEqual(ctx2.exception.status_code, 409)
        self.assertEqual(db_jadwal.rolled_back, 1)

    def test_04_reactivate_cancelled_booking_when_full_rejected_409(self):
        def handler(sql, params, calls):
            if "FROM booking_kamar WHERE id" in sql:
                return _FakeResult(
                    first={
                        "id": 99,
                        "kode_rs": "RS001",
                        "jenis_kamar": "Kelas 1",
                        "tanggal_masuk": datetime.date(2026, 12, 1),
                        "tanggal_keluar": datetime.date(2026, 12, 2),
                        "status": "dibatalkan",
                    }
                )
            if "pg_advisory_xact_lock" in sql:
                return _FakeResult()
            if "fn_sisa_kamar" in sql:
                return _FakeResult(scalar=0)
            return _FakeResult()

        db = _FakeSession(handler)
        with self.assertRaises(HTTPException) as ctx:
            admin_router.update_booking(
                bid=99,
                body=admin_router.BookingPatch(status="dikonfirmasi"),
                user=_admin_user(),
                db=db,
            )
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertEqual(db.rolled_back, 1)
        self.assertTrue(any("pg_advisory_xact_lock" in sql for sql, _ in db.calls))

    def test_05_reactivate_cancelled_booking_when_available_succeeds(self):
        def handler(sql, params, calls):
            if "FROM booking_kamar WHERE id" in sql:
                return _FakeResult(
                    first={
                        "id": 99,
                        "kode_booking": "BK-99",
                        "kode_rs": "RS001",
                        "nama_pasien": "Budi",
                        "no_telp": "08123",
                        "catatan": None,
                        "jenis_kamar": "Kelas 1",
                        "tanggal_masuk": datetime.date(2026, 12, 1),
                        "tanggal_keluar": datetime.date(2026, 12, 2),
                        "status": "dibatalkan",
                    }
                )
            if "FROM booking_kamar" in sql and "WHERE id = :id" in sql:
                return _FakeResult(
                    first={
                        "id": 99,
                        "kode_booking": "BK-99",
                        "kode_rs": "RS001",
                        "nama_pasien": "Budi",
                        "no_telp": "08123",
                        "catatan": None,
                        "jenis_kamar": "Kelas 1",
                        "tanggal_masuk": datetime.date(2026, 12, 1),
                        "tanggal_keluar": datetime.date(2026, 12, 2),
                        "status": "dikonfirmasi",
                    }
                )
            if "pg_advisory_xact_lock" in sql:
                return _FakeResult()
            if "fn_sisa_kamar" in sql:
                return _FakeResult(scalar=1)
            return _FakeResult()

        db = _FakeSession(handler)
        with patch.object(admin_router, "get_booking", return_value={"id": 99, "status": "dikonfirmasi"}):
            res = admin_router.update_booking(
                bid=99,
                body=admin_router.BookingPatch(status="dikonfirmasi"),
                user=_admin_user(),
                db=db,
            )
        self.assertEqual(res["status"], "dikonfirmasi")
        self.assertEqual(db.committed, 1)

    def test_06_reactivate_cancelled_reservasi_when_full_rejected_409_and_available_succeeds(self):
        def make_handler(occupied_count: int):
            def handler(sql, params, calls):
                if "FROM reservasi_konsultasi WHERE id = :id FOR UPDATE" in sql:
                    return _FakeResult(
                        first={
                            "id": 55,
                            "jadwal_id": 7,
                            "tanggal": datetime.date(2026, 12, 5),
                            "status": "dibatalkan",
                            "rs_id": "RS001",
                        }
                    )
                if "pg_advisory_xact_lock" in sql:
                    return _FakeResult()
                if "FROM jadwal_konsultasi WHERE id = :id" in sql:
                    return _FakeResult(first={"id": 7, "poliklinik_id": 2, "kuota_per_sesi": 3, "aktif": True})
                if "SELECT kuota_harian FROM poliklinik" in sql:
                    return _FakeResult(scalar=10)
                if "COUNT(*)" in sql:
                    return _FakeResult(scalar=occupied_count)
                return _FakeResult()
            return handler

        db_full = _FakeSession(make_handler(3))
        with self.assertRaises(HTTPException) as ctx:
            admin_router.update_reservasi(
                rid=55,
                body=admin_router.ReservasiPatch(status="menunggu"),
                user=_admin_user(),
                db=db_full,
            )
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertEqual(db_full.rolled_back, 1)

        db_ok = _FakeSession(make_handler(2))
        res = admin_router.update_reservasi(
            rid=55,
            body=admin_router.ReservasiPatch(status="menunggu"),
            user=_admin_user(),
            db=db_ok,
        )
        self.assertIn("message", res)
        self.assertEqual(db_ok.committed, 1)

    def test_07_rollback_cross_rs_operator_rejected_403(self):
        def handler(sql, params, calls):
            if "FROM audit_log" in sql:
                return _FakeResult(
                    first={
                        "id": 101,
                        "aksi": "UPDATE",
                        "tabel": "booking_kamar",
                        "record_id": "99",
                        "data_lama": json.dumps({"id": 99, "kode_rs": "RS002", "status": "dikonfirmasi"}),
                        "data_baru": json.dumps({"id": 99, "kode_rs": "RS002", "status": "dibatalkan"}),
                    }
                )
            return _FakeResult()

        db = _FakeSession(handler)
        operator = _admin_user(scoped_rs_id="RS001")
        with self.assertRaises(HTTPException) as ctx:
            admin_router.rollback_audit_entry(audit_id=101, user=operator, db=db)

        self.assertEqual(ctx.exception.status_code, 403)
        self.assertEqual(db.rolled_back, 1)
        self.assertEqual(db.committed, 0)

    def test_08_rollback_causing_overbooking_rejected_409_and_valid_succeeds(self):
        def make_handler(sisa: int):
            def handler(sql, params, calls):
                if "FROM audit_log" in sql:
                    return _FakeResult(
                        first={
                            "id": 202,
                            "aksi": "UPDATE",
                            "tabel": "booking_kamar",
                            "record_id": "99",
                            "data_lama": json.dumps(
                                {
                                    "id": 99,
                                    "kode_rs": "RS001",
                                    "jenis_kamar": "VIP",
                                    "tanggal_masuk": "2026-12-10",
                                    "tanggal_keluar": "2026-12-11",
                                    "status": "dikonfirmasi",
                                }
                            ),
                            "data_baru": json.dumps({"id": 99, "kode_rs": "RS001", "status": "dibatalkan"}),
                        }
                    )
                if "information_schema.columns" in sql:
                    return _FakeResult(all_rows=[("id",), ("kode_rs",), ("jenis_kamar",), ("tanggal_masuk",), ("tanggal_keluar",), ("status",)])
                if "SELECT 1 FROM booking_kamar WHERE id = :pk_id FOR UPDATE" in sql:
                    return _FakeResult(first=(1,))
                if "pg_advisory_xact_lock" in sql:
                    return _FakeResult()
                if "fn_sisa_kamar" in sql:
                    return _FakeResult(scalar=sisa)
                return _FakeResult(rowcount=1)
            return handler

        db_full = _FakeSession(make_handler(0))
        with self.assertRaises(HTTPException) as ctx:
            admin_router.rollback_audit_entry(audit_id=202, user=_admin_user(scoped_rs_id="RS001"), db=db_full)
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertEqual(db_full.rolled_back, 1)
        self.assertEqual(db_full.committed, 0)

        db_ok = _FakeSession(make_handler(1))
        res = admin_router.rollback_audit_entry(audit_id=202, user=_admin_user(scoped_rs_id="RS001"), db=db_ok)
        self.assertTrue(res["ok"])
        self.assertEqual(db_ok.committed, 1)

    def test_09_rollback_referential_integrity_error_maps_409(self):
        def handler(sql, params, calls):
            if "FROM audit_log" in sql:
                return _FakeResult(
                    first={
                        "id": 303,
                        "aksi": "INSERT",
                        "tabel": "poliklinik",
                        "record_id": "10",
                        "data_lama": None,
                        "data_baru": json.dumps({"id": 10, "rs_id": "RS001", "nama_poli": "Poli Umum"}),
                    }
                )
            if "information_schema.columns" in sql:
                return _FakeResult(all_rows=[("id",), ("rs_id",), ("nama_poli",)])
            if "DELETE FROM poliklinik" in sql:
                raise IntegrityError("DELETE", {}, Exception("violates foreign key constraint"))
            return _FakeResult()

        db = _FakeSession(handler)
        with self.assertRaises(HTTPException) as ctx:
            admin_router.rollback_audit_entry(audit_id=303, user=_admin_user(scoped_rs_id="RS001"), db=db)
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertEqual(db.rolled_back, 1)
        self.assertEqual(db.committed, 0)


@unittest.skipUnless(os.getenv("P0_LIVE_PG_URL"), "Set P0_LIVE_PG_URL to run live PostgreSQL isolated tests")
class TestP0LivePostgres(unittest.TestCase):
    """Live isolated PostgreSQL verification (requires P0_LIVE_PG_URL pointing to isolated test DB)."""

    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(os.environ["P0_LIVE_PG_URL"], pool_size=8, max_overflow=4)
        cls.SessionLocal = sessionmaker(bind=cls.engine)

        with cls.engine.begin() as conn:
            sp_count = conn.execute(
                sa_text("SELECT COUNT(*) FROM pg_proc WHERE proname IN ('sp_buat_booking', 'sp_buat_reservasi_poliklinik')")
            ).scalar_one()
            if sp_count < 2:
                raise RuntimeError("Isolated test DB missing sp_buat_booking / sp_buat_reservasi_poliklinik")
            rows = conn.execute(sa_text("SELECT DISTINCT rs_id FROM poliklinik ORDER BY rs_id LIMIT 2")).fetchall()
            if len(rows) >= 2:
                cls.rs1, cls.rs2 = rows[0][0], rows[1][0]
            else:
                base = os.getenv("P0_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
                with urllib.request.urlopen(f"{base}/api/hospitals?limit=2", timeout=5) as resp:
                    items = json.loads(resp.read().decode("utf-8")).get("items", [])
                if len(items) < 2:
                    raise RuntimeError("Need at least 2 hospitals from /api/hospitals for live tests")
                cls.rs1, cls.rs2 = items[0]["id"], items[1]["id"]

    def _next_date_for_isodow(self, isodow: int, days_ahead: int = 30) -> datetime.date:
        d = datetime.date.today() + datetime.timedelta(days=days_ahead)
        while d.isoweekday() != isodow:
            d += datetime.timedelta(days=1)
        return d

    def _reset_room_test_rows(self, rs_id: str, jenis: str, t1: datetime.date, t2: datetime.date, orig_cap: int = 5):
        with self.engine.begin() as conn:
            conn.execute(
                sa_text("DELETE FROM booking_kamar WHERE kode_rs = :rs AND tanggal_masuk >= :t1"),
                {"rs": rs_id, "t1": t1},
            )
            conn.execute(
                sa_text(
                    "INSERT INTO kuota_kamar (rs_id, jenis_kamar, kapasitas) VALUES (:rs, :jk, :cap) "
                    "ON CONFLICT (rs_id, jenis_kamar) DO UPDATE SET kapasitas = EXCLUDED.kapasitas"
                ),
                {"rs": rs_id, "jk": jenis, "cap": orig_cap},
            )

    def test_live_01_room_quota_drop_rejected_and_valid_succeeds(self):
        rs_id, jenis = self.rs1, "VIP"
        t1 = datetime.date.today() + datetime.timedelta(days=90)
        t2 = t1 + datetime.timedelta(days=2)
        self._reset_room_test_rows(rs_id, jenis, t1, t2, orig_cap=3)

        try:
            with self.SessionLocal() as s:
                for i in range(2):
                    s.execute(
                        sa_text("SELECT sp_buat_booking(:kode, :rs, :n, :t, :t1, :t2, :jk, NULL)"),
                        {"kode": f"BK-P0-Q-{i}", "rs": rs_id, "n": f"P0 Uji {i}", "t": "08111", "t1": t1, "t2": t2, "jk": jenis},
                    )
                s.commit()

            with self.SessionLocal() as s:
                with self.assertRaises(HTTPException) as ctx:
                    admin_router.upsert_kuota(
                        body=admin_router.KuotaIn(rs_id=rs_id, jenis_kamar=jenis, kapasitas=1),
                        user=_admin_user(),
                        db=s,
                    )
                self.assertEqual(ctx.exception.status_code, 409)

            with self.SessionLocal() as s:
                res = admin_router.upsert_kuota(
                    body=admin_router.KuotaIn(rs_id=rs_id, jenis_kamar=jenis, kapasitas=2),
                    user=_admin_user(),
                    db=s,
                )
                self.assertIn("message", res)
        finally:
            self._reset_room_test_rows(rs_id, jenis, t1, t2, orig_cap=5)

    def test_live_02_poli_and_jadwal_quota_drop_rejected_and_valid_succeeds(self):
        rs_id = self.rs1
        tgl = self._next_date_for_isodow(1, days_ahead=90)
        pid = jad_id = None

        try:
            with self.SessionLocal() as s:
                poli_res = admin_router.create_poliklinik_admin(
                    body=admin_router.PoliklinikIn(
                        rs_id=rs_id, kode_poli="P0TEST1", nama_poli="Poli P0",
                        spesialisasi="Umum", kuota_harian=5, aktif=True,
                    ),
                    user=_admin_user(),
                    db=s,
                )
                pid = poli_res["id"]
                jad_id = s.execute(
                    sa_text(
                        "INSERT INTO jadwal_konsultasi (rs_id, poliklinik_id, nama_dokter, spesialisasi, hari, jam_mulai, jam_selesai, kuota_per_sesi, aktif) "
                        "VALUES (:rs, :pid, 'dr. P0', 'Umum', 1, '08:00', '12:00', 4, TRUE) RETURNING id"
                    ),
                    {"rs": rs_id, "pid": pid},
                ).scalar_one()
                s.commit()

                for i in range(2):
                    s.execute(
                        sa_text("SELECT * FROM sp_buat_reservasi_poliklinik(:k, :j, NULL, :p, :hp, :tgl, 'cek', :idem)"),
                        {"k": f"TKT-P0-{i}-{tgl}", "j": jad_id, "p": f"Pasien {i}", "hp": f"08123{i}", "tgl": tgl, "idem": f"p0-res-{i}-{tgl}"},
                    )
                s.commit()

            with self.SessionLocal() as s:
                with self.assertRaises(HTTPException) as ctx1:
                    admin_router.update_poliklinik_admin(
                        pid=pid,
                        body=admin_router.PoliklinikIn(
                            rs_id=rs_id, kode_poli="P0TEST1", nama_poli="Poli P0",
                            spesialisasi="Umum", kuota_harian=1, aktif=True,
                        ),
                        user=_admin_user(),
                        db=s,
                    )
                self.assertEqual(ctx1.exception.status_code, 409)

            with self.SessionLocal() as s:
                with self.assertRaises(HTTPException) as ctx2:
                    admin_router.update_jadwal(
                        jid=jad_id,
                        body=admin_router.JadwalIn(
                            rs_id=rs_id, nama_dokter="dr. P0", spesialisasi="Umum",
                            hari=1, jam_mulai=datetime.time(8, 0), jam_selesai=datetime.time(12, 0),
                            kuota_per_sesi=1, aktif=True,
                        ),
                        user=_admin_user(),
                        db=s,
                    )
                self.assertEqual(ctx2.exception.status_code, 409)

            with self.SessionLocal() as s:
                ok1 = admin_router.update_poliklinik_admin(
                    pid=pid,
                    body=admin_router.PoliklinikIn(
                        rs_id=rs_id, kode_poli="P0TEST1", nama_poli="Poli P0",
                        spesialisasi="Umum", kuota_harian=2, aktif=True,
                    ),
                    user=_admin_user(),
                    db=s,
                )
                ok2 = admin_router.update_jadwal(
                    jid=jad_id,
                    body=admin_router.JadwalIn(
                        rs_id=rs_id, nama_dokter="dr. P0", spesialisasi="Umum",
                        hari=1, jam_mulai=datetime.time(8, 0), jam_selesai=datetime.time(12, 0),
                        kuota_per_sesi=2, aktif=True,
                    ),
                    user=_admin_user(),
                    db=s,
                )
                self.assertIn("message", ok1)
                self.assertIn("message", ok2)
        finally:
            if pid is not None:
                with self.engine.begin() as conn:
                    conn.execute(sa_text("DELETE FROM reservasi_konsultasi WHERE jadwal_id = :j"), {"j": jad_id})
                    conn.execute(sa_text("DELETE FROM jadwal_konsultasi WHERE id = :j"), {"j": jad_id})
                    conn.execute(sa_text("DELETE FROM poliklinik WHERE id = :p"), {"p": pid})

    def test_live_03_reactivate_booking_and_reservasi(self):
        rs_id, jenis = self.rs1, "VIP"
        t1 = datetime.date.today() + datetime.timedelta(days=100)
        t2 = t1 + datetime.timedelta(days=1)
        tgl_poli = self._next_date_for_isodow(2, days_ahead=100)
        self._reset_room_test_rows(rs_id, jenis, t1, t2, orig_cap=1)
        pid = jad_id = None

        try:
            with self.SessionLocal() as s:
                b1 = s.execute(
                    sa_text(
                        "INSERT INTO booking_kamar (kode_booking, kode_rs, nama_pasien, no_telp, tanggal_masuk, tanggal_keluar, jenis_kamar, status) "
                        "VALUES ('BK-P0-1', :rs, 'A', '081', :t1, :t2, :jk, 'dibatalkan') RETURNING id"
                    ),
                    {"rs": rs_id, "t1": t1, "t2": t2, "jk": jenis},
                ).scalar_one()
                s.execute(
                    sa_text(
                        "INSERT INTO booking_kamar (kode_booking, kode_rs, nama_pasien, no_telp, tanggal_masuk, tanggal_keluar, jenis_kamar, status) "
                        "VALUES ('BK-P0-2', :rs, 'B', '082', :t1, :t2, :jk, 'dikonfirmasi')"
                    ),
                    {"rs": rs_id, "t1": t1, "t2": t2, "jk": jenis},
                )
                pid = admin_router.create_poliklinik_admin(
                    body=admin_router.PoliklinikIn(
                        rs_id=rs_id, kode_poli="P0TEST2", nama_poli="Poli R",
                        spesialisasi="Umum", kuota_harian=1, aktif=True,
                    ),
                    user=_admin_user(),
                    db=s,
                )["id"]
                jad_id = s.execute(
                    sa_text(
                        "INSERT INTO jadwal_konsultasi (rs_id, poliklinik_id, nama_dokter, spesialisasi, hari, jam_mulai, jam_selesai, kuota_per_sesi, aktif) "
                        "VALUES (:rs, :pid, 'dr. R', 'Umum', 2, '09:00', '11:00', 1, TRUE) RETURNING id"
                    ),
                    {"rs": rs_id, "pid": pid},
                ).scalar_one()
                r1 = s.execute(
                    sa_text(
                        "INSERT INTO reservasi_konsultasi (kode_reservasi, jadwal_id, rs_id, nama_pasien, no_telp, tanggal, nomor_antrean, status) "
                        "VALUES ('TKT-R1', :j, :rs, 'R1', '081', :tgl, 1, 'dibatalkan') RETURNING id"
                    ),
                    {"j": jad_id, "rs": rs_id, "tgl": tgl_poli},
                ).scalar_one()
                s.execute(
                    sa_text(
                        "INSERT INTO reservasi_konsultasi (kode_reservasi, jadwal_id, rs_id, nama_pasien, no_telp, tanggal, nomor_antrean, status) "
                        "VALUES ('TKT-R2', :j, :rs, 'R2', '082', :tgl, 2, 'menunggu')"
                    ),
                    {"j": jad_id, "rs": rs_id, "tgl": tgl_poli},
                )
                s.commit()

            with self.SessionLocal() as s:
                with self.assertRaises(HTTPException) as ctx1:
                    admin_router.update_booking(bid=b1, body=admin_router.BookingPatch(status="dikonfirmasi"), user=_admin_user(), db=s)
                self.assertEqual(ctx1.exception.status_code, 409)

            with self.SessionLocal() as s:
                with self.assertRaises(HTTPException) as ctx2:
                    admin_router.update_reservasi(rid=r1, body=admin_router.ReservasiPatch(status="menunggu"), user=_admin_user(), db=s)
                self.assertEqual(ctx2.exception.status_code, 409)

            with self.SessionLocal() as s:
                admin_router.upsert_kuota(body=admin_router.KuotaIn(rs_id=rs_id, jenis_kamar=jenis, kapasitas=2), user=_admin_user(), db=s)
                admin_router.update_poliklinik_admin(
                    pid=pid,
                    body=admin_router.PoliklinikIn(
                        rs_id=rs_id, kode_poli="P0TEST2", nama_poli="Poli R",
                        spesialisasi="Umum", kuota_harian=2, aktif=True,
                    ),
                    user=_admin_user(),
                    db=s,
                )
                admin_router.update_jadwal(
                    jid=jad_id,
                    body=admin_router.JadwalIn(
                        rs_id=rs_id, nama_dokter="dr. R", spesialisasi="Umum",
                        hari=2, jam_mulai=datetime.time(9, 0), jam_selesai=datetime.time(11, 0),
                        kuota_per_sesi=2, aktif=True,
                    ),
                    user=_admin_user(),
                    db=s,
                )
                # Booking kamar: kapasitas tersedia namun DB trigger tetap menolak reaktivasi booking dibatalkan (422)
                with self.assertRaises(HTTPException) as ctx_trig:
                    admin_router.update_booking(bid=b1, body=admin_router.BookingPatch(status="dikonfirmasi"), user=_admin_user(), db=s)
                self.assertEqual(ctx_trig.exception.status_code, 422)
                ok_r = admin_router.update_reservasi(rid=r1, body=admin_router.ReservasiPatch(status="menunggu"), user=_admin_user(), db=s)
                self.assertIn("message", ok_r)
        finally:
            self._reset_room_test_rows(rs_id, jenis, t1, t2, orig_cap=5)
            if pid is not None:
                with self.engine.begin() as conn:
                    conn.execute(sa_text("DELETE FROM reservasi_konsultasi WHERE jadwal_id = :j"), {"j": jad_id})
                    conn.execute(sa_text("DELETE FROM jadwal_konsultasi WHERE id = :j"), {"j": jad_id})
                    conn.execute(sa_text("DELETE FROM poliklinik WHERE id = :p"), {"p": pid})

    def test_live_04_rollback_cross_rs_overbooking_valid_and_audit_atomicity(self):
        rs_id, jenis = self.rs1, "VIP"
        t1 = datetime.date.today() + datetime.timedelta(days=110)
        t2 = t1 + datetime.timedelta(days=1)
        tgl_poli = self._next_date_for_isodow(3, days_ahead=110)
        self._reset_room_test_rows(rs_id, jenis, t1, t2, orig_cap=1)
        pid = jad_id = None

        try:
            with self.SessionLocal() as s:
                b1 = s.execute(
                    sa_text(
                        "INSERT INTO booking_kamar (kode_booking, kode_rs, nama_pasien, no_telp, tanggal_masuk, tanggal_keluar, jenis_kamar, status) "
                        "VALUES ('BK-RB-1', :rs, 'Pasien RB', '081', :t1, :t2, :jk, 'dikonfirmasi') RETURNING id"
                    ),
                    {"rs": rs_id, "t1": t1, "t2": t2, "jk": jenis},
                ).scalar_one()
                pid = admin_router.create_poliklinik_admin(
                    body=admin_router.PoliklinikIn(
                        rs_id=rs_id, kode_poli="P0RB", nama_poli="Poli RB",
                        spesialisasi="Umum", kuota_harian=2, aktif=True,
                    ),
                    user=_admin_user(),
                    db=s,
                )["id"]
                jad_id = s.execute(
                    sa_text(
                        "INSERT INTO jadwal_konsultasi (rs_id, poliklinik_id, nama_dokter, spesialisasi, hari, jam_mulai, jam_selesai, kuota_per_sesi, aktif) "
                        "VALUES (:rs, :pid, 'dr. RB', 'Umum', 3, '09:00', '11:00', 2, TRUE) RETURNING id"
                    ),
                    {"rs": rs_id, "pid": pid},
                ).scalar_one()
                r1 = s.execute(
                    sa_text(
                        "INSERT INTO reservasi_konsultasi (kode_reservasi, jadwal_id, rs_id, nama_pasien, no_telp, tanggal, nomor_antrean, status) "
                        "VALUES ('TKT-RB-1', :j, :rs, 'Pasien Poli RB', '081', :tgl, 1, 'menunggu') RETURNING id"
                    ),
                    {"j": jad_id, "rs": rs_id, "tgl": tgl_poli},
                ).scalar_one()
                s.commit()

                admin_router.update_booking(bid=b1, body=admin_router.BookingPatch(status="dibatalkan"), user=_admin_user(), db=s)
                audit_bk = s.execute(
                    sa_text("SELECT id FROM audit_log WHERE tabel = 'booking_kamar' AND aksi = 'UPDATE' AND record_id = 'BK-RB-1' ORDER BY id DESC LIMIT 1")
                ).scalar_one()

                admin_router.update_reservasi(rid=r1, body=admin_router.ReservasiPatch(status="dibatalkan"), user=_admin_user(), db=s)
                audit_res = s.execute(
                    sa_text("SELECT id FROM audit_log WHERE tabel = 'reservasi_konsultasi' AND aksi = 'UPDATE' AND record_id = 'TKT-RB-1' ORDER BY id DESC LIMIT 1")
                ).scalar_one()

                s.execute(
                    sa_text(
                        "INSERT INTO booking_kamar (kode_booking, kode_rs, nama_pasien, no_telp, tanggal_masuk, tanggal_keluar, jenis_kamar, status) "
                        "VALUES ('BK-RB-2', :rs, 'Pasien Isi', '082', :t1, :t2, :jk, 'dikonfirmasi')"
                    ),
                    {"rs": rs_id, "t1": t1, "t2": t2, "jk": jenis},
                )
                s.commit()

            with self.SessionLocal() as s:
                with self.assertRaises(HTTPException) as ctx403:
                    admin_router.rollback_audit_entry(audit_id=audit_bk, user=_admin_user(scoped_rs_id=self.rs2), db=s)
                self.assertEqual(ctx403.exception.status_code, 403)

            with self.engine.connect() as conn:
                audit_before = conn.execute(sa_text("SELECT COUNT(*) FROM audit_log")).scalar_one()

            with self.SessionLocal() as s:
                with self.assertRaises(HTTPException) as ctx409:
                    admin_router.rollback_audit_entry(audit_id=audit_bk, user=_admin_user(scoped_rs_id=rs_id), db=s)
                self.assertEqual(ctx409.exception.status_code, 409)

            with self.engine.connect() as conn:
                audit_after = conn.execute(sa_text("SELECT COUNT(*) FROM audit_log")).scalar_one()
            self.assertEqual(audit_before, audit_after)

            with self.SessionLocal() as s:
                res = admin_router.rollback_audit_entry(audit_id=audit_res, user=_admin_user(scoped_rs_id=rs_id), db=s)
                self.assertTrue(res["ok"])
                status_now = s.execute(sa_text("SELECT status FROM reservasi_konsultasi WHERE id = :id"), {"id": r1}).scalar_one()
                self.assertEqual(status_now, "menunggu")
        finally:
            self._reset_room_test_rows(rs_id, jenis, t1, t2, orig_cap=5)
            if pid is not None:
                with self.engine.begin() as conn:
                    conn.execute(sa_text("DELETE FROM reservasi_konsultasi WHERE jadwal_id = :j"), {"j": jad_id})
                    conn.execute(sa_text("DELETE FROM jadwal_konsultasi WHERE id = :j"), {"j": jad_id})
                    conn.execute(sa_text("DELETE FROM poliklinik WHERE id = :p"), {"p": pid})

    def test_live_05_concurrent_booking_and_admin_quota_drop_no_overbooking(self):
        from concurrent.futures import ThreadPoolExecutor

        rs_id, jenis = self.rs1, "VIP"
        tgl_in = datetime.date.today() + datetime.timedelta(days=120)
        tgl_out = tgl_in + datetime.timedelta(days=1)
        self._reset_room_test_rows(rs_id, jenis, tgl_in, tgl_out, orig_cap=1)

        try:
            def run_public_booking(idx: int):
                with self.SessionLocal() as s:
                    try:
                        s.execute(
                            sa_text(
                                "SELECT sp_buat_booking(:kode, :rs, :nama, :telp, :t1, :t2, :jk, NULL)"
                            ),
                            {
                                "kode": f"BK-RACE-{idx}-{tgl_in}",
                                "rs": rs_id,
                                "nama": f"Pasien {idx}",
                                "telp": f"0812345678{idx}",
                                "t1": tgl_in,
                                "t2": tgl_out,
                                "jk": jenis,
                            },
                        )
                        s.commit()
                        return "booked"
                    except Exception:
                        s.rollback()
                        return "rejected"

            def run_admin_drop():
                with self.SessionLocal() as s:
                    try:
                        admin_router.upsert_kuota(
                            body=admin_router.KuotaIn(rs_id=rs_id, jenis_kamar=jenis, kapasitas=0),
                            user=_admin_user(),
                            db=s,
                        )
                        return "dropped"
                    except HTTPException:
                        return "rejected"

            barrier = threading.Barrier(3)

            def wrap(fn):
                barrier.wait(timeout=5)
                return fn()

            with ThreadPoolExecutor(max_workers=3) as pool:
                f1 = pool.submit(wrap, lambda: run_public_booking(1))
                f2 = pool.submit(wrap, lambda: run_public_booking(2))
                f3 = pool.submit(wrap, run_admin_drop)
                results = [f1.result(), f2.result(), f3.result()]

            with self.engine.connect() as conn:
                active_cnt = conn.execute(
                    sa_text("SELECT COUNT(*) FROM booking_kamar WHERE kode_rs = :rs AND tanggal_masuk >= :t1 AND status <> 'dibatalkan'"),
                    {"rs": rs_id, "t1": tgl_in},
                ).scalar_one()
                cap = conn.execute(
                    sa_text("SELECT kapasitas FROM kuota_kamar WHERE rs_id = :rs AND jenis_kamar = :jk"),
                    {"rs": rs_id, "jk": jenis},
                ).scalar_one()

            self.assertLessEqual(active_cnt, cap, f"Overbooking detected: active={active_cnt}, cap={cap}, results={results}")
        finally:
            self._reset_room_test_rows(rs_id, jenis, tgl_in, tgl_out, orig_cap=5)


@unittest.skipUnless(os.getenv("P0_API_BASE_URL"), "Set P0_API_BASE_URL to check live API health")
class TestP0LiveHealth(unittest.TestCase):
    def test_health_and_fuseki_206_rs(self):
        base = os.environ["P0_API_BASE_URL"].rstrip("/")
        with urllib.request.urlopen(f"{base}/api/health", timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
        self.assertEqual(data.get("jumlah_rs"), 206)


if __name__ == "__main__":
    unittest.main(verbosity=2)
