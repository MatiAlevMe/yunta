export type AssignmentState =
  | 'OFERTA_ENVIADA'
  | 'EN_ESPERA'
  | 'CONFIRMADA'
  | 'RECHAZADA'
  | 'EXPIRADA'
  | 'CANCELADA'
  | 'BLOQUEADA'
  | 'ASISTIO'
  | 'NO_ASISTIO';

export type OfferState =
  | 'PREPARED'
  | 'SENT'
  | 'ACCEPTED'
  | 'DECLINED'
  | 'EXPIRED'
  | 'SUPERSEDED';

export type DeliveryState =
  | 'PREPARED'
  | 'SUBMITTED'
  | 'SENT'
  | 'DELIVERED'
  | 'READ'
  | 'FAILED'
  | 'UNKNOWN';

export type Provenance = 'synthetic' | 'live' | 'cached' | 'declared';

export type CapabilityStatus =
  | 'DISABLED'
  | 'NOT_IMPLEMENTED'
  | 'MOCK'
  | 'LIVE_UNVERIFIED'
  | 'LIVE_TESTED'
  | 'DEGRADED';

export type ChannelMode = 'simulated' | 'whatsapp';

export type ActorRole = 'CONTRACTOR' | 'WORKER' | 'SYSTEM' | 'REVIEWER';

export type PayUnit = 'JOURNEY' | 'HOUR' | 'UNIT';

export type CountryPackId = 'cl' | 'lab';

export interface CountryPack {
  id: CountryPackId;
  label: string;
  locale: string;
  currency: 'CLP' | 'XTS';
  timezone: string;
  note: string;
}

export interface TransportOption {
  id: string;
  faena_id: string;
  mode: 'BUS' | 'SELF';
  pickup_zone: string;
  departure_at: string;
  seats: number;
  occupied_seats: number;
  resource_id?: string | null;
}

export interface WorkerProfile {
  id: string; // e.g. W01..W09 (synthetic IDs only)
  alias: string; // e.g. Trabajador W01
  zone_label: string;
  language: string; // solo para comunicación, nunca selección
  transport_modes: Array<'BUS' | 'SELF'>;
  pickup_zones: string[];
  declared_restrictions: string[];
  availability_interval: {
    start_at: string;
    end_at: string;
  };
  channel_mode: ChannelMode;
  profile_version: number;
}

export interface AcceptanceReceipt {
  id: string;
  assignment_id: string;
  offer_id: string;
  worker_id: string;
  terms_version: number;
  terms_hash: string;
  accepted_at: string;
  channel: ChannelMode;
  operational_note: string; // "Aceptación operacional, no contrato ni consentimiento legal"
}

export interface OfferRecord {
  id: string;
  assignment_id: string;
  terms_version: number;
  vacancy_id: string | null;
  prepared_at: string;
  sent_at: string | null;
  expires_at: string;
  state: OfferState;
  delivery_state: DeliveryState;
  channel_mode: ChannelMode;
}

export interface AssignmentRecord {
  id: string;
  faena_id: string;
  faena_code: 'A' | 'B';
  worker_id: string;
  worker_alias: string;
  state: AssignmentState;
  reason_code: string | null;
  reason_label: string | null;
  version: number;
  terms_version: number;
  confirmed_at: string | null;
  cancelled_at: string | null;
  cancel_reason: string | null;
  acceptance_receipt_id: string | null;
  acceptance_receipt: AcceptanceReceipt | null;
  transport_option_id: string | null;
  transport_label: string;
  offer: OfferRecord | null;
  compatibility_explanation: string;
}

export interface WaitlistEntry {
  id: string;
  worker_id: string;
  worker_alias: string;
  faena_id: string;
  first_yes_received_at: string | null;
  tie_break_id: string;
  state: 'WAITING' | 'OFFERED' | 'FILLED_OTHER' | 'PROMOTED' | 'RETIRADA' | 'EXPIRADA';
  current_offer_id: string | null;
}

export interface VacancyRecord {
  id: string;
  faena_id: string;
  cancelled_assignment_id: string;
  opened_at: string;
  cutoff_at: string;
  state: 'OPEN' | 'OFFERED' | 'FILLED' | 'UNFILLED' | 'CLOSED';
  recovered_assignment_id: string | null;
  reason: string;
}

