import { useEffect, useState } from 'react';
import {
  Activity,
  ArrowRight,
  Clock,
  History,
  MapPin,
  MessageSquare,
  RefreshCw,
  RotateCcw,
  Send,
  Users,
  XCircle,
} from 'lucide-react';
import type { YuntaApiClient } from '../api';
import { CapacityBar } from '../components/CapacityBar';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { ContractorAgentsPanel } from '../components/ContractorAgentsPanel';
import { ErrorBanner } from '../components/ErrorBanner';
import { OperationalDashboardPanel } from '../components/OperationalDashboardPanel';
import { AssignmentStatusChip, DeliveryStatusChip } from '../components/StatusChip';
import {
  formatDateTimeInZone,
  formatDeclaredPay,
  formatHalfOpenInterval,
} from '../contracts/formatters';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type AssignmentRecord,
  type CapabilitiesResponse,
  type CountryPack,
  type DashboardSnapshot,
  type ContractorWorkerPassport,
  type RecoveryPlanResponse,
  type WorkerDirectoryItem,
} from '../contracts/types';
import { DEMO_WORKERS } from '../fixtures/demoScenario';

interface ContractorViewProps {
  api: YuntaApiClient;
  dashboard: DashboardSnapshot;
  capabilities: CapabilitiesResponse;
  pack: CountryPack;
  isOffline: boolean;
  onRefresh: () => Promise<void>;
  onOpenWorker: (workerId: string) => void;
  onNavigateTab?: (tab: 'intelligence' | 'trust' | 'simulation') => void;
  readOnly: boolean;
}

function channelLabel(mode: string): string {
  if (mode === 'whatsapp') return 'WhatsApp Cloud API';
  if (mode === 'twilio_whatsapp') return 'WhatsApp (Twilio Sandbox)';
  if (mode === 'simulated') return 'canal simulado';
  return mode;
}

