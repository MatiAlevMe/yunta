"""Rutas HTTP mínimas de H3. El contrato se congela en H5; aquí no hay voz ni estáticos."""

from __future__ import annotations

import csv
import io
import sqlite3
from datetime import date as CalendarDate
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from fastapi.responses import Response

from yunta.api.dashboard_schemas import OperationalDashboard
from yunta.api.deps import get_clock, get_db, get_session, require_role
from yunta.api.openapi import FUTURE_FUNCTIONS
from yunta.api.runtime_status import runtime_status
from yunta.api.schemas import (
    AcceptRequest,
    ArrivalSyncRequest,
    CancelRequest,
    DeclineRequest,
    FaenaCreate,
    FaenaTerminalRequest,
    FaenaUpdate,
    OfferBatchRequest,
    OfferRequest,
    PublishRequest,
    RecoverRequest,
    WaitlistOptInRequest,
    WorkerCreate,
    WorkerUpdate,
)
from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.events import EventType
from yunta.db import write_tx
from yunta.integrations.core_bridge import schedule_outbox_dispatch
from yunta.engines import confidence_adapter, optimizer_adapter
from yunta.jobs.worker import run_maintenance_cycle_async
from yunta.services import arrivals as arrivals_svc
from yunta.services import assignments as cupos
from yunta.services import faenas as faenas_svc
from yunta.services import proof_challenges
from yunta.services import recovery as recovery_svc
from yunta.services import workers as workers_svc
from yunta.services.common import emit, load_assignment, new_id
from yunta.services.dashboard import dashboard as dashboard_projection

router = APIRouter(prefix="/api")


@router.get("/ready", operation_id="get_ready")
def ready(
    request: Request,
    conn: sqlite3.Connection = Depends(get_db),
):
    """Comprueba disponibilidad real de SQLite y migraciones aplicadas."""
    settings = request.app.state.settings
    if settings.proof_challenge_required and not proof_challenges.available(settings):
        raise YuntaError(ErrorCode.PROVIDER_UNAVAILABLE, "La política de Proof requiere una clave operativa")
    migrations = getattr(request.app.state, "migrations", {})
    tenants_count = int(conn.execute("SELECT COUNT(*) FROM tenants").fetchone()[0])
    workers_count = int(conn.execute("SELECT COUNT(*) FROM workers").fetchone()[0])
    faenas_count = int(conn.execute("SELECT COUNT(*) FROM faenas").fetchone()[0])
    return {
        "estado": "ready",
        "migraciones": migrations,
        "conteos": {
            "tenants": tenants_count,
            "workers": workers_count,
            "faenas": faenas_count,
        },
    }


@router.get("/session", operation_id="get_session_info")
def session_info(
    session=Depends(get_session),
    conn: sqlite3.Connection = Depends(get_db),
):
    """Devuelve el contexto autenticado de la sesión actual (D16)."""
    meta = conn.execute("SELECT demo_run_id, reset_epoch FROM demo_meta WHERE id = 1").fetchone()
    return {
        "tenant_id": session.tenant_id,
        "actor_type": session.actor_type,
        "actor_id": session.actor_id,
        "role": session.role,
        "user_id": session.user_id,
        "username": session.username,
        "display_name": session.display_name,
        "demo_run_id": str(meta["demo_run_id"]) if meta else None,
        "reset_epoch": str(meta["reset_epoch"]) if meta else None,
    }


