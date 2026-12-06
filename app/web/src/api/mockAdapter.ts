import {
  YuntaApiError,
  type AcceptanceReceipt,
  type ArrivalSyncItemResult,
  type ArrivalSyncResponse,
  type AssignmentRecord,
  type AuthMeResponse,
  type AuthSessionResponse,
  type AuthUser,
  type CapabilitiesResponse,
  type DashboardSnapshot,
  type FaenaDetail,
  type HealthResponse,
  type LocalArrivalEvent,
  type OperationalEvent,
  type VacancyRecord,
  type WorkerAssignmentsResponse,
} from '../contracts/types';
import {
  createInitialCapabilities,
  createInitialDashboardSnapshot,
  DEMO_WORKERS,
} from '../fixtures/demoScenario';
import type {
  AcceptAssignmentPayload,
  CancelAssignmentPayload,
  DeclineAssignmentPayload,
  RecoverFaenaPayload,
  WaitlistOptInPayload,
  YuntaApiClient,
} from './client';

function clone<T>(value: T): T {
  return structuredClone(value);
}

function intervalsOverlap(s1: string, e1: string, s2: string, e2: string): boolean {
  return Date.parse(s1) < Date.parse(e2) && Date.parse(s2) < Date.parse(e1);
}

/**
 * Adaptador mock en memoria (fuera de React) con latencia simulada y reglas deterministas D1-D4/D18.
 * Nunca confirma de forma optimista ni reemplaza un backend real.
 */
export class MockYuntaApiClient implements YuntaApiClient {
  public readonly mode = 'mock' as const;
  private snapshot: DashboardSnapshot = createInitialDashboardSnapshot();
  private capabilities: CapabilitiesResponse = createInitialCapabilities();
  private eventSeq = 100;
  private idempotencyStore = new Map<string, { payloadHash: string; result: unknown }>();
  private processedArrivals = new Set<string>();
  private authUser: AuthUser = {
    username: 'contratista',
    display_name: 'Contratista demo (mock)',
    role: 'CONTRACTOR',
    actor_id: 'C01',
  };

  public async login(username: string, password: string): Promise<AuthSessionResponse> {
    await this.simulateLatency(120);
    if (!username.trim() || !password.trim()) {
      throw new YuntaApiError(401, {
        code: 'UNAUTHORIZED',
        message: 'Usuario o contraseña incorrectos',
        retryable: false,
      });
    }
    this.authUser = {
      ...this.authUser,
      username: username.trim(),
    };
    return {
      authenticated: true,
      user: this.authUser,
      expires_at: new Date(Date.now() + 7 * 24 * 3600 * 1000).toISOString(),
    };
  }

  public async logout(): Promise<void> {
    await this.simulateLatency(80);
  }

  public async me(): Promise<AuthMeResponse> {
    await this.simulateLatency(80);
    return {
      authenticated: true,
      user_id: 'usr-mock',
      username: this.authUser.username,
      display_name: this.authUser.display_name,
      tenant_id: 'T01',
      actor_type: this.authUser.role,
      actor_id: this.authUser.actor_id,
      role: this.authUser.role,
    };
  }

  private async simulateLatency(ms = 280): Promise<void> {
    await new Promise((resolve) => setTimeout(resolve, ms));
  }

  private nowIso(): string {
    return new Date().toISOString();
  }

  private appendEvent(
    type: string,
    aggregateId: string,
    aggregateVersion: number,
    actorType: 'CONTRACTOR' | 'WORKER' | 'SYSTEM',
    actorId: string,
    summary: string,
  ): void {
    this.eventSeq += 1;
    const now = this.nowIso();
    const evt: OperationalEvent = {
      event_id: `EVT-${this.eventSeq}`,
      type,
      schema_version: 1,
      aggregate_id: aggregateId,
      aggregate_version: aggregateVersion,
      occurred_at: now,
      recorded_at: now,
      actor: { type: actorType, id: actorId },
      provenance: 'synthetic',
      channel_mode: 'simulated',
      demo_run_id: this.snapshot.demo_run_id,
      summary,
    };
    this.snapshot.recent_events = [evt, ...this.snapshot.recent_events].slice(0, 40);
  }

