"""Servicio de cupos: oferta, aceptación FIFO, espera, rechazo y cancelación.

La oferta no reserva plaza (D1). El primer SÍ válido procesado confirma dentro de una
transacción ``BEGIN IMMEDIATE``; los triggers I1, I2, I3 e I8 actúan como última defensa.
"""

from __future__ import annotations

import sqlite3

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType, AssignmentState
from yunta.contracts.events import EventType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.domain import policy
from yunta.domain.compatibility import CompatibilityStatus, evaluate
from yunta.services.common import (
    dump,
    emit,
    load_assignment,
    load_faena,
    load_list,
    load_worker,
    new_id,
)
from yunta.services.idempotency import IdempotencyScope, lookup, store

_OPEN_STATES = {AssignmentState.OFERTA_ENVIADA.value, AssignmentState.EN_ESPERA.value}


def _current_offer(conn: sqlite3.Connection, assignment_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM offers WHERE assignment_id = ? AND state IN ('PREPARED', 'SENT', 'ACCEPTED') "
        "ORDER BY prepared_at DESC, id DESC LIMIT 1",
        (assignment_id,),
    ).fetchone()


def _compatibility(worker: sqlite3.Row, faena: sqlite3.Row) -> None:
    result = evaluate(
        worker_skills=load_list(worker["skills_declared"]),
        required_skills=load_list(faena["required_skills"]),
        worker_profile_version=worker["profile_version"],
        faena_version=faena["version"],
    )
    if result.status is not CompatibilityStatus.ELIGIBLE:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Trabajador no compatible con la faena",
            {
                "status": result.status.value,
                "reasons": list(result.reasons),
                "missing_fields": list(result.missing_fields),
            },
        )


def _translate_integrity(exc: sqlite3.IntegrityError) -> YuntaError:
    message = str(exc)
    if "I2" in message:
        return YuntaError(ErrorCode.DOUBLE_COMMITMENT, "Doble compromiso: horario superpuesto")
    if "I1" in message or "I8" in message:
        return YuntaError(ErrorCode.CAPACITY_EXCEEDED, "Capacidad o asiento agotado")
    if "I3" in message:
        return YuntaError(ErrorCode.INVALID_STATE, "Confirmación sin oferta aceptada y recibo")
    return YuntaError(ErrorCode.CONFLICT, "Conflicto de integridad", {"detalle": message})


def offer(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    faena_id: str,
    worker_id: str,
    actor_id: str = "SYSTEM",
    demo_run_id: str | None = None,
    idempotency_key: str | None = None,
    epoch: str = "demo",
) -> dict:
    scope = (
        IdempotencyScope(tenant_id, actor_id, "offer", idempotency_key, epoch) if idempotency_key else None
    )
    payload = {"faena_id": faena_id, "worker_id": worker_id}
    if scope is not None:
        found = lookup(conn, scope, payload)
        if found is not None:
            return found

    faena = load_faena(conn, faena_id, tenant_id)
    worker = load_worker(conn, worker_id, tenant_id)
    if faena["status"] != "PUBLISHED":
        raise YuntaError(ErrorCode.INVALID_STATE, "La faena no está publicada", {"estado": faena["status"]})
    _compatibility(worker, faena)

    existing = conn.execute(
        "SELECT id FROM assignments WHERE worker_id = ? AND faena_id = ? AND state IN "
        "('OFERTA_ENVIADA', 'EN_ESPERA', 'CONFIRMADA')",
        (worker_id, faena_id),
    ).fetchone()
    if existing is not None:
        raise YuntaError(ErrorCode.CONFLICT, "Ya existe un intento activo para esta faena")

    now = clock.now()
    expires = policy.offer_expiry(now, policy.parse(faena["start_at"]))
    if expires is None:
        raise YuntaError(ErrorCode.CONFLICT, "Fuera del plazo para ofrecer")

    assignment_id = new_id("A-")
    offer_id = new_id("O-")
    with write_tx(conn):
        conn.execute(
            "INSERT INTO assignments (id, tenant_id, worker_id, faena_id, state, version, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 'OFERTA_ENVIADA', 1, ?, ?)",
            (assignment_id, tenant_id, worker_id, faena_id, iso(now), iso(now)),
        )
        conn.execute(
            "INSERT INTO offers (id, tenant_id, assignment_id, terms_version, prepared_at, sent_at, expires_at, "
            "state) VALUES (?, ?, ?, ?, ?, ?, ?, 'SENT')",
            (offer_id, tenant_id, assignment_id, faena["terms_version"], iso(now), iso(now), iso(expires)),
        )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.ASSIGNMENT_OFFERED,
            aggregate_id=assignment_id,
            aggregate_version=1,
            actor_type=ActorType.CONTRACTOR,
            actor_id=actor_id,
            data={"faena_id": faena_id, "expires_at": iso(expires)},
            demo_run_id=demo_run_id,
            recipient_ref=worker_id,
            template_code="assignment.offered",
        )
        result = get_assignment(conn, assignment_id)
        if scope is not None:
            store(conn, scope, payload, result)
    return result