export interface FaenaSummary {
  id: string;
  code: 'A' | 'B';
  contractor_id: string;
  title: string;
  task_label: string;
  location_label: string; // general sector / meeting point, never exact home address
  meeting_point_label: string;
  start_at: string; // ISO 8601 UTC, semi-open [start_at, end_at)
  end_at: string;
  timezone: string;
  capacity: number; // published
  confirmed_count: number;
  available_count: number;
  waitlist_count: number;
  active_offers_count: number;
  cancellations_count: number;
  recovered_vacancies_count: number;
  declared_pay_minor: number; // integer CLP / XTS, no decimals
  currency: 'CLP' | 'XTS';
  pay_unit: PayUnit;
  terms_version: number;
  version: number;
  offer_ttl_minutes_demo: number; // D3 X = 3 min (demo)
  travel_cutoff_minutes_demo: number; // D3 Y = 30 min (demo)
  status: 'DRAFT' | 'PUBLISHED' | 'CLOSED' | 'CANCELLED';
  transport_options: TransportOption[];
}

export interface FaenaDetail extends FaenaSummary {
  assignments: AssignmentRecord[];
  waitlist: WaitlistEntry[];
  vacancies: VacancyRecord[];
}

export interface OperationalEvent {
  event_id: string;
  type: string;
  schema_version: 1;
  aggregate_id: string;
  aggregate_version: number;
  occurred_at: string;
  recorded_at: string;
  actor: {
    type: ActorRole;
    id: string;
  };
  provenance: Provenance;
  channel_mode: ChannelMode;
  demo_run_id: string;
  summary: string;
}

export interface DashboardSummary {
  published_total: number;
  confirmed_total: number;
  available_total: number;
  waitlist_total: number;
  active_offers_total: number;
  cancellations_total: number;
  recovered_vacancies_total: number;
  arrivals_synced_total: number;
}

export interface DashboardSnapshot {
  date: string;
  as_of: string;
  snapshot_version: number;
  provenance: Provenance;
  demo_run_id: string;
  contractor_id: string;
  summary: DashboardSummary;
  faenas: FaenaDetail[];
  recent_events: OperationalEvent[];
}

export interface WorkerAssignmentsResponse {
  as_of: string;
  snapshot_version: number;
  provenance: Provenance;
  demo_run_id: string;
  worker: WorkerProfile;
  faenas: FaenaSummary[];
  assignments: AssignmentRecord[];
  no_travel_notice: {
    active: boolean;
    message: string;
  };
}

export interface CapabilityItem {
  status: CapabilityStatus;
  mode: string;
  reason_code: string;
  checked_at: string;
}

export interface CapabilitiesResponse {
  mode: 'mock' | 'http';
  provenance: Provenance;
  capabilities: {
    core_quotas: CapabilityItem;
    whatsapp_channel: CapabilityItem;
    sms_fallback: CapabilityItem;
    offline_arrivals: CapabilityItem;
    voice_extra: CapabilityItem;
    future_legal_docs: CapabilityItem;
  };
}

export interface HealthResponse {
  estado: 'ok';
  version: string;
  modo_demo: boolean;
  fuente: 'mock-local' | 'backend-http';
}

export interface ApiErrorDetail {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  request_id?: string;
  retryable: boolean;
}

export interface ApiErrorEnvelope {
  error: ApiErrorDetail;
}

export interface AuthUser {
  username: string;
  display_name: string;
  role: ActorRole;
  actor_id: string;
  tenant_id?: string;
  user_id?: string | null;
}

export interface AuthSessionResponse {
  authenticated: true;
  user: AuthUser;
  expires_at: string;
}

export interface AuthMeResponse {
  authenticated: true;
  user_id: string | null;
  username: string | null;
  display_name: string | null;
  tenant_id: string;
  actor_type: ActorRole;
  actor_id: string;
  role: ActorRole;
}

export class YuntaApiError extends Error {
  public readonly status: number;
  public readonly detail: ApiErrorDetail;

  constructor(status: number, detail: ApiErrorDetail) {
    super(detail.message);
    this.name = 'YuntaApiError';
    this.status = status;
    this.detail = detail;
  }
}

export type LocalArrivalSyncState =
  | 'PENDING'
  | 'SENDING'
  | 'SYNCED'
  | 'CONFLICT'
  | 'FAILED';

