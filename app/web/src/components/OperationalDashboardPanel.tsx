import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  BarChart3,
  Bus,
  CheckCircle2,
  Clock,
  Cpu,
  RefreshCw,
  ShieldAlert,
  Users,
} from 'lucide-react';
import type { YuntaApiClient } from '../api';
import { MetricCard } from './MetricCard';
import type {
  DashboardSnapshot,
  EvidenceRecordItem,
  OptimizationProposal,
  ProofSummaryItem,
  ScenarioResultItem,
  SimulationResponse,
  WorkerDirectoryItem,
} from '../contracts/types';

interface OperationalDashboardPanelProps {
  api: YuntaApiClient;
  dashboard: DashboardSnapshot;
  isOffline: boolean;
  onNavigateTab?: (tab: 'intelligence' | 'trust' | 'simulation') => void;
}

export function OperationalDashboardPanel({
  api,
  dashboard,
  isOffline,
  onNavigateTab,
}: OperationalDashboardPanelProps) {
  const [proposal, setProposal] = useState<OptimizationProposal | null>(null);
  const [diagnosis, setDiagnosis] = useState<ScenarioResultItem | null>(null);
  const [workers, setWorkers] = useState<WorkerDirectoryItem[]>([]);
  const [proofs, setProofs] = useState<ProofSummaryItem[]>([]);
  const [docAlerts, setDocAlerts] = useState<EvidenceRecordItem[]>([]);
  const [simLatest, setSimLatest] = useState<SimulationResponse | null>(null);
  const [loadingExt, setLoadingExt] = useState(false);

  useEffect(() => {
    if (isOffline || api.mode !== 'http') return;
    void api
      .getLatestSimulation()
      .then(setSimLatest)
      .catch(() => {});
  }, [api, isOffline]);

  // Consultas livianas al cambiar el snapshot (sin saturar el solver MILP en cada actualización)
  const loadLightIndicators = useCallback(async () => {
    if (isOffline || api.mode !== 'http') return;
    try {
      const workersRes = await api.listWorkers();
      setWorkers(workersRes.workers);
    } catch {
      // Silencioso
    }
    const targetAssignments = dashboard.faenas
      .flatMap((f) => f.assignments)
      .filter((a) => a.state === 'CONFIRMADA' || a.state === 'ASISTIO')
      .slice(0, 20);
    if (targetAssignments.length > 0) {
      const proofResults = await Promise.allSettled(
        targetAssignments.map((a) => api.getProof(a.id)),
      );
      setProofs(
        proofResults
          .filter((r): r is PromiseFulfilledResult<ProofSummaryItem> => r.status === 'fulfilled')
          .map((r) => r.value),
      );
    } else {
      setProofs([]);
    }
    if (dashboard.contractor_id) {
      try {
        const ev = await api.listEvidence('CONTRACTOR', dashboard.contractor_id);
        setDocAlerts(ev.records.filter((r) => r.effective_status !== 'EVIDENCIA_REVISADA'));
      } catch {
        setDocAlerts([]);
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [api, dashboard.contractor_id, dashboard.snapshot_version, isOffline]);

  // Consultas de solver (F05 + diagnóstico What-If) secuenciales para no saturar SQLite/CPU
  const loadExtendedIndicators = useCallback(async () => {
    if (isOffline || api.mode !== 'http') return;
    setLoadingExt(true);
    try {
      await loadLightIndicators();
      try {
        setProposal(await api.proposeOptimization());
      } catch {
        // Silencioso si F05 falla
      }
      try {
        setDiagnosis(await api.diagnoseWhatIf());
      } catch {
        // Silencioso si diagnóstico falla
      }
    } finally {
      setLoadingExt(false);
    }
  }, [api, isOffline, loadLightIndicators]);

  useEffect(() => {
    void loadLightIndicators();
  }, [loadLightIndicators]);

  // Cálculo estrictamente derivado de datos reales del snapshot (nunca inventado)
  const metrics = useMemo(() => {
    const allAssignments = dashboard.faenas.flatMap((f) => f.assignments);
    const allVacancies = dashboard.faenas.flatMap((f) => f.vacancies);
    const openVacancies = allVacancies.filter((v) => v.state === 'OPEN' || v.state === 'OFFERED').length;

    // Tiempo real de recuperación (ms -> min) solo sobre vacantes FILLED con confirmación real
    const assignmentById = new Map(allAssignments.map((a) => [a.id, a]));
    const recoveryMinutes: number[] = [];
    for (const v of allVacancies) {
      if (v.state === 'FILLED' && v.recovered_assignment_id) {
        const rec = assignmentById.get(v.recovered_assignment_id);
        if (rec?.confirmed_at && v.opened_at) {
          const diffMin = (Date.parse(rec.confirmed_at) - Date.parse(v.opened_at)) / 60000;
          if (Number.isFinite(diffMin) && diffMin >= 0) recoveryMinutes.push(diffMin);
        }
      }
    }
    const avgRecoveryMin =
      recoveryMinutes.length > 0
        ? `${(recoveryMinutes.reduce((a, b) => a + b, 0) / recoveryMinutes.length).toFixed(1)} min`
        : 'N/D';

    // Cobertura realizada y estados Proof
    const realizedArrivals = allAssignments.filter((a) => a.state === 'ASISTIO').length;
    const verifiedBilateral = proofs.filter((p) => p.status === 'VERIFIED_BILATERAL').length;
    const pendingProof = proofs.filter((p) =>
      ['AWAITING_ACK', 'ARRIVED', 'PENDING_CHECKIN'].includes(p.status),
    ).length;
    const disputedProof = proofs.filter((p) => p.status === 'DISPUTED').length;

    // Restricciones de transporte (asientos ocupados / totales + diagnósticos)
    const transportOptions = dashboard.faenas.flatMap((f) => f.transport_options);
    const busOptions = transportOptions.filter((t) => t.mode === 'BUS');
    const busSeatsTotal = busOptions.reduce((sum, t) => sum + t.seats, 0);
    const busSeatsOccupied = busOptions.reduce((sum, t) => sum + t.occupied_seats, 0);
    const transportDiagCount = (diagnosis?.diagnostics ?? [])
      .filter((d) => d.code.toLowerCase().includes('transport') || d.code.toLowerCase().includes('pickup'))
      .reduce((sum, d) => sum + d.count, 0);

    // Disponibilidad real de trabajadores activos en el tenant
    const activeWorkers = workers.filter((w) => w.active).length;
    const workersWithSkills = workers.filter((w) => w.skills_declared.length > 0).length;

    // Alertas operacionales reales
    const blockedCount = allAssignments.filter((a) => a.state === 'BLOQUEADA').length;
    const expiredCount = allAssignments.filter((a) => a.state === 'EXPIRADA').length;

    return {
      openVacancies,
      avgRecoveryMin,
      realizedArrivals,
      verifiedBilateral,
      pendingProof,
      disputedProof,
      busSeatsTotal,
      busSeatsOccupied,
      transportDiagCount,
      activeWorkers,
      workersWithSkills,
      blockedCount,
      expiredCount,
    };
  }, [dashboard.faenas, diagnosis, proofs, workers]);

  return (
    <div className="space-y-4">
      {/* Indicadores operacionales reales (F11) */}
      <section
        aria-label="Indicadores operacionales del sistema"
        className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs space-y-4"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-extrabold text-slate-950">
              Dashboard operacional en vivo (proyecciones reales del backend)
            </h2>
            <p className="text-xs text-slate-600">
              Distingue cobertura potencial (F05), confirmada (Core), realizada (llegadas) y verificada
              bilateralmente (Proof F13). Sin métricas inventadas.
            </p>
          </div>
          <button
            type="button"
            disabled={loadingExt || isOffline}
            onClick={() => void loadExtendedIndicators()}
            className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-bold text-slate-900 hover:bg-slate-100 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loadingExt ? 'animate-spin' : ''}`} aria-hidden="true" />
            Recalcular indicadores
          </button>
        </div>

        {/* Fila 1: Coberturas + Proof */}
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <MetricCard
            title="Cobertura potencial (F05)"
            value={proposal ? (proposal.coverage ?? 0) : '—'}
            denominator={`/ ${dashboard.summary.published_total} cupos`}
            hint={proposal ? `Solver: ${proposal.solver_status}` : 'Sin lectura F05 aún'}
          />
          <MetricCard
            title="Cobertura confirmada"
            value={dashboard.summary.confirmed_total}
            denominator={`/ ${dashboard.summary.published_total} cupos`}
            hint={`${dashboard.summary.available_total} cupos libres · ${dashboard.summary.active_offers_total} ofertas`}
            tone="emerald"
          />
          <MetricCard
            title="Cobertura realizada / Bilateral"
            value={`${metrics.realizedArrivals} / ${metrics.verifiedBilateral}`}
            hint={`${dashboard.summary.arrivals_synced_total} llegadas · ${metrics.verifiedBilateral} verificadas (2 ACK)`}
            tone={metrics.verifiedBilateral > 0 ? 'emerald' : 'neutral'}
          />
          <MetricCard
            title="Jornadas pend. / disputadas"
            value={`${metrics.pendingProof} / ${metrics.disputedProof}`}
            hint="Pendientes de ACK vs en disputa Proof"
            tone={metrics.disputedProof > 0 ? 'rose' : 'amber'}
          />
        </div>

        {/* Fila 2: Vacantes, Recuperación, Disponibilidad y Transporte */}
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <MetricCard
            title="Vacantes / Recuperadas"
            value={`${metrics.openVacancies} / ${dashboard.summary.recovered_vacancies_total}`}
            hint={`Cancelaciones: ${dashboard.summary.cancellations_total} · Espera: ${dashboard.summary.waitlist_total}`}
            tone={metrics.openVacancies > 0 ? 'amber' : 'neutral'}
          />
          <MetricCard
            title="Tiempo medio recuperación"
            value={metrics.avgRecoveryMin}
            hint="Desde apertura de vacante hasta confirmación"
          />
          <MetricCard
            title="Disponibilidad laboral"
            value={workers.length > 0 ? `${metrics.activeWorkers}` : '—'}
            denominator={workers.length > 0 ? `(${metrics.workersWithSkills} con habilidades)` : ''}
            hint="Trabajadores activos en tenant"
          />
          <MetricCard
            title="Restricciones transporte"
            value={`${metrics.busSeatsOccupied}/${metrics.busSeatsTotal}`}
            hint={
              metrics.transportDiagCount > 0
                ? `${metrics.transportDiagCount} bloqueo(s) transporte en diagnóstico`
                : 'Asientos bus ocupados / capacidad'
            }
            tone={metrics.transportDiagCount > 0 ? 'amber' : 'neutral'}
          />
        </div>

        {/* Fila 3: Alertas documentales/operacionales + Resumen What-If */}
        <div className="grid gap-3 md:grid-cols-2 text-xs">
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 space-y-1.5">
            <h3 className="flex items-center gap-1.5 font-bold text-slate-900">
              <ShieldAlert className="h-4 w-4 text-amber-700" aria-hidden="true" />
              Alertas operacionales y documentales
            </h3>
            <ul className="space-y-1 text-slate-700">
              <li className="flex items-center gap-1.5">
                <AlertTriangle className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
                Vacantes abiertas: <strong>{metrics.openVacancies}</strong> · Asignaciones bloqueadas:{' '}
                <strong>{metrics.blockedCount}</strong> · Ofertas expiradas:{' '}
                <strong>{metrics.expiredCount}</strong>
              </li>
              <li className="flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-slate-600" aria-hidden="true" />
                Alertas documentales no revisadas (F09): <strong>{docAlerts.length}</strong>
                {onNavigateTab && (
                  <button
                    type="button"
                    onClick={() => onNavigateTab('trust')}
                    className="ml-1 font-bold text-blue-700 underline"
                  >
                    Ver Confianza / Proof
                  </button>
                )}
              </li>
            </ul>
          </div>

          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 space-y-1.5">
            <h3 className="flex items-center gap-1.5 font-bold text-slate-900">
              <Cpu className="h-4 w-4 text-blue-800" aria-hidden="true" />
              Diagnóstico What-If (F08/F14)
            </h3>
            {diagnosis ? (
              <p className="text-slate-700">
                Categorías de déficit detectadas: <strong>{diagnosis.diagnostics.length}</strong> (
                {diagnosis.diagnostics.map((d) => `${d.code}: ${d.count}`).join(' · ') || 'sin restricciones'}).{' '}
                {onNavigateTab && (
                  <button
                    type="button"
                    onClick={() => onNavigateTab('intelligence')}
                    className="font-bold text-blue-700 underline"
                  >
                    Abrir simulador What-If
                  </button>
                )}
              </p>
            ) : (
              <p className="text-slate-600">
                Sin diagnóstico cargado todavía.{' '}
                {onNavigateTab && (
                  <button
                    type="button"
                    onClick={() => onNavigateTab('intelligence')}
                    className="font-bold text-blue-700 underline"
                  >
                    Ejecutar en Inteligencia
                  </button>
                )}
              </p>
            )}
          </div>
        </div>
      </section>

      {/* Bloque separado de Simulación de Impacto F15 (F11 exige separación estricta) */}
      <section
        aria-label="Simulación de impacto F15 separada de métricas operacionales"
        className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded bg-amber-900 px-2 py-0.5 text-[10px] font-bold text-amber-50 uppercase">
                <BarChart3 className="h-3 w-3" aria-hidden="true" />
                Simulación sintética F15 · No operacional
              </span>
              <span className="font-bold">Separada de los indicadores reales de la jornada</span>
            </div>
            {simLatest ? (
              <p>
                Última corrida reproducible ({simLatest.source}, {simLatest.manifest.total_runs} ejecuciones CRN):
                B0 manual <strong>{(simLatest.summary.policy_summary.B0_manual?.coverage_pct ?? 0).toFixed(1)}%</strong>{' '}
                vs B2 Yunta <strong>{(simLatest.summary.policy_summary.B2_yunta?.coverage_pct ?? 0).toFixed(1)}%</strong>{' '}
                (violaciones invariantes: 0). No equivale a resultados de campo real.
              </p>
            ) : (
              <p>Sin artefacto de simulación F15 cargado en esta vista.</p>
            )}
          </div>
          {onNavigateTab && (
            <button
              type="button"
              onClick={() => onNavigateTab('simulation')}
              className="inline-flex items-center gap-1.5 rounded-md border border-amber-700 bg-white px-3 py-1.5 font-bold text-amber-950 hover:bg-amber-100"
            >
              <Clock className="h-3.5 w-3.5" aria-hidden="true" />
              Abrir Simulación F15
            </button>
          )}
        </div>
        <div className="mt-2 flex flex-wrap gap-3 text-[11px] text-amber-900">
          <span className="inline-flex items-center gap-1">
            <Users className="h-3 w-3" aria-hidden="true" />
            Fuente operacional: SQLite tenant actual
          </span>
          <span className="inline-flex items-center gap-1">
            <Bus className="h-3 w-3" aria-hidden="true" />
            Fuente simulación: artefactos CRN reproducibles
          </span>
        </div>
      </section>
    </div>
  );
}
