import { useMemo, useState } from 'react';
import type { OptimizationProposal } from '../../contracts/types';
import { todayLocal } from '../../app/format';
import { navigate, useQuery, useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { BackButton, Button, Card, Checkbox, Chip, DataTable, Metric, Notice, PageHeader, Tabs } from '../../ui/primitives';
import { ErrorState, Loadable } from '../../ui/states';
import { EnrichmentPanel } from './PlanningData';
import { WhatIfPanel } from './PlanningWhatIf';

type Tab = 'asignacion' | 'whatif' | 'datos';
const TABS: Array<{ id: Tab; label: string }> = [
  { id: 'asignacion', label: 'Asignación' },
  { id: 'whatif', label: 'What-if' },
  { id: 'datos', label: 'Datos faltantes' },
];

const SKIP_REASON: Record<string, string> = {
  INELIGIBLE: 'no compatibles con la faena',
  NEEDS_CLARIFICATION: 'con datos por completar',
  DOUBLE_COMMITMENT: 'con otro compromiso en el horario',
  NO_RESIDUAL_CAPACITY: 'sin cupo restante',
  UNKNOWN_OPTION: 'opciones desactualizadas',
};

const DISPATCH_MODE: Record<string, string> = {
  OPTIMIZED_WAVES: 'envío optimizado',
  FIFO_COMPATIBLE_FALLBACK: 'orden de llegada (FIFO)',
};

export const SOLVER_LABEL: Record<string, string> = {
  OPTIMAL: 'Óptimo',
  FEASIBLE: 'Factible',
  INFEASIBLE: 'Sin solución factible',
  TIMEOUT: 'Tiempo agotado',
  UNKNOWN: 'Desconocido',
};

/** I01–I07 · Planificación de cuadrillas: optimizar y simular sin mutar estado hasta aprobar. */
export function Planning() {
  useTitle('Planificación');
  const tab = (TABS.find((t) => t.id === useQuery().get('tab'))?.id ?? 'asignacion') as Tab;
  const base = useRemote(async (api) => {
    const [dash, workers] = await Promise.all([api.getDashboard(todayLocal()), api.listWorkers()]);
    return { dash, alias: Object.fromEntries(workers.workers.map((w) => [w.id, w.alias])) as Record<string, string> };
  }, []);

  return (
    <>
      <PageHeader
        title="Planificación de cuadrillas"
        subtitle={base.data ? `${base.data.dash.faenas.filter((f) => f.status === 'PUBLISHED').length} faenas activas` : 'Optimizar y simular'}
      />
      <Tabs label="Planificación" tabs={TABS} value={tab} onChange={(t) => navigate(`/planificacion?tab=${t}`, { replace: true })} />
      <Loadable state={base}>
        {({ dash, alias }) => {
          const titles = Object.fromEntries(dash.faenas.map((f) => [f.id, f.title])) as Record<string, string>;
          if (tab === 'whatif') return <WhatIfPanel faenas={dash.faenas} snapshotVersion={dash.snapshot_version} />;
          if (tab === 'datos') return <EnrichmentPanel faenas={dash.faenas} alias={alias} />;
          return <Assignment confirmed={dash.summary.confirmed_total} published={dash.summary.published_total} titles={titles} alias={alias} />;
        }}
      </Loadable>
    </>
  );
}

function Assignment({ confirmed, published, titles, alias }: { confirmed: number; published: number; titles: Record<string, string>; alias: Record<string, string> }) {
  const prop = useRemote((api) => api.proposeOptimization(), []);
  const [review, setReview] = useState(false);

  return (
    <Loadable state={prop} loadingLabel="Calculando propuesta…">
      {(p) =>
        review ? (
          <Approve p={p} titles={titles} alias={alias} onBack={() => setReview(false)} onDone={prop.reload} />
        ) : (
          <>
            <div className="grid gap-3 sm:grid-cols-3">
              <Metric label="Confirmados hoy" value={`${confirmed} / ${published}`} hint="Cupos con aceptación registrada" />
              <Metric label="Cobertura potencial" value={p.coverage === null ? 'N/D' : `${p.coverage} / ${published}`} hint={`Motor: ${SOLVER_LABEL[p.solver_status] ?? p.solver_status}`} />
              <Metric label="Propuestas nuevas" value={p.proposals.length} hint="Sin convocar todavía" />
            </div>
            <h2 className="mb-3 mt-6 text-lg font-bold">Propuesta de asignación</h2>
            <ProposalTable p={p} titles={titles} alias={alias} />
            {p.deficits.length > 0 && (
              <p className="mt-2 text-sm text-suave">
                Déficit restante: {p.deficits.map((d) => `${titles[d.faena_id] ?? d.faena_id}: ${d.deficit}`).join(' · ')}
              </p>
            )}
            <Notice tone="neutral" className="mt-4">
              Propuesta calculada; ninguna persona ha sido convocada todavía.
            </Notice>
            <div className="mt-4 flex justify-end">
              <Button disabled={p.proposals.length === 0} onClick={() => setReview(true)}>
                Revisar propuesta
              </Button>
            </div>
          </>
        )
      }
    </Loadable>
  );
}

function ProposalTable({ p, titles, alias }: { p: OptimizationProposal; titles: Record<string, string>; alias: Record<string, string> }) {
  return (
    <DataTable
      caption="Propuesta de asignación"
      rows={p.proposals}
      rowKey={(r) => r.option_id}
      empty="El motor no encontró asignaciones nuevas factibles."
      columns={[
        { key: 'p', header: 'Persona', render: (r) => (r.worker_id ? alias[r.worker_id] ?? r.worker_id : '—') },
        { key: 'f', header: 'Faena propuesta', render: (r) => (r.faena_id ? titles[r.faena_id] ?? r.faena_id : '—') },
        { key: 'm', header: 'Motivo', render: () => 'Opción factible según restricciones del motor' },
      ]}
    />
  );
}

/** I02 · Aprobar asignación optimizada: CTA deshabilitado hasta aprobar; snapshot_hash validado. */
function Approve({
  p,
  titles,
  alias,
  onBack,
  onDone,
}: {
  p: OptimizationProposal;
  titles: Record<string, string>;
  alias: Record<string, string>;
  onBack: () => void;
  onDone: () => void;
}) {
  const [chosen, setChosen] = useState<Set<string>>(() => new Set(p.proposals.map((x) => x.option_id)));
  const [approved, setApproved] = useState(false);
  const [fifo, setFifo] = useState(false);
  const [costs, setCosts] = useState<Record<string, number | null>>({});
  const cost = useAction();
  const send = useAction();
  const [result, setResult] = useState<{ dispatched: number; skipped: string[]; mode: string } | null>(null);
  const count = chosen.size;
  const label = useMemo(() => `Apruebo enviar ${count === 1 ? 'esta oferta' : `estas ${count} ofertas`}.`, [count]);

  async function compare(optionId: string) {
    const r = await cost.run((api) => api.getOpportunityCost(optionId));
    if (r) setCosts((c) => ({ ...c, [optionId]: r.coverage_delta }));
  }

  async function dispatch() {
    const r = await send.run((api) =>
      api.dispatchOptimizationProposal({ expected_snapshot_hash: p.snapshot_hash, approve: true, option_ids: [...chosen], fallback_to_fifo: fifo }),
    );
    if (r) {
      const byReason = new Map<string, Set<string>>();
      r.skipped.forEach((s) => byReason.set(s.reason, (byReason.get(s.reason) ?? new Set()).add(s.worker_id ?? s.option_id ?? '—')));
      const skipped = [...byReason].map(([reason, ids]) => `${ids.size} ${SKIP_REASON[reason] ?? reason.toLowerCase().replace(/_/g, ' ')}`);
      setResult({ dispatched: r.dispatched.length, skipped, mode: r.mode });
    }
  }

  return (
    <>
      <div className="mb-3">
        <BackButton label="Volver a planificación" onClick={onBack} />
      </div>
      <h2 className="text-lg font-bold">Revisar propuesta de asignación</h2>
      <p className="mb-3 text-sm text-suave">{count} propuestas seleccionadas · compara con alternativas del motor antes de aprobar.</p>
      <ul className="divide-y divide-linea rounded-xl border border-linea bg-white px-4">
        {p.proposals.map((r) => (
          <li key={r.option_id} className="flex flex-wrap items-center justify-between gap-2 py-1">
            <Checkbox checked={chosen.has(r.option_id)} onChange={(v) => setChosen((s) => { const n = new Set(s); if (v) n.add(r.option_id); else n.delete(r.option_id); return n; })}>
              <span className="font-bold">{r.worker_id ? alias[r.worker_id] ?? r.worker_id : '—'}</span>
              <span className="block text-sm text-suave">Destino: {r.faena_id ? titles[r.faena_id] ?? r.faena_id : '—'}</span>
            </Checkbox>
            <span className="flex items-center gap-2">
              {r.option_id in costs && (
                <Chip tone="neutral">
                  Costo de oportunidad: {costs[r.option_id] === null ? 'N/D' : `${costs[r.option_id]! > 0 ? '+' : ''}${costs[r.option_id]} cupos`}
                </Chip>
              )}
              <Button variant="ghost" onClick={() => void compare(r.option_id)} disabled={cost.busy}>
                Comparar
              </Button>
            </span>
          </li>
        ))}
      </ul>
      {cost.error && <div className="mt-2"><ErrorState compact error={cost.error} /></div>}
      <Card className="mt-4">
        <Checkbox checked={approved} onChange={setApproved}>
          <span className="font-bold">{label}</span>
        </Checkbox>
        <Checkbox checked={fifo} onChange={setFifo}>
          Si el envío optimizado está desactivado, usar orden de llegada (FIFO) como alternativa explícita.
        </Checkbox>
        <p className="text-sm text-suave">Si cambia la disponibilidad, se solicitará recalcular la propuesta.</p>
        {send.error && <div className="mt-3"><ErrorState compact error={send.error} onRetry={send.error.kind === 'conflict' ? onDone : undefined} /></div>}
        {result && (
          <Notice tone={result.dispatched > 0 ? 'ok' : 'warn'} className="mt-3" title={`${result.dispatched} ${result.dispatched === 1 ? 'oferta enviada' : 'ofertas enviadas'} · ${DISPATCH_MODE[result.mode] ?? result.mode}`}>
            {result.skipped.length > 0 ? `No convocadas: ${result.skipped.join(' · ')}.` : 'Cada persona debe aceptar para confirmar su cupo.'}
          </Notice>
        )}
        <div className="mt-3 flex justify-end">
          <Button disabled={!approved || count === 0 || !!result} busy={send.busy} onClick={() => void dispatch()}>
            Enviar ofertas
          </Button>
        </div>
      </Card>
    </>
  );
}
