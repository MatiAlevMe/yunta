import {
  YuntaApiError,
  type ApiErrorEnvelope,
  type ArrivalSyncResponse,
  type AssignmentRecord,
  type AuthMeResponse,
  type AuthSessionResponse,
  type CapabilitiesResponse,
  type ContinuityResponse,
  type CoreCapabilitiesDetail,
  type DashboardSnapshot,
  type DispatchJobsResponse,
  type DispatchProposalResult,
  type EconomicsResult,
  type EnrichmentAnswerResponse,
  type EnrichmentPlanResponse,
  type EvaluationAggregateResponse,
  type EvaluationQuestionCatalogResponse,
  type EvidenceRecordItem,
  type FaenaCreatePayload,
  type FaenaDetail,
  type FilterParseResponse,
  type HealthResponse,
  type ContractorWorkerPassport,
  type JobsCycleResponse,
  type LaborPassport,
  type LocalArrivalEvent,
  type LocalOfflineEvent,
  type NormativeQueryResponse,
  type OpportunityCostResult,
  type OptimizationProposal,
  type PassportAvailabilityInput,
  type PassportCompetencyInput,
  type PassportProfileUpdate,
  type PassportShareCreated,
  type ProfileConfirmResponse,
  type ProfileInterviewResponse,
  type ProofEventsResponse,
  type ProofSummaryItem,
  type RecoveryPlanResponse,
  type ScenarioApplyResponse,
  type ScenarioCompareResponse,
  type ScenarioResultItem,
  type SimulationResponse,
  type TrustCardResponse,
  type WebChatThreadResponse,
  type WebChatThreadSummary,
  type WorkerAssignmentsResponse,
  type WorkerCreatePayload,
  type WorkerDirectoryItem,
} from '../contracts/types';
import type {
  EvaluationCatalog,
  EvaluationProposal,
  FaenaUpdatePayload,
  PassportOpportunities,
  PassportRevision,
  PassportShareItem,
  SharedPassport,
} from '../contracts/passportExtras';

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
  syncArrivals(
    events: Array<LocalArrivalEvent | LocalOfflineEvent>,
    idempotencyKey: string,
  ): Promise<ArrivalSyncResponse>;
  dispatchWhatsApp?(): Promise<DispatchJobsResponse>;
  /** Solo disponible en modo mock local para restaurar los fixtures del navegador. Nunca llama a HTTP /reset (D13). */
  resetLocalMockFixtures?: () => Promise<DashboardSnapshot>;
  getCoreCapabilities(): Promise<CoreCapabilitiesDetail>;
  listWorkers(): Promise<{ workers: WorkerDirectoryItem[] }>;
  createWorker(payload: WorkerCreatePayload): Promise<WorkerDirectoryItem>;
  createAndPublishFaena(payload: FaenaCreatePayload): Promise<FaenaDetail>;
  applyToFaena(faenaId: string): Promise<Record<string, unknown>>;
  offerBatchFifo(faenaId: string, workerIds?: string[], maxOffers?: number): Promise<DispatchProposalResult>;
  downloadRosterCsv(faenaId: string): Promise<void>;
  proposeOptimization(): Promise<OptimizationProposal>;
  getOpportunityCost(optionId: string): Promise<OpportunityCostResult>;
  dispatchOptimizationProposal(payload: {
    expected_snapshot_hash: string;
    approve: boolean;
    fallback_to_fifo?: boolean;
    option_ids?: string[];
  }): Promise<DispatchProposalResult>;
  getRecoveryPlan(faenaId: string): Promise<RecoveryPlanResponse>;
  getWorkerContinuity(workerId: string): Promise<ContinuityResponse>;
  diagnoseWhatIf(): Promise<ScenarioResultItem>;
  simulateScenario(payload: {
    scenario_id?: string;
    interventions: Array<Record<string, unknown>>;
    expected_snapshot_hash?: string;
  }): Promise<ScenarioResultItem>;
  compareScenarios(alternatives: Array<Record<string, unknown>>): Promise<ScenarioCompareResponse>;
  evaluateEconomics(
    scenarioId: string,
    payload: {
      currency: string;
      contribution_per_journey_minor: number;
      incremental_action_cost_minor: number;
      realization_rate_bps: number;
      assumptions_source: string;
      note: string;
    },
  ): Promise<EconomicsResult>;
  applyScenario(
    scenarioId: string,
    payload: {
      approve: boolean;
      expected_version: number;
      expected_snapshot_hash: string;
      idempotency_key: string;
      dispatch_offers?: boolean;
    },
  ): Promise<ScenarioApplyResponse>;
  listEvidence(subjectType: string, subjectId: string): Promise<{ records: EvidenceRecordItem[] }>;
  createEvidence(payload: {
    subject_type: string;
    subject_id: string;
    kind: string;
    status: string;
    purpose: string;
    summary: string;
    source_provider: string;
    source_title: string;
    source_reference: string;
  }): Promise<EvidenceRecordItem>;
  appealEvidence(evidenceId: string, reason: string): Promise<EvidenceRecordItem>;
  queryNormative(query: string): Promise<NormativeQueryResponse>;
  getProof(assignmentId: string): Promise<ProofSummaryItem>;
  getProofEvents(assignmentId: string): Promise<ProofEventsResponse>;
  recordProofEvent(
    assignmentId: string,
    payload: {
      kind: string;
      summary_version?: number;
      reason?: string;
      actorMode?: 'contractor' | 'worker';
      client_event_id?: string;
      occurred_at?: string;
    },
  ): Promise<ProofSummaryItem>;
  correctProof(assignmentId: string, reason: string): Promise<ProofSummaryItem>;
  getEvaluationQuestions(): Promise<EvaluationQuestionCatalogResponse>;
  submitEvaluation(payload: {
    assignment_id: string;
    direction: 'WORKER_TO_CONTRACTOR' | 'CONTRACTOR_TO_WORKER';
    answers: Array<{ question: string; answer: string }>;
  }): Promise<Record<string, unknown>>;
  getEvaluationAggregates(subjectId: string, minSample?: number): Promise<EvaluationAggregateResponse>;
  getTrustCard(subjectType: string, subjectId: string): Promise<TrustCardResponse>;
  interviewProfile(payload: {
    worker_id: string;
    message: string;
    language?: string;
    session_id?: string;
  }): Promise<ProfileInterviewResponse>;
  confirmProfile(sessionId: string, workerId: string): Promise<ProfileConfirmResponse>;
  parseFilterQuery(query: string, language?: string): Promise<FilterParseResponse>;
  createEnrichmentPlan(faenaId?: string): Promise<EnrichmentPlanResponse>;
  answerEnrichmentPlan(
    planId: string,
    payload: {
      worker_id: string;
      approve: boolean;
      skills_add?: string[];
      transport_add?: string[];
      available_next_days?: number;
      day_start_time?: string;
      day_end_time?: string;
      availability_windows?: Array<{ start_at: string; end_at: string }>;
    },
  ): Promise<EnrichmentAnswerResponse>;
  getLatestSimulation(): Promise<SimulationResponse>;
  runSimulation(replicates?: number): Promise<SimulationResponse>;
  runJobsCycle(): Promise<JobsCycleResponse>;
  getMyPassport(): Promise<LaborPassport>;
  getSkillsCatalog(): Promise<{ catalog: Array<{ code: string; label_es: string; label_ht: string }> }>;
  updateMyPassportProfile(payload: PassportProfileUpdate): Promise<LaborPassport>;
  addPassportCompetency(payload: PassportCompetencyInput): Promise<LaborPassport>;
  deletePassportCompetency(id: string): Promise<LaborPassport>;
  addPassportAvailability(payload: PassportAvailabilityInput): Promise<LaborPassport>;
  deletePassportAvailability(id: string): Promise<LaborPassport>;
  createPassportShare(sections: string[], ttlHours?: number): Promise<PassportShareCreated>;
  revokePassportShare(id: string): Promise<{ id: string; revoked_at: string }>;
  getContractorWorkerPassport(workerId: string): Promise<ContractorWorkerPassport>;
  rectifyEvaluation(
    id: string,
    answers: Array<{ question: string; answer: string }>,
    reason: string,
  ): Promise<Record<string, unknown>>;
  withdrawEvaluation(id: string, reason: string): Promise<Record<string, unknown>>;
  appealEvaluation(id: string, reason: string): Promise<Record<string, unknown>>;
  listChatThreads(): Promise<{ threads: WebChatThreadSummary[]; voice_enabled: boolean }>;
  getChatMessages(workerId?: string): Promise<WebChatThreadResponse>;
  sendChatMessage(payload: {
    text: string;
    worker_id?: string;
    language?: 'es' | 'ht';
  }): Promise<WebChatThreadResponse>;
  sendChatAudio(audioBlob: Blob, workerId?: string): Promise<WebChatThreadResponse>;
  // ---- Brechas del diseño V4 («UI por completar») ----
  getReady(): Promise<{ estado: string }>;
  createFaenaDraft(payload: FaenaCreatePayload): Promise<{ id: string; version: number }>;
  publishFaena(faenaId: string, expectedVersion: number): Promise<unknown>;
  updateFaena(faenaId: string, payload: FaenaUpdatePayload): Promise<FaenaDetail>;
  getPassportRevisions(): Promise<{ worker_id: string; revisions: PassportRevision[] }>;
  getPassportOpportunities(): Promise<PassportOpportunities>;
  updatePassportCompetency(id: string, payload: PassportCompetencyInput & { expected_profile_version?: number }): Promise<LaborPassport>;
  linkCompetencyEvidence(id: string, evidenceId: string): Promise<LaborPassport>;
  unlinkCompetencyEvidence(id: string, evidenceId: string): Promise<LaborPassport>;
  listPassportShares(): Promise<{ shares: PassportShareItem[] }>;
  createPassportShareFull(sections: string[], ttlHours: number): Promise<PassportShareItem>;
  getSharedPassport(token: string): Promise<SharedPassport>;
  getProfileInterview(sessionId: string): Promise<ProfileInterviewResponse>;
  cancelProfileInterview(sessionId: string): Promise<ProfileInterviewResponse>;
  getEvaluationCatalog(): Promise<EvaluationCatalog>;
  parseEvaluation(payload: {
    assignment_id: string;
    direction: 'WORKER_TO_CONTRACTOR' | 'CONTRACTOR_TO_WORKER';
    text: string;
  }): Promise<EvaluationProposal>;
  correctEvidence(evidenceId: string, newSummary: string, reason: string): Promise<EvidenceRecordItem>;
  reviewCompetency(workerId: string, competencyId: string, decision: string, reason: string): Promise<unknown>;
  answerEnrichment(
    planId: string,
    payload: {
      worker_id: string;
      approve: boolean;
      skills_add?: string[];
      transport_add?: string[];
      availability_windows?: Array<{ start_at: string; end_at: string }>;
    },
  ): Promise<EnrichmentAnswerResponse>;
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

  public login(username: string, password: string): Promise<AuthSessionResponse> {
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
    events: Array<LocalArrivalEvent | LocalOfflineEvent>,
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

  public getCoreCapabilities(): Promise<CoreCapabilitiesDetail> {
    return this.request<CoreCapabilitiesDetail>('/api/capabilities');
  }

  public listWorkers(): Promise<{ workers: WorkerDirectoryItem[] }> {
    return this.request<{ workers: WorkerDirectoryItem[] }>('/api/workers');
  }

  public createWorker(payload: WorkerCreatePayload): Promise<WorkerDirectoryItem> {
    return this.request<WorkerDirectoryItem>('/api/workers', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  public async createAndPublishFaena(payload: FaenaCreatePayload): Promise<FaenaDetail> {
    const created = await this.request<{ id: string; version: number }>('/api/faenas', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    await this.request<unknown>(`/api/faenas/${encodeURIComponent(created.id)}/publish`, {
      method: 'POST',
      body: JSON.stringify({ expected_version: created.version }),
    });
    return this.getFaena(created.id);
  }


  public applyToFaena(faenaId: string): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>(
      `/api/faenas/${encodeURIComponent(faenaId)}/apply`,
      { method: 'POST' },
    );
  }

  public offerBatchFifo(
    faenaId: string,
    workerIds?: string[],
    maxOffers?: number,
  ): Promise<DispatchProposalResult> {
    return this.request<DispatchProposalResult>('/api/assignments/offer-batch', {
      method: 'POST',
      body: JSON.stringify({
        faena_id: faenaId,
        worker_ids: workerIds,
        max_offers: maxOffers,
        idempotency_key: crypto.randomUUID(),
      }),
    });
  }

  public async downloadRosterCsv(faenaId: string): Promise<void> {
    const resp = await fetch(`${this.baseUrl}/api/faenas/${encodeURIComponent(faenaId)}/roster.csv`, {
      credentials: 'same-origin',
    });
    if (!resp.ok) {
      throw new YuntaApiError(resp.status, {
        code: `HTTP_${resp.status}`,
        message: `No se pudo descargar CSV (${resp.status})`,
        retryable: false,
      });
    }
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `roster-${faenaId}.csv`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  }

  public proposeOptimization(): Promise<OptimizationProposal> {
    return this.request<OptimizationProposal>('/api/optimization/propose', {
      method: 'POST',
      body: JSON.stringify({ timeout_seconds: 2.0 }),
    });
  }

  public getOpportunityCost(optionId: string): Promise<OpportunityCostResult> {
    return this.request<OpportunityCostResult>('/api/optimization/opportunity-cost', {
      method: 'POST',
      body: JSON.stringify({ option_id: optionId, timeout_seconds: 2.0 }),
    });
  }

  public dispatchOptimizationProposal(payload: {
    expected_snapshot_hash: string;
    approve: boolean;
    fallback_to_fifo?: boolean;
    option_ids?: string[];
  }): Promise<DispatchProposalResult> {
    return this.request<DispatchProposalResult>('/api/optimization/proposals/dispatch', {
      method: 'POST',
      body: JSON.stringify({ ...payload, idempotency_key: crypto.randomUUID() }),
    });
  }

  public getRecoveryPlan(faenaId: string): Promise<RecoveryPlanResponse> {
    return this.request<RecoveryPlanResponse>(`/api/faenas/${encodeURIComponent(faenaId)}/recovery-plan`);
  }

  public getWorkerContinuity(workerId: string): Promise<ContinuityResponse> {
    return this.request<ContinuityResponse>(
      `/api/workers/me/continuity?worker_id=${encodeURIComponent(workerId)}`,
    );
  }

  public diagnoseWhatIf(): Promise<ScenarioResultItem> {
    return this.request<ScenarioResultItem>('/api/scenarios/diagnose', {
      method: 'POST',
    });
  }

  public simulateScenario(payload: {
    scenario_id?: string;
    interventions: Array<Record<string, unknown>>;
    expected_snapshot_hash?: string;
  }): Promise<ScenarioResultItem> {
    return this.request<ScenarioResultItem>('/api/scenarios', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  public compareScenarios(alternatives: Array<Record<string, unknown>>): Promise<ScenarioCompareResponse> {
    return this.request<ScenarioCompareResponse>('/api/scenarios/compare', {
      method: 'POST',
      body: JSON.stringify({ alternatives, timeout_seconds: 2.0 }),
    });
  }

  public evaluateEconomics(
    scenarioId: string,
    payload: {
      currency: string;
      contribution_per_journey_minor: number;
      incremental_action_cost_minor: number;
      realization_rate_bps: number;
      assumptions_source: string;
      note: string;
    },
  ): Promise<EconomicsResult> {
    return this.request<EconomicsResult>(`/api/scenarios/${encodeURIComponent(scenarioId)}/economics`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  public applyScenario(
    scenarioId: string,
    payload: {
      approve: boolean;
      expected_version: number;
      expected_snapshot_hash: string;
      idempotency_key: string;
      dispatch_offers?: boolean;
    },
  ): Promise<ScenarioApplyResponse> {
    return this.request<ScenarioApplyResponse>(`/api/scenarios/${encodeURIComponent(scenarioId)}/apply`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  public listEvidence(subjectType: string, subjectId: string): Promise<{ records: EvidenceRecordItem[] }> {
    return this.request<{ records: EvidenceRecordItem[] }>(
      `/api/evidence/${encodeURIComponent(subjectType)}/${encodeURIComponent(subjectId)}`,
    );
  }

  public createEvidence(payload: {
    subject_type: string;
    subject_id: string;
    kind: string;
    status: string;
    purpose: string;
    summary: string;
    source_provider: string;
    source_title: string;
    source_reference: string;
  }): Promise<EvidenceRecordItem> {
    return this.request<EvidenceRecordItem>('/api/evidence', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  public appealEvidence(evidenceId: string, reason: string): Promise<EvidenceRecordItem> {
    return this.request<EvidenceRecordItem>(`/api/evidence/${encodeURIComponent(evidenceId)}/appeal`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    });
  }

  public queryNormative(query: string): Promise<NormativeQueryResponse> {
    return this.request<NormativeQueryResponse>('/api/evidence/normative-query', {
      method: 'POST',
      body: JSON.stringify({ query, jurisdiction: 'cl', per_page: 5 }),
    });
  }

  public getProof(assignmentId: string): Promise<ProofSummaryItem> {
    return this.request<ProofSummaryItem>(`/api/proof/${encodeURIComponent(assignmentId)}`);
  }

  public getProofEvents(assignmentId: string): Promise<ProofEventsResponse> {
    return this.request<ProofEventsResponse>(`/api/proof/${encodeURIComponent(assignmentId)}/events`);
  }

  public recordProofEvent(
    assignmentId: string,
    payload: {
      kind: string;
      summary_version?: number;
      reason?: string;
      actorMode?: 'contractor' | 'worker';
      client_event_id?: string;
      occurred_at?: string;
    },
  ): Promise<ProofSummaryItem> {
    return this.request<ProofSummaryItem>(`/api/proof/${encodeURIComponent(assignmentId)}/event`, {
      method: 'POST',
      body: JSON.stringify({
        kind: payload.kind,
        summary_version: payload.summary_version,
        reason: payload.reason,
        occurred_at: payload.occurred_at,
        client_event_id: payload.client_event_id ?? crypto.randomUUID(),
      }),
    });
  }

  public correctProof(assignmentId: string, reason: string): Promise<ProofSummaryItem> {
    return this.request<ProofSummaryItem>(`/api/proof/${encodeURIComponent(assignmentId)}/correct`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    });
  }

  public getEvaluationQuestions(): Promise<EvaluationQuestionCatalogResponse> {
    return this.request<EvaluationQuestionCatalogResponse>('/api/agents/evaluations/questions');
  }

  public submitEvaluation(payload: {
    assignment_id: string;
    direction: 'WORKER_TO_CONTRACTOR' | 'CONTRACTOR_TO_WORKER';
    answers: Array<{ question: string; answer: string }>;
  }): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>('/api/evaluations', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  public getEvaluationAggregates(subjectId: string, minSample = 1): Promise<EvaluationAggregateResponse> {
    return this.request<EvaluationAggregateResponse>(
      `/api/evaluations/aggregates/${encodeURIComponent(subjectId)}?min_sample=${minSample}`,
    );
  }

  public getTrustCard(subjectType: string, subjectId: string): Promise<TrustCardResponse> {
    return this.request<TrustCardResponse>(
      `/api/trust-card/${encodeURIComponent(subjectType)}/${encodeURIComponent(subjectId)}?min_sample=1`,
    );
  }

  public interviewProfile(payload: {
    worker_id: string;
    message: string;
    language?: string;
    session_id?: string;
  }): Promise<ProfileInterviewResponse> {
    return this.request<ProfileInterviewResponse>('/api/agents/profile/interview', {
      method: 'POST',
      body: JSON.stringify({ ...payload, channel: 'web' }),
    });
  }

  public confirmProfile(sessionId: string, _workerId: string): Promise<ProfileConfirmResponse> {
    return this.request<ProfileConfirmResponse>(
      `/api/agents/profile/interview/${encodeURIComponent(sessionId)}/confirm`,
      {
        method: 'POST',
        // ProfileConfirmRequest es estricto: solo `confirm`; el trabajador sale de la sesión.
        body: JSON.stringify({ confirm: true }),
      },
    );
  }

  public parseFilterQuery(query: string, language = 'es'): Promise<FilterParseResponse> {
    return this.request<FilterParseResponse>('/api/agents/filter/parse', {
      method: 'POST',
      body: JSON.stringify({ query, language }),
    });
  }

  public createEnrichmentPlan(faenaId?: string): Promise<EnrichmentPlanResponse> {
    return this.request<EnrichmentPlanResponse>('/api/agents/enrichment/plan', {
      method: 'POST',
      body: JSON.stringify({ faena_id: faenaId ?? null }),
    });
  }

  public answerEnrichmentPlan(
    planId: string,
    payload: {
      worker_id: string;
      approve: boolean;
      skills_add?: string[];
      transport_add?: string[];
      available_next_days?: number;
      day_start_time?: string;
      day_end_time?: string;
      availability_windows?: Array<{ start_at: string; end_at: string }>;
    },
  ): Promise<EnrichmentAnswerResponse> {
    return this.request<EnrichmentAnswerResponse>(
      `/api/agents/enrichment/${encodeURIComponent(planId)}/answer`,
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
    );
  }

  public getLatestSimulation(): Promise<SimulationResponse> {
    return this.request<SimulationResponse>('/api/simulation/latest');
  }

  public runSimulation(replicates = 10): Promise<SimulationResponse> {
    return this.request<SimulationResponse>('/api/simulation/run', {
      method: 'POST',
      body: JSON.stringify({ replicates, seed: 20261206 }),
    });
  }

  public runJobsCycle(): Promise<JobsCycleResponse> {
    return this.request<JobsCycleResponse>('/api/jobs/run-cycle', {
      method: 'POST',
    });
  }

  public dispatchWhatsApp(): Promise<DispatchJobsResponse> {
    return this.request<DispatchJobsResponse>('/api/jobs/dispatch', {
      method: 'POST',
    });
  }

  public getMyPassport(): Promise<LaborPassport> {
    return this.request<LaborPassport>('/api/passport/me');
  }




  public getSkillsCatalog(): Promise<{ catalog: Array<{ code: string; label_es: string; label_ht: string }> }> {
    return this.request('/api/skills/catalog');
  }

  public updateMyPassportProfile(payload: PassportProfileUpdate): Promise<LaborPassport> {
    return this.request<LaborPassport>('/api/passport/me/profile', { method: 'PATCH', body: JSON.stringify(payload) });
  }

  public addPassportCompetency(payload: PassportCompetencyInput): Promise<LaborPassport> {
    return this.request<LaborPassport>('/api/passport/me/competencies', { method: 'POST', body: JSON.stringify(payload) });
  }


  public deletePassportCompetency(id: string): Promise<LaborPassport> {
    return this.request<LaborPassport>(`/api/passport/me/competencies/${encodeURIComponent(id)}`, { method: 'DELETE' });
  }

  public addPassportAvailability(payload: PassportAvailabilityInput): Promise<LaborPassport> {
    return this.request<LaborPassport>('/api/passport/me/availability', { method: 'POST', body: JSON.stringify(payload) });
  }

  public deletePassportAvailability(id: string): Promise<LaborPassport> {
    return this.request<LaborPassport>(`/api/passport/me/availability/${encodeURIComponent(id)}`, { method: 'DELETE' });
  }

  public createPassportShare(sections: string[], ttlHours = 72): Promise<PassportShareCreated> {
    return this.request<PassportShareCreated>('/api/passport/me/shares', {
      method: 'POST',
      body: JSON.stringify({ sections, ttl_hours: ttlHours }),
    });
  }

  public revokePassportShare(id: string): Promise<{ id: string; revoked_at: string }> {
    return this.request(`/api/passport/me/shares/${encodeURIComponent(id)}`, { method: 'DELETE' });
  }

  public getContractorWorkerPassport(workerId: string): Promise<ContractorWorkerPassport> {
    return this.request<ContractorWorkerPassport>(`/api/contractors/workers/${encodeURIComponent(workerId)}/passport`);
  }

  public rectifyEvaluation(
    id: string,
    answers: Array<{ question: string; answer: string }>,
    reason: string,
  ): Promise<Record<string, unknown>> {
    return this.request(`/api/evaluations/${encodeURIComponent(id)}/rectify`, {
      method: 'POST',
      body: JSON.stringify({ answers, reason }),
    });
  }

  public withdrawEvaluation(id: string, reason: string): Promise<Record<string, unknown>> {
    return this.request(`/api/evaluations/${encodeURIComponent(id)}/withdraw`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    });
  }

  public appealEvaluation(id: string, reason: string): Promise<Record<string, unknown>> {
    return this.request(`/api/evaluations/${encodeURIComponent(id)}/appeal`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    });
  }

  public listChatThreads(): Promise<{ threads: WebChatThreadSummary[]; voice_enabled: boolean }> {
    return this.request<{ threads: WebChatThreadSummary[]; voice_enabled: boolean }>(
      '/api/channel/chat/threads',
    );
  }

  public getChatMessages(workerId?: string): Promise<WebChatThreadResponse> {
    const query = workerId ? `?worker_id=${encodeURIComponent(workerId)}` : '';
    return this.request<WebChatThreadResponse>(`/api/channel/chat/messages${query}`);
  }

  public sendChatMessage(payload: {
    text: string;
    worker_id?: string;
    language?: 'es' | 'ht';
  }): Promise<WebChatThreadResponse> {
    return this.request<WebChatThreadResponse>('/api/channel/chat/messages', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  public async sendChatAudio(audioBlob: Blob, workerId?: string): Promise<WebChatThreadResponse> {
    const query = workerId ? `?worker_id=${encodeURIComponent(workerId)}` : '';
    const response = await fetch(`${this.baseUrl}/api/channel/chat/audio${query}`, {
      method: 'POST',
      credentials: 'same-origin',
      headers: {
        Accept: 'application/json',
        'Content-Type': audioBlob.type || 'audio/webm',
      },
      body: audioBlob,
    });
    if (!response.ok) {
      let envelope: ApiErrorEnvelope | null = null;
      try {
        envelope = (await response.json()) as ApiErrorEnvelope;
      } catch {
        // Fallback uniforme si no hay JSON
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
    return (await response.json()) as WebChatThreadResponse;
  }

  public getReady(): Promise<{ estado: string }> {
    return this.request<{ estado: string }>('/api/ready');
  }

  public createFaenaDraft(payload: FaenaCreatePayload): Promise<{ id: string; version: number }> {
    return this.request<{ id: string; version: number }>('/api/faenas', { method: 'POST', body: JSON.stringify(payload) });
  }

  public publishFaena(faenaId: string, expectedVersion: number): Promise<unknown> {
    return this.request(`/api/faenas/${encodeURIComponent(faenaId)}/publish`, {
      method: 'POST',
      body: JSON.stringify({ expected_version: expectedVersion }),
    });
  }

  public updateFaena(faenaId: string, payload: FaenaUpdatePayload): Promise<FaenaDetail> {
    return this.request(`/api/faenas/${encodeURIComponent(faenaId)}`, { method: 'PATCH', body: JSON.stringify(payload) });
  }

  public getPassportRevisions(): Promise<{ worker_id: string; revisions: PassportRevision[] }> {
    return this.request('/api/passport/me/revisions');
  }

  public getPassportOpportunities(): Promise<PassportOpportunities> {
    return this.request<PassportOpportunities>('/api/passport/me/opportunities');
  }

  public updatePassportCompetency(
    id: string,
    payload: PassportCompetencyInput & { expected_profile_version?: number },
  ): Promise<LaborPassport> {
    return this.request<LaborPassport>(`/api/passport/me/competencies/${encodeURIComponent(id)}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  }

  public linkCompetencyEvidence(id: string, evidenceId: string): Promise<LaborPassport> {
    return this.request<LaborPassport>(`/api/passport/me/competencies/${encodeURIComponent(id)}/evidence`, {
      method: 'POST',
      body: JSON.stringify({ evidence_id: evidenceId }),
    });
  }

  public unlinkCompetencyEvidence(id: string, evidenceId: string): Promise<LaborPassport> {
    return this.request<LaborPassport>(
      `/api/passport/me/competencies/${encodeURIComponent(id)}/evidence/${encodeURIComponent(evidenceId)}`,
      { method: 'DELETE' },
    );
  }

  public listPassportShares(): Promise<{ shares: PassportShareItem[] }> {
    return this.request('/api/passport/me/shares');
  }

  public createPassportShareFull(sections: string[], ttlHours: number): Promise<PassportShareItem> {
    return this.request<PassportShareItem>('/api/passport/me/shares', {
      method: 'POST',
      body: JSON.stringify({ sections, ttl_hours: ttlHours }),
    });
  }

  public getSharedPassport(token: string): Promise<SharedPassport> {
    return this.request<SharedPassport>(`/api/passport/shared/${encodeURIComponent(token)}`, { cache: 'no-store' });
  }

  public getProfileInterview(sessionId: string): Promise<ProfileInterviewResponse> {
    return this.request<ProfileInterviewResponse>(`/api/agents/profile/interview/${encodeURIComponent(sessionId)}`);
  }

  public cancelProfileInterview(sessionId: string): Promise<ProfileInterviewResponse> {
    return this.request<ProfileInterviewResponse>(
      `/api/agents/profile/interview/${encodeURIComponent(sessionId)}/cancel`,
      { method: 'POST', body: JSON.stringify({}) },
    );
  }

  public getEvaluationCatalog(): Promise<EvaluationCatalog> {
    return this.request<EvaluationCatalog>('/api/agents/evaluations/questions');
  }

  public parseEvaluation(payload: {
    assignment_id: string;
    direction: 'WORKER_TO_CONTRACTOR' | 'CONTRACTOR_TO_WORKER';
    text: string;
  }): Promise<EvaluationProposal> {
    return this.request<EvaluationProposal>('/api/agents/evaluations/parse', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  public correctEvidence(evidenceId: string, newSummary: string, reason: string): Promise<EvidenceRecordItem> {
    return this.request<EvidenceRecordItem>(`/api/evidence/${encodeURIComponent(evidenceId)}/correct`, {
      method: 'POST',
      body: JSON.stringify({ new_summary: newSummary, reason }),
    });
  }

  public reviewCompetency(workerId: string, competencyId: string, decision: string, reason: string): Promise<unknown> {
    return this.request(
      `/api/passport/workers/${encodeURIComponent(workerId)}/competencies/${encodeURIComponent(competencyId)}/review`,
      { method: 'POST', body: JSON.stringify({ decision, reason }) },
    );
  }

  public answerEnrichment(
    planId: string,
    payload: {
      worker_id: string;
      approve: boolean;
      skills_add?: string[];
      transport_add?: string[];
      availability_windows?: Array<{ start_at: string; end_at: string }>;
    },
  ): Promise<EnrichmentAnswerResponse> {
    return this.request<EnrichmentAnswerResponse>(`/api/agents/enrichment/${encodeURIComponent(planId)}/answer`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }
}
