"""Servicio de faenas: borrador, publicación con términos inmutables y cambios controlados."""

from __future__ import annotations

import hashlib
import json
import sqlite3

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType, FaenaStatus, PayUnit
from yunta.contracts.events import EventType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.domain import policy
from yunta.services import transport
from yunta.services.common import dump, emit, load_faena, load_list, new_id, require_tenant

_EDITABLE = {
    "title",
    "location_label",
    "start_at",
    "end_at",
    "timezone",
    "capacity",
    "currency",
    "declared_pay_minor",
    "pay_unit",
    "required_skills",
    "transport_options",
}


def _terms_snapshot(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    return {
        "faena_id": row["id"],
        "title": row["title"],
        "location_label": row["location_label"],
        "start_at": row["start_at"],
        "end_at": row["end_at"],
        "timezone": row["timezone"],
        "capacity": row["capacity"],
        "currency": row["currency"],
        "declared_pay_minor": row["declared_pay_minor"],
        "pay_unit": row["pay_unit"],
        "required_skills": load_list(row["required_skills"]),
        "transport_options": transport.options_for(conn, row["tenant_id"], row["id"]),
    }


def _terms_hash(snapshot: dict) -> str:
    canonical = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def create_faena(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    contractor_id: str,
    title: str,
    location_label: str,
    start_at,
    end_at,
    timezone: str,
    capacity: int,
    currency: str,
    declared_pay_minor: int,
    pay_unit: str | PayUnit,
    required_skills: tuple[str, ...] = (),
    transport_options: tuple[dict, ...] = (),
    faena_id: str | None = None,
    demo_run_id: str | None = None,
) -> dict:
    require_tenant(conn, tenant_id)
    if end_at <= start_at:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "La faena debe terminar después de iniciar")
    if capacity < 1:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "La capacidad debe ser positiva")
    if pay_unit not in {unit.value for unit in PayUnit}:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Unidad de pago inválida", {"pay_unit": str(pay_unit)})

    identifier = faena_id or new_id("F-")
    moment = iso(clock.now())
    with write_tx(conn):
        conn.execute(
            "INSERT INTO faenas (id, tenant_id, contractor_id, title, location_label, start_at, end_at, "
            "timezone, capacity, terms_version, version, status, currency, declared_pay_minor, pay_unit, "
            "required_skills, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1, 'DRAFT', ?, ?, ?, ?, ?, ?)",
            (
                identifier,
                tenant_id,
                contractor_id,
                title,
                location_label,
                iso(start_at),
                iso(end_at),
                timezone,
                capacity,
                currency,
                declared_pay_minor,
                str(pay_unit),
                dump(list(required_skills)),
                moment,
                moment,
            ),
        )
        options = transport.normalize_options(conn, tenant_id, transport_options, iso(start_at))
        transport.reconcile_options(conn, tenant_id, identifier, [], options)
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.FAENA_CHANGED,
            aggregate_id=identifier,
            aggregate_version=1,
            actor_type=ActorType.CONTRACTOR,
            actor_id=contractor_id,
            data={"status": "DRAFT"},
            demo_run_id=demo_run_id,
        )
    return get_faena(conn, identifier, tenant_id)


def publish_faena(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    faena_id: str,
    tenant_id: str,
    expected_version: int,
    actor_id: str = "SYSTEM",
    demo_run_id: str | None = None,
) -> dict:
    row = load_faena(conn, faena_id, tenant_id)
    if row["status"] != FaenaStatus.DRAFT:
        raise YuntaError(ErrorCode.INVALID_STATE, "Solo un borrador se publica", {"estado": row["status"]})
    if row["version"] != expected_version:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "Versión de faena desactualizada",
            {"actual": row["version"], "esperado": expected_version},
        )
    if policy.parse(row["start_at"]) <= clock.now():
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "La faena ya comenzó")
    if row["capacity"] < 1:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "La faena no tiene cupos")

    with write_tx(conn):
        current = load_faena(conn, faena_id, tenant_id)
        if int(current["version"]) != expected_version or current["status"] != FaenaStatus.DRAFT:
            raise YuntaError(ErrorCode.CONFLICT, "El borrador cambió antes de publicarse")
        if policy.parse(current["start_at"]) <= clock.now() or int(current["capacity"]) < 1:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "El borrador ya no cumple condiciones de publicación")
        snapshot = _terms_snapshot(conn, current)
        terms_hash = _terms_hash(snapshot)
        conn.execute(
            "INSERT INTO faena_terms (id, tenant_id, faena_id, terms_version, terms_hash, snapshot, "
            "reviewed_by, published_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                new_id(),
                tenant_id,
                faena_id,
                row["terms_version"],
                terms_hash,
                dump(snapshot),
                actor_id,
                iso(clock.now()),
            ),
        )
        conn.execute(
            "UPDATE faenas SET status = 'PUBLISHED', version = version + 1, updated_at = ? WHERE id = ?",
            (iso(clock.now()), faena_id),
        )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.FAENA_PUBLISHED,
            aggregate_id=faena_id,
            aggregate_version=row["version"] + 1,
            actor_type=ActorType.CONTRACTOR,
            actor_id=actor_id,
            data={"terms_version": row["terms_version"], "terms_hash": terms_hash},
            demo_run_id=demo_run_id,
        )
    return get_faena(conn, faena_id, tenant_id)


