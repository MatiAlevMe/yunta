import {
  YuntaApiError,
  type ContinuityResponse,
  type CoreCapabilitiesDetail,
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
  type ContractorWorkerPassport,
  type JobsCycleResponse,
  type LaborPassport,
  type PassportAvailabilityInput,
  type PassportCompetencyInput,
  type PassportProfileUpdate,
  type PassportShareCreated,
  type NormativeQueryResponse,
  type OpportunityCostResult,
  type OptimizationProposal,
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
  type WorkerDirectoryItem,
} from '../contracts/types';

function mockDisabled(): never {
  throw new YuntaApiError(503, {
    code: 'MOCK_MODE_LIMITED',
    message: 'En modo mock local este endpoint requiere backend HTTP real (`VITE_API_MODE=http`).',
    retryable: false,
  });
}

export class MockExtensionsBase {
  protected idempotencyStore = new Map<string, { payloadHash: string; result: unknown }>();

  protected cloneValue<T>(value: T): T {
    return structuredClone(value);
  }

  protected async simulateLatency(ms = 280): Promise<void> {
    await new Promise((resolve) => setTimeout(resolve, ms));
  }

  protected nowIso(): string {
    return new Date().toISOString();
  }

  protected checkIdempotency<T>(key: string, payload: unknown): T | null {
    const payloadHash = JSON.stringify(payload);
    const existing = this.idempotencyStore.get(key);
    if (!existing) return null;
    if (existing.payloadHash !== payloadHash) {
      throw new YuntaApiError(409, {
        code: 'IDEMPOTENCY_CONFLICT',
        message: 'La clave de idempotencia ya fue usada con otro payload.',
        retryable: false,
      });
    }
    return this.cloneValue(existing.result as T);
  }

  protected saveIdempotency(key: string, payload: unknown, result: unknown): void {
    this.idempotencyStore.set(key, {
      payloadHash: JSON.stringify(payload),
      result: this.cloneValue(result),
    });
  }

