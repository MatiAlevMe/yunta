import { useEffect, useState } from 'react';
import type { YuntaApiClient } from '../../api';
import {
  YuntaApiError,
  type EvaluationQuestionItem,
  type LaborPassport,
  type PassportHistoryItem,
} from '../../contracts/types';
import { fmtDate, type Lang } from './labels';

interface Props {
  api: YuntaApiClient;
  passport: LaborPassport;
  lang: Lang;
  onChanged: () => Promise<void>;
  onError: (msg: string) => void;
}

const FALLBACK_QUESTIONS: EvaluationQuestionItem[] = [
  { key: 'cumplio_pago', label_es: '¿Te pagaron lo acordado?', label_ht: 'Èske yo peye w sa yo te dakò?' },
  { key: 'cumplio_horario', label_es: '¿Se respetaron los horarios?', label_ht: 'Èske yo respekte orè yo?' },
  { key: 'transporte_cumplido', label_es: '¿Se cumplió el transporte prometido?', label_ht: 'Èske yo respekte transpò a?' },
  { key: 'condiciones_informadas', label_es: '¿El trabajo fue como te contaron?', label_ht: 'Èske travay la te tankou yo te di?' },
  { key: 'servicios_basicos', label_es: '¿Había baños y agua?', label_ht: 'Èske te gen twalèt ak dlo?' },
  { key: 'buen_trato', label_es: '¿Recibiste buen trato?', label_ht: 'Èske yo trete w byen?' },
];

const ANSWER_OPTIONS: Array<{ code: string; es: string; ht: string }> = [
  { code: 'SI', es: 'Sí', ht: 'Wi' },
  { code: 'NO', es: 'No', ht: 'Non' },
  { code: 'NO_APLICA', es: 'No aplica', ht: 'Pa aplike' },
  { code: 'NO_SE', es: 'No sé', ht: 'M pa konnen' },
  { code: 'PREFIERO_NO_RESPONDER', es: 'Omitir', ht: 'Pa reponn' },
];

