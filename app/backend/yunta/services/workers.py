"""Servicio de trabajadores: alta y actualización con versión de perfil."""

from __future__ import annotations

import sqlite3

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.events import EventType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.services.common import dump, emit, load_worker, new_id, require_tenant


def create_worker(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    alias: str,
    language: str = "es-CL",
    skills: tuple[str, ...] = (),
    transport_preferences: tuple[str, ...] = (),
    opt_in: bool = False,
    worker_id: str | None = None,
    demo_run_id: str | None = None,
) -> dict:
    require_tenant(conn, tenant_id)
    identifier = worker_id or new_id("W-")
    moment = iso(clock.now())
    with write_tx(conn):
        conn.execute(
            "INSERT INTO workers (id, tenant_id, alias, language, profile_version, active, opt_in, "
            "skills_declared, transport_preferences, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 1, 1, ?, ?, ?, ?, ?)",
            (
                identifier,
                tenant_id,
                alias,
                language,
                int(opt_in),
                dump(list(skills)),
                dump(list(transport_preferences)),
                moment,
                moment,
            ),
        )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.WORKER_CREATED,
            aggregate_id=identifier,
            aggregate_version=1,
            actor_type=ActorType.SYSTEM,
            actor_id="SYSTEM",
            data={"profile_version": 1},
            demo_run_id=demo_run_id,
        )
    return get_worker(conn, identifier, tenant_id)


def update_worker(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    worker_id: str,
    tenant_id: str,
    expected_profile_version: int,
    changes: dict[str, object],
    demo_run_id: str | None = None,
) -> dict:
    allowed = {"alias", "language", "skills_declared", "transport_preferences", "opt_in", "active"}
    unknown = set(changes) - allowed
    if unknown:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Campos no permitidos", {"campos": sorted(unknown)})

    worker = load_worker(conn, worker_id, tenant_id)
    if worker["profile_version"] != expected_profile_version:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "Perfil desactualizado",
            {"actual": worker["profile_version"], "esperado": expected_profile_version},
        )

    if not changes:
        return dict(worker)

    assignments = []
    values: list[object] = []
    for field, value in changes.items():
        assignments.append(f"{field} = ?")
        values.append(dump(list(value)) if field in {"skills_declared", "transport_preferences"} else value)
    values.extend([iso(clock.now()), worker_id])
    with write_tx(conn):
        conn.execute(
            f"UPDATE workers SET {', '.join(assignments)}, profile_version = profile_version + 1, "
            "updated_at = ? WHERE id = ?",
            values,
        )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.WORKER_UPDATED,
            aggregate_id=worker_id,
            aggregate_version=worker["profile_version"] + 1,
            actor_type=ActorType.WORKER,
            actor_id=worker_id,
            data={"campos": sorted(changes)},
            demo_run_id=demo_run_id,
        )
    return get_worker(conn, worker_id, tenant_id)


def get_worker(conn: sqlite3.Connection, worker_id: str, tenant_id: str | None = None) -> dict:
    worker = load_worker(conn, worker_id, tenant_id)
    from yunta.services.common import load_list

    return {
        "id": worker["id"],
        "tenant_id": worker["tenant_id"],
        "alias": worker["alias"],
        "language": worker["language"],
        "profile_version": worker["profile_version"],
        "active": bool(worker["active"]),
        "opt_in": bool(worker["opt_in"]),
        "skills_declared": load_list(worker["skills_declared"]),
        "transport_preferences": load_list(worker["transport_preferences"]),
    }