  private recomputeServerProjections(): void {
    let publishedTotal = 0;
    let confirmedTotal = 0;
    let availableTotal = 0;
    let waitlistTotal = 0;
    let activeOffersTotal = 0;
    let cancellationsTotal = 0;
    let recoveredTotal = 0;
    let arrivalsSyncedTotal = 0;

    for (const faena of this.snapshot.faenas) {
      const confirmed = faena.assignments.filter(
        (a) => a.state === 'CONFIRMADA' || a.state === 'ASISTIO',
      ).length;
      const available = Math.max(0, faena.capacity - confirmed);
      const waitlist = faena.assignments.filter((a) => a.state === 'EN_ESPERA').length;
      const activeOffers = faena.assignments.filter((a) => a.state === 'OFERTA_ENVIADA').length;
      const cancellations = faena.assignments.filter((a) => a.state === 'CANCELADA').length;
      const recovered = faena.vacancies.filter((v) => v.state === 'FILLED').length;
      const arrivals = faena.assignments.filter((a) => a.state === 'ASISTIO').length;

      faena.confirmed_count = confirmed;
      faena.available_count = available;
      faena.waitlist_count = waitlist;
      faena.active_offers_count = activeOffers;
      faena.cancellations_count = cancellations;
      faena.recovered_vacancies_count = recovered;

      for (const transport of faena.transport_options) {
        if (transport.mode === 'BUS') {
          transport.occupied_seats = faena.assignments.filter(
            (a) =>
              (a.state === 'CONFIRMADA' || a.state === 'ASISTIO') &&
              a.transport_option_id === transport.id,
          ).length;
        }
      }

      publishedTotal += faena.capacity;
      confirmedTotal += confirmed;
      availableTotal += available;
      waitlistTotal += waitlist;
      activeOffersTotal += activeOffers;
      cancellationsTotal += cancellations;
      recoveredTotal += recovered;
      arrivalsSyncedTotal += arrivals;
    }

    this.snapshot.as_of = this.nowIso();
    this.snapshot.snapshot_version += 1;
    this.snapshot.summary = {
      published_total: publishedTotal,
      confirmed_total: confirmedTotal,
      available_total: availableTotal,
      waitlist_total: waitlistTotal,
      active_offers_total: activeOffersTotal,
      cancellations_total: cancellationsTotal,
      recovered_vacancies_total: recoveredTotal,
      arrivals_synced_total: arrivalsSyncedTotal,
    };
  }

  private findAssignment(assignmentId: string): {
    faena: FaenaDetail;
    assignment: AssignmentRecord;
  } {
    for (const faena of this.snapshot.faenas) {
      const assignment = faena.assignments.find((a) => a.id === assignmentId);
      if (assignment) {
        return { faena, assignment };
      }
    }
    throw new YuntaApiError(404, {
      code: 'ASSIGNMENT_NOT_FOUND',
      message: `No existe la asignación ${assignmentId}`,
      retryable: false,
    });
  }

  private checkIdempotency<T>(key: string, payload: unknown): T | null {
    const payloadHash = JSON.stringify(payload);
    const existing = this.idempotencyStore.get(key);
    if (!existing) {
      return null;
    }
    if (existing.payloadHash !== payloadHash) {
      throw new YuntaApiError(409, {
        code: 'IDEMPOTENCY_CONFLICT',
        message: 'La clave de idempotencia ya fue usada con otro payload.',
        retryable: false,
      });
    }
    return clone(existing.result as T);
  }

  private saveIdempotency(key: string, payload: unknown, result: unknown): void {
    this.idempotencyStore.set(key, {
      payloadHash: JSON.stringify(payload),
      result: clone(result),
    });
  }

