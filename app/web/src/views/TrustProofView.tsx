import { useState } from 'react';
import { BookOpen, CheckCircle2, FileCheck2, ShieldAlert, Stamp } from 'lucide-react';
import { ErrorBanner } from '../components/ErrorBanner';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type DashboardSnapshot,
  type EvaluationAggregateResponse,
  type EvidenceRecordItem,
  type NormativeQueryResponse,
  type ProofEventsResponse,
  type TrustCardResponse,
} from '../contracts/types';

interface TrustProofViewProps {
  api: import('../api/client').YuntaApiClient;
  dashboard: DashboardSnapshot;
  isOffline: boolean;
}

export function TrustProofView({ api, dashboard, isOffline }: TrustProofViewProps) {
  const allAssignments = dashboard.faenas.flatMap((f) => f.assignments);
  const defaultAsg = allAssignments[0]?.id ?? '';

  const [subjectType, setSubjectType] = useState<'WORKER' | 'CONTRACTOR'>('WORKER');
  const [subjectId, setSubjectId] = useState('W01');
  const [evidenceSummary, setEvidenceSummary] = useState('Capacitación práctica en cosecha revisada.');
  const [records, setRecords] = useState<EvidenceRecordItem[]>([]);
  const [trustCard, setTrustCard] = useState<TrustCardResponse | null>(null);
  const [evalAggs, setEvalAggs] = useState<EvaluationAggregateResponse | null>(null);

  const [cromaQuery, setCromaQuery] = useState('jornada agricola descanso codigo del trabajo');
  const [cromaResult, setCromaResult] = useState<NormativeQueryResponse | null>(null);

  const [assignmentId, setAssignmentId] = useState(defaultAsg);
  const [proofEvents, setProofEvents] = useState<ProofEventsResponse | null>(null);
  const [disputeReason, setDisputeReason] = useState('Ajuste horario salida efectivo');

  const [busy, setBusy] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);

  const runAction = async (key: string, fn: () => Promise<void>) => {
    if (isOffline) {
      setError('Sin conexión: se requiere acceso HTTP al Core.');
      return;
    }
    setBusy(key);
    setError(null);
    setNotice(null);
    try {
      await fn();
    } catch (err) {
      setError(err instanceof YuntaApiError ? err.detail : 'Error en módulo de Confianza/Proof.');
    } finally {
      setBusy(null);
    }
  };

  const handleLoadTrust = () =>
    runAction('trust', async () => {
      const [ev, card, aggs] = await Promise.all([
        api.listEvidence(subjectType, subjectId),
        api.getTrustCard(subjectType, subjectId),
        api.getEvaluationAggregates(subjectId, 1),
      ]);
      setRecords(ev.records);
      setTrustCard(card);
      setEvalAggs(aggs);
    });

  const handleAddEvidence = () =>
    runAction('add-ev', async () => {
      await api.createEvidence({
        subject_type: subjectType,
        subject_id: subjectId,
        kind: 'DOCUMENT_REVIEW',
        status: 'EVIDENCIA_REVISADA',
        purpose: 'VERIFICACION_OPERACIONAL',
        summary: evidenceSummary,
        source_provider: 'CORE_OPERACIONAL',
        source_title: 'Revisión documental sintética',
        source_reference: `DOC-${subjectId}`,
      });
      await handleLoadTrust();
      setNotice(`Evidencia registrada para ${subjectType}:${subjectId}.`);
    });

  const handleAppealEvidence = (evidenceId: string) =>
    runAction(`appeal-${evidenceId}`, async () => {
      await api.appealEvidence(evidenceId, 'Solicita revisión adicional de vigencia');
      await handleLoadTrust();
      setNotice(`Evidencia ${evidenceId} marcada en revisión por apelación.`);
    });

  const handleCromaQuery = () =>
    runAction('croma', async () => {
      const res = await api.queryNormative(cromaQuery);
      setCromaResult(res);
    });

  const handleLoadProof = (targetId = assignmentId) =>
    runAction('proof-load', async () => {
      if (!targetId) return;
      const data = await api.getProofEvents(targetId);
      setProofEvents(data);
    });

  const handleProofStep = (kind: string, actorMode: 'contractor' | 'worker') =>
    runAction(`proof-${kind}`, async () => {
      if (!assignmentId) return;
      await api.recordProofEvent(assignmentId, {
        kind,
        summary_version: proofEvents?.summary.summary_version,
        reason: kind === 'DISPUTE' ? disputeReason : undefined,
        actorMode,
      });
      const updated = await api.getProofEvents(assignmentId);
      setProofEvents(updated);
      setNotice(`Evento Proof ${kind} registrado. Estado actual: ${updated.summary.status}.`);
    });

  const handleCorrectProof = () =>
    runAction('proof-correct', async () => {
      if (!assignmentId) return;
      await api.correctProof(assignmentId, disputeReason);
      const updated = await api.getProofEvents(assignmentId);
      setProofEvents(updated);
      setNotice(`Proof corregido (summary_version=${updated.summary.summary_version}; requiere nuevos ACKs).`);
    });

  const handleSubmitEval = (direction: 'WORKER_TO_CONTRACTOR' | 'CONTRACTOR_TO_WORKER') =>
    runAction(`eval-${direction}`, async () => {
      if (!assignmentId) return;
      await api.submitEvaluation({
        assignment_id: assignmentId,
        direction,
        answers: [
          { question: 'pago_puntual', answer: 'SI' },
          { question: 'trato_respetuoso', answer: 'SI' },
        ],
      });
      setNotice(`Evaluación bilateral (${direction}) guardada en servidor.`);
    });

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs">
        <h1 className="flex items-center gap-2 text-xl font-extrabold text-slate-950">
          <FileCheck2 className="h-5 w-5 text-emerald-800" aria-hidden="true" />
          Confianza bilateral, Yunta Proof y referencia normativa Croma (F09 · F10 · F13)
        </h1>
        <p className="mt-1 text-xs text-slate-600">
          Sin puntajes globales opacos ni verificación de identidad biométrica. La asistencia no equivale a jornada finalizada sin confirmación bilateral.
        </p>
      </section>

      <ErrorBanner error={error} onDismiss={() => setError(null)} />

      {notice && (
        <div
          role="status"
          className="rounded-lg border border-emerald-300 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-950"
        >
          {notice}
        </div>
      )}

      {/* Bloque 1: Tarjeta de Confianza y Evidencia */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="flex flex-wrap gap-3 text-xs">
            <label className="block">
              <span className="font-bold text-slate-800">Tipo de sujeto</span>
              <select
                value={subjectType}
                onChange={(e) => {
                  const next = e.target.value as 'WORKER' | 'CONTRACTOR';
                  setSubjectType(next);
                  setSubjectId(next === 'WORKER' ? 'W01' : dashboard.contractor_id);
                }}
                className="mt-1 block rounded border border-slate-300 px-2.5 py-1.5 font-semibold"
              >
                <option value="WORKER">WORKER</option>
                <option value="CONTRACTOR">CONTRACTOR</option>
              </select>
            </label>
            <label className="block">
              <span className="font-bold text-slate-800">ID sujeto</span>
              <input
                value={subjectId}
                onChange={(e) => setSubjectId(e.target.value)}
                className="mt-1 block rounded border border-slate-300 px-2.5 py-1.5 font-semibold"
              />
            </label>
          </div>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => void handleLoadTrust()}
            className="rounded-md bg-slate-900 px-3 py-2 text-xs font-bold text-white hover:bg-slate-800"
          >
            Consultar Tarjeta de Confianza y Evidencia
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <input
            value={evidenceSummary}
            onChange={(e) => setEvidenceSummary(e.target.value)}
            aria-label="Resumen de evidencia documental"
            className="min-w-64 flex-1 rounded border border-slate-300 px-3 py-1.5"
          />
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => void handleAddEvidence()}
            className="rounded-md border border-slate-400 bg-white px-3 py-1.5 font-bold text-slate-900 hover:bg-slate-100"
          >
            + Registrar evidencia revisada
          </button>
        </div>

        {trustCard && (
          <div className="grid gap-3 md:grid-cols-2">
            <div className="rounded border border-slate-200 bg-slate-50 p-3 text-xs space-y-2">
              <div className="flex items-center justify-between font-bold text-slate-950">
                <span>Tarjeta de Confianza ({trustCard.subject_id})</span>
                <span className="rounded bg-slate-200 px-2 py-0.5 text-[10px]">
                  has_global_score: false
                </span>
              </div>
              {trustCard.claims.map((c) => (
                <div key={c.code} className="rounded border border-slate-200 bg-white p-2">
                  <div className="flex justify-between font-bold">
                    <span>{c.label}</span>
                    <span>{c.status}</span>
                  </div>
                  {c.limitations.length > 0 && (
                    <p className="mt-0.5 text-[11px] text-slate-600">{c.limitations.join(', ')}</p>
                  )}
                </div>
              ))}
              {evalAggs && (
                <p className="text-[11px] text-slate-600">
                  Evaluaciones agregadas: {evalAggs.aggregates.length} preguntas registradas.
                </p>
              )}
            </div>

            <div className="rounded border border-slate-200 bg-slate-50 p-3 text-xs space-y-2">
              <h3 className="font-bold text-slate-950">Registros de evidencia ({records.length})</h3>
              {records.map((rec) => (
                <div key={rec.id} className="rounded border border-slate-200 bg-white p-2">
                  <div className="flex items-center justify-between font-bold">
                    <span>{rec.kind}</span>
                    <span>{rec.effective_status}</span>
                  </div>
                  <p className="mt-0.5 text-slate-700">{rec.summary}</p>
                  <button
                    type="button"
                    onClick={() => void handleAppealEvidence(rec.id)}
                    className="mt-1 rounded border border-amber-400 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-900"
                  >
                    Apelar vigencia
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Bloque 2: Yunta Proof completo (F13) + Evaluaciones (F10) */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-extrabold text-slate-950">
              <Stamp className="h-4 w-4 text-blue-800" aria-hidden="true" />
              Yunta Proof — check-in, check-out, confirmación bilateral, disputa y corrección (F13)
            </h2>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <select
              aria-label="Seleccionar asignación para Yunta Proof"
              value={assignmentId}
              onChange={(e) => setAssignmentId(e.target.value)}
              className="rounded border border-slate-300 px-2.5 py-1.5 font-semibold"
            >
              {allAssignments.length === 0 ? (
                <option value="">Sin asignaciones activas</option>
              ) : (
                allAssignments.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.faena_code} · {a.worker_id} ({a.state}) — {a.id.slice(0, 10)}
                  </option>
                ))
              )}
            </select>
            <button
              type="button"
              disabled={!assignmentId || busy !== null}
              onClick={() => void handleLoadProof()}
              className="rounded-md bg-slate-900 px-3 py-1.5 font-bold text-white hover:bg-slate-800 disabled:opacity-40"
            >
              Cargar historial Proof
            </button>
          </div>
        </div>

        <div className="flex flex-wrap gap-2 text-xs">
          <button
            type="button"
            disabled={!assignmentId || busy !== null}
            onClick={() => void handleProofStep('CHECKIN', 'contractor')}
            className="rounded border border-slate-300 bg-white px-2.5 py-1.5 font-bold hover:bg-slate-100 disabled:opacity-40"
          >
            1. Check-in
          </button>
          <button
            type="button"
            disabled={!assignmentId || busy !== null}
            onClick={() => void handleProofStep('CHECKOUT', 'contractor')}
            className="rounded border border-slate-300 bg-white px-2.5 py-1.5 font-bold hover:bg-slate-100 disabled:opacity-40"
          >
            2. Check-out
          </button>
          <button
            type="button"
            disabled={!assignmentId || busy !== null}
            onClick={() => void handleProofStep('CONTRACTOR_ACK', 'contractor')}
            className="rounded border border-emerald-700 bg-emerald-700 px-2.5 py-1.5 font-bold text-white hover:bg-emerald-800 disabled:opacity-40"
          >
            3a. Confirmar Contratista (ACK)
          </button>
          <button
            type="button"
            disabled={!assignmentId || busy !== null}
            onClick={() => void handleProofStep('WORKER_ACK', 'worker')}
            className="rounded border border-blue-700 bg-blue-700 px-2.5 py-1.5 font-bold text-white hover:bg-blue-800 disabled:opacity-40"
          >
            3b. Confirmar Trabajador (ACK)
          </button>
          <button
            type="button"
            disabled={!assignmentId || busy !== null}
            onClick={() => void handleSubmitEval('CONTRACTOR_TO_WORKER')}
            className="rounded border border-slate-300 bg-slate-100 px-2.5 py-1.5 font-bold hover:bg-slate-200 disabled:opacity-40"
          >
            Evaluar Trabajador (F10)
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <input
            value={disputeReason}
            onChange={(e) => setDisputeReason(e.target.value)}
            aria-label="Motivo de disputa o corrección Proof"
            className="min-w-64 flex-1 rounded border border-slate-300 px-2.5 py-1.5"
          />
          <button
            type="button"
            disabled={!assignmentId || busy !== null}
            onClick={() => void handleProofStep('DISPUTE', 'contractor')}
            className="rounded border border-rose-300 bg-rose-50 px-2.5 py-1.5 font-bold text-rose-900 hover:bg-rose-100 disabled:opacity-40"
          >
            Abrir disputa
          </button>
          <button
            type="button"
            disabled={!assignmentId || busy !== null}
            onClick={() => void handleCorrectProof()}
            className="rounded border border-amber-400 bg-amber-50 px-2.5 py-1.5 font-bold text-amber-950 hover:bg-amber-100 disabled:opacity-40"
          >
            Corregir resumen (nueva versión)
          </button>
        </div>

        {proofEvents && (
          <div className="rounded border border-slate-200 bg-slate-50 p-3 text-xs space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2 font-bold text-slate-950">
              <span className="flex items-center gap-1.5">
                {proofEvents.summary.status === 'VERIFIED_BILATERAL' ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                ) : (
                  <ShieldAlert className="h-4 w-4 text-amber-700" aria-hidden="true" />
                )}
                Estado Proof: {proofEvents.summary.status}
              </span>
              <span>
                v{proofEvents.summary.version} · resumen v{proofEvents.summary.summary_version} ·
                ACK T:{proofEvents.summary.worker_ack ? 'SI' : 'NO'} / C:
                {proofEvents.summary.contractor_ack ? 'SI' : 'NO'}
              </span>
            </div>
            <ul className="space-y-1">
              {proofEvents.events.map((ev) => (
                <li key={ev.id} className="flex justify-between border-b border-slate-200 pb-1">
                  <span>
                    <strong>{ev.kind}</strong> ({ev.actor}) {ev.reason ? `— ${ev.reason}` : ''}
                  </span>
                  <span className="font-mono text-[11px] text-slate-600">{ev.recorded_at}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>

      {/* Bloque 3: Consulta normativa Croma Ley Chile */}
      <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs space-y-3">
        <h2 className="flex items-center gap-2 text-base font-extrabold text-slate-950">
          <BookOpen className="h-4 w-4 text-slate-800" aria-hidden="true" />
          Consulta normativa Ley Chile vía Croma (<code>api.croma.run</code>, sin PII)
        </h2>
        <div className="flex flex-wrap gap-2 text-xs">
          <input
            value={cromaQuery}
            onChange={(e) => setCromaQuery(e.target.value)}
            aria-label="Consulta normativa laboral agrícola"
            className="min-w-64 flex-1 rounded border border-slate-300 px-3 py-1.5"
          />
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => void handleCromaQuery()}
            className="rounded-md bg-slate-900 px-3 py-1.5 font-bold text-white hover:bg-slate-800"
          >
            Consultar normativa BCN/Croma
          </button>
        </div>
        {cromaResult && (
          <div className="rounded border border-slate-200 bg-slate-50 p-3 text-xs space-y-2">
            <p className="font-bold">
              Estado proveedor: {cromaResult.status} · {cromaResult.note}
            </p>
            {cromaResult.references.map((ref) => (
              <div key={ref.id} className="rounded border border-slate-200 bg-white p-2">
                <p className="font-bold">
                  {ref.title} ({ref.reference})
                </p>
                <p className="mt-0.5 text-slate-700">{ref.summary}</p>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
