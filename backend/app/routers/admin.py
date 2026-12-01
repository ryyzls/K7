"""Router Admin CariSehat (Tubes MSBD): autentikasi, RBAC, dan CRUD lengkap.

Setiap endpoint ubah-data berjalan dalam satu transaksi (commit/rollback eksplisit) dan
memanggil set_actor() agar trigger audit_log mencatat pelaku. Semua SQL memakai bind
parameter; body divalidasi Pydantic. Atribut deskriptif RS tidak pernah disimpan di SQL:
nama/kabupaten diambil dari RDF lewat rs_id.
"""

from sqlalchemy import select, text
from sqlalchemy.orm import Session, joinedload
from app.database.orm_models import Poliklinik, UlasanRS
import datetime
import secrets
import string
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query
import csv
import io
import json
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.database.connection import get_db
from app.services.admin_auth import (
    current_admin, hash_password, hash_token, require_perm, set_actor, verify_password,
)
from app.services.availability_service import ROOM_TYPES, hospital_name

router = APIRouter(prefix="/api/admin", tags=["Admin"])
ui_router = APIRouter()

RoomType = Literal["VIP", "Kelas I", "Kelas II", "Kelas III", "ICU"]
BookingStatus = Literal["menunggu", "dikonfirmasi", "dibatalkan"]
ReservasiStatus = Literal["menunggu", "dikonfirmasi", "selesai", "dibatalkan"]
RS_ID = Field(min_length=1, max_length=20, pattern=r"^[A-Za-z0-9_-]+$")

_PGCODE_STATUS = {"CS409": 409, "CS404": 404, "CS422": 422}
_CONSTRAINT_MSG = {
    "uq_booking_pasien_aktif": "Pasien yang sama sudah punya booking aktif untuk kamar & tanggal tersebut",
    "admin_users_username_key": "Username sudah dipakai",
    "reservasi_konsultasi_jadwal_id_fkey": "Jadwal masih memiliki reservasi; nonaktifkan jadwal alih-alih menghapus",
    "uq_reservasi_pasien_aktif": "Nomor telepon ini sudah punya reservasi aktif pada sesi tersebut",
    "booking_idempotency_booking_id_fkey": "Booking masih direferensikan ledger idempotency",
}

_CONSTRAINT_MSG.update({
    "uq_poliklinik_rs_kode": "Kode poliklinik sudah dipakai pada rumah sakit ini",
    "uq_poliklinik_rs_spesialisasi": "Unit poliklinik untuk spesialisasi tersebut sudah terdaftar di RS ini",
    "jadwal_konsultasi_poliklinik_id_fkey": "Poliklinik masih memiliki jadwal dokter aktif; nonaktifkan poli alih-alih menghapus",
})
_DUMMY_HASH: str | None = None


# ─── Utilitas ────────────────────────────────────────────────────────────────

@contextmanager
def tx(db: Session):
    """Transaksi: commit bila sukses, rollback + terjemahkan error DB ke HTTP bila gagal."""
    try:
        yield
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        c = getattr(getattr(exc.orig, "diag", None), "constraint_name", "") or ""
        raise HTTPException(409, _CONSTRAINT_MSG.get(c, "Data melanggar aturan integritas database")) from None
    except DBAPIError as exc:
        db.rollback()
        orig = getattr(exc, "orig", None)
        code = getattr(orig, "pgcode", "") or ""
        msg = getattr(getattr(orig, "diag", None), "message_primary", "") or ""
        if code in _PGCODE_STATUS:
            raise HTTPException(_PGCODE_STATUS[code], msg or "Ditolak oleh aturan database") from None
        raise HTTPException(503, "Database tidak tersedia; coba lagi nanti") from None
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(503, "Database tidak tersedia; coba lagi nanti") from None


def _like(q: str) -> str:
    esc = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{esc}%"


def _need_rs(rs_id: str) -> str:
    name = hospital_name(rs_id)
    if not name:
        raise HTTPException(422, f"rs_id '{rs_id}' tidak ada di dataset RDF")
    return name


def _with_names(rows, key: str = "kode_rs") -> list[dict]:
    cache: dict[str, str] = {}
    out = []
    for r in rows:
        d = dict(r)
        rid = d.get(key)
        if rid not in cache:
            cache[rid] = hospital_name(rid) or rid
        d["nama_rs"] = cache[rid]
        out.append(d)
    return out


def _gen(prefix: str) -> str:
    suffix = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))
    return f"{prefix}-{datetime.date.today():%Y%m%d}-{suffix}"


# ─── Skema ───────────────────────────────────────────────────────────────────

class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=200)


class BookingIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    kode_rs: str = RS_ID
    nama_pasien: str = Field(min_length=1, max_length=100)
    no_telp: str = Field(min_length=1, max_length=20)
    tanggal_masuk: datetime.date
    tanggal_keluar: datetime.date | None = None
    jenis_kamar: RoomType
    catatan: str | None = Field(default=None, max_length=2000)
    status: BookingStatus = "menunggu"

    @model_validator(mode="after")
    def _tgl(self):
        if self.tanggal_keluar and self.tanggal_keluar < self.tanggal_masuk:
            raise ValueError("tanggal_keluar harus >= tanggal_masuk")
        if self.tanggal_keluar and (self.tanggal_keluar - self.tanggal_masuk).days > 365:
            raise ValueError("lama rawat maksimal 365 hari")
        return self


class BookingPatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    kode_rs: str | None = Field(default=None, min_length=1, max_length=20, pattern=r"^[A-Za-z0-9_-]+$")
    nama_pasien: str | None = Field(default=None, min_length=1, max_length=100)
    no_telp: str | None = Field(default=None, min_length=1, max_length=20)
    tanggal_masuk: datetime.date | None = None
    tanggal_keluar: datetime.date | None = None
    jenis_kamar: RoomType | None = None
    catatan: str | None = Field(default=None, max_length=2000)
    status: BookingStatus | None = None


class KuotaIn(BaseModel):
    rs_id: str = RS_ID
    jenis_kamar: RoomType
    kapasitas: int = Field(ge=0, le=1000)


class JadwalIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    rs_id: str = RS_ID
    nama_dokter: str = Field(min_length=2, max_length=120)
    spesialisasi: str = Field(min_length=2, max_length=80)
    hari: int = Field(ge=1, le=7)
    jam_mulai: datetime.time
    jam_selesai: datetime.time
    kuota_per_sesi: int = Field(default=10, ge=1, le=500)
    aktif: bool = True

    @model_validator(mode="after")
    def _jam(self):
        if self.jam_selesai <= self.jam_mulai:
            raise ValueError("jam_selesai harus setelah jam_mulai")
        return self


class ReservasiPatch(BaseModel):
    status: ReservasiStatus


class UserIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    username: str = Field(pattern=r"^[A-Za-z0-9_.-]{3,50}$")
    nama_lengkap: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=8, max_length=128)
    role_kode: str = Field(min_length=1, max_length=30)


class UserPatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nama_lengkap: str | None = Field(default=None, min_length=2, max_length=100)
    role_kode: str | None = Field(default=None, min_length=1, max_length=30)
    aktif: bool | None = None
    scoped_rs_id: str | None = Field(default=None, max_length=20)
    password: str | None = Field(default=None, min_length=8, max_length=128)


ModerasiStatus = Literal["menunggu", "disetujui", "ditolak"]


class PoliklinikIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    rs_id: str = RS_ID
    kode_poli: str = Field(min_length=2, max_length=24, pattern=r"^[A-Za-z0-9_-]+$")
    nama_poli: str = Field(min_length=3, max_length=100)
    spesialisasi: str = Field(min_length=2, max_length=80)
    lokasi_ruangan: str | None = Field(default=None, max_length=100)
    jam_operasional: str | None = Field(default="Senin-Sabtu, 08:00-15:00 WIB", max_length=60)
    kuota_harian: int = Field(default=30, ge=0, le=1000)
    aktif: bool = True


class UlasanModerasiPatch(BaseModel):
    status_moderasi: ModerasiStatus


