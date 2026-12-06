"""Usuarios demo sembrados sobre los fixtures sintéticos (ADR 0006).

No hay registro ni recuperación: los usuarios existen para el entorno de demo. El rol y el
actor se fijan en la fila, nunca en el payload del cliente.
"""

from __future__ import annotations

import secrets
import sqlite3
from dataclasses import dataclass
from typing import TYPE_CHECKING

from yunta.auth.passwords import hash_password, verify_password
from yunta.contracts.clock import Clock, SystemClock, iso
from yunta.db import connect, write_tx
from yunta.services.common import new_id

if TYPE_CHECKING:
    from yunta.config import Settings


@dataclass(frozen=True)
class DemoUserSpec:
    username: str
    display_name: str
    role: str
    actor_id: str
    setting_name: str


DEMO_USER_SPECS: tuple[DemoUserSpec, ...] = (
    DemoUserSpec("contratista", "Contratista demo", "CONTRACTOR", "C01", "demo_password_contratista"),
    DemoUserSpec("trabajador", "Trabajador W03", "WORKER", "W03", "demo_password_trabajador"),
    DemoUserSpec("trabajador2", "Trabajador W01", "WORKER", "W01", "demo_password_trabajador2"),
    DemoUserSpec("trabajador3", "Trabajador W02", "WORKER", "W02", "demo_password_trabajador3"),
    DemoUserSpec("trabajador4", "Trabajador W04", "WORKER", "W04", "demo_password_trabajador4"),
    DemoUserSpec("revisor", "Revisor demo", "REVIEWER", "R01", "demo_password_revisor"),
)


def normalize_username(value: str) -> str:
    return value.strip().lower()


def authenticate(conn: sqlite3.Connection, username: str, password: str) -> sqlite3.Row | None:
    """Valida credenciales activas. Compara siempre un hash para no filtrar el usuario."""
    row = conn.execute(
        "SELECT * FROM users WHERE username = ? AND active = 1",
        (normalize_username(username),),
    ).fetchone()
    if row is None:
        # Hash descartable para reducir la diferencia de tiempo entre usuario inexistente y existente.
        verify_password(password, hash_password(secrets.token_urlsafe(8)))
        return None
    if not verify_password(password, row["password_hash"]):
        return None
    return row


def passwords_from_settings(settings: "Settings") -> dict[str, str]:
    """Solo devuelve passwords definidos; no inventa credenciales en el arranque."""
    values: dict[str, str] = {}
    for spec in DEMO_USER_SPECS:
        password = str(getattr(settings, spec.setting_name, "") or "").strip()
        if password:
            values[spec.username] = password
    return values


def generate_missing_passwords(passwords: dict[str, str]) -> dict[str, str]:
    """Completa passwords ausentes para la CLI local y devuelve solo los generados."""
    generated: dict[str, str] = {}
    for spec in DEMO_USER_SPECS:
        if passwords.get(spec.username):
            continue
        password = secrets.token_urlsafe(18)
        passwords[spec.username] = password
        generated[spec.username] = password
    return generated


def upsert_demo_users(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    passwords: dict[str, str],
    update_existing: bool = True,
) -> int:
    """Crea o actualiza usuarios demo. No toca tenants, faenas ni asignaciones."""
    rows: list[tuple[DemoUserSpec, str]] = []
    for spec in DEMO_USER_SPECS:
        password = passwords.get(spec.username)
        if not password:
            continue
        rows.append((spec, hash_password(password)))

    now = iso(clock.now())
    written = 0
    with write_tx(conn):
        for spec, password_hash in rows:
            existing = conn.execute(
                "SELECT id FROM users WHERE tenant_id = ? AND username = ?",
                (tenant_id, spec.username),
            ).fetchone()
            if existing is not None and not update_existing:
                continue
            user_id = str(existing["id"]) if existing is not None else new_id("usr-")
            conn.execute(
                """
                INSERT INTO users (id, tenant_id, username, display_name, role, actor_id,
                                   password_hash, active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                ON CONFLICT (tenant_id, username) DO UPDATE SET
                    display_name = excluded.display_name,
                    role = excluded.role,
                    actor_id = excluded.actor_id,
                    password_hash = excluded.password_hash,
                    active = 1,
                    updated_at = excluded.updated_at
                """,
                (
                    user_id,
                    tenant_id,
                    spec.username,
                    spec.display_name,
                    spec.role,
                    spec.actor_id,
                    password_hash,
                    now,
                    now,
                ),
            )
            written += 1
    return written


def ensure_demo_auth(settings: "Settings") -> str:
    """Aprovisiona usuarios demo al arrancar sin borrar estado de la demo.

    Devuelve un estado corto para `/api/salud`. Nunca imprime credenciales.
    """
    if not settings.demo_mode:
        return "DESACTIVADA"
    passwords = passwords_from_settings(settings)
    if not passwords:
        return "SIN_CREDENCIALES"
    conn = connect(settings.database_path)
    try:
        tenant = conn.execute("SELECT id FROM tenants ORDER BY id LIMIT 1").fetchone()
        if tenant is None:
            return "SIN_DATOS"
        tenant_id = str(tenant["id"])
        upsert_demo_users(conn, SystemClock(), tenant_id=tenant_id, passwords=passwords)
        if settings.demo_access_code:
            from yunta.demo.fixtures import ensure_demo_sessions

            ensure_demo_sessions(
                conn,
                SystemClock(),
                tenant_id=tenant_id,
                access_code=settings.demo_access_code,
            )
        return "OK"
    finally:
        conn.close()
