"""Rutas HTTP del Pasaporte Laboral Digital (trabajador, contratista autorizado y enlace compartido).

Reglas del contrato:
- el actor siempre sale de la sesión; ningún payload nombra al autor ni al dueño del Pasaporte;
- toda edición avanza **una** versión (``profile_version``), deja una revisión inmutable y acepta
  ``expected_profile_version`` para rechazar escrituras sobre una versión vieja (409 ``VERSION_CONFLICT``);
- el enlace compartido es de solo lectura, con alcance restringido y token opaco con expiración y revocación.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from yunta.api.deps import get_clock, get_db, require_role
from yunta.api.schemas import StrictRequest
from yunta.contracts.clock import Clock
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.services import passport as passport_svc

router = APIRouter(prefix="/api", tags=["passport"])

ShareSection = Literal[
    "basic_info", "competencies", "experience", "availability", "preferences", "labor_history", "attendance", "trust"
]


class PassportProfileUpdateRequest(StrictRequest):
    """PATCH parcial: solo se aplican los campos enviados; un ``null`` explícito limpia los campos anulables."""

    expected_profile_version: int = Field(ge=1)
    alias: str | None = Field(default=None, min_length=2, max_length=80)
    language: Literal["es", "es-CL", "ht"] | None = None
    zone_label: str | None = Field(default=None, max_length=120)
    opt_in: bool | None = None
    whatsapp_interview_opt_in: bool | None = None
    transport_preferences: list[str] | None = None
    preferred_zones: list[str] | None = None
    max_travel_minutes: int | None = Field(default=None, ge=5, le=240)
    preferred_shift_types: list[str] | None = None
    preferred_schedule: dict[str, Any] | None = None
    min_pay_minor: int | None = Field(default=None, ge=0)
    min_pay_unit: Literal["JORNADA", "HORA", "TRATO"] | None = None
    continuity_opt_in: bool | None = None
    preferred_pickup_zones: list[str] | None = None


class CompetencyUpsertRequest(StrictRequest):
    activity_code: str = Field(min_length=1, max_length=48)
    crop_code: str | None = Field(default=None, max_length=48)
    seasons_declared: int | None = Field(default=None, ge=0, le=80)
    years_declared: float | None = Field(default=None, ge=0, le=80)
    tasks_description: str = Field(default="", max_length=300)
    expected_profile_version: int | None = Field(default=None, ge=1)


class VersionGuardRequest(StrictRequest):
    expected_profile_version: int | None = Field(default=None, ge=1)


class EvidenceLinkRequest(StrictRequest):
    evidence_id: str = Field(min_length=1, max_length=64)
    expected_profile_version: int | None = Field(default=None, ge=1)


class CompetencyReviewRequest(StrictRequest):
    decision: Literal["DECLARED", "DOCUMENT_BACKED", "DISPUTED", "PENDING_REVIEW"]
    reason: str = Field(min_length=3, max_length=300)


class AvailabilityRuleCreateRequest(StrictRequest):
    rule_kind: Literal["WEEKLY", "EXACT", "EXCEPTION_UNAVAILABLE", "PREFERENCE"]
    weekday: int | None = Field(default=None, ge=0, le=6)
    start_time: str | None = None
    end_time: str | None = None
    start_at: str | None = None
    end_at: str | None = None
    is_hard_constraint: bool = True
    reason: str = Field(default="", max_length=200)
    expected_profile_version: int | None = Field(default=None, ge=1)


class PassportShareCreateRequest(StrictRequest):
    sections: list[ShareSection] = Field(
        default_factory=lambda: ["basic_info", "competencies", "labor_history", "trust"], min_length=1, max_length=8
    )
    ttl_hours: int = Field(default=72, ge=1, le=720)


# -- DTO de respuesta (contrato OpenAPI para la UI; ``extra=allow`` permite crecer sin romper clientes) ------


class PassportDTO(BaseModel):
    model_config = ConfigDict(extra="allow")

    disclaimer: str
    basic_info: dict[str, Any]
    competencies: list[dict[str, Any]]
    experience: list[dict[str, Any]]
    availability: dict[str, Any]
    preferences: dict[str, Any]
    labor_history: dict[str, Any]
    attendance: dict[str, Any]
    trust: dict[str, Any]


class SharedPassportDTO(BaseModel):
    model_config = ConfigDict(extra="allow")

    disclaimer: str
    shared_scope: list[str]
    expires_at: str
    read_only: Literal[True]


def _min_sample(request: Request) -> int:
    return int(getattr(request.app.state.settings, "evaluation_min_sample", 5))


def _actor_type(session: Any) -> ActorType:
    return ActorType.SYSTEM if session.role == "SYSTEM" else ActorType.WORKER


def _target_worker(session: Any, worker_id: str | None = None) -> str:
    """Un trabajador edita solo su Pasaporte. SYSTEM debe nombrar al trabajador (operación de soporte)."""
    if session.role == "WORKER":
        if worker_id and worker_id != session.actor_id:
            raise YuntaError(ErrorCode.FORBIDDEN, "Un trabajador solo puede operar sobre su propio Pasaporte.")
        return str(session.actor_id)
    if not worker_id:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica `worker_id`")
    return worker_id


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    response.headers["Referrer-Policy"] = "no-referrer"


# -- Lectura propia -------------------------------------------------------------------------------------


@router.get("/passport/me", operation_id="get_my_labor_passport", response_model=PassportDTO)
def get_my_passport(
    request: Request,
    worker_id: str | None = None,
    session=Depends(require_role("WORKER", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Pasaporte completo. Un trabajador ve el suyo; SYSTEM/REVIEWER indican ``worker_id`` (mismo tenant).

    Un contratista **no** usa esta ruta: consulta con ``/api/contractors/workers/{id}/passport`` (autorizada).
    """
    if session.role == "WORKER":
        target = _target_worker(session, worker_id)
    else:
        if not worker_id:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica `worker_id` para consultar este pasaporte")
        target = worker_id
    return passport_svc.get_worker_passport(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=target,
        include_confidential=session.role in {"WORKER", "SYSTEM"},
        evaluation_min_sample=_min_sample(request),
    )