  private dispatchSingleRecoveryOffer(faena: FaenaDetail, vacancy: VacancyRecord): boolean {
    const alreadyOffered = faena.vacancies.some((v) => v.state === 'OFFERED');
    if (alreadyOffered || faena.available_count <= 0) {
      return false;
    }

    // Orden D2: primero quienes dijeron SÍ sin cupo por hora de recepción, desempate por ID.
    const sortedWaitlist = [...faena.waitlist]
      .filter((w) => w.state === 'WAITING')
      .sort((a, b) => {
        const aTime = a.first_yes_received_at
          ? Date.parse(a.first_yes_received_at)
          : Number.POSITIVE_INFINITY;
        const bTime = b.first_yes_received_at
          ? Date.parse(b.first_yes_received_at)
          : Number.POSITIVE_INFINITY;
        const tDiff = aTime - bTime;
        if (tDiff !== 0) return tDiff;
        return a.tie_break_id.localeCompare(b.tie_break_id);
      });

    for (const candidate of sortedWaitlist) {
      const assignment = faena.assignments.find((a) => a.worker_id === candidate.worker_id);
      if (!assignment || assignment.state !== 'EN_ESPERA') continue;

      const hasOverlap = this.snapshot.faenas.some((other) => {
        if (other.id === faena.id) return false;
        const overlapsTime = intervalsOverlap(
          other.start_at,
          other.end_at,
          faena.start_at,
          faena.end_at,
        );
        if (!overlapsTime) return false;
        return other.assignments.some(
          (oa) =>
            oa.worker_id === candidate.worker_id &&
            (oa.state === 'CONFIRMADA' || oa.state === 'ASISTIO'),
        );
      });

      if (hasOverlap) {
        assignment.state = 'BLOQUEADA';
        assignment.reason_code = 'DOBLE_COMPROMISO';
        assignment.reason_label = 'Bloqueada por confirmación superpuesta en otra faena.';
        assignment.version += 1;
        candidate.state = 'FILLED_OTHER';
        continue;
      }

      const now = this.nowIso();
      const offerId = `OFR-REC-${++this.eventSeq}`;
      const expiresAt = new Date(Date.now() + faena.offer_ttl_minutes_demo * 60_000).toISOString();

      assignment.state = 'OFERTA_ENVIADA';
      assignment.reason_code = 'VACANCY_RECOVERY_OFFER';
      assignment.reason_label =
        'Vacante liberada: oferta de recuperación enviada. Requiere aceptación explícita (sin reserva automática).';
      assignment.version += 1;
      assignment.offer = {
        id: offerId,
        assignment_id: assignment.id,
        terms_version: faena.terms_version,
        vacancy_id: vacancy.id,
        prepared_at: now,
        sent_at: now,
        expires_at: expiresAt,
        state: 'SENT',
        delivery_state: 'DELIVERED',
        channel_mode: 'simulated',
      };

      candidate.state = 'OFFERED';
      candidate.current_offer_id = offerId;
      vacancy.state = 'OFFERED';

      this.appendEvent(
        'recovery.offered',
        vacancy.id,
        1,
        'SYSTEM',
        'CORE-RECOVERY',
        `Vacante ${vacancy.id} ofrecida a ${assignment.worker_alias} en Faena ${faena.code} (sin autoconfirmación).`,
      );
      return true;
    }
    return false;
  }

  public async getSalud(): Promise<HealthResponse> {
    await this.simulateLatency(100);
    return {
      estado: 'ok',
      version: '0.1.0-mock',
      modo_demo: true,
      fuente: 'mock-local',
    };
  }

  public async getCapabilities(): Promise<CapabilitiesResponse> {
    await this.simulateLatency(100);
    return clone(this.capabilities);
  }

  public async getDashboard(_date: string): Promise<DashboardSnapshot> {
    await this.simulateLatency(160);
    return clone(this.snapshot);
  }

  public async getFaenas(): Promise<FaenaDetail[]> {
    await this.simulateLatency(140);
    return clone(this.snapshot.faenas);
  }

  public async getFaena(faenaId: string): Promise<FaenaDetail> {
    await this.simulateLatency(120);
    const faena = this.snapshot.faenas.find((f) => f.id === faenaId);
    if (!faena) {
      throw new YuntaApiError(404, {
        code: 'FAENA_NOT_FOUND',
        message: `No existe la faena ${faenaId}`,
        retryable: false,
      });
    }
    return clone(faena);
  }

  public async getWorkerAssignments(workerId: string): Promise<WorkerAssignmentsResponse> {
    await this.simulateLatency(160);
    const worker = DEMO_WORKERS.find((w) => w.id === workerId);
    if (!worker) {
      throw new YuntaApiError(404, {
        code: 'WORKER_NOT_FOUND',
        message: `No existe el trabajador sintético ${workerId}`,
        retryable: false,
      });
    }

    const assignments: AssignmentRecord[] = [];
    for (const faena of this.snapshot.faenas) {
      for (const assignment of faena.assignments) {
        if (assignment.worker_id === workerId) {
          assignments.push(clone(assignment));
        }
      }
    }

    const hasConfirmed = assignments.some(
      (a) => a.state === 'CONFIRMADA' || a.state === 'ASISTIO',
    );
    const hasWaitOrOffer = assignments.some(
      (a) => a.state === 'EN_ESPERA' || a.state === 'OFERTA_ENVIADA',
    );

    const noTravelMessage = hasConfirmed
      ? 'Solo debes viajar a la faena donde apareces como CONFIRMADA. Si una faena dice EN ESPERA o OFERTA ENVIADA, no viajes por esa otra convocatoria.'
      : hasWaitOrOffer
        ? 'NO VIAJES todavía: no tienes un cupo confirmado en ninguna faena. Te avisaremos si se libera y confirmas una vacante.'
        : 'NO VIAJES: no tienes cupos confirmados ni ofertas activas vigentes.';

    return {
      as_of: this.snapshot.as_of,
      snapshot_version: this.snapshot.snapshot_version,
      provenance: 'synthetic',
      demo_run_id: this.snapshot.demo_run_id,
      worker: clone(worker),
      faenas: clone(this.snapshot.faenas),
      assignments,
      no_travel_notice: {
        active: !hasConfirmed,
        message: noTravelMessage,
      },
    };
  }