# ─── UI ──────────────────────────────────────────────────────────────────────

@ui_router.get("/admin", response_class=HTMLResponse, include_in_schema=False)
@ui_router.get("/admin/", response_class=HTMLResponse, include_in_schema=False)
def admin_page():
    html = (Path(__file__).resolve().parents[1] / "templates" / "admin.html").read_text(encoding="utf-8")
    return HTMLResponse(html, headers={"Cache-Control": "no-store", "X-Frame-Options": "DENY"})


# ─── Auth ────────────────────────────────────────────────────────────────────

def _user_payload(user: dict) -> dict:
    return {"id": user["id"], "username": user["username"], "nama_lengkap": user["nama_lengkap"],
            "role_kode": user["role_kode"], "permissions": sorted(user["permissions"])}


@router.post("/login", summary="Login admin, mengembalikan token Bearer")
def login(body: LoginIn, db: Session = Depends(get_db)):
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_password("dummy-password")
    with tx(db):
        row = db.execute(
            text("SELECT id, username, nama_lengkap, role_kode, password_hash, aktif, failed_attempts, "
                 "(locked_until IS NOT NULL AND locked_until > now()) AS locked "
                 "FROM admin_users WHERE lower(username) = lower(:u)"), {"u": body.username}).mappings().first()
        if row and row["locked"]:
            raise HTTPException(429, f"Akun dikunci sementara {settings.admin_lock_minutes} menit karena terlalu banyak percobaan gagal")
        ok = verify_password(body.password, row["password_hash"] if row else _DUMMY_HASH)
        if not (row and row["aktif"] and ok):
            if row:
                db.execute(text("SELECT set_config('app.aktor', :a, true)"), {"a": row["username"]})
                db.execute(
                    text("UPDATE admin_users SET failed_attempts = failed_attempts + 1, "
                         "locked_until = CASE WHEN failed_attempts + 1 >= :mx THEN now() + make_interval(mins => :mn) ELSE locked_until END "
                         "WHERE id = :id"),
                    {"id": row["id"], "mx": settings.admin_max_failed_logins, "mn": settings.admin_lock_minutes})
                db.commit()
            raise HTTPException(401, "Username atau password salah")
        token = secrets.token_urlsafe(32)
        db.execute(text("SELECT set_config('app.aktor', :a, true)"), {"a": row["username"]})
        db.execute(text("DELETE FROM admin_sessions WHERE expires_at < now()"))
        db.execute(
            text("INSERT INTO admin_sessions (token_hash, user_id, expires_at) "
                 "VALUES (:h, :u, now() + make_interval(hours => :hrs))"),
            {"h": hash_token(token), "u": row["id"], "hrs": settings.admin_session_hours})
        db.execute(text("UPDATE admin_users SET failed_attempts = 0, locked_until = NULL, last_login = now() WHERE id = :id"),
                   {"id": row["id"]})
        perms = db.execute(text("SELECT permission FROM role_permissions WHERE role_kode = :r"),
                           {"r": row["role_kode"]}).scalars().all()
    return {"token": token, "expires_in": settings.admin_session_hours * 3600,
            "user": {"id": row["id"], "username": row["username"], "nama_lengkap": row["nama_lengkap"],
                     "role_kode": row["role_kode"], "permissions": sorted(perms)}}


@router.post("/logout", summary="Akhiri sesi admin")
def logout(authorization: str = Header(default=""), user: dict = Depends(current_admin), db: Session = Depends(get_db)):
    token = authorization.partition(" ")[2].strip()
    with tx(db):
        db.execute(text("DELETE FROM admin_sessions WHERE token_hash = :h"), {"h": hash_token(token)})
    return {"message": "Berhasil keluar"}


@router.get("/me", summary="Profil & hak akses admin yang sedang login")
def me(user: dict = Depends(current_admin)):
    return _user_payload(user)


@router.get("/hospitals", summary="Daftar RS dari RDF (untuk dropdown); rs_id = kunci federasi")
def hospitals(user: dict = Depends(current_admin)):
    from app.services import hospital_repo
    items = hospital_repo.get_all_hospitals()
    return [{"id": h["id"], "nama": h["nama"], "kabkota": h.get("kabkota"), "kelas": h.get("kelas")}
            for h in sorted(items, key=lambda x: x["id"])]


# ─── Dashboard ───────────────────────────────────────────────────────────────

@router.get("/dashboard", summary="Statistik dari view SQL + jumlah RS dari RDF")
def dashboard(user: dict = Depends(require_perm("dashboard.view")), db: Session = Depends(get_db)):
    stats = dict(db.execute(text("SELECT * FROM v_statistik_dashboard")).mappings().one())
    top = _with_names(db.execute(text("SELECT * FROM v_ringkasan_booking_per_rs ORDER BY total DESC, rs_id LIMIT 5")).mappings().all(), "rs_id")
    by_jenis = [dict(r) for r in db.execute(text(
        "SELECT jenis_kamar, COUNT(*) AS total FROM booking_kamar WHERE status <> 'dibatalkan' "
        "GROUP BY jenis_kamar ORDER BY total DESC")).mappings().all()]
    recent = _with_names(db.execute(text(
        "SELECT id, kode_booking, kode_rs, nama_pasien, jenis_kamar, status, created_at "
        "FROM booking_kamar ORDER BY created_at DESC, id DESC LIMIT 6")).mappings().all())
    okupansi = _with_names(db.execute(text(
        "SELECT * FROM v_okupansi_kamar ORDER BY sisa_hari_ini, rs_id LIMIT 6")).mappings().all(), "rs_id")
    try:
        from app.services import hospital_repo
        total_rs = len(hospital_repo.get_all_hospitals())
    except Exception:
        total_rs = None

    okupansi_poli = _with_names(
        db.execute(text("SELECT * FROM v_okupansi_poliklinik ORDER BY sisa_hari_ini ASC, rs_id LIMIT 6")).mappings().all(),
        "rs_id",
    )
    peringkat_rs = _with_names(
        db.execute(text("SELECT * FROM v_peringkat_rs ORDER BY peringkat_rating ASC LIMIT 5")).mappings().all(),
        "rs_id",
    )
    trend_rows = db.execute(text("""
        WITH days AS (
            SELECT generate_series(CURRENT_DATE - INTERVAL '6 days', CURRENT_DATE, '1 day')::date AS tgl
        )
        SELECT
            d.tgl::text AS tanggal,
            COALESCE((SELECT COUNT(*) FROM booking_kamar b WHERE b.created_at::date = d.tgl), 0) AS booking,
            COALESCE((SELECT COUNT(*) FROM reservasi_konsultasi r WHERE r.created_at::date = d.tgl), 0) AS poli
        FROM days d
        ORDER BY d.tgl ASC
    """)).mappings().all()

    return {
        "stats": stats,
        "total_rs_rdf": total_rs,
        "top_rs": top,
        "by_jenis": by_jenis,
        "recent_booking": recent,
        "okupansi": okupansi,
        "okupansi_poliklinik": okupansi_poli,
        "peringkat_rs": peringkat_rs,
        "trend_harian": [dict(r) for r in trend_rows],
    }


