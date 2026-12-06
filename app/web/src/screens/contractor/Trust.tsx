import { useState } from 'react';
import type { EvidenceRecordItem } from '../../contracts/types';
import { fmtDateTime } from '../../app/format';
import { navigate, useQuery, useTitle } from '../../app/router';
import { useAction, useRemote, useUser } from '../../app/session';
import { BackButton, Button, Card, Chip, ChevronLink, KeyValues, Notice, PageHeader, SelectField, Tabs, TextArea, TextField, type Tone } from '../../ui/primitives';
import { EmptyState, ErrorState, Loadable } from '../../ui/states';
import { ProofPanel } from './TrustProof';

type Tab = 'evidencia' | 'jornadas' | 'cumplimiento' | 'normativa';
const TABS: Array<{ id: Tab; label: string }> = [
  { id: 'evidencia', label: 'Evidencia' },
  { id: 'jornadas', label: 'Jornadas' },
  { id: 'cumplimiento', label: 'Cumplimiento' },
  { id: 'normativa', label: 'Normativa' },
];

export const EVIDENCE_KIND: Record<string, string> = {
  DECLARATION: 'Declaración',
  DOCUMENT_REVIEW: 'Revisión documental',
  NORMATIVE_REFERENCE: 'Referencia normativa',
  AUTHORIZED_REGISTRY: 'Registro autorizado',
};
export const EVIDENCE_STATUS: Record<string, { label: string; tone: Tone }> = {
  PENDIENTE: { label: 'Pendiente', tone: 'warn' },
  EVIDENCIA_REVISADA: { label: 'Revisado', tone: 'ok' },
  REQUIERE_ACLARACION: { label: 'Requiere aclaración', tone: 'warn' },
  NO_VERIFICABLE: { label: 'No verificable', tone: 'neutral' },
};

/** T01–T08 · Confianza: evidencia, jornadas Proof, cumplimiento bilateral y normativa. */
export function Trust() {
  useTitle('Confianza');
  const user = useUser();
  const tab = (TABS.find((t) => t.id === useQuery().get('tab'))?.id ?? 'evidencia') as Tab;
  return (
    <>
      <PageHeader title="Confianza" subtitle="Evidencia y cumplimiento basados en hechos; no hay un puntaje único." />
      <Tabs label="Confianza" tabs={TABS} value={tab} onChange={(t) => navigate(`/confianza?tab=${t}`, { replace: true })} />
      {tab === 'evidencia' && <EvidencePanel />}
      {tab === 'jornadas' && <ProofPanel />}
      {tab === 'cumplimiento' && <CompliancePanel subjectId={user.actorId} />}
      {tab === 'normativa' && <NormativePanel />}
    </>
  );
}