  public async offerAssignment(faenaId: string, workerId: string): Promise<void> {
    await this.simulateLatency(220);
    const faena = this.snapshot.faenas.find((item) => item.id === faenaId);
    if (!faena) {
      throw new YuntaApiError(404, {
        code: 'FAENA_NOT_FOUND',
        message: `No existe la faena ${faenaId}`,
        retryable: false,
      });
    }
    const worker = DEMO_WORKERS.find((item) => item.id === workerId);
    if (!worker) {
      throw new YuntaApiError(404, {
        code: 'WORKER_NOT_FOUND',
        message: `No existe el trabajador sintético ${workerId}`,
        retryable: false,
      });
    }
    const active = faena.assignments.find(
      (item) =>
        item.worker_id === workerId &&
        ['OFERTA_ENVIADA', 'EN_ESPERA', 'CONFIRMADA', 'ASISTIO'].includes(item.state),
    );
    if (active) {
      throw new YuntaApiError(409, {
        code: 'ACTIVE_ASSIGNMENT',
        message: `${worker.alias} ya tiene una asignación activa en Faena ${faena.code}.`,
        retryable: false,
      });
    }

    const now = this.nowIso();
    const offerId = `OFR-${faena.code}-${workerId}-${++this.eventSeq}`;
    const assignmentId = `ASG-${faena.code}-${workerId}-${this.eventSeq}`;
    const transport = faena.transport_options[0] ?? null;
    const assignment: AssignmentRecord = {
      id: assignmentId,
      faena_id: faena.id,
      faena_code: faena.code,
      worker_id: worker.id,
      worker_alias: worker.alias,
      state: 'OFERTA_ENVIADA',
      reason_code: null,
      reason_label: null,
      version: 1,
      terms_version: faena.terms_version,
      confirmed_at: null,
      cancelled_at: null,
      cancel_reason: null,
      acceptance_receipt_id: null,
      acceptance_receipt: null,
      transport_option_id: transport?.id ?? null,
      transport_label: transport
        ? `${transport.mode === 'BUS' ? 'Bus' : 'Movilización propia'} ${transport.pickup_zone}`
        : 'Sin transporte asignado',
      offer: {
        id: offerId,
        assignment_id: assignmentId,
        terms_version: faena.terms_version,
        vacancy_id: null,
        prepared_at: now,
        sent_at: now,
        expires_at: new Date(Date.now() + faena.offer_ttl_minutes_demo * 60_000).toISOString(),
        state: 'SENT',
        delivery_state: 'DELIVERED',
        channel_mode: 'simulated',
      },
      compatibility_explanation:
        'Oferta creada desde la vista contratista; no reserva cupo hasta aceptación (D1).',
    };
    faena.assignments.push(assignment);
    this.appendEvent(
      'assignment.offered',
      assignmentId,
      1,
      'CONTRACTOR',
      'CONTRATISTA-DEMO-01',
      `Oferta enviada a ${worker.alias} en Faena ${faena.code} (no reserva cupo).`,
    );
    this.recomputeServerProjections();
  }

