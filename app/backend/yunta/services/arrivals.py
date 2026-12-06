"""Llegada idempotente por ``local_id`` (D5/D11, I7).

La captura offline se sincroniza después; el servidor conserva el tiempo declarado del
dispositivo separado del tiempo de registro. No confirma cupos ni reemplaza aceptación.
"""

from __future__ import annotations

import sqlite3

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType, AssignmentState
from yunta.contracts.events import EventType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.services.common import emit, load_assignment, new_id


def checkin(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    local_id: str,
    assignment_id: str,
    actor_id: str,
    client_occurred_at,
    demo_run_id: str,
    version: int = 1,
    actor_type: ActorType = ActorType.WORKER,
) -> dict:
    existing = conn.execute("SELECT * FROM arrivals WHERE local_id = ?", (local_id,)).fetchone()
    if existing is not None:
        if existing["assignment_id"] != assignment_id:
            raise YuntaError(
                ErrorCode.CONFLICT,
                "El local_id ya pertenece a otra asignación",
                {"assignment_id": existing["assignment_id"]},
            )
        return _as_dict(existing)

    meta = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()
    if meta is not None and meta["demo_run_id"] != demo_run_id:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "La sincronización pertenece a una época anterior",
            {"epoca_actual": meta["demo_run_id"], "recibida": demo_run_id},
        )

    assignment = load_assignment(conn, assignment_id)
    if assignment["tenant_id"] != tenant_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "La asignación pertenece a otro tenant")
    if assignment["state"] not in {AssignmentState.CONFIRMADA, AssignmentState.ASISTIO}:
        raise YuntaError(
            ErrorCode.INVALID_STATE,
            "Solo se registra llegada de una asignación confirmada",
            {"estado": assignment["state"]},
        )

    now = clock.now()
    arrival_id = new_id("L-")
    try:
        with write_tx(conn):
            conn.execute(
                "INSERT INTO arrivals (id, tenant_id, local_id, assignment_id, actor_id, client_occurred_at, "
                "server_recorded_at, demo_run_id, version) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    arrival_id,
                    tenant_id,
                    local_id,
                    assignment_id,
                    actor_id,
                    iso(client_occurred_at),
                    iso(now),
                    demo_run_id,
                    version,
                ),
            )
            if assignment["state"] == AssignmentState.CONFIRMADA:
                conn.execute(
                    "UPDATE assignments SET state = 'ASISTIO', version = version + 1, updated_at = ? WHERE id = ?",
                    (iso(now), assignment_id),
                )
            emit(
                conn,
                clock,
                tenant_id=tenant_id,
                event_type=EventType.PROOF_CHECKIN,
                aggregate_id=assignment_id,
                aggregate_version=assignment["version"] + 1,
                actor_type=actor_type,
                actor_id=actor_id,
                data={"local_id": local_id, "arrival_id": arrival_id},
                demo_run_id=demo_run_id,
            )
    except sqlite3.IntegrityError as exc:
        raise YuntaError(ErrorCode.CONFLICT, "Llegada duplicada", {"detalle": str(exc)}) from exc

    row = conn.execute("SELECT * FROM arrivals WHERE id = ?", (arrival_id,)).fetchone()
    return _as_dict(row)


def list_arrivals(conn: sqlite3.Connection, tenant_id: str, demo_run_id: str | None = None) -> list[dict]:
    query = "SELECT * FROM arrivals WHERE tenant_id = ?"
    params: list[object] = [tenant_id]
    if demo_run_id is not None:
        query += " AND demo_run_id = ?"
        params.append(demo_run_id)
    return [_as_dict(row) for row in conn.execute(query + " ORDER BY server_recorded_at", params).fetchall()]


def _as_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "tenant_id": row["tenant_id"],
        "local_id": row["local_id"],
        "assignment_id": row["assignment_id"],
        "actor_id": row["actor_id"],
        "client_occurred_at": row["client_occurred_at"],
        "server_recorded_at": row["server_recorded_at"],
        "demo_run_id": row["demo_run_id"],
        "version": row["version"],
    }