@router.post("/workers", status_code=201, operation_id="create_worker")
def create_worker(
    body: WorkerCreate,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return workers_svc.create_worker(
        conn,
        clock,
        tenant_id=session.tenant_id,
        alias=body.alias,
        language=body.language,
        skills=body.skills,
        transport_preferences=body.transport_preferences,
        opt_in=body.opt_in,
    )


@router.get("/workers", operation_id="list_workers")
def list_workers(
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    rows = conn.execute(
        "SELECT id FROM workers WHERE tenant_id = ? ORDER BY id",
        (session.tenant_id,),
    ).fetchall()
    return {"workers": [workers_svc.get_worker(conn, str(r["id"]), session.tenant_id) for r in rows]}


@router.get("/workers/me", operation_id="get_my_worker")
def get_my_worker(
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return workers_svc.get_worker(conn, session.actor_id, session.tenant_id)


@router.patch("/workers/{worker_id}", operation_id="update_worker")
def update_worker(
    worker_id: str,
    body: WorkerUpdate,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    if session.role == "WORKER" and worker_id != session.actor_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo puedes editar tu propio perfil")
    changes = body.model_dump(exclude_none=True)
    expected_version = changes.pop("expected_profile_version")
    return workers_svc.update_worker(
        conn,
        clock,
        worker_id=worker_id,
        tenant_id=session.tenant_id,
        expected_profile_version=expected_version,
        changes=changes,
    )


@router.get("/workers/me/assignments", operation_id="get_worker_assignments")
def get_worker_assignments(
    worker_id: str | None = Query(default=None),
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    target_worker = session.actor_id if session.role == "WORKER" else (worker_id or session.actor_id)
    if session.role == "WORKER" and worker_id and worker_id != session.actor_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "No puedes consultar asignaciones de otra persona")

    worker = workers_svc.get_worker(conn, target_worker, session.tenant_id)
    meta = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()
    demo_run_id = str(meta["demo_run_id"]) if meta else "local"
    faenas = faenas_svc.list_faenas(conn, session.tenant_id)
    rows = conn.execute(
        "SELECT id FROM assignments WHERE tenant_id = ? AND worker_id = ? ORDER BY created_at, id",
        (session.tenant_id, target_worker),
    ).fetchall()
    assignments = [cupos.get_assignment(conn, str(r["id"])) for r in rows]

    has_confirmed = any(a["state"] in {"CONFIRMADA", "ASISTIO"} for a in assignments)
    has_wait_or_offer = any(a["state"] in {"EN_ESPERA", "OFERTA_ENVIADA"} for a in assignments)
    if has_confirmed:
        notice = (
            "Solo debes viajar a la faena donde apareces como CONFIRMADA. "
            "Si otra dice EN_ESPERA u OFERTA_ENVIADA, no viajes por esa otra convocatoria."
        )
    elif has_wait_or_offer:
        notice = (
            "NO VIAJES todavía: no tienes un cupo confirmado en ninguna faena. "
            "Te avisaremos si se libera y confirmas una vacante."
        )
    else:
        notice = "NO VIAJES: no tienes cupos confirmados ni ofertas activas vigentes."

    return {
        "as_of": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "demo_run_id": demo_run_id,
        "provenance": "synthetic",
        "worker": worker,
        "faenas": faenas,
        "assignments": assignments,
        "no_travel_notice": {
            "active": not has_confirmed,
            "message": notice,
        },
    }


@router.post("/faenas", status_code=201, operation_id="create_faena")
def create_faena(
    body: FaenaCreate,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return faenas_svc.create_faena(
        conn,
        clock,
        tenant_id=session.tenant_id,
        contractor_id=session.actor_id,
        title=body.title,
        location_label=body.location_label,
        start_at=body.start_at,
        end_at=body.end_at,
        timezone=body.timezone,
        capacity=body.capacity,
        currency=body.currency,
        declared_pay_minor=body.declared_pay_minor,
        pay_unit=body.pay_unit,
        required_skills=body.required_skills,
        transport_options=tuple(item.model_dump() for item in body.transport_options),
    )


@router.get("/faenas", operation_id="list_faenas")
def list_faenas(
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return {"faenas": faenas_svc.list_faenas(conn, session.tenant_id)}


@router.get("/faenas/{faena_id}", operation_id="get_faena")
def get_faena(
    faena_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return faenas_svc.get_faena(conn, faena_id, session.tenant_id)


@router.patch("/faenas/{faena_id}", operation_id="update_faena")
def update_faena(
    faena_id: str,
    body: FaenaUpdate,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    changes = body.model_dump(exclude_none=True)
    expected_version = changes.pop("expected_version")
    if "transport_options" in changes and session.role != "SYSTEM":
        existing = faenas_svc.get_faena(conn, faena_id, session.tenant_id)
        if existing["contractor_id"] != session.actor_id:
            raise YuntaError(ErrorCode.FORBIDDEN, "Solo el contratista dueño puede editar el transporte")
    return faenas_svc.update_faena(
        conn,
        clock,
        faena_id=faena_id,
        tenant_id=session.tenant_id,
        expected_version=expected_version,
        changes=changes,
        actor_id=session.actor_id,
    )


@router.post("/faenas/{faena_id}/publish", operation_id="publish_faena")
def publish_faena(
    faena_id: str,
    body: PublishRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return faenas_svc.publish_faena(
        conn,
        clock,
        faena_id=faena_id,
        tenant_id=session.tenant_id,
        expected_version=body.expected_version,
        actor_id=session.actor_id,
    )


@router.post("/faenas/{faena_id}/close", operation_id="close_faena")
def close_faena(
    faena_id: str,
    body: FaenaTerminalRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return faenas_svc.close_faena(
        conn, clock, faena_id=faena_id, tenant_id=session.tenant_id,
        expected_version=body.expected_version, reason=body.reason, actor_id=session.actor_id,
    )


@router.post("/faenas/{faena_id}/cancel", operation_id="cancel_faena")
def cancel_faena(
    faena_id: str,
    body: FaenaTerminalRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return faenas_svc.cancel_faena(
        conn, clock, faena_id=faena_id, tenant_id=session.tenant_id,
        expected_version=body.expected_version, reason=body.reason, actor_id=session.actor_id,
    )


@router.post("/faenas/{faena_id}/recover", operation_id="recover_faena")
def recover_faena(
    faena_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    body: RecoverRequest | None = None,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Ejecuta la recuperación FIFO determinista (F07/Core) sobre vacantes abiertas de la faena."""
    results = recovery_svc.recover(conn, clock, tenant_id=session.tenant_id, faena_id=faena_id)
    faena = faenas_svc.get_faena(conn, faena_id, session.tenant_id)
    if results:
        background_tasks.add_task(
            schedule_outbox_dispatch,
            request.app.state,
            clock,
            only_templates={"recovery.offered"},
            tenant_id=session.tenant_id,
        )
    return {"faena": faena, "recovery_results": results}


@router.post("/faenas/{faena_id}/apply", status_code=201, operation_id="apply_to_faena")
def apply_to_faena(
    faena_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Permite al trabajador postular a una faena publicada creando una oferta D1 (no confirma cupo)."""
    faenas_svc.get_faena(conn, faena_id, session.tenant_id)
    result = cupos.offer(
        conn,
        clock,
        tenant_id=session.tenant_id,
        faena_id=faena_id,
        worker_id=session.actor_id,
        actor_id=session.actor_id,
        idempotency_key=f"apply:{faena_id}:{session.actor_id}",
    )
    background_tasks.add_task(
        schedule_outbox_dispatch,
        request.app.state,
        clock,
        only_templates={"assignment.offered"},
        tenant_id=session.tenant_id,
    )
    return result


def _csv_safe(value: object) -> str:
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


@router.get("/faenas/{faena_id}/roster.csv", operation_id="export_faena_roster_csv")
def export_faena_roster_csv(
    faena_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    """Exportación operacional CSV (F12) sin PII ni validez de nómina/ERP."""
    faena = faenas_svc.get_faena(conn, faena_id, session.tenant_id)
    rows = conn.execute(
        "SELECT a.id AS assignment_id, a.worker_id, w.alias AS worker_alias, a.state, "
        "a.confirmed_at, a.acceptance_receipt_id, ar.server_recorded_at AS arrival_at "
        "FROM assignments a "
        "JOIN workers w ON w.id = a.worker_id "
        "LEFT JOIN arrivals ar ON ar.assignment_id = a.id "
        "WHERE a.tenant_id = ? AND a.faena_id = ? ORDER BY a.created_at, a.id",
        (session.tenant_id, faena_id),
    ).fetchall()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["# Exportación operacional Yunta (no es nómina oficial ni contrato)"])
    writer.writerow(
        [
            "faena_id",
            "faena_title",
            "terms_version",
            "assignment_id",
            "worker_id",
            "worker_alias",
            "state",
            "confirmed_at",
            "acceptance_receipt_id",
            "arrival_server_recorded_at",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                _csv_safe(faena["id"]),
                _csv_safe(faena["title"]),
                faena["terms_version"],
                _csv_safe(row["assignment_id"]),
                _csv_safe(row["worker_id"]),
                _csv_safe(row["worker_alias"]),
                _csv_safe(row["state"]),
                _csv_safe(row["confirmed_at"] or ""),
                _csv_safe(row["acceptance_receipt_id"] or ""),
                _csv_safe(row["arrival_at"] or ""),
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="roster-{faena_id}.csv"'},
    )


@router.post("/assignments/offer-batch", status_code=201, operation_id="offer_assignments_batch")
def offer_batch(
    body: OfferBatchRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return optimizer_adapter.offer_batch_fifo(
        conn,
        clock,
        tenant_id=session.tenant_id,
        faena_id=body.faena_id,
        actor_id=session.actor_id,
        worker_ids=body.worker_ids,
        max_offers=body.max_offers,
        idempotency_key=body.idempotency_key,
    )


@router.post("/assignments/offer", status_code=201, operation_id="offer_assignment")
def offer(
    body: OfferRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    result = cupos.offer(
        conn,
        clock,
        tenant_id=session.tenant_id,
        faena_id=body.faena_id,
        worker_id=body.worker_id,
        actor_id=session.actor_id,
        idempotency_key=body.idempotency_key,
        transport_option_id=body.transport_option_id,
    )
    background_tasks.add_task(
        schedule_outbox_dispatch,
        request.app.state,
        clock,
        only_templates={"assignment.offered"},
        tenant_id=session.tenant_id,
    )
    return result


@router.get("/assignments/{assignment_id}", operation_id="get_assignment")
def get_assignment(
    assignment_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    assignment = cupos.get_assignment(conn, assignment_id)
    if assignment["tenant_id"] != session.tenant_id:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada")
    if session.role == "WORKER" and assignment["worker_id"] != session.actor_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "La asignación pertenece a otra persona")
    return assignment


@router.post("/assignments/{assignment_id}/accept", operation_id="accept_assignment")
def accept(
    assignment_id: str,
    body: AcceptRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return cupos.accept(
        conn,
        clock,
        assignment_id=assignment_id,
        worker_id=session.actor_id,
        tenant_id=session.tenant_id,
        terms_version=body.terms_version,
        expected_version=body.expected_version,
        opt_in_waitlist=body.opt_in_waitlist,
        transport_option_id=body.transport_option_id,
        explicit_acceptance=body.explicit_acceptance,
        idempotency_key=body.idempotency_key,
    )


@router.post("/assignments/{assignment_id}/decline", operation_id="decline_assignment")
def decline(
    assignment_id: str,
    body: DeclineRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return cupos.decline(
        conn,
        clock,
        assignment_id=assignment_id,
        worker_id=session.actor_id,
        tenant_id=session.tenant_id,
        reason=body.reason,
        expected_version=body.expected_version,
    )


@router.post("/assignments/{assignment_id}/cancel", operation_id="cancel_assignment")
def cancel(
    assignment_id: str,
    body: CancelRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return cupos.cancel(
        conn,
        clock,
        assignment_id=assignment_id,
        worker_id=session.actor_id,
        tenant_id=session.tenant_id,
        reason=body.reason,
        expected_version=body.expected_version,
    )


@router.post("/assignments/{assignment_id}/waitlist", operation_id="join_waitlist")
def join_waitlist(
    assignment_id: str,
    body: WaitlistOptInRequest | None = None,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Ingreso explícito voluntario del trabajador a lista de espera (EN_ESPERA, no viaja)."""
    assignment = cupos.get_assignment(conn, assignment_id)
    if assignment["tenant_id"] != session.tenant_id or assignment["worker_id"] != session.actor_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "La asignación no pertenece al trabajador")
    if assignment["state"] == "EN_ESPERA":
        return assignment
    if assignment["state"] != "OFERTA_ENVIADA":
        raise YuntaError(
            ErrorCode.INVALID_STATE,
            "Solo una oferta activa puede pasar a lista de espera",
            {"estado": assignment["state"]},
        )
    now = iso(clock.now())
    with write_tx(conn):
        current = load_assignment(conn, assignment_id)
        if current["state"] != assignment["state"] or current["version"] != assignment["version"]:
            raise YuntaError(ErrorCode.CONFLICT, "La oferta cambió antes de ingresar a la lista de espera")
        conn.execute(
            "UPDATE assignments SET state = 'EN_ESPERA', reason_code = 'USER_WAITLIST_OPTIN', "
            "version = version + 1, updated_at = ? WHERE id = ?",
            (now, assignment_id),
        )
        conn.execute(
            "INSERT INTO waitlist (id, tenant_id, worker_id, faena_id, first_yes_received_at, state, tie_break_id) "
            "VALUES (?, ?, ?, ?, ?, 'EN_ESPERA', ?) "
            "ON CONFLICT (worker_id, faena_id) DO UPDATE SET state = 'EN_ESPERA', "
            "first_yes_received_at = COALESCE(waitlist.first_yes_received_at, excluded.first_yes_received_at)",
            (new_id("WL-"), session.tenant_id, session.actor_id, assignment["faena_id"], now, new_id()),
        )
        emit(
            conn,
            clock,
            tenant_id=session.tenant_id,
            event_type=EventType.ASSIGNMENT_WAITLISTED,
            aggregate_id=assignment_id,
            aggregate_version=int(assignment["version"]) + 1,
            actor_type=ActorType.WORKER,
            actor_id=session.actor_id,
            data={"faena_id": assignment["faena_id"]},
            recipient_ref=session.actor_id,
            template_code="assignment.waitlisted",
        )
    return cupos.get_assignment(conn, assignment_id)


@router.post("/arrivals/sync", operation_id="sync_arrivals")
def sync_arrivals(
    body: ArrivalSyncRequest,
    request: Request,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER", "WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Sincroniza la cola offline por ítem: un conflicto no descarta los demás eventos."""
    actor_type = ActorType(session.role)
    results: list[dict] = []
    for event in body.events:
        try:
            assignment = load_assignment(conn, event.assignment_id)
            if assignment["tenant_id"] != session.tenant_id:
                raise YuntaError(ErrorCode.FORBIDDEN, "La asignación pertenece a otro tenant")
            if session.role == "WORKER" and assignment["worker_id"] != session.actor_id:
                raise YuntaError(ErrorCode.FORBIDDEN, "La asignación pertenece a otra persona")
            if request.app.state.settings.proof_challenge_required:
                raise YuntaError(ErrorCode.CONFLICT, "Captura pendiente de validar con un desafío Proof",
                                 {"proof_status": "PENDING_VALIDATION"})
            arrival = arrivals_svc.checkin(
                conn,
                clock,
                tenant_id=session.tenant_id,
                local_id=event.local_id,
                assignment_id=event.assignment_id,
                actor_id=session.actor_id,
                client_occurred_at=event.occurred_at_device,
                demo_run_id=event.demo_run_id,
                version=event.expected_assignment_version,
                actor_type=actor_type,
            )
            current = load_assignment(conn, event.assignment_id)
            results.append(
                {
                    "local_id": event.local_id,
                    "assignment_id": event.assignment_id,
                    "status": "SYNCED",
                    "server_recorded_at": arrival["server_recorded_at"],
                    "current_state": current["state"],
                    "current_version": current["version"],
                    "message": "Llegada registrada; no confirma ni reasigna cupos.",
                }
            )
        except YuntaError as exc:
            current = None
            try:
                candidate = load_assignment(conn, event.assignment_id)
                same_tenant = candidate["tenant_id"] == session.tenant_id
                same_worker = session.role != "WORKER" or candidate["worker_id"] == session.actor_id
                if same_tenant and same_worker:
                    current = candidate
            except YuntaError:
                current = None
            results.append(
                {
                    "local_id": event.local_id,
                    "assignment_id": event.assignment_id,
                    "status": "CONFLICT" if exc.http_status == 409 else "FAILED",
                    "server_recorded_at": None,
                    "current_state": current["state"] if current is not None else None,
                    "current_version": current["version"] if current is not None else None,
                    "message": exc.message,
                    **({"proof_status": exc.details["proof_status"]} if "proof_status" in exc.details else {}),
                }
            )
    meta = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()
    server_demo_run_id = str(meta["demo_run_id"]) if meta is not None else body.events[0].demo_run_id
    return {
        "as_of": iso(clock.now()),
        "demo_run_id": server_demo_run_id,
        "results": results,
    }


@router.get("/arrivals", operation_id="list_arrivals")
def list_arrivals(
    demo_run_id: str | None = Query(default=None),
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return {"arrivals": arrivals_svc.list_arrivals(conn, session.tenant_id, demo_run_id=demo_run_id)}


@router.get("/dashboard", operation_id="get_dashboard", response_model=OperationalDashboard)
def dashboard(
    request: Request,
    date: CalendarDate | None = None,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return {
        **dashboard_projection(conn, session.tenant_id, clock, date),
        "capabilities": runtime_status(request.app.state),
    }


@router.get("/capabilities", operation_id="get_capabilities")
async def capabilities(
    request: Request,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
):
    """Capacidades reales de esta instancia; distingue motores activos y proveedores externos."""
    registry = getattr(request.app.state, "ports", None)
    settings = request.app.state.settings
    croma_adapter = getattr(request.app.state, "croma_adapter", None) or confidence_adapter.CromaSourceAdapter(settings)
    croma_report = croma_adapter.capability_report(verify_provider=False)
    payload: dict = {
        "capabilities": registry.capabilities() if registry is not None else {},
        "future_functions": list(FUTURE_FUNCTIONS),
        "feature_flags": {
            "optimized_waves_enabled": settings.optimized_waves_enabled,
            "what_if_apply_enabled": settings.what_if_apply_enabled,
            "llm_enabled": bool(settings.llm_enabled and settings.llm_api_key),
            "background_jobs_enabled": settings.background_jobs_enabled,
            "croma_enabled": bool(settings.croma_enabled and settings.croma_api_key),
        },
        "engines": {
            "optimizer_f05": {
                "available": True,
                "mode": "governed_dispatch" if settings.optimized_waves_enabled else "read_only",
                "policy": "yoe-v1.0-demo",
            },
            "smart_recovery_f07": {"available": True, "mode": "fifo_compatible_unified"},
            "what_if_f08_f14": {
                "available": True,
                "mode": "governed_apply" if settings.what_if_apply_enabled else "read_only_simulation",
            },
            "confidence_f09_f10_f13_f03": {"available": True, "mode": "explicit_evidence"},
            "proof_challenges": {
                "available": proof_challenges.available(settings),
                "required": settings.proof_challenge_required,
            },
            "agents_f02_f03_f04_f08": {
                "available": request.app.state.llm_client.available(),
                "mode": "llm_assisted" if request.app.state.llm_client.available() else "unavailable",
            },
            "arrivals_f16": {"available": True, "mode": "offline_explicit_sync"},
            "roster_export_f12": {"available": True, "mode": "operational_csv"},
            "simulation_f15": {"available": True, "mode": "discrete_event_crn"},
            "croma_source": croma_report,
        },
    }
    voice_adapter = getattr(request.app.state, "voice_adapter", None)
    channel_adapter = getattr(request.app.state, "channel_adapter", None)
    translator = getattr(request.app.state, "translator", None)
    if voice_adapter is not None and channel_adapter is not None and translator is not None:
        cached_voice = getattr(request.app.state, "voice_capability_cached", None)
        voice_report = cached_voice or await voice_adapter.capability_report(verify_provider=False)
        payload["integrations"] = {
            "voice": voice_report.model_dump(mode="json"),
            "channel": channel_adapter.capability_report().model_dump(mode="json"),
            "translation": translator.capability_report().model_dump(mode="json"),
        }
    return payload


@router.post("/jobs/run-cycle", operation_id="run_jobs_cycle")
async def run_jobs_cycle(
    request: Request,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    clock: Clock = Depends(get_clock),
):
    return await run_maintenance_cycle_async(
        request.app.state,
        clock=clock,
        tenant_id=session.tenant_id,
    )
