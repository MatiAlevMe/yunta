import { useState } from 'react';
import type { SimulationResponse } from '../../contracts/types';
import { fmtDateTime, fmtPct } from '../../app/format';
import { navigate, useQuery, useTitle } from '../../app/router';
import { useAction, useRemote, useUser } from '../../app/session';
import { Button, Card, Chip, ChevronLink, DataTable, KeyValues, Notice, PageHeader, Tabs } from '../../ui/primitives';
import { ErrorState, Loadable } from '../../ui/states';

const MAIN = ['B0_manual', 'B1_digital', 'B2_yunta'];
const SPLIT_LABEL: Record<string, string> = { tuning: 'Ajuste', holdout: 'Reservado', oracle: 'Oráculo', stress: 'Estrés' };

/** S01 · Simulación de impacto y S02 · Escenarios y método (datos sintéticos, procedencia persistente). */
export function Results() {
  useTitle('Resultados');
  const user = useUser();
  const tab = useQuery().get('tab') === 'metodo' ? 'metodo' : 'resumen';
  const sim = useRemote((api) => api.getLatestSimulation(), []);
  const run = useAction();

  async function execute() {
    const r = await run.run((api) => api.runSimulation(10));
    if (r) sim.setData(r);
  }

  return (
    <>
      <PageHeader
        title={
          <span className="flex flex-wrap items-center gap-3">
            Resultados de simulación <Chip tone="warn">Datos sintéticos</Chip>
          </span>
        }
        subtitle="Datos sintéticos · no equivalen a resultados de un piloto."
        actions={
          user.role === 'CONTRACTOR' && (
            <Button variant="secondary" busy={run.busy} onClick={() => void execute()}>
              Ejecutar simulación
            </Button>
          )
        }
      />
      <Tabs
        label="Resultados"
        tabs={[
          { id: 'resumen', label: 'Resumen' },
          { id: 'metodo', label: 'Escenarios y método' },
        ]}
        value={tab}
        onChange={(t) => navigate(`/resultados?tab=${t}`, { replace: true })}
      />
      {run.error && <div className="mb-3"><ErrorState compact error={run.error} /></div>}
      {run.busy && <Notice tone="neutral" className="mb-3">Ejecutando réplicas; puede tardar algunos segundos.</Notice>}
      <Loadable state={sim}>{(s) => (tab === 'resumen' ? <Summary s={s} /> : <Method s={s} />)}</Loadable>
    </>
  );
}

function Summary({ s }: { s: SimulationResponse }) {
  const meta = s.summary.policies_meta;
  const rows = MAIN.filter((p) => s.summary.policy_summary[p]);
  return (
    <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
      <Card>
        <h2 className="text-lg font-bold">Jornadas efectivas / requeridas</h2>
        <p className="mb-4 text-sm text-suave">KPI principal por política, sobre {s.manifest.total_runs} corridas.</p>
        <ul className="space-y-4" aria-label="Cobertura por política">
          {rows.map((p) => {
            const st = s.summary.policy_summary[p];
            return (
              <li key={p}>
                <div className="flex justify-between gap-3 text-[15px]">
                  <span>{meta[p]?.label ?? p}</span>
                  <span className="font-bold tabular-nums">{fmtPct(st.coverage_rate)}</span>
                </div>
                <div className="mt-1 h-3 rounded-full bg-linea" aria-hidden="true">
                  <div className={`h-full rounded-full ${p === 'B2_yunta' ? 'bg-accion' : 'bg-suave/50'}`} style={{ width: `${(st.coverage_rate ?? 0) * 100}%` }} />
                </div>
              </li>
            );
          })}
        </ul>
      </Card>
      <Card tone="panel">
        <h3 className="font-bold">Procedencia</h3>
        <KeyValues
          items={[
            ['Fuente', s.source === 'artifacts' ? 'Artefacto versionado' : s.source],
            ['Generado', fmtDateTime(s.manifest.generated_at)],
            ['Semilla', String(s.manifest.base_seed)],
            ['Réplicas', String(s.manifest.replicates_stochastic)],
          ]}
        />
        <div className="mt-2">
          <ChevronLink onClick={() => navigate('/resultados?tab=metodo', { replace: true })}>Ver escenarios y metodología</ChevronLink>
        </div>
      </Card>
    </div>
  );
}

function Method({ s }: { s: SimulationResponse }) {
  const [showManifest, setShowManifest] = useState(false);
  const comps = Object.entries(s.summary.comparisons.overall);
  const scen = Object.entries(s.summary.scenarios_meta);
  return (
    <>
      <Card>
        <h2 className="text-lg font-bold">Ejecución</h2>
        <KeyValues
          items={[
            ['Réplicas estocásticas', String(s.manifest.replicates_stochastic)],
            ['Remuestreos bootstrap', String(s.manifest.bootstrap_resamples)],
            ['Semilla base', String(s.manifest.base_seed)],
            ['Fecha', fmtDateTime(s.manifest.generated_at)],
            ['Hash de configuración', s.manifest.config_hash.slice(0, 16)],
          ]}
        />
        <Button variant="link" className="mt-2" onClick={() => setShowManifest((v) => !v)}>
          {showManifest ? 'Ocultar manifiesto' : 'Ver manifiesto'}
        </Button>
        {showManifest && <pre className="mt-2 max-h-72 overflow-auto rounded-lg bg-panel p-3 text-xs">{JSON.stringify(s.manifest, null, 2)}</pre>}
      </Card>
      <h2 className="mb-3 mt-6 text-lg font-bold">Comparaciones (IC 95%)</h2>
      <DataTable
        caption="Comparaciones entre políticas"
        rows={comps}
        rowKey={([k]) => k}
        columns={[
          { key: 'c', header: 'Comparación', render: ([k]) => k.replace('__vs__', ' vs. ').replace(/_/g, ' ') },
          { key: 'd', header: 'Diferencia (pp)', render: ([, v]) => (v.coverage.pp_diff === null ? 'N/D' : `${v.coverage.pp_diff.toFixed(1)} pp`) },
          { key: 'ci', header: 'IC 95%', render: ([, v]) => (v.coverage.ci95_low === null || v.coverage.ci95_high === null ? 'N/D' : `[${(v.coverage.ci95_low * 100).toFixed(1)}, ${(v.coverage.ci95_high * 100).toFixed(1)}]`) },
          { key: 'r', header: 'Lectura', render: ([, v]) => <Chip tone={v.coverage.inconclusive ? 'neutral' : 'ok'}>{v.coverage.inconclusive ? 'No concluyente' : 'Diferencia clara'}</Chip> },
        ]}
      />
      <h2 className="mb-3 mt-6 text-lg font-bold">Conjuntos de evaluación</h2>
      <DataTable
        caption="Escenarios"
        rows={scen}
        rowKey={([k]) => k}
        columns={[
          { key: 'n', header: 'Escenario', render: ([, v]) => v.label },
          { key: 's', header: 'Conjunto', render: ([, v]) => SPLIT_LABEL[v.split] ?? v.split },
          { key: 'd', header: 'Qué evalúa', render: ([, v]) => v.description },
        ]}
      />
    </>
  );
}
