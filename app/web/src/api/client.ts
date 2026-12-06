import {
  YuntaApiError,
  type AcceptanceReceipt,
  type ApiErrorEnvelope,
  type ArrivalSyncResponse,
  type AssignmentRecord,
  type AssignmentState,
  type CapabilitiesResponse,
  type DashboardSnapshot,
  type FaenaDetail,
  type HealthResponse,
  type LocalArrivalEvent,
  type OfferRecord,
  type OfferState,
  type WorkerAssignmentsResponse,
} from '../contracts/types';

export interface OfferAssignmentPayload {
  faena_id: string;
  worker_id: string;
  idempotency_key: string;
}

export interface AcceptAssignmentPayload {
  terms_version: number;
  expected_version: number;
  explicit_acceptance: true;
  opt_in_waitlist?: boolean;
  transport_option_id?: string | null;
  idempotency_key: string;
}

export interface DeclineAssignmentPayload {
  expected_version: number;
  reason?: string;
  idempotency_key: string;
}

export interface CancelAssignmentPayload {
  expected_version: number;
  actor_role: 'CONTRACTOR' | 'WORKER';
  reason: string;
  explicit_confirmation?: 'SI CANCELO';
  idempotency_key: string;
}

export interface WaitlistOptInPayload {
  expected_version: number;
  idempotency_key: string;
}

export interface RecoverFaenaPayload {
  expected_faena_version: number;
  idempotency_key: string;
}

export interface YuntaApiClient {
  readonly mode: 'mock' | 'http';
  getSalud(): Promise<HealthResponse>;
  getCapabilities(): Promise<CapabilitiesResponse>;
  getDashboard(date: string): Promise<DashboardSnapshot>;
  getFaenas(): Promise<FaenaDetail[]>;
  getFaena(faenaId: string): Promise<FaenaDetail>;
  getWorkerAssignments(workerId: string): Promise<WorkerAssignmentsResponse>;
  offerAssignment?(payload: OfferAssignmentPayload): Promise<AssignmentRecord>;
  acceptAssignment(assignmentId: string, payload: AcceptAssignmentPayload): Promise<AssignmentRecord>;
  declineAssignment(assignmentId: string, payload: DeclineAssignmentPayload): Promise<AssignmentRecord>;
  cancelAssignment(assignmentId: string, payload: CancelAssignmentPayload): Promise<AssignmentRecord>;
  joinWaitlist(assignmentId: string, payload: WaitlistOptInPayload): Promise<AssignmentRecord>;
  recoverFaena(faenaId: string, payload: RecoverFaenaPayload): Promise<FaenaDetail>;
  syncArrivals(events: LocalArrivalEvent[], idempotencyKey: string): Promise<ArrivalSyncResponse>;
  /** Solo disponible en modo mock local para restaurar los fixtures del navegador. Nunca llama a HTTP /reset (D13). */
  resetLocalMockFixtures?: () => Promise<DashboardSnapshot>;
}

interface CoreOfferResponse {
  id: string;
  assignment_id: string;
  terms_version: number;
  vacancy_id?: string | null;
  prepared_at: string;
  sent_at?: string | null;
  expires_at: string;
  state: OfferState;
}

interface CoreReceiptResponse {
  id: string;
  terms_version: number;
  terms_hash: string;
  accepted_at: string;
}

interface CoreAssignmentResponse {
  id: string;
  faena_id: string;
  worker_id: string;
  state: AssignmentState;
  version: number;
  reason_code: string | null;
  confirmed_at: string | null;
  transport_option_id: string | null;
  offer: CoreOfferResponse | null;
  receipt: CoreReceiptResponse | null;
}

const CORE_REASON_LABELS: Record<string, string> = {
  DOBLE_COMPROMISO: 'Bloqueada por confirmación superpuesta en otra faena.',
  CAPACITY_FULL: 'Cupos completos: quedó en lista de espera (NO VIAJES).',
  OFFER_EXPIRED: 'Oferta vencida; no equivale a rechazo ni inasistencia.',
  WORKER_DECLINED: 'Oferta rechazada explícitamente por el trabajador.',
  CONTRACTOR_CANCELLED: 'Cancelada por el contratista.',
  WORKER_CANCELLED: 'Cancelada por el trabajador.',
  CANCELLED: 'Cancelada.',
  NO_CAPACITY: 'Sin cupo disponible; no se confirmó.',
};

