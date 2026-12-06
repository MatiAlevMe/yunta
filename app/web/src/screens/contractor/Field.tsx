import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, CloudOff, Wifi } from 'lucide-react';
import type { AssignmentRecord, DashboardSnapshot, LocalArrivalEvent } from '../../contracts/types';
import { fmtDay, fmtTime, newKey, todayLocal } from '../../app/format';
import { useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { listQueuedArrivals, putQueuedArrival } from '../../offline/fieldArrivalQueue';
import { BackButton, Button, Card, Chip, Notice, SelectField } from '../../ui/primitives';
import { EmptyState, ErrorState, Loadable } from '../../ui/states';

function useOnline() {
  const [online, setOnline] = useState(() => navigator.onLine);
  useEffect(() => {
    const on = () => setOnline(true);
    const off = () => setOnline(false);
    window.addEventListener('online', on);
    window.addEventListener('offline', off);
    return () => {
      window.removeEventListener('online', on);
      window.removeEventListener('offline', off);
    };
  }, []);
  return online;
}

/** F01–F04 · Asistencia en terreno: IndexedDB antes de informar éxito local; sincronización explícita. */
export function Field() {
  useTitle('Terreno');
  const online = useOnline();
  const dash = useRemote((api) => api.getDashboard(todayLocal()), []);
  const [queue, setQueue] = useState<LocalArrivalEvent[]>([]);
  const [queueError, setQueueError] = useState<string | null>(null);
  const [faenaId, setFaenaId] = useState('');
  const [saved, setSaved] = useState<LocalArrivalEvent | null>(null);
  const [synced, setSynced] = useState<{ ok: LocalArrivalEvent[]; conflict: LocalArrivalEvent[]; failed: LocalArrivalEvent[] } | null>(null);
  const sync = useAction();

  const refreshQueue = useCallback(async () => {
    try {
      setQueue(await listQueuedArrivals());
      setQueueError(null);
    } catch (e) {
      setQueueError(e instanceof Error ? e.message : 'No se pudo leer la cola local.');
    }
  }, []);
  useEffect(() => {
    void refreshQueue();
  }, [refreshQueue]);

  async function register(d: DashboardSnapshot, a: AssignmentRecord) {
    const local: LocalArrivalEvent = {
      local_id: newKey(),
      assignment_id: a.id,
      faena_id: a.faena_id,
      faena_code: a.faena_code,
      worker_id: a.worker_id,
      worker_alias: a.worker_alias,
      occurred_at_device: new Date().toISOString(),
      device_timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'America/Santiago',
      expected_assignment_version: a.version,
      demo_run_id: d.demo_run_id,
      created_local_at: new Date().toISOString(),
      retry_count: 0,
      last_error: null,
      state: 'PENDING',
      server_recorded_at: null,
      conflict_server_state: null,
    };
    try {
      await putQueuedArrival(local);
      await refreshQueue();
      setSaved(local);
    } catch (e) {
      setQueueError(e instanceof Error ? e.message : 'No se pudo guardar en el dispositivo.');
    }
  }

  async function runSync() {
    const pending = queue.filter((q) => q.state === 'PENDING' || q.state === 'FAILED');
    if (pending.length === 0) return;
    const res = await sync.run((api) => api.syncArrivals(pending, newKey()));
    if (!res) return;
    const byId = new Map(res.results.map((r) => [r.local_id, r]));
    const out = { ok: [] as LocalArrivalEvent[], conflict: [] as LocalArrivalEvent[], failed: [] as LocalArrivalEvent[] };
    for (const item of pending) {
      const r = byId.get(item.local_id);
      const next: LocalArrivalEvent = r
        ? { ...item, state: r.status, server_recorded_at: r.server_recorded_at, conflict_server_state: r.current_state, last_error: r.status === 'SYNCED' ? null : r.message }
        : { ...item, state: 'FAILED', retry_count: item.retry_count + 1, last_error: 'Sin respuesta del servidor para este registro.' };
      await putQueuedArrival(next);
      (next.state === 'SYNCED' ? out.ok : next.state === 'CONFLICT' ? out.conflict : out.failed).push(next);
    }
    await refreshQueue();
    setSynced(out);
    dash.reload();
  }

  const pending = queue.filter((q) => q.state === 'PENDING' || q.state === 'FAILED');

  return (
    <div className="mx-auto max-w-[480px]">
      <div className="mb-4 flex items-center justify-between gap-2">
        <h1 className="text-2xl font-black">Llegadas en terreno</h1>
        <Chip tone={online ? 'ok' : 'neutral'}>
          {online ? <Wifi className="mr-1 h-3.5 w-3.5" aria-hidden="true" /> : <CloudOff className="mr-1 h-3.5 w-3.5" aria-hidden="true" />}
          {online ? 'Con conexión' : 'Sin conexión'}
        </Chip>
      </div>
      {queueError && <Notice tone="error" className="mb-3" title="Almacenamiento local no disponible">{queueError}</Notice>}

      {saved ? (
        <Card>
          <BackButton label="Volver" onClick={() => setSaved(null)} />
          <div className="mt-2 flex items-center gap-2">
            <CheckCircle2 className="h-6 w-6 text-accion" aria-hidden="true" />
            <h2 className="text-xl font-black">Llegada registrada</h2>
          </div>
          <p className="text-sm text-suave">
            {saved.worker_alias} · {fmtDay(saved.occurred_at_device)} · {fmtTime(saved.occurred_at_device)}
          </p>
          <Notice tone="ok" className="mt-3" title="Guardado en este dispositivo" />
          <Notice tone="warn" className="mt-2" title="Pendiente de sincronizar">
            {online ? 'Aún no se registró en el servidor. Sincroniza cuando termines.' : 'Sin conexión. Aún no se registró en el servidor.'}
          </Notice>
          <Button block className="mt-4" onClick={() => setSaved(null)}>
            Volver a llegadas
          </Button>
        </Card>
      ) : synced ? (
        <Card>
          <h2 className="text-xl font-black">Resultado de sincronización</h2>
          {synced.ok.length > 0 && (
            <Notice tone="ok" className="mt-3" title={`${synced.ok.length} ${synced.ok.length === 1 ? 'llegada sincronizada' : 'llegadas sincronizadas'}`}>
              {synced.ok.map((s) => `${s.worker_alias} · ${fmtTime(s.occurred_at_device)}`).join(' · ')}
            </Notice>
          )}
          {synced.conflict.length > 0 && (
            <Notice tone="warn" className="mt-3" title={`${synced.conflict.length} ${synced.conflict.length === 1 ? 'registro en conflicto' : 'registros en conflicto'}`}>
              {synced.conflict.map((s) => `${s.worker_alias}: ${s.last_error ?? 'el cupo cambió antes de sincronizar'}`).join(' · ')}. Conservamos el registro local; revisa el estado actualizado antes de resolverlo.
            </Notice>
          )}
          {synced.failed.length > 0 && (
            <Notice tone="error" className="mt-3" title={`${synced.failed.length} sin sincronizar`}>
              {synced.failed.map((s) => `${s.worker_alias}: ${s.last_error}`).join(' · ')}
            </Notice>
          )}
          <Button block variant="secondary" className="mt-4" onClick={() => setSynced(null)}>
            Volver a llegadas
          </Button>
        </Card>
      ) : (
        <Loadable state={dash}>
          {(d) => {
            const faenas = d.faenas.filter((f) => f.assignments.some((a) => a.state === 'CONFIRMADA' || a.state === 'ASISTIO'));
            const fid = faenaId || faenas[0]?.id || '';
            const f = faenas.find((x) => x.id === fid);
            const people = f?.assignments.filter((a) => a.state === 'CONFIRMADA' || a.state === 'ASISTIO') ?? [];
            if (faenas.length === 0) return <EmptyState title="Sin personas confirmadas">Las llegadas se registran para cupos confirmados.</EmptyState>;
            return (
              <>
                <SelectField label="Faena" value={fid} onChange={(e) => setFaenaId(e.target.value)}>
                  {faenas.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.title} · {fmtDay(x.start_at)}
                    </option>
                  ))}
                </SelectField>
                <p className="mb-2 mt-3 text-sm text-suave">{people.length} personas confirmadas</p>
                <ul className="divide-y divide-linea rounded-xl border border-linea bg-white">
                  {people.map((a) => {
                    const local = queue.find((q) => q.assignment_id === a.id && q.demo_run_id === d.demo_run_id);
                    const state = a.state === 'ASISTIO' ? 'Llegada en servidor' : local?.state === 'SYNCED' ? 'Sincronizada' : local?.state === 'CONFLICT' ? 'En conflicto' : local ? 'Registrada localmente' : 'Pendiente de llegada';
                    return (
                      <li key={a.id} className="flex items-center justify-between gap-3 px-4 py-3">
                        <div>
                          <p className="font-bold">{a.worker_alias}</p>
                          <p className="text-sm text-suave">{state}</p>
                        </div>
                        {!local && a.state !== 'ASISTIO' ? (
                          <Button size="lg" onClick={() => void register(d, a)}>
                            Registrar
                          </Button>
                        ) : (
                          <Chip tone={local?.state === 'CONFLICT' ? 'warn' : 'ok'}>{local?.state === 'CONFLICT' ? 'Revisar' : 'Hecho'}</Chip>
                        )}
                      </li>
                    );
                  })}
                </ul>
                {pending.length > 0 && (
                  <Card tone={online ? 'menta' : 'panel'} className="mt-4">
                    <p className="font-bold">{online ? 'Conexión disponible' : 'Sin conexión'}</p>
                    <p className="text-sm text-suave">
                      {pending.length} {pending.length === 1 ? 'registro pendiente' : 'registros pendientes'} de sincronizar
                    </p>
                    <ul className="mt-2 text-sm">
                      {pending.map((p) => (
                        <li key={p.local_id}>
                          {p.worker_alias} · {fmtTime(p.occurred_at_device)} · Guardado local
                        </li>
                      ))}
                    </ul>
                    {sync.error && <div className="mt-2"><ErrorState compact error={sync.error} /></div>}
                    <Button block size="lg" className="mt-3" disabled={!online} busy={sync.busy} onClick={() => void runSync()}>
                      Sincronizar {pending.length} {pending.length === 1 ? 'registro' : 'registros'}
                    </Button>
                  </Card>
                )}
              </>
            );
          }}
        </Loadable>
      )}
    </div>
  );
}
