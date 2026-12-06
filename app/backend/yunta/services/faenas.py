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
}


def _terms_snapshot(row: sqlite3.Row) -> dict:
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

    snapshot = _terms_snapshot(row)
    terms_hash = _terms_hash(snapshot)
    with write_tx(conn):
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

    is_material = policy.material_change(row, changes)
    if is_material and commitments > 0:
        raise YuntaError(
            ErrorCode.TERMS_CHANGED,
            "Cambio material con compromisos: requiere revisión explícita",
            {"compromisos": commitments},
        )

    assignments = []
    values: list[object] = []
    for field, value in changes.items():
        assignments.append(f"{field} = ?")
        values.append(dump(list(value)) if field == "required_skills" else value)

    new_terms_version = row["terms_version"] + (1 if is_material else 0)
    moment = iso(clock.now())
    with write_tx(conn):
        conn.execute(
            f"UPDATE faenas SET {', '.join(assignments)}, terms_version = ?, version = version + 1, "
            "updated_at = ? WHERE id = ?",
            [*values, new_terms_version, moment, faena_id],
        )
        refreshed = load_faena(conn, faena_id, tenant_id)
        if is_material and refreshed["status"] == FaenaStatus.PUBLISHED:
            snapshot = _terms_snapshot(refreshed)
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
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.FAENA_CHANGED,
            aggregate_id=faena_id,
            aggregate_version=row["version"] + 1,
            actor_type=ActorType.CONTRACTOR,
            actor_id=actor_id,
            data={"campos": sorted(changes), "terms_version": new_terms_version},
            demo_run_id=demo_run_id,
        )
    return get_faena(conn, faena_id, tenant_id)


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
    }


def list_faenas(conn: sqlite3.Connection, tenant_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT id FROM faenas WHERE tenant_id = ? ORDER BY start_at, id", (tenant_id,)
    ).fetchall()
    return [get_faena(conn, row["id"], tenant_id) for row in rows]