@router.get("/dashboard/export.csv", summary="Ekspor ringkasan operasional ke file CSV")
def export_dashboard_csv(user: dict = Depends(require_perm("dashboard.view")), db: Session = Depends(get_db)):
    stats = dict(db.execute(text("SELECT * FROM v_statistik_dashboard")).mappings().one())
    top = _with_names(db.execute(text("SELECT * FROM v_ringkasan_booking_per_rs ORDER BY total DESC, rs_id LIMIT 15")).mappings().all(), "rs_id")
    by_jenis = db.execute(text(
        "SELECT jenis_kamar, COUNT(*) AS total FROM booking_kamar WHERE status <> 'dibatalkan' "
        "GROUP BY jenis_kamar ORDER BY total DESC"
    )).mappings().all()

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["LAPORAN RINGKASAN OPERASIONAL CARISEHAT"])
    w.writerow(["Dicetak Oleh", user.get("username", "-"), "Waktu", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
    w.writerow([])
    w.writerow(["INDIKATOR UTAMA", "NILAI"])
    for k, v in stats.items():
        w.writerow([k, v])
    w.writerow([])
    w.writerow(["BOOKING AKTIF PER KELAS KAMAR", "TOTAL PESANAN"])
    for r in by_jenis:
        w.writerow([r["jenis_kamar"], r["total"]])
    w.writerow([])
    w.writerow(["RS ID", "NAMA RUMAH SAKIT", "TOTAL BOOKING", "MENUNGGU", "DIKONFIRMASI"])
    for r in top:
        w.writerow([r.get("rs_id", ""), r.get("nama_rs", ""), r.get("total", 0), r.get("menunggu", 0), r.get("dikonfirmasi", 0)])

    csv_bytes = ("﻿" + buf.getvalue()).encode("utf-8")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="laporan_operasional_carisehat.csv"'},
    )


# ─── Booking CRUD ────────────────────────────────────────────────────────────

_BOOKING_COLS = ("b.id, b.kode_booking, b.kode_rs, b.nama_pasien, b.no_telp, b.tanggal_masuk, "
                 "b.tanggal_keluar, b.jenis_kamar, b.catatan, b.status, b.created_at, b.updated_at")


@router.get("/bookings", summary="Daftar booking (filter, cari, paginasi)")
def list_bookings(status: str = "", kode_rs: str = "", q: str = "", limit: int = Query(20, ge=1, le=200),
                  offset: int = Query(0, ge=0), user: dict = Depends(require_perm("booking.read")),
                  db: Session = Depends(get_db)):
    p = {"status": status, "rs": kode_rs, "q": q, "ql": _like(q), "limit": limit, "offset": offset}
    where = ("WHERE (:status = '' OR b.status = :status) AND (:rs = '' OR b.kode_rs = :rs) "
             "AND (:q = '' OR b.nama_pasien ILIKE :ql OR b.kode_booking ILIKE :ql OR b.no_telp ILIKE :ql)")
    total = db.execute(text("SELECT COUNT(*) FROM booking_kamar b " + where), p).scalar_one()
    rows = db.execute(text(f"SELECT {_BOOKING_COLS} FROM booking_kamar b {where} "
                           "ORDER BY b.created_at DESC, b.id DESC LIMIT :limit OFFSET :offset"), p).mappings().all()
    return {"total": total, "items": _with_names(rows)}


@router.get("/bookings/{bid}")
def get_booking(bid: int, user: dict = Depends(require_perm("booking.read")), db: Session = Depends(get_db)):
    row = db.execute(text(f"SELECT {_BOOKING_COLS} FROM booking_kamar b WHERE b.id = :id"), {"id": bid}).mappings().first()
    if not row:
        raise HTTPException(404, "Booking tidak ditemukan")
    return _with_names([row])[0]


@router.post("/bookings", status_code=201, summary="Buat booking (lewat sp_buat_booking: cek kuota atomik)")
def create_booking(body: BookingIn, user: dict = Depends(require_perm("booking.write")), db: Session = Depends(get_db)):
    _need_rs(body.kode_rs)
    with tx(db):
        set_actor(db, user)
        new_id = None
        for _ in range(5):
            try:
                with db.begin_nested():
                    new_id = db.execute(
                        text("SELECT sp_buat_booking(:kode,:rs,:pasien,:telp,:masuk,:keluar,:jenis,:catatan)"),
                        dict(kode=_gen("BK"), rs=body.kode_rs, pasien=body.nama_pasien, telp=body.no_telp,
                             masuk=body.tanggal_masuk, keluar=body.tanggal_keluar, jenis=body.jenis_kamar,
                             catatan=body.catatan)).scalar_one()
                break
            except IntegrityError as exc:
                c = getattr(getattr(exc.orig, "diag", None), "constraint_name", "") or ""
                if "kode_booking" not in c:
                    raise
        if new_id is None:
            raise HTTPException(409, "Gagal membuat kode booking unik; coba lagi")
        if body.status != "menunggu":
            db.execute(text("UPDATE booking_kamar SET status = :s WHERE id = :id"), {"s": body.status, "id": new_id})
    return get_booking(new_id, user, db)


def _lock_room(db: Session, rs_id: str, jenis_kamar: str) -> None:
    db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"),
        {"k": f"booking:{rs_id}:{jenis_kamar}"},
    )


def _check_room_quota_reduction(db: Session, rs_id: str, jenis_kamar: str, new_cap: int) -> None:
    _lock_room(db, rs_id, jenis_kamar)
    peak = db.execute(
        text("""
            WITH active_b AS (
              SELECT GREATEST(tanggal_masuk, fn_hari_ini_wib()) AS d_start,
                     COALESCE(tanggal_keluar, tanggal_masuk + 1) AS d_end
              FROM booking_kamar
              WHERE kode_rs = :rs AND jenis_kamar = :j AND status <> 'dibatalkan'
                AND COALESCE(tanggal_keluar, tanggal_masuk + 1) > fn_hari_ini_wib()
            ),
            bounds AS (SELECT DISTINCT d_start AS d FROM active_b)
            SELECT COALESCE(MAX((
              SELECT COUNT(*) FROM active_b a WHERE a.d_start <= b.d AND b.d < a.d_end
            )), 0) FROM bounds b
        """),
        {"rs": rs_id, "j": jenis_kamar},
    ).scalar_one()
    if int(new_cap) < int(peak):
        raise HTTPException(409, f"Kapasitas {jenis_kamar} ({new_cap}) tidak boleh lebih kecil dari booking aktif ({peak} kamar)")


def _check_room_booking_capacity(
    db: Session, kode_rs: str, jenis_kamar: str, t_masuk, t_keluar, exclude_id: int | None = None
) -> None:
    _lock_room(db, kode_rs, jenis_kamar)
    sisa = db.execute(
        text("SELECT fn_sisa_kamar(:rs,:j,:m,:k,:ex)"),
        {"rs": kode_rs, "j": jenis_kamar, "m": t_masuk, "k": t_keluar, "ex": exclude_id},
    ).scalar_one()
    if int(sisa) <= 0:
        raise HTTPException(409, f"Kamar {jenis_kamar} penuh pada periode yang dipilih")


def _lock_poli_slot(db: Session, jadwal_id: int, tanggal) -> None:
    db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"),
        {"k": f"poli_antrean:{jadwal_id}:{tanggal}"},
    )


def _check_poli_quota_reduction(db: Session, pid: int, new_cap: int) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"poli_cap:{pid}"})
    peak = db.execute(
        text("""
            SELECT COALESCE(MAX(cnt), 0) FROM (
              SELECT r.tanggal, COUNT(*) AS cnt
              FROM reservasi_konsultasi r
              JOIN jadwal_konsultasi j ON j.id = r.jadwal_id
              WHERE j.poliklinik_id = :pid AND r.status <> 'dibatalkan'
                AND r.tanggal >= fn_hari_ini_wib()
              GROUP BY r.tanggal
            ) t
        """),
        {"pid": pid},
    ).scalar_one()
    if int(new_cap) < int(peak):
        raise HTTPException(409, f"Kuota harian poliklinik ({new_cap}) tidak boleh lebih kecil dari reservasi aktif ({peak} pasien)")


def _check_jadwal_quota_reduction(db: Session, jid: int, new_cap: int) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": f"jadwal_cap:{jid}"})
    peak = db.execute(
        text("""
            SELECT COALESCE(MAX(cnt), 0) FROM (
              SELECT tanggal, COUNT(*) AS cnt
              FROM reservasi_konsultasi
              WHERE jadwal_id = :jid AND status <> 'dibatalkan'
                AND tanggal >= fn_hari_ini_wib()
              GROUP BY tanggal
            ) t
        """),
        {"jid": jid},
    ).scalar_one()
    if int(new_cap) < int(peak):
        raise HTTPException(409, f"Kuota per sesi ({new_cap}) tidak boleh lebih kecil dari reservasi aktif ({peak} pasien)")