function toAssignmentRecord(raw: CoreAssignmentResponse): AssignmentRecord {
  const offer: OfferRecord | null = raw.offer
    ? {
        id: raw.offer.id,
        assignment_id: raw.offer.assignment_id,
        terms_version: raw.offer.terms_version,
        vacancy_id: raw.offer.vacancy_id ?? null,
        prepared_at: raw.offer.prepared_at,
        sent_at: raw.offer.sent_at ?? null,
        expires_at: raw.offer.expires_at,
        state: raw.offer.state,
        delivery_state: raw.offer.sent_at ? 'SENT' : 'PREPARED',
        channel_mode: 'simulated',
      }
    : null;
  const receipt: AcceptanceReceipt | null = raw.receipt
    ? {
        id: raw.receipt.id,
        assignment_id: raw.id,
        offer_id: raw.offer?.id ?? '',
        worker_id: raw.worker_id,
        terms_version: raw.receipt.terms_version,
        terms_hash: raw.receipt.terms_hash,
        accepted_at: raw.receipt.accepted_at,
        channel: 'simulated',
        operational_note: 'Comprobante operacional: no es contrato ni consentimiento legal.',
      }
    : null;
  const faenaCode: 'A' | 'B' = raw.faena_id === 'B' ? 'B' : 'A';
  const reasonLabel = raw.reason_code
    ? (CORE_REASON_LABELS[raw.reason_code] ?? raw.reason_code)
    : null;

  return {
    id: raw.id,
    faena_id: raw.faena_id,
    faena_code: faenaCode,
    worker_id: raw.worker_id,
    worker_alias: `Trabajador ${raw.worker_id}`,
    state: raw.state,
    reason_code: raw.reason_code,
    reason_label: reasonLabel,
    version: raw.version,
    terms_version: raw.receipt?.terms_version ?? raw.offer?.terms_version ?? 1,
    confirmed_at: raw.confirmed_at,
    cancelled_at: raw.state === 'CANCELADA' ? new Date().toISOString() : null,
    cancel_reason: raw.state === 'CANCELADA' ? raw.reason_code : null,
    acceptance_receipt_id: raw.receipt?.id ?? null,
    acceptance_receipt: receipt,
    transport_option_id: raw.transport_option_id,
    transport_label: raw.transport_option_id ?? 'Sin transporte asignado',
    offer,
    compatibility_explanation: '',
  };
}

export class HttpYuntaApiClient implements YuntaApiClient {
  public readonly mode = 'http' as const;

  constructor(
    private readonly contractorAccess: string,
    private readonly workerAccess: string = '',
    private readonly baseUrl: string = '',
  ) {}

