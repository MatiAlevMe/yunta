"""Sesiones opacas persistidas en SQLite (ADR 0006).

El token se entrega una vez al navegador y se guarda solo su SHA-256. La fila permite
revocar, expirar y auditar sin almacenar el secreto reutilizable.
"""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
from datetime import timedelta
from typing import Mapping

from yunta.contracts.clock import Clock, iso
from yunta.db import write_tx
from yunta.services.common import new_id

SESSION_TOKEN_BYTES = 32


def new_session_token() -> str:
    return secrets.token_urlsafe(SESSION_TOKEN_BYTES)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    user: Mapping[str, object],
    ttl_hours: int,
) -> tuple[str, str]:
    """Crea la sesión y devuelve `(token_en_claro, expires_at)`. El token no se persiste."""
    token = new_session_token()
    now = clock.now()
    expires_at = iso(now + timedelta(hours=ttl_hours))
    with write_tx(conn):
        conn.execute(
            "INSERT INTO sessions (id, tenant_id, actor_type, actor_id, role, expires_at, created_at, "
            "user_id, token_hash, last_seen_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                new_id("ses-"),
                user["tenant_id"],
                user["role"],
                user["actor_id"],
                user["role"],
                expires_at,
                iso(now),
                user["id"],
                hash_token(token),
                iso(now),
            ),
        )
    return token, expires_at


def find_session(
    conn: sqlite3.Connection,
    token: str,
    *,
    legacy: bool = False,
) -> sqlite3.Row | None:
    """Busca por token nuevo (hash) o por código D16 legado (`sessions.id`)."""
    if legacy:
        return conn.execute(
            "SELECT s.*, u.username, u.display_name FROM sessions s LEFT JOIN users u ON u.id = s.user_id WHERE s.id = ?",
            (token,),
        ).fetchone()
    return conn.execute(
        "SELECT s.*, u.username, u.display_name FROM sessions s LEFT JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?",
        (hash_token(token),),
    ).fetchone()


def revoke_session(conn: sqlite3.Connection, token: str, clock: Clock, *, legacy: bool = False) -> bool:
    """Marca la sesión como revocada. Devuelve si encontró una fila vigente."""
    now = iso(clock.now())
    if legacy:
        cursor = conn.execute(
            "UPDATE sessions SET revoked_at = ? WHERE id = ? AND revoked_at IS NULL",
            (now, token),
        )
    else:
        cursor = conn.execute(
            "UPDATE sessions SET revoked_at = ? WHERE token_hash = ? AND revoked_at IS NULL",
            (now, hash_token(token)),
        )
    return cursor.rowcount > 0


def touch_session(conn: sqlite3.Connection, token: str, clock: Clock, *, legacy: bool = False) -> None:
    """Actualiza `last_seen_at` sin renovar la expiración."""
    now = iso(clock.now())
    if legacy:
        conn.execute("UPDATE sessions SET last_seen_at = ? WHERE id = ?", (now, token))
    else:
        conn.execute(
            "UPDATE sessions SET last_seen_at = ? WHERE token_hash = ?",
            (now, hash_token(token)),
        )
