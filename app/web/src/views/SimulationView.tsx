import { useCallback, useEffect, useState } from 'react';
import { BarChart3, Play, ShieldCheck } from 'lucide-react';
import { ErrorBanner } from '../components/ErrorBanner';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type SimulationResponse,
} from '../contracts/types';

interface SimulationViewProps {
  api: import('../api/client').YuntaApiClient;
  isOffline: boolean;
}

export function SimulationView({ api, isOffline }: SimulationViewProps) {
  const [sim, setSim] = useState<SimulationResponse | null>(null);
  const [replicates, setReplicates] = useState(10);
  const [splitTab, setSplitTab] = useState<'overall' | 'tuning' | 'holdout'>('overall');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);

  const loadLatest = useCallback(async () => {
    setBusy(true);
    setError(null);
    try {
      const data = await api.getLatestSimulation();
      setSim(data);
    } catch (err) {
      setError(err instanceof YuntaApiError ? err.detail : 'No se pudo cargar la simulación F15.');
    } finally {
      setBusy(false);
    }
  }, [api]);

  useEffect(() => {
    void loadLatest();
  }, [loadLatest]);

  const handleRunCustom = async () => {
    if (isOffline) {
      setError('Sin conexión: requiere backend HTTP para ejecutar corrida reproducible.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const data = await api.runSimulation(replicates);
      setSim(data);
    } catch (err) {
      setError(err instanceof YuntaApiError ? err.detail : 'Error ejecutando simulación F15.');
    } finally {
      setBusy(false);
    }
  };

  const summaryTable = sim
    ? splitTab === 'overall'
      ? sim.summary.policy_summary
      : (sim.summary.split_summary[splitTab] ?? sim.summary.policy_summary)
    : {};
  const comparisons = sim?.summary.comparisons[splitTab] ?? {};
  const totalInvariantViolations = Object.values(sim?.summary.policy_summary ?? {}).reduce(
    (acc, item) => acc + (item.invariant_violations ?? 0),
    0,
  );
  const advOracle = sim?.summary.scenario_summary.adversarial_2x4;

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-950">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="flex items-center gap-2 text-xl font-extrabold">
              <BarChart3 className="h-5 w-5" aria-hidden="true" />
              Simulación de Impacto Comercial (F15 — Eventos Discretos + CRN)
            </h1>
            <p className="mt-1 text-xs">
              KPI primario basado en verdad de terreno (<code>FINISH</code> / jornadas requeridas).
              Resultados sintéticos bajo Common Random Numbers — no equivalen a piloto de campo real.
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <label className="font-bold">
              Réplicas:
              <input
                type="number"
                min={3}
                max={40}
                value={replicates}
                onChange={(e) => setReplicates(Number(e.target.value) || 10)}
                className="ml-1.5 w-16 rounded border border-amber-400 bg-white px-2 py-1 font-bold text-slate-900"
              />
            </label>
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleRunCustom()}
              className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-3 py-1.5 font-bold text-white hover:bg-slate-800 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" aria-hidden="true" />
              {busy ? 'Ejecutando...' : 'Correr simulación'}
            </button>
          </div>
        </div>
      </section>

      <ErrorBanner error={error} onDismiss={() => setError(null)} />

      {sim && (
        <>
          <section className="grid gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-slate-300 bg-white p-3">
              <span className="text-xs text-slate-600">Corridas totales ({sim.source})</span>
              <p className="mt-1 text-2xl font-black text-slate-950">{sim.manifest.total_runs}</p>
            </div>
            <div className="rounded-xl border border-slate-300 bg-white p-3">
              <span className="text-xs text-slate-600">B0 manual (cobertura)</span>
              <p className="mt-1 text-2xl font-black text-slate-700">
                {(summaryTable.B0_manual?.coverage_pct ?? 0).toFixed(1)}%
              </p>
            </div>
            <div className="rounded-xl border border-slate-300 bg-white p-3">
              <span className="text-xs text-slate-600">B2 Yunta (cobertura)</span>
              <p className="mt-1 text-2xl font-black text-emerald-800">
                {(summaryTable.B2_yunta?.coverage_pct ?? 0).toFixed(1)}%
              </p>
            </div>
            <div className="rounded-xl border border-slate-300 bg-white p-3">
              <span className="text-xs text-slate-600">Violaciones invariantes</span>
              <p className="mt-1 flex items-center gap-1.5 text-2xl font-black text-emerald-800">
                <ShieldCheck className="h-5 w-5" aria-hidden="true" />
                {totalInvariantViolations}
              </p>
            </div>
          </section>

          <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-extrabold text-slate-950">
                Comparación de políticas (B0, B1, B2 y ablaciones)
              </h2>
              <div className="flex gap-1.5 text-xs">
                {(['overall', 'tuning', 'holdout'] as const).map((tab) => (
                  <button
                    key={tab}
                    type="button"
                    onClick={() => setSplitTab(tab)}
                    className={`rounded-md px-2.5 py-1 font-bold uppercase ${
                      splitTab === tab
                        ? 'bg-slate-900 text-white'
                        : 'border border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
                    }`}
                  >
                    {tab}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-3 text-xs">
              {Object.entries(summaryTable).map(([pid, stats]) => {
                const pct = stats.coverage_pct ?? 0;
                const barTone =
                  pid === 'B2_yunta'
                    ? 'bg-emerald-700'
                    : pid === 'B2_transport'
                      ? 'bg-teal-700'
                      : pid.startsWith('B2_')
                        ? 'bg-blue-700'
                        : 'bg-slate-600';
                return (
                  <div key={pid} className="space-y-1">
                    <div className="flex flex-wrap justify-between gap-2 font-semibold">
                      <span>{sim.summary.policies_meta?.[pid]?.label ?? pid}</span>
                      <span>
                        Cobertura: <strong>{pct.toFixed(2)}%</strong> (SD{' '}
                        {(stats.coverage_sd ?? 0).toFixed(3)}) · Viajes improd.:{' '}
                        {(stats.unproductive_trips_mean ?? 0).toFixed(2)} · Admin:{' '}
                        {(stats.admin_minutes_mean ?? 0).toFixed(1)} min · Recup:{' '}
                        {stats.recovery_rate_pct !== null ? `${stats.recovery_rate_pct}%` : 'N/A'} ·
                        Neto: {(stats.net_contribution_clp_mean ?? 0).toLocaleString('es-CL')} CLP
                      </span>
                    </div>
                    <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
                      <div className={`h-full ${barTone}`} style={{ width: `${Math.min(100, pct)}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          {advOracle && (
            <section className="rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-xs text-emerald-950">
              <h2 className="text-sm font-extrabold">Oráculo adversarial exacto F05 (`adversarial_2x4`)</h2>
              <p className="mt-1">
                FIFO local queda atrapado en 2/4 jornadas por consumir trabajadores versátiles en la
                primera faena; F05 global optimiza ambas faenas y logra 4/4:
              </p>
              <div className="mt-2 flex flex-wrap gap-2">
                {Object.entries(advOracle).map(([pid, st]) => (
                  <span key={pid} className="rounded bg-white px-2 py-1 font-bold border border-emerald-200">
                    {pid}: {st.effective_jornadas_total}/{st.required_jornadas_total} ({st.coverage_pct}%)
                  </span>
                ))}
              </div>
            </section>
          )}

          <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
            <h2 className="text-base font-extrabold text-slate-950">
              Intervalos de confianza pareados — split `{splitTab}` (Bootstrap 95% IC sobre CRN)
            </h2>
            <div className="mt-3 grid gap-3 md:grid-cols-2 text-xs">
              {Object.entries(comparisons).map(([key, comp]) => (
                <div key={key} className="rounded border border-slate-200 bg-slate-50 p-3">
                  <p className="font-bold text-slate-950">
                    {comp.comparison} (n={comp.coverage.n} pares)
                  </p>
                  <p className="mt-1 text-slate-700">
                    Delta cobertura:{' '}
                    <strong>
                      {comp.coverage.pp_diff !== null ? `${comp.coverage.pp_diff.toFixed(2)} pp` : 'N/A'}
                    </strong>{' '}
                    ({comp.coverage.rel_pct !== null ? `${comp.coverage.rel_pct.toFixed(1)}% rel.` : 'N/A'}) ·
                    IC95% [{((comp.coverage.ci95_low ?? 0) * 100).toFixed(2)},{' '}
                    {((comp.coverage.ci95_high ?? 0) * 100).toFixed(2)}] pp
                  </p>
                  <p className="mt-0.5 text-slate-700">
                    Delta jornadas efectivas:{' '}
                    <strong>{(comp.effective_jornadas.mean_diff ?? 0).toFixed(2)}</strong> · Concluyente:{' '}
                    <strong>{comp.coverage.inconclusive ? 'No' : 'Sí (p < 0.05 bootstrap)'}</strong>
                  </p>
                </div>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