def accept(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    assignment_id: str,
    worker_id: str,
    tenant_id: str,
    terms_version: int,
    opt_in_waitlist: bool = False,
    transport_option_id: str | None = None,
    explicit_acceptance: bool = True,
    expected_version: int | None = None,
    demo_run_id: str | None = None,
    idempotency_key: str | None = None,
    epoch: str = "demo",
) -> dict:
    if not explicit_acceptance:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "La aceptación debe ser explícita")

    scope = (
        IdempotencyScope(tenant_id, worker_id, "accept", idempotency_key, epoch)
        if idempotency_key
        else None
    )
    payload: dict[str, object] = {
        "assignment_id": assignment_id,
        "worker_id": worker_id,
        "terms_version": terms_version,
        "opt_in_waitlist": opt_in_waitlist,
        "transport_option_id": transport_option_id,
        "explicit_acceptance": explicit_acceptance,
    }
    if expected_version is not None:
        payload["expected_version"] = expected_version
    if scope is not None:
        found = lookup(conn, scope, payload)
        if found is not None:
            return found

    assignment = load_assignment(conn, assignment_id)
    if assignment["tenant_id"] != tenant_id or assignment["worker_id"] != worker_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "La asignación no pertenece al trabajador")
    if assignment["state"] == AssignmentState.CONFIRMADA:
        return get_assignment(conn, assignment_id)
    if expected_version is not None and assignment["version"] != expected_version:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "La asignación cambió en el servidor; recarga antes de reintentar",
            {"actual": assignment["version"], "esperada": expected_version},
        )
    if assignment["state"] not in _OPEN_STATES:
        raise YuntaError(
            ErrorCode.INVALID_STATE, "La asignación no admite aceptación", {"estado": assignment["state"]}
        )

    faena = load_faena(conn, assignment["faena_id"], tenant_id)
    if faena["terms_version"] != terms_version:
        raise YuntaError(
            ErrorCode.TERMS_CHANGED,
            "Las condiciones cambiaron; se requiere nueva aceptación",
            {"actual": faena["terms_version"], "recibida": terms_version},
        )

    offer = _current_offer(conn, assignment_id)
    if offer is None:
        raise YuntaError(ErrorCode.INVALID_STATE, "No hay oferta vigente")
    now = clock.now()
    if policy.parse(offer["expires_at"]) <= now or policy.parse(faena["start_at"]) <= now:
        _expire(conn, clock, assignment, offer)
        raise YuntaError(ErrorCode.OFFER_EXPIRED, "La oferta expiró")

    if policy.has_overlapping_commitment(conn, worker_id, faena["id"], assignment_id):
        _block(conn, clock, assignment)
        raise YuntaError(ErrorCode.DOUBLE_COMMITMENT, "Ya tienes un compromiso superpuesto")

    result: dict | None = None
    blocked = False
    try:
        with write_tx(conn):
            current = load_assignment(conn, assignment_id)
            if current["state"] == AssignmentState.CONFIRMADA:
                result = get_assignment(conn, assignment_id)
            elif current["state"] not in _OPEN_STATES:
                raise YuntaError(
                    ErrorCode.INVALID_STATE, "La asignación cambió de estado", {"estado": current["state"]}
                )
            elif expected_version is not None and current["version"] != expected_version:
                raise YuntaError(
                    ErrorCode.CONFLICT,
                    "La asignación cambió en el servidor; recarga antes de reintentar",
                    {"actual": current["version"], "esperada": expected_version},
                )
            elif policy.has_overlapping_commitment(conn, worker_id, faena["id"], assignment_id):
                # D18 con aceptaciones simultáneas: otra confirmación superpuesta ganó entre la revisión
                # previa y este BEGIN IMMEDIATE. Se bloquea aquí, en la misma transacción, sin dejar la
                # oferta viva (antes el trigger I2 revertía todo y la asignación quedaba OFERTA_ENVIADA).
                _block_in_tx(conn, clock, current)
                blocked = True
            else:
                capacity = policy.remaining_capacity(conn, faena["id"])
                if capacity <= 0:
                    result = _without_capacity(
                        conn, clock, current, offer, faena, worker_id, opt_in_waitlist, demo_run_id
                    )
                else:
                    receipt_id = _confirm(
                        conn, clock, current, offer, faena, worker_id, transport_option_id, now
                    )
                    emit(
                        conn,
                        clock,
                        tenant_id=tenant_id,
                        event_type=EventType.ASSIGNMENT_CONFIRMED,
                        aggregate_id=assignment_id,
                        aggregate_version=current["version"] + 1,
                        actor_type=ActorType.WORKER,
                        actor_id=worker_id,
                        data={"faena_id": faena["id"], "receipt_id": receipt_id},
                        demo_run_id=demo_run_id,
                        recipient_ref=worker_id,
                        template_code="assignment.confirmed",
                    )
                    if offer["vacancy_id"] is not None:
                        _complete_vacancy(
                            conn, clock, offer["vacancy_id"], assignment_id, tenant_id, demo_run_id
                        )
                    result = get_assignment(conn, assignment_id)
            if scope is not None and result is not None:
                store(conn, scope, payload, result)
    except sqlite3.IntegrityError as exc:
        raise _translate_integrity(exc) from exc
    if blocked:
        raise YuntaError(ErrorCode.DOUBLE_COMMITMENT, "Ya tienes un compromiso superpuesto")
    return result if result is not None else get_assignment(conn, assignment_id)


