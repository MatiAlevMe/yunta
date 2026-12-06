import { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  CloudOff,
  RefreshCw,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import type { YuntaApiClient } from '../api';
import { ErrorBanner } from '../components/ErrorBanner';
import { formatDateTimeInZone } from '../contracts/formatters';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type CountryPack,
  type DashboardSnapshot,
  type LocalArrivalEvent,
} from '../contracts/types';
import {
  clearQueuedArrivals,
  listQueuedArrivals,
  putQueuedArrival,
} from '../offline/arrivalQueue';

interface FieldOfflineViewProps {
  api: YuntaApiClient;
  dashboard: DashboardSnapshot;
  pack: CountryPack;
  isOffline: boolean;
  simulatedAirplaneMode: boolean;
  onToggleAirplaneMode: () => void;
  onSynced: () => Promise<void>;
}

export function FieldOfflineView({
  api,
  dashboard,
  pack,
  isOffline,
  simulatedAirplaneMode,
  onToggleAirplaneMode,
  onSynced,
}: FieldOfflineViewProps) {
  const [queue, setQueue] = useState<LocalArrivalEvent[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadQueue = useCallback(async () => {
    try {
      const items = await listQueuedArrivals();
      setQueue(items);
    } catch {
      setError('No se pudo leer IndexedDB en este navegador.');
    }
  }, []);

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  const confirmedAssignments = dashboard.faenas.flatMap((faena) =>
    faena.assignments
      .filter((a) => a.state === 'CONFIRMADA' || a.state === 'ASISTIO')
      .map((a) => ({ faena, assignment: a })),
  );

  const handleCaptureLocalArrival = async (
    faenaId: string,
    faenaCode: 'A' | 'B',
    assignmentId: string,
    workerId: string,
    workerAlias: string,
    expectedVersion: number,
  ) => {
    setError(null);
    setNotice(null);

    const existingPending = queue.find(
      (q) =>
        q.assignment_id === assignmentId &&
        q.demo_run_id === dashboard.demo_run_id &&
        (q.state === 'PENDING' || q.state === 'SENDING' || q.state === 'SYNCED'),
    );

    if (existingPending) {
      setNotice(
        `Ya existe una captura local para ${workerAlias} en Faena ${faenaCode} (${existingPending.state}, local_id ${existingPending.local_id.slice(0, 8)}). No se duplica.`,
      );
      return;
    }

    const now = new Date().toISOString();
    const localEvent: LocalArrivalEvent = {
      local_id: crypto.randomUUID(),
      assignment_id: assignmentId,
      faena_id: faenaId,
      faena_code: faenaCode,
      worker_id: workerId,
      worker_alias: workerAlias,
      occurred_at_device: now,
      device_timezone: pack.timezone,
      expected_assignment_version: expectedVersion,
      demo_run_id: dashboard.demo_run_id,
      created_local_at: now,
      retry_count: 0,
      last_error: null,
      state: 'PENDING',
      server_recorded_at: null,
      conflict_server_state: null,
    };

    try {
      await putQueuedArrival(localEvent);
      await loadQueue();
      setNotice(
        `Guardado en este dispositivo (${localEvent.local_id.slice(0, 8)}); aún no confirmado por Yunta.`,
      );
    } catch {
      setError('No se pudo guardar en IndexedDB.');
    }
  };

  const handleSyncPending = async () => {
    if (isOffline) {
      setError('Sin conexión: desactiva el modo avión o recupera red para sincronizar.');
      return;
    }
    const pendingItems = queue.filter((q) => q.state === 'PENDING' || q.state === 'FAILED');
    if (pendingItems.length === 0) {
      setNotice('No hay capturas pendientes de sincronización.');
      return;
    }

    setBusy(true);
    setError(null);
    setNotice(null);

    try {
      for (const item of pendingItems) {
        await putQueuedArrival({ ...item, state: 'SENDING' });
      }
      await loadQueue();

      const res = await api.syncArrivals(pendingItems, crypto.randomUUID());
      const byId = new Map(res.results.map((r) => [r.local_id, r]));

      for (const item of pendingItems) {
        const result = byId.get(item.local_id);
        if (!result) continue;
        await putQueuedArrival({
          ...item,
          state: result.status,
          retry_count: item.retry_count + 1,
          server_recorded_at: result.server_recorded_at,
          conflict_server_state: result.current_state,
          last_error: result.status === 'SYNCED' ? null : result.message,
        });
      }

      await loadQueue();
      await onSynced();
      setNotice(`Sincronización procesada para ${res.results.length} captura(s).`);
    } catch (err) {
      for (const item of pendingItems) {
        await putQueuedArrival({
          ...item,
          state: 'PENDING',
          retry_count: item.retry_count + 1,
          last_error: 'Error de red/servidor al sincronizar; pendiente de reintento.',
        });
      }
      await loadQueue();
      if (err instanceof YuntaApiError) {
        setError(err.detail);
      } else {
        setError('Fallo al sincronizar llegadas; los eventos siguen pendientes en IndexedDB.');
      }
    } finally {
      setBusy(false);
    }
  };

  const handleClearQueue = async () => {
    await clearQueuedArrivals();
    await loadQueue();
    setNotice('Cola local de IndexedDB limpiada.');
  };

  const pendingCount = queue.filter((q) => q.state === 'PENDING' || q.state === 'FAILED').length;

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-xl font-extrabold text-slate-950">
              Terreno (/terreno) — Captura local de llegada sin señal
            </h1>
            <p className="mt-1 text-xs text-slate-600">
              Regla D5 / D11 / FR-10: captura local persistente en IndexedDB con identificador único
              (<code>local_id</code>) y sincronización explícita idempotente. Sin NFC.
            </p>
          </div>

          <button
            type="button"
            onClick={onToggleAirplaneMode}
            aria-pressed={simulatedAirplaneMode}
            className={`inline-flex items-center gap-2 rounded-md px-3.5 py-2 text-xs font-bold transition ${
              simulatedAirplaneMode
                ? 'bg-rose-700 text-white hover:bg-rose-800'
                : 'border border-slate-300 bg-white text-slate-900 hover:bg-slate-100'
            }`}
          >
            <CloudOff className="h-4 w-4" aria-hidden="true" />
            {simulatedAirplaneMode ? 'Modo avión simulado ACTIVO' : 'Activar modo avión simulado'}
          </button>
        </div>

        <div
          role="status"
          className={`mt-3 rounded-lg border px-3.5 py-2.5 text-sm font-semibold ${
            isOffline
              ? 'border-amber-500 bg-amber-100 text-amber-950'
              : 'border-emerald-700 bg-emerald-50 text-emerald-950'
          }`}
        >
          {isOffline
            ? 'Sin conexión: puedes registrar llegadas locales en IndexedDB, no confirmar ni reasignar cupos.'
            : 'Conectado: las llegadas guardadas en este dispositivo pueden sincronizarse con el servidor.'}
        </div>
      </section>

      <ErrorBanner error={error} onDismiss={() => setError(null)} />

      {notice && (
        <div
          role="status"
          className="rounded-lg border border-blue-700 bg-blue-50 px-4 py-3 text-sm font-medium text-blue-950"
        >
          {notice}
        </div>
      )}

      {/* Lista cacheada de confirmados */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <h2 className="text-base font-extrabold text-slate-950">
          Confirmados habilitados para captura de llegada
        </h2>
        <p className="mt-1 text-xs text-slate-600">
          El botón guarda primero en IndexedDB como <code>PENDING</code>. Prueba activar modo avión,
          registrar una llegada, recargar la página y luego sincronizar.
        </p>

        <div className="mt-3 grid gap-3 md:grid-cols-2">
          {confirmedAssignments.length === 0 ? (
            <p className="text-xs text-slate-600 md:col-span-2">
              Aún no hay asignaciones CONFIRMADAS para capturar llegadas. Confirma al menos un cupo
              en Contratista/Trabajador para probar la cola offline.
            </p>
          ) : (
            confirmedAssignments.map(({ faena, assignment }) => (
              <div
                key={assignment.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3"
              >
                <div>
                  <p className="text-sm font-bold text-slate-950">
                    {assignment.worker_alias} · Faena {faena.code}
                  </p>
                  <p className="text-xs text-slate-600">
                    Estado servidor: <strong>{assignment.state}</strong> · v{assignment.version}
                  </p>
                </div>
                <button
                  type="button"
                  disabled={assignment.state === 'ASISTIO' || busy}
                  onClick={() =>
                    void handleCaptureLocalArrival(
                      faena.id,
                      faena.code,
                      assignment.id,
                      assignment.worker_id,
                      assignment.worker_alias,
                      assignment.version,
                    )
                  }
                  className="rounded-md bg-slate-900 px-3 py-2 text-xs font-bold text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {assignment.state === 'ASISTIO' ? 'Ya sincronizado' : 'Registrar llegada local'}
                </button>
              </div>
            ))
          )}
        </div>
      </section>

      {/* Cola IndexedDB */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
          <div>
            <h2 className="text-base font-extrabold text-slate-950">
              Cola persistente en dispositivo (IndexedDB · {pendingCount} pendiente(s))
            </h2>
            <p className="text-xs text-slate-600">
              Si un cupo fue cancelado en servidor mientras estabas offline, el servidor devuelve{' '}
              <code>CONFLICT</code> sin sobrescribir en silencio.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={busy || isOffline || pendingCount === 0}
              onClick={() => void handleSyncPending()}
              className="inline-flex items-center gap-1.5 rounded-md bg-blue-700 px-3.5 py-2 text-xs font-bold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {busy ? (
                <RefreshCw className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
              ) : (
                <UploadCloud className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              Sincronizar pendientes ({pendingCount})
            </button>

            {queue.length > 0 && (
              <button
                type="button"
                disabled={busy}
                onClick={() => void handleClearQueue()}
                className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-100"
              >
                <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                Limpiar cola local
              </button>
            )}
          </div>
        </div>

        {queue.length === 0 ? (
          <p className="mt-3 text-xs text-slate-600">No hay eventos locales guardados.</p>
        ) : (
          <ul className="mt-3 space-y-2.5 text-xs">
            {queue.map((item) => (
              <li
                key={item.local_id}
                className={`rounded-lg border p-3 ${
                  item.state === 'CONFLICT'
                    ? 'border-rose-700 bg-rose-50 text-rose-950'
                    : item.state === 'SYNCED'
                      ? 'border-emerald-700 bg-emerald-50 text-emerald-950'
                      : 'border-amber-500 bg-amber-50 text-amber-950'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="flex items-center gap-1.5 font-bold">
                    {item.state === 'SYNCED' ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-800" aria-hidden="true" />
                    ) : (
                      <AlertTriangle className="h-4 w-4" aria-hidden="true" />
                    )}
                    {item.worker_alias} · Faena {item.faena_code} · Estado cola: {item.state}
                  </span>
                  <span className="font-mono text-[11px]">local_id: {item.local_id}</span>
                </div>
                <p className="mt-1">
                  Hora declarada dispositivo: {formatDateTimeInZone(item.occurred_at_device, pack)}
                  {item.server_recorded_at
                    ? ` · Hora servidor: ${formatDateTimeInZone(item.server_recorded_at, pack)}`
                    : ' · Guardado en este dispositivo; aún no confirmado por Yunta.'}
                </p>
                {item.last_error && (
                  <p className="mt-1 font-bold">
                    Detalle: {item.last_error}
                    {item.conflict_server_state
                      ? ` (Estado servidor: ${item.conflict_server_state})`
                      : ''}
                  </p>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
