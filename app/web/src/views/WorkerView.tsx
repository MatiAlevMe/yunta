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
import { QrCodeSvg } from '../components/QrCodeSvg';
import { AssignmentStatusChip } from '../components/StatusChip';
import {
  formatDateTimeInZone,
  formatDeclaredPay,
  formatHalfOpenInterval,
} from '../contracts/formatters';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type AssignmentRecord,
  type AuthUser,
  type CountryPack,
  type FaenaSummary,
  type WorkerAssignmentsResponse,
  type WorkerDirectoryItem,
} from '../contracts/types';
import { DEMO_WORKERS } from '../fixtures/demoScenario';
import { getOfflineCache, putOfflineCache } from '../offline/arrivalQueue';

type WorkerLang = 'es' | 'ht';

const WORKER_I18N = {
  es: {
    readOnlyBanner:
      'Modo solo lectura: esta vista muestra el estado del trabajador, pero las acciones de aceptar, rechazar y cancelar pertenecen a la sesión del propio trabajador.',
    title: 'Vista del trabajador de temporada (demo sintética)',
    subtitle: 'IDs sintéticos W01–W09 · Sin nombres reales, teléfonos ni domicilios exactos.',
    refreshBtn: 'Actualizar estado',
    workerLabel: 'Trabajador:',
    langLabel: 'Idioma:',
    pickupZones: 'Paraderos',
    transport: 'Transporte',
    restrictions: 'Restricciones',
    loadError: 'No se pudo cargar la vista del trabajador.',
    opError: 'La operación falló en el servidor.',
    offlineError:
      'Sin conexión: no puedes confirmar, rechazar ni cancelar cupos en modo offline.',
    offlineBanner:
      'Sin conexión: puedes leer tu último estado cargado, pero NO puedes aceptar, rechazar ni cancelar cupos sin respuesta del servidor.',
    busy: 'Procesando en servidor (sin confirmación optimista)...',
    loading: 'Cargando oportunidades del trabajador...',
    noTravelHeading: 'NO VIAJES — Sin cupo confirmado',
    confirmedHeading: 'CUPO CONFIRMADO — Revisa el detalle abajo',
    faenaBadge: 'Faena',
    declaredPay: 'Pago declarado:',
    schedule: 'Horario:',
    meetingPoint: 'Lugar y encuentro:',
    transportField: 'Transporte:',
    waitlistNotice:
      'NO VIAJES por esta faena: estás en lista de espera. Solo viaja si recibes y confirmas una nueva oferta.',
    offerNotice:
      'Esta oferta NO reserva tu cupo hasta que presiones "Aceptar cupo" y el servidor lo confirme.',
    receiptLabel: 'Comprobante operacional:',
    confirmedOnPrefix: 'Confirmado el',
    termsLabel: 'Términos v',
    acceptBtn: 'Aceptar cupo',
    declineBtn: 'Rechazar oferta',
    cancelBtn: 'Cancelar mi cupo',
    acceptModalTitle: 'Confirmar cupo en Faena',
    declineModalTitle: 'Rechazar oferta en Faena',
    cancelModalTitle: 'Cancelar cupo confirmado en Faena',
    acceptDesc:
      'Al confirmar, el servidor verificará cupo disponible y que no exista doble compromiso en el mismo horario.',
    currentTransport: 'Transporte actual:',
    transportSelectLabel: 'Transporte para esta aceptación',
    noTransportOption: 'Sin transporte declarado',
    busLabel: 'Bus',
    selfLabel: 'Movilización propia',
    seatsSuffix: 'asientos',
    waitlistCheckboxPrefix: 'Si los cupos se completan antes, anotarme en lista de espera (aviso',
    waitlistCheckboxStrong: 'NO VIAJES',
    waitlistCheckboxSuffix: 'hasta confirmar vacante).',
    operationalNoteModal:
      'La aceptación registrada es un hecho operacional, no es un contrato ni consentimiento legal.',
    declineDesc:
      'Vas a declinar esta convocatoria. La acción se enviará al servidor antes de actualizar tu estado.',
    cancelDescPrefix: 'Vas a cancelar tu cupo',
    cancelDescStrong: 'CONFIRMADO',
    cancelDescSuffix: 'Conforme a la regla D4, debes confirmar explícitamente escribiendo',
    confirmPhrase: 'SI CANCELO',
    confirmInputLabel: 'Escribe exactamente SI CANCELO para confirmar',
    confirmAcceptLabel: 'Confirmar aceptación',
    confirmDeclineLabel: 'Confirmar rechazo',
    confirmCancelLabel: 'Confirmar cancelación',
    declineReasonDefault: 'Declinado desde vista trabajador',
    cancelReasonDefault: 'Cancelación explícita del trabajador',
    liveBadge: 'En vivo · 3s',
    openFaenasTitle: 'Faenas abiertas disponibles para postular',
    openFaenasSubtitle:
      'Publicadas en vivo por el contratista. Al postular recibes una oferta formal (regla D1) para confirmar explícitamente.',
    availableSlotsLabel: 'Cupos disponibles:',
    applyBtn: 'Postular / Recibir oferta',
    applySuccess: 'Oferta recibida en Faena',
    noAssignmentsYet:
      'Aún no tienes ofertas directas asignadas. Revisa las faenas abiertas abajo o espera una convocatoria en vivo.',
  },
  ht: {
    readOnlyBanner:
      'Mòd lekti sèlman: ekran sa a montre eta travayè a, men aksyon aksepte, refize ak anile yo fèt sèlman ak sesyon travayè a li menm.',
    title: 'Ekran travayè sezonye (demo sentetik)',
    subtitle: 'Idantifyan sentetik W01–W09 · San non reyèl, san telefòn ni adrès egzak.',
    refreshBtn: 'Rafrechi eta a',
    workerLabel: 'Travayè:',
    langLabel: 'Lang:',
    pickupZones: 'Estasyon',
    transport: 'Transpò',
    restrictions: 'Restriksyon',
    loadError: 'Nou pa t kapab chaje ekran travayè a.',
    opError: 'Operasyon an echwe nan sèvè a.',
    offlineError:
      'San koneksyon: ou pa kapab konfime, refize ni anile plas lè ou san entènèt.',
    offlineBanner:
      'San koneksyon: ou ka li dènye eta a sèlman, men ou PA kapab aksepte, refize ni anile plas san repons sèvè a.',
    busy: 'N ap trete nan sèvè a (san konfimasyon otomatik)...',
    loading: 'N ap chaje òf travayè a...',
    noTravelHeading: 'PA VWAYAJE — Ou pa gen plas konfime',
    confirmedHeading: 'PLAS KONFIME — Verifye detay yo anba a',
    faenaBadge: 'Travay',
    declaredPay: 'Peman deklare:',
    schedule: 'Lè travay:',
    meetingPoint: 'Kote ak pwen rankont:',
    transportField: 'Transpò:',
    waitlistNotice:
      'PA VWAYAJE pou travay sa a: ou sou lis datant. Vwayaje sèlman si ou resevwa epi konfime yon nouvo òf.',
    offerNotice:
      'Òf sa a PA rezève plas ou jiskaske ou peze "Aksepte plas la" epi sèvè a konfime l.',
    receiptLabel: 'Resi operasyonèl:',
    confirmedOnPrefix: 'Konfime sou',
    termsLabel: 'Kondisyon v',
    acceptBtn: 'Aksepte plas la',
    declineBtn: 'Refize òf la',
    cancelBtn: 'Anile plas mwen',
    acceptModalTitle: 'Konfime plas nan Travay',
    declineModalTitle: 'Refize òf nan Travay',
    cancelModalTitle: 'Anile plas konfime nan Travay',
    acceptDesc:
      'Lè ou konfime, sèvè a ap verifye si gen plas disponib epi si ou pa gen yon lòt travay nan menm lè a.',
    currentTransport: 'Transpò aktyèl:',
    transportSelectLabel: 'Transpò pou akseptasyon sa a',
    noTransportOption: 'San transpò deklare',
    busLabel: 'Bis',
    selfLabel: 'Mwayen pa m',
    seatsSuffix: 'plas',
    waitlistCheckboxPrefix: 'Si plas yo fin ranpli anvan, mete m sou lis datant (avi',
    waitlistCheckboxStrong: 'PA VWAYAJE',
    waitlistCheckboxSuffix: 'jiskaske ou konfime yon nouvo plas).',
    operationalNoteModal:
      'Akseptasyon sa a se yon prèv operasyonèl, li pa yon kontra ni yon akò legal.',
    declineDesc:
      'Ou pral refize òf sa a. Aksyon an ap ale nan sèvè a anvan eta ou chanje.',
    cancelDescPrefix: 'Ou pral anile plas',
    cancelDescStrong: 'KONFIME',
    cancelDescSuffix: 'Dapre règ D4 la, ekri egzakteman mo sa a pou konfime:',
    confirmPhrase: 'WI ANILE',
    confirmInputLabel: 'Ekri egzakteman WI ANILE pou konfime',
    confirmAcceptLabel: 'Konfime akseptasyon',
    confirmDeclineLabel: 'Konfime refi',
    confirmCancelLabel: 'Konfime anilasyon',
    declineReasonDefault: 'Travayè a refize òf la sou entènèt',
    cancelReasonDefault: 'Travayè a anile plas li eksplisitman',
    liveBadge: 'An dirèk · 3s',
    openFaenasTitle: 'Travay ouvè ki disponib pou postile',
    openFaenasSubtitle:
      'Pibliye an dirèk pa kontratis la. Lè ou postile ou resevwa yon òf ofisyèl (règ D1) pou konfime.',
    availableSlotsLabel: 'Plas disponib:',
    applyBtn: 'Postile / Resevwa òf',
    applySuccess: 'Òf resevwa pou Travay',
    noAssignmentsYet:
      'Ou poko gen òf dirèk. Gade travay ouvè anba yo oswa tann yon òf an dirèk.',
  },
} as const;