export function EvidencePanel() {
  const [type, setType] = useState<'WORKER' | 'CONTRACTOR' | 'FAENA'>('WORKER');
  const [subject, setSubject] = useState('');
  const [open, setOpen] = useState<EvidenceRecordItem | null>(null);
  const [creating, setCreating] = useState(false);
  const user = useUser();
  const options = useRemote(async (api) => {
    const [w, f] = await Promise.all([api.listWorkers().catch(() => ({ workers: [] })), api.getFaenas().catch(() => [])]);
    return { workers: w.workers.map((x) => [x.id, x.alias] as const), faenas: f.map((x) => [x.id, x.title] as const) };
  }, []);
  const subjects = type === 'WORKER' ? options.data?.workers ?? [] : type === 'FAENA' ? options.data?.faenas ?? [] : [[user.actorId, user.displayName] as const];
  const sid = subject || subjects[0]?.[0] || '';
  const records = useRemote((api) => (sid ? api.listEvidence(type, sid) : Promise.resolve({ records: [] })), [type, sid]);
  const name = subjects.find((s) => s[0] === sid)?.[1] ?? sid;

  if (open) return <EvidenceDetail record={open} subjectName={name} onBack={() => { setOpen(null); records.reload(); }} />;
  if (creating) return <EvidenceCreate type={type} subjectId={sid} subjectName={name} onDone={() => { setCreating(false); records.reload(); }} />;

  return (
    <>
      <div className="mb-4 grid gap-3 sm:grid-cols-2">
        <SelectField label="Tipo de consulta" value={type} onChange={(e) => { setType(e.target.value as typeof type); setSubject(''); }}>
          <option value="WORKER">Trabajador</option>
          <option value="CONTRACTOR">Contratista</option>
          <option value="FAENA">Faena</option>
        </SelectField>
        <SelectField label={type === 'FAENA' ? 'Faena' : 'Persona'} value={sid} onChange={(e) => setSubject(e.target.value)}>
          {subjects.map(([id, label]) => (
            <option key={id} value={id}>
              {label}
            </option>
          ))}
        </SelectField>
      </div>
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-lg font-bold">Registros de evidencia</h2>
        <Button variant="secondary" disabled={!sid} onClick={() => setCreating(true)}>
          Registrar evidencia
        </Button>
      </div>
      <Loadable state={records}>
        {(r) =>
          r.records.length === 0 ? (
            <EmptyState title="Sin evidencia registrada">Los antecedentes muestran fuente, fecha y estado.</EmptyState>
          ) : (
            <ul className="divide-y divide-linea rounded-xl border border-linea bg-white">
              {r.records.map((e) => {
                const st = EVIDENCE_STATUS[e.effective_status] ?? EVIDENCE_STATUS[e.status] ?? { label: e.effective_status, tone: 'neutral' as Tone };
                return (
                  <li key={e.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                    <div className="min-w-0">
                      <p className="font-bold">{e.summary}</p>
                      <p className="text-sm text-suave">
                        {EVIDENCE_KIND[e.kind] ?? e.kind} · {e.source.title || e.source.provider}
                      </p>
                    </div>
                    <span className="flex items-center gap-2">
                      <Chip tone={st.tone}>{st.label}</Chip>
                      <ChevronLink onClick={() => setOpen(e)}>Ver detalle</ChevronLink>
                    </span>
                  </li>
                );
              })}
            </ul>
          )
        }
      </Loadable>
      <p className="mt-3 text-sm text-suave">No presentamos evidencia como certificación legal.</p>
    </>
  );
}

/** T02 · Detalle y gestión: fuente y alcance visibles; corregir y apelar son acciones separadas. */
function EvidenceDetail({ record, subjectName, onBack }: { record: EvidenceRecordItem; subjectName: string; onBack: () => void }) {
  const [summary, setSummary] = useState(record.summary);
  const [reason, setReason] = useState('');
  const [appealReason, setAppealReason] = useState('');
  const correct = useAction();
  const appeal = useAction();
  const [msg, setMsg] = useState<string | null>(null);
  const st = EVIDENCE_STATUS[record.effective_status] ?? { label: record.effective_status, tone: 'neutral' as Tone };

  return (
    <div className="max-w-3xl">
      <BackButton label="Evidencia" onClick={onBack} />
      <div className="mt-2 flex flex-wrap items-center gap-3">
        <h2 className="text-xl font-black">Detalle de evidencia</h2>
        <Chip tone={st.tone}>{st.label}</Chip>
      </div>
      <p className="mb-4 text-sm text-suave">
        {subjectName} · {EVIDENCE_KIND[record.kind] ?? record.kind}
      </p>
      <Card>
        <KeyValues
          items={[
            ['Resumen', record.summary],
            ['Fuente', `${record.source.provider} · ${record.source.title}`],
            ['Referencia', record.source.reference],
            ['Procedencia', record.source.provenance],
            ['Propósito', record.purpose],
            ['Versión', String(record.version)],
          ]}
        />
        {record.limitations.length > 0 && <p className="mt-2 text-sm text-suave">Alcance: {record.limitations.join(' ')}</p>}
      </Card>
      {msg && <Notice tone="ok" className="mt-3">{msg}</Notice>}
      <Card className="mt-4">
        <h3 className="mb-3 font-bold">Registrar o corregir un antecedente</h3>
        <div className="space-y-3">
          <TextArea label="Resumen corregido" value={summary} onChange={(e) => setSummary(e.target.value)} />
          <TextField label="Fuente o motivo de la corrección" value={reason} onChange={(e) => setReason(e.target.value)} />
        </div>
        {correct.error && <div className="mt-3"><ErrorState compact error={correct.error} /></div>}
        <div className="mt-3 flex justify-end">
          <Button busy={correct.busy} disabled={!reason.trim() || !summary.trim()} onClick={async () => { const r = await correct.run((api) => api.correctEvidence(record.id, summary.trim(), reason.trim())); if (r) setMsg(`Corrección registrada (versión ${r.version}).`); }}>
            Guardar antecedente
          </Button>
        </div>
      </Card>
      <Card className="mt-4" tone="panel">
        <h3 className="mb-3 font-bold">Apelar vigencia</h3>
        <TextField label="Motivo de la apelación" value={appealReason} onChange={(e) => setAppealReason(e.target.value)} />
        {appeal.error && <div className="mt-3"><ErrorState compact error={appeal.error} /></div>}
        <div className="mt-3 flex justify-end">
          <Button variant="secondary" busy={appeal.busy} disabled={!appealReason.trim()} onClick={async () => { const r = await appeal.run((api) => api.appealEvidence(record.id, appealReason.trim())); if (r) setMsg('Apelación registrada; queda en revisión.'); }}>
            Apelar vigencia
          </Button>
        </div>
      </Card>
    </div>
  );
}

function EvidenceCreate({ type, subjectId, subjectName, onDone }: { type: string; subjectId: string; subjectName: string; onDone: () => void }) {
  const [f, setF] = useState({ kind: 'DECLARATION', purpose: '', summary: '', provider: '', title: '', reference: '' });
  const save = useAction();
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF((s) => ({ ...s, [k]: e.target.value }));
  const ready = f.purpose.trim() && f.summary.trim() && f.provider.trim() && f.title.trim() && f.reference.trim();
  return (
    <div className="max-w-3xl">
      <BackButton label="Evidencia" onClick={onDone} />
      <h2 className="mb-1 mt-2 text-xl font-black">Registrar evidencia</h2>
      <p className="mb-4 text-sm text-suave">{subjectName} · se registra como pendiente de revisión.</p>
      <Card>
        <div className="grid gap-4 sm:grid-cols-2">
          <SelectField label="Tipo" value={f.kind} onChange={set('kind')}>
            {Object.entries(EVIDENCE_KIND).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </SelectField>
          <TextField label="Propósito" placeholder="Capacitación de cosecha" value={f.purpose} onChange={set('purpose')} />
          <TextField label="Proveedor de la fuente" placeholder="Registro operacional" value={f.provider} onChange={set('provider')} />
          <TextField label="Título de la fuente" value={f.title} onChange={set('title')} />
          <TextField label="Referencia" placeholder="Folio, enlace o identificador" value={f.reference} onChange={set('reference')} />
        </div>
        <div className="mt-4">
          <TextArea label="Resumen" value={f.summary} onChange={set('summary')} />
        </div>
        {save.error && <div className="mt-3"><ErrorState compact error={save.error} /></div>}
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="secondary" onClick={onDone}>
            Cancelar
          </Button>
          <Button
            disabled={!ready}
            busy={save.busy}
            onClick={async () => {
              const r = await save.run((api) =>
                api.createEvidence({ subject_type: type, subject_id: subjectId, kind: f.kind, status: 'PENDIENTE', purpose: f.purpose.trim(), summary: f.summary.trim(), source_provider: f.provider.trim(), source_title: f.title.trim(), source_reference: f.reference.trim() }),
              );
              if (r) onDone();
            }}
          >
            Guardar antecedente
          </Button>
        </div>
      </Card>
    </div>
  );
}

/** T08 · Cumplimiento bilateral: proporciones con denominador; umbral de privacidad del backend. */
function CompliancePanel({ subjectId }: { subjectId: string }) {
  const agg = useRemote((api) => api.getEvaluationAggregates(subjectId, 5), [subjectId]);
  const catalog = useRemote((api) => api.getEvaluationCatalog(), []);
  return (
    <Loadable state={agg}>
      {(a) => {
        const extra = a as typeof a & { insufficient_sample?: boolean; privacy_notice?: string; min_sample_enforced?: number };
        const qText = (k: string) => catalog.data?.directions.WORKER_TO_CONTRACTOR.find((q) => q.key === k)?.es ?? k;
        return (
          <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
            <Card>
              <h2 className="text-lg font-bold">Cumplimiento bilateral</h2>
              <p className="mb-4 text-sm text-suave">Indicadores agregados de evaluaciones válidas.</p>
              {extra.insufficient_sample || a.aggregates.length === 0 ? (
                <EmptyState title="Muestra insuficiente">{extra.privacy_notice ?? 'Con muestra insuficiente se ocultan los porcentajes.'}</EmptyState>
              ) : (
                <ul className="space-y-4">
                  {a.aggregates.map((g) => (
                    <li key={g.question}>
                      <div className="flex justify-between gap-3 text-[15px]">
                        <span>{qText(g.question)}</span>
                        <span className="font-bold tabular-nums">
                          {g.yes} / {g.n}
                        </span>
                      </div>
                      <div className="mt-1 h-2.5 rounded-full bg-linea" aria-hidden="true">
                        <div className="h-full rounded-full bg-accion" style={{ width: `${g.n ? (g.yes / g.n) * 100 : 0}%` }} />
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
            <Card tone="panel">
              <h3 className="font-bold">Muestra y privacidad</h3>
              <p className="mt-1 text-sm text-suave">
                Se requieren al menos {extra.min_sample_enforced ?? a.min_sample} evaluaciones válidas para publicar tasas. No se exponen respuestas individuales.
              </p>
            </Card>
          </div>
        );
      }}
    </Loadable>
  );
}

/** T03 · Consulta normativa Croma: la referencia tiene prioridad sobre el texto generado. */
function NormativePanel() {
  const [q, setQ] = useState('');
  const run = useAction();
  const [res, setRes] = useState<Awaited<ReturnType<import('../../api').YuntaApiClient['queryNormative']>> | null>(null);
  return (
    <div className="max-w-3xl">
      <h2 className="text-lg font-bold">Consultar normativa</h2>
      <p className="mb-4 text-sm text-suave">Orientación con referencias; no certificación jurídica.</p>
      <Card>
        <div className="grid items-end gap-3 sm:grid-cols-[1fr_auto]">
          <TextField label="¿Qué quieres consultar?" placeholder="Descanso durante jornada agrícola" value={q} maxLength={240} onChange={(e) => setQ(e.target.value)} />
          <Button busy={run.busy} disabled={!q.trim()} onClick={async () => { const r = await run.run((api) => api.queryNormative(q.trim())); if (r) setRes(r); }}>
            Consultar
          </Button>
        </div>
      </Card>
      {run.error && <div className="mt-3"><ErrorState error={{ ...run.error, message: `${run.error.message} No se inventa evidencia.` }} /></div>}
      <Card className="mt-4">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="font-bold">Resultado de consulta</h3>
          <Chip tone={res ? 'ok' : 'neutral'}>{res ? res.status : 'Pendiente'}</Chip>
        </div>
        {!res ? (
          <p className="text-sm text-suave">Aquí aparecerá el resumen devuelto por el proveedor, junto con la referencia y fecha de consulta.</p>
        ) : res.references.length === 0 ? (
          <p className="text-sm text-suave">El proveedor no devolvió referencias para esta consulta.</p>
        ) : (
          <ul className="divide-y divide-linea">
            {res.references.map((r) => (
              <li key={r.id} className="py-3">
                <p className="font-bold">{r.title}</p>
                <p className="text-sm">{r.summary}</p>
                <p className="mt-1 text-xs text-suave">
                  Fuente y fecha: {r.reference} · {r.source.provider} · {fmtDateTime(r.source.retrieved_at)}
                </p>
              </li>
            ))}
          </ul>
        )}
        {res?.limitations.length ? <p className="mt-2 text-xs text-suave">{res.limitations.join(' ')}</p> : null}
      </Card>
      <p className="mt-3 text-sm text-suave">No presentamos respuestas simuladas como fuentes oficiales.</p>
    </div>
  );
}