  public async acceptAssignment(
    assignmentId: string,
    payload: AcceptAssignmentPayload,
  ): Promise<AssignmentRecord> {
    await this.simulateLatency(320);
    const replay = this.checkIdempotency<AssignmentRecord>(
      `accept:${assignmentId}:${payload.idempotency_key}`,
      payload,
    );
    if (replay) return replay;

    const { faena, assignment } = this.findAssignment(assignmentId);

    if (assignment.version !== payload.expected_version) {
      throw new YuntaApiError(409, {
        code: 'VERSION_CONFLICT',
        message: 'La asignación cambió en el servidor. Recarga antes de reintentar.',
        retryable: false,
      });
    }

    if (assignment.terms_version !== payload.terms_version) {
      throw new YuntaApiError(409, {
        code: 'TERMS_VERSION_MISMATCH',
        message: 'Las condiciones de la faena cambiaron; revisa la versión vigente.',
        retryable: false,
      });
    }

    if (assignment.state !== 'OFERTA_ENVIADA') {
      throw new YuntaApiError(409, {
        code: 'INVALID_STATE_TRANSITION',
        message: `No se puede aceptar desde el estado ${assignment.state}.`,
        retryable: false,
      });
    }

    // Check overlap (I2 / D18)
    const overlappingConfirmed = this.snapshot.faenas.find((other) => {
      if (other.id === faena.id) return false;
      if (!intervalsOverlap(other.start_at, other.end_at, faena.start_at, faena.end_at)) {
        return false;
      }
      return other.assignments.some(
        (oa) =>
          oa.worker_id === assignment.worker_id &&
          (oa.state === 'CONFIRMADA' || oa.state === 'ASISTIO'),
      );
    });

    if (overlappingConfirmed) {
      assignment.state = 'BLOQUEADA';
      assignment.reason_code = 'DOBLE_COMPROMISO';
      assignment.reason_label = `Bloqueada: ya tienes confirmación superpuesta en Faena ${overlappingConfirmed.code}.`;
      assignment.version += 1;
      if (assignment.offer) {
        assignment.offer.state = 'SUPERSEDED';
      }
      this.appendEvent(
        'assignment.blocked',
        assignment.id,
        assignment.version,
        'SYSTEM',
        'CORE-QUOTAS',
        `${assignment.worker_alias} bloqueado en Faena ${faena.code} por doble compromiso con Faena ${overlappingConfirmed.code}.`,
      );
      this.recomputeServerProjections();
      this.saveIdempotency(`accept:${assignmentId}:${payload.idempotency_key}`, payload, assignment);
      return clone(assignment);
    }

    // Check capacity (I1 / D1) -> if full, move to EN_ESPERA + "no viajes"
    if (faena.available_count <= 0) {
      const now = this.nowIso();
      assignment.state = 'EN_ESPERA';
      assignment.reason_code = 'CAPACITY_FULL';
      assignment.reason_label = 'Cupos completos: quedaste en lista de espera (NO VIAJES).';
      assignment.version += 1;
      if (assignment.offer) {
        assignment.offer.state = 'SUPERSEDED';
      }
      if (!faena.waitlist.some((w) => w.worker_id === assignment.worker_id && w.state === 'WAITING')) {
        faena.waitlist.push({
          id: `WL-${faena.code}-${assignment.worker_id}-${++this.eventSeq}`,
          worker_id: assignment.worker_id,
          worker_alias: assignment.worker_alias,
          faena_id: faena.id,
          first_yes_received_at: now,
          tie_break_id: assignment.worker_id,
          state: 'WAITING',
          current_offer_id: null,
        });
      }
      this.appendEvent(
        'assignment.waitlisted',
        assignment.id,
        assignment.version,
        'WORKER',
        assignment.worker_id,
        `${assignment.worker_alias} aceptó sin cupo en Faena ${faena.code} → EN_ESPERA (aviso NO VIAJES).`,
      );
      this.recomputeServerProjections();
      this.saveIdempotency(`accept:${assignmentId}:${payload.idempotency_key}`, payload, assignment);
      return clone(assignment);
    }

    // Atomic confirmation (I1/I3)
    const now = this.nowIso();
    const receiptId = `REC-${faena.code}-${assignment.worker_id}-${++this.eventSeq}`;
    const receipt: AcceptanceReceipt = {
      id: receiptId,
      assignment_id: assignment.id,
      offer_id: assignment.offer?.id ?? `OFR-${assignment.id}`,
      worker_id: assignment.worker_id,
      terms_version: assignment.terms_version,
      terms_hash: `sha256-demo-faena-${faena.code.toLowerCase()}-v${faena.terms_version}`,
      accepted_at: now,
      channel: 'simulated',
      operational_note: 'Comprobante operacional: no es contrato ni consentimiento legal.',
    };

    const recoveryVacancyId = assignment.offer?.vacancy_id ?? null;

    if (assignment.offer) {
      assignment.offer.state = 'ACCEPTED';
    }
    assignment.state = 'CONFIRMADA';
    assignment.reason_code = null;
    assignment.reason_label = null;
    assignment.confirmed_at = now;
    assignment.acceptance_receipt_id = receiptId;
    assignment.acceptance_receipt = receipt;
    assignment.version += 1;

    // Close waitlist entry if promoted from recovery
    const wl = faena.waitlist.find((w) => w.worker_id === assignment.worker_id);
    if (wl) {
      wl.state = 'PROMOTED';
    }

    if (recoveryVacancyId) {
      const vac = faena.vacancies.find((v) => v.id === recoveryVacancyId);
      if (vac && vac.state !== 'FILLED') {
        vac.state = 'FILLED';
        vac.recovered_assignment_id = assignment.id;
        this.appendEvent(
          'recovery.completed',
          vac.id,
          1,
          'WORKER',
          assignment.worker_id,
          `Vacante ${vac.id} recuperada con aceptación explícita de ${assignment.worker_alias} (${receiptId}).`,
        );
      }
    }

    this.appendEvent(
      'assignment.confirmed',
      assignment.id,
      assignment.version,
      'WORKER',
      assignment.worker_id,
      `${assignment.worker_alias} confirmó Faena ${faena.code} (recibo ${receiptId}).`,
    );

    // Block overlapping offers on other faenas for this worker (I2 / D18)
    for (const other of this.snapshot.faenas) {
      if (other.id === faena.id) continue;
      if (!intervalsOverlap(other.start_at, other.end_at, faena.start_at, faena.end_at)) {
        continue;
      }
      for (const otherAsg of other.assignments) {
        if (
          otherAsg.worker_id === assignment.worker_id &&
          (otherAsg.state === 'OFERTA_ENVIADA' || otherAsg.state === 'EN_ESPERA')
        ) {
          otherAsg.state = 'BLOQUEADA';
          otherAsg.reason_code = 'DOBLE_COMPROMISO';
          otherAsg.reason_label = `Bloqueada por confirmación superpuesta en Faena ${faena.code}.`;
          otherAsg.version += 1;
          if (otherAsg.offer && otherAsg.offer.state === 'SENT') {
            otherAsg.offer.state = 'SUPERSEDED';
          }
          for (const wlEntry of other.waitlist) {
            if (wlEntry.worker_id === assignment.worker_id && wlEntry.state === 'WAITING') {
              wlEntry.state = 'FILLED_OTHER';
            }
          }
          this.appendEvent(
            'assignment.blocked',
            otherAsg.id,
            otherAsg.version,
            'SYSTEM',
            'CORE-QUOTAS',
            `Oferta en Faena ${other.code} de ${assignment.worker_alias} bloqueada (DOBLE_COMPROMISO).`,
          );
        }
      }
    }

    this.recomputeServerProjections();
    this.saveIdempotency(`accept:${assignmentId}:${payload.idempotency_key}`, payload, assignment);
    return clone(assignment);
  }

