import { useEffect, useState } from 'react';
import {
  Activity,
  ArrowUpRight,
  Cpu,
  DollarSign,
  Layers,
  Play,
  RefreshCw,
  Scale,
  Sparkles,
} from 'lucide-react';
import { ErrorBanner } from '../components/ErrorBanner';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type CoreCapabilitiesDetail,
  type DashboardSnapshot,
  type DispatchProposalResult,
  type EconomicsResult,
  type EnrichmentAnswerResponse,
  type EnrichmentPlanResponse,
  type OpportunityCostResult,
  type OptimizationProposal,
  type ScenarioApplyResponse,
  type ScenarioCompareResponse,
  type ScenarioResultItem,
} from '../contracts/types';

interface IntelligenceViewProps {
  api: import('../api/client').YuntaApiClient;
  dashboard: DashboardSnapshot;
  isOffline: boolean;
  onMutated: () => Promise<void>;
}

export function IntelligenceView({
  api,
  dashboard,
  isOffline,
  onMutated,
}: IntelligenceViewProps) {
  const [coreCaps, setCoreCaps] = useState<CoreCapabilitiesDetail | null>(null);
  const [proposal, setProposal] = useState<OptimizationProposal | null>(null);
  const [oppCost, setOppCost] = useState<OpportunityCostResult | null>(null);
  const [dispatchRes, setDispatchRes] = useState<DispatchProposalResult | null>(null);
  const [diagnosis, setDiagnosis] = useState<ScenarioResultItem | null>(null);
  const [scenario, setScenario] = useState<ScenarioResultItem | null>(null);
  const [comparison, setComparison] = useState<ScenarioCompareResponse | null>(null);
  const [economics, setEconomics] = useState<EconomicsResult | null>(null);
  const [applyRes, setApplyRes] = useState<ScenarioApplyResponse | null>(null);
  const [enrichment, setEnrichment] = useState<EnrichmentPlanResponse | null>(null);
  const [enrichmentRes, setEnrichmentRes] = useState<EnrichmentAnswerResponse | null>(null);

  const [approveWave, setApproveWave] = useState(false);
  const [extraSeats, setExtraSeats] = useState(2);
  const [pickupCost, setPickupCost] = useState(15000);
  const [marginPerJourney, setMarginPerJourney] = useState(24000);
  const [realizationBps, setRealizationBps] = useState(8000);
  const [approveApply, setApproveApply] = useState(false);
  const [enrStartTime, setEnrStartTime] = useState('08:00');
  const [enrEndTime, setEnrEndTime] = useState('17:00');
  const [busy, setBusy] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);

  useEffect(() => {
    void api
      .getCoreCapabilities()
      .then(setCoreCaps)
      .catch(() => {
        // Silencioso en modo mock limitado
      });
  }, [api]);

  const runAction = async (key: string, fn: () => Promise<void>) => {
    if (isOffline) {
      setError('Sin conexión: los motores prescriptivos requieren comunicación con el servidor.');
      return;
    }
    setBusy(key);
    setError(null);
    setNotice(null);
    try {
      await fn();
    } catch (err) {
      setError(err instanceof YuntaApiError ? err.detail : 'Error al ejecutar motor.');
    } finally {
      setBusy(null);
    }
  };

  const handlePropose = () =>
    runAction('propose', async () => {
      const res = await api.proposeOptimization();
      setProposal(res);
      setNotice(`Propuesta YOE calculada (${res.solver_status}, cobertura=${res.coverage ?? 0}).`);
    });

  const handleOpportunityCost = (optionId: string) =>
    runAction(`opp-${optionId}`, async () => {
      const res = await api.getOpportunityCost(optionId);
      setOppCost(res);
    });

  const handleDispatch = (fallbackToFifo: boolean) =>
    runAction('dispatch', async () => {
      if (!proposal) return;
      const res = await api.dispatchOptimizationProposal({
        expected_snapshot_hash: proposal.snapshot_hash,
        approve: approveWave,
        fallback_to_fifo: fallbackToFifo,
      });
      setDispatchRes(res);
      setNotice(`Convocatoria ejecutada (${res.mode}): ${res.dispatched.length} oferta(s) enviada(s).`);
      await onMutated();
    });

  const handleDiagnoseAndWhatIf = () =>
    runAction('whatif', async () => {
      const diag = await api.diagnoseWhatIf();
      setDiagnosis(diag);
      const scen = await api.simulateScenario({
        interventions: [
          {
            id: `INT-BUS-${extraSeats}`,
            kind: 'ADD_PICKUP',
            extra_capacity: [['BUS1', extraSeats]],
            cost_minor: pickupCost,
            assumptions: [`+${extraSeats} cupos de acercamiento BUS1 (simulación)`],
          },
        ],
        expected_snapshot_hash: diag.base_snapshot_hash,
      });
      setScenario(scen);
      const econ = await api.evaluateEconomics(scen.scenario_id, {
        currency: 'CLP',
        contribution_per_journey_minor: marginPerJourney,
        incremental_action_cost_minor: pickupCost,
        realization_rate_bps: realizationBps,
        assumptions_source: 'SYNTHETIC',
        note: `Evaluación F14 con +${extraSeats} cupos BUS1`,
      });
      setEconomics(econ);
    });

  const handleCompareAlternatives = () =>
    runAction('compare', async () => {
      const comp = await api.compareScenarios([
        {
          id: 'ALT-BUS-2',
          kind: 'ADD_PICKUP',
          extra_capacity: [['BUS1', 2]],
          cost_minor: 15000,
          assumptions: ['Refuerzo parcial BUS1 (+2)'],
        },
        {
          id: 'ALT-VAN-4',
          kind: 'ADD_PICKUP',
          extra_capacity: [['BUS1', 4]],
          cost_minor: 28000,
          assumptions: ['Van adicional (+4)'],
        },
      ]);
      setComparison(comp);
    });

  const handleApplyScenario = () =>
    runAction('apply', async () => {
      if (!scenario) return;
      const expectedVersion = Math.max(1, ...dashboard.faenas.map((f) => f.version));
      const res = await api.applyScenario(scenario.scenario_id, {
        approve: approveApply,
        expected_version: expectedVersion,
        expected_snapshot_hash: scenario.base_snapshot_hash,
        idempotency_key: `apply-${scenario.scenario_id}-${scenario.base_snapshot_hash.slice(0, 8)}`,
        dispatch_offers: false,
      });
      setApplyRes(res);
      setNotice(`Escenario ${res.scenario_id} aplicado y reoptimizado (post-hash ${res.post_snapshot_hash.slice(0, 8)}).`);
      await onMutated();
    });

  const handleEnrichmentPlan = () =>
    runAction('enrichment-plan', async () => {
      const plan = await api.createEnrichmentPlan();
      setEnrichment(plan);
    });

  const handleApplyEnrichmentAnswer = (workerId: string, field: string) =>
    runAction(`enr-${workerId}`, async () => {
      if (!enrichment) return;
      const isAvail = field === 'availability_windows';
      const res = await api.answerEnrichmentPlan(enrichment.plan_id, {
        worker_id: workerId,
        approve: true,
        skills_add: field === 'skills' ? ['cosecha'] : [],
        transport_add: field === 'transport_preferences' ? ['BUS'] : [],
        available_next_days: isAvail ? 3 : undefined,
        day_start_time: isAvail ? enrStartTime : undefined,
        day_end_time: isAvail ? enrEndTime : undefined,
      });
      setEnrichmentRes(res);
      setNotice(
        `Perfil ${workerId} actualizado (v${res.profile_version}) y reoptimizado: cobertura ${res.coverage_before} → ${res.coverage_after}.`,
      );
      await onMutated();
    });

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="flex items-center gap-2 text-xl font-extrabold text-slate-950">
              <Cpu className="h-5 w-5 text-blue-800" aria-hidden="true" />
              Inteligencia operacional (F05 · F08 · F14 · Smart Enrichment)
            </h1>
            <p className="mt-1 text-xs text-slate-600">
              Optimización matemática global sobre snapshot SQLite consistente, diagnóstico de déficit y economía exacta en <code>Decimal</code>.
            </p>
          </div>
          {coreCaps && (
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="rounded border border-slate-300 bg-slate-100 px-2.5 py-1 font-semibold">
                Olas F05:{' '}
                {coreCaps.feature_flags.optimized_waves_enabled ? 'ACTIVAS' : 'Solo lectura (ADR 0007)'}
              </span>
              <span className="rounded border border-slate-300 bg-slate-100 px-2.5 py-1 font-semibold">
                Aplicar What-If:{' '}
                {coreCaps.feature_flags.what_if_apply_enabled ? 'ACTIVO' : 'Requiere bandera'}
              </span>
            </div>
          )}
        </div>
      </section>

      <ErrorBanner error={error} onDismiss={() => setError(null)} />

      {notice && (
        <div
          role="status"
          className="rounded-lg border border-emerald-300 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-950"
        >
          {notice}
        </div>
      )}

      {/* Bloque 1: Optimizador F05 + Despacho gobernado */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-extrabold text-slate-950">
              <Layers className="h-4 w-4 text-blue-800" aria-hidden="true" />
              1. Propuesta multifaena YOE (F05) y convocatoria explicable
            </h2>
            <p className="text-xs text-slate-600">
              Calcula asignación factible respetando horarios, transporte y habilidades sin reservar ni autoconfirmar cupos.
            </p>
          </div>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => void handlePropose()}
            className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-3 py-2 text-xs font-bold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" aria-hidden="true" />
            {busy === 'propose' ? 'Resolviendo...' : 'Ejecutar solver F05'}
          </button>
        </div>

        {proposal && (
          <div className="mt-4 space-y-4">
            <div className="grid gap-3 md:grid-cols-4">
              <div className="rounded border border-slate-200 bg-slate-50 p-3 text-xs">
                <span className="text-slate-600">Estado solver</span>
                <p className="mt-0.5 text-lg font-black text-slate-950">{proposal.solver_status}</p>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-3 text-xs">
                <span className="text-slate-600">Cobertura propuesta</span>
                <p className="mt-0.5 text-lg font-black text-emerald-800">{proposal.coverage ?? 0}</p>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-3 text-xs">
                <span className="text-slate-600">Déficits restantes</span>
                <p className="mt-0.5 text-sm font-bold text-slate-900">
                  {proposal.deficits.map((d) => `${d.faena_id}: ${d.deficit}`).join(' · ') || '0'}
                </p>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-3 text-xs">
                <span className="text-slate-600">Hash snapshot</span>
                <p className="mt-0.5 font-mono text-xs font-bold text-slate-800">
                  {proposal.snapshot_hash.slice(0, 14)}
                </p>
              </div>
            </div>

            {proposal.proposals.length > 0 && (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-600">
                      <th className="py-1.5 pr-3">Opción</th>
                      <th className="py-1.5 pr-3">Trabajador</th>
                      <th className="py-1.5 pr-3">Faena</th>
                      <th className="py-1.5">Costo de oportunidad</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {proposal.proposals.map((p) => (
                      <tr key={p.option_id}>
                        <td className="py-1.5 pr-3 font-mono">{p.option_id}</td>
                        <td className="py-1.5 pr-3 font-bold">{p.worker_id}</td>
                        <td className="py-1.5 pr-3">{p.faena_id}</td>
                        <td className="py-1.5">
                          <button
                            type="button"
                            onClick={() => void handleOpportunityCost(p.option_id)}
                            className="rounded border border-slate-300 bg-white px-2 py-0.5 font-semibold hover:bg-slate-100"
                          >
                            Analizar delta
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {oppCost && (
              <div className="rounded border border-blue-200 bg-blue-50 p-3 text-xs text-blue-950">
                <strong>Costo de oportunidad ({oppCost.option_id}):</strong> delta cobertura ={' '}
                <code>{oppCost.coverage_delta ?? 'N/D'}</code> (baseline {oppCost.baseline.coverage} vs
                forzado {oppCost.forced.coverage}).
              </div>
            )}

            <div className="flex flex-wrap items-center gap-3 border-t border-slate-200 pt-3 text-xs">
              <label className="inline-flex items-center gap-1.5 font-semibold text-slate-900">
                <input
                  type="checkbox"
                  checked={approveWave}
                  onChange={(e) => setApproveWave(e.target.checked)}
                />
                Apruebo operacionalmente enviar estas ofertas (requiere consentimiento del trabajador)
              </label>
              <button
                type="button"
                disabled={!approveWave || busy !== null}
                onClick={() => void handleDispatch(false)}
                className="rounded-md border border-blue-700 bg-blue-700 px-3 py-1.5 font-bold text-white hover:bg-blue-800 disabled:opacity-40"
              >
                Convocar ola optimizada (si flag activa)
              </button>
              <button
                type="button"
                disabled={!approveWave || busy !== null}
                onClick={() => void handleDispatch(true)}
                className="rounded-md border border-slate-400 bg-white px-3 py-1.5 font-bold text-slate-900 hover:bg-slate-100 disabled:opacity-40"
              >
                Convocar mediante fallback FIFO (D1)
              </button>
            </div>

            {dispatchRes && (
              <div className="rounded border border-slate-200 bg-slate-50 p-3 text-xs">
                <strong>Resultado ({dispatchRes.mode}):</strong> {dispatchRes.dispatched.length} enviadas ·{' '}
                {dispatchRes.skipped.length} omitidas. {dispatchRes.note}
              </div>
            )}
          </div>
        )}
      </section>

      {/* Bloque 2: What-If Prescriptivo + Economía F14 + Comparación + Aplicación */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-extrabold text-slate-950">
              <Scale className="h-4 w-4 text-emerald-800" aria-hidden="true" />
              2. Diagnóstico de restricciones, What-If prescriptivo y economía exacta (F08/F14)
            </h2>
            <p className="text-xs text-slate-600">
              Simula intervenciones de transporte/acercamiento, evalúa ROI y punto de equilibrio, y compara alternativas sin inventar ganancias reales.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => void handleDiagnoseAndWhatIf()}
              className="inline-flex items-center gap-1.5 rounded-md bg-emerald-800 px-3 py-2 text-xs font-bold text-white hover:bg-emerald-900 disabled:opacity-50"
            >
              <Activity className="h-3.5 w-3.5" aria-hidden="true" />
              {busy === 'whatif' ? 'Simulando...' : 'Diagnosticar + Simular + Economía'}
            </button>
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => void handleCompareAlternatives()}
              className="rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-100 disabled:opacity-50"
            >
              Comparar alternativas (+2 vs +4)
            </button>
          </div>
        </div>

        <div className="mt-3 grid gap-3 sm:grid-cols-4 text-xs">
          <label className="block">
            <span className="font-semibold text-slate-700">Asientos extra BUS1</span>
            <input
              type="number"
              min={1}
              max={20}
              value={extraSeats}
              onChange={(e) => setExtraSeats(Number(e.target.value) || 1)}
              className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 font-semibold"
            />
          </label>
          <label className="block">
            <span className="font-semibold text-slate-700">Costo acción (CLP)</span>
            <input
              type="number"
              min={0}
              value={pickupCost}
              onChange={(e) => setPickupCost(Number(e.target.value) || 0)}
              className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 font-semibold"
            />
          </label>
          <label className="block">
            <span className="font-semibold text-slate-700">Contribución / jornada (CLP)</span>
            <input
              type="number"
              min={0}
              value={marginPerJourney}
              onChange={(e) => setMarginPerJourney(Number(e.target.value) || 0)}
              className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 font-semibold"
            />
          </label>
          <label className="block">
            <span className="font-semibold text-slate-700">Tasa realización (bps)</span>
            <input
              type="number"
              min={0}
              max={10000}
              step={500}
              value={realizationBps}
              onChange={(e) => setRealizationBps(Number(e.target.value) || 0)}
              className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 font-semibold"
            />
          </label>
        </div>

        {diagnosis && (
          <div className="mt-4 rounded border border-slate-200 bg-slate-50 p-3 text-xs">
            <strong>Causas de déficit actual ({diagnosis.diagnostics.length} categorías):</strong>{' '}
            {diagnosis.diagnostics.map((d) => `${d.code}: ${d.count}`).join(' · ') || 'Sin restricciones'}
          </div>
        )}

        {scenario && economics && (
          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            <div className="rounded-lg border border-slate-200 p-3 text-xs space-y-2">
              <div className="flex items-center justify-between font-bold text-slate-950">
                <span>Escenario {scenario.scenario_id}</span>
                <span className="rounded bg-emerald-100 px-2 py-0.5 text-emerald-900">
                  Delta cobertura: {scenario.coverage_delta ?? 0}
                </span>
              </div>
              <p className="text-slate-600">
                Base hash: <code>{scenario.base_snapshot_hash.slice(0, 12)}</code> · Supuestos:{' '}
                {scenario.assumptions.join(', ')}
              </p>
              <div className="border-t border-slate-200 pt-2">
                <label className="inline-flex items-center gap-1.5 font-semibold text-slate-900">
                  <input
                    type="checkbox"
                    checked={approveApply}
                    onChange={(e) => setApproveApply(e.target.checked)}
                  />
                  Aprobación humana explícita para aplicar intervención
                </label>
                <div className="mt-2">
                  <button
                    type="button"
                    disabled={!approveApply || busy !== null}
                    onClick={() => void handleApplyScenario()}
                    className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-3 py-1.5 font-bold text-white hover:bg-slate-800 disabled:opacity-40"
                  >
                    <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                    Aplicar escenario y reoptimizar
                  </button>
                </div>
              </div>
              {applyRes && (
                <p className="rounded bg-emerald-50 p-2 font-medium text-emerald-950">
                  Aplicado ({applyRes.application_id}). Nuevo snapshot:{' '}
                  <code>{applyRes.post_snapshot_hash.slice(0, 12)}</code>. {applyRes.note}
                </p>
              )}
            </div>

            <div className="rounded-lg border border-slate-200 p-3 text-xs space-y-2">
              <div className="flex items-center justify-between font-bold text-slate-950">
                <span className="flex items-center gap-1">
                  <DollarSign className="h-3.5 w-3.5" aria-hidden="true" />
                  Economía exacta ({economics.status})
                </span>
                <span>ROI: {economics.roi_bps != null ? `${(economics.roi_bps / 100).toFixed(1)}%` : 'N/A'}</span>
              </div>
              <p className="text-slate-700">
                Jornadas esperadas: <strong>{economics.expected_journeys ?? '0'}</strong> · Beneficio
                neto estimado: <strong>{economics.net_benefit_minor ?? '0'} {economics.currency}</strong> ·
                Equilibrio: <strong>{economics.break_even_completed_journeys ?? 'N/A'}</strong> jornadas.
              </p>
              {economics.realization_sensitivity && (
                <table className="w-full text-left text-[11px]">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-600">
                      <th className="py-1">Realización</th>
                      <th className="py-1">Jornadas esp.</th>
                      <th className="py-1">Neto est. ({economics.currency})</th>
                      <th className="py-1">ROI</th>
                    </tr>
                  </thead>
                  <tbody>
                    {economics.realization_sensitivity.map((row) => (
                      <tr key={row.realization_rate_bps} className="border-b border-slate-100">
                        <td className="py-1">{(row.realization_rate_bps / 100).toFixed(0)}%</td>
                        <td className="py-1">{row.expected_journeys}</td>
                        <td className="py-1 font-semibold">{row.net_benefit_minor}</td>
                        <td className="py-1">
                          {row.roi_bps != null ? `${(row.roi_bps / 100).toFixed(1)}%` : 'N/A'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
              <p className="text-[11px] text-amber-800">{economics.disclaimer}</p>
            </div>
          </div>
        )}

        {comparison && (
          <div className="mt-4 overflow-x-auto rounded border border-slate-200 p-3 text-xs">
            <h3 className="font-bold text-slate-900">Comparación visual de alternativas What-If</h3>
            <table className="mt-2 w-full text-left">
              <thead>
                <tr className="border-b border-slate-200 text-slate-600">
                  <th className="py-1 pr-3">Alternativa</th>
                  <th className="py-1 pr-3">Estado</th>
                  <th className="py-1 pr-3">Delta cobertura</th>
                  <th className="py-1 pr-3">Costo (CLP)</th>
                  <th className="py-1">Supuestos</th>
                </tr>
              </thead>
              <tbody>
                {comparison.comparisons.map((c) => (
                  <tr key={c.scenario_id} className="border-b border-slate-100">
                    <td className="py-1.5 pr-3 font-bold">{c.scenario_id}</td>
                    <td className="py-1.5 pr-3">{c.status}</td>
                    <td className="py-1.5 pr-3 font-bold text-emerald-800">+{c.coverage_delta ?? 0}</td>
                    <td className="py-1.5 pr-3">{c.cost_minor ?? 'N/D'}</td>
                    <td className="py-1.5">{c.assumptions.join('; ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Bloque 3: Smart Enrichment */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-extrabold text-slate-950">
              <Sparkles className="h-4 w-4 text-amber-700" aria-hidden="true" />
              3. Smart Enrichment — datos desconocidos y reoptimización
            </h2>
            <p className="text-xs text-slate-600">
              Detecta datos faltantes en trabajadores ({dashboard.faenas.length} faenas activas), genera preguntas bilingües y reoptimiza al confirmar.
            </p>
          </div>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => void handleEnrichmentPlan()}
            className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-100 disabled:opacity-50"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Detectar brechas de información
          </button>
        </div>

        {enrichment && (
          <div className="mt-4 space-y-3 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-slate-700">
                Plan <code>{enrichment.plan_id}</code> · Cobertura base: <strong>{enrichment.baseline_coverage}</strong> ·{' '}
                {enrichment.questions.length} preguntas generadas.
              </p>
              <div className="flex flex-wrap items-center gap-2">
                <label className="flex items-center gap-1 font-semibold text-slate-800">
                  Inicio:
                  <input
                    type="time"
                    value={enrStartTime}
                    onChange={(e) => setEnrStartTime(e.target.value)}
                    className="rounded border border-slate-300 px-1.5 py-0.5"
                  />
                </label>
                <label className="flex items-center gap-1 font-semibold text-slate-800">
                  Fin:
                  <input
                    type="time"
                    value={enrEndTime}
                    onChange={(e) => setEnrEndTime(e.target.value)}
                    className="rounded border border-slate-300 px-1.5 py-0.5"
                  />
                </label>
              </div>
            </div>
            <div className="grid gap-2 md:grid-cols-2">
              {enrichment.questions.slice(0, 6).map((q) => (
                <div key={q.id} className="rounded border border-slate-200 bg-slate-50 p-2.5">
                  <div className="flex items-center justify-between font-bold text-slate-900">
                    <span>{q.worker_id} · {q.field}</span>
                    <span className="uppercase text-[10px] text-slate-500">{q.language}</span>
                  </div>
                  <p className="mt-1 text-slate-700">{q.prompt}</p>
                  <button
                    type="button"
                    disabled={busy !== null}
                    onClick={() => void handleApplyEnrichmentAnswer(q.worker_id, q.field)}
                    className="mt-2 rounded bg-slate-900 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-slate-800"
                  >
                    Registrar dato autorizado y reoptimizar
                  </button>
                </div>
              ))}
            </div>
            {enrichmentRes && (
              <div className="rounded border border-emerald-300 bg-emerald-50 p-2.5 font-medium text-emerald-950">
                Reoptimización completada para {enrichmentRes.worker_id}: cobertura {enrichmentRes.coverage_before} →{' '}
                {enrichmentRes.coverage_after} (delta {enrichmentRes.coverage_delta >= 0 ? `+${enrichmentRes.coverage_delta}` : enrichmentRes.coverage_delta}).
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
