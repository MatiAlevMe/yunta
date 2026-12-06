import { useMemo, useState } from 'react';
import type { WorkerDirectoryItem } from '../../contracts/types';
import { fmtPay, fmtRange, fmtShift, skillLabel } from '../../app/format';
import { navigate, useQuery, useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { BackButton, Button, Card, Checkbox, Chip, Notice, PageHeader } from '../../ui/primitives';
import { EmptyState, ErrorState, Loadable } from '../../ui/states';

/** C08 · Revisar convocatoria: selección explícita; el backend valida elegibilidad e idempotencia. */
export function Convocar({ id }: { id: string }) {
  useTitle('Convocar personas');
  const preselected = useQuery().get('w');
  const data = useRemote(
    async (api) => {
      const [faena, workers, catalog] = await Promise.all([api.getFaena(id), api.listWorkers(), api.getSkillsCatalog().catch(() => null)]);
      return { faena, workers: workers.workers, catalog: catalog?.catalog ?? [] };
    },
    [id],
  );
  const [selected, setSelected] = useState<Set<string>>(() => new Set(preselected ? preselected.split(',') : []));
  const send = useAction();
  const [result, setResult] = useState<{ sent: number; skipped: Array<{ worker_id?: string; reason: string }> } | null>(null);

  const busyIds = useMemo(() => {
    const f = data.data?.faena;
    if (!f) return new Set<string>();
    return new Set(f.assignments.filter((a) => ['OFERTA_ENVIADA', 'CONFIRMADA', 'EN_ESPERA', 'ASISTIO'].includes(a.state)).map((a) => a.worker_id));
  }, [data.data]);

  function toggle(wid: string, on: boolean) {
    setSelected((s) => {
      const n = new Set(s);
      if (on) n.add(wid);
      else n.delete(wid);
      return n;
    });
  }

  async function submit() {
    const ids = [...selected];
    const res = await send.run((api) => api.offerBatchFifo(id, ids, ids.length));
    if (res) {
      setResult({ sent: res.dispatched.length, skipped: res.skipped });
      setSelected(new Set());
      data.reload();
    }
  }

  return (
    <Loadable state={data}>
      {({ faena, workers, catalog }) => {
        const available = workers.filter((w) => w.active && !busyIds.has(w.id));
        return (
          <>
            <PageHeader
              back={<BackButton label={faena.title} onClick={() => navigate(`/faenas/${encodeURIComponent(id)}`)} />}
              title="Convocar personas"
              subtitle={`${faena.title} · ${fmtShift(faena.start_at, faena.end_at)} · ${faena.available_count} cupos disponibles`}
            />
            <Card tone="panel" className="mb-4">
              <p className="text-sm font-bold">Condiciones de la oferta</p>
              <p className="text-[15px]">
                {fmtRange(faena.start_at, faena.end_at)} · {fmtPay(faena.declared_pay_minor, faena.currency, faena.pay_unit)} · {faena.location_label}
              </p>
            </Card>

            {result && (
              <Notice tone="ok" className="mb-4" title={`${result.sent} ${result.sent === 1 ? 'oferta enviada' : 'ofertas enviadas'}`} action={<Button variant="secondary" onClick={() => navigate(`/faenas/${encodeURIComponent(id)}?tab=convocatorias`)}>Ver seguimiento</Button>}>
                Las ofertas no son cupos confirmados.
                {result.skipped.length > 0 && ` Omitidas: ${result.skipped.map((s) => `${s.worker_id ?? '—'} (${s.reason})`).join(', ')}.`}
              </Notice>
            )}

            <h2 className="mb-2 text-lg font-bold">Selecciona a quién enviar la oferta</h2>
            {available.length === 0 ? (
              <EmptyState title="No hay personas disponibles para convocar">Todas las personas activas ya tienen una oferta o cupo en esta faena.</EmptyState>
            ) : (
              <ul className="divide-y divide-linea rounded-xl border border-linea bg-white px-4">
                {available.map((w: WorkerDirectoryItem) => (
                  <li key={w.id}>
                    <Checkbox checked={selected.has(w.id)} onChange={(v) => toggle(w.id, v)}>
                      <span className="font-bold">{w.alias}</span>
                      <span className="block text-sm text-suave">
                        {w.skills_declared.length ? w.skills_declared.map((s) => skillLabel(s, catalog)).join(' · ') : 'Sin actividades declaradas'}
                        {w.transport_preferences.length ? ` · transporte: ${w.transport_preferences.join(', ')}` : ''}
                      </span>
                    </Checkbox>
                  </li>
                ))}
              </ul>
            )}

            <div className="sticky bottom-20 mt-4 rounded-xl border border-linea bg-white p-4 lg:bottom-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="text-[15px]">
                  <Chip tone="warn">{selected.size}</Chip> <span className="ml-1">{selected.size === 1 ? 'oferta seleccionada' : 'ofertas seleccionadas'} · no son cupos confirmados</span>
                </p>
                <div className="flex gap-2">
                  <Button variant="secondary" onClick={() => navigate(`/faenas/${encodeURIComponent(id)}`)}>
                    Volver
                  </Button>
                  <Button disabled={selected.size === 0} busy={send.busy} onClick={() => void submit()}>
                    Enviar {selected.size || ''} {selected.size === 1 ? 'oferta' : 'ofertas'}
                  </Button>
                </div>
              </div>
              {send.error && <div className="mt-3"><ErrorState compact error={send.error} onRetry={data.reload} /></div>}
            </div>
          </>
        );
      }}
    </Loadable>
  );
}
