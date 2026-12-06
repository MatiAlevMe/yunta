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
