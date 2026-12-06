"""Contratos inmutables del motor de confianza.

Los contratos transportan referencias y hechos, nunca documentos crudos ni PII.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import re
from typing import Literal


Provenance = Literal["SYNTHETIC", "LIVE", "CACHED", "DECLARED"]
SubjectType = Literal["WORKER", "CONTRACTOR", "FAENA"]
# Cada tipo responde a una pregunta distinta; el motor nunca los mezcla en un "sello" global.
EvidenceKind = Literal[
    "IDENTITY",              # quién es la persona (revisión manual; acreditación externa pendiente)
    "WORK_AUTHORIZATION",    # habilitaciones laborales (visa, permiso, certificado habilitante)
    "DOCUMENT_REVIEW",       # evidencia documental revisada por humano
    "COMPETENCY",            # competencia declarada o respaldada
    "OPERATIONAL_HISTORY",   # historial operacional derivado de Proof
    "BILATERAL_EVALUATION",  # evaluaciones bilaterales agregadas
    "NORMATIVE_REFERENCE",   # referencia normativa (no equivale a identidad ni habilitación)
    "AUTHORIZED_REGISTRY",   # registro autorizado con cita verificable
]
EvidenceStatus = Literal["PENDIENTE", "EVIDENCIA_REVISADA", "REQUIERE_ACLARACION", "NO_VERIFICABLE", "REVOKED"]

ProofStatus = Literal[
    "PENDING_CHECKIN", "CHECKIN_PENDING_SYNC", "ARRIVED", "AWAITING_ACK",
    "VERIFIED_BILATERAL", "DISPUTED", "CLOSED_UNVERIFIED",
]
EvaluationDirection = Literal["WORKER_TO_CONTRACTOR", "CONTRACTOR_TO_WORKER"]
EvaluationStatus = Literal["SUBMITTED", "UNDER_REVIEW", "CORRECTED", "WITHDRAWN"]

ID_PATTERN = re.compile(r"^[A-Z][A-Z0-9_-]{1,63}$")
UTC = timezone.utc


def utc(value: datetime, name: str = "timestamp") -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError(f"{name} must include an explicit UTC offset")
    return value.astimezone(UTC)


def technical_id(value: str, name: str) -> str:
    if not isinstance(value, str) or not ID_PATTERN.fullmatch(value):
        raise ValueError(f"{name} must be a technical uppercase identifier")
    return value


def nonempty(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be nonempty")
    return value.strip()


@dataclass(frozen=True)
class SourceRef:
    id: str
    provider: str
    title: str
    reference: str
    provenance: Provenance
    retrieved_at: datetime
    data_as_of: datetime | None = None
    expires_at: datetime | None = None
    scope: str = ""
    version: str = ""
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        technical_id(self.id, "source id")
        nonempty(self.provider, "provider")
        nonempty(self.title, "source title")
        nonempty(self.reference, "source reference")
        if self.provenance not in {"SYNTHETIC", "LIVE", "CACHED", "DECLARED"}:
            raise ValueError("invalid provenance")
        object.__setattr__(self, "retrieved_at", utc(self.retrieved_at, "retrieved_at"))
        if self.data_as_of is not None:
            object.__setattr__(self, "data_as_of", utc(self.data_as_of, "data_as_of"))
        if self.expires_at is not None:
            object.__setattr__(self, "expires_at", utc(self.expires_at, "expires_at"))
            if self.expires_at <= self.retrieved_at:
                raise ValueError("expires_at must be after retrieved_at")
        if not isinstance(self.limitations, tuple):
            raise ValueError("limitations must be a tuple")


@dataclass(frozen=True)
class EvidenceRecord:
    id: str
    tenant_id: str
    subject_type: SubjectType
    subject_id: str
    kind: EvidenceKind
    status: EvidenceStatus
    source: SourceRef
    purpose: str
    summary: str
    reviewed_at: datetime | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    reviewer_ref: str | None = None
    limitations: tuple[str, ...] = ()
    version: int = 1
    supersedes_id: str | None = None
    responsible_ref: str | None = None

    def __post_init__(self) -> None:
        technical_id(self.id, "evidence id")
        technical_id(self.tenant_id, "tenant id")
        technical_id(self.subject_id, "subject id")
        if self.subject_type not in {"WORKER", "CONTRACTOR", "FAENA"}:
            raise ValueError("invalid subject type")
        if self.kind not in {
            "IDENTITY", "WORK_AUTHORIZATION", "DOCUMENT_REVIEW", "COMPETENCY",
            "OPERATIONAL_HISTORY", "BILATERAL_EVALUATION", "NORMATIVE_REFERENCE", "AUTHORIZED_REGISTRY",
        }:
            raise ValueError("invalid evidence kind")
        if self.status not in {"PENDIENTE", "EVIDENCIA_REVISADA", "REQUIERE_ACLARACION", "NO_VERIFICABLE", "REVOKED"}:
            raise ValueError("invalid evidence status")
        nonempty(self.purpose, "purpose")
        nonempty(self.summary, "summary")
        if type(self.version) is not int or self.version < 1:
            raise ValueError("version must be a positive integer")
        for field in ("reviewed_at", "valid_from", "valid_until"):
            value = getattr(self, field)
            if value is not None:
                object.__setattr__(self, field, utc(value, field))
        if self.valid_until is not None and self.valid_from is not None and self.valid_until <= self.valid_from:
            raise ValueError("valid_until must be after valid_from")


@dataclass(frozen=True)
class ProofEvent:
    id: str
    tenant_id: str
    assignment_id: str
    actor: Literal["WORKER", "CONTRACTOR"]
    kind: Literal["CHECKIN", "CHECKOUT", "WORKER_ACK", "CONTRACTOR_ACK", "DISPUTE"]
    occurred_at: datetime
    recorded_at: datetime
    summary_version: int | None = None
    client_event_id: str | None = None
    reason: str | None = None
    provenance: Provenance = "SYNTHETIC"

    def __post_init__(self) -> None:
        for value, name in ((self.id, "event id"), (self.tenant_id, "tenant id"), (self.assignment_id, "assignment id")):
            technical_id(value, name)
        if self.actor not in {"WORKER", "CONTRACTOR"}:
            raise ValueError("invalid proof actor")
        if self.kind not in {"CHECKIN", "CHECKOUT", "WORKER_ACK", "CONTRACTOR_ACK", "DISPUTE"}:
            raise ValueError("invalid proof event")
        object.__setattr__(self, "occurred_at", utc(self.occurred_at, "occurred_at"))
        object.__setattr__(self, "recorded_at", utc(self.recorded_at, "recorded_at"))
        if self.summary_version is not None and (type(self.summary_version) is not int or self.summary_version < 1):
            raise ValueError("summary_version must be positive")


@dataclass(frozen=True)
class ProofSummary:
    assignment_id: str
    tenant_id: str
    status: ProofStatus
    version: int
    summary_version: int
    checkin_at: datetime | None = None
    checkout_at: datetime | None = None
    worker_ack: bool = False
    contractor_ack: bool = False
    dispute_reason: str | None = None
    provenance: Provenance = "SYNTHETIC"
    worker_id: str | None = None
    contractor_id: str | None = None
    faena_id: str | None = None

    def __post_init__(self) -> None:
        technical_id(self.assignment_id, "assignment id")
        technical_id(self.tenant_id, "tenant id")
        for value, name in ((self.worker_id, "worker id"), (self.contractor_id, "contractor id"), (self.faena_id, "faena id")):
            if value is not None:
                technical_id(value, name)
        if self.status not in {"PENDING_CHECKIN", "CHECKIN_PENDING_SYNC", "ARRIVED", "AWAITING_ACK", "VERIFIED_BILATERAL", "DISPUTED", "CLOSED_UNVERIFIED"}:
            raise ValueError("invalid proof status")
        if type(self.version) is not int or self.version < 1 or type(self.summary_version) is not int or self.summary_version < 1:
            raise ValueError("proof versions must be positive")
        if self.checkin_at is not None:
            object.__setattr__(self, "checkin_at", utc(self.checkin_at, "checkin_at"))
        if self.checkout_at is not None:
            object.__setattr__(self, "checkout_at", utc(self.checkout_at, "checkout_at"))
        if self.checkout_at is not None and self.checkin_at is not None and self.checkout_at < self.checkin_at:
            raise ValueError("checkout cannot precede checkin")


@dataclass(frozen=True)
class Evaluation:
    id: str
    tenant_id: str
    assignment_id: str
    direction: EvaluationDirection
    answers: tuple[tuple[str, str], ...]
    submitted_at: datetime
    status: EvaluationStatus = "SUBMITTED"
    version: int = 1
    provenance: Provenance = "SYNTHETIC"
    disputed: bool = False
    subject_id: str | None = None

    def __post_init__(self) -> None:
        for value, name in ((self.id, "evaluation id"), (self.tenant_id, "tenant id"), (self.assignment_id, "assignment id")):
            technical_id(value, name)
        if self.subject_id is not None:
            technical_id(self.subject_id, "evaluation subject id")
        if self.direction not in {"WORKER_TO_CONTRACTOR", "CONTRACTOR_TO_WORKER"}:
            raise ValueError("invalid evaluation direction")
        if self.status not in {"SUBMITTED", "UNDER_REVIEW", "CORRECTED", "WITHDRAWN"}:
            raise ValueError("invalid evaluation status")
        if not self.answers or len({key for key, _ in self.answers}) != len(self.answers):
            raise ValueError("answers must contain unique questions")
        allowed = {"SI", "NO", "NO_APLICA", "NO_SE", "PREFIERO_NO_RESPONDER"}
        if any(not key or value not in allowed for key, value in self.answers):
            raise ValueError("invalid evaluation answer")
        object.__setattr__(self, "submitted_at", utc(self.submitted_at, "submitted_at"))
        if type(self.version) is not int or self.version < 1:
            raise ValueError("evaluation version must be positive")


@dataclass(frozen=True)
class TrustClaim:
    code: str
    label: str
    status: Literal["SUPPORTED", "UNKNOWN", "EXPIRED", "DISPUTED", "INSUFFICIENT_SAMPLE"]
    evidence_ids: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    as_of: datetime | None = None
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        nonempty(self.code, "claim code")
        nonempty(self.label, "claim label")
        if self.status not in {"SUPPORTED", "UNKNOWN", "EXPIRED", "DISPUTED", "INSUFFICIENT_SAMPLE"}:
            raise ValueError("invalid claim status")
        if self.as_of is not None:
            object.__setattr__(self, "as_of", utc(self.as_of, "as_of"))


@dataclass(frozen=True)
class TrustCard:
    tenant_id: str
    subject_type: SubjectType
    subject_id: str
    as_of: datetime
    claims: tuple[TrustClaim, ...]
    version: int = 1

    def __post_init__(self) -> None:
        technical_id(self.tenant_id, "tenant id")
        technical_id(self.subject_id, "subject id")
        object.__setattr__(self, "as_of", utc(self.as_of, "as_of"))
        if type(self.version) is not int or self.version < 1:
            raise ValueError("card version must be positive")