  public async declineAssignment(
    assignmentId: string,
    payload: DeclineAssignmentPayload,
  ): Promise<AssignmentRecord> {
    await this.simulateLatency(260);
    const replay = this.checkIdempotency<AssignmentRecord>(
      `decline:${assignmentId}:${payload.idempotency_key}`,
      payload,
    );
    if (replay) return replay;

    const { faena, assignment } = this.findAssignment(assignmentId);
    if (assignment.version !== payload.expected_version) {
      throw new YuntaApiError(409, {
        code: 'VERSION_CONFLICT',
        message: 'La asignación cambió en el servidor. Recarga antes de continuar.',
        retryable: false,
      });
    }
    if (assignment.state !== 'OFERTA_ENVIADA' && assignment.state !== 'EN_ESPERA') {
      throw new YuntaApiError(409, {
        code: 'INVALID_STATE_TRANSITION',
        message: `No se puede rechazar desde ${assignment.state}.`,
        retryable: false,
      });
    }

    const recoveryVacancyId = assignment.offer?.vacancy_id ?? null;
    assignment.state = 'RECHAZADA';
    assignment.reason_code = 'WORKER_DECLINED';
    assignment.reason_label = payload.reason?.trim() || 'El trabajador declinó la oferta explícitamente.';
    assignment.version += 1;
    if (assignment.offer) {
      assignment.offer.state = 'DECLINED';
    }

    this.appendEvent(
      'assignment.declined',
      assignment.id,
      assignment.version,
      'WORKER',
      assignment.worker_id,
      `${assignment.worker_alias} declinó la convocatoria en Faena ${faena.code}.`,
    );

    if (recoveryVacancyId) {
      const vac = faena.vacancies.find((v) => v.id === recoveryVacancyId);
      if (vac && vac.state === 'OFFERED') {
        vac.state = 'OPEN';
        this.recomputeServerProjections();
        this.dispatchSingleRecoveryOffer(faena, vac);
      }
    }

    this.recomputeServerProjections();
    this.saveIdempotency(`decline:${assignmentId}:${payload.idempotency_key}`, payload, assignment);
    return clone(assignment);
  }