def _confirm(
    conn: sqlite3.Connection,
    clock: Clock,
    assignment: sqlite3.Row,
    offer: sqlite3.Row,
    faena: sqlite3.Row,
    worker_id: str,
    transport_option_id: str | None,
    now,
) -> str:
    terms = conn.execute(
        "SELECT terms_hash FROM faena_terms WHERE faena_id = ? AND terms_version = ?",
        (faena["id"], faena["terms_version"]),
    ).fetchone()
    if terms is None:
        raise YuntaError(ErrorCode.INVALID_STATE, "La faena no tiene condiciones publicadas")
    receipt_id = new_id("R-")
    moment = iso(now)
    conn.execute(
        "INSERT INTO acceptance_receipts (id, tenant_id, assignment_id, offer_id, worker_id, terms_version, "
        "terms_hash, response_event_id, received_at, accepted_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            receipt_id,
            assignment["tenant_id"],
            assignment["id"],
            offer["id"],
            worker_id,
            faena["terms_version"],
            terms["terms_hash"],
            new_id("E-"),
            moment,
            moment,
        ),
    )
    conn.execute("UPDATE offers SET state = 'ACCEPTED' WHERE id = ?", (offer["id"],))
    conn.execute(
        "UPDATE assignments SET state = 'CONFIRMADA', acceptance_receipt_id = ?, transport_option_id = ?, "
        "confirmed_at = ?, version = version + 1, updated_at = ? WHERE id = ?",
        (receipt_id, transport_option_id, moment, moment, assignment["id"]),
    )
    return receipt_id