export interface LocalArrivalEvent {
  local_id: string;
  assignment_id: string;
  faena_id: string;
  faena_code: 'A' | 'B';
  worker_id: string;
  worker_alias: string;
  occurred_at_device: string;
  device_timezone: string;
  expected_assignment_version: number;
  demo_run_id: string;
  created_local_at: string;
  retry_count: number;
  last_error: string | null;
  state: LocalArrivalSyncState;
  server_recorded_at: string | null;
  conflict_server_state: AssignmentState | null;
}

export interface ArrivalSyncItemResult {
  local_id: string;
  assignment_id: string;
  status: 'SYNCED' | 'CONFLICT' | 'FAILED';
  server_recorded_at: string | null;
  current_state: AssignmentState | null;
  current_version: number | null;
  message: string;
}

export interface ArrivalSyncResponse {
  as_of: string;
  demo_run_id: string;
  results: ArrivalSyncItemResult[];
}

export interface CoreCapabilitiesDetail {
  capabilities: Record<string, boolean>;
  future_functions: string[];
  feature_flags: {
    optimized_waves_enabled: boolean;
    what_if_apply_enabled: boolean;
    llm_enabled: boolean;
    background_jobs_enabled: boolean;
    croma_enabled: boolean;
  };
  engines: Record<string, Record<string, unknown>>;
}

export interface WorkerDirectoryItem {
  id: string;
  alias: string;
  language: string;
  profile_version: number;
  active: boolean;
  skills_declared: string[];
  transport_preferences: string[];
}

export interface FaenaCreatePayload {
  title: string;
  location_label: string;
  start_at: string;
  end_at: string;
  timezone: string;
  capacity: number;
  currency: string;
  declared_pay_minor: number;
  pay_unit: 'JORNADA' | 'HORA' | 'TRATO';
  required_skills: string[];
}

export interface OptimizationProposalItem {
  option_id: string;
  worker_id: string | null;
  faena_id: string | null;
}

export interface OptimizationProposal {
  tenant_id: string;
  snapshot_hash: string;
  solver_status: string;
  solver_version: string;
  policy_id: string;
  mutates_state: boolean;
  coverage: number | null;
  deficits: Array<{ faena_id: string; deficit: number }>;
  option_ids: string[];
  proposals: OptimizationProposalItem[];
  reasons: string[];
  excluded: Array<{ option_id: string; reasons: string[] }>;
  note?: string;
}

export interface OpportunityCostResult {
  tenant_id: string;
  option_id: string;
  coverage_delta: number | null;
  baseline: OptimizationProposal;
  forced: OptimizationProposal;
  mutates_state: boolean;
}

export interface DispatchProposalResult {
  mode: string;
  optimized_waves_enabled: boolean;
  snapshot_hash: string;
  dispatched: Array<{
    option_id?: string;
    assignment_id: string;
    worker_id: string;
    faena_id: string;
    state: string;
  }>;
  skipped: Array<{ option_id?: string; worker_id?: string; reason: string }>;
  mutates_state: boolean;
  note?: string;
}

export interface RecoveryPlanResponse {
  tenant_id: string;
  faena_id: string;
  as_of: string;
  policy: string;
  ranked_candidates: Array<{ option_id: string; worker_id: string; faena_id: string }>;
  vacancies: Array<{
    vacancy_id: string;
    status_core: string;
    reason: string;
    recommended_worker_id: string | null;
    attempt_no: number | null;
    exclusions: Array<{ option_id: string; reasons: string[] }>;
  }>;
}

export interface ContinuityResponse {
  tenant_id: string;
  worker_id: string;
  as_of: string;
  continuity: Array<{
    commitment_id: string;
    current_faena_id: string;
    routes: Array<{ option_id: string; faena_id: string; start_at: string | null; end_at: string | null }>;
  }>;
}

export interface ScenarioResultItem {
  scenario_id: string;
  status: string;
  base_snapshot_hash: string;
  alternative_snapshot_hash?: string;
  coverage_delta: number | null;
  coverage_delta_bounds?: [number, number] | null;
  affected_workers: string[];
  assumptions: string[];
  reasons: string[];
  cost_minor: number | null;
  diagnostics: Array<{ code: string; count: number; candidate_ids: string[] }>;
  baseline?: OptimizationProposal;
  alternative?: OptimizationProposal;
}

export interface ScenarioCompareResponse {
  tenant_id: string;
  base_snapshot_hash: string;
  as_of: string;
  comparisons: ScenarioResultItem[];
}

export interface EconomicsSensitivityRow {
  realization_rate_bps: number;
  expected_journeys: string;
  expected_contribution_minor: string;
  net_benefit_minor: string;
  roi_bps: number | null;
}