def _check_reservasi_capacity(db: Session, jadwal_id: int, tanggal, exclude_id: int | None = None) -> None:
    _lock_poli_slot(db, jadwal_id, tanggal)
    j = db.execute(
        text("SELECT id, poliklinik_id, kuota_per_sesi, aktif FROM jadwal_konsultasi WHERE id = :id"),
        {"id": jadwal_id},
    ).mappings().first()
    if not j:
        raise HTTPException(404, "Jadwal konsultasi tidak ditemukan")
    used_sesi = db.execute(
        text("""
            SELECT COUNT(*) FROM reservasi_konsultasi
            WHERE jadwal_id = :jid AND tanggal = :tgl AND status <> 'dibatalkan'
              AND (:ex IS NULL OR id <> :ex)
        """),
        {"jid": jadwal_id, "tgl": tanggal, "ex": exclude_id},
    ).scalar_one()
    if int(used_sesi) >= int(j["kuota_per_sesi"]):
        raise HTTPException(409, "Kuota sesi dokter pada tanggal tersebut sudah penuh")
    if j["poliklinik_id"] is not None:
        poli_cap = db.execute(
            text("SELECT kuota_harian FROM poliklinik WHERE id = :pid"),
            {"pid": j["poliklinik_id"]},
        ).scalar_one_or_none()
        if poli_cap is not None:
            used_poli = db.execute(
                text("""
                    SELECT COUNT(*) FROM reservasi_konsultasi r
                    JOIN jadwal_konsultasi jk ON jk.id = r.jadwal_id
                    WHERE jk.poliklinik_id = :pid AND r.tanggal = :tgl AND r.status <> 'dibatalkan'
                      AND (:ex IS NULL OR r.id <> :ex)
                """),
                {"pid": j["poliklinik_id"], "tgl": tanggal, "ex": exclude_id},
            ).scalar_one()
            if int(used_poli) >= int(poli_cap):
                raise HTTPException(409, "Kuota harian unit poliklinik pada tanggal tersebut sudah penuh")


@router.put("/bookings/{bid}", summary="Ubah booking; kuota dicek ulang bila kamar/tanggal berubah")
def update_booking(bid: int, body: BookingPatch, user: dict = Depends(require_perm("booking.write")),
                   db: Session = Depends(get_db)):
    changes = body.model_dump(exclude_unset=True)
    if "kode_rs" in changes:
        _need_rs(changes["kode_rs"])
    with tx(db):
        set_actor(db, user)
        cur = db.execute(text("SELECT * FROM booking_kamar WHERE id = :id FOR UPDATE"), {"id": bid}).mappings().first()
        if not cur:
            raise HTTPException(404, "Booking tidak ditemukan")
        _enforce_rs_scope(user, cur["kode_rs"])
        new = {**dict(cur), **changes}
        _enforce_rs_scope(user, new["kode_rs"])
        if new["tanggal_keluar"] and new["tanggal_keluar"] < new["tanggal_masuk"]:
            raise HTTPException(422, "tanggal_keluar harus >= tanggal_masuk")
        affects = any(k in changes for k in ("kode_rs", "jenis_kamar", "tanggal_masuk", "tanggal_keluar"))
        reactivating = cur["status"] == "dibatalkan" and new["status"] != "dibatalkan"
        if new["status"] != "dibatalkan" and (affects or reactivating):
            _check_room_booking_capacity(
                db, new["kode_rs"], new["jenis_kamar"], new["tanggal_masuk"], new["tanggal_keluar"], exclude_id=bid
            )
        db.execute(
            text("UPDATE booking_kamar SET kode_rs=:kode_rs, nama_pasien=:nama_pasien, no_telp=:no_telp, "
                 "tanggal_masuk=:tanggal_masuk, tanggal_keluar=:tanggal_keluar, jenis_kamar=:jenis_kamar, "
                 "catatan=:catatan, status=:status WHERE id=:id"),
            {k: new[k] for k in ("kode_rs", "nama_pasien", "no_telp", "tanggal_masuk", "tanggal_keluar",
                                 "jenis_kamar", "catatan", "status")} | {"id": bid})
    return get_booking(bid, user, db)


@router.delete("/bookings/{bid}", summary="Hapus permanen booking (khusus superadmin)")
def delete_booking(bid: int, user: dict = Depends(require_perm("booking.delete")), db: Session = Depends(get_db)):
    with tx(db):
        set_actor(db, user)
        db.execute(text("DELETE FROM booking_idempotency WHERE booking_id = :id"), {"id": bid})
        n = db.execute(text("DELETE FROM booking_kamar WHERE id = :id"), {"id": bid}).rowcount
        if not n:
            raise HTTPException(404, "Booking tidak ditemukan")
    return {"message": "Booking dihapus", "id": bid}


# ─── Kuota kamar ─────────────────────────────────────────────────────────────

@router.get("/kuota", summary="Kuota kamar per RS + okupansi hari ini (view v_okupansi_kamar)")
def list_kuota(rs_id: str = "", user: dict = Depends(require_perm("kuota.read")), db: Session = Depends(get_db)):
    rs_id = _enforce_rs_scope(user, rs_id)
    rows = db.execute(text("SELECT rs_id, jenis_kamar, kapasitas, terisi_hari_ini, sisa_hari_ini FROM v_okupansi_kamar "
                           "WHERE (:rs = '' OR rs_id = :rs) ORDER BY rs_id, jenis_kamar"), {"rs": rs_id}).mappings().all()
    return {"default_kapasitas": 5, "items": _with_names(rows, "rs_id")}


@router.post("/kuota", summary="Tambah/ubah kapasitas kamar (upsert)")
def upsert_kuota(body: KuotaIn, user: dict = Depends(require_perm("kuota.write")), db: Session = Depends(get_db)):
    _need_rs(body.rs_id)
    _enforce_rs_scope(user, body.rs_id)
    with tx(db):
        set_actor(db, user)
        _check_room_quota_reduction(db, body.rs_id, body.jenis_kamar, body.kapasitas)
        db.execute(text("INSERT INTO kuota_kamar (rs_id, jenis_kamar, kapasitas) VALUES (:rs,:j,:k) "
                        "ON CONFLICT (rs_id, jenis_kamar) DO UPDATE SET kapasitas = EXCLUDED.kapasitas"),
                   {"rs": body.rs_id, "j": body.jenis_kamar, "k": body.kapasitas})
    return {"message": "Kuota disimpan", **body.model_dump()}


class KuotaStepIn(BaseModel):
    rs_id: str = RS_ID
    jenis_kamar: RoomType
    delta: int = Field(ge=-50, le=50)


class IgdStatusIn(BaseModel):
    rs_id: str = RS_ID
    status_igd: Literal["normal", "siaga", "penuh"]
    catatan: str = Field(default="", max_length=200)


def _ensure_igd_status_table(db: Session) -> None:
    # Tabel status_igd_rs sudah dibuat oleh migrasi 005_least_privilege.up.sql.
    # Fungsi ini dipertahankan sebagai no-op untuk kompatibilitas backward
    # (dipanggil oleh get_igd_status dan step_kuota).
    pass


@router.patch("/kuota/step", summary="Ubah cepat kapasitas kamar (+1 / -1) secara atomik")
def step_kuota(body: KuotaStepIn, user: dict = Depends(require_perm("kuota.write")), db: Session = Depends(get_db)):
    _need_rs(body.rs_id)
    _enforce_rs_scope(user, body.rs_id)
    with tx(db):
        set_actor(db, user)
        _lock_room(db, body.rs_id, body.jenis_kamar)
        cur = db.execute(
            text("SELECT kapasitas FROM kuota_kamar WHERE rs_id = :rs AND jenis_kamar = :j"),
            {"rs": body.rs_id, "j": body.jenis_kamar},
        ).scalar_one_or_none()
        base_cap = int(cur) if cur is not None else 5
        new_cap = max(0, min(1000, base_cap + body.delta))
        if new_cap < base_cap:
            _check_room_quota_reduction(db, body.rs_id, body.jenis_kamar, new_cap)
        db.execute(
            text("""
                INSERT INTO kuota_kamar (rs_id, jenis_kamar, kapasitas)
                VALUES (:rs, :j, :k)
                ON CONFLICT (rs_id, jenis_kamar) DO UPDATE SET kapasitas = EXCLUDED.kapasitas
            """),
            {"rs": body.rs_id, "j": body.jenis_kamar, "k": new_cap},
        )
    return {"message": f"Kapasitas {body.jenis_kamar} diperbarui ke {new_cap}", "kapasitas": new_cap}