@router.get("/passport/me/revisions", operation_id="list_my_passport_revisions")
def list_my_passport_revisions(
    worker_id: str | None = None,
    limit: int = 50,
    session=Depends(require_role("WORKER", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    """Historial inmutable de cambios (quién, cuándo, de dónde vino y qué trazas LLM intervinieron)."""
    target = _target_worker(session, worker_id)
    return {
        "worker_id": target,
        "revisions": passport_svc.list_revisions(conn, tenant_id=session.tenant_id, worker_id=target, limit=limit),
    }


@router.get("/passport/me/opportunities", operation_id="list_my_passport_opportunities")
def list_my_passport_opportunities(
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Faenas compatibles con mi Pasaporte y las excluidas con motivo explícito. No reserva cupo."""
    return passport_svc.list_compatible_opportunities(
        conn, clock, tenant_id=session.tenant_id, worker_id=session.actor_id
    )


# -- Edición --------------------------------------------------------------------------------------------


@router.patch("/passport/me/profile", operation_id="update_my_passport_profile", response_model=PassportDTO)
def update_my_passport_profile(
    body: PassportProfileUpdateRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    sent = body.model_fields_set - {"expected_profile_version"}
    changes = {name: getattr(body, name) for name in sent}
    return passport_svc.update_passport_profile(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        expected_profile_version=body.expected_profile_version,
        changes=changes,
        actor_type=ActorType.WORKER,
        actor_id=session.actor_id,
    )


@router.post(
    "/passport/me/competencies", status_code=201, operation_id="add_my_passport_competency", response_model=PassportDTO
)
def add_my_passport_competency(
    body: CompetencyUpsertRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.upsert_worker_competency(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        activity_code=body.activity_code,
        crop_code=body.crop_code,
        seasons_declared=body.seasons_declared,
        years_declared=body.years_declared,
        tasks_description=body.tasks_description,
        expected_profile_version=body.expected_profile_version,
        actor_type=ActorType.WORKER,
        actor_id=session.actor_id,
    )


@router.patch(
    "/passport/me/competencies/{competency_id}",
    operation_id="update_my_passport_competency",
    response_model=PassportDTO,
)
def update_my_passport_competency(
    competency_id: str,
    body: CompetencyUpsertRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.upsert_worker_competency(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        competency_id=competency_id,
        activity_code=body.activity_code,
        crop_code=body.crop_code,
        seasons_declared=body.seasons_declared,
        years_declared=body.years_declared,
        tasks_description=body.tasks_description,
        expected_profile_version=body.expected_profile_version,
        actor_type=ActorType.WORKER,
        actor_id=session.actor_id,
    )


@router.delete(
    "/passport/me/competencies/{competency_id}", operation_id="delete_my_passport_competency",
    response_model=PassportDTO,
)
def delete_my_passport_competency(
    competency_id: str,
    expected_profile_version: int | None = None,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.delete_worker_competency(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        competency_id=competency_id,
        expected_profile_version=expected_profile_version,
    )


@router.post(
    "/passport/me/competencies/{competency_id}/evidence",
    status_code=201,
    operation_id="link_my_competency_evidence",
    response_model=PassportDTO,
)
def link_my_competency_evidence(
    competency_id: str,
    body: EvidenceLinkRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Vincula evidencia propia (ya subida) a una competencia. El respaldo documental lo decide una revisión."""
    return passport_svc.link_competency_evidence(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        competency_id=competency_id,
        evidence_id=body.evidence_id,
        expected_profile_version=body.expected_profile_version,
    )


@router.delete(
    "/passport/me/competencies/{competency_id}/evidence/{evidence_id}",
    operation_id="unlink_my_competency_evidence",
    response_model=PassportDTO,
)
def unlink_my_competency_evidence(
    competency_id: str,
    evidence_id: str,
    expected_profile_version: int | None = None,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.link_competency_evidence(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        competency_id=competency_id,
        evidence_id=evidence_id,
        unlink=True,
        expected_profile_version=expected_profile_version,
    )


@router.post(
    "/passport/workers/{worker_id}/competencies/{competency_id}/review",
    operation_id="review_worker_competency",
    response_model=PassportDTO,
)
def review_worker_competency(
    worker_id: str,
    competency_id: str,
    body: CompetencyReviewRequest,
    session=Depends(require_role("REVIEWER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Corrección autorizada por una persona revisora: ni un LLM ni el propio trabajador pueden respaldar."""
    return passport_svc.review_worker_competency(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=worker_id,
        competency_id=competency_id,
        decision=body.decision,
        reason=body.reason,
        reviewer_id=session.actor_id,
        reviewer_type=ActorType.SYSTEM if session.role == "SYSTEM" else ActorType.REVIEWER,
    )


@router.post(
    "/passport/me/availability", status_code=201, operation_id="add_my_passport_availability",
    response_model=PassportDTO,
)
def add_my_passport_availability(
    body: AvailabilityRuleCreateRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.add_availability_rule(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        rule_kind=body.rule_kind,
        weekday=body.weekday,
        start_time=body.start_time,
        end_time=body.end_time,
        start_at=body.start_at,
        end_at=body.end_at,
        is_hard_constraint=body.is_hard_constraint,
        reason=body.reason,
        expected_profile_version=body.expected_profile_version,
    )


@router.delete(
    "/passport/me/availability/{rule_id}", operation_id="delete_my_passport_availability",
    response_model=PassportDTO,
)
def delete_my_passport_availability(
    rule_id: str,
    expected_profile_version: int | None = None,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.delete_availability_rule(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        rule_id=rule_id,
        expected_profile_version=expected_profile_version,
    )


# -- Enlaces compartidos --------------------------------------------------------------------------------


@router.get("/passport/me/shares", operation_id="list_my_passport_shares")
def list_my_passport_shares(
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return {
        "shares": passport_svc.list_passport_shares(
            conn, clock, tenant_id=session.tenant_id, worker_id=session.actor_id
        )
    }


@router.post("/passport/me/shares", status_code=201, operation_id="create_my_passport_share")
def create_my_passport_share(
    body: PassportShareCreateRequest,
    response: Response,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    _no_store(response)
    return passport_svc.create_passport_share(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        sections=list(body.sections),
        ttl_hours=body.ttl_hours,
    )


@router.delete("/passport/me/shares/{share_id}", operation_id="revoke_my_passport_share")
def revoke_my_passport_share(
    share_id: str,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.revoke_passport_share(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        share_id=share_id,
    )


@router.get("/passport/shared/{token}", operation_id="view_shared_passport", response_model=SharedPassportDTO)
def view_shared_passport(
    request: Request,
    token: str,
    response: Response,
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Vista navegable de solo lectura: **sin sesión**; la autoridad es el token opaco (192 bits).

    Expirado → 403 ``SHARE_EXPIRED``; desconocido o revocado → 404 idéntico (sin oráculo). Solo expone las
    secciones del alcance del enlace, sin compromisos con otras faenas, contactos ni evaluaciones.
    """
    _no_store(response)
    return passport_svc.get_shared_passport_by_token(conn, clock, token, evaluation_min_sample=_min_sample(request))


# -- Consulta autorizada del contratista -----------------------------------------------------------------


@router.get(
    "/contractors/workers/{worker_id}/passport",
    operation_id="get_contractor_worker_passport",
    response_model=PassportDTO,
)
def get_contractor_worker_passport(
    request: Request,
    worker_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Vista acotada: solo trabajadores que dieron contacto (opt-in) o con historial con este contratista."""
    return passport_svc.get_contractor_authorized_worker_passport(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=worker_id,
        evaluation_min_sample=_min_sample(request),
        contractor_id=session.actor_id if session.role == "CONTRACTOR" else None,
        enforce_authorization=session.role == "CONTRACTOR",
    )
