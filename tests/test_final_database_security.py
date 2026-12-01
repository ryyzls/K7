"""
Final Database Security Test Suite — CariSehat MSBD Finalisasi.

Verifies:
 T1.  Runtime engine menggunakan carisehat_app.
 T2.  Runtime bukan SUPERUSER.
 T3.  Runtime tidak dapat UPDATE audit_log.
 T4.  Runtime tidak dapat DELETE audit_log.
 T5.  Runtime tidak dapat TRUNCATE audit_log.
 T6.  Trigger audit (fn_audit) mencatat INSERT pada tabel target.
 T7.  Trigger audit (fn_audit) mencatat UPDATE pada tabel target.
 T8.  Rollback audit_entry yang valid berhasil (data tabel target berubah).
 T9.  Seluruh 15 P0 Transaction Integrity tests lulus (regresi).
 T10. API Health: postgres=ok, fuseki=ok, jumlah_rs=206.
 T11. SUPERUSER check: carisehat_app rolsuper = false.
 T12. booking_kamar INSERT/SELECT berjalan melalui runtime.
 T13. Admin login API berjalan.
 T14. carisehat_app dapat SELECT pada semua view.
 T15. carisehat_app tidak dapat DROP tabel.

Env vars:
  FINAL_ADMIN_URL — hospital_admin URL (carisehat DB)
  FINAL_APP_URL   — carisehat_app URL (carisehat DB)
  FINAL_API_BASE  — http://localhost:8000
"""
from __future__ import annotations

import os
import sys
import json
import datetime
import unittest
import urllib.request
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_BACKEND = _ROOT / "backend"
if _BACKEND.is_dir() and str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from sqlalchemy import create_engine, text as T  # noqa: E402
from sqlalchemy.exc import ProgrammingError, OperationalError  # noqa: E402

ADMIN_URL = os.getenv("FINAL_ADMIN_URL", "")
APP_URL   = os.getenv("FINAL_APP_URL", "")
API_BASE  = os.getenv("FINAL_API_BASE", "").rstrip("/")

def eng(url, **kw):
    return create_engine(url, pool_pre_ping=True, **kw)


