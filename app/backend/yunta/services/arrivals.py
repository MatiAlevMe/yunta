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


def checkin(conn: sqlite3.Connection, clock: Clock, **data) -> dict:
    with write_tx(conn, allow_nested=True):
        return _checkin(conn, clock, **data)


def _checkin(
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
        if existing["tenant_id"] != tenant_id:
            raise YuntaError(ErrorCode.CONFLICT, "El local_id no está disponible")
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
        with write_tx(conn, allow_nested=True):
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


def sync_batch(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    actor_id: str,
    actor_role: str,
    events: list[dict],
) -> dict:
    """Sincroniza un lote de llegadas offline aislando conflictos por ítem (D5/D11/T5)."""
    meta = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()
    current_demo_run_id = str(meta["demo_run_id"]) if meta is not None else ""
    actor_type = (
        ActorType.CONTRACTOR
        if actor_role == "CONTRACTOR"
        else (ActorType.SYSTEM if actor_role == "SYSTEM" else ActorType.WORKER)
    )
    results: list[dict] = []

    for item in events:
        local_id = str(item["local_id"])
        assignment_id = str(item["assignment_id"])
        item_demo_run_id = str(item["demo_run_id"])

        existing = conn.execute("SELECT * FROM arrivals WHERE local_id = ?", (local_id,)).fetchone()
        if existing is not None:
            if existing["tenant_id"] != tenant_id:
                results.append(
                    {
                        "local_id": local_id,
                        "assignment_id": assignment_id,
                        "status": "FAILED",
                        "server_recorded_at": None,
                        "current_state": None,
                        "current_version": None,
                        "message": "Identificador local inválido para este tenant.",
                    }
                )
                continue
            if existing["assignment_id"] != assignment_id:
                results.append(
                    {
                        "local_id": local_id,
                        "assignment_id": assignment_id,
                        "status": "CONFLICT",
                        "server_recorded_at": None,
                        "current_state": None,
                        "current_version": None,
                        "message": "El local_id ya pertenece a otra asignación.",
                    }
                )
                continue
            asg = conn.execute(
                "SELECT state, version FROM assignments WHERE id = ? AND tenant_id = ?",
                (assignment_id, tenant_id),
            ).fetchone()
            results.append(
                {
                    "local_id": local_id,
                    "assignment_id": assignment_id,
                    "status": "SYNCED",
                    "server_recorded_at": existing["server_recorded_at"],
                    "current_state": asg["state"] if asg else None,
                    "current_version": asg["version"] if asg else None,
                    "message": "Replay idempotente: llegada ya registrada previamente sin duplicar.",
                }
            )
            continue

        if current_demo_run_id and item_demo_run_id != current_demo_run_id:
            results.append(
                {
                    "local_id": local_id,
                    "assignment_id": assignment_id,
                    "status": "CONFLICT",
                    "server_recorded_at": None,
                    "current_state": None,
                    "current_version": None,
                    "message": (
                        f"Época de demo distinta ({item_demo_run_id} vs {current_demo_run_id}). "
                        "Se conserva conflicto sin sobrescribir."
                    ),
                }
            )
            continue

        asg = conn.execute(
            "SELECT id, worker_id, state, version FROM assignments WHERE id = ? AND tenant_id = ?",
            (assignment_id, tenant_id),
        ).fetchone()
        if asg is None:
            results.append(
                {
                    "local_id": local_id,
                    "assignment_id": assignment_id,
                    "status": "FAILED",
                    "server_recorded_at": None,
                    "current_state": None,
                    "current_version": None,
                    "message": f"Asignación {assignment_id} no encontrada en el servidor.",
                }
            )
            continue
        if actor_role == "WORKER" and asg["worker_id"] != actor_id:
            results.append(
                {
                    "local_id": local_id,
                    "assignment_id": assignment_id,
                    "status": "FAILED",
                    "server_recorded_at": None,
                    "current_state": None,
                    "current_version": None,
                    "message": "La asignación pertenece a otra persona.",
                }
            )
            continue

        try:
            record = checkin(
                conn,
                clock,
                tenant_id=tenant_id,
                local_id=local_id,
                assignment_id=assignment_id,
                actor_id=actor_id,
                client_occurred_at=item["client_occurred_at"],
                demo_run_id=item_demo_run_id,
                actor_type=actor_type,
            )
            updated = conn.execute(
                "SELECT state, version FROM assignments WHERE id = ? AND tenant_id = ?",
                (assignment_id, tenant_id),
            ).fetchone()
            results.append(
                {
                    "local_id": local_id,
                    "assignment_id": assignment_id,
                    "status": "SYNCED",
                    "server_recorded_at": record["server_recorded_at"],
                    "current_state": updated["state"] if updated else None,
                    "current_version": updated["version"] if updated else None,
                    "message": "Llegada recibida y persistida una sola vez.",
                }
            )
        except YuntaError as exc:
            latest = conn.execute(
                "SELECT state, version FROM assignments WHERE id = ? AND tenant_id = ?",
                (assignment_id, tenant_id),
            ).fetchone()
            if exc.code in {ErrorCode.CONFLICT, ErrorCode.INVALID_STATE}:
                state_label = latest["state"] if latest else None
                results.append(
                    {
                        "local_id": local_id,
                        "assignment_id": assignment_id,
                        "status": "CONFLICT",
                        "server_recorded_at": None,
                        "current_state": state_label,
                        "current_version": latest["version"] if latest else None,
                        "message": (
                            f"Conflicto: {exc.message} (estado servidor: {state_label}). "
                            "No se sobrescribe; requiere revisión humana."
                        ),
                    }
                )
            else:
                results.append(
                    {
                        "local_id": local_id,
                        "assignment_id": assignment_id,
                        "status": "FAILED",
                        "server_recorded_at": None,
                        "current_state": latest["state"] if latest else None,
                        "current_version": latest["version"] if latest else None,
                        "message": exc.message,
                    }
                )

    return {
        "as_of": iso(clock.now()),
        "demo_run_id": current_demo_run_id,
        "results": results,
    }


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
