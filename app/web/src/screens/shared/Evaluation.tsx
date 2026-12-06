import { useState } from 'react';
import type { EvaluationCatalog, EvaluationProposal } from '../../contracts/passportExtras';
import { EVALUATION_ANSWER_LABEL } from '../../contracts/passportExtras';
import { useAction, useRemote } from '../../app/session';
import { Button, Card, Checkbox, ChoiceGroup, KeyValues, Notice, TextArea } from '../../ui/primitives';
import { ErrorState, Loadable } from '../../ui/states';

type Direction = 'WORKER_TO_CONTRACTOR' | 'CONTRACTOR_TO_WORKER';
type Answers = Record<string, string>;

/**
 * T06/T07 (contratista) y W15/W16 (trabajador): catálogo real del backend, cinco respuestas válidas,
 * sin estrellas. El relato escrito pasa por el parser y solo se guarda tras confirmar.
 */
export function EvaluationFlow({
  assignmentId,
  direction,
  stepper,
  existingId,
  onDone,
}: {
  assignmentId: string;
  direction: Direction;
  stepper?: boolean;
  existingId?: string | null;
  onDone: (msg: string) => void;
}) {
  const catalog = useRemote((api) => api.getEvaluationCatalog(), []);
  return <Loadable state={catalog}>{(c) => <Form c={c} assignmentId={assignmentId} direction={direction} stepper={stepper} existingId={existingId} onDone={onDone} />}</Loadable>;
}