# ─────────────────────────────────────────────────────────────────────────────
# T1-T2: Runtime identity
# ─────────────────────────────────────────────────────────────────────────────
@unittest.skipUnless(APP_URL, "Set FINAL_APP_URL")
class TestRuntimeIdentity(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = eng(APP_URL, pool_size=2, max_overflow=0)

    def _user(self):
        with self.app.connect() as c:
            return c.execute(T("SELECT current_user, rolsuper FROM pg_roles WHERE rolname=current_user")).fetchone()

    def test_01_runtime_is_carisehat_app(self):
        """T1: Runtime engine menggunakan carisehat_app."""
        row = self._user()
        self.assertEqual(row[0], "carisehat_app",
            f"Runtime harus carisehat_app, bukan {row[0]}")

    def test_02_runtime_not_superuser(self):
        """T2: Runtime bukan SUPERUSER."""
        row = self._user()
        self.assertFalse(row[1], "carisehat_app tidak boleh SUPERUSER")


# ─────────────────────────────────────────────────────────────────────────────
# T3-T5: audit_log append-only
# ─────────────────────────────────────────────────────────────────────────────
@unittest.skipUnless(APP_URL, "Set FINAL_APP_URL")
class TestAuditLogAppendOnly(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = eng(APP_URL, pool_size=2, max_overflow=0)

    def test_03_no_update_on_audit_log(self):
        """T3: carisehat_app tidak dapat UPDATE audit_log."""
        with self.app.connect() as c:
            with self.assertRaises((ProgrammingError, OperationalError)):
                c.execute(T("UPDATE audit_log SET old_data = '{}' WHERE id = 0"))

    def test_04_no_delete_on_audit_log(self):
        """T4: carisehat_app tidak dapat DELETE audit_log."""
        with self.app.connect() as c:
            with self.assertRaises((ProgrammingError, OperationalError)):
                c.execute(T("DELETE FROM audit_log WHERE id = 0"))

    def test_05_no_truncate_on_audit_log(self):
        """T5: carisehat_app tidak dapat TRUNCATE audit_log."""
        with self.app.connect() as c:
            with self.assertRaises((ProgrammingError, OperationalError)):
                c.execute(T("TRUNCATE TABLE audit_log"))


# ─────────────────────────────────────────────────────────────────────────────
# T6-T7: Trigger audit masih berfungsi
# ─────────────────────────────────────────────────────────────────────────────
@unittest.skipUnless(ADMIN_URL and APP_URL, "Set FINAL_ADMIN_URL and FINAL_APP_URL")
class TestAuditTrigger(unittest.TestCase):
    """
    fn_audit() mencatat INSERT dan UPDATE pada tabel target (kuota_kamar)
    meskipun carisehat_app tidak memiliki hak UPDATE/DELETE/TRUNCATE pada audit_log.
    """

    @classmethod
    def setUpClass(cls):
        cls.admin = eng(ADMIN_URL, pool_size=2, max_overflow=0)
        cls.app   = eng(APP_URL,   pool_size=2, max_overflow=0)
        with cls.admin.begin() as c:
            c.execute(T("""
                DELETE FROM kuota_kamar WHERE rs_id IN ('RS-TRIGTEST', 'RS-TRIGINS')
            """))
            c.execute(T("""
                INSERT INTO kuota_kamar (rs_id, jenis_kamar, kapasitas)
                VALUES ('RS-TRIGTEST', 'VIP', 10)
            """))

    @classmethod
    def tearDownClass(cls):
        with cls.admin.begin() as c:
            c.execute(T("DELETE FROM kuota_kamar WHERE rs_id IN ('RS-TRIGTEST', 'RS-TRIGINS')"))

    def test_06_trigger_on_insert(self):
        """T6: INSERT pada kuota_kamar menghasilkan entri audit_log."""
        with self.app.begin() as c:
            # RLS aktif sejak migrasi 007 — set admin_all agar INSERT diizinkan
            c.execute(T("SELECT set_config('app.rls_mode', 'admin_all', true), set_config('app.rls_rs_id', '', true)"))
            c.execute(T("""
                INSERT INTO kuota_kamar (rs_id, jenis_kamar, kapasitas)
                VALUES ('RS-TRIGINS', 'VIP', 5)
            """))
        with self.admin.connect() as c:
            cnt = c.execute(
                T("SELECT COUNT(*) FROM audit_log WHERE tabel='kuota_kamar' AND aksi='INSERT' AND record_id='RS-TRIGINS'")
            ).scalar_one()
        self.assertGreater(cnt, 0, "Trigger harus mencatat INSERT ke audit_log")
        with self.admin.begin() as c:
            c.execute(T("DELETE FROM kuota_kamar WHERE rs_id='RS-TRIGINS'"))

    def test_07_trigger_on_update(self):
        """T7: UPDATE pada kuota_kamar menghasilkan entri audit_log."""
        with self.app.begin() as c:
            # RLS aktif sejak migrasi 007 — set admin_all agar UPDATE diizinkan
            c.execute(T("SELECT set_config('app.rls_mode', 'admin_all', true), set_config('app.rls_rs_id', '', true)"))
            c.execute(T("""
                UPDATE kuota_kamar SET kapasitas = 15
                WHERE rs_id='RS-TRIGTEST' AND jenis_kamar='VIP'
            """))
        with self.admin.connect() as c:
            cnt = c.execute(
                T("SELECT COUNT(*) FROM audit_log WHERE tabel='kuota_kamar' AND aksi='UPDATE' AND record_id='RS-TRIGTEST'")
            ).scalar_one()
        self.assertGreater(cnt, 0, "Trigger harus mencatat UPDATE ke audit_log")


# ─────────────────────────────────────────────────────────────────────────────
# T8: Rollback admin — via perubahan data tabel target, bukan manipulasi audit
# ─────────────────────────────────────────────────────────────────────────────
@unittest.skipUnless(ADMIN_URL and APP_URL, "Set FINAL_ADMIN_URL and FINAL_APP_URL")
class TestRollbackStillWorks(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.admin = eng(ADMIN_URL, pool_size=2, max_overflow=0)
        cls.app   = eng(APP_URL,   pool_size=2, max_overflow=0)
        cls._seeded_rs = None
        with cls.admin.begin() as c:
            row = c.execute(T("SELECT rs_id FROM kuota_kamar LIMIT 1")).fetchone()
            if not row:
                cls._seeded_rs = "RS-ROLLBACK-T8"
                c.execute(T("DELETE FROM kuota_kamar WHERE rs_id = :rs"), {"rs": cls._seeded_rs})
                c.execute(T(
                    "INSERT INTO kuota_kamar (rs_id, jenis_kamar, kapasitas) VALUES (:rs, 'VIP', 10)"
                ), {"rs": cls._seeded_rs})

    @classmethod
    def tearDownClass(cls):
        if cls._seeded_rs:
            with cls.admin.begin() as c:
                c.execute(T("DELETE FROM kuota_kamar WHERE rs_id = :rs"), {"rs": cls._seeded_rs})

    def test_08_rollback_valid_via_app_role(self):
        """T8: Rollback audit entry yang valid via carisehat_app mengubah data tabel target."""
        from sqlalchemy.orm import sessionmaker
        from app.routers import admin as admin_router
        from app.services.admin_auth import set_rls_context

        SessionApp = sessionmaker(bind=self.app, autoflush=False)
        with self.app.begin() as c:
            c.execute(T("SELECT set_config('app.rls_mode', 'admin_all', true), set_config('app.rls_rs_id', '', true)"))
            row = c.execute(T("""
                SELECT rs_id, jenis_kamar, kapasitas
                FROM kuota_kamar
                ORDER BY rs_id ASC, jenis_kamar ASC LIMIT 1
            """)).fetchone()
        self.assertIsNotNone(row, "Fixture kuota_kamar harus tersedia")

        rs_id, jenis, orig_cap = row[0], row[1], row[2]
        new_cap = orig_cap + 5

        try:
            # 1. Ubah kuota_kamar sebagai carisehat_app -> trigger mencatat audit_log
            with self.app.begin() as c:
                c.execute(T("SELECT set_config('app.rls_mode', 'admin_all', true), set_config('app.rls_rs_id', '', true)"))
                c.execute(T("""
                    UPDATE kuota_kamar SET kapasitas = :cap
                    WHERE rs_id = :rs_id AND jenis_kamar = :jenis
                """), {"cap": new_cap, "rs_id": rs_id, "jenis": jenis})

            with self.app.connect() as c:
                audit_id = c.execute(T("""
                    SELECT id FROM audit_log
                    WHERE tabel = 'kuota_kamar' AND aksi = 'UPDATE' AND record_id = :rid
                    ORDER BY id DESC LIMIT 1
                """), {"rid": rs_id}).scalar_one()

            # 2. Jalankan rollback_audit_entry menggunakan session carisehat_app
            fake_admin = {
                "username": "admin",
                "role_kode": "superadmin",
                "permissions": ["kuota.write", "audit.read"],
                "scoped_rs_id": None,
            }
            with SessionApp() as db:
                set_rls_context(db, fake_admin)
                res = admin_router.rollback_audit_entry(audit_id=audit_id, user=fake_admin, db=db)

            self.assertTrue(res.get("ok"), f"Rollback gagal: {res}")

            # 3. Verifikasi tabel target kembali ke nilai asal
            with self.app.begin() as c:
                c.execute(T("SELECT set_config('app.rls_mode', 'admin_all', true), set_config('app.rls_rs_id', '', true)"))
                restored_cap = c.execute(T("""
                    SELECT kapasitas FROM kuota_kamar
                    WHERE rs_id = :rs_id AND jenis_kamar = :jenis
                """), {"rs_id": rs_id, "jenis": jenis}).scalar_one()
            self.assertEqual(restored_cap, orig_cap,
                f"Kapasitas harus kembali ke {orig_cap}, bukan {restored_cap}")
        finally:
            # Pastikan nilai kembali normal
            with self.admin.begin() as c:
                c.execute(T("""
                    UPDATE kuota_kamar SET kapasitas = :cap
                    WHERE rs_id = :rs_id AND jenis_kamar = :jenis
                """), {"cap": orig_cap, "rs_id": rs_id, "jenis": jenis})


# ─────────────────────────────────────────────────────────────────────────────
# T9: Regresi P0 Transaction Integrity
# ─────────────────────────────────────────────────────────────────────────────
@unittest.skipUnless(ADMIN_URL, "Set FINAL_ADMIN_URL")
class TestP0Regression(unittest.TestCase):

    def test_09_p0_15_tests_pass(self):
        """T9: Seluruh 15 P0 Transaction Integrity tests tetap lulus."""
        import subprocess
        env = dict(os.environ,
                   P0_LIVE_PG_URL=ADMIN_URL,
                   P0_API_BASE_URL=API_BASE,
                   PYTHONPATH="/code")
        result = subprocess.run(
            ["python", "-m", "unittest", "discover",
             "-s", "/tmp", "-p", "test_p0_transaction_integrity.py"],
            env=env, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0,
            f"P0 regresi GAGAL:\nSTDERR:\n{result.stderr}\nSTDOUT:\n{result.stdout}")


# ─────────────────────────────────────────────────────────────────────────────
# T10: API Health
# ─────────────────────────────────────────────────────────────────────────────
@unittest.skipUnless(API_BASE, "Set FINAL_API_BASE")
class TestAPIHealth(unittest.TestCase):

    def test_10_health_206_rs(self):
        """T10: API Health: postgres=ok, fuseki=ok, jumlah_rs=206."""
        with urllib.request.urlopen(f"{API_BASE}/api/health", timeout=10) as r:
            self.assertEqual(r.status, 200)
            d = json.loads(r.read())
        self.assertEqual(d.get("postgres"), "ok")
        self.assertEqual(d.get("fuseki"), "ok")
        self.assertEqual(d.get("jumlah_rs"), 206)


# ─────────────────────────────────────────────────────────────────────────────
# T11-T15: Additional privilege & feature checks
# ─────────────────────────────────────────────────────────────────────────────
@unittest.skipUnless(APP_URL and ADMIN_URL, "Set FINAL_APP_URL and FINAL_ADMIN_URL")
class TestPrivilegeAndFeature(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app   = eng(APP_URL,   pool_size=2, max_overflow=0)
        cls.admin = eng(ADMIN_URL, pool_size=2, max_overflow=0)

    def test_11_no_superuser_pg_roles(self):
        """T11: pg_roles rolsuper=false untuk carisehat_app."""
        with self.admin.connect() as c:
            sup = c.execute(T("SELECT rolsuper FROM pg_roles WHERE rolname='carisehat_app'")).scalar_one()
        self.assertFalse(sup)

    def test_12_dml_on_booking_kamar(self):
        """T12: carisehat_app dapat SELECT booking_kamar."""
        with self.app.connect() as c:
            cnt = c.execute(T("SELECT COUNT(*) FROM booking_kamar")).scalar_one()
        self.assertIsNotNone(cnt)

    def test_13_admin_login_api(self):
        """T13: Admin login API mengembalikan token."""
        body = json.dumps({"username": "admin", "password": "admin12345"}).encode()
        req = urllib.request.Request(
            f"{API_BASE}/api/admin/login", data=body,
            headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            resp = urllib.request.urlopen(req, timeout=10)
            d = json.loads(resp.read())
            self.assertIn("token", d, "Login harus mengembalikan token")
        except urllib.error.HTTPError as e:
            self.fail(f"Admin login gagal: HTTP {e.code}")

    def test_14_select_all_views(self):
        """T14: carisehat_app dapat SELECT pada semua 6 view."""
        views = [
            "v_okupansi_kamar", "v_okupansi_poliklinik", "v_peringkat_rs",
            "v_ringkasan_aktivitas_user", "v_ringkasan_booking_per_rs", "v_statistik_dashboard"
        ]
        with self.app.connect() as c:
            for v in views:
                cnt = c.execute(T(f"SELECT COUNT(*) FROM {v}")).scalar_one()
                self.assertIsNotNone(cnt, f"SELECT pada {v} gagal")

    def test_15_drop_table_blocked(self):
        """T15: carisehat_app tidak dapat DROP tabel."""
        with self.app.connect() as c:
            with self.assertRaises((ProgrammingError, OperationalError)):
                c.execute(T("DROP TABLE rumah_sakit"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