@router.get("/igd-status", summary="Daftar status siaga IGD per rumah sakit")
def list_igd_status(user: dict = Depends(require_perm("kuota.read")), db: Session = Depends(get_db)):
    _ensure_igd_status_table(db)
    db.commit()
    rows = db.execute(text(
        "SELECT rs_id, status_igd, catatan, updated_by, updated_at FROM status_igd_rs ORDER BY updated_at DESC"
    )).mappings().all()
    return {"items": _with_names(rows, "rs_id")}


@router.post("/igd-status", summary="Atur status operasional IGD (normal / siaga / penuh)")
def upsert_igd_status(body: IgdStatusIn, user: dict = Depends(require_perm("kuota.write")), db: Session = Depends(get_db)):
    _need_rs(body.rs_id)
    with tx(db):
        _ensure_igd_status_table(db)
        set_actor(db, user)
        db.execute(
            text("""
                INSERT INTO status_igd_rs (rs_id, status_igd, catatan, updated_by, updated_at)
                VALUES (:rs, :st, :cat, :by, NOW())
                ON CONFLICT (rs_id) DO UPDATE SET
                    status_igd = EXCLUDED.status_igd,
                    catatan = EXCLUDED.catatan,
                    updated_by = EXCLUDED.updated_by,
                    updated_at = NOW()
            """),
            {
                "rs": body.rs_id,
                "st": body.status_igd,
                "cat": body.catatan.strip(),
                "by": user.get("username", "admin"),
            },
        )
    return {"message": f"Status IGD diperbarui ke {body.status_igd.upper()}", **body.model_dump()}


@router.delete("/kuota/{rs_id}/{jenis_kamar}", summary="Hapus pengaturan kuota (kembali ke default)")
def delete_kuota(rs_id: str, jenis_kamar: str, user: dict = Depends(require_perm("kuota.write")),
                 db: Session = Depends(get_db)):
    with tx(db):
        set_actor(db, user)
        n = db.execute(text("DELETE FROM kuota_kamar WHERE rs_id = :rs AND jenis_kamar = :j"),
                       {"rs": rs_id, "j": jenis_kamar}).rowcount
        if not n:
            raise HTTPException(404, "Pengaturan kuota tidak ditemukan")
    return {"message": "Kuota dihapus (memakai default)"}


# ─── Jadwal konsultasi ───────────────────────────────────────────────────────

_JADWAL_SQL = ("SELECT id, rs_id, nama_dokter, spesialisasi, hari, to_char(jam_mulai,'HH24:MI') AS jam_mulai, "
               "to_char(jam_selesai,'HH24:MI') AS jam_selesai, kuota_per_sesi, aktif FROM jadwal_konsultasi ")


@router.get("/jadwal", summary="Daftar jadwal konsultasi dokter")
def list_jadwal(rs_id: str = "", user: dict = Depends(require_perm("jadwal.read")), db: Session = Depends(get_db)):
    rs_id = _enforce_rs_scope(user, rs_id)
    rows = db.execute(text(_JADWAL_SQL + "WHERE (:rs = '' OR rs_id = :rs) ORDER BY rs_id, hari, jam_mulai"),
                      {"rs": rs_id}).mappings().all()
    return {"items": _with_names(rows, "rs_id")}


@router.post("/jadwal", status_code=201)
def create_jadwal(body: JadwalIn, user: dict = Depends(require_perm("jadwal.write")), db: Session = Depends(get_db)):
    _need_rs(body.rs_id)
    with tx(db):
        set_actor(db, user)
        new_id = db.execute(
            text("INSERT INTO jadwal_konsultasi (rs_id,nama_dokter,spesialisasi,hari,jam_mulai,jam_selesai,kuota_per_sesi,aktif) "
                 "VALUES (:rs_id,:nama_dokter,:spesialisasi,:hari,:jam_mulai,:jam_selesai,:kuota_per_sesi,:aktif) RETURNING id"),
            body.model_dump()).scalar_one()
    return {"message": "Jadwal dibuat", "id": new_id}


@router.put("/jadwal/{jid}")
def update_jadwal(jid: int, body: JadwalIn, user: dict = Depends(require_perm("jadwal.write")),
                  db: Session = Depends(get_db)):
    _need_rs(body.rs_id)
    _enforce_rs_scope(user, body.rs_id)
    with tx(db):
        set_actor(db, user)
        cur = db.execute(text("SELECT id, rs_id FROM jadwal_konsultasi WHERE id = :id FOR UPDATE"), {"id": jid}).mappings().first()
        if not cur:
            raise HTTPException(404, "Jadwal tidak ditemukan")
        _enforce_rs_scope(user, cur["rs_id"])
        _check_jadwal_quota_reduction(db, jid, body.kuota_per_sesi)
        db.execute(
            text("UPDATE jadwal_konsultasi SET rs_id=:rs_id, nama_dokter=:nama_dokter, spesialisasi=:spesialisasi, "
                 "hari=:hari, jam_mulai=:jam_mulai, jam_selesai=:jam_selesai, kuota_per_sesi=:kuota_per_sesi, "
                 "aktif=:aktif WHERE id=:id"), body.model_dump() | {"id": jid})
    return {"message": "Jadwal diperbarui", "id": jid}


@router.delete("/jadwal/{jid}")
def delete_jadwal(jid: int, user: dict = Depends(require_perm("jadwal.write")), db: Session = Depends(get_db)):
    with tx(db):
        set_actor(db, user)
        n = db.execute(text("DELETE FROM jadwal_konsultasi WHERE id = :id"), {"id": jid}).rowcount
        if not n:
            raise HTTPException(404, "Jadwal tidak ditemukan")
    return {"message": "Jadwal dihapus", "id": jid}


# ─── Reservasi konsultasi ────────────────────────────────────────────────────

@router.get("/reservasi", summary="Daftar reservasi konsultasi")
def list_reservasi(status: str = "", q: str = "", limit: int = Query(20, ge=1, le=200), offset: int = Query(0, ge=0),
                   user: dict = Depends(require_perm("reservasi.read")), db: Session = Depends(get_db)):
    p = {"status": status, "q": q, "ql": _like(q), "limit": limit, "offset": offset}
    where = ("WHERE (:status = '' OR r.status = :status) AND "
             "(:q = '' OR r.nama_pasien ILIKE :ql OR r.kode_reservasi ILIKE :ql OR r.no_telp ILIKE :ql)")
    total = db.execute(text("SELECT COUNT(*) FROM reservasi_konsultasi r " + where), p).scalar_one()
    rows = db.execute(text(
        "SELECT r.id, r.kode_reservasi, r.rs_id, r.nama_pasien, r.no_telp, r.tanggal, r.keluhan, r.status, "
        "r.created_at, j.nama_dokter, j.spesialisasi, to_char(j.jam_mulai,'HH24:MI') AS jam_mulai, "
        "to_char(j.jam_selesai,'HH24:MI') AS jam_selesai "
        "FROM reservasi_konsultasi r JOIN jadwal_konsultasi j ON j.id = r.jadwal_id " + where +
        " ORDER BY r.created_at DESC, r.id DESC LIMIT :limit OFFSET :offset"), p).mappings().all()
    return {"total": total, "items": _with_names(rows, "rs_id")}