  public async cancelAssignment(
    assignmentId: string,
    payload: CancelAssignmentPayload,
  ): Promise<AssignmentRecord> {
    await this.simulateLatency(320);
    const replay = this.checkIdempotency<AssignmentRecord>(
      `cancel:${assignmentId}:${payload.idempotency_key}`,
      payload,
    );
    if (replay) return replay;

    const { faena, assignment } = this.findAssignment(assignmentId);
    if (assignment.version !== payload.expected_version) {
      throw new YuntaApiError(409, {
        code: 'VERSION_CONFLICT',
        message: 'La asignación cambió en el servidor. Recarga antes de cancelar.',
        retryable: false,
      });
    }
    if (assignment.state !== 'CONFIRMADA') {
      throw new YuntaApiError(409, {
        code: 'INVALID_STATE_TRANSITION',
        message: `Solo una asignación CONFIRMADA puede cancelarse (actual: ${assignment.state}).`,
        retryable: false,
      });
    }
    if (payload.actor_role === 'CONTRACTOR' && !payload.reason.trim()) {
      throw new YuntaApiError(422, {
        code: 'REASON_REQUIRED',
        message: 'El contratista debe registrar un motivo obligatorio para cancelar.',
        retryable: false,
      });
    }
    if (payload.actor_role === 'WORKER' && payload.explicit_confirmation !== 'SI CANCELO') {
      throw new YuntaApiError(422, {
        code: 'CONFIRMATION_TEXT_REQUIRED',
        message: 'Se requiere confirmación explícita "SI CANCELO".',
        retryable: false,
      });
    }

    const now = this.nowIso();
    assignment.state = 'CANCELADA';
    assignment.cancelled_at = now;
    assignment.cancel_reason = payload.reason.trim();
    assignment.reason_code =
      payload.actor_role === 'CONTRACTOR' ? 'CONTRACTOR_CANCELLED' : 'WORKER_CANCELLED';
    assignment.reason_label = `Cancelada (${payload.actor_role === 'CONTRACTOR' ? 'contratista' : 'trabajador'}): ${assignment.cancel_reason}`;
    assignment.version += 1;

    const vacancy: VacancyRecord = {
      id: `VAC-${faena.code}-${++this.eventSeq}`,
      faena_id: faena.id,
      cancelled_assignment_id: assignment.id,
      opened_at: now,
      cutoff_at: new Date(
        Date.parse(faena.start_at) - faena.travel_cutoff_minutes_demo * 60_000,
      ).toISOString(),
      state: 'OPEN',
      recovered_assignment_id: null,
      reason: assignment.cancel_reason,
    };
    faena.vacancies.push(vacancy);

    this.appendEvent(
      'assignment.cancelled',
      assignment.id,
      assignment.version,
      payload.actor_role,
      payload.actor_role === 'CONTRACTOR' ? this.snapshot.contractor_id : assignment.worker_id,
      `${assignment.worker_alias} cancelado en Faena ${faena.code} (${assignment.cancel_reason}). Vacante ${vacancy.id} abierta.`,
    );

    this.recomputeServerProjections();
    this.dispatchSingleRecoveryOffer(faena, vacancy);
    this.recomputeServerProjections();

    this.saveIdempotency(`cancel:${assignmentId}:${payload.idempotency_key}`, payload, assignment);
    return clone(assignment);
  }

  public async joinWaitlist(
    assignmentId: string,
    payload: WaitlistOptInPayload,
  ): Promise<AssignmentRecord> {
    await this.simulateLatency(260);
    const replay = this.checkIdempotency<AssignmentRecord>(
      `waitlist:${assignmentId}:${payload.idempotency_key}`,
      payload,
    );
    if (replay) return replay;

    const { faena, assignment } = this.findAssignment(assignmentId);
    if (assignment.version !== payload.expected_version) {
      throw new YuntaApiError(409, {
        code: 'VERSION_CONFLICT',
        message: 'La asignación cambió en el servidor.',
        retryable: false,
      });
    }

    const now = this.nowIso();
    assignment.state = 'EN_ESPERA';
    assignment.reason_code = 'USER_WAITLIST_OPTIN';
    assignment.reason_label = 'En lista de espera (NO VIAJES hasta recibir confirmación).';
    assignment.version += 1;

    if (!faena.waitlist.some((w) => w.worker_id === assignment.worker_id && w.state === 'WAITING')) {
      faena.waitlist.push({
        id: `WL-${faena.code}-${assignment.worker_id}-${++this.eventSeq}`,
        worker_id: assignment.worker_id,
        worker_alias: assignment.worker_alias,
        faena_id: faena.id,
        first_yes_received_at: now,
        tie_break_id: assignment.worker_id,
        state: 'WAITING',
        current_offer_id: null,
      });
    }

    this.appendEvent(
      'assignment.waitlisted',
      assignment.id,
      assignment.version,
      'WORKER',
      assignment.worker_id,
      `${assignment.worker_alias} ingresó voluntariamente a lista de espera en Faena ${faena.code}.`,
    );

    this.recomputeServerProjections();
    this.saveIdempotency(`waitlist:${assignmentId}:${payload.idempotency_key}`, payload, assignment);
    return clone(assignment);
  }