  private async request<T>(
    path: string,
    init?: RequestInit & { idempotencyKey?: string; access?: 'contractor' | 'worker' },
  ): Promise<T> {
    const headers = new Headers(init?.headers);
    headers.set('Accept', 'application/json');
    const access = init?.access === 'worker' ? this.workerAccess : this.contractorAccess;
    if (access) {
      headers.set('X-Demo-Access', access);
    }
    if (init?.body) {
      headers.set('Content-Type', 'application/json');
    }
    if (init?.idempotencyKey) {
      headers.set('Idempotency-Key', init.idempotencyKey);
    }

    const response = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers,
    });

    if (!response.ok) {
      let envelope: ApiErrorEnvelope | null = null;
      try {
        envelope = (await response.json()) as ApiErrorEnvelope;
      } catch {
        // Fallback uniforme si el servidor devolvió un cuerpo no JSON
      }
      throw new YuntaApiError(
        response.status,
        envelope?.error ?? {
          code: `HTTP_${response.status}`,
          message: `El servidor respondió HTTP ${response.status}`,
          retryable: response.status >= 500 || response.status === 429,
        },
      );
    }

    return (await response.json()) as T;
  }

  public async getSalud(): Promise<HealthResponse> {
    const raw = await this.request<{ estado: 'ok'; version: string; modo_demo: boolean }>('/api/salud');
    return { ...raw, fuente: 'backend-http' };
  }

  public getCapabilities(): Promise<CapabilitiesResponse> {
    return this.request<CapabilitiesResponse>('/api/demo/capabilities');
  }

  public getDashboard(date: string): Promise<DashboardSnapshot> {
    const params = new URLSearchParams({ date });
    return this.request<DashboardSnapshot>(`/api/demo/dashboard?${params.toString()}`);
  }

  public getFaenas(): Promise<FaenaDetail[]> {
    return this.request<FaenaDetail[]>('/api/demo/faenas');
  }

  public getFaena(faenaId: string): Promise<FaenaDetail> {
    return this.request<FaenaDetail>(`/api/demo/faenas/${encodeURIComponent(faenaId)}`);
  }

  public getWorkerAssignments(workerId: string): Promise<WorkerAssignmentsResponse> {
    return this.request<WorkerAssignmentsResponse>(
      `/api/demo/workers/${encodeURIComponent(workerId)}/assignments`,
    );
  }

  public async offerAssignment(payload: OfferAssignmentPayload): Promise<AssignmentRecord> {
    const raw = await this.request<CoreAssignmentResponse>('/api/assignments/offer', {
      method: 'POST',
      body: JSON.stringify({
        faena_id: payload.faena_id,
        worker_id: payload.worker_id,
        idempotency_key: payload.idempotency_key,
      }),
      idempotencyKey: payload.idempotency_key,
      access: 'contractor',
    });
    return toAssignmentRecord(raw);
  }

  public async acceptAssignment(
    assignmentId: string,
    payload: AcceptAssignmentPayload,
  ): Promise<AssignmentRecord> {
    const raw = await this.request<CoreAssignmentResponse>(
      `/api/assignments/${encodeURIComponent(assignmentId)}/accept`,
      {
        method: 'POST',
        body: JSON.stringify({
          terms_version: payload.terms_version,
          expected_version: payload.expected_version,
          explicit_acceptance: payload.explicit_acceptance,
          opt_in_waitlist: payload.opt_in_waitlist ?? false,
          transport_option_id: payload.transport_option_id ?? null,
          idempotency_key: payload.idempotency_key,
        }),
        idempotencyKey: payload.idempotency_key,
        access: 'worker',
      },
    );
    return toAssignmentRecord(raw);
  }

  public async declineAssignment(
    assignmentId: string,
    payload: DeclineAssignmentPayload,
  ): Promise<AssignmentRecord> {
    const raw = await this.request<CoreAssignmentResponse>(
      `/api/assignments/${encodeURIComponent(assignmentId)}/decline`,
      {
        method: 'POST',
        body: JSON.stringify({
          expected_version: payload.expected_version,
          reason: payload.reason ?? null,
          idempotency_key: payload.idempotency_key,
        }),
        idempotencyKey: payload.idempotency_key,
        access: 'worker',
      },
    );
    return toAssignmentRecord(raw);
  }

  public async cancelAssignment(
    assignmentId: string,
    payload: CancelAssignmentPayload,
  ): Promise<AssignmentRecord> {
    const isContractor = payload.actor_role === 'CONTRACTOR';
    const raw = await this.request<CoreAssignmentResponse>(
      `/api/assignments/${encodeURIComponent(assignmentId)}/cancel`,
      {
        method: 'POST',
        body: JSON.stringify({
          expected_version: payload.expected_version,
          reason: payload.reason,
          explicit_confirmation: isContractor ? true : (payload.explicit_confirmation ?? null),
          idempotency_key: payload.idempotency_key,
        }),
        idempotencyKey: payload.idempotency_key,
        access: isContractor ? 'contractor' : 'worker',
      },
    );
    return toAssignmentRecord(raw);
  }

  public async joinWaitlist(
    assignmentId: string,
    payload: WaitlistOptInPayload,
  ): Promise<AssignmentRecord> {
    const raw = await this.request<CoreAssignmentResponse>(
      `/api/assignments/${encodeURIComponent(assignmentId)}/waitlist`,
      {
        method: 'POST',
        body: JSON.stringify({
          expected_version: payload.expected_version,
          idempotency_key: payload.idempotency_key,
        }),
        idempotencyKey: payload.idempotency_key,
        access: 'worker',
      },
    );
    return toAssignmentRecord(raw);
  }

  public recoverFaena(faenaId: string, payload: RecoverFaenaPayload): Promise<FaenaDetail> {
    return this.request<FaenaDetail>(`/api/faenas/${encodeURIComponent(faenaId)}/recover`, {
      method: 'POST',
      body: JSON.stringify({
        expected_faena_version: payload.expected_faena_version,
        idempotency_key: payload.idempotency_key,
      }),
      idempotencyKey: payload.idempotency_key,
      access: 'contractor',
    });
  }

  public syncArrivals(
    events: LocalArrivalEvent[],
    idempotencyKey: string,
  ): Promise<ArrivalSyncResponse> {
    return this.request<ArrivalSyncResponse>('/api/arrivals/sync', {
      method: 'POST',
      body: JSON.stringify({
        events: events.map((item) => ({
          local_id: item.local_id,
          assignment_id: item.assignment_id,
          client_occurred_at: item.occurred_at_device,
          demo_run_id: item.demo_run_id,
          expected_assignment_version: item.expected_assignment_version,
        })),
      }),
      idempotencyKey,
      access: 'contractor',
    });
  }
}
