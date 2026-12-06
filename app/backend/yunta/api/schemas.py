"""Esquemas HTTP estrictos de H3. Sin campos de actor: el actor viene de la sesión."""

from __future__ import annotations

from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from yunta.contracts.enums import PayUnit


class StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class WorkerCreate(StrictRequest):
    alias: str = Field(min_length=1)
    language: str = Field(default="es-CL", min_length=2)
    skills: tuple[str, ...] = ()
    transport_preferences: tuple[str, ...] = ()
    opt_in: bool = False


class TransportOptionRequest(StrictRequest):
    mode: Literal["SELF", "BUS", "VAN"]
    pickup_zone: str = Field(min_length=1, max_length=200)
    departure_at: AwareDatetime
    seats: int = Field(ge=1)
    resource_id: str | None = Field(default=None, min_length=1, max_length=100)


class FaenaCreate(StrictRequest):
    title: str = Field(min_length=1)
    location_label: str = Field(min_length=1)
    start_at: AwareDatetime
    end_at: AwareDatetime
    timezone: str = Field(min_length=1)
    capacity: int = Field(ge=1)
    currency: str = Field(min_length=3, max_length=3)
    declared_pay_minor: int = Field(ge=0)
    pay_unit: PayUnit
    required_skills: tuple[str, ...] = ()
    transport_options: tuple[TransportOptionRequest, ...] = Field(default=(), max_length=50)


class FaenaUpdate(StrictRequest):
    expected_version: int = Field(ge=1)
    title: str | None = None
    location_label: str | None = None
    start_at: AwareDatetime | None = None
    end_at: AwareDatetime | None = None
    timezone: str | None = None
    capacity: int | None = Field(default=None, ge=0)
    declared_pay_minor: int | None = Field(default=None, ge=0)
    pay_unit: PayUnit | None = None
    required_skills: tuple[str, ...] | None = None
    transport_options: tuple[TransportOptionRequest, ...] | None = Field(default=None, max_length=50)


class PublishRequest(StrictRequest):
    expected_version: int = Field(ge=1)


class FaenaTerminalRequest(StrictRequest):
    expected_version: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=500)


class OfferRequest(StrictRequest):
    faena_id: str = Field(min_length=1)
    worker_id: str = Field(min_length=1)
    idempotency_key: str | None = None
    transport_option_id: str | None = None


class AcceptRequest(StrictRequest):
    terms_version: int = Field(ge=1)
    expected_version: int | None = Field(default=None, ge=1)
    explicit_acceptance: bool = True
    opt_in_waitlist: bool = False
    transport_option_id: str | None = None
    idempotency_key: str | None = None


class DeclineRequest(StrictRequest):
    expected_version: int | None = Field(default=None, ge=1)
    reason: str | None = None
    idempotency_key: str | None = None


class CancelRequest(StrictRequest):
    expected_version: int | None = Field(default=None, ge=1)
    actor_role: Literal["CONTRACTOR", "WORKER"] | None = None
    reason: str | None = None
    explicit_confirmation: str | None = None
    idempotency_key: str | None = None


class RecoverRequest(StrictRequest):
    expected_faena_version: int = Field(ge=1)
    idempotency_key: str | None = None


class ArrivalEventInput(StrictRequest):
    local_id: str = Field(min_length=1, max_length=128)
    assignment_id: str = Field(min_length=1, max_length=128)
    occurred_at_device: AwareDatetime
    device_timezone: str = Field(min_length=1, max_length=64)
    expected_assignment_version: int = Field(ge=1)
    demo_run_id: str = Field(min_length=1, max_length=128)


class ArrivalSyncRequest(StrictRequest):
    events: list[ArrivalEventInput] = Field(min_length=1, max_length=50)