export interface EconomicsResult {
  scenario_id: string;
  status: string;
  currency: string;
  potential_journeys: number;
  realization_rate_bps: number;
  expected_journeys: string | null;
  expected_contribution_minor: string | null;
  total_cost_minor: number | null;
  net_benefit_minor: string | null;
  roi_bps: number | null;
  cost_per_expected_journey_minor: string | null;
  break_even_completed_journeys: number | null;
  break_even_rate_bps: number | null;
  reasons: string[];
  realization_sensitivity?: EconomicsSensitivityRow[];
  disclaimer?: string;
}

export interface ScenarioApplyResponse {
  application_id: string;
  scenario_id: string;
  base_snapshot_hash: string;
  post_snapshot_hash: string;
  applied_changes: Array<Record<string, unknown>>;
  reoptimized: OptimizationProposal;
  dispatched_offer_ids: string[];
  idempotent_replay: boolean;
  mutates_state: boolean;
  note?: string;
}

export interface EvidenceRecordItem {
  id: string;
  subject_type: string;
  subject_id: string;
  kind: string;
  status: string;
  effective_status: string;
  purpose: string;
  summary: string;
  version: number;
  limitations: string[];
  source: { provider: string; title: string; reference: string; provenance: string };
}

export interface NormativeQueryResponse {
  provider: string;
  jurisdiction: string;
  query: string;
  status: string;
  limitations: string[];
  references: Array<{
    id: string;
    title: string;
    reference: string;
    summary: string;
    source: { provider: string; provenance: string; retrieved_at: string };
  }>;
  note: string;
}

export interface ProofSummaryItem {
  assignment_id: string;
  tenant_id: string;
  worker_id: string | null;
  contractor_id: string | null;
  faena_id: string | null;
  status: string;
  version: number;
  summary_version: number;
  checkin_at: string | null;
  checkout_at: string | null;
  worker_ack: boolean;
  contractor_ack: boolean;
  dispute_reason: string | null;
  provenance: string;
}

export interface ProofEventsResponse {
  assignment_id: string;
  summary: ProofSummaryItem;
  events: Array<{
    id: string;
    actor: string;
    kind: string;
    occurred_at: string;
    recorded_at: string;
    summary_version: number | null;
    reason: string | null;
  }>;
}

export interface TrustCardResponse {
  tenant_id: string;
  subject_type: string;
  subject_id: string;
  as_of: string;
  version: number;
  has_global_score: false;
  claims: Array<{
    code: string;
    label: string;
    status: string;
    evidence_ids: string[];
    source_ids: string[];
    limitations: string[];
  }>;
}

export interface EvaluationAggregateResponse {
  subject_id: string;
  min_sample: number;
  aggregates: Array<{ question: string; n: number; yes: number; rate: number | null }>;
}

export interface ProfileInterviewResponse {
  session_id: string;
  worker_id: string;
  language: string;
  status: 'DRAFT' | 'AWAITING_CONFIRMATION' | 'CONFIRMED' | 'CANCELLED';
  assistant_reply: string;
  proposed_patch: {
    skills_add?: string[];
    transport_preferences_add?: string[];
    availability_windows?: Array<{ start_at: string; end_at: string }>;
  };
  missing_fields: string[];
  mutates_worker_profile: boolean;
}

export interface ProfileConfirmResponse {
  session_id: string;
  status: string;
  worker_id: string;
  profile_version: number;
  skills_declared: string[];
  transport_preferences: string[];
  mutates_worker_profile: boolean;
}

export interface FilterParseResponse {
  query_id: string;
  raw_query: string;
  extraction_mode: string;
  extracted: {
    required_skills: string[];
    capacity: number | null;
    wage_clp: number | null;
    transport_provided: boolean;
    location_hint: string | null;
    suggested_start_at: string;
    suggested_end_at: string;
  };
  warnings: string[];
  eligible_count: number;
  ranked_workers: Array<{
    worker_id: string;
    worker_alias: string;
    language: string;
    eligible: boolean;
    compatibility_status: string;
    matched_skills: string[];
    missing_skills: string[];
    transport_compatible: boolean;
  }>;
}

export interface EnrichmentPlanResponse {
  plan_id: string;
  baseline_coverage: number;
  gaps: Array<{ worker_id: string; kind: string; impact: string }>;
  questions: Array<{
    id: string;
    worker_id: string;
    field: string;
    language: string;
    prompt: string;
    suggested_values?: string[];
  }>;
  status: string;
}