def update_faena(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    faena_id: str,
    tenant_id: str,
    expected_version: int,
    changes: dict[str, object],
    actor_id: str = "SYSTEM",
    demo_run_id: str | None = None,
) -> dict:
    unknown = set(changes) - _EDITABLE
    if unknown:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Campos no permitidos", {"campos": sorted(unknown)})
    row = load_faena(conn, faena_id, tenant_id)
    if row["status"] in {FaenaStatus.CLOSED, FaenaStatus.CANCELLED}:
        raise YuntaError(ErrorCode.INVALID_STATE, "La faena está cerrada", {"estado": row["status"]})
    if row["version"] != expected_version:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "Versión de faena desactualizada",
            {"actual": row["version"], "esperado": expected_version},
        )

    commitments = conn.execute(
        "SELECT COUNT(*) FROM assignments WHERE faena_id = ? AND state IN "
        "('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')",
        (faena_id,),
    ).fetchone()[0]

    new_capacity = int(changes.get("capacity", row["capacity"]))
    if new_capacity < commitments:
        raise YuntaError(
            ErrorCode.CAPACITY_EXCEEDED,
            "No se puede reducir la capacidad bajo la ocupación",
            {"capacidad": new_capacity, "ocupados": commitments},
        )

    changes = {
        field: iso(value) if field in {"start_at", "end_at"} and not isinstance(value, str) else value
        for field, value in changes.items()
    }
    supplied_transport = changes.pop("transport_options", None)
    assignments = []
    values: list[object] = []
    for field, value in changes.items():
        assignments.append(f"{field} = ?")
        values.append(dump(list(value)) if field == "required_skills" else value)

    moment = iso(clock.now())
    with write_tx(conn):
        current = load_faena(conn, faena_id, tenant_id)
        if int(current["version"]) != expected_version:
            raise YuntaError(
                ErrorCode.CONFLICT,
                "Versión de faena desactualizada",
                {"actual": current["version"], "esperado": expected_version},
            )
        if current["status"] in {FaenaStatus.CLOSED, FaenaStatus.CANCELLED}:
            raise YuntaError(ErrorCode.INVALID_STATE, "La faena está cerrada", {"estado": current["status"]})
        start_at = changes.get("start_at", current["start_at"])
        if policy.parse(changes.get("end_at", current["end_at"])) <= policy.parse(start_at):
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "La faena debe terminar después de iniciar")
        previous = transport.options_for(conn, tenant_id, faena_id)
        options = None
        changed_transport = False
        if supplied_transport is not None or "start_at" in changes:
            options = transport.normalize_options(
                conn, tenant_id, previous if supplied_transport is None else supplied_transport, start_at
            )
            changed_transport = {tuple(item.values()) for item in options} != {
                tuple(item[key] for key in transport.FIELDS) for item in previous
            }
        if not changes and not changed_transport:
            return get_faena(conn, faena_id, tenant_id)
        is_material = changed_transport or policy.material_change(current, changes)
        new_terms_version = current["terms_version"] + int(is_material)
        current_commitments = int(conn.execute(
            "SELECT COUNT(*) FROM assignments WHERE faena_id = ? AND state IN "
            "('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')",
            (faena_id,),
        ).fetchone()[0])
        if is_material and current_commitments > 0:
            raise YuntaError(
                ErrorCode.TERMS_CHANGED,
                "Cambio material con compromisos: requiere revisión explícita",
                {"compromisos": current_commitments},
            )
        if new_capacity < current_commitments:
            raise YuntaError(ErrorCode.CAPACITY_EXCEEDED, "La capacidad ya no cubre compromisos")
        assignments.extend(("terms_version = ?", "version = version + 1", "updated_at = ?"))
        conn.execute(
            f"UPDATE faenas SET {', '.join(assignments)} WHERE id = ?",
            [*values, new_terms_version, moment, faena_id],
        )
        if changed_transport:
            transport.reconcile_options(conn, tenant_id, faena_id, previous, options)
        refreshed = load_faena(conn, faena_id, tenant_id)
        if is_material and refreshed["status"] == FaenaStatus.PUBLISHED:
            snapshot = _terms_snapshot(conn, refreshed)
            conn.execute(
                "INSERT INTO faena_terms (id, tenant_id, faena_id, terms_version, terms_hash, snapshot, "
                "reviewed_by, published_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    new_id(),
                    tenant_id,
                    faena_id,
                    new_terms_version,
                    _terms_hash(snapshot),
                    dump(snapshot),
                    actor_id,
                    moment,
                ),
            )
        if is_material:
            _invalidate_open_terms(
                conn, clock, tenant_id=tenant_id, faena_id=faena_id, actor_id=actor_id, now_iso=moment
            )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.FAENA_CHANGED,
            aggregate_id=faena_id,
            aggregate_version=row["version"] + 1,
            actor_type=ActorType.CONTRACTOR,
            actor_id=actor_id,
            data={"campos": sorted([*changes, *(["transport_options"] if changed_transport else [])]),
                  "terms_version": new_terms_version},
            demo_run_id=demo_run_id,
        )
    return get_faena(conn, faena_id, tenant_id)