def _without_capacity(
    conn: sqlite3.Connection,
    clock: Clock,
    assignment: sqlite3.Row,
    offer: sqlite3.Row,
    faena: sqlite3.Row,
    worker_id: str,
    opt_in: bool,
    demo_run_id: str | None,
) -> dict:
    now = clock.now()
    if offer["vacancy_id"] is not None:
        # La plaza se llenó por otra vía: cerrar sin contar la vacante como recuperada.
        conn.execute(
            "UPDATE vacancies SET state = 'CLOSED' WHERE id = ? AND state IN ('OPEN', 'OFFERED')",
            (offer["vacancy_id"],),
        )
        conn.execute(
            "UPDATE recovery_attempts SET outcome = 'CLOSED' WHERE vacancy_id = ? AND assignment_id = ?",
            (offer["vacancy_id"], assignment["id"]),
        )
        emit(
            conn,
            clock,
            tenant_id=assignment["tenant_id"],
            event_type=EventType.RECOVERY_EXHAUSTED,
            aggregate_id=offer["vacancy_id"],
            aggregate_version=1,
            actor_type=ActorType.SYSTEM,
            actor_id="SYSTEM",
            data={"faena_id": faena["id"], "reason": "FILLED_ELSEWHERE"},
            demo_run_id=demo_run_id,
        )

    if opt_in:
        conn.execute(
            "UPDATE assignments SET state = 'EN_ESPERA', version = version + 1, updated_at = ? WHERE id = ?",
            (iso(now), assignment["id"]),
        )
        conn.execute(
            "INSERT INTO waitlist (id, tenant_id, worker_id, faena_id, first_yes_received_at, state, tie_break_id) "
            "VALUES (?, ?, ?, ?, ?, 'EN_ESPERA', ?) "
            "ON CONFLICT (worker_id, faena_id) DO UPDATE SET state = 'EN_ESPERA', "
            "first_yes_received_at = COALESCE(waitlist.first_yes_received_at, excluded.first_yes_received_at)",
            (new_id("WL-"), assignment["tenant_id"], worker_id, faena["id"], iso(now), new_id()),
        )
        emit(
            conn,
            clock,
            tenant_id=assignment["tenant_id"],
            event_type=EventType.ASSIGNMENT_WAITLISTED,
            aggregate_id=assignment["id"],
            aggregate_version=assignment["version"] + 1,
            actor_type=ActorType.WORKER,
            actor_id=worker_id,
            data={"faena_id": faena["id"]},
            demo_run_id=demo_run_id,
            recipient_ref=worker_id,
            template_code="assignment.waitlisted",
        )
        return get_assignment(conn, assignment["id"])

    reason = "NO_CAPACITY"
    conn.execute(
        "UPDATE assignments SET state = 'RECHAZADA', reason_code = ?, version = version + 1, updated_at = ? "
        "WHERE id = ?",
        (reason, iso(now), assignment["id"]),
    )
    emit(
        conn,
        clock,
        tenant_id=assignment["tenant_id"],
        event_type=EventType.ASSIGNMENT_DECLINED,
        aggregate_id=assignment["id"],
        aggregate_version=assignment["version"] + 1,
        actor_type=ActorType.SYSTEM,
        actor_id="SYSTEM",
        data={"faena_id": faena["id"], "reason": reason},
        demo_run_id=demo_run_id,
        recipient_ref=worker_id,
        template_code="assignment.no_capacity",
    )
    return get_assignment(conn, assignment["id"])


def _complete_vacancy(
    conn: sqlite3.Connection, clock: Clock, vacancy_id: str, assignment_id: str, tenant_id: str, demo_run_id: str | None
) -> None:
    vacancy = conn.execute("SELECT * FROM vacancies WHERE id = ?", (vacancy_id,)).fetchone()
    if vacancy is None:
        return
    if vacancy["recovered_assignment_id"] is not None:
        return
    conn.execute(
        "UPDATE vacancies SET state = 'FILLED', recovered_assignment_id = ? WHERE id = ?",
        (assignment_id, vacancy_id),
    )
    conn.execute(
        "UPDATE recovery_attempts SET outcome = 'ACCEPTED' WHERE vacancy_id = ? AND assignment_id = ?",
        (vacancy_id, assignment_id),
    )
    worker = conn.execute("SELECT worker_id, faena_id FROM assignments WHERE id = ?", (assignment_id,)).fetchone()
    if worker is not None:
        conn.execute(
            "UPDATE waitlist SET state = 'CONFIRMADA' WHERE worker_id = ? AND faena_id = ?",
            (worker["worker_id"], worker["faena_id"]),
        )
    emit(
        conn,
        clock,
        tenant_id=tenant_id,
        event_type=EventType.RECOVERY_COMPLETED,
        aggregate_id=vacancy_id,
        aggregate_version=1,
        actor_type=ActorType.SYSTEM,
        actor_id="SYSTEM",
        data={"assignment_id": assignment_id},
        demo_run_id=demo_run_id,
    )