export interface EnrichmentAnswerResponse {
  plan_id: string;
  status: string;
  worker_id: string;
  profile_version: number;
  coverage_before: number;
  coverage_after: number;
  coverage_delta: number;
  reoptimized: OptimizationProposal;
}

export interface SimulationPolicyStats {
  n: number;
  required_jornadas_total: number;
  effective_jornadas_total: number;
  coverage_rate: number | null;
  coverage_pct: number | null;
  coverage_median: number | null;
  coverage_sd: number | null;
  effective_jornadas_mean: number | null;
  required_jornadas_mean: number | null;
  unproductive_trips_mean: number | null;
  unproductive_trips_total: number;
  admin_minutes_mean: number | null;
  gross_value_clp_mean: number | null;
  net_contribution_clp_mean: number | null;
  extra_cost_clp_total: number;
  recovery_rate_pct: number | null;
  ack_rate_pct: number | null;
  time_to_fill_min_mean: number | null;
  invariant_violations: number;
}

export interface SimulationBootstrapMetric {
  n: number;
  mean_diff: number | null;
  median_diff: number | null;
  sd: number | null;
  ci95_low: number | null;
  ci95_high: number | null;
  pp_diff: number | null;
  rel_pct: number | null;
  inconclusive: boolean;
}

export interface SimulationComparisonEntry {
  comparison: string;
  coverage: SimulationBootstrapMetric;
  effective_jornadas: SimulationBootstrapMetric;
}

export interface SimulationResponse {
  source: string;
  manifest: {
    schema_version: number;
    generated_at: string;
    base_seed: number;
    replicates_stochastic: number;
    bootstrap_resamples: number;
    config_hash: string;
    scenarios: string[];
    policies: string[];
    scenario_replicates: Record<string, number>;
    total_runs: number;
    primary_kpi: string;
  };
  summary: {
    schema_version: number;
    base_seed: number;
    config_hash: string;
    primary_kpi: string;
    policies_meta: Record<string, { label: string; is_baseline: boolean }>;
    scenarios_meta: Record<string, { label: string; split: string; description: string }>;
    policy_summary: Record<string, SimulationPolicyStats>;
    split_summary: Record<string, Record<string, SimulationPolicyStats>>;
    scenario_summary: Record<string, Record<string, SimulationPolicyStats>>;
    comparisons: {
      overall: Record<string, SimulationComparisonEntry>;
      tuning: Record<string, SimulationComparisonEntry>;
      holdout: Record<string, SimulationComparisonEntry>;
      per_scenario: Record<string, Record<string, SimulationComparisonEntry>>;
    };
  };
}

export interface JobsCycleResponse {
  expired_offers: number;
  faenas_checked: number;
  recovered_vacancies: Array<Record<string, unknown>>;
  outbox: Record<string, number>;
}

export interface DispatchJobsResponse {
  expired: number;
  recovered_count: number;
  outbox: {
    sent: number;
    failed: number;
    unknown: number;
    audio_sent: number;
  };
}

// ---- Pasaporte Laboral Digital ----
export type BackingStatus =
  | 'DECLARED'
  | 'OPERATIONAL_BACKED'
  | 'DOCUMENT_BACKED'
  | 'PENDING_REVIEW'
  | 'DISPUTED';

export interface PassportCompetency {
  id: string;
  activity_code: string;
  crop_code: string | null;
  in_catalog: boolean;
  label_es: string;
  label_ht: string;
  seasons_declared: number | null;
  years_declared: number | null;
  tasks_description: string;
  evidence_ids: string[];
  backing_status: BackingStatus;
  operational_shifts_count: number;
  updated_at: string;
}

export interface PassportAvailabilityRule {
  id: string;
  rule_kind: 'WEEKLY' | 'EXACT' | 'EXCEPTION_UNAVAILABLE' | 'PREFERENCE';
  weekday: number | null;
  start_time: string | null;
  end_time: string | null;
  start_at: string | null;
  end_at: string | null;
  is_hard_constraint: boolean;
  reason: string;
}

export interface PassportHistoryItem {
  assignment_id: string;
  faena_id: string;
  faena_title: string;
  location_label: string;
  start_at: string;
  end_at: string;
  activities: string[];
  assignment_state: string;
  arrival_recorded: boolean;
  proof_status: string;
  worker_ack: boolean;
  contractor_ack: boolean;
  dispute_reason: string | null;
  positive_reinvite: boolean;
}

