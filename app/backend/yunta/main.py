"""Aplicación FastAPI. Por ahora solo expone /api/salud para la puerta de Railway (ADR 0003, D22)."""

from __future__ import annotations

import asyncio
import logging
import platform
import sqlite3
from contextlib import asynccontextmanager
from datetime import UTC, datetime

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from yunta import __version__
from yunta.api.routes import router as api_router
from yunta.config import Settings, get_settings
from yunta.contracts.errors import YuntaError
from yunta.db import connect, read_runtime, register_boot
from yunta.integrations.registry import PortRegistry
from yunta.persistence.migrator import migrate_path, migration_status

logger = logging.getLogger("yunta")


def _migration_status(path):
    conn = connect(path)
    try:
        return migration_status(conn)
    finally:
        conn.close()


async def check_egress(settings: Settings) -> dict:
    """Comprueba una llamada saliente HTTPS. Cualquier respuesta HTTP prueba que la red sale."""
    checked_at = datetime.now(UTC).isoformat(timespec="seconds")
    try:
        async with httpx.AsyncClient(timeout=settings.egress_timeout_s) as client:
            response = await client.get(settings.egress_url)
        return {"destino": settings.egress_url, "alcanzable": True,
                "http_status": response.status_code, "verificado_en": checked_at}
    except httpx.HTTPError as exc:
        logger.warning("Salida HTTPS fallida hacia %s: %s", settings.egress_url, type(exc).__name__)
        return {"destino": settings.egress_url, "alcanzable": False,
                "error": type(exc).__name__, "verificado_en": checked_at}


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    app.state.ports = PortRegistry()
    migrate_path(settings.database_path)
    app.state.migrations = _migration_status(settings.database_path)
    register_boot(settings.database_path)
    app.state.egress = {"estado": "no verificado"}
    task = None
    if settings.verify_egress:
        async def _run() -> None:
            app.state.egress = await check_egress(settings)
        task = asyncio.create_task(_run())
    yield
    if task is not None and not task.done():
        task.cancel()


app = FastAPI(
    title="Yunta — coordinación de cuadrillas",
    version=__version__,
    lifespan=lifespan,
    openapi_url="/openapi.json",
    docs_url="/docs",
)


def custom_openapi():
    from yunta.api.openapi import build_openapi

    return build_openapi(app)


app.openapi = custom_openapi
app.include_router(api_router)


@app.exception_handler(YuntaError)
async def yunta_error_handler(request: Request, exc: YuntaError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.http_status,
        content=exc.to_body(request.headers.get("X-Request-ID")),
    )


@app.get("/api/salud")
def salud() -> dict:
    settings: Settings = app.state.settings
    runtime = read_runtime(settings.database_path)
    return {
        "estado": "ok",
        "version": __version__,
        "modo_demo": settings.demo_mode,
        "python": platform.python_version(),
        "sqlite": sqlite3.sqlite_version,
        "base": {
            "archivo": settings.database_path.name,
            "arranques": runtime["boot_count"] if runtime else 0,
            "primer_arranque": runtime["first_boot_at"] if runtime else None,
            "ultimo_arranque": runtime["last_boot_at"] if runtime else None,
        },
        "migraciones": app.state.migrations,
        "salida_https": app.state.egress,
    }
