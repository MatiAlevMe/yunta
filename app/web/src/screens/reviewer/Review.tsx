import { useState } from 'react';
import type { PassportCompetency } from '../../contracts/types';
import { navigate, useQuery, useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { Button, Card, ChoiceGroup, Notice, PageHeader, SelectField, Tabs, TextArea } from '../../ui/primitives';
import { EmptyState, ErrorState, Loadable } from '../../ui/states';
import { EvidencePanel } from '../contractor/Trust';
import { BackingChip, competencyTitle, experienceText } from '../shared/passportParts';

const DECISIONS: Array<{ value: 'DOCUMENT_BACKED' | 'PENDING_REVIEW' | 'DISPUTED' | 'DECLARED'; label: string; detail: string }> = [
  { value: 'DOCUMENT_BACKED', label: 'Respaldo documental revisado', detail: 'Exige evidencia revisada vinculada.' },
  { value: 'PENDING_REVIEW', label: 'Pendiente de revisión', detail: 'Falta información para decidir.' },
  { value: 'DISPUTED', label: 'En disputa', detail: 'La evidencia no respalda lo declarado.' },
  { value: 'DECLARED', label: 'Mantener como declarado', detail: 'Sin elevar la categoría.' },
];

/** R02 · Revisión autorizada de respaldo: la evidencia no se eleva por inferencia del LLM. */
export function ReviewerTrust() {
  useTitle('Confianza');
  const tab = useQuery().get('tab') === 'evidencia' ? 'evidencia' : 'respaldo';
  return (
    <>
      <PageHeader title="Confianza" subtitle="Revisión de respaldo y evidencia con permisos de revisor." />
      <Tabs
        label="Confianza"
        tabs={[
          { id: 'respaldo', label: 'Respaldo de competencias' },
          { id: 'evidencia', label: 'Evidencia' },
        ]}
        value={tab}
        onChange={(t) => navigate(`/confianza?tab=${t}`, { replace: true })}
      />
      {tab === 'respaldo' ? <CompetencyReview /> : <EvidencePanel />}
    </>
  );
}

function CompetencyReview() {
  const workers = useRemote((api) => api.listWorkers(), []);
  const [wid, setWid] = useState('');
  const id = wid || workers.data?.workers[0]?.id || '';
  const pass = useRemote((api) => (id ? api.getContractorWorkerPassport(id) : Promise.resolve(null)), [id]);
  const [comp, setComp] = useState<PassportCompetency | null>(null);

  return (
    <Loadable state={workers}>
      {(w) => (
        <>
          <div className="mb-4 max-w-md">
            <SelectField label="Persona" value={id} onChange={(e) => { setWid(e.target.value); setComp(null); }}>
              {w.workers.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.alias}
                </option>
              ))}
            </SelectField>
          </div>
          <Loadable state={pass}>
            {(p) =>
              !p ? null : comp ? (
                <ReviewForm workerId={id} alias={p.basic_info.alias} comp={comp} onDone={() => { setComp(null); pass.reload(); }} />
              ) : p.competencies.length === 0 ? (
                <EmptyState title="Sin competencias declaradas" />
              ) : (
                <ul className="divide-y divide-linea rounded-xl border border-linea bg-white">
                  {p.competencies.map((c) => (
                    <li key={c.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                      <div>
                        <p className="font-bold">{competencyTitle(c)}</p>
                        <p className="text-sm text-suave">
                          {experienceText(c)} · {c.evidence_ids.length} evidencias vinculadas
                        </p>
                      </div>
                      <span className="flex items-center gap-2">
                        <BackingChip status={c.backing_status} />
                        <Button variant="secondary" onClick={() => setComp(c)}>
                          Revisar
                        </Button>
                      </span>
                    </li>
                  ))}
                </ul>
              )
            }
          </Loadable>
        </>
      )}
    </Loadable>
  );
}

function ReviewForm({ workerId, alias, comp, onDone }: { workerId: string; alias: string; comp: PassportCompetency; onDone: () => void }) {
  const [decision, setDecision] = useState<(typeof DECISIONS)[number]['value'] | null>(null);
  const [reason, setReason] = useState('');
  const save = useAction();
  const noEvidence = comp.evidence_ids.length === 0;
  return (
    <div className="max-w-2xl">
      <h2 className="text-xl font-black">Revisar respaldo de competencia</h2>
      <p className="mb-4 text-sm text-suave">
        {alias} · {competencyTitle(comp)}
      </p>
      <Card>
        <p className="font-bold">Competencia declarada</p>
        <p className="text-[15px]">
          {competencyTitle(comp)} · {experienceText(comp)}
        </p>
        <div className="mt-2">
          <BackingChip status={comp.backing_status} />
        </div>
        <p className="mt-3 font-bold">Evidencia vinculada</p>
        <p className="text-sm text-suave">{noEvidence ? 'Sin evidencia vinculada.' : comp.evidence_ids.join(', ')}</p>
      </Card>
      <Card className="mt-4">
        <ChoiceGroup legend="Resultado de revisión" options={DECISIONS.map((d) => ({ ...d, label: d.label, detail: d.detail }))} value={decision} onChange={setDecision} />
        <div className="mt-3">
          <TextArea label="Motivo" value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Actividad observada en registro" />
        </div>
        {decision === 'DOCUMENT_BACKED' && noEvidence && (
          <Notice className="mt-3">El respaldo documental exige evidencia revisada; el servidor rechazará la decisión sin ella.</Notice>
        )}
        {save.error && <div className="mt-3"><ErrorState compact error={save.error} /></div>}
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="secondary" onClick={onDone}>
            Volver
          </Button>
          <Button busy={save.busy} disabled={!decision || reason.trim().length < 3} onClick={async () => { const r = await save.run((api) => api.reviewCompetency(workerId, comp.id, decision!, reason.trim())); if (r !== undefined) onDone(); }}>
            Registrar revisión
          </Button>
        </div>
      </Card>
    </div>
  );
}
