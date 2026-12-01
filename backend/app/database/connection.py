from fastapi import Depends
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

# Engine runtime: gunakan DATABASE_URL (carisehat_app setelah migrasi 005).
engine = create_engine(settings.database_url, pool_pre_ping=True, pool_size=10, max_overflow=20)

# Engine administratif: digunakan oleh migrate.py dan seed. Menggunakan DATABASE_ADMIN_URL
# jika diset (hospital_admin), fallback ke database_url untuk dev lokal.
admin_engine = create_engine(settings.effective_admin_url, pool_pre_ping=True, pool_size=2, max_overflow=0)

SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def set_public_rls(db: Session) -> None:
    """Aktifkan konteks RLS jalur publik (hanya kuota_kamar SELECT) secara transaction-local bila belum diset."""
    db.execute(
        text(
            "SELECT set_config('app.rls_mode', "
            "COALESCE(NULLIF(current_setting('app.rls_mode', true), ''), 'public'), true)"
        )
    )


def set_patient_rls(db: Session, user_id: int) -> None:
    """Aktifkan konteks RLS pasien terautentikasi (terikat user_id) secara transaction-local."""
    db.execute(
        text(
            "SELECT set_config('app.rls_mode', 'patient', true),"
            "       set_config('app.rls_user_id', :uid, true),"
            "       set_config('app.rls_rs_id', '', true),"
            "       set_config('app.rls_ticket_code', '', true)"
        ),
        {"uid": str(user_id)},
    )


def set_ticket_lookup_rls(db: Session, ticket_code: str) -> None:
    """Aktifkan konteks RLS pencarian e-ticket tunggal (terikat kode tiket/booking) secara transaction-local."""
    db.execute(
        text(
            "SELECT set_config('app.rls_mode', 'ticket_lookup', true),"
            "       set_config('app.rls_ticket_code', :code, true),"
            "       set_config('app.rls_rs_id', '', true),"
            "       set_config('app.rls_user_id', '', true)"
        ),
        {"code": ticket_code},
    )


def public_rls_context(db: Session = Depends(get_db)) -> None:
    """Dependency FastAPI untuk jalur publik (cek ketersediaan, non-transaksional)."""
    set_public_rls(db)