def _invalidate_open_terms(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    faena_id: str,
    actor_id: str,
    now_iso: str,
) -> None:
    """Invalidate offers/queue facts when their material terms version becomes stale."""
    from yunta.services.recovery import release_recovery_state

    rows = conn.execute(
        "SELECT id, version FROM assignments WHERE tenant_id = ? AND faena_id = ? "
        "AND state IN ('OFERTA_ENVIADA', 'EN_ESPERA') ORDER BY id",
        (tenant_id, faena_id),
    ).fetchall()
    conn.execute(
        "UPDATE offers SET state = 'SUPERSEDED' WHERE assignment_id IN "
        "(SELECT id FROM assignments WHERE tenant_id = ? AND faena_id = ? "
        "AND state IN ('OFERTA_ENVIADA', 'EN_ESPERA')) AND state IN ('PREPARED', 'SENT')",
        (tenant_id, faena_id),
    )
    conn.execute(
        "UPDATE assignments SET state = 'CANCELADA', reason_code = 'TERMS_CHANGED', "
        "version = version + 1, updated_at = ? WHERE tenant_id = ? AND faena_id = ? "
        "AND state IN ('OFERTA_ENVIADA', 'EN_ESPERA')",
        (now_iso, tenant_id, faena_id),
    )
    conn.execute(
        "UPDATE waitlist SET state = 'EXPIRADA', current_offer_id = NULL "
        "WHERE tenant_id = ? AND faena_id = ? AND state IN ('EN_ESPERA', 'OFRECIDA')",
        (tenant_id, faena_id),
    )
    for row in rows:
        release_recovery_state(conn, row["id"], outcome="CLOSED")
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.ASSIGNMENT_CANCELLED,
            aggregate_id=str(row["id"]),
            aggregate_version=int(row["version"]) + 1,
            actor_type=ActorType.SYSTEM,
            actor_id=actor_id,
            data={"reason": "TERMS_CHANGED", "faena_id": faena_id},
        )


def get_faena(conn: sqlite3.Connection, faena_id: str, tenant_id: str | None = None) -> dict:
    row = load_faena(conn, faena_id, tenant_id)
    terms = conn.execute(
        "SELECT terms_version, terms_hash, published_at FROM faena_terms "
        "WHERE faena_id = ? ORDER BY terms_version DESC LIMIT 1",
        (faena_id,),
    ).fetchone()
    return {
        "id": row["id"],
        "tenant_id": row["tenant_id"],
        "contractor_id": row["contractor_id"],
        "title": row["title"],
        "location_label": row["location_label"],
        "start_at": row["start_at"],
        "end_at": row["end_at"],
        "timezone": row["timezone"],
        "capacity": row["capacity"],
        "status": row["status"],
        "terms_version": row["terms_version"],
        "terms_hash": terms["terms_hash"] if terms else None,
        "version": row["version"],
        "currency": row["currency"],
        "declared_pay_minor": row["declared_pay_minor"],
        "pay_unit": row["pay_unit"],
        "required_skills": load_list(row["required_skills"]),
        "transport_options": transport.options_for(conn, row["tenant_id"], faena_id),
    }


def list_faenas(conn: sqlite3.Connection, tenant_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT id FROM faenas WHERE tenant_id = ? ORDER BY start_at, id", (tenant_id,)
    ).fetchall()
    return [get_faena(conn, row["id"], tenant_id) for row in rows]