function Form({
  c,
  assignmentId,
  direction,
  stepper,
  existingId,
  onDone,
}: {
  c: EvaluationCatalog;
  assignmentId: string;
  direction: Direction;
  stepper?: boolean;
  existingId?: string | null;
  onDone: (msg: string) => void;
}) {
  const questions = c.directions[direction];
  const [answers, setAnswers] = useState<Answers>({});
  const [step, setStep] = useState(0);
  const [mode, setMode] = useState<'form' | 'story' | 'review'>('form');
  const [story, setStory] = useState('');
  const [proposal, setProposal] = useState<EvaluationProposal | null>(null);
  const [authorized, setAuthorized] = useState(false);
  const [reason, setReason] = useState('');
  const parse = useAction();
  const save = useAction();
  const options = c.answers.map((a) => ({ value: a, label: EVALUATION_ANSWER_LABEL[a] ?? a }));
  const rectify = Boolean(existingId) || proposal?.action_hint === 'RECTIFY';
  const rectifyId = existingId ?? proposal?.existing_evaluation_id ?? null;

  async function submit() {
    const list = questions.filter((q) => answers[q.key]).map((q) => ({ question: q.key, answer: answers[q.key] }));
    if (list.length === 0) return;
    const res = await save.run((api) =>
      rectify && rectifyId ? api.rectifyEvaluation(rectifyId, list, reason.trim()) : api.submitEvaluation({ assignment_id: assignmentId, direction, answers: list }),
    );
    if (res) onDone(rectify ? 'Evaluación rectificada.' : 'Evaluación guardada.');
  }

  async function interpret() {
    const res = await parse.run((api) => api.parseEvaluation({ assignment_id: assignmentId, direction, text: story.trim() }));
    if (res) {
      setProposal(res);
      const next: Answers = {};
      res.proposed_answers.forEach((a) => (next[a.question] = a.answer));
      setAnswers(next);
      setMode('review');
    }
  }

  const answeredCount = questions.filter((q) => answers[q.key]).length;
  const reasonOk = !rectify || reason.trim().length >= 3;

  if (mode === 'story') {
    return (
      <Card>
        <h3 className="font-bold">Evaluación desde un relato</h3>
        <p className="mb-3 text-sm text-suave">La IA interpreta tu texto; tú revisas lo que se guardará.</p>
        <TextArea label="Relato" rows={4} value={story} maxLength={1500} onChange={(e) => setStory(e.target.value)} placeholder="Realizó la cosecha acordada. Lo volvería a convocar." />
        {parse.error && <div className="mt-3"><ErrorState compact error={parse.error.kind === 'ai' ? { ...parse.error, title: 'IA no disponible', message: 'No se guardaron cambios. Responde las preguntas manualmente.' } : parse.error} /></div>}
        <div className="mt-3 flex flex-wrap justify-end gap-2">
          <Button variant="secondary" onClick={() => setMode('form')}>
            Responder manualmente
          </Button>
          <Button busy={parse.busy} disabled={!story.trim()} onClick={() => void interpret()}>
            Interpretar relato
          </Button>
        </div>
      </Card>
    );
  }

  if (mode === 'review' || (stepper && step >= questions.length)) {
    return (
      <Card>
        <h3 className="font-bold">{proposal ? 'Respuestas sugeridas' : 'Revisar evaluación'}</h3>
        {proposal && <p className="mb-2 text-sm text-suave">Interpretación de tu relato. Nada se guarda hasta que confirmes.</p>}
        <KeyValues items={questions.map((q) => [q.es, answers[q.key] ? EVALUATION_ANSWER_LABEL[answers[q.key]] : 'Sin respuesta'] as [string, string])} />
        {proposal && proposal.unanswered_questions.length > 0 && <p className="mt-2 text-sm text-suave">Sin respuesta: {proposal.unanswered_questions.length} preguntas. Las respuestas omitidas no cuentan.</p>}
        {rectify && <div className="mt-3"><TextArea label="Motivo de la rectificación" value={reason} onChange={(e) => setReason(e.target.value)} /></div>}
        {proposal && (
          <Checkbox checked={authorized} onChange={setAuthorized}>
            Revisé y autorizo estas respuestas.
          </Checkbox>
        )}
        {save.error && <div className="mt-3"><ErrorState compact error={save.error} /></div>}
        <div className="mt-3 flex flex-wrap justify-end gap-2">
          <Button variant="secondary" onClick={() => { setMode('form'); setStep(0); }}>
            Cambiar respuestas
          </Button>
          <Button busy={save.busy} disabled={answeredCount === 0 || (proposal !== null && !authorized) || !reasonOk} onClick={() => void submit()}>
            {rectify ? 'Rectificar evaluación' : proposal ? 'Confirmar evaluación' : 'Enviar evaluación'}
          </Button>
        </div>
      </Card>
    );
  }

  if (stepper) {
    const q = questions[step];
    return (
      <Card>
        <p className="text-sm font-bold text-suave">
          Pregunta {step + 1} de {questions.length}
        </p>
        <div className="mt-3">
          <ChoiceGroup legend={<span className="text-lg">{q.es}</span>} options={options} value={answers[q.key] ?? null} onChange={(v) => setAnswers((a) => ({ ...a, [q.key]: v }))} />
        </div>
        <div className="mt-4 flex flex-wrap justify-between gap-2">
          <Button variant="ghost" disabled={step === 0} onClick={() => setStep((s) => s - 1)}>
            Anterior
          </Button>
          <Button onClick={() => setStep((s) => s + 1)}>{step + 1 === questions.length ? 'Revisar respuestas' : answers[q.key] ? 'Siguiente pregunta' : 'Omitir pregunta'}</Button>
        </div>
      </Card>
    );
  }

  return (
    <Card>
      <p className="mb-3 text-sm text-suave">Registra hechos observados, no una nota personal.</p>
      <div className="space-y-5">
        {questions.map((q) => (
          <ChoiceGroup key={q.key} layout="row" legend={q.es} options={options} value={answers[q.key] ?? null} onChange={(v) => setAnswers((a) => ({ ...a, [q.key]: v }))} />
        ))}
      </div>
      {rectify && <div className="mt-4"><TextArea label="Motivo de la rectificación" value={reason} onChange={(e) => setReason(e.target.value)} /></div>}
      {save.error && <div className="mt-3"><ErrorState compact error={save.error} /></div>}
      <Notice tone="neutral" className="mt-4">Evaluación voluntaria · sin listas negras ni estrellas.</Notice>
      <div className="mt-4 flex flex-wrap justify-end gap-2">
        <Button variant="secondary" onClick={() => setMode('story')}>
          Usar relato escrito
        </Button>
        <Button busy={save.busy} disabled={answeredCount === 0 || !reasonOk} onClick={() => void submit()}>
          {rectify ? 'Rectificar evaluación' : 'Guardar evaluación'}
        </Button>
      </div>
    </Card>
  );
}