def _expire(conn: sqlite3.Connection, clock: Clock, assignment: sqlite3.Row, offer: sqlite3.Row) -> None:
    now = iso(clock.now())
    with write_tx(conn):
        conn.execute("UPDATE offers SET state = 'EXPIRED' WHERE id = ?", (offer["id"],))
        conn.execute(
            "UPDATE assignments SET state = 'EXPIRADA', version = version + 1, updated_at = ? WHERE id = ?",
            (now, assignment["id"]),
        )
        emit(
            conn,
            clock,
            tenant_id=assignment["tenant_id"],
            event_type=EventType.ASSIGNMENT_EXPIRED,
            aggregate_id=assignment["id"],
            aggregate_version=assignment["version"] + 1,
            actor_type=ActorType.SYSTEM,
            actor_id="SYSTEM",
            data={"faena_id": assignment["faena_id"]},
        )


def _block(conn: sqlite3.Connection, clock: Clock, assignment: sqlite3.Row) -> None:
    with write_tx(conn):
        _block_in_tx(conn, clock, load_assignment(conn, assignment["id"]))


def _block_in_tx(conn: sqlite3.Connection, clock: Clock, assignment: sqlite3.Row) -> None:
    """BLOQUEADA/DOBLE_COMPROMISO (D18) dentro de una transacción abierta.

    La oferta abierta pasa a SUPERSEDED: un cupo bloqueado no cuenta como oferta activa en el
    panel y, si era de recuperación, la vacante puede avanzar al siguiente candidato.
    """
    now = iso(clock.now())
    conn.execute(
        "UPDATE offers SET state = 'SUPERSEDED' WHERE assignment_id = ? AND state IN ('PREPARED', 'SENT')",
        (assignment["id"],),
    )
    conn.execute(
        "UPDATE assignments SET state = 'BLOQUEADA', reason_code = 'DOBLE_COMPROMISO', "
        "version = version + 1, updated_at = ? WHERE id = ?",
        (now, assignment["id"]),
    )
    emit(
        conn,
        clock,
        tenant_id=assignment["tenant_id"],
        event_type=EventType.ASSIGNMENT_BLOCKED,
        aggregate_id=assignment["id"],
        aggregate_version=assignment["version"] + 1,
        actor_type=ActorType.SYSTEM,
        actor_id="SYSTEM",
        data={"reason": "DOBLE_COMPROMISO"},
    )


def decline(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    assignment_id: str,
    worker_id: str,
    tenant_id: str,
    reason: str | None = None,
    expected_version: int | None = None,
    idempotency_key: str | None = None,
    epoch: str = "demo",
    demo_run_id: str | None = None,
) -> dict:
    scope = (
        IdempotencyScope(tenant_id, worker_id, "decline", idempotency_key, epoch)
        if idempotency_key
        else None
    )
    payload: dict[str, object] = {
        "assignment_id": assignment_id,
        "worker_id": worker_id,
        "reason": reason,
    }
    if expected_version is not None:
        payload["expected_version"] = expected_version
    if scope is not None:
        found = lookup(conn, scope, payload)
        if found is not None:
            return found

    assignment = load_assignment(conn, assignment_id)
    if assignment["tenant_id"] != tenant_id or assignment["worker_id"] != worker_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "La asignación no pertenece al trabajador")
    if expected_version is not None and assignment["version"] != expected_version:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "La asignación cambió en el servidor; recarga antes de rechazar",
            {"actual": assignment["version"], "esperada": expected_version},
        )
    if assignment["state"] not in _OPEN_STATES:
        raise YuntaError(ErrorCode.INVALID_STATE, "La asignación no admite rechazo", {"estado": assignment["state"]})

    offer = _current_offer(conn, assignment_id)
    now = iso(clock.now())
    with write_tx(conn):
        current = load_assignment(conn, assignment_id)
        if expected_version is not None and current["version"] != expected_version:
            raise YuntaError(
                ErrorCode.CONFLICT,
                "La asignación cambió en el servidor; recarga antes de rechazar",
                {"actual": current["version"], "esperada": expected_version},
            )
        if current["state"] not in _OPEN_STATES:
            raise YuntaError(ErrorCode.INVALID_STATE, "La asignación no admite rechazo", {"estado": current["state"]})
        conn.execute(
            "UPDATE assignments SET state = 'RECHAZADA', reason_code = ?, version = version + 1, updated_at = ? "
            "WHERE id = ?",
            (reason or "DECLINED", now, assignment_id),
        )
        if offer is not None:
            conn.execute("UPDATE offers SET state = 'DECLINED' WHERE id = ?", (offer["id"],))
            if offer["vacancy_id"] is not None:
                conn.execute(
                    "UPDATE recovery_attempts SET outcome = 'DECLINED' WHERE vacancy_id = ? AND assignment_id = ?",
                    (offer["vacancy_id"], assignment_id),
                )
                conn.execute("UPDATE vacancies SET state = 'OPEN' WHERE id = ?", (offer["vacancy_id"],))
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.ASSIGNMENT_DECLINED,
            aggregate_id=assignment_id,
            aggregate_version=current["version"] + 1,
            actor_type=ActorType.WORKER,
            actor_id=worker_id,
            data={"reason": reason or "DECLINED"},
            demo_run_id=demo_run_id,
        )
        result = get_assignment(conn, assignment_id)
        if scope is not None:
            store(conn, scope, payload, result)
    return result