@router.put("/reservasi/{rid}")
def update_reservasi(rid: int, body: ReservasiPatch, user: dict = Depends(require_perm("reservasi.write")),
                     db: Session = Depends(get_db)):
    with tx(db):
        set_actor(db, user)
        cur = db.execute(
            text("SELECT id, jadwal_id, rs_id, tanggal, status FROM reservasi_konsultasi WHERE id = :id FOR UPDATE"),
            {"id": rid},
        ).mappings().first()
        if not cur:
            raise HTTPException(404, "Reservasi tidak ditemukan")
        _enforce_rs_scope(user, cur["rs_id"])
        if cur["status"] == "dibatalkan" and body.status != "dibatalkan":
            _check_reservasi_capacity(db, cur["jadwal_id"], cur["tanggal"], exclude_id=rid)
        db.execute(text("UPDATE reservasi_konsultasi SET status = :s WHERE id = :id"),
                   {"s": body.status, "id": rid})
    return {"message": "Status diperbarui", "id": rid, "status": body.status}


@router.delete("/reservasi/{rid}")
def delete_reservasi(rid: int, user: dict = Depends(require_perm("reservasi.write")), db: Session = Depends(get_db)):
    with tx(db):
        set_actor(db, user)
        n = db.execute(text("DELETE FROM reservasi_konsultasi WHERE id = :id"), {"id": rid}).rowcount
        if not n:
            raise HTTPException(404, "Reservasi tidak ditemukan")
    return {"message": "Reservasi dihapus", "id": rid}


# ─── Pengguna & hak akses ────────────────────────────────────────────────────

@router.get("/roles", summary="Role beserta permission-nya")
def list_roles(user: dict = Depends(require_perm("user.manage")), db: Session = Depends(get_db)):
    roles = db.execute(text("SELECT kode, deskripsi FROM roles ORDER BY kode")).mappings().all()
    perms = db.execute(text("SELECT role_kode, permission FROM role_permissions ORDER BY permission")).mappings().all()
    return [{**dict(r), "permissions": [p["permission"] for p in perms if p["role_kode"] == r["kode"]]} for r in roles]


def _enforce_rs_scope(user: dict, requested_rs: str = "") -> str:
    scoped = (user.get("scoped_rs_id") or "").strip()
    if scoped:
        if requested_rs and requested_rs != scoped:
            raise HTTPException(403, f"Akun ini hanya memiliki akses operasional untuk RS '{scoped}'.")
        return scoped
    return requested_rs


_USER_COLS = "id, username, nama_lengkap, role_kode, scoped_rs_id, aktif, last_login, created_at"


@router.get("/users")
def list_users(user: dict = Depends(require_perm("user.manage")), db: Session = Depends(get_db)):
    return {"items": [dict(r) for r in db.execute(text(f"SELECT {_USER_COLS} FROM admin_users ORDER BY id")).mappings().all()]}


def _check_role(db: Session, role: str):
    if not db.execute(text("SELECT 1 FROM roles WHERE kode = :r"), {"r": role}).first():
        raise HTTPException(422, f"Role '{role}' tidak dikenal")


def _other_superadmins(db: Session, exclude_id: int) -> int:
    return db.execute(text("SELECT COUNT(*) FROM admin_users WHERE role_kode='superadmin' AND aktif AND id <> :id"),
                      {"id": exclude_id}).scalar_one()


@router.post("/users", status_code=201)
def create_user(body: UserIn, user: dict = Depends(require_perm("user.manage")), db: Session = Depends(get_db)):
    with tx(db):
        set_actor(db, user)
        _check_role(db, body.role_kode)
        sc_rs = (body.scoped_rs_id or "").strip() or None
        if sc_rs:
            _need_rs(sc_rs)
        new_id = db.execute(
            text("INSERT INTO admin_users (username, password_hash, nama_lengkap, role_kode, scoped_rs_id) "
                 "VALUES (:u,:p,:n,:r,:sc) RETURNING id"),
            {"u": body.username, "p": hash_password(body.password), "n": body.nama_lengkap, "r": body.role_kode, "sc": sc_rs}).scalar_one()
    return {"message": "Pengguna dibuat", "id": new_id}


@router.put("/users/{uid}")
def update_user(uid: int, body: UserPatch, user: dict = Depends(require_perm("user.manage")),
                db: Session = Depends(get_db)):
    ch = body.model_dump(exclude_unset=True)
    with tx(db):
        set_actor(db, user)
        cur = db.execute(text("SELECT id, role_kode, aktif FROM admin_users WHERE id = :id FOR UPDATE"), {"id": uid}).mappings().first()
        if not cur:
            raise HTTPException(404, "Pengguna tidak ditemukan")
        if "role_kode" in ch:
            _check_role(db, ch["role_kode"])
        new_role = ch.get("role_kode", cur["role_kode"])
        new_aktif = ch.get("aktif", cur["aktif"])
        if uid == user["id"] and (not new_aktif or new_role != "superadmin"):
            raise HTTPException(400, "Anda tidak dapat menonaktifkan atau menurunkan role akun sendiri")
        if cur["role_kode"] == "superadmin" and cur["aktif"] and (new_role != "superadmin" or not new_aktif) \
                and _other_superadmins(db, uid) == 0:
            raise HTTPException(400, "Minimal harus ada satu superadmin aktif")
        if "nama_lengkap" in ch:
            db.execute(text("UPDATE admin_users SET nama_lengkap = :v WHERE id = :id"), {"v": ch["nama_lengkap"], "id": uid})
        db.execute(text("UPDATE admin_users SET role_kode = :r, aktif = :a WHERE id = :id"),
                   {"r": new_role, "a": new_aktif, "id": uid})
        if ch.get("password"):
            db.execute(text("UPDATE admin_users SET password_hash = :p, failed_attempts = 0, locked_until = NULL WHERE id = :id"),
                       {"p": hash_password(ch["password"]), "id": uid})
        if uid != user["id"] and (ch.get("password") or "aktif" in ch or "role_kode" in ch):
            db.execute(text("DELETE FROM admin_sessions WHERE user_id = :id"), {"id": uid})  # paksa login ulang
    return {"message": "Pengguna diperbarui", "id": uid}


@router.delete("/users/{uid}")
def delete_user(uid: int, user: dict = Depends(require_perm("user.manage")), db: Session = Depends(get_db)):
    if uid == user["id"]:
        raise HTTPException(400, "Anda tidak dapat menghapus akun sendiri")
    with tx(db):
        set_actor(db, user)
        cur = db.execute(text("SELECT role_kode, aktif FROM admin_users WHERE id = :id FOR UPDATE"), {"id": uid}).mappings().first()
        if not cur:
            raise HTTPException(404, "Pengguna tidak ditemukan")
        if cur["role_kode"] == "superadmin" and cur["aktif"] and _other_superadmins(db, uid) == 0:
            raise HTTPException(400, "Minimal harus ada satu superadmin aktif")
        db.execute(text("DELETE FROM admin_users WHERE id = :id"), {"id": uid})
    return {"message": "Pengguna dihapus", "id": uid}


# ─── Audit log ───────────────────────────────────────────────────────────────

@router.get("/audit", summary="Audit log perubahan data (diisi trigger database)")
def list_audit(tabel: str = "", aktor: str = "", limit: int = Query(30, ge=1, le=200), offset: int = Query(0, ge=0),
               user: dict = Depends(require_perm("audit.read")), db: Session = Depends(get_db)):
    p = {"t": tabel, "a": aktor, "limit": limit, "offset": offset}
    where = "WHERE (:t = '' OR tabel = :t) AND (:a = '' OR aktor = :a)"
    total = db.execute(text("SELECT COUNT(*) FROM audit_log " + where), p).scalar_one()
    rows = db.execute(text("SELECT id, waktu, aktor, aksi, tabel, record_id, data_lama, data_baru FROM audit_log " + where +
                           " ORDER BY id DESC LIMIT :limit OFFSET :offset"), p).mappings().all()
    return {"total": total, "items": [dict(r) for r in rows]}