def _terminate_faena(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    faena_id: str,
    tenant_id: str,
    expected_version: int,
    target_status: FaenaStatus,
    reason: str,
    actor_id: str,
) -> dict:
    if not reason.strip():
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Se requiere un motivo")
    moment = iso(clock.now())
    with write_tx(conn):
        row = load_faena(conn, faena_id, tenant_id)
        if int(row["version"]) != expected_version:
            raise YuntaError(
                ErrorCode.CONFLICT,
                "Versión de faena desactualizada",
                {"actual": row["version"], "esperado": expected_version},
            )
        if row["status"] not in {FaenaStatus.DRAFT, FaenaStatus.PUBLISHED}:
            raise YuntaError(ErrorCode.INVALID_STATE, "La faena ya está en estado terminal")
        if target_status == FaenaStatus.CLOSED and row["status"] != FaenaStatus.PUBLISHED:
            raise YuntaError(ErrorCode.INVALID_STATE, "Solo una faena publicada se puede cerrar")

        commitments = int(conn.execute(
            "SELECT COUNT(*) FROM assignments WHERE tenant_id = ? AND faena_id = ? "
            "AND state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')",
            (tenant_id, faena_id),
        ).fetchone()[0])
        if target_status == FaenaStatus.CANCELLED and commitments:
            raise YuntaError(
                ErrorCode.INVALID_STATE,
                "No se cancela una faena con compromisos confirmados; resuelve las jornadas primero",
                {"compromisos": commitments},
            )

        open_assignments = conn.execute(
            "SELECT id, version FROM assignments WHERE tenant_id = ? AND faena_id = ? "
            "AND state IN ('OFERTA_ENVIADA', 'EN_ESPERA') ORDER BY id",
            (tenant_id, faena_id),
        ).fetchall()
        conn.execute(
            "UPDATE offers SET state = 'SUPERSEDED' WHERE assignment_id IN "
            "(SELECT id FROM assignments WHERE tenant_id = ? AND faena_id = ? "
            "AND state IN ('OFERTA_ENVIADA', 'EN_ESPERA')) AND state IN ('PREPARED', 'SENT')",
            (tenant_id, faena_id),
        )
        conn.execute(
            "UPDATE assignments SET state = 'CANCELADA', reason_code = ?, version = version + 1, updated_at = ? "
            "WHERE tenant_id = ? AND faena_id = ? AND state IN ('OFERTA_ENVIADA', 'EN_ESPERA')",
            (target_status.value, moment, tenant_id, faena_id),
        )
        conn.execute(
            "UPDATE waitlist SET state = 'EXPIRADA', current_offer_id = NULL "
            "WHERE tenant_id = ? AND faena_id = ? AND state IN ('EN_ESPERA', 'OFRECIDA')",
            (tenant_id, faena_id),
        )
        conn.execute(
            "UPDATE vacancies SET state = 'CLOSED' WHERE tenant_id = ? AND faena_id = ? "
            "AND state IN ('OPEN', 'OFFERED', 'UNFILLED')",
            (tenant_id, faena_id),
        )
        conn.execute(
            "UPDATE faenas SET status = ?, version = version + 1, updated_at = ? WHERE id = ? AND tenant_id = ?",
            (target_status.value, moment, faena_id, tenant_id),
        )
        for assignment in open_assignments:
            emit(
                conn,
                clock,
                tenant_id=tenant_id,
                event_type=EventType.ASSIGNMENT_CANCELLED,
                aggregate_id=str(assignment["id"]),
                aggregate_version=int(assignment["version"]) + 1,
                actor_type=ActorType.CONTRACTOR,
                actor_id=actor_id,
                data={"reason": target_status.value, "faena_id": faena_id},
            )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.FAENA_CHANGED,
            aggregate_id=faena_id,
            aggregate_version=int(row["version"]) + 1,
            actor_type=ActorType.CONTRACTOR,
            actor_id=actor_id,
            data={"status": target_status.value, "reason": reason.strip()},
        )
    return get_faena(conn, faena_id, tenant_id)


def close_faena(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    faena_id: str,
    tenant_id: str,
    expected_version: int,
    reason: str,
    actor_id: str = "SYSTEM",
) -> dict:
    """Cierra una faena publicada y detiene ofertas, sin alterar compromisos confirmados."""
    return _terminate_faena(
        conn, clock, faena_id=faena_id, tenant_id=tenant_id,
        expected_version=expected_version, target_status=FaenaStatus.CLOSED,
        reason=reason, actor_id=actor_id,
    )


def cancel_faena(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    faena_id: str,
    tenant_id: str,
    expected_version: int,
    reason: str,
    actor_id: str = "SYSTEM",
) -> dict:
    """Cancela una faena sin compromisos confirmados y revoca sus ofertas abiertas."""
    return _terminate_faena(
        conn, clock, faena_id=faena_id, tenant_id=tenant_id,
        expected_version=expected_version, target_status=FaenaStatus.CANCELLED,
        reason=reason, actor_id=actor_id,
    )