def cancel(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    assignment_id: str,
    worker_id: str | None = None,
    tenant_id: str,
    reason: str | None = None,
    actor_type: ActorType = ActorType.WORKER,
    actor_id: str | None = None,
    expected_version: int | None = None,
    idempotency_key: str | None = None,
    epoch: str = "demo",
    demo_run_id: str | None = None,
) -> dict:
    effective_actor_id = actor_id or worker_id or actor_type.value
    scope = (
        IdempotencyScope(tenant_id, effective_actor_id, "cancel", idempotency_key, epoch)
        if idempotency_key
        else None
    )
    payload: dict[str, object] = {
        "assignment_id": assignment_id,
        "actor_type": actor_type.value,
        "actor_id": effective_actor_id,
        "reason": reason,
    }
    if expected_version is not None:
        payload["expected_version"] = expected_version
    if scope is not None:
        found = lookup(conn, scope, payload)
        if found is not None:
            return found

    assignment = load_assignment(conn, assignment_id)
    if actor_type is ActorType.WORKER:
        if assignment["tenant_id"] != tenant_id or assignment["worker_id"] != effective_actor_id:
            raise YuntaError(ErrorCode.FORBIDDEN, "La asignación no pertenece al trabajador")
    else:
        if assignment["tenant_id"] != tenant_id:
            raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada")
        if not (reason or "").strip():
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                "El contratista debe registrar un motivo obligatorio para cancelar",
            )

    if expected_version is not None and assignment["version"] != expected_version:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "La asignación cambió en el servidor; recarga antes de cancelar",
            {"actual": assignment["version"], "esperada": expected_version},
        )
    if assignment["state"] != AssignmentState.CONFIRMADA:
        raise YuntaError(ErrorCode.INVALID_STATE, "Solo se cancela una confirmación", {"estado": assignment["state"]})
    faena = load_faena(conn, assignment["faena_id"], tenant_id)
    now = clock.now()
    if policy.parse(faena["start_at"]) <= now:
        raise YuntaError(ErrorCode.CONFLICT, "La jornada ya comenzó: requiere revisión humana")

    cutoff = policy.parse(faena["start_at"]) - policy.CUTOFF_BEFORE_START
    clean_reason = (reason or "").strip()
    reason_value = clean_reason or (
        "CONTRACTOR_CANCELLED" if actor_type is ActorType.CONTRACTOR else "CANCELLED"
    )
    vacancy_reason = clean_reason if clean_reason else "CANCELLED"
    vacancy_id = None
    with write_tx(conn):
        current = load_assignment(conn, assignment_id)
        if expected_version is not None and current["version"] != expected_version:
            raise YuntaError(
                ErrorCode.CONFLICT,
                "La asignación cambió en el servidor; recarga antes de cancelar",
                {"actual": current["version"], "esperada": expected_version},
            )
        if current["state"] != AssignmentState.CONFIRMADA:
            raise YuntaError(
                ErrorCode.INVALID_STATE, "Solo se cancela una confirmación", {"estado": current["state"]}
            )
        conn.execute(
            "UPDATE assignments SET state = 'CANCELADA', reason_code = ?, version = version + 1, updated_at = ? "
            "WHERE id = ?",
            (reason_value, iso(now), assignment_id),
        )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.ASSIGNMENT_CANCELLED,
            aggregate_id=assignment_id,
            aggregate_version=current["version"] + 1,
            actor_type=actor_type,
            actor_id=effective_actor_id,
            data={"faena_id": faena["id"], "reason": reason_value},
            demo_run_id=demo_run_id,
        )
        if now < cutoff:
            vacancy_id = new_id("V-")
            conn.execute(
                "INSERT INTO vacancies (id, tenant_id, faena_id, cancelled_assignment_id, opened_at, cutoff_at, "
                "state, reason) VALUES (?, ?, ?, ?, ?, ?, 'OPEN', ?)",
                (vacancy_id, tenant_id, faena["id"], assignment_id, iso(now), iso(cutoff), vacancy_reason),
            )
            emit(
                conn,
                clock,
                tenant_id=tenant_id,
                event_type=EventType.VACANCY_OPENED,
                aggregate_id=vacancy_id,
                aggregate_version=1,
                actor_type=ActorType.SYSTEM,
                actor_id="SYSTEM",
                data={"faena_id": faena["id"]},
                demo_run_id=demo_run_id,
            )
        result = get_assignment(conn, assignment_id)
        result["vacancy_id"] = vacancy_id
        if scope is not None:
            store(conn, scope, payload, result)
    return result