export interface PassportEvaluation {
  id: string;
  assignment_id: string;
  direction: 'WORKER_TO_CONTRACTOR' | 'CONTRACTOR_TO_WORKER';
  answers: Array<[string, string]>;
  status: string;
  version: number;
  disputed: boolean;
  submitted_at: string;
}

export interface PassportShare {
  id: string;
  token: string;
  scope: { sections?: string[] };
  expires_at: string;
  revoked_at: string | null;
  created_at: string;
}

export interface LaborPassport {
  disclaimer: string;
  basic_info: {
    worker_id: string;
    alias: string;
    language: string;
    zone_label: string;
    availability_status: 'AVAILABLE' | 'PARTIAL' | 'UNAVAILABLE' | 'UNKNOWN';
    opt_in: boolean;
    whatsapp_interview_opt_in: boolean;
    profile_version: number;
    updated_at: string;
  };
  competencies: PassportCompetency[];
  availability: {
    status: string;
    rules: PassportAvailabilityRule[];
    exact_windows: Array<{ id: string; start_at: string; end_at: string; state: string }>;
    commitments: Array<{
      assignment_id: string;
      faena_id: string;
      title: string;
      start_at: string;
      end_at: string;
      state: string;
    }>;
    conflicts: Array<{ kind: string; detail: string }>;
  };
  preferences: {
    transport_preferences: string[];
    preferred_zones: string[];
    max_travel_minutes: number | null;
    min_pay_minor: number | null;
    min_pay_unit: string | null;
    continuity_opt_in: boolean;
    preferred_pickup_zones: string[];
  };
  labor_history: {
    items: PassportHistoryItem[];
    indicators: {
      bilaterally_verified_shifts: number;
      faenas_participated: number;
      arrivals_recorded: number;
      confirmed_shifts: number;
      pending_confirmation_shifts: number;
      backed_activities: Record<string, number>;
      competencies_with_evidence: number;
      positive_reinvite_count: number;
      disputes_or_corrections_count: number;
    };
  };
  trust: {
    card: TrustCardResponse;
    evaluation_aggregates: EvaluationAggregateResponse & {
      min_sample_enforced?: number;
      insufficient_sample?: boolean;
      privacy_notice?: string;
    };
    evidence: Array<{
      id: string;
      kind: string;
      status: string;
      summary: string;
      version: number;
      limitations: string[];
    }>;
  };
  shares?: PassportShare[];
  evaluations?: PassportEvaluation[];
}

export interface PassportProfileUpdate {
  expected_profile_version: number;
  alias?: string;
  language?: 'es' | 'ht';
  zone_label?: string;
  transport_preferences?: string[];
  preferred_zones?: string[];
  max_travel_minutes?: number | null;
  min_pay_minor?: number | null;
  min_pay_unit?: 'JORNADA' | 'HORA' | 'TRATO' | null;
  continuity_opt_in?: boolean;
  whatsapp_interview_opt_in?: boolean;
}

export interface PassportCompetencyInput {
  activity_code: string;
  crop_code?: string | null;
  seasons_declared?: number | null;
  years_declared?: number | null;
  tasks_description?: string;
}

export interface PassportAvailabilityInput {
  rule_kind: 'WEEKLY' | 'EXACT' | 'EXCEPTION_UNAVAILABLE' | 'PREFERENCE';
  weekday?: number;
  start_time?: string;
  end_time?: string;
  start_at?: string;
  end_at?: string;
  is_hard_constraint?: boolean;
  reason?: string;
}

export interface ContractorWorkerPassport {
  disclaimer: string;
  basic_info: Pick<
    LaborPassport['basic_info'],
    'worker_id' | 'alias' | 'language' | 'zone_label' | 'availability_status' | 'profile_version'
  >;
  competencies: PassportCompetency[];
  availability: {
    status: string;
    exact_windows: LaborPassport['availability']['exact_windows'];
    commitments: LaborPassport['availability']['commitments'];
  };
  preferences: { transport_preferences: string[]; preferred_zones: string[]; continuity_opt_in: boolean };
  labor_history: LaborPassport['labor_history'];
  trust: LaborPassport['trust'];
}

export * from './releaseTypes';
export type {
  WebChatButton,
  WebChatMessage,
  WebChatThreadResponse,
  WebChatThreadSummary,
} from './chatTypes';