class ProofSyncEventInput(StrictRequest):
    """Evento de cola offline F16 para check-in o check-out frente a Yunta Proof."""

    client_event_id: str = Field(min_length=8, max_length=128)
    assignment_id: str = Field(min_length=1, max_length=128)
    event_type: Literal["CHECKIN", "CHECKOUT"]
    occurred_at_device: AwareDatetime | None = None
    device_timezone: str | None = Field(default=None, max_length=64)
    expected_proof_version: int | None = Field(default=None, ge=1)
    code: str | None = Field(default=None, max_length=128)
    demo_run_id: str | None = Field(default=None, max_length=128)
    payload_version: int = Field(default=1, ge=1, le=1)


class ProofSyncRequest(StrictRequest):
    events: list[ProofSyncEventInput] = Field(min_length=1, max_length=50)


class ProofCodeIssueRequest(StrictRequest):
    worker_id: str = Field(min_length=1)
    ttl_hours: int = Field(default=24, ge=1, le=72)


class ProofResolveRequest(StrictRequest):
    reason: str = Field(min_length=3, max_length=400)
    new_checkin: AwareDatetime | None = None
    new_checkout: AwareDatetime | None = None


class EvaluateSessionResult(StrictRequest):
    direction: Literal["WORKER_TO_CONTRACTOR", "CONTRACTOR_TO_WORKER"] | None = None
    contextual_reference: str | None = Field(default=None, max_length=240)


class EvaluationAppealResolveRequest(StrictRequest):
    uphold: bool
    reason: str = Field(min_length=3, max_length=240)



class WorkerUpdate(StrictRequest):
    expected_profile_version: int = Field(ge=1)
    alias: str | None = Field(default=None, min_length=1)
    language: str | None = Field(default=None, min_length=2)
    skills_declared: tuple[str, ...] | None = None
    transport_preferences: tuple[str, ...] | None = None
    opt_in: bool | None = None


class WaitlistOptInRequest(StrictRequest):
    idempotency_key: str | None = None


class OptimizationProposeRequest(StrictRequest):
    timeout_seconds: float = Field(default=2.0, ge=0.0, le=10.0)


class OpportunityCostRequest(StrictRequest):
    option_id: str = Field(min_length=1)
    timeout_seconds: float = Field(default=2.0, ge=0.0, le=10.0)


class ScenarioCandidateInput(StrictRequest):
    id: str | None = None
    worker_id: str = Field(min_length=1)
    faena_id: str = Field(min_length=1)
    start_at: AwareDatetime | None = None
    end_at: AwareDatetime | None = None
    resources: list[tuple[str, int]] = Field(default_factory=list)
    preference: int | None = None
    travel_minutes: int | None = None
    continuity: bool = False
    terms_allowed: bool = True


class ScenarioInterventionInput(StrictRequest):
    id: str | None = None
    kind: str = "ADD_PICKUP"
    candidates: list[ScenarioCandidateInput] = Field(default_factory=list)
    extra_capacity: list[tuple[str, int]] = Field(default_factory=list)
    cost_minor: int | None = Field(default=None, ge=0)
    assumptions: list[str] = Field(default_factory=list)


class ScenarioCreateRequest(StrictRequest):
    scenario_id: str | None = None
    interventions: list[ScenarioInterventionInput] = Field(default_factory=list)
    expected_snapshot_hash: str | None = None
    timeout_seconds: float = Field(default=2.0, ge=0.0, le=10.0)


class ScenarioEconomicsRequest(StrictRequest):
    currency: str = Field(default="CLP", min_length=3, max_length=3)
    contribution_per_journey_minor: int
    incremental_action_cost_minor: int = Field(ge=0)
    realization_rate_bps: int = Field(ge=0, le=10000)
    assumptions_source: str = Field(default="SYNTHETIC")
    note: str = Field(min_length=1)
    existing_cost_minor: int = Field(default=0, ge=0)
    additional_journeys_override: int | None = None