def join_waitlist(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    assignment_id: str,
    worker_id: str,
    tenant_id: str,
    expected_version: int | None = None,
    idempotency_key: str | None = None,
    epoch: str = "demo",
    demo_run_id: str | None = None,
) -> dict:
    scope = (
        IdempotencyScope(tenant_id, worker_id, "waitlist", idempotency_key, epoch)
        if idempotency_key
        else None
    )
    payload: dict[str, object] = {
        "assignment_id": assignment_id,
        "worker_id": worker_id,
    }
    if expected_version is not None:
        payload["expected_version"] = expected_version
    if scope is not None:
        found = lookup(conn, scope, payload)
        if found is not None:
            return found

    assignment = load_assignment(conn, assignment_id)
    if assignment["tenant_id"] != tenant_id or assignment["worker_id"] != worker_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "La asignación no pertenece al trabajador")
    if assignment["state"] == AssignmentState.EN_ESPERA:
        return get_assignment(conn, assignment_id)
    if expected_version is not None and assignment["version"] != expected_version:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "La asignación cambió en el servidor; recarga antes de ingresar a espera",
            {"actual": assignment["version"], "esperada": expected_version},
        )
    allowed = assignment["state"] == AssignmentState.OFERTA_ENVIADA or (
        assignment["state"] == AssignmentState.RECHAZADA and assignment["reason_code"] == "NO_CAPACITY"
    )
    if not allowed:
        raise YuntaError(
            ErrorCode.INVALID_STATE,
            "La asignación no admite ingreso a lista de espera",
            {"estado": assignment["state"]},
        )

    now = clock.now()
    with write_tx(conn):
        current = load_assignment(conn, assignment_id)
        if current["state"] == AssignmentState.EN_ESPERA:
            result = get_assignment(conn, assignment_id)
        else:
            if expected_version is not None and current["version"] != expected_version:
                raise YuntaError(
                    ErrorCode.CONFLICT,
                    "La asignación cambió en el servidor; recarga antes de ingresar a espera",
                    {"actual": current["version"], "esperada": expected_version},
                )
            conn.execute(
                "UPDATE offers SET state = 'SUPERSEDED' WHERE assignment_id = ? AND state IN ('PREPARED', 'SENT')",
                (assignment_id,),
            )
            conn.execute(
                "UPDATE assignments SET state = 'EN_ESPERA', reason_code = 'CAPACITY_FULL', "
                "version = version + 1, updated_at = ? WHERE id = ?",
                (iso(now), assignment_id),
            )
            conn.execute(
                "INSERT INTO waitlist (id, tenant_id, worker_id, faena_id, first_yes_received_at, state, tie_break_id) "
                "VALUES (?, ?, ?, ?, ?, 'EN_ESPERA', ?) "
                "ON CONFLICT (worker_id, faena_id) DO UPDATE SET state = 'EN_ESPERA', "
                "first_yes_received_at = COALESCE(waitlist.first_yes_received_at, excluded.first_yes_received_at)",
                (new_id("WL-"), tenant_id, worker_id, current["faena_id"], iso(now), new_id()),
            )
            emit(
                conn,
                clock,
                tenant_id=tenant_id,
                event_type=EventType.ASSIGNMENT_WAITLISTED,
                aggregate_id=assignment_id,
                aggregate_version=current["version"] + 1,
                actor_type=ActorType.WORKER,
                actor_id=worker_id,
                data={"faena_id": current["faena_id"]},
                demo_run_id=demo_run_id,
                recipient_ref=worker_id,
                template_code="assignment.waitlisted",
            )
            result = get_assignment(conn, assignment_id)
        if scope is not None:
            store(conn, scope, payload, result)
    return result


