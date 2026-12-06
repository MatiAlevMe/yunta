import { useState } from 'react';
import type { EnrichmentPlanResponse, FaenaDetail } from '../../contracts/types';
import { localInputToIso } from '../../app/format';
import { useAction } from '../../app/session';
import { Button, Card, Checkbox, Chip, Notice, SelectField, TextField } from '../../ui/primitives';
import { ErrorState } from '../../ui/states';

/** I07 · Enriquecer datos faltantes: solo lo necesario para resolver una barrera, con dato autorizado. */
export function EnrichmentPanel({ faenas, alias }: { faenas: FaenaDetail[]; alias: Record<string, string> }) {
  const [faenaId, setFaenaId] = useState(faenas[0]?.id ?? '');
  const [plan, setPlan] = useState<EnrichmentPlanResponse | null>(null);
  const [qid, setQid] = useState<string | null>(null);
  const [win, setWin] = useState({ date: '', from: '07:00', to: '15:00' });
  const [confirmed, setConfirmed] = useState(false);
  const [outcome, setOutcome] = useState<string | null>(null);
  const create = useAction();
  const answer = useAction();

  async function analyze() {
    setOutcome(null);
    const res = await create.run((api) => api.createEnrichmentPlan(faenaId || undefined));
    if (res) {
      setPlan(res);
      setQid(res.questions[0]?.id ?? null);
    }
  }

  const q = plan?.questions.find((x) => x.id === qid) ?? null;

  async function save() {
    if (!plan || !q || !confirmed) return;
    const isSchedule = /avail|horar|window/i.test(q.field);
    const payload = isSchedule
      ? { worker_id: q.worker_id, approve: true, availability_windows: [{ start_at: localInputToIso(`${win.date}T${win.from}`), end_at: localInputToIso(`${win.date}T${win.to}`) }] }
      : /transport/i.test(q.field)
        ? { worker_id: q.worker_id, approve: true, transport_add: q.suggested_values?.slice(0, 1) ?? [] }
        : { worker_id: q.worker_id, approve: true, skills_add: q.suggested_values?.slice(0, 1) ?? [] };
    const res = await answer.run((api) => api.answerEnrichment(plan.plan_id, payload));
    if (res) setOutcome(`Dato guardado. Cobertura ${res.coverage_before} → ${res.coverage_after}. Reoptimiza la planificación para usarlo.`);
  }

  return (
    <div className="max-w-3xl">
      <h2 className="text-lg font-bold">Datos faltantes</h2>
      <p className="mb-4 text-sm text-suave">Completar información que impide evaluar compatibilidad.</p>
      <Card className="mb-4">
        <div className="grid items-end gap-3 sm:grid-cols-[1fr_auto]">
          <SelectField label="Faena" value={faenaId} onChange={(e) => setFaenaId(e.target.value)}>
            {faenas.map((f) => (
              <option key={f.id} value={f.id}>
                {f.title}
              </option>
            ))}
          </SelectField>
          <Button busy={create.busy} onClick={() => void analyze()}>
            Detectar datos faltantes
          </Button>
        </div>
      </Card>
      {create.error && (
        <ErrorState
          error={
            create.error.kind === 'ai'
              ? { ...create.error, title: 'IA no disponible', message: 'No se guardaron cambios. Cada persona puede completar sus horarios en su pasaporte; vuelve a intentar más tarde.' }
              : create.error
          }
        />
      )}
      {plan && plan.questions.length === 0 && <Notice tone="ok">No hay datos faltantes que bloqueen la cobertura.</Notice>}
      {plan && plan.questions.length > 0 && (
        <>
          <SelectField label="Dato a completar" value={qid ?? ''} onChange={(e) => setQid(e.target.value)}>
            {plan.questions.map((x) => (
              <option key={x.id} value={x.id}>
                {alias[x.worker_id] ?? x.worker_id} · {x.field}
              </option>
            ))}
          </SelectField>
          {q && (
            <Card className="mt-4">
              <div className="flex items-center justify-between gap-2">
                <p className="font-bold">
                  {alias[q.worker_id] ?? q.worker_id} · {q.field}
                </p>
                <Chip tone="warn">Por confirmar</Chip>
              </div>
              <p className="mt-1 text-sm text-suave">{q.prompt}</p>
              {/avail|horar|window/i.test(q.field) ? (
                <div className="mt-3 grid gap-3 sm:grid-cols-3">
                  <TextField label="Fecha" type="date" value={win.date} onChange={(e) => setWin((w) => ({ ...w, date: e.target.value }))} />
                  <TextField label="Desde" type="time" value={win.from} onChange={(e) => setWin((w) => ({ ...w, from: e.target.value }))} />
                  <TextField label="Hasta" type="time" value={win.to} onChange={(e) => setWin((w) => ({ ...w, to: e.target.value }))} />
                </div>
              ) : (
                <p className="mt-3 text-[15px]">Valor sugerido: {q.suggested_values?.join(', ') || 'sin sugerencia'}</p>
              )}
              <Checkbox checked={confirmed} onChange={setConfirmed}>
                La persona confirmó este dato. Sin confirmación, el dato se mantiene desconocido.
              </Checkbox>
              {answer.error && <ErrorState compact error={answer.error} />}
              {outcome && <Notice tone="ok" className="mt-2">{outcome}</Notice>}
              <div className="mt-3 flex justify-end">
                <Button disabled={!confirmed || (/avail|horar|window/i.test(q.field) && !win.date)} busy={answer.busy} onClick={() => void save()}>
                  Guardar dato autorizado
                </Button>
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
