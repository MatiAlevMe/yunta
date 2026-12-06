"""Proyecciones de solo lectura para la demo HTTP (`/api/demo/*`).

No calcula cupos, no muta estado y no inventa campos: traduce las tablas del Core al DTO que
consume `app/web`. La verdad operacional sigue siendo el dominio y las invariantes SQL.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.domain import policy
from yunta.domain.compatibility import CompatibilityStatus, evaluate
from yunta.services.common import load_list

PAY_UNIT = {"JORNADA": "JOURNEY", "HORA": "HOUR", "TRATO": "UNIT"}
WAITLIST_STATE = {
    "EN_ESPERA": "WAITING",
    "OFRECIDA": "OFFERED",
    "CONFIRMADA": "PROMOTED",
    "RETIRADA": "RETIRADA",
    "EXPIRADA": "EXPIRADA",
}
REASON_LABEL = {
    "DOBLE_COMPROMISO": "Bloqueada por confirmación superpuesta en otra faena.",
    "CAPACITY_FULL": "Cupos completos: quedó en lista de espera (NO VIAJES).",
    "OFFER_EXPIRED": "Oferta vencida; no equivale a rechazo ni inasistencia.",
    "WORKER_DECLINED": "Oferta rechazada explícitamente por el trabajador.",
    "CONTRACTOR_CANCELLED": "Cancelada por el contratista.",
    "WORKER_CANCELLED": "Cancelada por el trabajador.",
    "CANCELLED": "Cancelada.",
    "NO_CAPACITY": "Sin cupo disponible; no se confirmó.",
}
EVENT_SUMMARY = {
    "faena.published": "Faena publicada.",
    "assignment.offered": "Oferta enviada (no reserva cupo).",
    "assignment.confirmed": "Asignación confirmada.",
    "assignment.declined": "Asignación rechazada.",
    "assignment.cancelled": "Asignación cancelada.",
    "assignment.expired": "Oferta expirada.",
    "assignment.waitlisted": "Persona en lista de espera.",
    "assignment.blocked": "Asignación bloqueada.",
    "recovery.offered": "Oferta de recuperación enviada.",
    "recovery.completed": "Vacante recuperada.",
    "recovery.exhausted": "Vacante sin recuperar.",
    "proof.checkin": "Llegada registrada.",
}


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _hhmm(value: str, timezone: str) -> str:
    try:
        return datetime.fromisoformat(value).astimezone(ZoneInfo(timezone)).strftime("%H:%M")
    except (ValueError, KeyError):
        return value[11:16] if len(value) >= 16 else value


def _transport_label(row: sqlite3.Row, timezone: str) -> str:
    mode = str(row["mode"])
    if mode == "SELF":
        return "Movilización propia"
    return f"{mode} {row['pickup_zone']} ({_hhmm(str(row['departure_at']), timezone)})"


def _reason_label(reason_code: str | None) -> str | None:
    if reason_code is None:
        return None
    return REASON_LABEL.get(reason_code, reason_code)


def _compatibility_explanation(worker: sqlite3.Row, faena: sqlite3.Row) -> str:
    result = evaluate(
        worker_skills=load_list(worker["skills_declared"]),
        required_skills=load_list(faena["required_skills"]),
        worker_profile_version=worker["profile_version"],
        faena_version=faena["version"],
    )
    if result.status is CompatibilityStatus.ELIGIBLE:
        return "Compatible con las habilidades declaradas."
    if result.status is CompatibilityStatus.INELIGIBLE:
        missing = ", ".join(result.missing_fields) or "requisito duro"
        return f"No compatible: falta {missing}."
    missing = ", ".join(result.missing_fields) or "datos"
    return f"Faltan datos para evaluar compatibilidad: {missing}."


_OUTBOX_DELIVERY = {
    "PENDING": "PREPARED",
    "SENT": "SENT",
    "FAILED": "FAILED",
    "UNKNOWN": "UNKNOWN",
}


def _outbox_delivery_state(
    conn: sqlite3.Connection, assignment_id: str, vacancy_id: str | None
) -> str:
    """Lee el estado real del envío en `outbox`; no confunde preparado con enviado."""
    row = conn.execute(
        """
        SELECT o.state
        FROM outbox o
        JOIN operational_events e ON e.id = o.event_id
        WHERE (e.aggregate_id = ? AND e.type = 'assignment.offered')
           OR (e.aggregate_id = ? AND e.type = 'recovery.offered')
        ORDER BY o.created_at DESC, o.id DESC
        LIMIT 1
        """,
        (assignment_id, vacancy_id or ""),
    ).fetchone()
    if row is None:
        return "PREPARED"
    return _OUTBOX_DELIVERY.get(str(row["state"]).upper(), "PREPARED")


def _offer_dict(
    conn: sqlite3.Connection,
    row: sqlite3.Row | None,
    *,
    channel_mode: str = "simulated",
) -> dict | None:
    if row is None:
        return None
    # El Core registra el intento; el proveedor no confirma entrega ni lectura.
    delivery_state = _outbox_delivery_state(
        conn, str(row["assignment_id"]), row["vacancy_id"]
    )
    return {
        "id": row["id"],
        "assignment_id": row["assignment_id"],
        "terms_version": row["terms_version"],
        "vacancy_id": row["vacancy_id"],
        "prepared_at": row["prepared_at"],
        "sent_at": row["sent_at"],
        "expires_at": row["expires_at"],
        "state": row["state"],
        "delivery_state": delivery_state,
        "channel_mode": channel_mode,
    }


def _receipt_dict(conn: sqlite3.Connection, assignment_id: str) -> dict | None:
    row = conn.execute(
        "SELECT * FROM acceptance_receipts WHERE assignment_id = ?", (assignment_id,)
    ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "assignment_id": row["assignment_id"],
        "offer_id": row["offer_id"],
        "worker_id": row["worker_id"],
        "terms_version": row["terms_version"],
        "terms_hash": row["terms_hash"],
        "accepted_at": row["accepted_at"],
        # El Core no persiste el canal de aceptación; no se atribuye a WhatsApp.
        "channel": "simulated",
        "operational_note": "Comprobante operacional: no es contrato ni consentimiento legal.",
    }


def _assignment_dict(
    conn: sqlite3.Connection,
    assignment: sqlite3.Row,
    *,
    worker: sqlite3.Row,
    faena: sqlite3.Row,
    transports: dict[str, sqlite3.Row],
    channel_mode: str = "simulated",
) -> dict:
    offer = conn.execute(
        "SELECT * FROM offers WHERE assignment_id = ? ORDER BY prepared_at DESC, id DESC LIMIT 1",
        (assignment["id"],),
    ).fetchone()
    transport = transports.get(str(assignment["transport_option_id"] or ""))
    transport_label = (
        _transport_label(transport, str(faena["timezone"]))
        if transport is not None
        else "Sin transporte asignado"
    )
    state = str(assignment["state"])
    return {
        "id": assignment["id"],
        "faena_id": assignment["faena_id"],
        "faena_code": assignment["faena_id"],
        "worker_id": assignment["worker_id"],
        "worker_alias": worker["alias"],
        "state": state,
        "reason_code": assignment["reason_code"],
        "reason_label": _reason_label(assignment["reason_code"]),
        "version": assignment["version"],
        "terms_version": faena["terms_version"],
        "confirmed_at": assignment["confirmed_at"],
        "cancelled_at": assignment["updated_at"] if state == "CANCELADA" else None,
        "cancel_reason": assignment["reason_code"] if state == "CANCELADA" else None,
        "acceptance_receipt_id": assignment["acceptance_receipt_id"],
        "acceptance_receipt": _receipt_dict(conn, assignment["id"]),
        "transport_option_id": assignment["transport_option_id"],
        "transport_label": transport_label,
        "offer": _offer_dict(conn, offer, channel_mode=channel_mode),
        "compatibility_explanation": _compatibility_explanation(worker, faena),
    }


def _transport_options(
    conn: sqlite3.Connection, faena_id: str, timezone: str
) -> tuple[list[dict], dict[str, sqlite3.Row]]:
    rows = conn.execute(
        "SELECT * FROM transport_options WHERE faena_id = ? ORDER BY departure_at, id", (faena_id,)
    ).fetchall()
    occupied = {
        row["transport_option_id"]: row["total"]
        for row in conn.execute(
            "SELECT transport_option_id, COUNT(*) AS total FROM assignments "
            "WHERE faena_id = ? AND state IN ('CONFIRMADA', 'ASISTIO') "
            "AND transport_option_id IS NOT NULL GROUP BY transport_option_id",
            (faena_id,),
        ).fetchall()
    }
    options = [
        {
            "id": row["id"],
            "faena_id": row["faena_id"],
            "mode": row["mode"],
            "pickup_zone": row["pickup_zone"],
            "departure_at": row["departure_at"],
            "seats": row["seats"],
            "occupied_seats": int(occupied.get(row["id"], 0)),
            # Recurso físico compartido; lo necesita la UI What-if para `extra_capacity`.
            "resource_id": row["resource_id"],
        }
        for row in rows
        if row["active"]
    ]
    return options, {str(row["id"]): row for row in rows}


def _waitlist(conn: sqlite3.Connection, faena_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT wl.*, w.alias AS worker_alias FROM waitlist wl "
        "JOIN workers w ON w.id = wl.worker_id "
        "WHERE wl.faena_id = ? "
        "ORDER BY wl.first_yes_received_at IS NULL, wl.first_yes_received_at, wl.tie_break_id",
        (faena_id,),
    ).fetchall()
    return [
        {
            "id": row["id"],
            "worker_id": row["worker_id"],
            "worker_alias": row["worker_alias"],
            "faena_id": row["faena_id"],
            "first_yes_received_at": row["first_yes_received_at"],
            "tie_break_id": row["tie_break_id"],
            "state": WAITLIST_STATE.get(str(row["state"]), str(row["state"])),
            "current_offer_id": row["current_offer_id"],
        }
        for row in rows
    ]


def _vacancies(conn: sqlite3.Connection, faena_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM vacancies WHERE faena_id = ? ORDER BY opened_at, id", (faena_id,)
    ).fetchall()
    return [
        {
            "id": row["id"],
            "faena_id": row["faena_id"],
            "cancelled_assignment_id": row["cancelled_assignment_id"],
            "opened_at": row["opened_at"],
            "cutoff_at": row["cutoff_at"],
            "state": row["state"],
            "recovered_assignment_id": row["recovered_assignment_id"],
            "reason": row["reason"],
        }
        for row in rows
    ]


def faena_detail(
    conn: sqlite3.Connection,
    faena: sqlite3.Row,
    *,
    include_children: bool = True,
    channel_mode: str = "simulated",
    worker_view: str | None = None,
) -> dict:
    """Proyección de una faena.

    `worker_view` acota la vista a un trabajador: conserva los agregados de la faena (cupos,
    confirmados, espera) pero solo devuelve sus propias asignaciones e inscripciones en espera. Lo usan
    las rutas `/api/demo/*` cuando la sesión es de rol WORKER, para que un trabajador no vea a los demás.
    """
    faena_id = str(faena["id"])
    transports, transport_by_id = _transport_options(conn, faena_id, str(faena["timezone"]))
    all_assignments = conn.execute(
        "SELECT a.*, w.alias AS worker_alias, w.profile_version AS worker_profile_version, "
        "w.skills_declared AS worker_skills, w.language AS worker_language "
        "FROM assignments a JOIN workers w ON w.id = a.worker_id "
        "WHERE a.faena_id = ? ORDER BY a.created_at, a.id",
        (faena_id,),
    ).fetchall()
    confirmed = sum(1 for row in all_assignments if row["state"] in {"CONFIRMADA", "ASISTIO"})
    waitlist_all = _waitlist(conn, faena_id) if include_children else []
    vacancies = _vacancies(conn, faena_id) if include_children else []
    active_offers = conn.execute(
        "SELECT COUNT(*) FROM offers o JOIN assignments a ON a.id = o.assignment_id "
        "WHERE a.faena_id = ? AND o.state IN ('PREPARED', 'SENT')",
        (faena_id,),
    ).fetchone()[0]
    visible_assignments = (
        all_assignments
        if worker_view is None
        else [row for row in all_assignments if str(row["worker_id"]) == worker_view]
    )
    visible_waitlist = (
        waitlist_all
        if worker_view is None
        else [item for item in waitlist_all if str(item["worker_id"]) == worker_view]
    )
    assignment_items = []
    if include_children:
        for row in visible_assignments:
            worker = conn.execute("SELECT * FROM workers WHERE id = ?", (row["worker_id"],)).fetchone()
            if worker is not None:
                assignment_items.append(
                    _assignment_dict(
                        conn,
                        row,
                        worker=worker,
                        faena=faena,
                        transports=transport_by_id,
                        channel_mode=channel_mode,
                    )
                )
    meeting = transports[0]["pickup_zone"] if transports else str(faena["location_label"])
    return {
        "id": faena_id,
        "code": faena_id,
        "contractor_id": faena["contractor_id"],
        "title": faena["title"],
        "task_label": faena["title"],
        "location_label": faena["location_label"],
        "meeting_point_label": meeting,
        "start_at": faena["start_at"],
        "end_at": faena["end_at"],
        "timezone": faena["timezone"],
        "capacity": faena["capacity"],
        "confirmed_count": confirmed,
        "available_count": max(0, int(faena["capacity"]) - confirmed),
        "waitlist_count": sum(1 for row in waitlist_all if row["state"] == "WAITING"),
        "active_offers_count": int(active_offers),
        "cancellations_count": sum(1 for row in all_assignments if row["state"] == "CANCELADA"),
        "recovered_vacancies_count": sum(1 for row in vacancies if row["state"] == "FILLED"),
        "declared_pay_minor": faena["declared_pay_minor"],
        "currency": faena["currency"],
        "pay_unit": PAY_UNIT.get(str(faena["pay_unit"]), "UNIT"),
        "terms_version": faena["terms_version"],
        "version": faena["version"],
        "offer_ttl_minutes_demo": int(policy.OFFER_TTL.total_seconds() // 60),
        "travel_cutoff_minutes_demo": int(policy.CUTOFF_BEFORE_START.total_seconds() // 60),
        "status": faena["status"],
        "transport_options": transports,
        "assignments": assignment_items,
        "waitlist": visible_waitlist,
        "vacancies": vacancies,
    }


def _faena_rows(conn: sqlite3.Connection, tenant_id: str) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM faenas WHERE tenant_id = ? ORDER BY start_at, id", (tenant_id,)
    ).fetchall()


def _demo_meta(conn: sqlite3.Connection) -> dict | None:
    row = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()
    return dict(row) if row else None


def dashboard_snapshot(
    conn: sqlite3.Connection,
    tenant_id: str,
    date: str | None = None,
    *,
    channel_mode: str = "simulated",
) -> dict:
    rows = _faena_rows(conn, tenant_id)
    faenas = [faena_detail(conn, row, channel_mode=channel_mode) for row in rows]
    events_count = conn.execute(
        "SELECT COUNT(*) FROM operational_events WHERE tenant_id = ?", (tenant_id,)
    ).fetchone()[0]
    meta = _demo_meta(conn) or {}
    published_total = sum(f["capacity"] for f in faenas if f["status"] == "PUBLISHED")
    return {
        "date": date or datetime.now(UTC).date().isoformat(),
        "as_of": _now_iso(),
        "snapshot_version": int(events_count) + 1,
        "provenance": "synthetic",
        "demo_run_id": meta.get("demo_run_id", ""),
        "contractor_id": faenas[0]["contractor_id"] if faenas else "",
        "summary": {
            "published_total": published_total,
            "confirmed_total": sum(f["confirmed_count"] for f in faenas),
            "available_total": sum(f["available_count"] for f in faenas),
            "waitlist_total": sum(f["waitlist_count"] for f in faenas),
            "active_offers_total": sum(f["active_offers_count"] for f in faenas),
            "cancellations_total": sum(f["cancellations_count"] for f in faenas),
            "recovered_vacancies_total": sum(
                f["recovered_vacancies_count"] for f in faenas
            ),
            "arrivals_synced_total": int(
                conn.execute(
                    "SELECT COUNT(*) FROM arrivals WHERE tenant_id = ?", (tenant_id,)
                ).fetchone()[0]
            ),
        },
        "faenas": faenas,
        "recent_events": _recent_events(conn, tenant_id, channel_mode=channel_mode),
    }


def _event_summary(row: sqlite3.Row) -> str:
    base = EVENT_SUMMARY.get(str(row["type"]), str(row["type"]))
    try:
        data = json.loads(row["data_minimal"] or "{}")
    except json.JSONDecodeError:
        data = {}
    detail = data.get("reason") or data.get("estado") or data.get("faena_id")
    return f"{base} ({detail})" if detail else base


def _recent_events(
    conn: sqlite3.Connection, tenant_id: str, *, channel_mode: str = "simulated"
) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM operational_events WHERE tenant_id = ? "
        "ORDER BY recorded_at DESC, id DESC LIMIT 40",
        (tenant_id,),
    ).fetchall()
    return [
        {
            "event_id": row["id"],
            "type": row["type"],
            "schema_version": row["schema_version"],
            "aggregate_id": row["aggregate_id"],
            "aggregate_version": row["aggregate_version"],
            "occurred_at": row["occurred_at"],
            "recorded_at": row["recorded_at"],
            "actor": {"type": row["actor_type"], "id": row["actor_id"]},
            "provenance": row["provenance"],
            "channel_mode": channel_mode,
            "demo_run_id": row["demo_run_id"] or "",
            "summary": _event_summary(row),
        }
        for row in rows
    ]


def assignment_record(
    conn: sqlite3.Connection,
    assignment_id: str,
    tenant_id: str,
    *,
    channel_mode: str = "simulated",
) -> dict:
    assignment = conn.execute(
        "SELECT * FROM assignments WHERE id = ? AND tenant_id = ?",
        (assignment_id, tenant_id),
    ).fetchone()
    if assignment is None:
        raise YuntaError(
            ErrorCode.NOT_FOUND, "Asignación no encontrada", {"assignment_id": assignment_id}
        )
    worker = conn.execute(
        "SELECT * FROM workers WHERE id = ?", (assignment["worker_id"],)
    ).fetchone()
    faena = conn.execute(
        "SELECT * FROM faenas WHERE id = ?", (assignment["faena_id"],)
    ).fetchone()
    if worker is None or faena is None:
        raise YuntaError(
            ErrorCode.NOT_FOUND, "Asignación incompleta", {"assignment_id": assignment_id}
        )
    _, transports = _transport_options(conn, str(faena["id"]), str(faena["timezone"]))
    return _assignment_dict(
        conn,
        assignment,
        worker=worker,
        faena=faena,
        transports=transports,
        channel_mode=channel_mode,
    )


def worker_assignments(
    conn: sqlite3.Connection,
    tenant_id: str,
    worker_id: str,
    *,
    channel_mode: str = "simulated",
) -> dict:
    worker = conn.execute(
        "SELECT * FROM workers WHERE id = ? AND tenant_id = ?", (worker_id, tenant_id)
    ).fetchone()
    if worker is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Trabajador no encontrado", {"worker_id": worker_id})

    faenas = []
    for row in _faena_rows(conn, tenant_id):
        detail = faena_detail(conn, row, channel_mode=channel_mode)
        faenas.append(
            {
                **detail,
                # El detalle completo contiene asignaciones de otras personas. La vista
                # del trabajador conserva la metadata de la faena, no las filas ajenas.
                "assignments": [
                    assignment
                    for assignment in detail["assignments"]
                    if assignment["worker_id"] == worker_id
                ],
                "waitlist": [],
                "vacancies": [],
            }
        )
    assignments = [
        assignment
        for faena in faenas
        for assignment in faena["assignments"]
        if assignment["worker_id"] == worker_id
    ]
    worker_transports = [
        option
        for faena in faenas
        for option in faena["transport_options"]
        if any(a["worker_id"] == worker_id for a in faena["assignments"])
    ]
    pickup_zones = sorted({option["pickup_zone"] for option in worker_transports})
    transport_modes = sorted({option["mode"] for option in worker_transports})
    if not transport_modes:
        transport_modes = [
            preference
            for preference in load_list(worker["transport_preferences"])
            if preference in {"BUS", "SELF"}
        ]
    relevant_faenas = [
        faena for faena in faenas if any(a["worker_id"] == worker_id for a in faena["assignments"])
    ] or faenas
    availability = (
        {
            "start_at": min(f["start_at"] for f in relevant_faenas),
            "end_at": max(f["end_at"] for f in relevant_faenas),
        }
        if relevant_faenas
        else {"start_at": _now_iso(), "end_at": _now_iso()}
    )
    has_confirmed = any(
        a["state"] in {"CONFIRMADA", "ASISTIO"} for a in assignments
    )
    has_wait = any(a["state"] in {"EN_ESPERA", "OFERTA_ENVIADA"} for a in assignments)
    if has_confirmed:
        message = (
            "Solo debes viajar a la faena donde apareces como CONFIRMADA. Si una faena dice "
            "EN ESPERA u OFERTA ENVIADA, no viajes por esa otra convocatoria."
        )
    elif has_wait:
        message = (
            "NO VIAJES todavía: no tienes un cupo confirmado en ninguna faena. Te avisaremos "
            "si se libera y confirmas una vacante."
        )
    else:
        message = "NO VIAJES: no tienes cupos confirmados ni ofertas activas vigentes."
    meta = _demo_meta(conn) or {}
    return {
        "as_of": _now_iso(),
        "snapshot_version": len(assignments) + 1,
        "provenance": "synthetic",
        "demo_run_id": meta.get("demo_run_id", ""),
        "worker": {
            "id": worker["id"],
            "alias": worker["alias"],
            "zone_label": "Sector sintético (sin domicilio)",
            "language": worker["language"],
            "transport_modes": transport_modes,
            "pickup_zones": pickup_zones,
            "declared_restrictions": [],
            "availability_interval": availability,
            "channel_mode": channel_mode,
            "profile_version": worker["profile_version"],
        },
        "faenas": faenas,
        "assignments": assignments,
        "no_travel_notice": {"active": not has_confirmed, "message": message},
    }


def faenas(
    conn: sqlite3.Connection,
    tenant_id: str,
    *,
    channel_mode: str = "simulated",
    worker_view: str | None = None,
) -> list[dict]:
    return [
        faena_detail(conn, row, channel_mode=channel_mode, worker_view=worker_view)
        for row in _faena_rows(conn, tenant_id)
    ]