def expire_due(conn: sqlite3.Connection, clock: Clock, faena_id: str | None = None) -> int:
    now = clock.now()
    query = (
        "SELECT o.*, a.state AS assignment_state, a.version AS assignment_version, a.tenant_id AS a_tenant "
        "FROM offers o JOIN assignments a ON a.id = o.assignment_id "
        "WHERE o.state IN ('PREPARED', 'SENT') AND o.expires_at <= ?"
    )
    params: list[object] = [iso(now)]
    if faena_id is not None:
        query += " AND a.faena_id = ?"
        params.append(faena_id)
    expired = 0
    for row in conn.execute(query, params).fetchall():
        if row["assignment_state"] == AssignmentState.EN_ESPERA:
            with write_tx(conn):
                conn.execute("UPDATE offers SET state = 'EXPIRED' WHERE id = ?", (row["id"],))
            continue
        with write_tx(conn):
            conn.execute("UPDATE offers SET state = 'EXPIRED' WHERE id = ?", (row["id"],))
            conn.execute(
                "UPDATE assignments SET state = 'EXPIRADA', version = version + 1, updated_at = ? WHERE id = ?",
                (iso(now), row["assignment_id"]),
            )
            if row["vacancy_id"] is not None:
                conn.execute(
                    "UPDATE recovery_attempts SET outcome = 'EXPIRED' WHERE vacancy_id = ? AND assignment_id = ?",
                    (row["vacancy_id"], row["assignment_id"]),
                )
                conn.execute("UPDATE vacancies SET state = 'OPEN' WHERE id = ?", (row["vacancy_id"],))
            emit(
                conn,
                clock,
                tenant_id=row["a_tenant"],
                event_type=EventType.ASSIGNMENT_EXPIRED,
                aggregate_id=row["assignment_id"],
                aggregate_version=row["assignment_version"] + 1,
                actor_type=ActorType.SYSTEM,
                actor_id="SYSTEM",
                data={"offer_id": row["id"]},
            )
            expired += 1
    return expired


def get_assignment(conn: sqlite3.Connection, assignment_id: str) -> dict:
    assignment = load_assignment(conn, assignment_id)
    offer = _current_offer(conn, assignment_id)
    receipt = conn.execute(
        "SELECT id, terms_version, terms_hash, accepted_at FROM acceptance_receipts WHERE assignment_id = ?",
        (assignment_id,),
    ).fetchone()
    return {
        "id": assignment["id"],
        "tenant_id": assignment["tenant_id"],
        "worker_id": assignment["worker_id"],
        "faena_id": assignment["faena_id"],
        "state": assignment["state"],
        "version": assignment["version"],
        "reason_code": assignment["reason_code"],
        "confirmed_at": assignment["confirmed_at"],
        "transport_option_id": assignment["transport_option_id"],
        "offer": dict(offer) if offer else None,
        "receipt": dict(receipt) if receipt else None,
    }
