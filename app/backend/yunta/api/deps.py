"""Dependencias de la API demo: conexión, reloj, sesión y roles (ADR 0006, D16, C12).

La sesión web vive en la cookie `HttpOnly` y también se acepta `Authorization: Bearer` para
clientes de prueba. `X-Demo-Access` se conserva como fallback oculto cuando `DEMO_MODE` está
activo. El actor siempre se deriva de la sesión, nunca de un campo del payload.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

from fastapi import Depends, Header, Request

from yunta.auth.sessions import find_session
from yunta.config import Settings, get_settings
from yunta.contracts.clock import Clock, SystemClock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import connect


@dataclass(frozen=True)
class Session:
    id: str
    tenant_id: str
    actor_type: str
    actor_id: str
    role: str
    user_id: str | None = None
    username: str | None = None
    display_name: str | None = None


def get_clock() -> Clock:
    return SystemClock()


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    settings: Settings = getattr(request.app.state, "settings", None) or get_settings()
    conn = connect(settings.database_path)
    try:
        yield conn
    finally:
        conn.close()


def _bearer(request: Request) -> str | None:
    header = request.headers.get("Authorization", "")
    scheme, _, value = header.partition(" ")
    if scheme.lower() != "bearer":
        return None
    value = value.strip()
    return value or None


def get_session(
    request: Request,
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    access: str | None = Header(default=None, alias="X-Demo-Access"),
) -> Session:
    candidates: list[tuple[str, bool]] = []
    settings: Settings = getattr(request.app.state, "settings", None) or get_settings()
    cookie_token = request.cookies.get(settings.session_cookie_name)
    if cookie_token:
        candidates.append((cookie_token, False))
    bearer = _bearer(request)
    if bearer:
        candidates.append((bearer, False))
    if access:
        # El código derivado de DEMO_ACCESS_CODE es un fallback de tests/CLI: solo existe en modo demo
        # (ADR 0006, D5). Fuera de demo, el encabezado no autentica.
        if not getattr(settings, "demo_mode", False):
            raise YuntaError(ErrorCode.FORBIDDEN, "El código de acceso demo no está disponible")
        candidates.append((access, True))
    if not candidates:
        raise YuntaError(ErrorCode.UNAUTHORIZED, "Falta la sesión o el código de acceso de demo")

    for token, legacy in candidates:
        row = find_session(conn, token, legacy=legacy)
        if row is None:
            continue
        if row["revoked_at"] is not None:
            continue
        if datetime.fromisoformat(row["expires_at"]) <= clock.now():
            continue
        return Session(
            id=str(row["id"]),
            tenant_id=str(row["tenant_id"]),
            actor_type=str(row["actor_type"]),
            actor_id=str(row["actor_id"]),
            role=str(row["role"]),
            user_id=str(row["user_id"]) if row["user_id"] else None,
            username=str(row["username"]) if row["username"] else None,
            display_name=str(row["display_name"]) if row["display_name"] else None,
        )
    raise YuntaError(ErrorCode.UNAUTHORIZED, "Sesión inválida o expirada")


def require_role(*roles: str):
    def dependency(session: Session = Depends(get_session)) -> Session:
        if session.role not in roles:
            raise YuntaError(ErrorCode.FORBIDDEN, "Rol sin permiso para esta acción")
        return session

    return dependency
