import { useState } from 'react';
import type { LaborPassport, PassportCompetency } from '../../contracts/types';
import { navigate, useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { Button, Card, ChoiceGroup, Notice, PageHeader, SelectField, TextArea, TextField } from '../../ui/primitives';
import { EmptyState, ErrorState } from '../../ui/states';
import { EVIDENCE_KIND, EVIDENCE_STATUS } from '../contractor/Trust';
import { BackingChip, CompetencyList, competencyTitle } from '../shared/passportParts';
import { PassportBack, WithPassport } from './Passport';

/** W09 · Competencias y experiencia: declarado vs. respaldado, sin estrellas. */
export function PassportSkills() {
  useTitle('Lo que sé hacer');
  return (
    <WithPassport>
      {(p) => (
        <>
          <PageHeader back={<PassportBack />} title="Lo que sé hacer" />
          <CompetencyList items={p.competencies} onEdit={(c) => navigate(`/pasaporte/competencias/${encodeURIComponent(c.id)}`)} />
          <p className="mt-3 text-sm text-suave">Los respaldos indican de dónde viene cada dato.</p>
          <Button block className="mt-5" onClick={() => navigate('/pasaporte/competencias/nueva')}>
            + Agregar habilidad
          </Button>
        </>
      )}
    </WithPassport>
  );
}

/** W10 · Agregar o editar competencia (catálogo; clave natural actividad/cultivo). */
export function PassportSkillEdit({ id }: { id?: string }) {
  useTitle(id ? 'Editar habilidad' : 'Agregar habilidad');
  return (
    <WithPassport>
      {(p, set) => {
        const c = id ? p.competencies.find((x) => x.id === id) : undefined;
        if (id && !c) return <EmptyState title="Habilidad no encontrada" action={<Button onClick={() => navigate('/pasaporte/competencias')}>Volver</Button>} />;
        return <SkillForm p={p} set={set} c={c} />;
      }}
    </WithPassport>
  );
}

function SkillForm({ p, set, c }: { p: LaborPassport; set: (p: LaborPassport) => void; c?: PassportCompetency }) {
  const catalog = useRemote((api) => api.getSkillsCatalog(), []);
  const [activity, setActivity] = useState(c?.activity_code ?? '');
  const [crop, setCrop] = useState(c?.crop_code ?? '');
  const [seasons, setSeasons] = useState(c?.seasons_declared?.toString() ?? '');
  const [tasks, setTasks] = useState(c?.tasks_description ?? '');
  const act = useAction();
  const del = useAction();
  const seasonsN = seasons.trim() ? Number(seasons) : null;

  async function save() {
    const payload = {
      activity_code: activity,
      crop_code: crop.trim() || null,
      seasons_declared: seasonsN,
      tasks_description: tasks.trim(),
      expected_profile_version: p.basic_info.profile_version,
    };
    const r = await act.run((api) => (c ? api.updatePassportCompetency(c.id, payload) : api.addPassportCompetency(payload)));
    if (r) {
      set(r);
      navigate('/pasaporte/competencias', { replace: true });
    }
  }

  return (
    <>
      <PageHeader back={<PassportBack to="/pasaporte/competencias" />} title={c ? 'Editar habilidad' : 'Agregar habilidad'} />
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          void save();
        }}
      >
        <SelectField label="Actividad" value={activity} onChange={(e) => setActivity(e.target.value)} required>
          <option value="">Elige una actividad</option>
          {(catalog.data?.catalog ?? []).map((k) => (
            <option key={k.code} value={k.code}>
              {k.label_es}
            </option>
          ))}
        </SelectField>
        {catalog.error && <ErrorState compact error={catalog.error} onRetry={catalog.reload} />}
        <TextField label="Cultivo" optional value={crop} onChange={(e) => setCrop(e.target.value)} maxLength={48} placeholder="Ej.: cereza" />
        <TextField label="Temporadas" optional inputMode="numeric" value={seasons} onChange={(e) => setSeasons(e.target.value.replace(/\D/g, ''))} maxLength={2} />
        <TextArea label="¿Qué hacías?" optional value={tasks} onChange={(e) => setTasks(e.target.value)} maxLength={300} />
        {act.error && <ErrorState compact error={act.error} />}
        <Button type="submit" block busy={act.busy} disabled={!activity}>
          Guardar habilidad
        </Button>
        {c && (
          <>
            <Button type="button" block variant="secondary" onClick={() => navigate(`/pasaporte/competencias/${encodeURIComponent(c.id)}/respaldo`)}>
              Vincular respaldo
            </Button>
            {del.error && <ErrorState compact error={del.error} />}
            <Button
              type="button"
              block
              variant="ghost"
              busy={del.busy}
              onClick={async () => {
                const r = await del.run((api) => api.deletePassportCompetency(c.id));
                if (r) {
                  set(r);
                  navigate('/pasaporte/competencias', { replace: true });
                }
              }}
            >
              Eliminar habilidad
            </Button>
          </>
        )}
      </form>
    </>
  );
}