  public async recoverFaena(faenaId: string, payload: RecoverFaenaPayload): Promise<FaenaDetail> {
    await this.simulateLatency(280);
    const replay = this.checkIdempotency<FaenaDetail>(
      `recover:${faenaId}:${payload.idempotency_key}`,
      payload,
    );
    if (replay) return replay;

    const faena = this.snapshot.faenas.find((f) => f.id === faenaId);
    if (!faena) {
      throw new YuntaApiError(404, {
        code: 'FAENA_NOT_FOUND',
        message: `No existe la faena ${faenaId}`,
        retryable: false,
      });
    }

    const openVacancy = faena.vacancies.find((v) => v.state === 'OPEN');
    if (openVacancy) {
      this.dispatchSingleRecoveryOffer(faena, openVacancy);
      this.recomputeServerProjections();
    }

    this.saveIdempotency(`recover:${faenaId}:${payload.idempotency_key}`, payload, faena);
    return clone(faena);
  }

  public async syncArrivals(
    events: LocalArrivalEvent[],
    _idempotencyKey: string,
  ): Promise<ArrivalSyncResponse> {
    await this.simulateLatency(340);
    const results: ArrivalSyncItemResult[] = [];

    for (const item of events) {
      if (item.demo_run_id !== this.snapshot.demo_run_id) {
        results.push({
          local_id: item.local_id,
          assignment_id: item.assignment_id,
          status: 'CONFLICT',
          server_recorded_at: null,
          current_state: null,
          current_version: null,
          message: `Época de demo distinta (${item.demo_run_id} vs ${this.snapshot.demo_run_id}). Se conserva conflicto sin contaminar fixture.`,
        });
        continue;
      }

      let found: { faena: FaenaDetail; assignment: AssignmentRecord };
      try {
        found = this.findAssignment(item.assignment_id);
      } catch {
        results.push({
          local_id: item.local_id,
          assignment_id: item.assignment_id,
          status: 'FAILED',
          server_recorded_at: null,
          current_state: null,
          current_version: null,
          message: `Asignación ${item.assignment_id} no encontrada en el servidor; evento aislado sin abortar el lote.`,
        });
        continue;
      }

      if (this.processedArrivals.has(item.local_id)) {
        results.push({
          local_id: item.local_id,
          assignment_id: item.assignment_id,
          status: 'SYNCED',
          server_recorded_at: found.assignment.confirmed_at ?? this.nowIso(),
          current_state: found.assignment.state,
          current_version: found.assignment.version,
          message: 'Replay idempotente: llegada ya registrada previamente sin duplicar.',
        });
        continue;
      }

      const { faena, assignment } = found;

      // Si fue cancelada mientras el encargado estaba offline -> 409 CONFLICT (no resucitar)
      if (assignment.state === 'CANCELADA' || assignment.state !== 'CONFIRMADA') {
        if (assignment.state === 'ASISTIO') {
          results.push({
            local_id: item.local_id,
            assignment_id: item.assignment_id,
            status: 'SYNCED',
            server_recorded_at: this.nowIso(),
            current_state: assignment.state,
            current_version: assignment.version,
            message: 'Ya figuraba como ASISTIO en el servidor.',
          });
        } else {
          results.push({
            local_id: item.local_id,
            assignment_id: item.assignment_id,
            status: 'CONFLICT',
            server_recorded_at: null,
            current_state: assignment.state,
            current_version: assignment.version,
            message: `Conflicto: la asignación está ${assignment.state} en el servidor. No se sobrescribe; requiere revisión humana.`,
          });
        }
        continue;
      }

      const recordedAt = this.nowIso();
      this.processedArrivals.add(item.local_id);
      assignment.state = 'ASISTIO';
      assignment.version += 1;

      this.appendEvent(
        'arrival.synced',
        assignment.id,
        assignment.version,
        'CONTRACTOR',
        'TERRENO-ENCARGADO',
        `Llegada de ${assignment.worker_alias} en Faena ${faena.code} sincronizada (local_id ${item.local_id.slice(0, 8)}).`,
      );

      results.push({
        local_id: item.local_id,
        assignment_id: item.assignment_id,
        status: 'SYNCED',
        server_recorded_at: recordedAt,
        current_state: assignment.state,
        current_version: assignment.version,
        message: 'Llegada recibida y persistida una sola vez.',
      });
    }

    this.recomputeServerProjections();
    return {
      as_of: this.snapshot.as_of,
      demo_run_id: this.snapshot.demo_run_id,
      results,
    };
  }

  public async resetLocalMockFixtures(): Promise<DashboardSnapshot> {
    await this.simulateLatency(180);
    this.snapshot = createInitialDashboardSnapshot();
    this.capabilities = createInitialCapabilities();
    this.eventSeq = 100;
    this.idempotencyStore.clear();
    this.processedArrivals.clear();
    return clone(this.snapshot);
  }
}
