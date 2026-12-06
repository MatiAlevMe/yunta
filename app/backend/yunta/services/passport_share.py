"""Enlaces compartidos del Pasaporte: tokens opacos, expiración, revocación, alcance y auditoría de accesos.

Solo persistencia y validación del enlace; la proyección del pasaporte la arma ``services.passport``.
El enlace entrega un **subconjunto de solo lectura** elegido por el trabajador y nunca permite escribir.
"""

from __future__ import annotations

import hmac
import json
import secrets
import sqlite3
from datetime import timedelta, timezone
from typing import Any

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.events import EventType
from yunta.domain import policy
from yunta.services.common import emit, load_worker, new_id
from yunta.services.passport_edit import tx

SHAREABLE_SECTIONS: tuple[str, ...] = (
    "basic_info",
    "competencies",
    "experience",
    "availability",
    "preferences",
    "labor_history",
    "attendance",
    "trust",
)
DEFAULT_SECTIONS: tuple[str, ...] = ("basic_info", "competencies", "labor_history", "trust")
MAX_ACTIVE_SHARES = 10
MIN_TTL_HOURS = 1
MAX_TTL_HOURS = 720
SHARE_PATH = "/api/passport/shared/{token}"
SHARE_PAGE_PATH = "/passport/s/{token}"

_INVALID_LINK = "Enlace de pasaporte inválido o revocado"


def share_status(row: sqlite3.Row | dict[str, Any], clock: Clock) -> str:
    if row["revoked_at"]:
        return "REVOKED"
    if policy.parse(str(row["expires_at"])).astimezone(timezone.utc) <= clock.now().astimezone(timezone.utc):
        return "EXPIRED"
    return "ACTIVE"


def _public(row: sqlite3.Row, clock: Clock, *, with_token: bool) -> dict[str, Any]:
    scope = json.loads(row["scope_json"]) if row["scope_json"] else {}
    data: dict[str, Any] = {
        "id": str(row["id"]),
        "scope": scope,
        "expires_at": str(row["expires_at"]),
        "revoked_at": row["revoked_at"],
        "created_at": str(row["created_at"]),
        "status": share_status(row, clock),
        "access_count": int(row["access_count"] or 0),
        "last_accessed_at": row["last_accessed_at"],
    }
    if with_token:
        token = str(row["token"])
        data["token"] = token
        data["share_path"] = SHARE_PATH.format(token=token)
        data["share_page_path"] = SHARE_PAGE_PATH.format(token=token)
    return data


def create_share(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    sections: list[str] | None = None,
    ttl_hours: int = 72,
) -> dict[str, Any]:
    load_worker(conn, worker_id, tenant_id)
    chosen = list(dict.fromkeys(sections or DEFAULT_SECTIONS))
    invalid = [s for s in chosen if s not in SHAREABLE_SECTIONS]
    if invalid or not chosen:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Secciones de pasaporte no compartibles",
            {"invalidas": invalid, "permitidas": list(SHAREABLE_SECTIONS)},
        )
    if not (MIN_TTL_HOURS <= int(ttl_hours) <= MAX_TTL_HOURS):
        raise YuntaError(ErrorCode.VALIDATION_ERROR, f"`ttl_hours` debe estar entre {MIN_TTL_HOURS} y {MAX_TTL_HOURS}")
    now = clock.now()
    with tx(conn):
        active = [
            r for r in conn.execute(
                "SELECT revoked_at, expires_at FROM passport_shares WHERE tenant_id = ? AND worker_id = ?",
                (tenant_id, worker_id),
            ).fetchall()
            if share_status(r, clock) == "ACTIVE"
        ]
        if len(active) >= MAX_ACTIVE_SHARES:
            raise YuntaError(
                ErrorCode.CONFLICT,
                f"Hay {MAX_ACTIVE_SHARES} enlaces activos; revoca alguno antes de crear otro.",
                {"reason_code": "TOO_MANY_ACTIVE_SHARES"},
            )
        share_id = new_id("SHR-")
        token = secrets.token_urlsafe(24)  # 192 bits, opaco: no codifica trabajador, tenant ni alcance
        scope = {"sections": chosen}
        conn.execute(
            "INSERT INTO passport_shares (id, tenant_id, worker_id, token, scope_json, expires_at, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (share_id, tenant_id, worker_id, token, json.dumps(scope), iso(now + timedelta(hours=int(ttl_hours))), iso(now)),
        )
        emit(
            conn, clock, tenant_id=tenant_id, event_type=EventType.PASSPORT_SHARED, aggregate_id=worker_id,
            aggregate_version=int(load_worker(conn, worker_id, tenant_id)["profile_version"]),
            actor_type=ActorType.WORKER, actor_id=worker_id, data={"share_id": share_id, "scope": scope},
        )
    row = conn.execute("SELECT * FROM passport_shares WHERE id = ?", (share_id,)).fetchone()
    return {
        **_public(row, clock, with_token=True),
        "disclaimer": "Enlace voluntario de registro operacional; no es certificado oficial ni contrato.",
    }


def list_shares(conn: sqlite3.Connection, clock: Clock, *, tenant_id: str, worker_id: str) -> list[dict[str, Any]]:
    load_worker(conn, worker_id, tenant_id)
    rows = conn.execute(
        "SELECT * FROM passport_shares WHERE tenant_id = ? AND worker_id = ? ORDER BY created_at DESC",
        (tenant_id, worker_id),
    ).fetchall()
    return [_public(r, clock, with_token=True) for r in rows]


def revoke_share(
    conn: sqlite3.Connection, clock: Clock, *, tenant_id: str, worker_id: str, share_id: str
) -> dict[str, Any]:
    """Revoca un enlace propio. Repetir la operación sobre un enlace ya revocado es idempotente."""
    with tx(conn):
        row = conn.execute(
            "SELECT * FROM passport_shares WHERE id = ? AND tenant_id = ? AND worker_id = ?",
            (share_id, tenant_id, worker_id),
        ).fetchone()
        if row is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Enlace compartido no encontrado")
        if row["revoked_at"]:
            return {"id": share_id, "revoked_at": str(row["revoked_at"]), "idempotent_replay": True}
        now_iso = iso(clock.now())
        conn.execute("UPDATE passport_shares SET revoked_at = ? WHERE id = ?", (now_iso, share_id))
    return {"id": share_id, "revoked_at": now_iso, "idempotent_replay": False}


def resolve_share(conn: sqlite3.Connection, clock: Clock, token: str) -> sqlite3.Row:
    """Valida el token y registra el acceso. Token desconocido y revocado responden igual (sin oráculo)."""
    if not token or len(token) > 128:
        raise YuntaError(ErrorCode.NOT_FOUND, _INVALID_LINK)
    row = conn.execute("SELECT * FROM passport_shares WHERE token = ?", (token,)).fetchone()
    if row is None or not hmac.compare_digest(str(row["token"]), token) or row["revoked_at"]:
        raise YuntaError(ErrorCode.NOT_FOUND, _INVALID_LINK)
    if share_status(row, clock) == "EXPIRED":
        raise YuntaError(ErrorCode.FORBIDDEN, "El enlace de pasaporte expiró", {"reason_code": "SHARE_EXPIRED"})
    with tx(conn):
        conn.execute(
            "UPDATE passport_shares SET access_count = access_count + 1, last_accessed_at = ? WHERE id = ?",
            (iso(clock.now()), row["id"]),
        )
    return row
