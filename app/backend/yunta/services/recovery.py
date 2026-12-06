"""Recuperación de vacantes unificada con el motor F07 (`yunta_opt.recovery`).

Elimina la duplicación entre Core y `yunta_opt`: la selección de candidato, cutoff,
límite de reintentos y exclusión de doble compromiso / solape provienen de
``yunta_opt.recovery.plan_recovery``, mientras la persistencia transaccional y el
invariante de una única oferta activa (I4) permanecen en el Core.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import replace
from collections.abc import Iterator

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.events import EventType
from yunta.db import write_tx
from yunta.engines.snapshot_builder import Window
from yunta.domain import policy
from yunta.engines import ensure_optimization_on_path
from yunta.engines.snapshot_builder import BuiltSnapshot, build_snapshot, build_vacancy_model, subtract_unavailability
from yunta.services.common import emit, load_faena, new_id

ensure_optimization_on_path()

from yunta_opt.recovery import plan_recovery  # noqa: E402


@contextmanager
def _write_if_needed(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Allow helpers to compose inside recover's already-held SQLite write transaction."""
    if conn.in_transaction:
        yield conn
    else:
        with write_tx(conn):
            yield conn


def recover(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    faena_id: str,
    demo_run_id: str | None = None,
) -> list[dict]:
    """Ejecuta el ciclo de recuperación F07 para todas las vacantes abiertas/ofrecidas de una faena."""
    with _write_if_needed(conn):
        # El read model, decisión FIFO y escritura de la oferta comparten el bloqueo SQLite.
        load_faena(conn, faena_id, tenant_id)
        _expire_due_recovery_offers(conn, clock, faena_id=faena_id)
        return _recover_locked(
            conn, clock, tenant_id=tenant_id, faena_id=faena_id, demo_run_id=demo_run_id
        )


def _recover_locked(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    faena_id: str,
    demo_run_id: str | None,
) -> list[dict]:
    faena = load_faena(conn, faena_id, tenant_id)
    rows = conn.execute(
        "SELECT * FROM vacancies WHERE faena_id = ? AND state IN ('OPEN', 'OFFERED') ORDER BY opened_at, id",
        (faena_id,),
    ).fetchall()
    if not rows:
        return []

    context = build_recovery_context(conn, clock, tenant_id, faena_id)
    if context is None:
        return [{"vacancy_id": str(row["id"]), "state": "UNFILLED", "reason": "SHIFT_CLOSED"} for row in rows]
    built, waitlist_by_worker = context
    eligible_snapshot = built.snapshot
    results: list[dict] = []
    for row in rows:
        result = _advance(
            conn,
            clock,
            faena,
            dict(row),
            eligible_snapshot=eligible_snapshot,
            first_yes=built.first_yes,
            tie_break_ids=built.tie_break_ids,
            waitlist_by_worker=waitlist_by_worker,
            candidate_meta=built.candidate_meta,
            demo_run_id=demo_run_id,
        )
        results.append(result)
        if result["state"] == "OFFERED":
            eligible_snapshot = replace(
                eligible_snapshot,
                candidates=tuple(c for c in eligible_snapshot.candidates if c.worker_id != result["worker_id"]),
            )
    return results


