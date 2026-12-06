"""Servicio transaccional de evidencia F09 (ADR 0009).

Separa los tipos de evidencia (identidad, habilitación laboral, evidencia documental, competencia,
historial operacional, evaluación bilateral, referencia normativa y registro autorizado) y garantiza
que cada versión registre fuente, alcance, fecha, vigencia, procedencia, responsable, limitaciones e
historial. Nunca mezcla evidencia normativa con verificación de identidad y nunca presenta una
revisión humana como acreditación oficial.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from yunta.contracts.clock import Clock, iso
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.engines import ensure_optimization_on_path
from yunta.engines.evaluation_service import parse_utc as _parse_utc, tech_id as _tech_id

ensure_optimization_on_path()

from yunta_confianza import (  # noqa: E402
    DEFAULT_ALERT_THRESHOLDS,
    EvidenceRecord,
    SourceRef,
    appeal_evidence,
    correct_evidence,
    evidence_state,
    expiry_alerts,
    request_evidence_review,
    revoke_evidence,
)

EVIDENCE_KINDS = frozenset(
    {
        "IDENTITY",
        "WORK_AUTHORIZATION",
        "DOCUMENT_REVIEW",
        "COMPETENCY",
        "OPERATIONAL_HISTORY",
        "BILATERAL_EVALUATION",
        "NORMATIVE_REFERENCE",
        "AUTHORIZED_REGISTRY",
    }
)
# Compatibilidad con la especificación F09 y registros previos.
_KIND_ALIASES = {"DECLARATION": "COMPETENCY"}
_REVIEWED = "EVIDENCIA_REVISADA"
EXTERNAL_ACCREDITATION_PENDING = "ACREDITACION_EXTERNA_PENDIENTE"


def _normalize_kind(kind: str) -> str:
    canonical = _KIND_ALIASES.get(kind, kind)
    if canonical not in EVIDENCE_KINDS:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Tipo de evidencia no permitido", {"kind": kind})
    return canonical


def _source_from_dict(data: dict[str, Any]) -> SourceRef:
    return SourceRef(
        id=str(data["id"]),
        provider=str(data["provider"]),
        title=str(data["title"]),
        reference=str(data["reference"]),
        provenance=data["provenance"],
        retrieved_at=_parse_utc(data["retrieved_at"]),
        data_as_of=_parse_utc(data.get("data_as_of")),
        expires_at=_parse_utc(data.get("expires_at")),
        scope=str(data.get("scope", "")),
        version=str(data.get("version", "")),
        limitations=tuple(data.get("limitations", ())),
    )


def _source_to_dict(src: SourceRef) -> dict[str, Any]:
    return {
        "id": src.id,
        "provider": src.provider,
        "title": src.title,
        "reference": src.reference,
        "provenance": src.provenance,
        "retrieved_at": src.retrieved_at.isoformat(),
        "data_as_of": src.data_as_of.isoformat() if src.data_as_of else None,
        "expires_at": src.expires_at.isoformat() if src.expires_at else None,
        "scope": src.scope,
        "version": src.version,
        "limitations": list(src.limitations),
    }


def _evidence_from_row(row: sqlite3.Row) -> EvidenceRecord:
    return EvidenceRecord(
        id=str(row["id"]),
        tenant_id=str(row["tenant_id"]),
        subject_type=row["subject_type"],
        subject_id=str(row["subject_id"]),
        kind=_normalize_kind(str(row["kind"])),
        status=row["status"],
        source=_source_from_dict(json.loads(row["source_json"])),
        purpose=str(row["purpose"]),
        summary=str(row["summary"]),
        reviewed_at=_parse_utc(row["reviewed_at"]),
        valid_from=_parse_utc(row["valid_from"]),
        valid_until=_parse_utc(row["valid_until"]),
        reviewer_ref=row["reviewer_ref"],
        limitations=tuple(json.loads(row["limitations_json"] or "[]")),
        version=int(row["version"]),
        supersedes_id=row["supersedes_id"],
        responsible_ref=row["responsible_ref"],
    )


def _scope_of(row: sqlite3.Row) -> str:
    return str(row["scope"] or "")


def _evidence_to_dict(record: EvidenceRecord, *, as_of: datetime, scope: str = "", revoked: bool = False) -> dict[str, Any]:
    effective = evidence_state(record, as_of=as_of)
    al_pending = effective != "REVOKED" and (
        record.kind == "IDENTITY" or "NOT_IDENTITY_VERIFICATION" in record.limitations
    )
    return {
        "id": record.id,
        "tenant_id": record.tenant_id,
        "subject_type": record.subject_type,
        "subject_id": record.subject_id,
        "kind": record.kind,
        "status": record.status,
        "effective_status": effective,
        "source": _source_to_dict(record.source),
        "reason": record.purpose,
        "purpose": record.purpose,
        "summary": record.summary,
        "scope": scope,
        "reviewed_at": record.reviewed_at.isoformat() if record.reviewed_at else None,
        "valid_from": record.valid_from.isoformat() if record.valid_from else None,
        "valid_until": record.valid_until.isoformat() if record.valid_until else None,
        "reviewer_ref": record.reviewer_ref,
        "responsible_ref": record.responsible_ref,
        "limitations": list(record.limitations),
        "version": record.version,
        "supersedes_id": record.supersedes_id,
        "revoked": revoked or effective == "REVOKED",
        "accreditation_pending": al_pending,
        "accreditation_status": EXTERNAL_ACCREDITATION_PENDING if record.kind == "IDENTITY" else None,
        "not_identity_verification": record.kind != "IDENTITY",
    }


def _insert_evidence_row(
    conn: sqlite3.Connection,
    clock: Clock,
    record: EvidenceRecord,
    *,
    scope: str,
    revoked: bool = False,
) -> None:
    with write_tx(conn):
        conn.execute(
            "INSERT INTO evidence_records (id, tenant_id, subject_type, subject_id, kind, status, "
            "source_json, purpose, summary, reviewed_at, valid_from, valid_until, reviewer_ref, "
            "limitations_json, version, supersedes_id, created_at, scope, responsible_ref, revoked_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                record.id,
                record.tenant_id,
                record.subject_type,
                record.subject_id,
                record.kind,
                record.status,
                json.dumps(_source_to_dict(record.source), ensure_ascii=False),
                record.purpose,
                record.summary,
                record.reviewed_at.isoformat() if record.reviewed_at else None,
                record.valid_from.isoformat() if record.valid_from else None,
                record.valid_until.isoformat() if record.valid_until else None,
                record.reviewer_ref,
                json.dumps(list(record.limitations), ensure_ascii=False),
                record.version,
                record.supersedes_id,
                iso(clock.now()),
                scope,
                record.responsible_ref,
                iso(clock.now()) if revoked else None,
            ),
        )


def request_evidence(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    actor_id: str,
    subject_type: str,
    subject_id: str,
    kind: str,
    purpose: str,
    summary: str,
    source_provider: str,
    source_title: str,
    source_reference: str,
    source_provenance: str = "DECLARED",
    scope: str = "",
    source_scope: str = "",
    source_data_as_of: datetime | None = None,
    source_version: str = "",
    source_expires_at: datetime | None = None,
    valid_from: datetime | None = None,
    valid_until: datetime | None = None,
    limitations: tuple[str, ...] = (),
    responsible_ref: str | None = None,
) -> dict[str, Any]:
    """Crea la solicitud de evidencia en estado ``PENDIENTE`` (nunca auto-revisada)."""
    kind = _normalize_kind(kind)
    now = clock.now().astimezone(timezone.utc)
    try:
        source = SourceRef(
            id=_tech_id("SRC-"),
            provider=source_provider,
            title=source_title,
            reference=source_reference,
            provenance=source_provenance,  # type: ignore[arg-type]
            retrieved_at=now,
            data_as_of=source_data_as_of.astimezone(timezone.utc) if source_data_as_of else now,
            expires_at=source_expires_at.astimezone(timezone.utc) if source_expires_at else None,
            scope=source_scope or scope,
            version=source_version,
            limitations=limitations,
        )
        record = EvidenceRecord(
            id=_tech_id("EV-"),
            tenant_id=_tech_id("T", tenant_id),
            subject_type=subject_type,  # type: ignore[arg-type]
            subject_id=_tech_id("S", subject_id),
            kind=kind,  # type: ignore[arg-type]
            status="PENDIENTE",
            source=source,
            purpose=purpose,
            summary=summary,
            valid_from=valid_from.astimezone(timezone.utc) if valid_from else None,
            valid_until=valid_until.astimezone(timezone.utc) if valid_until else None,
            limitations=limitations,
            responsible_ref=responsible_ref or actor_id,
        )
    except ValueError as exc:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Evidencia inválida", {"detalle": str(exc)}) from exc
    _insert_evidence_row(conn, clock, record, scope=scope)
    return _evidence_to_dict(record, as_of=now, scope=scope)


def create_evidence(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    actor_id: str,
    subject_type: str,
    subject_id: str,
    kind: str,
    status: str,
    purpose: str,
    summary: str,
    source_provider: str,
    source_title: str,
    source_reference: str,
    source_provenance: str = "DECLARED",
    scope: str = "",
    source_scope: str = "",
    source_data_as_of: datetime | None = None,
    source_version: str = "",
    source_expires_at: datetime | None = None,
    valid_from: datetime | None = None,
    valid_until: datetime | None = None,
    limitations: tuple[str, ...] = (),
    responsible_ref: str | None = None,
) -> dict[str, Any]:
    """Compatibilidad: crea y, si se pide ``EVIDENCIA_REVISADA``, aplica revisión autorizada."""
    created = request_evidence(
        conn,
        clock,
        tenant_id=tenant_id,
        actor_id=actor_id,
        subject_type=subject_type,
        subject_id=subject_id,
        kind=kind,
        purpose=purpose,
        summary=summary,
        source_provider=source_provider,
        source_title=source_title,
        source_reference=source_reference,
        source_provenance=source_provenance,
        scope=scope,
        source_scope=source_scope,
        source_data_as_of=source_data_as_of,
        source_version=source_version,
        source_expires_at=source_expires_at,
        valid_from=valid_from,
        valid_until=valid_until,
        limitations=limitations,
        responsible_ref=responsible_ref,
    )
    if status not in {"PENDIENTE", _REVIEWED}:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Estado inicial inválido; usa la revisión autorizada para EVIDENCIA_REVISADA",
            {"status": status},
        )
    if status == _REVIEWED:
        return _review_in_place(
            conn,
            clock,
            tenant_id=tenant_id,
            created=created,
            reviewer_ref=actor_id,
            summary=None,
            valid_from=valid_from,
            valid_until=valid_until,
            limitations=limitations,
        )
    return created


def _load_row(conn: sqlite3.Connection, tenant_id: str, evidence_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM evidence_records WHERE id = ? AND tenant_id = ?",
        (evidence_id, _tech_id("T", tenant_id)),
    ).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Evidencia no encontrada", {"evidence_id": evidence_id})
    return row


def review_evidence(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    evidence_id: str,
    reviewer_ref: str,
    summary: str | None = None,
    valid_from: datetime | None = None,
    valid_until: datetime | None = None,
    limitations: tuple[str, ...] = (),
) -> dict[str, Any]:
    row = _load_row(conn, tenant_id, evidence_id)
    existing = _evidence_from_row(row)
    try:
        reviewed = request_evidence_review(
            existing,
            reviewer_ref=reviewer_ref,
            summary=summary,
            valid_from=valid_from,
            valid_until=valid_until,
            limitations=limitations,
        )
    except ValueError as exc:
        raise YuntaError(ErrorCode.INVALID_STATE, "Revisión inválida", {"detalle": str(exc)}) from exc
    now = clock.now().astimezone(timezone.utc)
    # Revisar una solicitud pendiente actualiza la misma versión en sitio (no crea versión nueva).
    with write_tx(conn):
        conn.execute(
            "UPDATE evidence_records SET status = ?, summary = ?, reviewer_ref = ?, reviewed_at = ?, "
            "valid_from = ?, valid_until = ?, limitations_json = ? WHERE id = ? AND tenant_id = ?",
            (
                reviewed.status,
                reviewed.summary,
                reviewed.reviewer_ref,
                reviewed.reviewed_at.isoformat() if reviewed.reviewed_at else None,
                reviewed.valid_from.isoformat() if reviewed.valid_from else None,
                reviewed.valid_until.isoformat() if reviewed.valid_until else None,
                json.dumps(list(reviewed.limitations), ensure_ascii=False),
                reviewed.id,
                _tech_id("T", tenant_id),
            ),
        )
    updated = _evidence_from_row(_load_row(conn, tenant_id, evidence_id))
    return _evidence_to_dict(updated, as_of=now, scope=_scope_of(row))


def _review_in_place(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    created: dict[str, Any],
    reviewer_ref: str,
    summary: str | None,
    valid_from: datetime | None,
    valid_until: datetime | None,
    limitations: tuple[str, ...],
) -> dict[str, Any]:
    """Aplica la revisión autorizada sobre la solicitud recién creada (sin duplicar id)."""
    return review_evidence(
        conn,
        clock,
        tenant_id=tenant_id,
        evidence_id=created["id"],
        reviewer_ref=reviewer_ref,
        summary=summary,
        valid_from=valid_from,
        valid_until=valid_until,
        limitations=limitations,
    )


def correct_evidence_record(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    evidence_id: str,
    new_summary: str,
    reason: str,
    reviewer_ref: str,
) -> dict[str, Any]:
    row = _load_row(conn, tenant_id, evidence_id)
    existing = _evidence_from_row(row)
    try:
        corrected = correct_evidence(existing, new_summary=new_summary, reason=reason, reviewer_ref=reviewer_ref)
    except ValueError as exc:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Corrección inválida", {"detalle": str(exc)}) from exc
    _insert_evidence_row(conn, clock, corrected, scope=_scope_of(row))
    return _evidence_to_dict(corrected, as_of=clock.now().astimezone(timezone.utc), scope=_scope_of(row))


def appeal_evidence_record(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    evidence_id: str,
    reason: str,
) -> dict[str, Any]:
    row = _load_row(conn, tenant_id, evidence_id)
    existing = _evidence_from_row(row)
    try:
        appealed = appeal_evidence(existing, reason=reason)
    except ValueError as exc:
        raise YuntaError(ErrorCode.INVALID_STATE, "Apelación inválida", {"detalle": str(exc)}) from exc
    with write_tx(conn):
        conn.execute(
            "UPDATE evidence_records SET status = ?, limitations_json = ? WHERE id = ? AND tenant_id = ?",
            (
                appealed.status,
                json.dumps(list(appealed.limitations), ensure_ascii=False),
                appealed.id,
                _tech_id("T", tenant_id),
            ),
        )
    return _evidence_to_dict(appealed, as_of=clock.now().astimezone(timezone.utc), scope=_scope_of(row))


def revoke_evidence_record(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    evidence_id: str,
    reason: str,
    reviewer_ref: str,
) -> dict[str, Any]:
    row = _load_row(conn, tenant_id, evidence_id)
    existing = _evidence_from_row(row)
    try:
        revoked = revoke_evidence(existing, reason=reason, reviewer_ref=reviewer_ref)
    except ValueError as exc:
        raise YuntaError(ErrorCode.INVALID_STATE, "Revocación inválida", {"detalle": str(exc)}) from exc
    now = clock.now().astimezone(timezone.utc)
    with write_tx(conn):
        conn.execute(
            "UPDATE evidence_records SET status = ?, limitations_json = ?, reviewer_ref = ?, revoked_at = ? "
            "WHERE id = ? AND tenant_id = ?",
            (
                revoked.status,
                json.dumps(list(revoked.limitations), ensure_ascii=False),
                revoked.reviewer_ref,
                iso(now),
                revoked.id,
                _tech_id("T", tenant_id),
            ),
        )
    return _evidence_to_dict(revoked, as_of=now, scope=_scope_of(row), revoked=True)


def _record_alerts(
    conn: sqlite3.Connection, clock: Clock, tenant_id: str, alerts: tuple[tuple[str, int], ...],
) -> list[dict[str, Any]]:
    """Persiste cada alerta una sola vez por evidencia/versión/umbral (deduplicación real)."""
    norm_tenant = _tech_id("T", tenant_id)
    emitted: list[dict[str, Any]] = []
    now_iso = iso(clock.now())
    with write_tx(conn):
        for evidence_id, threshold in alerts:
            row = conn.execute(
                "SELECT version, valid_until FROM evidence_records WHERE id = ? AND tenant_id = ?",
                (evidence_id, norm_tenant),
            ).fetchone()
            if row is None:
                continue
            cur = conn.execute(
                "INSERT OR IGNORE INTO evidence_alerts "
                "(id, tenant_id, evidence_id, evidence_version, days_threshold, valid_until, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    _tech_id("EAL-"),
                    norm_tenant,
                    evidence_id,
                    int(row["version"]),
                    int(threshold),
                    str(row["valid_until"]),
                    now_iso,
                ),
            )
            if cur.rowcount:
                emitted.append({"evidence_id": evidence_id, "days_threshold": threshold})
    return emitted


def dashboard_document_alerts(conn: sqlite3.Connection, tenant_id: str, faena_ids: set[str],
                              as_of: datetime) -> list[dict]:
    rows = conn.execute(
        "SELECT e.* FROM evidence_records e WHERE e.tenant_id = ? AND e.subject_type = 'FAENA' "
        "AND e.kind = 'DOCUMENT_REVIEW' AND e.revoked_at IS NULL AND NOT EXISTS "
        "(SELECT 1 FROM evidence_records n WHERE n.tenant_id = e.tenant_id AND n.supersedes_id = e.id) "
        "ORDER BY e.subject_id, e.id", (tenant_id,),
    )
    records = [_evidence_from_row(row) for row in rows if row["subject_id"] in faena_ids]
    thresholds: dict[str, list[int]] = {}
    for identifier, days in expiry_alerts(records, as_of=as_of):
        thresholds.setdefault(identifier, []).append(days)
    return [
        {"faena_id": record.subject_id, "evidence_id": record.id,
         "status": evidence_state(record, as_of=as_of), "days_thresholds": thresholds.get(record.id, [])}
        for record in records
        if record.id in thresholds or evidence_state(record, as_of=as_of) == "EXPIRED"
    ]


def list_evidence_with_alerts(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    subject_type: str,
    subject_id: str,
    persist_alerts: bool = True,
) -> dict[str, Any]:
    now = clock.now().astimezone(timezone.utc)
    norm_tenant = _tech_id("T", tenant_id)
    norm_subject = _tech_id("S", subject_id)
    rows = conn.execute(
        "SELECT * FROM evidence_records WHERE tenant_id = ? AND subject_type = ? AND subject_id = ? "
        "ORDER BY version, created_at",
        (norm_tenant, subject_type, norm_subject),
    ).fetchall()
    records = [_evidence_from_row(r) for r in rows]
    # Solo la última versión por tipo alerta, para no duplicar por versiones anteriores.
    latest_by_kind: dict[str, EvidenceRecord] = {}
    for row, record in zip(rows, records):
        previous = latest_by_kind.get(record.kind)
        if previous is None or record.version >= previous.version:
            latest_by_kind[record.kind] = record
    alerts = expiry_alerts(tuple(latest_by_kind.values()), as_of=now)
    emitted = _record_alerts(conn, clock, tenant_id, alerts) if persist_alerts else []
    types: dict[str, int] = {}
    for record in records:
        types[record.kind] = types.get(record.kind, 0) + 1
    return {
        "tenant_id": norm_tenant,
        "subject_type": subject_type,
        "subject_id": norm_subject,
        "as_of": now.isoformat(),
        "records": [_evidence_to_dict(rec, as_of=now, scope=_scope_of(row)) for rec, row in zip(records, rows)],
        "evidence_types": [
            {
                "kind": kind,
                "count": types[kind],
                "latest_effective_status": evidence_state(latest_by_kind[kind], as_of=now)
                if kind in latest_by_kind
                else "UNKNOWN",
                "not_identity_verification": kind != "IDENTITY",
            }
            for kind in sorted(types)
        ],
        "expiry_alerts": [{"evidence_id": eid, "days_threshold": days} for eid, days in alerts],
        "new_alerts_recorded": emitted,
        "alert_policy": {
            "thresholds_days": list(DEFAULT_ALERT_THRESHOLDS),
            "deduplicated": True,
            "cancels_capacity": False,
            "note": "El vencimiento exige revisión humana; nunca cancela un cupo automáticamente.",
        },
    }


def list_evidence_history(conn: sqlite3.Connection, clock: Clock, *, tenant_id: str, evidence_id: str) -> dict[str, Any]:
    """Historial completo (versionado) de una evidencia; nunca se borra en silencio."""
    norm_tenant = _tech_id("T", tenant_id)
    anchor = _load_row(conn, tenant_id, evidence_id)
    root_id = evidence_id
    seen: set[str] = set()
    chain: list[EvidenceRecord] = []
    cursor: str | None = evidence_id
    while cursor and cursor not in seen:
        seen.add(cursor)
        row = conn.execute(
            "SELECT * FROM evidence_records WHERE id = ? AND tenant_id = ?", (cursor, norm_tenant)
        ).fetchone()
        if row is None:
            break
        chain.append(_evidence_from_row(row))
        cursor = row["supersedes_id"]
    # Incluye versiones que referencian al ancla (sucesoras).
    for successor in conn.execute(
        "SELECT * FROM evidence_records WHERE tenant_id = ? AND supersedes_id = ?",
        (norm_tenant, evidence_id),
    ).fetchall():
        chain.append(_evidence_from_row(successor))
    chain.sort(key=lambda item: item.version)
    now = clock.now().astimezone(timezone.utc)
    return {
        "tenant_id": norm_tenant,
        "evidence_id": root_id,
        "anchor_subject": str(anchor["subject_id"]),
        "versions": [
            _evidence_to_dict(rec, as_of=now, scope=_scope_of(anchor))
            | {"effective_status": evidence_state(rec, as_of=now)}
            for rec in chain
        ],
    }
