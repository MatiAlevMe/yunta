"""Pasaporte Laboral Digital: proyección de lectura y fachada de operaciones.

Capas (cada módulo ≤ 1000 líneas y con una sola responsabilidad):

* ``passport_edit``: escrituras transaccionales, versionado y revisiones append-only.
* ``passport_history``: historial de faenas, asistencia, jornadas verificadas y experiencia (solo lectura).
* ``passport_share``: enlaces compartidos (token opaco, expiración, revocación, alcance).
* ``passport`` (este módulo): proyección completa, vistas autorizadas y fachada con la API histórica.

El Pasaporte no mantiene una segunda verdad: lo declarado vive en ``worker_*``/``passport_*`` y lo probado se
deriva de asignaciones, Proof y evaluaciones. Nada de lo que aquí se muestra proviene de un LLM sin confirmación.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from yunta.contracts.clock import Clock
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.domain import policy
from yunta.services import passport_edit, passport_share
from yunta.services.common import load_list, load_worker
from yunta.services.passport_edit import Origin
from yunta.services.passport_history import build_experience, compute_history

# Reexportado para los consumidores históricos (agentes, rutas, pruebas).
list_revisions = passport_edit.list_revisions
list_passport_shares = passport_share.list_shares
SHAREABLE_SECTIONS = passport_share.SHAREABLE_SECTIONS


def _load_json_dict(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except ValueError:
        return {}


def list_competency_catalog(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT code, label_es, label_ht, aliases_json FROM competency_catalog WHERE active = 1 ORDER BY code"
    ).fetchall()
    return [
        {
            "code": str(r["code"]),
            "label_es": str(r["label_es"]),
            "label_ht": str(r["label_ht"]),
            "aliases": load_list(r["aliases_json"]),
        }
        for r in rows
    ]


# --------------------------------------------------------------------------------------------
# Proyección
# --------------------------------------------------------------------------------------------


def _passport_profile(conn: sqlite3.Connection, tenant_id: str, worker_id: str) -> dict[str, Any]:
    """Fila de perfil o valores por defecto: leer un pasaporte nunca escribe en la base."""
    row = conn.execute(
        "SELECT * FROM worker_passport_profiles WHERE worker_id = ? AND tenant_id = ?", (worker_id, tenant_id)
    ).fetchone()
    if row is not None:
        return dict(row)
    return {
        "zone_label": "",
        "availability_status": "UNKNOWN",
        "max_travel_minutes": None,
        "preferred_zones_json": "[]",
        "preferred_shift_types_json": "[]",
        "preferred_schedule_json": "{}",
        "min_pay_minor": None,
        "min_pay_unit": None,
        "continuity_opt_in": 0,
        "preferred_pickup_zones_json": "[]",
        "whatsapp_interview_opt_in": 1,
    }


def _competency_rows(
    conn: sqlite3.Connection, wrow: sqlite3.Row, tenant_id: str, worker_id: str, backed_counts: dict[str, int]
) -> list[dict[str, Any]]:
    catalog = {item["code"]: item for item in list_competency_catalog(conn)}
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for c in conn.execute(
        "SELECT * FROM worker_competencies WHERE tenant_id = ? AND worker_id = ? ORDER BY updated_at DESC, id",
        (tenant_id, worker_id),
    ).fetchall():
        code = str(c["activity_code"]).lower()
        seen.add((code, str(c["crop_code"] or "")))
        op_count = backed_counts.get(code, 0)
        stored = str(c["backing_status"])
        cat = catalog.get(code)
        out.append(
            {
                "id": str(c["id"]),
                "activity_code": code,
                "crop_code": c["crop_code"],
                "in_catalog": cat is not None,
                "label_es": cat["label_es"] if cat else f"{code} (pendiente revisión)",
                "label_ht": cat["label_ht"] if cat else code,
                "seasons_declared": c["seasons_declared"],
                "years_declared": c["years_declared"],
                "tasks_description": str(c["tasks_description"] or ""),
                "evidence_ids": load_list(c["evidence_ids_json"]),
                "backing_status": "OPERATIONAL_BACKED" if stored == "DECLARED" and op_count > 0 else stored,
                "operational_shifts_count": op_count,
                "updated_at": str(c["updated_at"]),
            }
        )
    # Habilidades que solo existen en el caché (datos previos a la migración 008): se muestran sin escribir.
    for raw in load_list(wrow["skills_declared"]):
        code = raw.lower()
        if any(code == k[0] for k in seen):
            continue
        cat = catalog.get(code)
        op_count = backed_counts.get(code, 0)
        out.append(
            {
                "id": f"LEGACY-{worker_id}-{code}",
                "activity_code": code,
                "crop_code": None,
                "in_catalog": cat is not None,
                "label_es": cat["label_es"] if cat else code,
                "label_ht": cat["label_ht"] if cat else code,
                "seasons_declared": None,
                "years_declared": None,
                "tasks_description": "",
                "evidence_ids": [],
                "backing_status": "OPERATIONAL_BACKED" if op_count > 0 else "DECLARED",
                "operational_shifts_count": op_count,
                "updated_at": str(wrow["updated_at"]),
            }
        )
    return out


def _availability_block(
    conn: sqlite3.Connection, tenant_id: str, worker_id: str, status: str
) -> dict[str, Any]:
    rule_rows = conn.execute(
        "SELECT * FROM worker_availability_rules WHERE tenant_id = ? AND worker_id = ? AND active = 1 "
        "ORDER BY rule_kind, weekday, start_at, id",
        (tenant_id, worker_id),
    ).fetchall()
    avail_rows = conn.execute(
        "SELECT id, start_at, end_at, state, confirmed_at FROM worker_availability "
        "WHERE tenant_id = ? AND worker_id = ? ORDER BY start_at",
        (tenant_id, worker_id),
    ).fetchall()
    commitments = [
        dict(c)
        for c in conn.execute(
            "SELECT a.id AS assignment_id, a.faena_id, a.state, f.title, f.start_at, f.end_at "
            "FROM assignments a JOIN faenas f ON f.id = a.faena_id "
            "WHERE a.tenant_id = ? AND a.worker_id = ? AND a.state IN ('CONFIRMADA', 'ASISTIO') ORDER BY f.start_at",
            (tenant_id, worker_id),
        ).fetchall()
    ]
    conflicts: list[dict[str, Any]] = []
    for i, c1 in enumerate(commitments):
        s1, e1 = policy.parse(str(c1["start_at"])), policy.parse(str(c1["end_at"]))
        for c2 in commitments[i + 1 :]:
            s2, e2 = policy.parse(str(c2["start_at"])), policy.parse(str(c2["end_at"]))
            if s1 < e2 and s2 < e1:
                conflicts.append(
                    {
                        "kind": "COMMITMENT_OVERLAP",
                        "assignment_ids": [c1["assignment_id"], c2["assignment_id"]],
                        "detail": f"Traslape entre faenas {c1['faena_id']} y {c2['faena_id']}.",
                    }
                )
        for rr in rule_rows:
            if rr["rule_kind"] == "EXCEPTION_UNAVAILABLE" and rr["start_at"] and rr["end_at"]:
                rs, re_dt = policy.parse(str(rr["start_at"])), policy.parse(str(rr["end_at"]))
                if s1 < re_dt and rs < e1:
                    conflicts.append(
                        {
                            "kind": "UNAVAILABILITY_CONFLICT",
                            "assignment_id": c1["assignment_id"],
                            "rule_id": str(rr["id"]),
                            "detail": f"Excepción de indisponibilidad traslapa con faena confirmada {c1['faena_id']}.",
                        }
                    )
    return {
        "status": status,
        "rules": [
            {
                "id": str(r["id"]),
                "rule_kind": str(r["rule_kind"]),
                "weekday": r["weekday"],
                "start_time": r["start_time"],
                "end_time": r["end_time"],
                "start_at": r["start_at"],
                "end_at": r["end_at"],
                "is_hard_constraint": bool(r["is_hard_constraint"]),
                "reason": str(r["reason"] or ""),
            }
            for r in rule_rows
        ],
        "exact_windows": [dict(a) for a in avail_rows],
        "commitments": commitments,
        "conflicts": conflicts,
    }


def get_worker_passport(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    include_confidential: bool = True,
    evaluation_min_sample: int = 5,
) -> dict[str, Any]:
    """Proyecta el Pasaporte completo desde tablas y eventos; es de solo lectura."""
    from yunta.engines.confidence_adapter import get_evaluation_aggregates, get_trust_card

    wrow = load_worker(conn, worker_id, tenant_id)
    prow = _passport_profile(conn, tenant_id, worker_id)
    history = compute_history(conn, tenant_id, worker_id, now=clock.now().astimezone(timezone.utc))
    competencies = _competency_rows(conn, wrow, tenant_id, worker_id, history["backed_by_activity"])
    availability = _availability_block(conn, tenant_id, worker_id, str(prow["availability_status"]))
    evidence_rows = conn.execute(
        "SELECT id, kind, status, purpose, summary, source_json, limitations_json, version, valid_until "
        "FROM evidence_records WHERE tenant_id = ? AND subject_type = 'WORKER' AND subject_id = ? "
        "ORDER BY created_at DESC",
        (tenant_id, worker_id),
    ).fetchall()
    trust_card = get_trust_card(
        conn, clock, tenant_id=tenant_id, subject_type="WORKER", subject_id=worker_id,
        min_sample=evaluation_min_sample, enforced_min_sample=evaluation_min_sample,
    )
    eval_aggs = get_evaluation_aggregates(
        conn, tenant_id, worker_id, min_sample=evaluation_min_sample, enforced_min_sample=evaluation_min_sample
    )
    last_revision = conn.execute(
        "SELECT id, action, source, created_at FROM passport_revisions WHERE tenant_id = ? AND worker_id = ? "
        "ORDER BY profile_version DESC, created_at DESC LIMIT 1",
        (tenant_id, worker_id),
    ).fetchone()

    payload: dict[str, Any] = {
        "disclaimer": (
            "Pasaporte Laboral Yunta: registro operacional derivado de declaraciones y eventos verificables. "
            "No constituye certificado profesional oficial, contrato laboral ni puntaje universal."
        ),
        "basic_info": {
            "worker_id": str(wrow["id"]),
            "alias": str(wrow["alias"]),
            "language": str(wrow["language"]),
            "zone_label": str(prow["zone_label"] or ""),
            "availability_status": str(prow["availability_status"]),
            "opt_in": bool(wrow["opt_in"]),
            "whatsapp_interview_opt_in": bool(prow["whatsapp_interview_opt_in"]),
            "profile_version": int(wrow["profile_version"]),
            "updated_at": str(wrow["updated_at"]),
            "last_revision": dict(last_revision) if last_revision else None,
        },
        "competencies": competencies,
        "experience": build_experience(competencies, history["backed_by_activity"], history["items"]),
        "availability": availability,
        "preferences": {
            "transport_preferences": load_list(wrow["transport_preferences"]),
            "preferred_zones": load_list(prow["preferred_zones_json"]),
            "max_travel_minutes": prow["max_travel_minutes"],
            "preferred_shift_types": load_list(prow["preferred_shift_types_json"]),
            "preferred_schedule": _load_json_dict(prow["preferred_schedule_json"]),
            "min_pay_minor": prow["min_pay_minor"],
            "min_pay_unit": prow["min_pay_unit"],
            "continuity_opt_in": bool(prow["continuity_opt_in"]),
            "preferred_pickup_zones": load_list(prow["preferred_pickup_zones_json"]),
        },
        "labor_history": {
            "items": history["items"],
            "indicators": history["indicators"],
            "verified_shifts": history["verified_shifts"],
        },
        "attendance": history["attendance"],
        "trust": {
            "card": trust_card,
            "evaluation_aggregates": eval_aggs,
            "evidence": [
                {
                    "id": str(e["id"]),
                    "kind": str(e["kind"]),
                    "status": str(e["status"]),
                    "purpose": str(e["purpose"]),
                    "summary": str(e["summary"]),
                    "source": _load_json_dict(e["source_json"]),
                    "limitations": load_list(e["limitations_json"]),
                    "version": int(e["version"]),
                    "valid_until": e["valid_until"],
                }
                for e in evidence_rows
            ],
        },
    }
    if include_confidential:
        payload["shares"] = passport_share.list_shares(conn, clock, tenant_id=tenant_id, worker_id=worker_id)
        payload["evaluations"] = [
            {
                "id": str(ev["id"]),
                "assignment_id": str(ev["assignment_id"]),
                "direction": str(ev["direction"]),
                "subject_id": ev["subject_id"],
                "answers": json.loads(ev["answers_json"]),
                "status": str(ev["status"]),
                "version": int(ev["version"]),
                "disputed": bool(ev["disputed"]),
                "submitted_at": str(ev["submitted_at"]),
            }
            for ev in conn.execute(
                "SELECT id, assignment_id, direction, subject_id, answers_json, status, version, disputed, submitted_at "
                "FROM evaluations WHERE tenant_id = ? AND assignment_id IN "
                "(SELECT id FROM assignments WHERE tenant_id = ? AND worker_id = ?) ORDER BY submitted_at DESC",
                (tenant_id, tenant_id, worker_id),
            ).fetchall()
        ]
    return payload


def compact_context(conn: sqlite3.Connection, tenant_id: str, worker_id: str) -> dict[str, Any]:
    """Resumen mínimo del Pasaporte vigente para dar contexto a los agentes (sin historial ni confianza)."""
    wrow = load_worker(conn, worker_id, tenant_id)
    prow = _passport_profile(conn, tenant_id, worker_id)
    competencies = [
        {
            "activity_code": str(c["activity_code"]),
            "crop_code": c["crop_code"],
            "seasons_declared": c["seasons_declared"],
            "years_declared": c["years_declared"],
        }
        for c in conn.execute(
            "SELECT activity_code, crop_code, seasons_declared, years_declared FROM worker_competencies "
            "WHERE tenant_id = ? AND worker_id = ? ORDER BY activity_code", (tenant_id, worker_id),
        ).fetchall()
    ]
    known = {c["activity_code"] for c in competencies}
    competencies += [{"activity_code": s.lower()} for s in load_list(wrow["skills_declared"]) if s.lower() not in known]
    rules = [
        {k: r[k] for k in ("rule_kind", "weekday", "start_time", "end_time", "start_at", "end_at", "is_hard_constraint")}
        for r in conn.execute(
            "SELECT rule_kind, weekday, start_time, end_time, start_at, end_at, is_hard_constraint "
            "FROM worker_availability_rules WHERE tenant_id = ? AND worker_id = ? AND active = 1", (tenant_id, worker_id),
        ).fetchall()
    ]
    return {
        "profile_version": int(wrow["profile_version"]),
        "language": str(wrow["language"]),
        "zone_label": str(prow["zone_label"] or ""),
        "competencies": competencies,
        "availability_status": str(prow["availability_status"]),
        "availability_rules": rules,
        "transport_preferences": load_list(wrow["transport_preferences"]),
        "preferred_zones": load_list(prow["preferred_zones_json"]),
        "max_travel_minutes": prow["max_travel_minutes"],
        "min_pay_declared": prow["min_pay_minor"] is not None,
    }


# --------------------------------------------------------------------------------------------
# Vistas para terceros (contratista autorizado y enlace compartido)
# --------------------------------------------------------------------------------------------


def _redact_for_third_party(passport: dict[str, Any]) -> dict[str, Any]:
    """Quita motivos privados, remuneración mínima, consentimientos y texto libre de disputas."""
    view = json.loads(json.dumps(passport, default=str))
    view["basic_info"].pop("opt_in", None)
    view["basic_info"].pop("whatsapp_interview_opt_in", None)
    view["basic_info"].pop("last_revision", None)
    for rule in view["availability"]["rules"]:
        rule["reason"] = ""
    for key in ("min_pay_minor", "min_pay_unit", "preferred_schedule", "preferred_shift_types"):
        view["preferences"].pop(key, None)
    for item in view["labor_history"]["items"]:
        item["dispute_reason"] = None
    for ev in view["trust"]["evidence"]:
        ev["source"] = {}
    return view


def assert_contractor_may_view(
    conn: sqlite3.Connection, *, tenant_id: str, contractor_id: str | None, worker_id: str
) -> None:
    """El contratista solo consulta a quien dio contacto (opt-in) o ya participó en una de sus faenas."""
    wrow = load_worker(conn, worker_id, tenant_id)
    if bool(wrow["opt_in"]) and bool(wrow["active"]):
        return
    if contractor_id:
        related = conn.execute(
            "SELECT 1 FROM assignments a JOIN faenas f ON f.id = a.faena_id "
            "WHERE a.tenant_id = ? AND a.worker_id = ? AND f.contractor_id = ? LIMIT 1",
            (tenant_id, worker_id, contractor_id),
        ).fetchone()
        if related:
            return
    raise YuntaError(
        ErrorCode.FORBIDDEN,
        "El trabajador no autorizó contacto ni tiene historial con este contratista.",
        {"reason_code": "WORKER_NOT_AUTHORIZED"},
    )


def get_contractor_authorized_worker_passport(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    evaluation_min_sample: int = 5,
    contractor_id: str | None = None,
    enforce_authorization: bool = False,
) -> dict[str, Any]:
    """Vista autorizada para contratista: sin evaluaciones confidenciales ni datos privados."""
    if enforce_authorization:
        assert_contractor_may_view(conn, tenant_id=tenant_id, contractor_id=contractor_id, worker_id=worker_id)
    passport = _redact_for_third_party(
        get_worker_passport(
            conn, clock, tenant_id=tenant_id, worker_id=worker_id, include_confidential=False,
            evaluation_min_sample=evaluation_min_sample,
        )
    )
    basic = passport["basic_info"]
    return {
        "disclaimer": passport["disclaimer"],
        "basic_info": {
            k: basic[k]
            for k in ("worker_id", "alias", "language", "zone_label", "availability_status", "profile_version")
        },
        "competencies": passport["competencies"],
        "experience": passport["experience"],
        "availability": {
            "status": passport["availability"]["status"],
            "exact_windows": passport["availability"]["exact_windows"],
            "commitments": passport["availability"]["commitments"],
        },
        "preferences": {
            "transport_preferences": passport["preferences"]["transport_preferences"],
            "preferred_zones": passport["preferences"]["preferred_zones"],
            "continuity_opt_in": passport["preferences"]["continuity_opt_in"],
        },
        "labor_history": passport["labor_history"],
        "attendance": passport["attendance"],
        "trust": passport["trust"],
    }


def get_shared_passport_by_token(
    conn: sqlite3.Connection,
    clock: Clock,
    token: str,
    *,
    tenant_id: str | None = None,
    evaluation_min_sample: int = 5,
) -> dict[str, Any]:
    """Proyección de solo lectura limitada al alcance del enlace. ``tenant_id`` opcional restringe el tenant."""
    row = passport_share.resolve_share(conn, clock, token)
    if tenant_id is not None and str(row["tenant_id"]) != tenant_id:
        raise YuntaError(ErrorCode.NOT_FOUND, "Enlace de pasaporte inválido o revocado")
    passport = _redact_for_third_party(
        get_worker_passport(
            conn, clock, tenant_id=str(row["tenant_id"]), worker_id=str(row["worker_id"]),
            include_confidential=False, evaluation_min_sample=evaluation_min_sample,
        )
    )
    allowed = list(dict.fromkeys(_load_json_dict(row["scope_json"]).get("sections", passport_share.DEFAULT_SECTIONS)))
    shared: dict[str, Any] = {
        "disclaimer": passport["disclaimer"],
        "shared_scope": allowed,
        "expires_at": str(row["expires_at"]),
        "read_only": True,
    }
    for section in passport_share.SHAREABLE_SECTIONS:
        if section not in allowed or section not in passport:
            continue
        data = passport[section]
        if section == "availability":
            data = {k: data[k] for k in ("status", "rules", "exact_windows")}  # sin compromisos con otras faenas
        shared[section] = data
    return shared


# --------------------------------------------------------------------------------------------
# Oportunidades compatibles (consume el mismo snapshot del optimizador: una sola verdad)
# --------------------------------------------------------------------------------------------


def window_covered(windows: Any, start: datetime, end: datetime) -> bool:
    """¿Alguna unión de ventanas cubre íntegramente ``[start, end]``? (ventanas con ``.start``/``.end``)."""
    ordered = sorted(windows or (), key=lambda w: w.start)
    cursor = start
    for w in ordered:
        if w.end <= cursor:
            continue
        if w.start > cursor:
            return False
        cursor = w.end
        if cursor >= end:
            return True
    return cursor >= end


def list_compatible_opportunities(
    conn: sqlite3.Connection, clock: Clock, *, tenant_id: str, worker_id: str
) -> dict[str, Any]:
    """Faenas publicadas compatibles con el Pasaporte y las excluidas con su motivo explícito.

    No reserva cupo ni ofrece nada: el cupo lo decide el backend. Usa el snapshot del optimizador para que
    esta lista y el solver nunca discrepen sobre disponibilidad, habilidades, condiciones y consentimiento.
    """
    from yunta.engines.snapshot_builder import build_snapshot

    load_worker(conn, worker_id, tenant_id)
    snapshot = build_snapshot(conn, clock, tenant_id).snapshot
    worker = next((w for w in snapshot.workers if w.id == worker_id), None)
    if worker is None:
        return {"worker_id": worker_id, "snapshot_version": snapshot.version, "compatible": [], "excluded": [],
                "note": "Trabajador inactivo: no participa en la optimización."}
    faenas = {
        str(r["id"]): r
        for r in conn.execute(
            "SELECT id, title, location_label, start_at, end_at, declared_pay_minor, pay_unit, capacity "
            "FROM faenas WHERE tenant_id = ? AND status = 'PUBLISHED'", (tenant_id,),
        ).fetchall()
    }
    candidates = {c.shift_id: c for c in snapshot.candidates if c.worker_id == worker_id}
    have = {s.strip().upper() for s in worker.skills}
    compatible: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for shift in snapshot.shifts:
        f = faenas.get(shift.id)
        if f is None:
            continue
        reasons: list[str] = []
        if {s.strip().upper() for s in shift.skills} - have:
            reasons.append("MISSING_SKILLS")
        if not worker.availability:
            reasons.append("AVAILABILITY_UNKNOWN")
        elif not window_covered(worker.availability, shift.window.start, shift.window.end):
            reasons.append("NOT_AVAILABLE_FOR_WINDOW")
        cand = candidates.get(shift.id)
        if cand is not None and not cand.terms_allowed:
            reasons.append("PREFERENCES_NOT_MET")
        if not worker.allows_contact:
            reasons.append("NO_CONTACT_CONSENT")
        for commitment in snapshot.commitments:
            if commitment.worker_id != worker_id:
                continue
            if commitment.shift_id == shift.id:
                reasons.append("ALREADY_COMMITTED")
            elif commitment.occupancy.start < shift.window.end and shift.window.start < commitment.occupancy.end:
                reasons.append("OVERLAPS_COMMITMENT")
        item = {
            "faena_id": shift.id,
            "title": str(f["title"]),
            "location_label": str(f["location_label"]),
            "start_at": str(f["start_at"]),
            "end_at": str(f["end_at"]),
            "pay_minor": int(f["declared_pay_minor"]),
            "pay_unit": str(f["pay_unit"]),
            "required_skills": list(shift.skills),
        }
        if reasons:
            excluded.append({**item, "reasons": list(dict.fromkeys(reasons))})
        else:
            compatible.append(item)
    return {
        "worker_id": worker_id,
        "snapshot_version": snapshot.version,
        "compatible": compatible,
        "excluded": excluded,
        "reserves_slot": False,
        "note": "Compatibilidad informativa; el cupo solo lo confirma el backend tras tu aceptación.",
    }


# --------------------------------------------------------------------------------------------
# Fachada con la API histórica (cada operación devuelve la proyección actualizada)
# --------------------------------------------------------------------------------------------


def _view(conn: sqlite3.Connection, clock: Clock, tenant_id: str, worker_id: str) -> dict[str, Any]:
    return get_worker_passport(conn, clock, tenant_id=tenant_id, worker_id=worker_id)


def _origin(actor_type: ActorType, actor_id: str | None, worker_id: str) -> Origin:
    return Origin(actor_type=actor_type, actor_id=actor_id or worker_id)


def update_passport_profile(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    expected_profile_version: int,
    changes: dict[str, Any],
    actor_type: ActorType = ActorType.WORKER,
    actor_id: str | None = None,
) -> dict[str, Any]:
    passport_edit.update_profile(
        conn, clock, tenant_id=tenant_id, worker_id=worker_id, expected_profile_version=expected_profile_version,
        changes=changes, origin=_origin(actor_type, actor_id, worker_id),
    )
    return _view(conn, clock, tenant_id, worker_id)


def upsert_worker_competency(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    activity_code: str,
    crop_code: str | None = None,
    seasons_declared: int | None = None,
    years_declared: float | None = None,
    tasks_description: str = "",
    competency_id: str | None = None,
    expected_profile_version: int | None = None,
    actor_type: ActorType = ActorType.WORKER,
    actor_id: str | None = None,
) -> dict[str, Any]:
    passport_edit.upsert_competency(
        conn, clock, tenant_id=tenant_id, worker_id=worker_id, activity_code=activity_code, crop_code=crop_code,
        seasons_declared=seasons_declared, years_declared=years_declared, tasks_description=tasks_description,
        competency_id=competency_id, expected_profile_version=expected_profile_version,
        origin=_origin(actor_type, actor_id, worker_id),
    )
    return _view(conn, clock, tenant_id, worker_id)


def delete_worker_competency(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    competency_id: str,
    expected_profile_version: int | None = None,
) -> dict[str, Any]:
    passport_edit.remove_competency(
        conn, clock, tenant_id=tenant_id, worker_id=worker_id, competency_id=competency_id,
        expected_profile_version=expected_profile_version,
    )
    return _view(conn, clock, tenant_id, worker_id)


def link_competency_evidence(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    competency_id: str,
    evidence_id: str,
    unlink: bool = False,
    expected_profile_version: int | None = None,
) -> dict[str, Any]:
    passport_edit.link_evidence(
        conn, clock, tenant_id=tenant_id, worker_id=worker_id, competency_id=competency_id,
        evidence_id=evidence_id, unlink=unlink, expected_profile_version=expected_profile_version,
    )
    return _view(conn, clock, tenant_id, worker_id)


def review_worker_competency(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    competency_id: str,
    decision: str,
    reason: str,
    reviewer_id: str,
    reviewer_type: ActorType = ActorType.REVIEWER,
) -> dict[str, Any]:
    passport_edit.review_competency(
        conn, clock, tenant_id=tenant_id, worker_id=worker_id, competency_id=competency_id, decision=decision,
        reason=reason, reviewer_id=reviewer_id, reviewer_type=reviewer_type,
    )
    return _view(conn, clock, tenant_id, worker_id)


def add_availability_rule(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    rule_kind: str,
    weekday: int | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    start_at: str | None = None,
    end_at: str | None = None,
    is_hard_constraint: bool = True,
    reason: str = "",
    expected_profile_version: int | None = None,
) -> dict[str, Any]:
    passport_edit.add_rule(
        conn, clock, tenant_id=tenant_id, worker_id=worker_id,
        rule={
            "rule_kind": rule_kind, "weekday": weekday, "start_time": start_time, "end_time": end_time,
            "start_at": start_at, "end_at": end_at, "is_hard_constraint": is_hard_constraint, "reason": reason,
        },
        expected_profile_version=expected_profile_version, origin=Origin(actor_id=worker_id),
    )
    return _view(conn, clock, tenant_id, worker_id)


def delete_availability_rule(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    rule_id: str,
    expected_profile_version: int | None = None,
) -> dict[str, Any]:
    passport_edit.remove_rule(
        conn, clock, tenant_id=tenant_id, worker_id=worker_id, rule_id=rule_id,
        expected_profile_version=expected_profile_version,
    )
    return _view(conn, clock, tenant_id, worker_id)


create_passport_share = passport_share.create_share
revoke_passport_share = passport_share.revoke_share
list_revisions = passport_edit.list_revisions
list_passport_shares = passport_share.list_shares