def build_recovery_context(
    conn: sqlite3.Connection, clock: Clock, tenant_id: str, faena_id: str
) -> tuple[BuiltSnapshot, dict[str, str]] | None:
    """Proyecta las mismas restricciones y la misma cola para diagnóstico y ejecución."""
    built = build_snapshot(conn, clock, tenant_id, realtime_clock=True)
    waitlist_rows = conn.execute(
        "SELECT id, worker_id, first_yes_received_at, tie_break_id FROM waitlist "
        "WHERE tenant_id = ? AND faena_id = ? AND state = 'EN_ESPERA' "
        "ORDER BY first_yes_received_at IS NULL, first_yes_received_at, tie_break_id",
        (tenant_id, faena_id),
    ).fetchall()
    waitlist_by_worker = {str(r["worker_id"]): str(r["id"]) for r in waitlist_rows}
    first_yes = {
        str(r["worker_id"]): policy.parse(str(r["first_yes_received_at"]))
        for r in waitlist_rows if r["first_yes_received_at"]
    }
    tie_break_ids = {str(r["worker_id"]): str(r["tie_break_id"]) for r in waitlist_rows}

    target_shift = next((s for s in built.snapshot.shifts if s.id == faena_id), None)
    if target_shift is None:
        return None
    target_start = min(
        (candidate.occupancy.start for candidate in built.snapshot.candidates
         if candidate.shift_id == faena_id and candidate.occupancy is not None),
        default=target_shift.window.start,
    )
    scoped_commitments = []
    for c in built.snapshot.commitments:
        if c.shift_id == faena_id:
            scoped_commitments.append(c)
        elif (
            c.occupancy.start < target_shift.window.end and target_start < c.occupancy.end
        ):
            scoped_commitments.append(c)
        else:
            # Otros días conservan el conflicto de jornada, pero no consumen asientos de este viaje.
            scoped_commitments.append(replace(c, resources=()))

    retired = {
        str(r[0]) for r in conn.execute(
            "SELECT worker_id FROM waitlist WHERE tenant_id = ? AND faena_id = ? AND state = 'RETIRADA'",
            (tenant_id, faena_id),
        ).fetchall()
    }
    rejected = {
        str(r[0]) for r in conn.execute(
            "SELECT worker_id FROM assignments WHERE tenant_id = ? AND faena_id = ? "
            "AND (state = 'RECHAZADA' OR (state = 'CANCELADA' AND COALESCE(reason_code, '') <> 'TERMS_CHANGED'))",
            (tenant_id, faena_id),
        ).fetchall()
    }
    active = {
        str(r[0]) for r in conn.execute(
            "SELECT worker_id FROM assignments WHERE tenant_id = ? AND faena_id = ? "
            "AND state IN ('OFERTA_ENVIADA', 'CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')",
            (tenant_id, faena_id),
        ).fetchall()
    }

    # Un SÍ de la lista de espera habilita contacto y disponibilidad para esta faena únicamente.
    worker_rows = {worker.id: worker for worker in built.snapshot.workers}
    workers = []
    for worker_id, worker in worker_rows.items():
        if worker_id not in waitlist_by_worker:
            workers.append(worker)
            continue
        block_rows = conn.execute(
            "SELECT start_at, end_at FROM worker_availability WHERE tenant_id = ? AND worker_id = ? "
            "AND state = 'UNAVAILABLE' AND NOT EXISTS ("
            "SELECT 1 FROM operational_events e WHERE e.id = worker_availability.source_event_id "
            "AND json_extract(e.data_minimal, '$.source') = 'passport_availability')",
            (tenant_id, worker_id),
        ).fetchall()
        block_rows += conn.execute(
            "SELECT start_at, end_at FROM worker_availability_rules WHERE tenant_id = ? AND worker_id = ? "
            "AND rule_kind = 'EXCEPTION_UNAVAILABLE' AND is_hard_constraint = 1 AND active = 1 "
            "AND start_at IS NOT NULL AND end_at IS NOT NULL",
            (tenant_id, worker_id),
        ).fetchall()
        blocks = [
            Window(policy.parse(str(block["start_at"])), policy.parse(str(block["end_at"])))
            for block in block_rows
            if policy.parse(str(block["end_at"])) > policy.parse(str(block["start_at"]))
        ]
        # El SÍ cubre la jornada. La salida anterior requiere disponibilidad ya declarada.
        known_windows = [target_shift.window, *(worker.availability or ())]
        merged: list[Window] = []
        for window in sorted(known_windows, key=lambda item: item.start):
            if merged and window.start <= merged[-1].end:
                merged[-1] = Window(merged[-1].start, max(merged[-1].end, window.end))
            else:
                merged.append(window)
        workers.append(replace(
            worker,
            allows_contact=True,
            availability=subtract_unavailability(merged, blocks),
        ))

    # Espera explícita primero; después personas que permitieron contacto y aún no respondieron.
    eligible_snapshot = replace(
        built.snapshot,
        workers=tuple(workers),
        commitments=tuple(scoped_commitments),
        candidates=tuple(
            c
            for c in built.snapshot.candidates
            if c.shift_id == faena_id
            and c.worker_id not in retired
            and c.worker_id not in rejected
            and c.worker_id not in active
            and (c.worker_id in waitlist_by_worker or worker_rows[c.worker_id].allows_contact)
        ),
    )
    bounded_first_yes = {
        wid: min(ts, eligible_snapshot.as_of)
        for wid, ts in first_yes.items()
    }

    return replace(built, snapshot=eligible_snapshot, first_yes=bounded_first_yes,
                   tie_break_ids=tie_break_ids), waitlist_by_worker


