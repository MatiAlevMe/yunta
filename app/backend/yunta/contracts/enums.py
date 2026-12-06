"""Enums canónicos del Core (INTEGRACION_BACKEND §4).

Los nombres coinciden con la especificación y con `app/web/src/contracts/types.ts`.
No agregar estados fuera de la lista: `RESERVADA` no existe en la política aprobada
(ADR 0003, D1–D4).
"""

from __future__ import annotations

from enum import StrEnum


class AssignmentState(StrEnum):
    OFERTA_ENVIADA = "OFERTA_ENVIADA"
    EN_ESPERA = "EN_ESPERA"
    CONFIRMADA = "CONFIRMADA"
    RECHAZADA = "RECHAZADA"
    EXPIRADA = "EXPIRADA"
    CANCELADA = "CANCELADA"
    BLOQUEADA = "BLOQUEADA"
    ASISTIO = "ASISTIO"
    NO_ASISTIO = "NO_ASISTIO"


# Estados que ocupan capacidad o conservan un cupo histórico de la jornada.
CAPACITY_STATES: frozenset[AssignmentState] = frozenset(
    {AssignmentState.CONFIRMADA, AssignmentState.ASISTIO, AssignmentState.NO_ASISTIO}
)


class OfferState(StrEnum):
    PREPARED = "PREPARED"
    SENT = "SENT"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"
    EXPIRED = "EXPIRED"
    SUPERSEDED = "SUPERSEDED"


class DeliveryState(StrEnum):
    PREPARED = "PREPARED"
    SUBMITTED = "SUBMITTED"
    SENT = "SENT"
    DELIVERED = "DELIVERED"
    READ = "READ"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


class FaenaStatus(StrEnum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"


class AvailabilityState(StrEnum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    UNKNOWN = "UNKNOWN"


class WaitlistState(StrEnum):
    EN_ESPERA = "EN_ESPERA"
    OFRECIDA = "OFRECIDA"
    CONFIRMADA = "CONFIRMADA"
    RETIRADA = "RETIRADA"
    EXPIRADA = "EXPIRADA"


class VacancyState(StrEnum):
    OPEN = "OPEN"
    OFFERED = "OFFERED"
    FILLED = "FILLED"
    UNFILLED = "UNFILLED"
    CLOSED = "CLOSED"


class PayUnit(StrEnum):
    JORNADA = "JORNADA"
    HORA = "HORA"
    TRATO = "TRATO"


class ActorType(StrEnum):
    WORKER = "WORKER"
    CONTRACTOR = "CONTRACTOR"
    SYSTEM = "SYSTEM"
    REVIEWER = "REVIEWER"


class Provenance(StrEnum):
    SYNTHETIC = "synthetic"
    LIVE = "live"
    CACHED = "cached"
    DECLARED = "declared"


class OutboxState(StrEnum):
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