export function PassportEvaluationsProofPanel({ api, passport, lang, onChanged, onError }: Props) {
  const [questions, setQuestions] = useState<EvaluationQuestionItem[]>(FALLBACK_QUESTIONS);
  const [evalFor, setEvalFor] = useState<string | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const evaluations = passport.evaluations ?? [];

  useEffect(() => {
    if (api.mode !== 'http') return;
    void api
      .getEvaluationQuestions()
      .then((res) => {
        if (res.directions.WORKER_TO_CONTRACTOR?.length) {
          setQuestions(res.directions.WORKER_TO_CONTRACTOR);
        }
      })
      .catch(() => {
        // Conserva las claves oficiales del catálogo si el navegador está sin señal
      });
  }, [api]);

  const run = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    try {
      await fn();
      await onChanged();
    } catch (err) {
      onError(
        err instanceof YuntaApiError
          ? err.detail.message
          : lang === 'ht'
            ? 'Pa t kapab fini aksyon an.'
            : 'No se pudo completar la acción.',
      );
    } finally {
      setBusy(false);
    }
  };

  const confirmShift = (it: PassportHistoryItem) =>
    run(async () => {
      const proof = await api.getProof(it.assignment_id);
      await api.recordProofEvent(it.assignment_id, {
        kind: 'WORKER_ACK',
        summary_version: proof.summary_version,
        actorMode: 'worker',
      });
    });

  const sendEvaluation = (assignmentId: string) =>
    run(async () => {
      const body = questions
        .filter((q) => answers[q.key])
        .map((q) => ({ question: q.key, answer: answers[q.key] }));
      const existing = evaluations.find(
        (e) => e.assignment_id === assignmentId && e.direction === 'WORKER_TO_CONTRACTOR' && e.status !== 'WITHDRAWN',
      );
      if (existing) await api.rectifyEvaluation(existing.id, body, 'Rectificación solicitada por el trabajador');
      else await api.submitEvaluation({ assignment_id: assignmentId, direction: 'WORKER_TO_CONTRACTOR', answers: body });
      setEvalFor(null);
      setAnswers({});
    });

  return (
    <section className="space-y-4">
      {passport.labor_history.items.length === 0 && (
        <p className="rounded-xl border border-dashed border-slate-400 bg-white p-4 text-sm text-slate-700">
          {lang === 'ht' ? 'Poko gen jounen.' : 'Aún no tienes jornadas.'}
        </p>
      )}
      {passport.labor_history.items.map((it) => {
        const existing = evaluations.find(
          (e) => e.assignment_id === it.assignment_id && e.direction === 'WORKER_TO_CONTRACTOR' && e.status !== 'WITHDRAWN',
        );
        const closed = ['AWAITING_ACK', 'VERIFIED_BILATERAL', 'CLOSED_UNVERIFIED'].includes(it.proof_status);
        return (
          <article key={it.assignment_id} className="space-y-3 rounded-xl border border-slate-300 bg-white p-4">
            <div>
              <p className="text-base font-extrabold text-slate-950">{it.faena_title}</p>
              <p className="text-sm text-slate-700">
                {fmtDate(it.start_at, lang)} · Proof: <strong>{it.proof_status}</strong>
              </p>
            </div>
            {it.proof_status === 'AWAITING_ACK' && !it.worker_ack && (
              <button
                type="button"
                disabled={busy}
                onClick={() => void confirmShift(it)}
                className="w-full rounded-md bg-emerald-700 px-4 py-3 text-base font-bold text-white hover:bg-emerald-800 disabled:opacity-50"
              >
                {lang === 'ht' ? 'Konfime jounen sa' : 'Confirmar esta jornada (WORKER_ACK)'}
              </button>
            )}
            {it.worker_ack && !it.contractor_ack && (
              <p className="text-sm text-slate-700">
                {lang === 'ht' ? 'Ou konfime. Ap tann kontraktè a.' : 'Ya confirmaste. Falta que confirme el contratista.'}
              </p>
            )}
            {closed && !existing && evalFor !== it.assignment_id && (
              <button
                type="button"
                onClick={() => setEvalFor(it.assignment_id)}
                className="w-full rounded-md border border-slate-400 px-4 py-3 text-base font-bold text-slate-900 hover:bg-slate-100"
              >
                {lang === 'ht' ? 'Evalye kontraktè a' : 'Evaluar al contratista'}
              </button>
            )}
            {existing && (
              <div className="text-sm text-slate-700 space-y-1">
                <p>{lang === 'ht' ? 'Ou deja evalye jounen sa.' : 'Ya evaluaste esta jornada.'}</p>
                <div className="flex flex-wrap gap-3">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => setEvalFor(it.assignment_id)}
                    className="text-sm font-bold text-blue-800 underline"
                  >
                    {lang === 'ht' ? 'Korije evalyasyon an' : 'Rectificar evaluación'}
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void run(() => api.withdrawEvaluation(existing.id, 'Retiro voluntario del trabajador'))}
                    className="text-sm font-bold text-rose-800 underline"
                  >
                    {lang === 'ht' ? 'Retire evalyasyon an' : 'Retirar mi evaluación'}
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void run(() => api.appealEvaluation(existing.id, 'Disputa iniciada por el trabajador'))}
                    className="text-sm font-bold text-amber-800 underline"
                  >
                    {lang === 'ht' ? 'Konteste evalyasyon an' : 'Disputar evaluación'}
                  </button>
                </div>
              </div>
            )}
            {evalFor === it.assignment_id && (
              <div className="space-y-3 border-t border-slate-200 pt-3">
                {questions.map((q) => (
                  <div key={q.key}>
                    <p className="text-sm font-bold text-slate-900">
                      {lang === 'ht' ? q.label_ht : q.label_es}
                    </p>
                    <div className="mt-1 flex flex-wrap gap-1.5">
                      {ANSWER_OPTIONS.map((opt) => (
                        <button
                          key={opt.code}
                          type="button"
                          aria-pressed={answers[q.key] === opt.code}
                          onClick={() => setAnswers((a) => ({ ...a, [q.key]: opt.code }))}
                          className={`rounded-md border px-3 py-2 text-xs font-bold ${
                            answers[q.key] === opt.code
                              ? 'border-slate-900 bg-slate-900 text-white'
                              : 'border-slate-400 bg-white text-slate-900'
                          }`}
                        >
                          {opt[lang]}
                        </button>
                      ))}
                    </div>
                  </div>
                ))}
                <button
                  type="button"
                  disabled={busy || Object.keys(answers).length === 0}
                  onClick={() => void sendEvaluation(it.assignment_id)}
                  className="w-full rounded-md bg-slate-900 px-4 py-3 text-base font-bold text-white disabled:opacity-50"
                >
                  {lang === 'ht' ? 'Voye evalyasyon' : 'Enviar evaluación'}
                </button>
              </div>
            )}
          </article>
        );
      })}
    </section>
  );
}
