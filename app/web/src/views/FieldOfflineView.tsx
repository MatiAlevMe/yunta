import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  CloudOff,
  LogIn,
  LogOut as LogOutIcon,
  RefreshCw,
  ShieldAlert,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import type { YuntaApiClient } from '../api';
import { ErrorBanner } from '../components/ErrorBanner';
import { formatDateTimeInZone } from '../contracts/formatters';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type AuthUser,
  type CountryPack,
  type DashboardSnapshot,
  type LocalOfflineEvent,
  type OfflineEventType,
  type OfflineNamespace,
} from '../contracts/types';
import {
  buildNamespaceKey,
  buildUserKey,
  clearUserQueuedEvents,
  deleteQueuedEvent,
  listQueuedEvents,
  putQueuedEvent,
  recoverStuckSendingEvents,
} from '../offline/arrivalQueue';

interface FieldOfflineViewProps {
  api: YuntaApiClient;
  user: AuthUser;
  dashboard: DashboardSnapshot;
  pack: CountryPack;
  isOffline: boolean;
  simulatedAirplaneMode: boolean;
  onToggleAirplaneMode: () => void;
  onSessionExpired: (message: string) => void;
  onSynced: () => Promise<void>;
}

const MAX_RETRIES = 5;

export function FieldOfflineView({
  api,
  user,
  dashboard,
  pack,
  isOffline,
  simulatedAirplaneMode,
  onToggleAirplaneMode,
  onSessionExpired,
  onSynced,
}: FieldOfflineViewProps) {
  const namespace: OfflineNamespace = useMemo(
    () => ({
      tenant_id: user.tenant_id ?? 'T_DEMO',
      user_id: user.user_id ?? user.username ?? user.actor_id,
      actor_id: user.actor_id,
      demo_run_id: dashboard.demo_run_id,
    }),
    [user.tenant_id, user.user_id, user.username, user.actor_id, dashboard.demo_run_id],
  );

  const [queue, setQueue] = useState<LocalOfflineEvent[]>([]);
  const [proofCodeInput, setProofCodeInput] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [sessionPaused, setSessionPaused] = useState(false);
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadQueue = useCallback(async () => {
    try {
      const recovered = await recoverStuckSendingEvents(namespace);
      const items = await listQueuedEvents(namespace);
      setQueue(items);
      if (recovered > 0) {
        setNotice(
          `Se recuperaron ${recovered} evento(s) interrumpido(s) a estado PENDING manteniendo su clave idempotente.`,
        );
      }
    } catch {
      setError('No se pudo leer IndexedDB en este navegador.');
    }
  }, [namespace]);

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  const confirmedAssignments = dashboard.faenas.flatMap((faena) =>
    faena.assignments
      .filter((a) => a.state === 'CONFIRMADA' || a.state === 'ASISTIO')
      .map((a) => ({ faena, assignment: a })),
  );

  const handleCaptureEvent = async (
    eventType: OfflineEventType,
    faenaId: string,
    faenaCode: string,
    assignmentId: string,
    workerId: string,
    workerAlias: string,
    expectedVersion: number,
  ) => {
    setError(null);
    setNotice(null);

    const existing = queue.find(
      (q) =>
        q.assignment_id === assignmentId &&
        q.event_type === eventType &&
        q.demo_run_id === namespace.demo_run_id &&
        (q.state === 'PENDING' || q.state === 'SENDING' || q.state === 'SYNCED'),
    );
    if (existing) {
      setNotice(
        `Ya existe captura ${eventType} para ${workerAlias} en Faena ${faenaCode} (${existing.state}, id ${existing.local_id.slice(0, 8)}). No se duplica.`,
      );
      return;
    }

    const now = new Date().toISOString();
    const localEvent: LocalOfflineEvent = {
      local_id: crypto.randomUUID(),
      event_type: eventType,
      tenant_id: namespace.tenant_id,
      user_id: namespace.user_id,
      actor_id: namespace.actor_id,
      namespace_key: buildNamespaceKey(namespace),
      user_key: buildUserKey(namespace.tenant_id, namespace.user_id),
      assignment_id: assignmentId,
      faena_id: faenaId,
      faena_code: faenaCode,
      worker_id: workerId,
      worker_alias: workerAlias,
      occurred_at_device: now,
      device_timezone: pack.timezone,
      expected_assignment_version: expectedVersion,
      demo_run_id: namespace.demo_run_id,
      created_local_at: now,
      retry_count: 0,
      last_error: null,
      state: 'PENDING',
      server_recorded_at: null,
      conflict_server_state: null,
      proof_code: proofCodeInput[assignmentId]?.trim() || null,
    };

    try {
      await putQueuedEvent(localEvent);
      await loadQueue();
      setNotice(
        `${eventType === 'CHECKIN' ? 'Entrada' : 'Salida'} guardada en este dispositivo (${localEvent.local_id.slice(0, 8)}); aún no confirmada por Yunta.`,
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
    const pendingItems = queue.filter(
      (q) => (q.state === 'PENDING' || q.state === 'FAILED') && q.retry_count < MAX_RETRIES,
    );
    if (pendingItems.length === 0) {
      setNotice('No hay capturas pendientes elegibles de sincronización.');
      return;
    }

    setBusy(true);
    setSessionPaused(false);
    setError(null);
    setNotice(null);

    const checkins = pendingItems.filter((q) => q.event_type === 'CHECKIN');
    const checkouts = pendingItems.filter((q) => q.event_type === 'CHECKOUT');
    let syncedCount = 0;
    let conflictCount = 0;
    let failedCount = 0;

    try {
      // 1. Sincronizar CHECKIN en lote idempotente (`/api/arrivals/sync` + Proof CHECKIN en HTTP)
      if (checkins.length > 0) {
        for (const item of checkins) {
          await putQueuedEvent({ ...item, state: 'SENDING' });
        }
        await loadQueue();

        const res = await api.syncArrivals(checkins, `arrivals-${checkins.map((c) => c.local_id).join(',').slice(0, 48)}`);
        const byId = new Map(res.results.map((r) => [r.local_id, r]));

        for (const item of checkins) {
          const result = byId.get(item.local_id);
          if (!result) continue;
          if (result.status === 'SYNCED') {
            syncedCount += 1;
            // En modo HTTP, también propagamos el hecho CHECKIN a Yunta Proof con misma clave idempotente
            if (api.mode === 'http') {
              try {
                await api.recordProofEvent(item.assignment_id, {
                  kind: 'CHECKIN',
                  client_event_id: `proof-in-${item.local_id}`,
                  occurred_at: item.occurred_at_device,
                  actorMode: 'contractor',
                });
              } catch {
                // Si Proof ya tenía CHECKIN o está cerrado, la llegada sigue sincronizada sin duplicar
              }
            }
          } else if (result.status === 'CONFLICT') {
            conflictCount += 1;
          } else {
            failedCount += 1;
          }
          await putQueuedEvent({
            ...item,
            state: result.status,
            retry_count: item.retry_count + 1,
            server_recorded_at: result.server_recorded_at,
            conflict_server_state: result.current_state,
            last_error: result.status === 'SYNCED' ? null : result.message,
            // Purgar código operativo local una vez confirmado (F16)
            proof_code: result.status === 'SYNCED' ? null : item.proof_code,
          });
        }
      }

      // 2. Sincronizar CHECKOUT respetando orden: espera CHECKIN sincronizado o ya ASISTIO
      const updatedQueue = await listQueuedEvents(namespace);
      for (const item of checkouts) {
        const hasPendingCheckin = updatedQueue.some(
          (q) =>
            q.assignment_id === item.assignment_id &&
            q.event_type === 'CHECKIN' &&
            (q.state === 'PENDING' || q.state === 'SENDING' || q.state === 'CONFLICT'),
        );
        if (hasPendingCheckin) {
          await putQueuedEvent({
            ...item,
            state: 'PENDING',
            last_error: 'Salida esperando confirmación o resolución de conflicto de la entrada (F16).',
          });
          continue;
        }
        if (item.demo_run_id !== namespace.demo_run_id) {
          conflictCount += 1;
          await putQueuedEvent({
            ...item,
            state: 'CONFLICT',
            retry_count: item.retry_count + 1,
            last_error: `Época de demo distinta (${item.demo_run_id} vs ${namespace.demo_run_id}).`,
          });
          continue;
        }

        await putQueuedEvent({ ...item, state: 'SENDING' });
        try {
          const proofSummary = await api.recordProofEvent(item.assignment_id, {
            kind: 'CHECKOUT',
            client_event_id: `proof-out-${item.local_id}`,
            occurred_at: item.occurred_at_device,
            actorMode: 'contractor',
          });
          syncedCount += 1;
          await putQueuedEvent({
            ...item,
            state: 'SYNCED',
            retry_count: item.retry_count + 1,
            server_recorded_at: proofSummary.checkout_at ?? new Date().toISOString(),
            last_error: null,
            proof_code: null,
          });
        } catch (err) {
          if (err instanceof YuntaApiError && err.status === 401) {
            throw err;
          }
          if (err instanceof YuntaApiError && err.status === 409) {
            conflictCount += 1;
            await putQueuedEvent({
              ...item,
              state: 'CONFLICT',
              retry_count: item.retry_count + 1,
              last_error: err.detail.message,
            });
          } else {
            failedCount += 1;
            await putQueuedEvent({
              ...item,
              state: err instanceof YuntaApiError && !err.detail.retryable ? 'FAILED' : 'PENDING',
              retry_count: item.retry_count + 1,
              last_error: err instanceof YuntaApiError ? err.detail.message : 'Error de red sincronizando salida.',
            });
          }
        }
      }

      await loadQueue();
      await onSynced();
      setNotice(
        `Sincronización terminada: ${syncedCount} sincronizado(s), ${conflictCount} conflicto(s), ${failedCount} fallido(s).`,
      );
    } catch (err) {
      if (err instanceof YuntaApiError && err.status === 401) {
        for (const item of pendingItems) {
          await putQueuedEvent({
            ...item,
            state: 'PENDING',
            last_error: 'Sesión expirada (401): inicia sesión nuevamente para sincronizar sin perder esta captura.',
          });
        }
        await loadQueue();
        setSessionPaused(true);
        onSessionExpired(
          'Tu sesión expiró al sincronizar. Tus capturas pendientes se conservaron seguras en IndexedDB; vuelve a iniciar sesión para reanudar.',
        );
        return;
      }

      for (const item of pendingItems) {
        const latest = (await listQueuedEvents(namespace)).find((q) => q.local_id === item.local_id);
        if (latest && latest.state === 'SENDING') {
          await putQueuedEvent({
            ...latest,
            state: 'PENDING',
            retry_count: latest.retry_count + 1,
            last_error: 'Error de red/servidor al sincronizar; pendiente de reintento con la misma clave.',
          });
        }
      }
      await loadQueue();
      setError(
        err instanceof YuntaApiError
          ? err.detail
          : 'Fallo al sincronizar; los eventos siguen pendientes en IndexedDB.',
      );
    } finally {
      setBusy(false);
    }
  };

  const handleRetrySingle = async (item: LocalOfflineEvent) => {
    await putQueuedEvent({ ...item, state: 'PENDING', retry_count: 0, last_error: null });
    await loadQueue();
    setNotice(`Evento ${item.local_id.slice(0, 8)} reencolado para reintento manual.`);
  };

  const handleDismissItem = async (localId: string) => {
    await deleteQueuedEvent(localId);
    await loadQueue();
  };

  const handleClearQueue = async () => {
    await clearUserQueuedEvents(namespace.tenant_id, namespace.user_id);
    await loadQueue();
    setNotice('Cola local de IndexedDB limpiada para este usuario/tenant.');
  };

  const pendingCount = queue.filter((q) => q.state === 'PENDING' || q.state === 'FAILED').length;
  const conflictCount = queue.filter((q) => q.state === 'CONFLICT').length;

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-xl font-extrabold text-slate-950">
              Terreno (/terreno) — Entrada y salida sin señal (F16)
            </h1>
            <p className="mt-1 text-xs text-slate-600">
              IndexedDB v2 aislado por <code>tenant={namespace.tenant_id}</code> ·{' '}
              <code>usuario={namespace.user_id}</code> · <code>época={namespace.demo_run_id || 'local'}</code>.
              Claves idempotentes estables; sin confirmación optimista de cupos.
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
            ? 'Sin conexión: puedes registrar entradas y salidas en IndexedDB; no puedes confirmar ni reasignar cupos.'
            : 'Conectado: las entradas y salidas guardadas en este dispositivo pueden sincronizarse idempotente con el servidor.'}
        </div>
      </section>

      {sessionPaused && (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-amber-500 bg-amber-50 p-3 text-sm font-semibold text-amber-950">
          <ShieldAlert className="h-5 w-5 shrink-0" aria-hidden="true" />
          Sesión expirada: los eventos locales permanecen intactos hasta que vuelvas a iniciar sesión.
        </div>
      )}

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
          Confirmados habilitados para captura de entrada (CHECKIN) y salida (CHECKOUT)
        </h2>
        <p className="mt-1 text-xs text-slate-600">
          Cada registro se persiste primero en IndexedDB como <code>PENDING</code>. Al sincronizar, la salida
          espera a que la entrada esté confirmada sin conflictos.
        </p>

        <div className="mt-3 grid gap-3 md:grid-cols-2">
          {confirmedAssignments.length === 0 ? (
            <p className="text-xs text-slate-600 md:col-span-2">
              Aún no hay asignaciones CONFIRMADAS en caché para capturar llegadas/salidas.
            </p>
          ) : (
            confirmedAssignments.map(({ faena, assignment }) => (
              <div
                key={assignment.id}
                className="space-y-2.5 rounded-lg border border-slate-200 bg-slate-50 p-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-bold text-slate-950">
                      {assignment.worker_alias} · Faena {faena.code}
                    </p>
                    <p className="text-xs text-slate-600">
                      Estado servidor: <strong>{assignment.state}</strong> · v{assignment.version}
                    </p>
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <input
                    value={proofCodeInput[assignment.id] ?? ''}
                    onChange={(e) =>
                      setProofCodeInput((prev) => ({ ...prev, [assignment.id]: e.target.value }))
                    }
                    placeholder="Código Proof opcional (no valida offline)"
                    aria-label={`Código Proof opcional para ${assignment.worker_alias}`}
                    className="min-w-44 flex-1 rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                  />
                  <button
                    type="button"
                    disabled={assignment.state === 'ASISTIO' || busy}
                    onClick={() =>
                      void handleCaptureEvent(
                        'CHECKIN',
                        faena.id,
                        faena.code,
                        assignment.id,
                        assignment.worker_id,
                        assignment.worker_alias,
                        assignment.version,
                      )
                    }
                    className="inline-flex items-center gap-1 rounded-md bg-slate-900 px-3 py-1.5 text-xs font-bold text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <LogIn className="h-3.5 w-3.5" aria-hidden="true" />
                    {assignment.state === 'ASISTIO' ? 'Entrada ya sync' : 'Registrar entrada'}
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      void handleCaptureEvent(
                        'CHECKOUT',
                        faena.id,
                        faena.code,
                        assignment.id,
                        assignment.worker_id,
                        assignment.worker_alias,
                        assignment.version,
                      )
                    }
                    className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-white px-3 py-1.5 text-xs font-bold text-slate-900 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <LogOutIcon className="h-3.5 w-3.5" aria-hidden="true" />
                    Registrar salida
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </section>

      {/* Cola IndexedDB aislada */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
          <div>
            <h2 className="text-base font-extrabold text-slate-950">
              Cola persistente aislada (IndexedDB · {pendingCount} pendiente(s) · {conflictCount} conflicto(s))
            </h2>
            <p className="text-xs text-slate-600">
              Si un cupo fue cancelado o cambió de época mientras estabas sin señal, el servidor devuelve{' '}
              <code>CONFLICT</code> sin resucitar ni sobrescribir el estado real.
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
                Limpiar mi cola local
              </button>
            )}
          </div>
        </div>

        {queue.length === 0 ? (
          <p className="mt-3 text-xs text-slate-600">No hay eventos locales guardados para esta sesión.</p>
        ) : (
          <ul className="mt-3 space-y-2.5 text-xs">
            {queue.map((item) => {
              const staleEpoch = item.demo_run_id !== namespace.demo_run_id;
              return (
                <li
                  key={item.local_id}
                  className={`rounded-lg border p-3 ${
                    item.state === 'CONFLICT' || staleEpoch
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
                      [{item.event_type}] {item.worker_alias} · Faena {item.faena_code} · Estado: {item.state}
                      {staleEpoch && ' (ÉPOCA ANTERIOR)'}
                    </span>
                    <span className="font-mono text-[11px]">
                      id: {item.local_id.slice(0, 12)} · intentos: {item.retry_count}/{MAX_RETRIES}
                    </span>
                  </div>
                  <p className="mt-1">
                    Hora dispositivo: {formatDateTimeInZone(item.occurred_at_device, pack)}
                    {item.server_recorded_at
                      ? ` · Hora servidor: ${formatDateTimeInZone(item.server_recorded_at, pack)}`
                      : ' · Guardado en este dispositivo; aún no confirmado por Yunta.'}
                  </p>
                  {item.last_error && (
                    <p className="mt-1 font-bold">
                      Detalle: {item.last_error}
                      {item.conflict_server_state ? ` (Estado servidor: ${item.conflict_server_state})` : ''}
                    </p>
                  )}
                  <div className="mt-2 flex flex-wrap gap-2">
                    {(item.state === 'FAILED' || (item.state === 'PENDING' && item.retry_count >= MAX_RETRIES)) && (
                      <button
                        type="button"
                        onClick={() => void handleRetrySingle(item)}
                        className="rounded border border-slate-400 bg-white px-2 py-1 text-[11px] font-bold text-slate-900 hover:bg-slate-100"
                      >
                        Reintentar manualmente
                      </button>
                    )}
                    {(item.state === 'CONFLICT' || item.state === 'SYNCED' || item.state === 'FAILED') && (
                      <button
                        type="button"
                        onClick={() => void handleDismissItem(item.local_id)}
                        className="rounded border border-slate-300 bg-white px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
                      >
                        Quitar de la lista
                      </button>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </div>
  );
}
