"""Sincronización offline backend de Yunta Proof (F16, ADR 0009).

El servidor conserva la autoridad final. La cola del cliente envía eventos ``CHECKIN`` y
``CHECKOUT`` con un ``client_event_id`` estable; aquí se garantiza:

- idempotencia (replay con el mismo payload devuelve el mismo resultado),
- conflicto por payload distinto, por payload de otra época o por orden causal inválido,
- validación de reloj declarado (nunca bloquea en silencio; marca revisión),
- aislamiento por tenant/actor,
- sin confirmar cupos ni validaciones definitivas sin conectividad.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.engines import confidence_adapter
from yunta.engines.evaluation_service import tech_id as _tech_id
from yunta.engines import ensure_optimization_on_path

ensure_optimization_on_path()

from yunta_confianza import hash_event_payload  # noqa: E402

_ROLE_TO_ACTOR = {"WORKER": "WORKER", "CONTRACTOR": "CONTRACTOR"}


def _current_epoch(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()
    return str(row["demo_run_id"]) if row is not None else None


def _assignment_exists(conn: sqlite3.Connection, tenant_id: str, assignment_id: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM assignments WHERE id = ? AND tenant_id = ?", (assignment_id, tenant_id)
    ).fetchone()
    return row is not None


def _record_sync_result(
    conn: sqlite3.Connection,
    *,
    tenant_id: str,
    actor_id: str,
    actor_role: str,
    event: dict[str, Any],
    payload_hash: str,
    status: str,
    recorded_at_server: str,
    proof_event_id: str | None,
    server_version: int | None,
    message: str,
) -> None:
    with write_tx(conn):
        conn.execute(
            "INSERT OR IGNORE INTO offline_sync_events (id, tenant_id, assignment_id, client_event_id, "
            "event_type, actor_id, actor_role, payload_hash, occurred_at_device, recorded_at_server, "
            "device_timezone, demo_run_id, status, proof_event_id, server_version, message) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                _tech_id("OSE-"),
                tenant_id,
                str(event["assignment_id"]),
                str(event["client_event_id"]),
                str(event["event_type"]),
                actor_id,
                actor_role,
                payload_hash,
                str(event.get("occurred_at_device")),
                recorded_at_server,
                event.get("device_timezone"),
                event.get("demo_run_id"),
                status,
                proof_event_id,
                server_version,
                message,
            ),
        )


def _existing_sync(conn: sqlite3.Connection, tenant_id: str, client_event_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM offline_sync_events WHERE tenant_id = ? AND client_event_id = ?",
        (tenant_id, client_event_id),
    ).fetchone()


def _sync_payload(event: dict[str, Any]) -> dict[str, Any]:
    # El hash cubre solo lo que define el hecho: tipo, asignación, hora declarada y versión.
    return {
        "event_type": event.get("event_type"),
        "assignment_id": event.get("assignment_id"),
        "occurred_at_device": event.get("occurred_at_device"),
        "expected_proof_version": event.get("expected_proof_version"),
    }


def sync_proof_events(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    actor_id: str,
    actor_role: str,
    events: list[dict[str, Any]],
) -> dict[str, Any]:
    """Procesa un lote de eventos offline aislando cada resultado (no falla todos)."""
    now = clock.now().astimezone(timezone.utc)
    current_epoch = _current_epoch(conn)
    actor = _ROLE_TO_ACTOR.get(actor_role)
    results: list[dict[str, Any]] = []

    for event in events:
        client_event_id = str(event["client_event_id"])
        assignment_id = str(event["assignment_id"])
        event_type = str(event["event_type"])
        payload_hash = hash_event_payload(_sync_payload(event))

        def finish(status: str, message: str, *, server_event_id: str | None = None,
                   server_version: int | None = None, current_state: str | None = None,
                   requires_review: bool = False) -> dict[str, Any]:
            results.append(
                {
                    "client_event_id": client_event_id,
                    "assignment_id": assignment_id,
                    "event_type": event_type,
                    "status": status,
                    "server_event_id": server_event_id,
                    "server_version": server_version,
                    "current_state": current_state,
                    "requires_review": requires_review,
                    "message": message,
                }
            )
            return results[-1]

        # 1. Replay local: mismo payload responde idéntico; distinto payload es conflicto.
        previous = _existing_sync(conn, tenant_id, client_event_id)
        if previous is not None:
            if previous["payload_hash"] != payload_hash or str(previous["assignment_id"]) != assignment_id \
                    or str(previous["event_type"]) != event_type:
                finish(
                    "CONFLICT",
                    "El client_event_id ya fue usado con otro payload; revisa antes de reenviar.",
                )
            else:
                finish(
                    str(previous["status"]),
                    "Replay idempotente: evento ya sincronizado sin duplicar.",
                    server_event_id=previous["proof_event_id"],
                    server_version=previous["server_version"],
                )
            continue

        # 2. Aislamiento por tenant/época.
        event_epoch = event.get("demo_run_id")
        if current_epoch and event_epoch and event_epoch != current_epoch:
            _record_marked(conn, tenant_id, actor_id, actor_role, event, payload_hash, now, "CONFLICT",
                           "Época de demo distinta; no se contamina el fixture nuevo.")
            finish("CONFLICT", "Época de demo distinta; revisa antes de reenviar.")
            continue

        # 3. Autorización del actor sobre la asignación.
        try:
            confidence_adapter.assert_proof_access(
                conn, tenant_id=tenant_id, assignment_id=assignment_id,
                actor_role=actor_role, actor_id=actor_id,
            )
        except YuntaError as exc:
            status = "FAILED" if exc.code in {ErrorCode.FORBIDDEN, ErrorCode.NOT_FOUND} else "CONFLICT"
            # No se persiste fila si la asignación no existe (evita romper la FK).
            if _assignment_exists(conn, tenant_id, assignment_id):
                _record_marked(conn, tenant_id, actor_id, actor_role, event, payload_hash, now, status, exc.message)
            finish(status, exc.message)
            continue

        # 4. Orden causal: CHECKOUT requiere CHECKIN ya sincronizado.
        if event_type == "CHECKOUT":
            checkin = conn.execute(
                "SELECT 1 FROM proof_summaries WHERE tenant_id = ? AND assignment_id = ? AND checkin_at IS NOT NULL",
                (tenant_id, assignment_id),
            ).fetchone()
            if checkin is None:
                _record_marked(conn, tenant_id, actor_id, actor_role, event, payload_hash, now, "CONFLICT",
                               "CHECKOUT sin CHECKIN sincronizado; revisa el orden.")
                finish("CONFLICT", "CHECKOUT requiere un CHECKIN sincronizado previo.")
                continue

        # 5. Aplica el evento en Yunta Proof (idempotencia por payload_hash en proof_events).
        occurred = event.get("occurred_at_device")
        if isinstance(occurred, str):
            occurred = datetime.fromisoformat(occurred.replace("Z", "+00:00"))
        try:
            summary = confidence_adapter.record_proof_event(
                conn,
                clock,
                tenant_id=tenant_id,
                assignment_id=assignment_id,
                actor=actor or "CONTRACTOR",
                actor_id=actor_id,
                kind=event_type,
                occurred_at=occurred,
                client_event_id=client_event_id,
                code=event.get("code"),
            )
        except YuntaError as exc:
            if exc.code in {ErrorCode.CONFLICT, ErrorCode.INVALID_STATE}:
                _record_marked(conn, tenant_id, actor_id, actor_role, event, payload_hash, now, "CONFLICT", exc.message)
                finish("CONFLICT", exc.message)
            else:
                _record_marked(conn, tenant_id, actor_id, actor_role, event, payload_hash, now, "FAILED", exc.message)
                finish("FAILED", exc.message)
            continue

        proof_event = conn.execute(
            "SELECT id FROM proof_events WHERE tenant_id = ? AND client_event_id = ?",
            (tenant_id, client_event_id),
        ).fetchone()
        server_event_id = str(proof_event["id"]) if proof_event is not None else None
        requires_review = bool(summary.get("clock_review"))
        _record_marked(
            conn, tenant_id, actor_id, actor_role, event, payload_hash, now, "SYNCED",
            "Sincronizado una sola vez; el servidor conserva la autoridad.",
            server_event_id, int(summary["version"]),
        )
        finish(
            "SYNCED",
            "Evento de Proof sincronizado; no confirma cupos ni jornada completada."
            + (" Reloj del dispositivo fuera de tolerancia: requiere revisión." if requires_review else ""),
            server_event_id=server_event_id,
            server_version=int(summary["version"]),
            current_state=summary["status"],
            requires_review=requires_review,
        )

    return {
        "as_of": iso(now),
        "demo_run_id": current_epoch,
        "server_is_authority": True,
        "confirms_capacity_offline": False,
        "results": results,
    }


def _record_marked(
    conn: sqlite3.Connection,
    tenant_id: str,
    actor_id: str,
    actor_role: str,
    event: dict[str, Any],
    payload_hash: str,
    now: datetime,
    status: str,
    message: str,
    server_event_id: str | None = None,
    server_version: int | None = None,
) -> None:
    _record_sync_result(
        conn,
        tenant_id=tenant_id,
        actor_id=actor_id,
        actor_role=actor_role,
        event=event,
        payload_hash=payload_hash,
        status=status,
        recorded_at_server=iso(now),
        proof_event_id=server_event_id,
        server_version=server_version,
        message=message,
    )