_ROLLBACK_TABLE_PERM = {
    "booking_kamar": "booking.write",
    "kuota_kamar": "kuota.write",
    "jadwal_konsultasi": "jadwal.write",
    "reservasi_konsultasi": "reservasi.write",
    "poliklinik": "poliklinik.write",
    "ulasan_rs": "ulasan.moderate",
    "admin_users": "user.manage",
}


def _as_dict(val):
    if val is None:
        return None
    if isinstance(val, str):
        return json.loads(val)
    return dict(val)


def _parse_audit_date(val) -> datetime.date | None:
    if val is None or isinstance(val, datetime.date) and not isinstance(val, datetime.datetime):
        return val
    if isinstance(val, datetime.datetime):
        return val.date()
    return datetime.date.fromisoformat(str(val)[:10])


def _resolve_rollback_rs_id(db: Session, tabel: str, payload: dict) -> str:
    if not payload:
        return ""
    if tabel == "booking_kamar":
        return str(payload.get("kode_rs") or "")
    if tabel in {"kuota_kamar", "poliklinik", "ulasan_rs"}:
        return str(payload.get("rs_id") or "")
    if tabel == "jadwal_konsultasi":
        pid = payload.get("poliklinik_id")
        if pid is not None:
            rs = db.execute(
                text("SELECT rs_id FROM poliklinik WHERE id = :pid"),
                {"pid": int(pid)},
            ).scalar_one_or_none()
            if rs:
                return str(rs)
        jid = payload.get("id")
        if jid is not None:
            rs = db.execute(
                text("SELECT p.rs_id FROM jadwal_konsultasi j JOIN poliklinik p ON p.id = j.poliklinik_id WHERE j.id = :jid"),
                {"jid": int(jid)},
            ).scalar_one_or_none()
            if rs:
                return str(rs)
        return ""
    if tabel == "reservasi_konsultasi":
        jid = payload.get("jadwal_id")
        if jid is not None:
            rs = db.execute(
                text("SELECT p.rs_id FROM jadwal_konsultasi j JOIN poliklinik p ON p.id = j.poliklinik_id WHERE j.id = :jid"),
                {"jid": int(jid)},
            ).scalar_one_or_none()
            if rs:
                return str(rs)
        rid = payload.get("id")
        if rid is not None:
            rs = db.execute(
                text(
                    "SELECT p.rs_id FROM reservasi_konsultasi r "
                    "JOIN jadwal_konsultasi j ON j.id = r.jadwal_id "
                    "JOIN poliklinik p ON p.id = j.poliklinik_id "
                    "WHERE r.id = :rid"
                ),
                {"rid": int(rid)},
            ).scalar_one_or_none()
            if rs:
                return str(rs)
        return ""
    return ""


def _validate_rollback_restore_state(db: Session, tabel: str, payload: dict, exclude_id: int | None = None) -> None:
    """Validasi kapasitas, status, dan tanggal sebelum memulihkan/mengembalikan record."""
    if tabel == "kuota_kamar":
        _check_room_quota_reduction(db, str(payload["rs_id"]), str(payload["jenis_kamar"]), int(payload["kapasitas"]))
    elif tabel == "poliklinik":
        _check_poli_quota_reduction(db, int(payload["id"]), int(payload["kuota_harian"]))
    elif tabel == "jadwal_konsultasi":
        _check_jadwal_quota_reduction(db, int(payload["id"]), int(payload["kuota_per_sesi"]))
    elif tabel == "booking_kamar":
        if str(payload.get("status") or "") != "dibatalkan":
            t_masuk = _parse_audit_date(payload.get("tanggal_masuk"))
            t_keluar = _parse_audit_date(payload.get("tanggal_keluar")) or t_masuk
            if t_masuk is None:
                raise HTTPException(status_code=422, detail="Snapshot tanggal_masuk tidak valid untuk pemulihan.")
            if t_keluar < t_masuk:
                raise HTTPException(status_code=422, detail="tanggal_keluar harus >= tanggal_masuk.")
            _check_room_booking_capacity(
                db,
                str(payload["kode_rs"]),
                str(payload["jenis_kamar"]),
                t_masuk,
                t_keluar,
                exclude_id=exclude_id,
            )
    elif tabel == "reservasi_konsultasi":
        if str(payload.get("status") or "") != "dibatalkan":
            tgl = _parse_audit_date(payload.get("tanggal"))
            if tgl is None:
                raise HTTPException(status_code=422, detail="Snapshot tanggal tidak valid untuk pemulihan.")
            _check_reservasi_capacity(db, int(payload["jadwal_id"]), tgl, exclude_id=exclude_id)


