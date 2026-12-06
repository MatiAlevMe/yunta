import { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  Bus,
  CheckCircle2,
  Clock,
  FileCheck2,
  MapPin,
  RefreshCw,
  ShieldAlert,
  User,
} from 'lucide-react';
import type { YuntaApiClient } from '../api';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { ErrorBanner } from '../components/ErrorBanner';
import { AssignmentStatusChip } from '../components/StatusChip';
import { WorkerProfileAssistant } from '../components/WorkerProfileAssistant';
import {
  formatDateTimeInZone,
  formatDeclaredPay,
  formatHalfOpenInterval,
} from '../contracts/formatters';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type AssignmentRecord,
  type CountryPack,
  type FaenaSummary,
  type WorkerAssignmentsResponse,
} from '../contracts/types';
import { DEMO_WORKERS } from '../fixtures/demoScenario';

interface WorkerViewProps {
  api: YuntaApiClient;
  selectedWorkerId: string;
  onSelectWorkerId: (workerId: string) => void;
  pack: CountryPack;
  isOffline: boolean;
  onMutated: () => Promise<void>;
  readOnly: boolean;
  canSelectWorker: boolean;
}

type WorkerModalState =
  | { kind: 'accept'; assignment: AssignmentRecord; faena: FaenaSummary }
  | { kind: 'decline'; assignment: AssignmentRecord; faena: FaenaSummary }
  | { kind: 'cancel'; assignment: AssignmentRecord; faena: FaenaSummary }
  | null;