export function ContractorView({
  api,
  dashboard,
  capabilities,
  pack,
  isOffline,
  onRefresh,
  onOpenWorker,
  onNavigateTab,
  readOnly,
}: ContractorViewProps) {
  const [selectedFaenaId, setSelectedFaenaId] = useState<string>(
    dashboard.faenas[0]?.id ?? 'FAENA-A',
  );
  const [cancelTarget, setCancelTarget] = useState<AssignmentRecord | null>(null);
  const [offerWorkerId, setOfferWorkerId] = useState<string>('');
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);
  const [actionNotice, setActionNotice] = useState<string | null>(null);
  const [passport, setPassport] = useState<ContractorWorkerPassport | null>(null);
  const [passportBusy, setPassportBusy] = useState(false);
  const [directoryWorkers, setDirectoryWorkers] = useState<WorkerDirectoryItem[]>([]);
  const [recoveryPlan, setRecoveryPlan] = useState<RecoveryPlanResponse | null>(null);

  const selectedFaena =
    dashboard.faenas.find((f) => f.id === selectedFaenaId) ?? dashboard.faenas[0];

  useEffect(() => {
    if (isOffline || api.mode !== 'http') return;
    void api
      .listWorkers()
      .then((res) => setDirectoryWorkers(res.workers))
      .catch(() => {
        // Fallback silencioso a listado existente
      });
  }, [api, dashboard.snapshot_version, isOffline]);

  const handleLoadRecoveryPlan = async (faenaId: string) => {
    if (isOffline) {
      setError('Sin conexión: no se puede consultar el plan Smart Recovery offline.');
      return;
    }
    setBusyAction(`plan-${faenaId}`);
    setError(null);
    try {
      setRecoveryPlan(await api.getRecoveryPlan(faenaId));
    } catch (err) {
      setError(err instanceof YuntaApiError ? err.detail : 'No se pudo cargar el plan Smart Recovery.');
    } finally {
      setBusyAction(null);
    }
  };

  const openPassport = async (workerId: string) => {
    setPassportBusy(true);
    setError(null);
    try {
      setPassport(await api.getContractorWorkerPassport(workerId));
    } catch (err) {
      setError(err instanceof YuntaApiError ? err.detail : 'No se pudo consultar el Pasaporte Laboral.');
    } finally {
      setPassportBusy(false);
    }
  };

  const workerSource =
    directoryWorkers.length > 0
      ? directoryWorkers.map((w) => ({
          id: w.id,
          zone_label: `${w.alias} (${w.skills_declared.join(', ') || 'sin habilidades'})`,
        }))
      : api.mode === 'mock'
        ? DEMO_WORKERS.map((w) => ({ id: w.id, zone_label: w.zone_label }))
        : [];

  const eligibleWorkers = selectedFaena
    ? workerSource.filter(
        (worker) =>
          !selectedFaena.assignments.some(
            (assignment) =>
              assignment.worker_id === worker.id &&
              ['OFERTA_ENVIADA', 'EN_ESPERA', 'CONFIRMADA', 'ASISTIO'].includes(
                assignment.state,
              ),
          ),
      )
    : [];

  const handleConfirmCancel = async (reason: string) => {
    if (!cancelTarget) return;
    if (isOffline) {
      setError('Sin conexión: no se pueden cancelar cupos en modo offline.');
      return;
    }
    setBusyAction(`cancel-${cancelTarget.id}`);
    setError(null);
    setActionNotice(null);
    try {
      const idempotencyKey = crypto.randomUUID();
      const updated = await api.cancelAssignment(cancelTarget.id, {
        expected_version: cancelTarget.version,
        actor_role: 'CONTRACTOR',
        reason,
        idempotency_key: idempotencyKey,
      });
      setCancelTarget(null);
      await onRefresh();
      setActionNotice(
        `Cancelación confirmada por servidor para ${updated.worker_alias}. El cupo quedó libre; usa el botón de recuperación de la faena para ofrecerlo al siguiente compatible.`,
      );
    } catch (err) {
      if (err instanceof YuntaApiError) {
        setError(err.detail);
      } else {
        setError('No se pudo completar la cancelación.');
      }
    } finally {
      setBusyAction(null);
    }
  };

  const handleRecoverFaena = async (faenaId: string, version: number) => {
    if (isOffline) {
      setError('Sin conexión: no se puede disparar recuperación sin red.');
      return;
    }
    setBusyAction(`recover-${faenaId}`);
    setError(null);
    setActionNotice(null);
    try {
      await api.recoverFaena(faenaId, {
        expected_faena_version: version,
        idempotency_key: crypto.randomUUID(),
      });
      await onRefresh();
      setActionNotice(
        `Recuperación ejecutada en servidor para ${faenaId}. Si existe lista de espera compatible, se envió 1 oferta sin autoconfirmación.`,
      );
    } catch (err) {
      if (err instanceof YuntaApiError) {
        setError(err.detail);
      } else {
        setError('Error al ejecutar recuperación en servidor.');
      }
    } finally {
      setBusyAction(null);
    }
  };

  const handleOfferWorker = async () => {
    if (!selectedFaena || !offerWorkerId) return;
    if (isOffline) {
      setError('Sin conexión: no se puede convocar sin respuesta del servidor.');
      return;
    }
    setBusyAction(`offer-${selectedFaena.id}`);
    setError(null);
    setActionNotice(null);
    try {
      await api.offerAssignment(selectedFaena.id, offerWorkerId);
      await onRefresh();
      setActionNotice(
        `Oferta enviada a ${offerWorkerId} en Faena ${selectedFaena.code}. No reserva cupo hasta que la persona acepte explícitamente.`,
      );
      setOfferWorkerId('');
    } catch (err) {
      if (err instanceof YuntaApiError) {
        setError(err.detail);
      } else {
        setError('No se pudo enviar la oferta.');
      }
    } finally {
      setBusyAction(null);
    }
  };

  const handleDispatchWhatsApp = async () => {
    if (!api.dispatchWhatsApp) return;
    if (isOffline) {
      setError('Sin conexión: no se puede despachar el outbox en modo offline.');
      return;
    }
    setBusyAction('dispatch-whatsapp');
    setError(null);
    setActionNotice(null);
    try {
      const res = await api.dispatchWhatsApp();
      await onRefresh();
      setActionNotice(
        `Outbox despachado: ${res.outbox.sent} enviado(s), ${res.outbox.audio_sent} audio(s), ${res.outbox.failed} fallido(s).`,
      );
    } catch (err) {
      if (err instanceof YuntaApiError) {
        setError(err.detail);
      } else {
        setError('No se pudo despachar el outbox de WhatsApp.');
      }
    } finally {
      setBusyAction(null);
    }
  };

  const handleResetLocalMock = async () => {
    if (!api.resetLocalMockFixtures) return;
    setBusyAction('reset-mock');
    setError(null);
    setActionNotice(null);
    try {
      await api.resetLocalMockFixtures();
      await onRefresh();
      setActionNotice(
        'Fixtures locales del navegador restaurados al estado inicial determinista (solo mock; en backend el reinicio es por CLI D13).',
      );
    } catch {
      setError('No se pudieron restaurar los fixtures locales.');
    } finally {
      setBusyAction(null);
    }
  };

  return (
    <div className="space-y-6">
      {readOnly && (
        <div
          role="status"
          className="rounded-lg border border-slate-400 bg-slate-100 px-4 py-3 text-sm font-semibold text-slate-800"
        >
          Modo solo lectura: el rol REVIEWER puede consultar el panel, pero no convocar, cancelar ni
          recuperar cupos.
        </div>
      )}
      {/* Encabezado operacional */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-extrabold text-slate-950">
                Panel operacional del contratista
              </h1>
              <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-bold text-slate-800">
                {dashboard.contractor_id}
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-600">
              Fecha operativa: <strong>{dashboard.date}</strong> · Zona: <strong>{pack.timezone}</strong> ·
              Snapshot v{dashboard.snapshot_version} · Época: <code>{dashboard.demo_run_id}</code> ·
              Última lectura: {formatDateTimeInZone(dashboard.as_of, pack)} · Procedencia:{' '}
              <strong>{dashboard.provenance}</strong>
            </p>
            <p className="mt-1 text-xs text-slate-600">
              Capacidades: cupos <code>{capabilities.capabilities.core_quotas.status}</code> ·
              WhatsApp <code>{capabilities.capabilities.whatsapp_channel.status}</code> ·
              SMS/llamada <code>{capabilities.capabilities.sms_fallback.status}</code>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={busyAction !== null}
              onClick={() => void onRefresh()}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-100 disabled:opacity-50"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Actualizar lectura
            </button>

            {api.dispatchWhatsApp &&
              capabilities.capabilities.whatsapp_channel.status !== 'DISABLED' &&
              capabilities.capabilities.whatsapp_channel.status !== 'NOT_IMPLEMENTED' && (
                <button
                  type="button"
                  disabled={busyAction !== null || isOffline}
                  onClick={() => void handleDispatchWhatsApp()}
                  className="inline-flex items-center gap-1.5 rounded-md border border-emerald-700 bg-emerald-50 px-3 py-2 text-xs font-bold text-emerald-950 hover:bg-emerald-100 disabled:opacity-50"
                >
                  <MessageSquare className="h-3.5 w-3.5" aria-hidden="true" />
                  Despachar WhatsApp
                </button>
              )}

            {api.resetLocalMockFixtures && (
              <button
                type="button"
                disabled={busyAction !== null}
                onClick={() => void handleResetLocalMock()}
                className="inline-flex items-center gap-1.5 rounded-md border border-amber-400 bg-amber-50 px-3 py-2 text-xs font-bold text-amber-950 hover:bg-amber-100 disabled:opacity-50"
              >
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                Restaurar fixtures del navegador (solo mock)
              </button>
            )}
          </div>
        </div>
      </section>

      <ErrorBanner error={error} onRetry={() => void onRefresh()} onDismiss={() => setError(null)} />

      {actionNotice && (
        <div
          role="status"
          className="rounded-lg border border-emerald-700 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-950"
        >
          {actionNotice}
        </div>
      )}

      {!readOnly && (
        <ContractorAgentsPanel
          api={api}
          selectedFaena={selectedFaena ?? null}
          isOffline={isOffline}
          onRefresh={onRefresh}
          onNotify={setActionNotice}
          onError={setError}
        />
      )}

      {busyAction && (
        <div
          role="status"
          className="rounded-lg border border-blue-700 bg-blue-50 px-4 py-2.5 text-sm font-semibold text-blue-950"
        >
          Procesando en servidor (sin confirmación optimista)...
        </div>
      )}

      {/* Dashboard operacional completo conectado a proyecciones reales + F15 separado */}
      <OperationalDashboardPanel
        api={api}
        dashboard={dashboard}
        isOffline={isOffline}
        onNavigateTab={onNavigateTab}
      />

      {/* Tarjetas Faena A y Faena B */}
      <section aria-label="Faenas activas" className="grid gap-4 lg:grid-cols-2">
        {dashboard.faenas.map((faena) => {
          const isSelected = selectedFaena?.id === faena.id;
          const hasOpenVacancy = faena.vacancies.some((v) => v.state === 'OPEN');

          return (
            <article
              key={faena.id}
              className={`rounded-xl border-2 bg-white p-4 shadow-xs transition ${
                isSelected ? 'border-blue-700' : 'border-slate-200'
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <span className="inline-block rounded bg-slate-900 px-2 py-0.5 text-xs font-bold text-white">
                    Faena {faena.code} · v{faena.version}
                  </span>
                  <h2 className="mt-1.5 text-lg font-extrabold text-slate-950">{faena.title}</h2>
                </div>
                <span className="rounded-md border border-slate-300 bg-slate-50 px-2.5 py-1 text-sm font-extrabold text-slate-950">
                  {formatDeclaredPay(faena.declared_pay_minor, faena.currency, faena.pay_unit, pack)}
                </span>
              </div>

              <div className="mt-3 grid gap-1.5 text-xs text-slate-700 sm:grid-cols-2">
                <p className="flex items-center gap-1.5">
                  <Clock className="h-3.5 w-3.5 shrink-0 text-slate-500" aria-hidden="true" />
                  <span>{formatHalfOpenInterval(faena.start_at, faena.end_at, pack)}</span>
                </p>
                <p className="flex items-center gap-1.5">
                  <MapPin className="h-3.5 w-3.5 shrink-0 text-slate-500" aria-hidden="true" />
                  <span>{faena.meeting_point_label}</span>
                </p>
              </div>

              <div className="mt-3">
                <CapacityBar
                  published={faena.capacity}
                  confirmed={faena.confirmed_count}
                  available={faena.available_count}
                  waitlist={faena.waitlist_count}
                  label={faena.title}
                />
              </div>

              <dl className="mt-3 grid grid-cols-3 gap-2 rounded-lg bg-slate-50 p-2.5 text-center text-xs sm:grid-cols-6">
                <div>
                  <dt className="text-slate-600">Publicados</dt>
                  <dd className="font-bold text-slate-950">{faena.capacity}</dd>
                </div>
                <div>
                  <dt className="text-slate-600">Confirmados</dt>
                  <dd className="font-bold text-emerald-800">{faena.confirmed_count}</dd>
                </div>
                <div>
                  <dt className="text-slate-600">Disponibles</dt>
                  <dd className="font-bold text-slate-950">{faena.available_count}</dd>
                </div>
                <div>
                  <dt className="text-slate-600">Espera</dt>
                  <dd className="font-bold text-amber-900">{faena.waitlist_count}</dd>
                </div>
                <div>
                  <dt className="text-slate-600">Ofertas</dt>
                  <dd className="font-bold text-blue-900">{faena.active_offers_count}</dd>
                </div>
                <div>
                  <dt className="text-slate-600">Cancel. / Rec.</dt>
                  <dd className="font-bold text-slate-950">
                    {faena.cancellations_count} / {faena.recovered_vacancies_count}
                  </dd>
                </div>
              </dl>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setSelectedFaenaId(faena.id);
                    setOfferWorkerId('');
                  }}
                  className={`rounded-md px-3 py-1.5 text-xs font-bold transition ${
                    isSelected
                      ? 'bg-blue-700 text-white'
                      : 'border border-slate-300 bg-white text-slate-900 hover:bg-slate-100'
                  }`}
                >
                  {isSelected ? 'Viendo detalle' : 'Ver detalle de faena'}
                </button>

                {!readOnly && hasOpenVacancy && (
                  <button
                    type="button"
                    disabled={busyAction !== null}
                    onClick={() => void handleRecoverFaena(faena.id, faena.version)}
                    className="inline-flex items-center gap-1 rounded-md border border-blue-700 bg-blue-50 px-3 py-1.5 text-xs font-bold text-blue-950 hover:bg-blue-100 disabled:opacity-50"
                  >
                    <Activity className="h-3.5 w-3.5" aria-hidden="true" />
                    Reintentar recuperación
                  </button>
                )}
              </div>
            </article>
          );
        })}
      </section>

      {/* Detalle de faena seleccionada */}
      {selectedFaena && (
        <section
          aria-label={`Detalle de ${selectedFaena.title}`}
          className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs"
        >
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3">
            <div>
              <h2 className="text-lg font-extrabold text-slate-950">
                Asignaciones y ofertas — {selectedFaena.title}
              </h2>
              <p className="text-xs text-slate-600">
                Regla D1/FR-03: "enviado" o "entregado" nunca equivale a "confirmado". Expiración demo:
                X={selectedFaena.offer_ttl_minutes_demo} min / Y={selectedFaena.travel_cutoff_minutes_demo} min antes del inicio.
              </p>
            </div>
          </div>

          {!readOnly && (
            <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-3">
              <h3 className="flex items-center gap-1.5 text-sm font-bold text-slate-950">
                <Send className="h-4 w-4 text-blue-800" aria-hidden="true" />
                Convocar trabajador
              </h3>
              <p className="mt-1 text-xs text-slate-600">
                La oferta no reserva cupo. El servidor valida compatibilidad, transporte y doble
                compromiso; la persona debe aceptar explícitamente.
              </p>
              <div className="mt-2 flex flex-wrap items-end gap-2">
                <label className="text-xs font-bold text-slate-800">
                  Trabajador sintético
                  <select
                    value={offerWorkerId}
                    onChange={(event) => setOfferWorkerId(event.target.value)}
                    className="mt-1 block rounded border border-slate-300 bg-white px-2 py-1.5 text-xs font-semibold text-slate-900"
                  >
                    <option value="">Selecciona un trabajador</option>
                    {eligibleWorkers.map((worker) => (
                      <option key={worker.id} value={worker.id}>
                        {worker.id} — {worker.zone_label}
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  type="button"
                  disabled={!offerWorkerId || busyAction !== null || isOffline}
                  onClick={() => void handleOfferWorker()}
                  className="inline-flex items-center gap-1.5 rounded-md bg-blue-700 px-3 py-2 text-xs font-bold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Send className="h-3.5 w-3.5" aria-hidden="true" />
                  Enviar oferta
                </button>
                {eligibleWorkers.length === 0 && (
                  <span className="text-xs font-semibold text-slate-600">
                    Todos los trabajadores sintéticos ya tienen una asignación activa en esta faena.
                  </span>
                )}
              </div>
            </div>
          )}

          <div className="mt-4 overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs font-bold text-slate-600 uppercase">
                  <th className="py-2 pr-3">Trabajador</th>
                  <th className="py-2 pr-3">Estado operacional</th>
                  <th className="py-2 pr-3">Canal / Entrega</th>
                  <th className="py-2 pr-3">Transporte y motivo</th>
                  <th className="py-2 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {selectedFaena.assignments.map((asg) => (
                  <tr key={asg.id} className="align-top">
                    <td className="py-3 pr-3">
                      <div className="font-bold text-slate-950">{asg.worker_alias}</div>
                      <div className="text-xs text-slate-600">
                        ID: <code>{asg.worker_id}</code> · v{asg.version}
                      </div>
                      <button
                        type="button"
                        onClick={() => onOpenWorker(asg.worker_id)}
                        className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-blue-700 hover:underline"
                      >
                        Abrir vista trabajador
                        <ArrowRight className="h-3 w-3" aria-hidden="true" />
                      </button>
                      <button
                        type="button"
                        disabled={passportBusy}
                        onClick={() => void openPassport(asg.worker_id)}
                        className="ml-3 mt-1 inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:underline disabled:opacity-50"
                      >
                        Consultar Pasaporte
                      </button>
                    </td>
                    <td className="py-3 pr-3">
                      <AssignmentStatusChip state={asg.state} />
                      {asg.acceptance_receipt_id && (
                        <p className="mt-1 text-xs font-medium text-emerald-900">
                          Recibo: <code>{asg.acceptance_receipt_id}</code>
                        </p>
                      )}
                    </td>
                    <td className="py-3 pr-3">
                      <div className="space-y-1">
                        {asg.offer ? (
                          <>
                            <span className="inline-block rounded border border-slate-300 bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-800">
                              {channelLabel(asg.offer.channel_mode)}
                            </span>
                            <div>
                              <DeliveryStatusChip state={asg.offer.delivery_state} />
                            </div>
                          </>
                        ) : (
                          <p className="text-xs text-slate-500">Sin oferta activa</p>
                        )}
                      </div>
                    </td>
                    <td className="py-3 pr-3 text-xs text-slate-700">
                      <p className="font-semibold text-slate-900">{asg.transport_label}</p>
                      <p className="mt-0.5">{asg.reason_label ?? asg.compatibility_explanation}</p>
                    </td>
                    <td className="py-3 text-right">
                      {!readOnly && asg.state === 'CONFIRMADA' ? (
                        <button
                          type="button"
                          disabled={busyAction !== null || isOffline}
                          onClick={() => setCancelTarget(asg)}
                          className="inline-flex items-center gap-1 rounded-md border border-rose-700 bg-rose-50 px-2.5 py-1.5 text-xs font-bold text-rose-900 hover:bg-rose-100 disabled:opacity-50"
                        >
                          <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                          Cancelar cupo
                        </button>
                      ) : (
                        <span className="text-xs text-slate-400">
                          {asg.state === 'CONFIRMADA' ? 'Solo lectura' : '—'}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {passport && (
            <section className="mt-5 rounded-xl border border-emerald-300 bg-emerald-50 p-4" aria-label="Pasaporte Laboral compartido">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h3 className="font-extrabold text-emerald-950">Pasaporte Laboral · {passport.basic_info.alias}</h3>
                  <p className="text-xs text-emerald-900">{passport.disclaimer}</p>
                </div>
                <button type="button" onClick={() => setPassport(null)} className="text-xs font-bold text-emerald-900 underline">Cerrar</button>
              </div>
              <div className="mt-3 grid gap-2 text-sm sm:grid-cols-3">
                <span>Disponibilidad: <strong>{passport.basic_info.availability_status}</strong></span>
                <span>Competencias: <strong>{passport.competencies.length}</strong></span>
                <span>Jornadas verificadas: <strong>{passport.labor_history.indicators.bilaterally_verified_shifts}</strong></span>
              </div>
            </section>
          )}

          {/* Lista de espera FIFO y vacantes */}
          <div className="mt-5 grid gap-4 md:grid-cols-2">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <h3 className="flex items-center gap-1.5 text-sm font-bold text-slate-950">
                <Users className="h-4 w-4 text-amber-800" aria-hidden="true" />
                Lista de espera FIFO (D2, sin scoring)
              </h3>
              {selectedFaena.waitlist.length === 0 ? (
                <p className="mt-2 text-xs text-slate-600">Sin personas en espera.</p>
              ) : (
                <ul className="mt-2 space-y-1.5 text-xs">
                  {selectedFaena.waitlist.map((entry, idx) => (
                    <li
                      key={entry.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-200 bg-white px-2.5 py-1.5"
                    >
                      <span>
                        <strong>#{idx + 1}</strong> {entry.worker_alias} (<code>{entry.tie_break_id}</code>)
                      </span>
                      <span className="text-slate-600">
                        1er SÍ:{' '}
                        {entry.first_yes_received_at
                          ? formatDateTimeInZone(entry.first_yes_received_at, pack)
                          : 'sin hora declarada'}{' '}
                        · <strong>{entry.state}</strong>
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="flex items-center gap-1.5 text-sm font-bold text-slate-950">
                  <History className="h-4 w-4 text-blue-800" aria-hidden="true" />
                  Vacantes y Smart Recovery (F07)
                </h3>
                <button
                  type="button"
                  disabled={busyAction !== null || isOffline}
                  onClick={() => void handleLoadRecoveryPlan(selectedFaena.id)}
                  className="rounded border border-blue-400 bg-blue-50 px-2 py-1 text-[11px] font-bold text-blue-950 hover:bg-blue-100 disabled:opacity-50"
                >
                  Ver plan Smart Recovery
                </button>
              </div>
              {selectedFaena.vacancies.length === 0 ? (
                <p className="mt-2 text-xs text-slate-600">
                  Aún no hay cancelaciones ni vacantes abiertas en esta faena. Cancela un cupo
                  confirmado para liberar una vacante y probar la recuperación.
                </p>
              ) : (
                <ul className="mt-2 space-y-1.5 text-xs">
                  {selectedFaena.vacancies.map((vac) => (
                    <li
                      key={vac.id}
                      className="rounded border border-slate-200 bg-white px-2.5 py-1.5"
                    >
                      <div className="flex items-center justify-between font-bold">
                        <span>{vac.id}</span>
                        <span>{vac.state}</span>
                      </div>
                      <p className="mt-0.5 text-slate-600">
                        Motivo: {vac.reason} · Asignación cancelada:{' '}
                        <code>{vac.cancelled_assignment_id}</code>
                        {vac.recovered_assignment_id
                          ? ` → Reemplazo: ${vac.recovered_assignment_id}`
                          : ''}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
              {recoveryPlan && recoveryPlan.faena_id === selectedFaena.id && (
                <div className="mt-3 rounded border border-blue-200 bg-white p-2.5 text-xs space-y-1">
                  <p className="font-bold text-blue-950">
                    Plan F07 ({recoveryPlan.policy}) · {recoveryPlan.ranked_candidates.length} candidato(s) rankeados
                  </p>
                  <p className="text-slate-700">
                    Orden sugerido:{' '}
                    {recoveryPlan.ranked_candidates.map((c) => c.worker_id).join(' → ') || 'Sin candidatos elegibles'}
                  </p>
                </div>
              )}
            </div>
          </div>
        </section>
      )}

      {/* Historial de eventos */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <h2 className="text-base font-extrabold text-slate-950">
          Historial de eventos operacionales (trazabilidad sintética)
        </h2>
        <ul className="mt-3 divide-y divide-slate-200 text-xs">
          {dashboard.recent_events.slice(0, 12).map((evt) => (
            <li key={evt.event_id} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <div>
                <span className="font-bold text-slate-950">{evt.summary}</span>
                <span className="ml-2 text-slate-500">
                  (<code>{evt.type}</code> · actor: {evt.actor.type}:{evt.actor.id} ·{' '}
                  {channelLabel(evt.channel_mode)})
                </span>
              </div>
              <span className="text-slate-600 tabular-nums">
                {formatDateTimeInZone(evt.recorded_at, pack)}
              </span>
            </li>
          ))}
        </ul>
      </section>

      <ConfirmDialog
        open={cancelTarget !== null}
        title={`Cancelar cupo de ${cancelTarget?.worker_alias ?? ''}`}
        description={
          <div className="space-y-2">
            <p>
              Vas a cancelar una asignación <strong>CONFIRMADA</strong> en Faena{' '}
              {cancelTarget?.faena_code}. El servidor liberará el cupo una sola vez y enviará{' '}
              <strong>como máximo 1 oferta de recuperación</strong> al siguiente trabajador compatible
              en lista de espera (sin autoconfirmar).
            </p>
            <p className="text-xs text-slate-600">
              Regla D4: el contratista debe registrar un motivo obligatorio.
            </p>
          </div>
        }
        confirmLabel="Confirmar cancelación"
        confirmTone="danger"
        busy={busyAction !== null}
        requireTextInput={{
          label: 'Motivo obligatorio de cancelación',
          placeholder: 'Ej: Aviso de cambio de turno / baja operativa',
          minLength: 3,
        }}
        onCancel={() => setCancelTarget(null)}
        onConfirm={(reason) => void handleConfirmCancel(reason)}
      />
    </div>
  );
}