@router.post("/audit/{audit_id}/rollback", summary="Pulihkan data berdasarkan catatan audit_log (1-Click Rollback)")
def rollback_audit_entry(
    audit_id: int,
    user: dict = Depends(require_perm("audit.read")),
    db: Session = Depends(get_db),
):
    with tx(db):
        row = db.execute(
            text("SELECT id, aksi, tabel, record_id, data_lama, data_baru FROM audit_log WHERE id = :id"),
            {"id": audit_id},
        ).mappings().first()
        if not row:
            raise HTTPException(status_code=404, detail="Catatan audit tidak ditemukan.")

        tabel = row["tabel"]
        aksi = (row["aksi"] or "").upper()
        req_perm = _ROLLBACK_TABLE_PERM.get(tabel)
        if not req_perm:
            raise HTTPException(status_code=400, detail=f"Modul '{tabel}' tidak mendukung rollback otomatis.")

        perms = set(user.get("permissions") or [])
        if req_perm not in perms:
            raise HTTPException(status_code=403, detail=f"Membutuhkan izin '{req_perm}' untuk memulihkan modul {tabel}.")

        data_lama = _as_dict(row["data_lama"])
        data_baru = _as_dict(row["data_baru"])
        payload_ref = data_lama if aksi in {"UPDATE", "DELETE"} else data_baru

        if user.get("scoped_rs_id"):
            if tabel == "admin_users":
                raise HTTPException(status_code=403, detail="Operator RS tidak diizinkan melakukan rollback pada akun pengguna.")
            target_rs = _resolve_rollback_rs_id(db, tabel, payload_ref or {})
            if not target_rs:
                raise HTTPException(status_code=403, detail="Cakupan rumah sakit catatan audit tidak dapat diverifikasi.")
            _enforce_rs_scope(user, target_rs)

        col_rows = db.execute(
            text("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = :tbl
                ORDER BY ordinal_position
            """),
            {"tbl": tabel},
        ).fetchall()
        valid_cols = [c[0] for c in col_rows]
        if not valid_cols:
            raise HTTPException(status_code=400, detail=f"Skema tabel '{tabel}' tidak ditemukan.")

        set_actor(db, user)
        if aksi == "UPDATE":
            if not data_lama:
                raise HTTPException(status_code=400, detail="Snapshot data_lama kosong, tidak bisa dipulihkan.")
            if tabel == "kuota_kamar":
                pk_where = "rs_id = :pk_rs AND jenis_kamar = :pk_jk"
                params = {"pk_rs": data_lama["rs_id"], "pk_jk": data_lama["jenis_kamar"]}
                skip = {"rs_id", "jenis_kamar", "created_at"}
            else:
                pk_where = "id = :pk_id"
                params = {"pk_id": data_lama["id"]}
                skip = {"id", "created_at"}

            existing = db.execute(
                text(f"SELECT 1 FROM {tabel} WHERE {pk_where} FOR UPDATE"),
                params,
            ).first()
            if not existing:
                raise HTTPException(status_code=404, detail="Baris target sudah tidak ada di database.")

            _validate_rollback_restore_state(
                db,
                tabel,
                data_lama,
                exclude_id=int(data_lama["id"]) if tabel in {"booking_kamar", "reservasi_konsultasi"} else None,
            )

            set_parts = []
            for col in valid_cols:
                if col in skip or col not in data_lama:
                    continue
                if col == "updated_at":
                    set_parts.append("updated_at = NOW()")
                else:
                    set_parts.append(f"{col} = :v_{col}")
                    params[f"v_{col}"] = data_lama[col]

            if not set_parts:
                raise HTTPException(status_code=400, detail="Tidak ada kolom yang dapat dipulihkan.")

            res = db.execute(text(f"UPDATE {tabel} SET {', '.join(set_parts)} WHERE {pk_where}"), params)
            if res.rowcount == 0:
                raise HTTPException(status_code=404, detail="Baris target sudah tidak ada di database.")

        elif aksi == "DELETE":
            if not data_lama:
                raise HTTPException(status_code=400, detail="Snapshot data_lama kosong, baris terhapus tidak bisa dipulihkan.")
            _validate_rollback_restore_state(db, tabel, data_lama, exclude_id=None)
            cols = [c for c in valid_cols if c in data_lama]
            placeholders = [f":v_{c}" for c in cols]
            params = {f"v_{c}": data_lama[c] for c in cols}
            db.execute(
                text(f"INSERT INTO {tabel} ({', '.join(cols)}) VALUES ({', '.join(placeholders)})"),
                params,
            )

        elif aksi == "INSERT":
            if not data_baru:
                raise HTTPException(status_code=400, detail="Snapshot data_baru kosong, data baru tidak bisa dibatalkan.")
            if tabel == "kuota_kamar":
                _check_room_quota_reduction(db, str(data_baru["rs_id"]), str(data_baru["jenis_kamar"]), 5)
                res = db.execute(
                    text("DELETE FROM kuota_kamar WHERE rs_id = :rs AND jenis_kamar = :jk"),
                    {"rs": data_baru["rs_id"], "jk": data_baru["jenis_kamar"]},
                )
            else:
                res = db.execute(text(f"DELETE FROM {tabel} WHERE id = :id"), {"id": data_baru["id"]})
            if res.rowcount == 0:
                raise HTTPException(status_code=404, detail="Baris target sudah dihapus sebelumnya.")
        else:
            raise HTTPException(status_code=400, detail=f"Jenis tindakan '{aksi}' tidak didukung.")

    return {"ok": True, "message": f"Data {tabel} ({row['record_id']}) berhasil dipulihkan dari audit #{audit_id}."}

# ─── Master Poliklinik (ORM + View v_okupansi_poliklinik + RDF) ──────────────

@router.get("/poliklinik", summary="Daftar unit poliklinik beserta okupansi hari ini")
def list_poliklinik_admin(
    rs_id: str = "",
    user: dict = Depends(require_perm("poliklinik.read")),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        text(
            "SELECT * FROM v_okupansi_poliklinik "
            "WHERE (:rs = '' OR rs_id = :rs) ORDER BY rs_id, nama_poli"
        ),
        {"rs": rs_id},
    ).mappings().all()
    return {"items": _with_names(rows, "rs_id")}


@router.post("/poliklinik", status_code=201, summary="Tambah unit poliklinik baru via SQLAlchemy ORM")
def create_poliklinik_admin(
    body: PoliklinikIn,
    user: dict = Depends(require_perm("poliklinik.write")),
    db: Session = Depends(get_db),
):
    _need_rs(body.rs_id)  # Validasi rs_id ke Fuseki RDF
    with tx(db):
        set_actor(db, user)  # Memicu trg_audit_poliklinik mencatat username admin
        poli = Poliklinik(
            rs_id=body.rs_id,
            kode_poli=body.kode_poli.upper(),
            nama_poli=body.nama_poli,
            spesialisasi=body.spesialisasi,
            lokasi_ruangan=body.lokasi_ruangan,
            jam_operasional=body.jam_operasional,
            kuota_harian=body.kuota_harian,
            aktif=body.aktif,
        )
        db.add(poli)
        db.flush()
        new_id = poli.id
    return {"message": "Unit poliklinik berhasil ditambahkan", "id": new_id}


@router.put("/poliklinik/{pid}", summary="Ubah data unit poliklinik via SQLAlchemy ORM")
def update_poliklinik_admin(
    pid: int,
    body: PoliklinikIn,
    user: dict = Depends(require_perm("poliklinik.write")),
    db: Session = Depends(get_db),
):
    _need_rs(body.rs_id)
    _enforce_rs_scope(user, body.rs_id)
    with tx(db):
        set_actor(db, user)
        poli = db.get(Poliklinik, pid)
        if not poli:
            raise HTTPException(404, "Unit poliklinik tidak ditemukan")
        _enforce_rs_scope(user, poli.rs_id)
        _check_poli_quota_reduction(db, pid, body.kuota_harian)
        poli.rs_id = body.rs_id
        poli.kode_poli = body.kode_poli.upper()
        poli.nama_poli = body.nama_poli
        poli.spesialisasi = body.spesialisasi
        poli.lokasi_ruangan = body.lokasi_ruangan
        poli.jam_operasional = body.jam_operasional
        poli.kuota_harian = body.kuota_harian
        poli.aktif = body.aktif
    return {"message": "Unit poliklinik diperbarui", "id": pid}


@router.delete("/poliklinik/{pid}", summary="Hapus unit poliklinik (ditolak FK jika masih ada jadwal)")
def delete_poliklinik_admin(
    pid: int,
    user: dict = Depends(require_perm("poliklinik.write")),
    db: Session = Depends(get_db),
):
    with tx(db):
        set_actor(db, user)
        poli = db.get(Poliklinik, pid)
        if not poli:
            raise HTTPException(404, "Unit poliklinik tidak ditemukan")
        db.delete(poli)
    return {"message": "Unit poliklinik dihapus", "id": pid}

    # ─── Moderasi Ulasan RS & Eksekusi Stored Procedure ──────────────────────────

@router.get("/ulasan", summary="Daftar ulasan pasien untuk moderasi admin")
def list_ulasan_admin(
    status_moderasi: str = "",
    rs_id: str = "",
    user: dict = Depends(require_perm("ulasan.moderate")),
    db: Session = Depends(get_db),
):
    stmt = select(UlasanRS).options(joinedload(UlasanRS.user)).order_by(UlasanRS.created_at.desc())
    if status_moderasi:
        stmt = stmt.where(UlasanRS.status_moderasi == status_moderasi)
    if rs_id:
        stmt = stmt.where(UlasanRS.rs_id == rs_id)

    items = db.scalars(stmt.limit(100)).all()
    rows = [
        {
            "id": u.id,
            "rs_id": u.rs_id,
            "username": u.user.username if u.user else "-",
            "nama_pengguna": u.user.nama_lengkap if u.user else "Pengguna",
            "rating": u.rating,
            "komentar": u.komentar,
            "status_moderasi": u.status_moderasi,
            "dimoderasi_oleh": u.dimoderasi_oleh,
            "created_at": u.created_at,
        }
        for u in items
    ]
    return {"items": _with_names(rows, "rs_id")}


@router.put("/ulasan/{uid}", summary="Setujui atau tolak ulasan pasien")
def moderate_ulasan_admin(
    uid: int,
    body: UlasanModerasiPatch,
    user: dict = Depends(require_perm("ulasan.moderate")),
    db: Session = Depends(get_db),
):
    with tx(db):
        set_actor(db, user)
        ulasan = db.get(UlasanRS, uid)
        if not ulasan:
            raise HTTPException(404, "Ulasan tidak ditemukan")
        ulasan.status_moderasi = body.status_moderasi
        ulasan.dimoderasi_oleh = user["username"]
    return {"message": "Status moderasi ulasan diperbarui", "id": uid, "status_moderasi": body.status_moderasi}


@router.post("/reservasi/tutup-kedaluwarsa", summary="Jalankan Stored Procedure prc_tutup_antrean_kedaluwarsa")
def jalankan_prosedur_tutup_antrean(
    user: dict = Depends(require_perm("reservasi.write")),
    db: Session = Depends(get_db),
):
    with tx(db):
        db.execute(text("CALL prc_tutup_antrean_kedaluwarsa()"))
    return {"message": "Stored procedure prc_tutup_antrean_kedaluwarsa berhasil dijalankan"}