interface WorkerViewProps {
  api: YuntaApiClient;
  user?: AuthUser | null;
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
  user,
  selectedWorkerId,
  onSelectWorkerId,
  pack,
  isOffline,
  onMutated,
  readOnly,
  canSelectWorker,
}: WorkerViewProps) {
  const [data, setData] = useState<WorkerAssignmentsResponse | null>(null);
  const [cachedSavedAt, setCachedSavedAt] = useState<string | null>(null);
  const [directoryWorkers, setDirectoryWorkers] = useState<WorkerDirectoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [modal, setModal] = useState<WorkerModalState>(null);
  const [selectedTransportId, setSelectedTransportId] = useState<string | null>(null);
  const [optInWaitlist, setOptInWaitlist] = useState<boolean>(true);
  const [lang, setLang] = useState<WorkerLang>('es');

  const t = WORKER_I18N[lang];
  const cacheTenant = user?.tenant_id ?? 'T_DEMO';
  const cacheUser = user?.user_id ?? user?.username ?? selectedWorkerId;

  useEffect(() => {
    if (!canSelectWorker || isOffline || api.mode !== 'http') return;
    void api
      .listWorkers()
      .then((res) => setDirectoryWorkers(res.workers))
      .catch(() => {});
  }, [api, canSelectWorker, isOffline]);

  const loadWorker = useCallback(
    async (silent = false) => {
      if (!silent) {
        setLoading(true);
        setError(null);
      }
      try {
        const res = await api.getWorkerAssignments(selectedWorkerId);
        setData(res);
        setCachedSavedAt(null);
        await putOfflineCache(cacheTenant, cacheUser, 'worker_assignments', res.demo_run_id, res);
        if (!silent && res.worker.language.toLowerCase().startsWith('ht')) {
          setLang('ht');
        }
      } catch (err) {
        if (!silent) {
          if (err instanceof YuntaApiError) {
            setError(err.detail);
          } else {
            const cached = await getOfflineCache<WorkerAssignmentsResponse>(
              cacheTenant,
              cacheUser,
              'worker_assignments',
            );
            if (cached && cached.data.worker.id === selectedWorkerId) {
              setData(cached.data);
              setCachedSavedAt(cached.saved_at);
            } else {
              setError(WORKER_I18N.es.loadError);
            }
          }
        }
      } finally {
        if (!silent) setLoading(false);
      }
    },
    [api, cacheTenant, cacheUser, selectedWorkerId],
  );

  useEffect(() => {
    void loadWorker(false);
  }, [loadWorker]);

  useEffect(() => {
    if (isOffline || busy || modal !== null) return;
    const timer = window.setInterval(() => {
      void loadWorker(true);
    }, 3000);
    return () => window.clearInterval(timer);
  }, [isOffline, busy, modal, loadWorker]);

  const handleApplyFaena = async (faena: FaenaSummary) => {
    if (readOnly || busy) return;
    if (isOffline) {
      setError(t.offlineError);
      return;
    }
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      await api.applyToFaena(faena.id);
      setFeedback(`${t.applySuccess} ${faena.code}.`);
      await loadWorker(false);
      await onMutated();
    } catch (err) {
      setError(err instanceof YuntaApiError ? err.detail : t.opError);
    } finally {
      setBusy(false);
    }
  };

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
      setError(t.offlineError);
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
            ? lang === 'ht'
              ? `Plas KONFIME nan sèvè a pou Travay ${updated.faena_code}. Resi: ${updated.acceptance_receipt_id}.`
              : `Cupo CONFIRMADO por el servidor en Faena ${updated.faena_code}. Recibo: ${updated.acceptance_receipt_id}.`
            : `${lang === 'ht' ? 'Repons sèvè a' : 'Respuesta del servidor'}: ${updated.state}. ${updated.reason_label ?? ''}`,
        );
      } else if (modal.kind === 'decline') {
        updated = await api.declineAssignment(modal.assignment.id, {
          expected_version: modal.assignment.version,
          reason: t.declineReasonDefault,
          idempotency_key: idempotencyKey,
        });
        setFeedback(
          lang === 'ht'
            ? `Òf nan Travay ${updated.faena_code} make kòm RECHAZADA nan sèvè a.`
            : `Oferta en Faena ${updated.faena_code} marcada como RECHAZADA en servidor.`,
        );
      } else {
        const confirmed = inputText === 'SI CANCELO' || inputText === 'WI ANILE';
        updated = await api.cancelAssignment(modal.assignment.id, {
          expected_version: modal.assignment.version,
          actor_role: 'WORKER',
          reason: t.cancelReasonDefault,
          explicit_confirmation: confirmed ? 'SI CANCELO' : undefined,
          idempotency_key: idempotencyKey,
        });
        setFeedback(
          lang === 'ht'
            ? `Anilasyon konfime nan sèvè a pou Travay ${updated.faena_code}. Plas la libere.`
            : `Cancelación confirmada por servidor en Faena ${updated.faena_code}. El cupo quedó liberado.`,
        );
      }

      setModal(null);
      await loadWorker();
      await onMutated();
    } catch (err) {
      if (err instanceof YuntaApiError) {
        setError(err.detail);
      } else {
        setError(t.opError);
      }
    } finally {
      setBusy(false);
    }
  };

  const faenaById = new Map(data?.faenas.map((f) => [f.id, f]) ?? []);
  const assignedFaenaIds = new Set(data?.assignments.map((a) => a.faena_id) ?? []);
  const openFaenas = (data?.faenas ?? []).filter(
    (f) => f.status === 'PUBLISHED' && f.available_count > 0 && !assignedFaenaIds.has(f.id),
  );

  return (
    <div className="space-y-6">
      {readOnly && (
        <div
          role="status"
          className="rounded-lg border border-slate-400 bg-slate-100 px-4 py-3 text-sm font-semibold text-slate-800"
        >
          {t.readOnlyBanner}
        </div>
      )}

      {/* Selector de trabajador sintético e idioma */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <div className="rounded-lg bg-slate-900 p-2 text-white">
              <User className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-extrabold text-slate-950">{t.title}</h1>
                {!isOffline && (
                  <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-900">
                    {t.liveBadge}
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-600">{t.subtitle}</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={loading || busy}
              onClick={() => {
                setFeedback(null);
                void loadWorker(false);
              }}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} aria-hidden="true" />
              {t.refreshBtn}
            </button>

            <label className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <span>{t.langLabel}</span>
              <select
                aria-label={t.langLabel}
                value={lang}
                onChange={(e) => setLang(e.target.value as WorkerLang)}
                className="rounded-md border border-slate-400 bg-white px-2.5 py-2 text-sm font-bold text-slate-950"
              >
                <option value="es">Español (es)</option>
                <option value="ht">Kreyòl Ayisyen (ht)</option>
              </select>
            </label>

            {canSelectWorker && (
              <label className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <span>{t.workerLabel}</span>
                <select
                  aria-label="Seleccionar trabajador sintético"
                  value={selectedWorkerId}
                  onChange={(e) => {
                    setFeedback(null);
                    onSelectWorkerId(e.target.value);
                  }}
                  className="rounded-md border border-slate-400 bg-white px-3 py-2 text-sm font-bold text-slate-950"
                >
                  {(directoryWorkers.length > 0
                    ? directoryWorkers.map((w) => ({ id: w.id, label: `${w.id} — ${w.alias}` }))
                    : DEMO_WORKERS.map((w) => ({ id: w.id, label: `${w.id} — ${w.zone_label}` }))
                  ).map((w) => (
                    <option key={w.id} value={w.id}>
                      {w.label}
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
              {t.pickupZones}: {data.worker.pickup_zones.join(', ')}
            </span>
            <span className="rounded bg-slate-100 px-2 py-1 font-semibold">
              {t.transport}: {data.worker.transport_modes.join(' / ')}
            </span>
            <span className="rounded bg-slate-100 px-2 py-1">
              {t.restrictions}: {data.worker.declared_restrictions.join('; ')}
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
            {t.offlineBanner}
            {cachedSavedAt ? ` (Última lectura guardada: ${formatDateTimeInZone(cachedSavedAt, pack)})` : ''}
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
          {t.busy}
        </div>
      )}

      {/* Aviso inequívoco "NO VIAJES" / "PA VWAYAJE" (FR-08) */}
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
                {data.no_travel_notice.active ? t.noTravelHeading : t.confirmedHeading}
              </h2>
              <p className="mt-1 text-sm font-medium">
                {lang === 'ht'
                  ? data.no_travel_notice.active
                    ? 'PA VWAYAJE ankò: ou pa gen okenn plas konfime. N ap avèti ou si yon plas libere epi ou konfime l.'
                    : 'Vwayaje sèlman nan travay ki make KONFIME a. Si yon lòt travay di EN_ESPERA oswa OFERTA_ENVIADA, pa vwayaje pou li.'
                  : data.no_travel_notice.message}
              </p>
            </div>
          </div>
        </section>
      )}

      {/* Oportunidades y asignaciones del trabajador */}
      {loading && !data ? (
        <p className="text-sm text-slate-600">{t.loading}</p>
      ) : (
        <div className="space-y-6">
          {data?.assignments.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white p-5 text-sm font-medium text-slate-700">
              {t.noAssignmentsYet}
            </div>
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
                        {t.faenaBadge} {faena.code}
                      </span>
                      <h3 className="mt-1.5 text-lg font-extrabold text-slate-950">{faena.title}</h3>
                    </div>
                    <AssignmentStatusChip state={asg.state} />
                  </div>

                  {/* Condiciones declaradas siempre a la vista */}
                  <dl className="mt-3 space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm">
                    <div className="flex items-center justify-between gap-2">
                      <dt className="font-semibold text-slate-700">{t.declaredPay}</dt>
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
                        <strong>{t.schedule}</strong>{' '}
                        {formatHalfOpenInterval(faena.start_at, faena.end_at, pack)}
                      </span>
                    </div>
                    <div className="flex items-start gap-2 text-xs text-slate-800">
                      <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-500" aria-hidden="true" />
                      <span>
                        <strong>{t.meetingPoint}</strong> {faena.location_label} ·{' '}
                        {faena.meeting_point_label}
                      </span>
                    </div>
                    <div className="flex items-start gap-2 text-xs text-slate-800">
                      <Bus className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-500" aria-hidden="true" />
                      <span>
                        <strong>{t.transportField}</strong> {asg.transport_label}
                      </span>
                    </div>
                  </dl>

                  {/* Aviso específico si no está confirmado */}
                  {!isConfirmed && (
                    <div className="mt-3 rounded-md border border-amber-400 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-950">
                      {asg.state === 'EN_ESPERA'
                        ? t.waitlistNotice
                        : asg.state === 'OFERTA_ENVIADA'
                          ? t.offerNotice
                          : asg.reason_label ?? asg.compatibility_explanation}
                    </div>
                  )}

                  {/* Comprobante operacional + código QR Proof si está confirmado */}
                  {asg.acceptance_receipt && (
                    <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-md border border-emerald-600 bg-emerald-50 p-3 text-xs text-emerald-950">
                      <div className="min-w-0 flex-1">
                        <p className="flex items-center gap-1.5 font-bold">
                          <FileCheck2 className="h-4 w-4" aria-hidden="true" />
                          {t.receiptLabel} <code>{asg.acceptance_receipt.id}</code>
                        </p>
                        <p className="mt-1">
                          {t.confirmedOnPrefix}{' '}
                          {formatDateTimeInZone(asg.acceptance_receipt.accepted_at, pack)} ·{' '}
                          {t.termsLabel}
                          {asg.acceptance_receipt.terms_version}
                        </p>
                        <p className="mt-1 font-mono text-[11px] break-all">
                          Proof: YUNTA:PROOF:{asg.id}:{asg.acceptance_receipt.id}
                        </p>
                        <p className="mt-1 font-semibold">
                          {lang === 'ht' ? t.operationalNoteModal : asg.acceptance_receipt.operational_note}
                        </p>
                      </div>
                      <QrCodeSvg
                        value={`YUNTA:PROOF:${asg.id}:${asg.acceptance_receipt.id}`}
                        size={88}
                        label={`Código QR Proof ${asg.id}`}
                      />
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
                        {t.acceptBtn}
                      </button>
                      <button
                        type="button"
                        disabled={busy || isOffline}
                        onClick={() => setModal({ kind: 'decline', assignment: asg, faena })}
                        className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-900 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        {t.declineBtn}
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
                      {t.cancelBtn}
                    </button>
                  )}
                </div>
              </article>
            );
          })}
            </section>
          )}

          {openFaenas.length > 0 && (
            <section aria-label={t.openFaenasTitle} className="space-y-3">
              <div>
                <h2 className="text-base font-extrabold text-slate-950">{t.openFaenasTitle}</h2>
                <p className="text-xs text-slate-600">{t.openFaenasSubtitle}</p>
              </div>
              <div className="grid gap-4 md:grid-cols-2">
                {openFaenas.map((faena) => (
                  <article
                    key={faena.id}
                    className="flex flex-col justify-between rounded-xl border border-emerald-300 bg-white p-4 shadow-xs"
                  >
                    <div>
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div>
                          <span className="rounded bg-emerald-800 px-2 py-0.5 text-xs font-bold text-white">
                            {t.faenaBadge} {faena.code}
                          </span>
                          <h3 className="mt-1.5 text-lg font-extrabold text-slate-950">{faena.title}</h3>
                        </div>
                        <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-bold text-emerald-950">
                          {t.availableSlotsLabel} {faena.available_count} / {faena.capacity}
                        </span>
                      </div>

                      <dl className="mt-3 space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm">
                        <div className="flex items-center justify-between gap-2">
                          <dt className="font-semibold text-slate-700">{t.declaredPay}</dt>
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
                            <strong>{t.schedule}</strong>{' '}
                            {formatHalfOpenInterval(faena.start_at, faena.end_at, pack)}
                          </span>
                        </div>
                        <div className="flex items-start gap-2 text-xs text-slate-800">
                          <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-500" aria-hidden="true" />
                          <span>
                            <strong>{t.meetingPoint}</strong> {faena.location_label} ·{' '}
                            {faena.meeting_point_label}
                          </span>
                        </div>
                      </dl>
                    </div>

                    {!readOnly && (
                      <div className="mt-4 border-t border-slate-200 pt-3">
                        <button
                          type="button"
                          disabled={busy || isOffline}
                          onClick={() => void handleApplyFaena(faena)}
                          className="rounded-md bg-emerald-800 px-4 py-2 text-sm font-bold text-white hover:bg-emerald-900 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {t.applyBtn}
                        </button>
                      </div>
                    )}
                  </article>
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      {/* Diálogo de confirmación explícita */}
      <ConfirmDialog
        open={modal !== null}
        title={
          modal?.kind === 'accept'
            ? `${t.acceptModalTitle} ${modal.faena.code}`
            : modal?.kind === 'decline'
              ? `${t.declineModalTitle} ${modal.faena.code}`
              : `${t.cancelModalTitle} ${modal?.faena.code ?? ''}`
        }
        description={
          modal?.kind === 'accept' ? (
            <div className="space-y-2">
              <p>{t.acceptDesc}</p>
              <ul className="list-disc space-y-1 pl-5 text-xs text-slate-700">
                <li>
                  {t.declaredPay}{' '}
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
                  {t.schedule} {formatHalfOpenInterval(modal.faena.start_at, modal.faena.end_at, pack)}
                </li>
                <li>
                  {t.meetingPoint} {modal.faena.meeting_point_label}
                </li>
                <li>
                  {t.currentTransport} {modal.assignment.transport_label}
                </li>
              </ul>
              <label className="block text-xs font-bold text-slate-800">
                {t.transportSelectLabel}
                <select
                  value={selectedTransportId ?? ''}
                  onChange={(event) => setSelectedTransportId(event.target.value || null)}
                  className="mt-1 w-full rounded border border-slate-300 bg-white px-2 py-1.5 text-xs font-semibold text-slate-900"
                >
                  <option value="">{t.noTransportOption}</option>
                  {modal.faena.transport_options.map((option) => (
                    <option key={option.id} value={option.id}>
                      {option.mode === 'BUS' ? t.busLabel : t.selfLabel} ·{' '}
                      {option.pickup_zone} ·{' '}
                      {Math.max(0, option.seats - option.occupied_seats)} {t.seatsSuffix}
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
                  {t.waitlistCheckboxPrefix} <strong>{t.waitlistCheckboxStrong}</strong>{' '}
                  {t.waitlistCheckboxSuffix}
                </span>
              </label>
              <p className="rounded bg-slate-100 p-2 text-xs font-semibold text-slate-800">
                {t.operationalNoteModal} ({t.termsLabel}
                {modal.assignment.terms_version}).
              </p>
            </div>
          ) : modal?.kind === 'decline' ? (
            <p>{t.declineDesc}</p>
          ) : (
            <div className="space-y-2">
              <p>
                {t.cancelDescPrefix} <strong>{t.cancelDescStrong}</strong>. {t.cancelDescSuffix}{' '}
                <code>{t.confirmPhrase}</code>.
              </p>
            </div>
          )
        }
        confirmLabel={
          modal?.kind === 'accept'
            ? t.confirmAcceptLabel
            : modal?.kind === 'decline'
              ? t.confirmDeclineLabel
              : t.confirmCancelLabel
        }
        confirmTone={modal?.kind === 'cancel' ? 'danger' : 'primary'}
        busy={busy}
        requireTextInput={
          modal?.kind === 'cancel'
            ? {
                label: t.confirmInputLabel,
                placeholder: t.confirmPhrase,
                expectedExactValue: t.confirmPhrase,
              }
            : undefined
        }
        onCancel={() => setModal(null)}
        onConfirm={(text) => void handleConfirmModal(text)}
      />

    </div>
  );
}