def release_recovery_state(
    conn: sqlite3.Connection,
    assignment_id: str,
    *,
    outcome: str,
    retire_waitlist: bool = False,
) -> None:
    """Libera la vacante y la lista de espera de una oferta de recuperación.

    Se ejecuta dentro de una transacción ya abierta. Implementa ADR 0003 D3: que una oferta de
    recuperación venza o se bloquee no saca a la persona de la espera ni cierra la vacante; el
    siguiente ciclo puede ofrecerla a otro candidato. Si la persona declina, se retira su interés
    (``RETIRADA``), como exige el contrato del Core.
    """
    row = conn.execute(
        "SELECT o.vacancy_id, a.worker_id, a.faena_id FROM offers o "
        "JOIN assignments a ON a.id = o.assignment_id "
        "WHERE o.assignment_id = ? AND o.vacancy_id IS NOT NULL "
        "ORDER BY o.prepared_at DESC LIMIT 1",
        (assignment_id,),
    ).fetchone()
    if row is None or row["vacancy_id"] is None:
        return
    vacancy_id = str(row["vacancy_id"])
    conn.execute(
        "UPDATE recovery_attempts SET outcome = ? WHERE vacancy_id = ? AND assignment_id = ? "
        "AND outcome = 'PENDING'",
        (outcome, vacancy_id, assignment_id),
    )
    conn.execute(
        "UPDATE vacancies SET state = 'OPEN' WHERE id = ? AND state = 'OFFERED'",
        (vacancy_id,),
    )
    waitlist_state = "RETIRADA" if retire_waitlist else "EN_ESPERA"
    conn.execute(
        "UPDATE waitlist SET state = ?, current_offer_id = NULL "
        "WHERE worker_id = ? AND faena_id = ? AND state = 'OFRECIDA'",
        (waitlist_state, row["worker_id"], row["faena_id"]),
    )


def _active_offer(conn: sqlite3.Connection, vacancy_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT o.*, a.worker_id FROM offers o JOIN assignments a ON a.id = o.assignment_id "
        "WHERE o.vacancy_id = ? AND o.state IN ('PREPARED', 'SENT')",
        (vacancy_id,),
    ).fetchone()


def _expire_due_recovery_offers(conn: sqlite3.Connection, clock: Clock, *, faena_id: str) -> None:
    now_iso = iso(clock.now())
    stale_rows = conn.execute(
        "SELECT o.id AS offer_id, o.assignment_id, o.vacancy_id, a.tenant_id, a.version "
        "FROM offers o "
        "JOIN assignments a ON a.id = o.assignment_id "
        "WHERE a.faena_id = ? AND o.vacancy_id IS NOT NULL "
        "AND o.state IN ('PREPARED', 'SENT') AND o.expires_at <= ?",
        (faena_id, now_iso),
    ).fetchall()
    for row in stale_rows:
        with _write_if_needed(conn):
            conn.execute("UPDATE offers SET state = 'EXPIRED' WHERE id = ?", (row["offer_id"],))
            conn.execute(
                "UPDATE assignments SET state = 'EXPIRADA', version = version + 1, updated_at = ? WHERE id = ?",
                (now_iso, row["assignment_id"]),
            )
            release_recovery_state(conn, str(row["assignment_id"]), outcome="EXPIRED")
            emit(
                conn,
                clock,
                tenant_id=str(row["tenant_id"]),
                event_type=EventType.ASSIGNMENT_EXPIRED,
                aggregate_id=str(row["assignment_id"]),
                aggregate_version=int(row["version"]) + 1,
                actor_type=ActorType.SYSTEM,
                actor_id="SYSTEM",
                data={"offer_id": row["offer_id"], "vacancy_id": row["vacancy_id"]},
            )


