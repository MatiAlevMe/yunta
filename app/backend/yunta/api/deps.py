"""Dependencias de la API demo: conexión, reloj, sesión y roles (D16, C12).

No hay autenticación de producción. El código de demo se guarda como fila en `sessions`
y se envía en `X-Demo-Access`; sin fila vigente no hay acceso. El actor se deriva de la
sesión, nunca de un campo del payload.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

from fastapi import Depends, Header, Request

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


def get_clock() -> Clock:
    return SystemClock()


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    settings: Settings = getattr(request.app.state, "settings", None) or get_settings()
    conn = connect(settings.database_path)
    try:
        yield conn
    finally:
        conn.close()


def get_session(
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    access: str | None = Header(default=None, alias="X-Demo-Access"),
) -> Session:
    if not access:
        raise YuntaError(ErrorCode.UNAUTHORIZED, "Falta el código de acceso de demo")
    row = conn.execute("SELECT * FROM sessions WHERE id = ?", (access,)).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.UNAUTHORIZED, "Código de acceso inválido")
    if datetime.fromisoformat(row["expires_at"]) <= clock.now():
        raise YuntaError(ErrorCode.UNAUTHORIZED, "Sesión de demo expirada")
    return Session(
        id=row["id"],
        tenant_id=row["tenant_id"],
        actor_type=row["actor_type"],
        actor_id=row["actor_id"],
        role=row["role"],
    )


def require_role(*roles: str):
    def dependency(session: Session = Depends(get_session)) -> Session:
        if session.role not in roles:
            raise YuntaError(ErrorCode.FORBIDDEN, "Rol sin permiso para esta acción")
        return session

    return dependency
