import {
  YuntaApiError,
  type ApiErrorEnvelope,
  type ArrivalSyncResponse,
  type AssignmentRecord,
  type AuthMeResponse,
  type AuthSessionResponse,
  type CapabilitiesResponse,
  type DashboardSnapshot,
  type FaenaDetail,
  type HealthResponse,
  type LocalArrivalEvent,
  type WorkerAssignmentsResponse,
} from '../contracts/types';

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
  login(username: string, password: string): Promise<AuthSessionResponse>;
  logout(): Promise<void>;
  me(): Promise<AuthMeResponse>;
  getSalud(): Promise<HealthResponse>;
  getCapabilities(): Promise<CapabilitiesResponse>;
  getDashboard(date: string): Promise<DashboardSnapshot>;
  getFaenas(): Promise<FaenaDetail[]>;
  getFaena(faenaId: string): Promise<FaenaDetail>;
  getWorkerAssignments(workerId: string): Promise<WorkerAssignmentsResponse>;
  offerAssignment(faenaId: string, workerId: string): Promise<void>;
  acceptAssignment(assignmentId: string, payload: AcceptAssignmentPayload): Promise<AssignmentRecord>;
  declineAssignment(assignmentId: string, payload: DeclineAssignmentPayload): Promise<AssignmentRecord>;
  cancelAssignment(assignmentId: string, payload: CancelAssignmentPayload): Promise<AssignmentRecord>;
  joinWaitlist(assignmentId: string, payload: WaitlistOptInPayload): Promise<AssignmentRecord>;
  recoverFaena(faenaId: string, payload: RecoverFaenaPayload): Promise<FaenaDetail>;
  syncArrivals(events: LocalArrivalEvent[], idempotencyKey: string): Promise<ArrivalSyncResponse>;
  /** Solo disponible en modo mock local para restaurar los fixtures del navegador. Nunca llama a HTTP /reset (D13). */
  resetLocalMockFixtures?: () => Promise<DashboardSnapshot>;
}

export class HttpYuntaApiClient implements YuntaApiClient {
  public readonly mode = 'http' as const;

  constructor(private readonly baseUrl: string = '') {}

  private async request<T>(
    path: string,
    init?: RequestInit & { idempotencyKey?: string },
  ): Promise<T> {
    const headers = new Headers(init?.headers);
    headers.set('Accept', 'application/json');
    if (init?.body) {
      headers.set('Content-Type', 'application/json');
    }
    if (init?.idempotencyKey) {
      headers.set('Idempotency-Key', init.idempotencyKey);
    }

    const response = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      credentials: 'same-origin',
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

  public async login(username: string, password: string): Promise<AuthSessionResponse> {
    return this.request<AuthSessionResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
  }

  public async logout(): Promise<void> {
    await this.request<unknown>('/api/auth/logout', { method: 'POST' });
  }

  public me(): Promise<AuthMeResponse> {
    return this.request<AuthMeResponse>('/api/auth/me');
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

  public async offerAssignment(faenaId: string, workerId: string): Promise<void> {
    await this.request<unknown>('/api/assignments/offer', {
      method: 'POST',
      body: JSON.stringify({
        faena_id: faenaId,
        worker_id: workerId,
        idempotency_key: crypto.randomUUID(),
      }),
    });
  }

  public acceptAssignment(
    assignmentId: string,
    payload: AcceptAssignmentPayload,
  ): Promise<AssignmentRecord> {
    return this.request<AssignmentRecord>(
      `/api/demo/assignments/${encodeURIComponent(assignmentId)}/accept`,
      {
        method: 'POST',
        body: JSON.stringify(payload),
        idempotencyKey: payload.idempotency_key,
      },
    );
  }

  public declineAssignment(
    assignmentId: string,
    payload: DeclineAssignmentPayload,
  ): Promise<AssignmentRecord> {
    return this.request<AssignmentRecord>(
      `/api/demo/assignments/${encodeURIComponent(assignmentId)}/decline`,
      {
        method: 'POST',
        body: JSON.stringify(payload),
        idempotencyKey: payload.idempotency_key,
      },
    );
  }

  public cancelAssignment(
    assignmentId: string,
    payload: CancelAssignmentPayload,
  ): Promise<AssignmentRecord> {
    return this.request<AssignmentRecord>(
      `/api/demo/assignments/${encodeURIComponent(assignmentId)}/cancel`,
      {
        method: 'POST',
        body: JSON.stringify(payload),
        idempotencyKey: payload.idempotency_key,
      },
    );
  }

  public joinWaitlist(
    assignmentId: string,
    payload: WaitlistOptInPayload,
  ): Promise<AssignmentRecord> {
    return this.request<AssignmentRecord>(
      `/api/assignments/${encodeURIComponent(assignmentId)}/waitlist`,
      {
        method: 'POST',
        body: JSON.stringify(payload),
        idempotencyKey: payload.idempotency_key,
      },
    );
  }

  public recoverFaena(faenaId: string, payload: RecoverFaenaPayload): Promise<FaenaDetail> {
    return this.request<FaenaDetail>(`/api/demo/faenas/${encodeURIComponent(faenaId)}/recover`, {
      method: 'POST',
      body: JSON.stringify(payload),
      idempotencyKey: payload.idempotency_key,
    });
  }

  public syncArrivals(
    events: LocalArrivalEvent[],
    idempotencyKey: string,
  ): Promise<ArrivalSyncResponse> {
    const payload = events.map((event) => ({
      local_id: event.local_id,
      assignment_id: event.assignment_id,
      occurred_at_device: event.occurred_at_device,
      device_timezone: event.device_timezone,
      expected_assignment_version: event.expected_assignment_version,
      demo_run_id: event.demo_run_id,
    }));
    return this.request<ArrivalSyncResponse>('/api/arrivals/sync', {
      method: 'POST',
      body: JSON.stringify({ events: payload }),
      idempotencyKey,
    });
  }
}
