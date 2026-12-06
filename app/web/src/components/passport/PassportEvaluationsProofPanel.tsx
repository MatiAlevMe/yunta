import { useState } from 'react';
import type { YuntaApiClient } from '../../api';
import { YuntaApiError, type LaborPassport, type PassportHistoryItem } from '../../contracts/types';
import { fmtDate, type Lang } from './labels';

interface Props {
  api: YuntaApiClient;
  passport: LaborPassport;
  lang: Lang;
  onChanged: () => Promise<void>;
  onError: (msg: string) => void;
}

const QUESTIONS: Array<{ key: string; es: string; ht: string }> = [
  { key: 'cumplio_pago', es: '¿Te pagaron lo acordado?', ht: 'Èske yo peye w sa yo te dakò?' },
  { key: 'cumplio_horario', es: '¿Se respetaron los horarios?', ht: 'Èske yo respekte orè yo?' },
  { key: 'transporte_cumplido', es: '¿Se cumplió el transporte prometido?', ht: 'Èske yo respekte transpò a?' },
  { key: 'condiciones_informadas', es: '¿El trabajo fue como te contaron?', ht: 'Èske travay la te tankou yo te di?' },
  { key: 'servicios_basicos', es: '¿Había baños y agua?', ht: 'Èske te gen twalèt ak dlo?' },
  { key: 'buen_trato', es: '¿Recibiste buen trato?', ht: 'Èske yo trete w byen?' },
];

export function PassportEvaluationsProofPanel({ api, passport, lang, onChanged, onError }: Props) {
  const [evalFor, setEvalFor] = useState<string | null>(null);
  const [answers, setAnswers] = useState<Record<string, 'SI' | 'NO'>>({});
  const [busy, setBusy] = useState(false);
  const evaluations = passport.evaluations ?? [];

  const run = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    try {
      await fn();
      await onChanged();
    } catch (err) {
      onError(err instanceof YuntaApiError ? err.detail.message : lang === 'ht' ? 'Pa t kapab fini aksyon an.' : 'No se pudo completar la acción.');
    } finally {
      setBusy(false);
    }
  };

  const confirmShift = (it: PassportHistoryItem) =>
    run(async () => {
      const proof = await api.getProof(it.assignment_id);
      await api.recordProofEvent(it.assignment_id, { kind: 'WORKER_ACK', summary_version: proof.summary_version, actorMode: 'worker' });
    });

  const sendEvaluation = (assignmentId: string) =>
    run(async () => {
      const body = QUESTIONS.filter((q) => answers[q.key]).map((q) => ({ question: q.key, answer: answers[q.key] }));
      const existing = evaluations.find((e) => e.assignment_id === assignmentId && e.direction === 'WORKER_TO_CONTRACTOR' && e.status !== 'WITHDRAWN');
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
        const existing = evaluations.find((e) => e.assignment_id === it.assignment_id && e.direction === 'WORKER_TO_CONTRACTOR' && e.status !== 'WITHDRAWN');
        const closed = ['AWAITING_ACK', 'VERIFIED_BILATERAL', 'CLOSED_UNVERIFIED'].includes(it.proof_status);
        return (
          <article key={it.assignment_id} className="space-y-3 rounded-xl border border-slate-300 bg-white p-4">
            <div>
              <p className="text-base font-extrabold text-slate-950">{it.faena_title}</p>
              <p className="text-sm text-slate-700">{fmtDate(it.start_at, lang)}</p>
            </div>
            {it.proof_status === 'AWAITING_ACK' && !it.worker_ack && (
              <button
                type="button"
                disabled={busy}
                onClick={() => void confirmShift(it)}
                className="w-full rounded-md bg-emerald-700 px-4 py-3 text-base font-bold text-white hover:bg-emerald-800 disabled:opacity-50"
              >
                {lang === 'ht' ? 'Konfime jounen sa' : 'Confirmar esta jornada'}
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
              <div className="text-sm text-slate-700">
                <p>{lang === 'ht' ? 'Ou deja evalye jounen sa.' : 'Ya evaluaste esta jornada.'}</p>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void run(() => api.withdrawEvaluation(existing.id, 'Retiro voluntario del trabajador'))}
                  className="mt-1 text-sm font-bold text-rose-800 underline"
                >
                  {lang === 'ht' ? 'Retire evalyasyon an' : 'Retirar mi evaluación'}
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void run(() => api.appealEvaluation(existing.id, 'Disputa iniciada por el trabajador'))}
                  className="ml-3 mt-1 text-sm font-bold text-amber-800 underline"
                >
                  {lang === 'ht' ? 'Konteste evalyasyon an' : 'Disputar evaluación'}
                </button>
              </div>
            )}
            {evalFor === it.assignment_id && (
              <div className="space-y-3 border-t border-slate-200 pt-3">
                {QUESTIONS.map((q) => (
                  <div key={q.key}>
                    <p className="text-sm font-bold text-slate-900">{q[lang]}</p>
                    <div className="mt-1 flex gap-2">
                      {(['SI', 'NO'] as const).map((v) => (
                        <button
                          key={v}
                          type="button"
                          aria-pressed={answers[q.key] === v}
                          onClick={() => setAnswers((a) => ({ ...a, [q.key]: v }))}
                          className={`flex-1 rounded-md border px-3 py-3 text-base font-bold ${
                            answers[q.key] === v ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-400 bg-white text-slate-900'
                          }`}
                        >
                          {v === 'SI' ? (lang === 'ht' ? 'Wi' : 'Sí') : 'No'}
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
