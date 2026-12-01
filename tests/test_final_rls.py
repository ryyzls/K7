"""
Final Native RLS Test Suite — CariSehat MSBD.

Menguji PostgreSQL Row-Level Security menggunakan role runtime aktual (carisehat_app),
bukan SUPERUSER, pada database uji terisolasi (carisehat_rls_test).

Env vars:
  RLS_ADMIN_URL — hospital_admin URL (setup/cleanup fixture)
  RLS_APP_URL   — carisehat_app URL (pengujian RLS aktual)
"""
from __future__ import annotations

import datetime
import os
import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_BACKEND = _ROOT / "backend"
if _BACKEND.is_dir() and str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from fastapi import HTTPException  # noqa: E402
from sqlalchemy import create_engine, text as T  # noqa: E402
from sqlalchemy.exc import ProgrammingError  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

ADMIN_URL = os.getenv("RLS_ADMIN_URL", "")
APP_URL = os.getenv("RLS_APP_URL", "")


def _eng(url: str, **kw):
    return create_engine(url, pool_pre_ping=True, **kw)


@unittest.skipUnless(ADMIN_URL and APP_URL, "Set RLS_ADMIN_URL and RLS_APP_URL")
class TestNativeRLS(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.admin = _eng(ADMIN_URL, pool_size=2, max_overflow=0)
        cls.app = _eng(APP_URL, pool_size=1, max_overflow=0)  # pool_size=1 untuk uji kebocoran pool
        cls.SessionApp = sessionmaker(bind=cls.app, autoflush=False)
        cls.rs_a = "rs-rls-a"
        cls.rs_b = "rs-rls-b"
        cls.tgl = datetime.date.today() + datetime.timedelta(days=20)

        with cls.admin.begin() as c:
            role = c.execute(T("SELECT current_user")).scalar_one()
            assert role == "hospital_admin"
            # Pastikan fixture bersih
            c.execute(T("DELETE FROM booking_kamar WHERE kode_rs IN (:a, :b)"), {"a": cls.rs_a, "b": cls.rs_b})
            c.execute(T("DELETE FROM reservasi_konsultasi WHERE rs_id IN (:a, :b)"), {"a": cls.rs_a, "b": cls.rs_b})
            c.execute(T("DELETE FROM jadwal_konsultasi WHERE rs_id IN (:a, :b)"), {"a": cls.rs_a, "b": cls.rs_b})
            c.execute(T("DELETE FROM poliklinik WHERE rs_id IN (:a, :b)"), {"a": cls.rs_a, "b": cls.rs_b})
            c.execute(T("DELETE FROM kuota_kamar WHERE rs_id IN (:a, :b)"), {"a": cls.rs_a, "b": cls.rs_b})

            # Seed kuota_kamar RS A dan RS B
            c.execute(T("INSERT INTO kuota_kamar (rs_id, jenis_kamar, kapasitas) VALUES (:a, 'VIP', 10), (:b, 'VIP', 10)"),
                      {"a": cls.rs_a, "b": cls.rs_b})
            # Seed booking_kamar RS A dan RS B
            c.execute(T("""
                INSERT INTO booking_kamar (kode_booking, kode_rs, nama_rs, nama_pasien, no_telp, tanggal_masuk, jenis_kamar, status)
                VALUES ('BK-RLSA1', :a, 'RS A', 'Pasien A', '0811111111', :tgl, 'VIP', 'dikonfirmasi'),
                       ('BK-RLSB1', :b, 'RS B', 'Pasien B', '0822222222', :tgl, 'VIP', 'dikonfirmasi')
            """), {"a": cls.rs_a, "b": cls.rs_b, "tgl": cls.tgl})
            # Seed poliklinik + jadwal + reservasi RS A dan RS B
            pid_a = c.execute(T("""
                INSERT INTO poliklinik (rs_id, kode_poli, nama_poli, spesialisasi, kuota_harian, aktif)
                VALUES (:a, 'POLI-A', 'Poli A', 'Umum', 10, true) RETURNING id
            """), {"a": cls.rs_a}).scalar_one()
            pid_b = c.execute(T("""
                INSERT INTO poliklinik (rs_id, kode_poli, nama_poli, spesialisasi, kuota_harian, aktif)
                VALUES (:b, 'POLI-B', 'Poli B', 'Umum', 10, true) RETURNING id
            """), {"b": cls.rs_b}).scalar_one()
            # hari: smallint 1=Senin..7=Minggu; kuota_per_sesi (bukan kuota)
            jid_a = c.execute(T("""
                INSERT INTO jadwal_konsultasi (rs_id, poliklinik_id, nama_dokter, spesialisasi, hari, jam_mulai, jam_selesai, kuota_per_sesi)
                VALUES (:a, :pid, 'dr. A', 'Umum', 1, '08:00', '12:00', 10) RETURNING id
            """), {"a": cls.rs_a, "pid": pid_a}).scalar_one()
            jid_b = c.execute(T("""
                INSERT INTO jadwal_konsultasi (rs_id, poliklinik_id, nama_dokter, spesialisasi, hari, jam_mulai, jam_selesai, kuota_per_sesi)
                VALUES (:b, :pid, 'dr. B', 'Umum', 1, '08:00', '12:00', 10) RETURNING id
            """), {"b": cls.rs_b, "pid": pid_b}).scalar_one()
            cls.jid_a = jid_a
            c.execute(T("""
                INSERT INTO reservasi_konsultasi (kode_reservasi, jadwal_id, rs_id, nama_pasien, no_telp, tanggal, status)
                VALUES ('RES-RLSA1', :ja, :a, 'Pasien Poli A', '0811111112', :tgl, 'dikonfirmasi'),
                       ('RES-RLSB1', :jb, :b, 'Pasien Poli B', '0822222223', :tgl, 'dikonfirmasi')
            """), {"ja": jid_a, "jb": jid_b, "a": cls.rs_a, "b": cls.rs_b, "tgl": cls.tgl})

    @classmethod
    def tearDownClass(cls):
        with cls.admin.begin() as c:
            c.execute(T("DELETE FROM booking_kamar WHERE kode_rs IN (:a, :b)"), {"a": cls.rs_a, "b": cls.rs_b})
            c.execute(T("DELETE FROM reservasi_konsultasi WHERE rs_id IN (:a, :b)"), {"a": cls.rs_a, "b": cls.rs_b})
            c.execute(T("DELETE FROM jadwal_konsultasi WHERE rs_id IN (:a, :b)"), {"a": cls.rs_a, "b": cls.rs_b})
            c.execute(T("DELETE FROM poliklinik WHERE rs_id IN (:a, :b)"), {"a": cls.rs_a, "b": cls.rs_b})
            c.execute(T("DELETE FROM kuota_kamar WHERE rs_id IN (:a, :b)"), {"a": cls.rs_a, "b": cls.rs_b})

    def _set_operator(self, conn, rs_id: str):
        conn.execute(T("SELECT set_config('app.rls_mode', 'operator', true), set_config('app.rls_rs_id', :rs, true)"),
                     {"rs": rs_id})

    def _set_admin_all(self, conn):
        conn.execute(T("SELECT set_config('app.rls_mode', 'admin_all', true), set_config('app.rls_rs_id', '', true)"))

    def _set_public(self, conn):
        conn.execute(T("SELECT set_config('app.rls_mode', 'public', true), set_config('app.rls_rs_id', '', true)"))

    def test_01_runtime_user_not_superuser(self):
        with self.app.connect() as c:
            r = c.execute(T("SELECT current_user, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")).fetchone()
        self.assertEqual(r[0], "carisehat_app")
        self.assertFalse(r[1])
        self.assertFalse(r[2])

    def test_02_operator_a_can_access_rs_a(self):
        with self.app.begin() as c:
            self._set_operator(c, self.rs_a)
            bk = c.execute(T("SELECT kode_booking FROM booking_kamar WHERE kode_rs = :a"), {"a": self.rs_a}).scalars().all()
            kt = c.execute(T("SELECT rs_id FROM kuota_kamar WHERE rs_id = :a"), {"a": self.rs_a}).scalars().all()
            rs = c.execute(T("SELECT kode_reservasi FROM reservasi_konsultasi WHERE rs_id = :a"), {"a": self.rs_a}).scalars().all()
            vw = c.execute(T("SELECT rs_id FROM v_okupansi_kamar WHERE rs_id = :a"), {"a": self.rs_a}).scalars().all()
        self.assertEqual(bk, ["BK-RLSA1"])
        self.assertEqual(kt, [self.rs_a])
        self.assertEqual(rs, ["RES-RLSA1"])
        self.assertEqual(vw, [self.rs_a])

    def test_03_operator_a_cannot_read_or_update_rs_b(self):
        with self.app.begin() as c:
            self._set_operator(c, self.rs_a)
            bk = c.execute(T("SELECT kode_booking FROM booking_kamar WHERE kode_rs = :b"), {"b": self.rs_b}).scalars().all()
            kt = c.execute(T("SELECT rs_id FROM kuota_kamar WHERE rs_id = :b"), {"b": self.rs_b}).scalars().all()
            rs = c.execute(T("SELECT kode_reservasi FROM reservasi_konsultasi WHERE rs_id = :b"), {"b": self.rs_b}).scalars().all()
            vw = c.execute(T("SELECT rs_id FROM v_okupansi_kamar WHERE rs_id = :b"), {"b": self.rs_b}).scalars().all()
            upd_bk = c.execute(T("UPDATE booking_kamar SET catatan='hack' WHERE kode_rs = :b"), {"b": self.rs_b}).rowcount
            upd_kt = c.execute(T("UPDATE kuota_kamar SET kapasitas=99 WHERE rs_id = :b"), {"b": self.rs_b}).rowcount
        self.assertEqual(bk, [])
        self.assertEqual(kt, [])
        self.assertEqual(rs, [])
        self.assertEqual(vw, [])
        self.assertEqual(upd_bk, 0)
        self.assertEqual(upd_kt, 0)

    def test_04_cross_scope_insert_and_update_rejected(self):
        with self.app.begin() as c:
            self._set_operator(c, self.rs_a)
            with self.assertRaises(ProgrammingError):
                c.execute(T("""
                    INSERT INTO kuota_kamar (rs_id, jenis_kamar, kapasitas)
                    VALUES (:b, 'ICU', 5)
                """), {"b": self.rs_b})
        with self.app.begin() as c:
            self._set_operator(c, self.rs_a)
            with self.assertRaises(ProgrammingError):
                c.execute(T("""
                    UPDATE booking_kamar SET kode_rs = :b WHERE kode_booking = 'BK-RLSA1'
                """), {"b": self.rs_b})

    def test_05_superadmin_accesses_all_rs(self):
        with self.app.begin() as c:
            self._set_admin_all(c)
            bk = c.execute(T("SELECT kode_booking FROM booking_kamar WHERE kode_rs IN (:a, :b) ORDER BY kode_booking"),
                           {"a": self.rs_a, "b": self.rs_b}).scalars().all()
            kt = c.execute(T("SELECT rs_id FROM kuota_kamar WHERE rs_id IN (:a, :b) ORDER BY rs_id"),
                           {"a": self.rs_a, "b": self.rs_b}).scalars().all()
        self.assertEqual(bk, ["BK-RLSA1", "BK-RLSB1"])
        self.assertEqual(kt, [self.rs_a, self.rs_b])

    def test_06_empty_context_denies_all(self):
        with self.app.connect() as c:
            bk = c.execute(T("SELECT COUNT(*) FROM booking_kamar")).scalar_one()
            kt = c.execute(T("SELECT COUNT(*) FROM kuota_kamar")).scalar_one()
            rs = c.execute(T("SELECT COUNT(*) FROM reservasi_konsultasi")).scalar_one()
            vw = c.execute(T("SELECT COUNT(*) FROM v_okupansi_kamar")).scalar_one()
            self.assertEqual((bk, kt, rs, vw), (0, 0, 0, 0))
            with self.assertRaises(ProgrammingError):
                c.execute(T("INSERT INTO kuota_kamar (rs_id, jenis_kamar, kapasitas) VALUES ('rs-x', 'VIP', 1)"))

    def test_07_no_context_leak_across_connection_pool(self):
        # pool_size=1 memastikan koneksi fisik yang sama dipakai ulang
        with self.app.begin() as c1:
            self._set_operator(c1, self.rs_a)
            cnt1 = c1.execute(T("SELECT COUNT(*) FROM booking_kamar WHERE kode_rs = :a"), {"a": self.rs_a}).scalar_one()
            self.assertEqual(cnt1, 1)

        # Transaksi baru di koneksi pool yang sama tanpa set_config -> harus kembali kosong (default deny)
        with self.app.connect() as c2:
            mode = c2.execute(T("SELECT COALESCE(current_setting('app.rls_mode', true), '')")).scalar_one()
            cnt2 = c2.execute(T("SELECT COUNT(*) FROM booking_kamar")).scalar_one()
            self.assertEqual(mode, "")
            self.assertEqual(cnt2, 0)

    def test_08_public_path_works_and_cannot_modify_kuota(self):
        with self.app.begin() as c:
            self._set_public(c)
            sisa = c.execute(T("SELECT fn_sisa_kamar(:a, 'VIP', :tgl, NULL, NULL)"),
                             {"a": self.rs_a, "tgl": self.tgl}).scalar_one()
            self.assertEqual(sisa, 9)
            # RLS UPDATE policy blocks public: returns 0 rows (no exception, row is invisible)
            updated = c.execute(T("UPDATE kuota_kamar SET kapasitas = 999 WHERE rs_id = :a"), {"a": self.rs_a}).rowcount
            self.assertEqual(updated, 0, "Public mode must not modify kuota_kamar (RLS blocks via 0 rows)")
            # Migrasi 008: public mode TIDAK BOLEH membaca/mengubah baris booking_kamar & reservasi_konsultasi
            self.assertEqual(c.execute(T("SELECT COUNT(*) FROM booking_kamar")).scalar_one(), 0)
            self.assertEqual(c.execute(T("SELECT COUNT(*) FROM reservasi_konsultasi")).scalar_one(), 0)
            self.assertEqual(c.execute(T("UPDATE booking_kamar SET status='dibatalkan' WHERE kode_booking='BK-RLSA1'")).rowcount, 0)
            self.assertEqual(c.execute(T("UPDATE reservasi_konsultasi SET status='dibatalkan' WHERE kode_reservasi='RES-RLSA1'")).rowcount, 0)

    def test_09_audit_rollback_respects_rls(self):
        from app.routers import admin as admin_router
        from app.services.admin_auth import set_rls_context

        # Buat perubahan pada kuota RS A sebagai superadmin agar ada audit_log
        with self.app.begin() as c:
            self._set_admin_all(c)
            c.execute(T("UPDATE kuota_kamar SET kapasitas = 12 WHERE rs_id = :a AND jenis_kamar = 'VIP'"),
                      {"a": self.rs_a})
            audit_id = c.execute(T("""
                SELECT id FROM audit_log
                WHERE tabel = 'kuota_kamar' AND aksi = 'UPDATE' AND record_id = :a
                ORDER BY id DESC LIMIT 1
            """), {"a": self.rs_a}).scalar_one()

        # Operator RS B mencoba rollback audit RS A -> ditolak 403
        op_b = {
            "username": "op_b",
            "role_kode": "operator",
            "permissions": {"kuota.write", "audit.read"},
            "scoped_rs_id": self.rs_b,
        }
        with self.SessionApp() as db:
            set_rls_context(db, op_b)
            with self.assertRaises(HTTPException) as ctx:
                admin_router.rollback_audit_entry(audit_id=audit_id, user=op_b, db=db)
            self.assertEqual(ctx.exception.status_code, 403)

        # Operator RS A melakukan rollback audit RS A -> berhasil
        op_a = {
            "username": "op_a",
            "role_kode": "operator",
            "permissions": {"kuota.write", "audit.read"},
            "scoped_rs_id": self.rs_a,
        }
        with self.SessionApp() as db:
            set_rls_context(db, op_a)
            res = admin_router.rollback_audit_entry(audit_id=audit_id, user=op_a, db=db)
            self.assertTrue(res.get("ok"))

        with self.admin.connect() as c:
            cap = c.execute(T("SELECT kapasitas FROM kuota_kamar WHERE rs_id = :a AND jenis_kamar = 'VIP'"),
                            {"a": self.rs_a}).scalar_one()
        self.assertEqual(cap, 10)

    def test_10_ticket_lookup_only_sees_matching_ticket_and_no_update(self):
        with self.app.begin() as c:
            c.execute(T(
                "SELECT set_config('app.rls_mode', 'ticket_lookup', true),"
                "       set_config('app.rls_ticket_code', 'BK-RLSA1', true)"
            ))
            bk = c.execute(T("SELECT kode_booking FROM booking_kamar ORDER BY kode_booking")).scalars().all()
            self.assertEqual(bk, ["BK-RLSA1"])
            # Tidak boleh update lewat ticket_lookup
            upd = c.execute(T("UPDATE booking_kamar SET status='dibatalkan' WHERE kode_booking='BK-RLSA1'")).rowcount
            self.assertEqual(upd, 0)

    def test_11_patient_mode_isolation_and_commit_reset(self):
        # Buat user dummy untuk uji isolasi patient
        with self.admin.begin() as c:
            u1 = c.execute(T("""
                INSERT INTO users (username, email, password_hash, nama_lengkap, aktif)
                VALUES ('rls_u1', 'rls_u1@test.local', 'hash', 'User 1', true)
                ON CONFLICT (username) DO UPDATE SET nama_lengkap = 'User 1'
                RETURNING id
            """)).scalar_one()
            u2 = c.execute(T("""
                INSERT INTO users (username, email, password_hash, nama_lengkap, aktif)
                VALUES ('rls_u2', 'rls_u2@test.local', 'hash', 'User 2', true)
                ON CONFLICT (username) DO UPDATE SET nama_lengkap = 'User 2'
                RETURNING id
            """)).scalar_one()
            c.execute(T("UPDATE booking_kamar SET user_id = :u1 WHERE kode_booking = 'BK-RLSA1'"), {"u1": u1})
            c.execute(T("UPDATE booking_kamar SET user_id = :u2 WHERE kode_booking = 'BK-RLSB1'"), {"u2": u2})

        try:
            with self.app.begin() as c:
                c.execute(T(
                    "SELECT set_config('app.rls_mode', 'patient', true),"
                    "       set_config('app.rls_user_id', :uid, true)"
                ), {"uid": str(u1)})
                bk = c.execute(T("SELECT kode_booking FROM booking_kamar ORDER BY kode_booking")).scalars().all()
                self.assertEqual(bk, ["BK-RLSA1"])
                # Tidak bisa update booking milik u2
                upd_u2 = c.execute(T("UPDATE booking_kamar SET catatan='hack' WHERE kode_booking='BK-RLSB1'")).rowcount
                self.assertEqual(upd_u2, 0)
            # Setelah COMMIT, koneksi yang sama dari pool tidak punya sisa konteks patient
            with self.app.connect() as c:
                self.assertEqual(c.execute(T("SELECT COALESCE(current_setting('app.rls_mode', true), '')")).scalar_one(), "")
                self.assertEqual(c.execute(T("SELECT COUNT(*) FROM booking_kamar")).scalar_one(), 0)
        finally:
            with self.admin.begin() as c:
                c.execute(T("UPDATE booking_kamar SET user_id = NULL WHERE kode_booking IN ('BK-RLSA1', 'BK-RLSB1')"))
                c.execute(T("DELETE FROM users WHERE username IN ('rls_u1', 'rls_u2')"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