class EvidenceCreateRequest(StrictRequest):
    subject_type: str
    subject_id: str = Field(min_length=1)
    kind: str
    status: str = "PENDIENTE"
    purpose: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    source_provider: str = Field(min_length=1)
    source_title: str = Field(min_length=1)
    source_reference: str = Field(min_length=1)
    source_provenance: str = "DECLARED"
    scope: str = Field(default="", max_length=240)
    source_scope: str = ""
    source_data_as_of: AwareDatetime | None = None
    source_version: str = ""
    source_expires_at: AwareDatetime | None = None
    valid_from: AwareDatetime | None = None
    valid_until: AwareDatetime | None = None
    limitations: list[str] = Field(default_factory=list)
    responsible_ref: str | None = None


class EvidenceReviewRequest(StrictRequest):
    summary: str | None = Field(default=None, min_length=1)
    valid_from: AwareDatetime | None = None
    valid_until: AwareDatetime | None = None
    limitations: list[str] = Field(default_factory=list)


class EvidenceRevokeRequest(StrictRequest):
    reason: str = Field(min_length=3, max_length=400)


class EvidenceCorrectRequest(StrictRequest):
    new_summary: str = Field(min_length=1)
    reason: str = Field(min_length=1)


class EvidenceAppealRequest(StrictRequest):
    reason: str = Field(min_length=1)


class ProofEventRequest(StrictRequest):
    kind: str
    occurred_at: AwareDatetime | None = None
    summary_version: int | None = Field(default=None, ge=1)
    client_event_id: str | None = None
    reason: str | None = None
    code: str | None = Field(default=None, max_length=128)


class EvaluationAnswerItem(StrictRequest):
    question: str = Field(min_length=1)
    answer: str = Field(min_length=1)


class EvaluationCreateRequest(StrictRequest):
    assignment_id: str = Field(min_length=1)
    direction: str
    answers: list[EvaluationAnswerItem] = Field(min_length=1)
    source_proposal_id: str | None = Field(default=None, max_length=64)
    agent_trace_id: str | None = Field(default=None, max_length=64)


class EvaluationRectifyRequest(StrictRequest):
    answers: list[EvaluationAnswerItem] = Field(min_length=1)
    reason: str = Field(min_length=3, max_length=240)


class EvaluationReasonRequest(StrictRequest):
    reason: str = Field(min_length=3, max_length=240)


class OfferBatchRequest(StrictRequest):
    faena_id: str = Field(min_length=1)
    worker_ids: list[str] | None = None
    max_offers: int | None = Field(default=None, ge=1, le=50)
    idempotency_key: str | None = None


class OptimizationDispatchRequest(StrictRequest):
    expected_snapshot_hash: str = Field(min_length=1)
    approve: bool = False
    option_ids: list[str] | None = None
    fallback_to_fifo: bool = False
    idempotency_key: str | None = None
    timeout_seconds: float = Field(default=2.0, ge=0.0, le=10.0)


class ScenarioCompareRequest(StrictRequest):
    alternatives: list[ScenarioInterventionInput] = Field(min_length=1)
    timeout_seconds: float = Field(default=2.0, ge=0.0, le=10.0)


class ScenarioApplyRequest(StrictRequest):
    approve: bool = False
    expected_version: int = Field(ge=1)
    expected_snapshot_hash: str = Field(min_length=1)
    idempotency_key: str = Field(min_length=1)
    dispatch_offers: bool = False
    fallback_to_fifo: bool = True


class NormativeQueryRequest(StrictRequest):
    query: str = Field(min_length=1, max_length=240)
    jurisdiction: str = Field(default="cl", min_length=2, max_length=8)
    per_page: int = Field(default=5, ge=1, le=10)
    source: str = Field(
        default="leychile_articles",
        pattern="^(leychile_articles|leychile_norms|dt_pronouncements|suseso_dictamenes|pjud_labor)$",
    )
    norm_id: str | None = Field(default=None, max_length=64)


class ProofCorrectRequest(StrictRequest):
    reason: str = Field(min_length=1, max_length=400)


class SimulationRunRequest(StrictRequest):
    replicates: int = Field(default=30, ge=3, le=120)
    seed: int = Field(default=20261206, ge=1)
    scenarios: list[str] | None = None
