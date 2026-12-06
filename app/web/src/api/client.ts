import {
  YuntaApiError,
  type ApiErrorEnvelope,
  type ArrivalSyncResponse,
  type AssignmentRecord,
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

    const response = await fetch(path, {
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
    return this.request<CapabilitiesResponse>('/api/capabilities');
  }

  public getDashboard(date: string): Promise<DashboardSnapshot> {
    const params = new URLSearchParams({ date });
    return this.request<DashboardSnapshot>(`/api/dashboard?${params.toString()}`);
  }

  public getFaenas(): Promise<FaenaDetail[]> {
    return this.request<FaenaDetail[]>('/api/faenas');
  }

  public getFaena(faenaId: string): Promise<FaenaDetail> {
    return this.request<FaenaDetail>(`/api/faenas/${encodeURIComponent(faenaId)}`);
  }

  public getWorkerAssignments(workerId: string): Promise<WorkerAssignmentsResponse> {
    const params = new URLSearchParams({ worker_id: workerId });
    return this.request<WorkerAssignmentsResponse>(`/api/workers/me/assignments?${params.toString()}`);
  }

  public acceptAssignment(
    assignmentId: string,
    payload: AcceptAssignmentPayload,
  ): Promise<AssignmentRecord> {
    return this.request<AssignmentRecord>(
      `/api/assignments/${encodeURIComponent(assignmentId)}/accept`,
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
      `/api/assignments/${encodeURIComponent(assignmentId)}/decline`,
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
      `/api/assignments/${encodeURIComponent(assignmentId)}/cancel`,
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
    return this.request<FaenaDetail>(`/api/faenas/${encodeURIComponent(faenaId)}/recover`, {
      method: 'POST',
      body: JSON.stringify(payload),
      idempotencyKey: payload.idempotency_key,
    });
  }

  public syncArrivals(
    events: LocalArrivalEvent[],
    idempotencyKey: string,
  ): Promise<ArrivalSyncResponse> {
    return this.request<ArrivalSyncResponse>('/api/arrivals/sync', {
      method: 'POST',
      body: JSON.stringify({ events }),
      idempotencyKey,
    });
  }
}