/** W10b · Vincular respaldo: solo evidencia propia ya registrada. */
export function PassportSkillEvidence({ id }: { id: string }) {
  useTitle('Respaldar habilidad');
  return (
    <WithPassport>
      {(p, set) => {
        const c = p.competencies.find((x) => x.id === id);
        if (!c) return <EmptyState title="Habilidad no encontrada" />;
        return <EvidenceLink p={p} set={set} c={c} />;
      }}
    </WithPassport>
  );
}

function EvidenceLink({ p, set, c }: { p: LaborPassport; set: (p: LaborPassport) => void; c: PassportCompetency }) {
  const linked = p.trust.evidence.filter((e) => c.evidence_ids.includes(e.id));
  const available = p.trust.evidence.filter((e) => !c.evidence_ids.includes(e.id));
  const [pick, setPick] = useState<string | null>(null);
  const act = useAction();
  async function run(fn: () => Promise<LaborPassport | undefined>) {
    const r = await fn();
    if (r) {
      set(r);
      setPick(null);
    }
  }
  return (
    <>
      <PageHeader back={<PassportBack to={`/pasaporte/competencias/${encodeURIComponent(c.id)}`} />} title="Respaldar habilidad" subtitle={competencyTitle(c)} />
      <div className="mb-3">
        <BackingChip status={c.backing_status} />
      </div>
      <p className="mb-4">Vincula una evidencia existente que te pertenezca.</p>
      {linked.length > 0 && (
        <>
          <h2 className="mb-2 font-bold">Respaldos vinculados</h2>
          <ul className="mb-4 space-y-2">
            {linked.map((e) => (
              <Card as="li" key={e.id} tone="menta" className="flex items-start justify-between gap-2">
                <span>
                  <span className="block font-bold">{EVIDENCE_KIND[e.kind] ?? e.kind}</span>
                  <span className="block text-sm">{e.summary}</span>
                  <span className="block text-sm text-suave">{EVIDENCE_STATUS[e.status]?.label ?? e.status}</span>
                </span>
                <Button variant="link" disabled={act.busy} onClick={() => void run(() => act.run((api) => api.unlinkCompetencyEvidence(c.id, e.id)))}>
                  Quitar respaldo
                </Button>
              </Card>
            ))}
          </ul>
        </>
      )}
      {available.length === 0 ? (
        <Notice tone="neutral" title="No tienes otra evidencia registrada">
          Las evidencias las registra una persona autorizada; aquí no se suben documentos.
        </Notice>
      ) : (
        <ChoiceGroup
          legend="Evidencia disponible"
          value={pick}
          onChange={setPick}
          options={available.map((e) => ({ value: e.id, label: EVIDENCE_KIND[e.kind] ?? e.kind, detail: `${e.summary} · ${EVIDENCE_STATUS[e.status]?.label ?? e.status}` }))}
        />
      )}
      {act.error && <div className="mt-3"><ErrorState compact error={act.error} /></div>}
      {available.length > 0 && (
        <Button block className="mt-5" busy={act.busy} disabled={!pick} onClick={() => void run(() => act.run((api) => api.linkCompetencyEvidence(c.id, pick!)))}>
          Vincular evidencia
        </Button>
      )}
    </>
  );
}