export function WorkerView({
  api,
  selectedWorkerId,
  onSelectWorkerId,
  pack,
  isOffline,
  onMutated,
  readOnly,
  canSelectWorker,
}: WorkerViewProps) {
  const [data, setData] = useState<WorkerAssignmentsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [modal, setModal] = useState<WorkerModalState>(null);
  const [selectedTransportId, setSelectedTransportId] = useState<string | null>(null);
  const [optInWaitlist, setOptInWaitlist] = useState<boolean>(true);

  const loadWorker = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getWorkerAssignments(selectedWorkerId);
      setData(res);
    } catch (err) {
      if (err instanceof YuntaApiError) {
        setError(err.detail);
      } else {
        setError('No se pudo cargar la vista del trabajador.');
      }
    } finally {
      setLoading(false);
    }
  }, [api, selectedWorkerId]);

  useEffect(() => {
    void loadWorker();
  }, [loadWorker]);

  const openAcceptModal = (assignment: AssignmentRecord, faena: FaenaSummary) => {
    setSelectedTransportId(
      assignment.transport_option_id ?? faena.transport_options[0]?.id ?? null,
    );
    setOptInWaitlist(true);
    setModal({ kind: 'accept', assignment, faena });
  };

  const handleConfirmModal = async (inputText: string) => {
    if (!modal) return;
    if (isOffline) {
      setError('Sin conexión: no puedes confirmar, rechazar ni cancelar cupos en modo offline.');
      return;
    }

    setBusy(true);
    setError(null);
    setFeedback(null);
    const idempotencyKey = crypto.randomUUID();

    try {
      let updated: AssignmentRecord;
      if (modal.kind === 'accept') {
        updated = await api.acceptAssignment(modal.assignment.id, {
          terms_version: modal.assignment.terms_version,
          expected_version: modal.assignment.version,
          explicit_acceptance: true,
          opt_in_waitlist: optInWaitlist,
          transport_option_id: selectedTransportId,
          idempotency_key: idempotencyKey,
        });
        setFeedback(
          updated.state === 'CONFIRMADA'
            ? `Cupo CONFIRMADO por el servidor en Faena ${updated.faena_code}. Recibo: ${updated.acceptance_receipt_id}.`
            : `Respuesta del servidor: estado ${updated.state}. ${updated.reason_label ?? ''}`,
        );
      } else if (modal.kind === 'decline') {
        updated = await api.declineAssignment(modal.assignment.id, {
          expected_version: modal.assignment.version,
          reason: 'Declinado desde vista trabajador',
          idempotency_key: idempotencyKey,
        });
        setFeedback(`Oferta en Faena ${updated.faena_code} marcada como RECHAZADA en servidor.`);
      } else {
        updated = await api.cancelAssignment(modal.assignment.id, {
          expected_version: modal.assignment.version,
          actor_role: 'WORKER',
          reason: 'Cancelación explícita del trabajador',
          explicit_confirmation: inputText === 'SI CANCELO' ? 'SI CANCELO' : undefined,
          idempotency_key: idempotencyKey,
        });
        setFeedback(
          `Cancelación confirmada por servidor en Faena ${updated.faena_code}. El cupo quedó liberado.`,
        );
      }

      setModal(null);
      await loadWorker();
      await onMutated();
    } catch (err) {
      if (err instanceof YuntaApiError) {
        setError(err.detail);
      } else {
        setError('La operación falló en el servidor.');
      }
    } finally {
      setBusy(false);
    }
  };

  const faenaById = new Map(data?.faenas.map((f) => [f.id, f]) ?? []);

  return (
    <div className="space-y-6">
      {readOnly && (
        <div
          role="status"
          className="rounded-lg border border-slate-400 bg-slate-100 px-4 py-3 text-sm font-semibold text-slate-800"
        >
          Modo solo lectura: esta vista muestra el estado del trabajador, pero las acciones de
          aceptar, rechazar y cancelar pertenecen a la sesión del propio trabajador.
        </div>
      )}
      {/* Selector de trabajador sintético */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <div className="rounded-lg bg-slate-900 p-2 text-white">
              <User className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h1 className="text-xl font-extrabold text-slate-950">
                Vista del trabajador de temporada (demo sintética)
              </h1>
              <p className="text-xs text-slate-600">
                IDs sintéticos W01–W09 · Sin nombres reales, teléfonos ni domicilios exactos.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={loading || busy}
              onClick={() => {
                setFeedback(null);
                void loadWorker();
              }}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} aria-hidden="true" />
              Actualizar estado
            </button>

            {canSelectWorker && (
              <label className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <span>Trabajador:</span>
                <select
                  aria-label="Seleccionar trabajador sintético"
                  value={selectedWorkerId}
                  onChange={(e) => {
                    setFeedback(null);
                    onSelectWorkerId(e.target.value);
                  }}
                  className="rounded-md border border-slate-400 bg-white px-3 py-2 text-sm font-bold text-slate-950"
                >
                  {DEMO_WORKERS.map((w) => (
                    <option key={w.id} value={w.id}>
                      {w.id} — {w.zone_label}
                    </option>
                  ))}
                </select>
              </label>
            )}
          </div>
        </div>

        {data && (
          <div className="mt-3 flex flex-wrap gap-2 border-t border-slate-200 pt-3 text-xs text-slate-700">
            <span className="rounded bg-slate-100 px-2 py-1 font-semibold">
              Paraderos: {data.worker.pickup_zones.join(', ')}
            </span>
            <span className="rounded bg-slate-100 px-2 py-1 font-semibold">
              Transporte: {data.worker.transport_modes.join(' / ')}
            </span>
            <span className="rounded bg-slate-100 px-2 py-1">
              Restricciones: {data.worker.declared_restrictions.join('; ')}
            </span>
          </div>
        )}
      </section>

      <ErrorBanner error={error} onRetry={() => void loadWorker()} onDismiss={() => setError(null)} />

      {isOffline && (
        <div
          role="alert"
          className="flex items-center gap-2.5 rounded-lg border-2 border-rose-700 bg-rose-50 p-3.5 text-sm font-bold text-rose-950"
        >
          <ShieldAlert className="h-5 w-5 shrink-0" aria-hidden="true" />
          <span>
            Sin conexión: puedes leer tu último estado cargado, pero NO puedes aceptar, rechazar ni
            cancelar cupos sin respuesta del servidor.
          </span>
        </div>
      )}

      {feedback && (
        <div
          role="status"
          className="rounded-lg border border-emerald-700 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-950"
        >
          {feedback}
        </div>
      )}

      {busy && (
        <div
          role="status"
          className="rounded-lg border border-blue-700 bg-blue-50 px-4 py-2.5 text-sm font-semibold text-blue-950"
        >
          Procesando en servidor (sin confirmación optimista)...
        </div>
      )}

      {/* Aviso inequívoco "NO VIAJES" (FR-08) */}
      {data && (
        <section
          aria-label="Estado de viaje"
          className={`rounded-xl border-2 p-4 ${
            data.no_travel_notice.active
              ? 'border-amber-600 bg-amber-100 text-amber-950'
              : 'border-emerald-700 bg-emerald-50 text-emerald-950'
          }`}
        >
          <div className="flex items-start gap-3">
            {data.no_travel_notice.active ? (
              <AlertTriangle className="mt-0.5 h-6 w-6 shrink-0 text-amber-900" aria-hidden="true" />
            ) : (
              <CheckCircle2 className="mt-0.5 h-6 w-6 shrink-0 text-emerald-800" aria-hidden="true" />
            )}
            <div>
              <h2 className="text-base font-extrabold uppercase">
                {data.no_travel_notice.active
                  ? 'NO VIAJES — Sin cupo confirmado'
                  : 'CUPO CONFIRMADO — Revisa el detalle abajo'}
              </h2>
              <p className="mt-1 text-sm font-medium">{data.no_travel_notice.message}</p>
            </div>
          </div>
        </section>
      )}

      {/* Oportunidades y asignaciones del trabajador */}
      {loading && !data ? (
        <p className="text-sm text-slate-600">Cargando oportunidades del trabajador...</p>
      ) : (
        <section aria-label="Convocatorias del trabajador" className="grid gap-4 md:grid-cols-2">
          {data?.assignments.map((asg) => {
            const faena = faenaById.get(asg.faena_id);
            if (!faena) return null;

            const isConfirmed = asg.state === 'CONFIRMADA' || asg.state === 'ASISTIO';
            const canRespondOffer = asg.state === 'OFERTA_ENVIADA';

            return (
              <article
                key={asg.id}
                className="flex flex-col justify-between rounded-xl border border-slate-300 bg-white p-4 shadow-xs"
              >
                <div>
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <span className="rounded bg-slate-900 px-2 py-0.5 text-xs font-bold text-white">
                        Faena {faena.code}
                      </span>
                      <h3 className="mt-1.5 text-lg font-extrabold text-slate-950">{faena.title}</h3>
                    </div>
                    <AssignmentStatusChip state={asg.state} />
                  </div>

                  {/* Condiciones declaradas siempre a la vista */}
                  <dl className="mt-3 space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm">
                    <div className="flex items-center justify-between gap-2">
                      <dt className="font-semibold text-slate-700">Pago declarado:</dt>
                      <dd className="text-base font-extrabold text-slate-950">
                        {formatDeclaredPay(
                          faena.declared_pay_minor,
                          faena.currency,
                          faena.pay_unit,
                          pack,
                        )}
                      </dd>
                    </div>
                    <div className="flex items-start gap-2 text-xs text-slate-800">
                      <Clock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-500" aria-hidden="true" />
                      <span>
                        <strong>Horario:</strong>{' '}
                        {formatHalfOpenInterval(faena.start_at, faena.end_at, pack)}
                      </span>
                    </div>
                    <div className="flex items-start gap-2 text-xs text-slate-800">
                      <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-500" aria-hidden="true" />
                      <span>
                        <strong>Lugar y encuentro:</strong> {faena.location_label} ·{' '}
                        {faena.meeting_point_label}
                      </span>
                    </div>
                    <div className="flex items-start gap-2 text-xs text-slate-800">
                      <Bus className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-500" aria-hidden="true" />
                      <span>
                        <strong>Transporte:</strong> {asg.transport_label}
                      </span>
                    </div>
                  </dl>

                  {/* Aviso específico si no está confirmado */}
                  {!isConfirmed && (
                    <div className="mt-3 rounded-md border border-amber-400 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-950">
                      {asg.state === 'EN_ESPERA'
                        ? 'NO VIAJES por esta faena: estás en lista de espera. Solo viaja si recibes y confirmas una nueva oferta.'
                        : asg.state === 'OFERTA_ENVIADA'
                          ? 'Esta oferta NO reserva tu cupo hasta que presiones "Aceptar cupo" y el servidor lo confirme.'
                          : asg.reason_label ?? asg.compatibility_explanation}
                    </div>
                  )}

                  {/* Comprobante operacional si está confirmado */}
                  {asg.acceptance_receipt && (
                    <div className="mt-3 rounded-md border border-emerald-600 bg-emerald-50 p-3 text-xs text-emerald-950">
                      <p className="flex items-center gap-1.5 font-bold">
                        <FileCheck2 className="h-4 w-4" aria-hidden="true" />
                        Comprobante operacional: <code>{asg.acceptance_receipt.id}</code>
                      </p>
                      <p className="mt-1">
                        Confirmado el {formatDateTimeInZone(asg.acceptance_receipt.accepted_at, pack)} ·
                        Términos v{asg.acceptance_receipt.terms_version}
                      </p>
                      <p className="mt-1 font-semibold">
                        {asg.acceptance_receipt.operational_note}
                      </p>
                    </div>
                  )}
                </div>

                {/* Acciones */}
                <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-200 pt-3">
                  {!readOnly && canRespondOffer && (
                    <>
                      <button
                        type="button"
                        disabled={busy || isOffline}
                        onClick={() => openAcceptModal(asg, faena)}
                        className="rounded-md bg-blue-700 px-4 py-2 text-sm font-bold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        Aceptar cupo
                      </button>
                      <button
                        type="button"
                        disabled={busy || isOffline}
                        onClick={() => setModal({ kind: 'decline', assignment: asg, faena })}
                        className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-900 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        Rechazar oferta
                      </button>
                    </>
                  )}

                  {!readOnly && asg.state === 'CONFIRMADA' && (
                    <button
                      type="button"
                      disabled={busy || isOffline}
                      onClick={() => setModal({ kind: 'cancel', assignment: asg, faena })}
                      className="rounded-md border border-rose-700 bg-rose-50 px-4 py-2 text-sm font-bold text-rose-950 hover:bg-rose-100 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      Cancelar mi cupo
                    </button>
                  )}
                </div>
              </article>
            );
          })}
        </section>
      )}

      {/* Diálogo de confirmación explícita */}
      <ConfirmDialog
        open={modal !== null}
        title={
          modal?.kind === 'accept'
            ? `Confirmar cupo en Faena ${modal.faena.code}`
            : modal?.kind === 'decline'
              ? `Rechazar oferta en Faena ${modal.faena.code}`
              : `Cancelar cupo confirmado en Faena ${modal?.faena.code ?? ''}`
        }
        description={
          modal?.kind === 'accept' ? (
            <div className="space-y-2">
              <p>
                Al confirmar, el servidor verificará cupo disponible y que no exista doble
                compromiso en el mismo horario.
              </p>
              <ul className="list-disc space-y-1 pl-5 text-xs text-slate-700">
                <li>
                  Pago declarado:{' '}
                  <strong>
                    {formatDeclaredPay(
                      modal.faena.declared_pay_minor,
                      modal.faena.currency,
                      modal.faena.pay_unit,
                      pack,
                    )}
                  </strong>
                </li>
                <li>
                  Horario: {formatHalfOpenInterval(modal.faena.start_at, modal.faena.end_at, pack)}
                </li>
                <li>Encuentro: {modal.faena.meeting_point_label}</li>
                <li>Transporte actual: {modal.assignment.transport_label}</li>
              </ul>
              <label className="block text-xs font-bold text-slate-800">
                Transporte para esta aceptación
                <select
                  value={selectedTransportId ?? ''}
                  onChange={(event) => setSelectedTransportId(event.target.value || null)}
                  className="mt-1 w-full rounded border border-slate-300 bg-white px-2 py-1.5 text-xs font-semibold text-slate-900"
                >
                  <option value="">Sin transporte declarado</option>
                  {modal.faena.transport_options.map((option) => (
                    <option key={option.id} value={option.id}>
                      {option.mode === 'BUS' ? 'Bus' : 'Movilización propia'} ·{' '}
                      {option.pickup_zone} ·{' '}
                      {Math.max(0, option.seats - option.occupied_seats)} asientos
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex items-start gap-2 rounded border border-amber-300 bg-amber-50 p-2 text-xs text-amber-950">
                <input
                  type="checkbox"
                  checked={optInWaitlist}
                  onChange={(event) => setOptInWaitlist(event.target.checked)}
                  className="mt-0.5"
                />
                <span>
                  Si los cupos se completan antes, anotarme en lista de espera (aviso{' '}
                  <strong>NO VIAJES</strong> hasta confirmar vacante).
                </span>
              </label>
              <p className="rounded bg-slate-100 p-2 text-xs font-semibold text-slate-800">
                La aceptación registrada es un hecho operacional (términos v
                {modal.assignment.terms_version}), no es un contrato ni consentimiento legal.
              </p>
            </div>
          ) : modal?.kind === 'decline' ? (
            <p>
              Vas a declinar esta convocatoria en Faena {modal.faena.code}. La acción se enviará al
              servidor antes de actualizar tu estado.
            </p>
          ) : (
            <div className="space-y-2">
              <p>
                Vas a cancelar tu cupo <strong>CONFIRMADO</strong>. Conforme a la regla D4, debes
                confirmar explícitamente escribiendo <code>SI CANCELO</code>.
              </p>
            </div>
          )
        }
        confirmLabel={
          modal?.kind === 'accept'
            ? 'Confirmar aceptación'
            : modal?.kind === 'decline'
              ? 'Confirmar rechazo'
              : 'Confirmar cancelación'
        }
        confirmTone={modal?.kind === 'cancel' ? 'danger' : 'primary'}
        busy={busy}
        requireTextInput={
          modal?.kind === 'cancel'
            ? {
                label: 'Escribe exactamente SI CANCELO para confirmar',
                placeholder: 'SI CANCELO',
                expectedExactValue: 'SI CANCELO',
              }
            : undefined
        }
        onCancel={() => setModal(null)}
        onConfirm={(text) => void handleConfirmModal(text)}
      />

      {!readOnly && (
        <WorkerProfileAssistant
          api={api}
          workerId={selectedWorkerId}
          isOffline={isOffline}
          onUpdated={onMutated}
          onNotify={setFeedback}
          onError={setError}
        />
      )}
    </div>
  );
}