  public async getCoreCapabilities(): Promise<CoreCapabilitiesDetail> {
    return {
      capabilities: { optimizer: false, source: false, profile_agent: false },
      future_functions: [],
      feature_flags: {
        optimized_waves_enabled: false,
        what_if_apply_enabled: false,
        llm_enabled: false,
        background_jobs_enabled: false,
        croma_enabled: false,
      },
      engines: {},
    };
  }
  public async listWorkers(): Promise<{ workers: WorkerDirectoryItem[] }> {
    return { workers: [] };
  }
  public async createAndPublishFaena(_payload: FaenaCreatePayload): Promise<FaenaDetail> {
    return mockDisabled();
  }
  public async applyToFaena(): Promise<Record<string, unknown>> {
    return mockDisabled();
  }
  public async offerBatchFifo(): Promise<DispatchProposalResult> {
    return mockDisabled();
  }
  public async downloadRosterCsv(): Promise<void> {
    mockDisabled();
  }
  public async proposeOptimization(): Promise<OptimizationProposal> {
    return mockDisabled();
  }
  public async getOpportunityCost(): Promise<OpportunityCostResult> {
    return mockDisabled();
  }
  public async dispatchOptimizationProposal(): Promise<DispatchProposalResult> {
    return mockDisabled();
  }
  public async getRecoveryPlan(): Promise<RecoveryPlanResponse> {
    return mockDisabled();
  }
  public async getWorkerContinuity(workerId: string): Promise<ContinuityResponse> {
    return { tenant_id: 'T01', worker_id: workerId, as_of: new Date().toISOString(), continuity: [] };
  }
  public async diagnoseWhatIf(): Promise<ScenarioResultItem> {
    return mockDisabled();
  }
  public async simulateScenario(): Promise<ScenarioResultItem> {
    return mockDisabled();
  }
  public async compareScenarios(): Promise<ScenarioCompareResponse> {
    return mockDisabled();
  }
  public async evaluateEconomics(): Promise<EconomicsResult> {
    return mockDisabled();
  }
  public async applyScenario(): Promise<ScenarioApplyResponse> {
    return mockDisabled();
  }
  public async listEvidence(): Promise<{ records: EvidenceRecordItem[] }> {
    return { records: [] };
  }
  public async createEvidence(): Promise<EvidenceRecordItem> {
    return mockDisabled();
  }
  public async appealEvidence(): Promise<EvidenceRecordItem> {
    return mockDisabled();
  }
  public async queryNormative(): Promise<NormativeQueryResponse> {
    return mockDisabled();
  }
  public async getProof(): Promise<ProofSummaryItem> {
    return mockDisabled();
  }
  public async getProofEvents(): Promise<ProofEventsResponse> {
    return mockDisabled();
  }
  public async recordProofEvent(): Promise<ProofSummaryItem> {
    return mockDisabled();
  }
  public async correctProof(): Promise<ProofSummaryItem> {
    return mockDisabled();
  }
  public async submitEvaluation(): Promise<Record<string, unknown>> {
    return mockDisabled();
  }
  public async getEvaluationAggregates(subjectId: string): Promise<EvaluationAggregateResponse> {
    return { subject_id: subjectId, min_sample: 1, aggregates: [] };
  }
  public async getTrustCard(): Promise<TrustCardResponse> {
    return mockDisabled();
  }
  public async interviewProfile(): Promise<ProfileInterviewResponse> {
    return mockDisabled();
  }
  public async confirmProfile(): Promise<ProfileConfirmResponse> {
    return mockDisabled();
  }
  public async parseFilterQuery(): Promise<FilterParseResponse> {
    return mockDisabled();
  }
  public async createEnrichmentPlan(): Promise<EnrichmentPlanResponse> {
    return mockDisabled();
  }
  public async answerEnrichmentPlan(): Promise<EnrichmentAnswerResponse> {
    return mockDisabled();
  }
  public async getLatestSimulation(): Promise<SimulationResponse> {
    return mockDisabled();
  }
  public async runSimulation(): Promise<SimulationResponse> {
    return mockDisabled();
  }
  public async runJobsCycle(): Promise<JobsCycleResponse> {
    return { expired_offers: 0, faenas_checked: 0, recovered_vacancies: [], outbox: {} };
  }
  public async createWorker(): Promise<WorkerDirectoryItem> {
    return mockDisabled();
  }
  public async getEvaluationQuestions(): Promise<EvaluationQuestionCatalogResponse> {
    return mockDisabled();
  }
  public async getMyPassport(): Promise<LaborPassport> {
    return mockDisabled();
  }
  public async getSkillsCatalog(): Promise<{ catalog: Array<{ code: string; label_es: string; label_ht: string }> }> {
    return { catalog: [] };
  }
  public async updateMyPassportProfile(_p: PassportProfileUpdate): Promise<LaborPassport> {
    return mockDisabled();
  }
  public async addPassportCompetency(_p: PassportCompetencyInput): Promise<LaborPassport> {
    return mockDisabled();
  }
  public async deletePassportCompetency(_id: string): Promise<LaborPassport> {
    return mockDisabled();
  }
  public async addPassportAvailability(_p: PassportAvailabilityInput): Promise<LaborPassport> {
    return mockDisabled();
  }
  public async deletePassportAvailability(_id: string): Promise<LaborPassport> {
    return mockDisabled();
  }
  public async createPassportShare(): Promise<PassportShareCreated> {
    return mockDisabled();
  }
  public async revokePassportShare(): Promise<{ id: string; revoked_at: string }> {
    return mockDisabled();
  }
  public async getContractorWorkerPassport(_w: string): Promise<ContractorWorkerPassport> {
    return mockDisabled();
  }
  public async rectifyEvaluation(): Promise<Record<string, unknown>> {
    return mockDisabled();
  }
  public async withdrawEvaluation(): Promise<Record<string, unknown>> {
    return mockDisabled();
  }
  public async appealEvaluation(): Promise<Record<string, unknown>> {
    return mockDisabled();
  }
  public async listChatThreads(): Promise<{ threads: WebChatThreadSummary[]; voice_enabled: boolean }> {
    return { threads: [], voice_enabled: false };
  }
  public async getChatMessages(): Promise<WebChatThreadResponse> {
    return mockDisabled();
  }
  public async sendChatMessage(): Promise<WebChatThreadResponse> {
    return mockDisabled();
  }
  public async sendChatAudio(): Promise<WebChatThreadResponse> {
    return mockDisabled();
  }
  // Capacidades V4: requieren backend HTTP; en mock no se simula éxito.
  public async getReady(): Promise<never> {
    return mockDisabled();
  }
  public async createFaenaDraft(): Promise<never> {
    return mockDisabled();
  }
  public async publishFaena(): Promise<never> {
    return mockDisabled();
  }
  public async updateFaena(): Promise<never> {
    return mockDisabled();
  }
  public async getPassportRevisions(): Promise<never> {
    return mockDisabled();
  }
  public async getPassportOpportunities(): Promise<never> {
    return mockDisabled();
  }
  public async updatePassportCompetency(): Promise<never> {
    return mockDisabled();
  }
  public async linkCompetencyEvidence(): Promise<never> {
    return mockDisabled();
  }
  public async unlinkCompetencyEvidence(): Promise<never> {
    return mockDisabled();
  }
  public async listPassportShares(): Promise<never> {
    return mockDisabled();
  }
  public async createPassportShareFull(): Promise<never> {
    return mockDisabled();
  }
  public async getSharedPassport(): Promise<never> {
    return mockDisabled();
  }
  public async getProfileInterview(): Promise<never> {
    return mockDisabled();
  }
  public async cancelProfileInterview(): Promise<never> {
    return mockDisabled();
  }
  public async getEvaluationCatalog(): Promise<never> {
    return mockDisabled();
  }
  public async parseEvaluation(): Promise<never> {
    return mockDisabled();
  }
  public async correctEvidence(): Promise<never> {
    return mockDisabled();
  }
  public async reviewCompetency(): Promise<never> {
    return mockDisabled();
  }
  public async answerEnrichment(): Promise<never> {
    return mockDisabled();
  }
}
