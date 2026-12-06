"""Envelope de eventos operacionales (INTEGRACION_BACKEND §5).

El evento se inserta en la misma transacción que el estado. Los consumidores son
idempotentes por ``event_id``. ``provenance`` separa sintético de real.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

from yunta.contracts.clock import to_utc
from yunta.contracts.enums import ActorType, Provenance


class EventType(StrEnum):
    WORKER_CREATED = "worker.created"
    WORKER_UPDATED = "worker.updated"
    FAENA_PUBLISHED = "faena.published"
    FAENA_CHANGED = "faena.changed"
    ASSIGNMENT_OFFERED = "assignment.offered"
    ASSIGNMENT_WAITLISTED = "assignment.waitlisted"
    ASSIGNMENT_CONFIRMED = "assignment.confirmed"
    ASSIGNMENT_DECLINED = "assignment.declined"
    ASSIGNMENT_CANCELLED = "assignment.cancelled"
    ASSIGNMENT_EXPIRED = "assignment.expired"
    ASSIGNMENT_BLOCKED = "assignment.blocked"
    VACANCY_OPENED = "vacancy.opened"
    RECOVERY_OFFERED = "recovery.offered"
    RECOVERY_COMPLETED = "recovery.completed"
    RECOVERY_EXHAUSTED = "recovery.exhausted"
    PROOF_CHECKIN = "proof.checkin"
    PROOF_VERIFIED_BILATERAL = "proof.verified_bilateral"
    PROOF_DISPUTED = "proof.disputed"
    PROOF_CORRECTED = "proof.corrected"
    PROOF_DISPUTE_RESOLVED = "proof.dispute_resolved"
    EVIDENCE_REQUESTED = "evidence.requested"
    EVIDENCE_REVIEWED = "evidence.reviewed"
    EVIDENCE_REVOKED = "evidence.revoked"
    EVIDENCE_EXPIRY_ALERT = "evidence.expiry_alert"
    EVALUATION_SUBMITTED = "evaluation.submitted"
    EVALUATION_RECTIFIED = "evaluation.rectified"
    EVALUATION_WITHDRAWN = "evaluation.withdrawn"
    EVALUATION_APPEALED = "evaluation.appealed"
    PASSPORT_SHARED = "passport.shared"
    OPTIMIZER_PROPOSED = "optimizer.proposed"
    EXPORT_GENERATED = "export.generated"


@dataclass(frozen=True)
class EventEnvelope:
    event_id: str
    type: EventType
    tenant_id: str
    aggregate_id: str
    aggregate_version: int
    occurred_at: datetime
    recorded_at: datetime
    actor_type: ActorType
    actor_id: str
    provenance: Provenance
    correlation_id: str
    causation_id: str | None = None
    demo_run_id: str | None = None
    schema_version: int = 1
    data: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "occurred_at", to_utc(self.occurred_at))
        object.__setattr__(self, "recorded_at", to_utc(self.recorded_at))
        if self.aggregate_version < 1:
            raise ValueError("aggregate_version debe ser >= 1")
        if self.schema_version < 1:
            raise ValueError("schema_version debe ser >= 1")

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "type": self.type.value,
            "schema_version": self.schema_version,
            "tenant_id": self.tenant_id,
            "aggregate_id": self.aggregate_id,
            "aggregate_version": self.aggregate_version,
            "occurred_at": self.occurred_at.isoformat(),
            "recorded_at": self.recorded_at.isoformat(),
            "actor": {"type": self.actor_type.value, "id": self.actor_id},
            "correlation_id": self.correlation_id,
            "causation_id": self.causation_id,
            "provenance": self.provenance.value,
            "demo_run_id": self.demo_run_id,
            "data": self.data,
        }