def _advance(
    conn: sqlite3.Connection,
    clock: Clock,
    faena: sqlite3.Row,
    vacancy: dict,
    *,
    eligible_snapshot,
    first_yes: dict,
    tie_break_ids: dict[str, str],
    waitlist_by_worker: dict[str, str],
    candidate_meta: dict[str, dict[str, str]],
    demo_run_id: str | None,
) -> dict:
    now = clock.now()
    vacancy_id = str(vacancy["id"])

    active = _active_offer(conn, vacancy_id)
    if active is not None and policy.parse(vacancy["cutoff_at"]) > now:
        return {
            "vacancy_id": vacancy_id,
            "state": "OFFERED",
            "offer_id": active["id"],
            "worker_id": active["worker_id"],
        }

    vrow = conn.execute("SELECT * FROM vacancies WHERE id = ?", (vacancy_id,)).fetchone()
    if vrow is None:
        return {"vacancy_id": vacancy_id, "state": "UNFILLED", "reason": "NOT_FOUND"}

    model = build_vacancy_model(conn, vrow)
    decision = plan_recovery(
        eligible_snapshot,
        model,
        first_yes=first_yes,
        include_diagnostic=False,
        tie_break_ids=tie_break_ids,
    )

    if decision.reason == "ACTIVE_OFFER" and active is not None:
        return {
            "vacancy_id": vacancy_id,
            "state": "OFFERED",
            "offer_id": active["id"],
            "worker_id": active["worker_id"],
        }

    if decision.reason != "FIFO_COMPATIBLE" or decision.option is None:
        _unfill(conn, clock, faena, vacancy, decision.reason, demo_run_id)
        return {"vacancy_id": vacancy_id, "state": "UNFILLED", "reason": decision.reason}

    expires = policy.offer_expiry(now, policy.parse(faena["start_at"]))
    if expires is None:
        _unfill(conn, clock, faena, vacancy, "CUTOFF_PASSED", demo_run_id)
        return {"vacancy_id": vacancy_id, "state": "UNFILLED", "reason": "CUTOFF_PASSED"}

    cutoff = policy.parse(vacancy["cutoff_at"])
    if cutoff < expires:
        expires = cutoff
    if decision.valid_until is not None and decision.valid_until < expires:
        expires = decision.valid_until
    if expires <= now:
        _unfill(conn, clock, faena, vacancy, "CUTOFF_PASSED", demo_run_id)
        return {"vacancy_id": vacancy_id, "state": "UNFILLED", "reason": "CUTOFF_PASSED"}

    chosen_worker_id = decision.option.worker_id
    chosen_waitlist_id = waitlist_by_worker.get(chosen_worker_id)
    chosen_transport_id = candidate_meta.get(decision.option.id, {}).get("transport_option_id")
    departure = conn.execute(
        "SELECT departure_at FROM transport_options WHERE id = ? AND active = 1 AND managed = 1",
        (chosen_transport_id,),
    ).fetchone()
    if departure is not None:
        expires = min(expires, policy.parse(departure["departure_at"]))

    with _write_if_needed(conn):
        assignment = conn.execute(
            "SELECT * FROM assignments WHERE worker_id = ? AND faena_id = ? AND state IN "
            "('EN_ESPERA', 'OFERTA_ENVIADA') ORDER BY created_at DESC LIMIT 1",
            (chosen_worker_id, faena["id"]),
        ).fetchone()
        if assignment is None:
            assignment_id = new_id("A-")
            conn.execute(
                "INSERT INTO assignments (id, tenant_id, worker_id, faena_id, state, version, "
                "transport_option_id, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, 'OFERTA_ENVIADA', 1, ?, ?, ?)",
                (assignment_id, faena["tenant_id"], chosen_worker_id, faena["id"], chosen_transport_id, iso(now), iso(now)),
            )
        else:
            assignment_id = assignment["id"]
            conn.execute(
                "UPDATE assignments SET state = 'OFERTA_ENVIADA', transport_option_id = ?, "
                "version = version + 1, updated_at = ? "
                "WHERE id = ?",
                (chosen_transport_id, iso(now), assignment_id),
            )

        offer_id = new_id("O-")
        conn.execute(
            "UPDATE offers SET state = 'SUPERSEDED' WHERE assignment_id = ? AND state IN ('PREPARED', 'SENT')",
            (assignment_id,),
        )
        conn.execute(
            "INSERT INTO offers (id, tenant_id, assignment_id, terms_version, vacancy_id, prepared_at, sent_at, "
            "expires_at, state) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'SENT')",
            (
                offer_id,
                faena["tenant_id"],
                assignment_id,
                faena["terms_version"],
                vacancy_id,
                iso(now),
                iso(now),
                iso(expires),
            ),
        )
        attempt_no = conn.execute(
            "SELECT COALESCE(MAX(attempt_no), 0) + 1 FROM recovery_attempts WHERE vacancy_id = ?",
            (vacancy_id,),
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO recovery_attempts (id, tenant_id, vacancy_id, worker_id, attempt_no, assignment_id, "
            "created_at, expires_at, outcome) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING')",
            (
                new_id("RA-"),
                faena["tenant_id"],
                vacancy_id,
                chosen_worker_id,
                attempt_no,
                assignment_id,
                iso(now),
                iso(expires),
            ),
        )
        if chosen_waitlist_id is not None:
            conn.execute(
                "UPDATE waitlist SET state = 'OFRECIDA', current_offer_id = ? WHERE id = ?",
                (offer_id, chosen_waitlist_id),
            )
        conn.execute("UPDATE vacancies SET state = 'OFFERED' WHERE id = ?", (vacancy_id,))
        emit(
            conn,
            clock,
            tenant_id=faena["tenant_id"],
            event_type=EventType.RECOVERY_OFFERED,
            aggregate_id=vacancy_id,
            aggregate_version=attempt_no,
            actor_type=ActorType.SYSTEM,
            actor_id="SYSTEM",
            data={
                "assignment_id": assignment_id,
                "offer_id": offer_id,
                "worker_id": chosen_worker_id,
                "expires_at": iso(expires),
                "snapshot_hash": decision.snapshot_hash,
            },
            demo_run_id=demo_run_id,
            recipient_ref=chosen_worker_id,
            template_code="recovery.offered",
        )

    return {
        "vacancy_id": vacancy_id,
        "state": "OFFERED",
        "offer_id": offer_id,
        "worker_id": chosen_worker_id,
        "attempt_no": attempt_no,
        "snapshot_hash": decision.snapshot_hash,
    }


def _unfill(
    conn: sqlite3.Connection,
    clock: Clock,
    faena: sqlite3.Row,
    vacancy: dict,
    reason: str,
    demo_run_id: str | None,
) -> None:
    with _write_if_needed(conn):
        conn.execute("UPDATE vacancies SET state = 'UNFILLED' WHERE id = ?", (vacancy["id"],))
        emit(
            conn,
            clock,
            tenant_id=faena["tenant_id"],
            event_type=EventType.RECOVERY_EXHAUSTED,
            aggregate_id=vacancy["id"],
            aggregate_version=1,
            actor_type=ActorType.SYSTEM,
            actor_id="SYSTEM",
            data={"faena_id": faena["id"], "reason": reason},
            demo_run_id=demo_run_id,
        )
