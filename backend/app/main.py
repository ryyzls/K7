import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.database import models, orm_models  # noqa: F401 — trigger ORM model registration
from app.database.connection import admin_engine, engine
from app.database.migrate import run_migrations
from app.database.seed_msbd import seed_msbd_data
from app.routers import admin, api, auth_pasien, booking, chat, konsultasi, poliklinik_ulasan, semantic
from app.services.admin_auth import ensure_default_admin, ensure_demo_operator
from app.services.rdf_loader import load_all

log = logging.getLogger("carisehat")


class SPAStaticFiles(StaticFiles):
    """StaticFiles yang mengembalikan index.html untuk rute SPA (mis. /pencarian)."""

    async def get_response(self, path: str, scope):
        try:
            response = await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code != 404 or "." in Path(path).name:
                raise
            return await super().get_response("index.html", scope)
        if response.status_code == 404 and "." not in Path(path).name:
            return await super().get_response("index.html", scope)
        return response


async def _boot():
    n = await load_all()
    log.info("RDF dimuat otomatis: %s file", n)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Auto-create tabel baru (booking_kamar) tanpa perlu rebuild volume PostgreSQL
    # Gunakan admin_engine agar runtime (carisehat_app) tidak memerlukan privilege DDL.
    models.Base.metadata.create_all(admin_engine)
    try:  # migrasi SQL idempotent (admin, kuota, jadwal, trigger, view) + akun admin awal
        await asyncio.to_thread(run_migrations, admin_engine)
        await asyncio.to_thread(ensure_default_admin)
        await asyncio.to_thread(ensure_demo_operator)
        await asyncio.to_thread(seed_msbd_data)
    except Exception:
        log.exception("Migrasi/seed admin gagal; fitur admin & kuota tidak aktif sampai diperbaiki.")
    task = asyncio.create_task(_boot()) if settings.auto_load_rdf else None
    yield
    if task:
        task.cancel()


app = FastAPI(title="CariSehat", lifespan=lifespan)


@app.exception_handler(httpx.HTTPError)
async def fuseki_error(request: Request, exc: httpx.HTTPError):
    return JSONResponse({"detail": "Fuseki tidak dapat dihubungi atau query gagal"}, status_code=502)


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    return JSONResponse({"detail": "Database tidak tersedia; coba lagi nanti"}, status_code=503)


app.include_router(api.router)
app.include_router(auth_pasien.router)
app.include_router(poliklinik_ulasan.router)
app.include_router(booking.router)
app.include_router(konsultasi.router)
app.include_router(admin.router)
app.include_router(admin.ui_router)  # halaman /admin (harus sebelum mount SPA "/")
app.include_router(chat.router)
app.include_router(semantic.router)
frontend_path = Path(settings.frontend_dir)
public_images = frontend_path / "public" / "images"
if public_images.exists():
    app.mount("/images", StaticFiles(directory=str(public_images), follow_symlink=True), name="public-images")
dist_path = frontend_path / "dist"
serve_dir = str(dist_path) if (dist_path / "index.html").exists() else str(frontend_path)
if Path(serve_dir).exists():  # harus terakhir: melayani "/" dan file statis
    app.mount("/", SPAStaticFiles(directory=serve_dir, html=True, follow_symlink=True), name="frontend")

