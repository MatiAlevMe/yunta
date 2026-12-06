import { useState } from 'react';
import { Sparkles } from 'lucide-react';
import type { LaborPassport, PassportProfileUpdate } from '../../contracts/types';
import { fmtDateTime, fmtMoney } from '../../app/format';
import { goBack, navigate, useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { Avatar, BackButton, Button, Card, Checkbox, ChoiceGroup, ListRow, Notice, PageHeader, SelectField, TextField } from '../../ui/primitives';
import { EmptyState, ErrorState, Loadable } from '../../ui/states';

export function PassportBack({ to = '/pasaporte', label = 'Volver' }: { to?: string; label?: string }) {
  return <BackButton label={label} onClick={() => goBack(to)} />;
}

/** Carga el pasaporte propio y entrega un setter para reflejar la respuesta de cada mutación. */
export function WithPassport({ children }: { children: (p: LaborPassport, set: (p: LaborPassport) => void, reload: () => void) => React.ReactNode }) {
  const pass = useRemote((api) => api.getMyPassport(), []);
  return <Loadable state={pass}>{(p) => children(p, pass.setData, pass.reload)}</Loadable>;
}

/** W07 · Pasaporte laboral: concentrador de cuatro tareas. */
export function PassportHome() {
  useTitle('Mi pasaporte laboral');
  return (
    <WithPassport>
      {(p) => (
        <>
          <PageHeader title="Mi pasaporte laboral" subtitle="Tus datos y experiencia de trabajo." />
          <Card className="mb-4 flex items-center gap-3">
            <Avatar name={p.basic_info.alias} size="lg" />
            <div className="min-w-0 flex-1">
              <p className="text-[17px] font-bold">{p.basic_info.alias}</p>
              <p className="text-sm text-suave">{p.basic_info.zone_label || 'Sector sin declarar'}</p>
            </div>
            <Button variant="link" onClick={() => navigate('/pasaporte/perfil')}>
              Editar
            </Button>
          </Card>
          <nav aria-label="Secciones del pasaporte" className="rounded-xl border border-linea px-4">
            <ListRow title="Lo que sé hacer" detail="Competencias y experiencia" onClick={() => navigate('/pasaporte/competencias')} />
            <ListRow title="Mis horarios" detail="Disponibilidad y compromisos" onClick={() => navigate('/pasaporte/horarios')} />
            <ListRow title="Mi historial" detail="Jornadas y evaluaciones" onClick={() => navigate('/pasaporte/historial')} />
            <ListRow title="Compartir pasaporte" detail="Tú decides qué mostrar" onClick={() => navigate('/pasaporte/compartir')} />
          </nav>
          <Button block variant="secondary" className="mt-5" onClick={() => navigate('/pasaporte/ia')}>
            <Sparkles className="h-4 w-4" aria-hidden="true" /> Actualizar con ayuda de IA
          </Button>
          <p className="mt-4 text-xs text-suave">{p.disclaimer}</p>
        </>
      )}
    </WithPassport>
  );
}

function useProfileSave(p: LaborPassport, set: (p: LaborPassport) => void) {
  const act = useAction();
  const [saved, setSaved] = useState(false);
  async function save(patch: Omit<PassportProfileUpdate, 'expected_profile_version'>) {
    setSaved(false);
    const r = await act.run((api) => api.updateMyPassportProfile({ expected_profile_version: p.basic_info.profile_version, ...patch }));
    if (r) {
      set(r);
      setSaved(true);
    }
  }
  return { ...act, save, saved };
}

/** W08 · Editar perfil: solo datos básicos; preferencias en una tarea aparte. */
export function PassportProfile() {
  useTitle('Mi perfil');
  return <WithPassport>{(p, set, reload) => <ProfileForm p={p} set={set} reload={reload} />}</WithPassport>;
}

function ProfileForm({ p, set, reload }: { p: LaborPassport; set: (p: LaborPassport) => void; reload: () => void }) {
  const [alias, setAlias] = useState(p.basic_info.alias);
  const [zone, setZone] = useState(p.basic_info.zone_label);
  const [lang, setLang] = useState<'es' | 'ht'>(p.basic_info.language.startsWith('ht') ? 'ht' : 'es');
  const s = useProfileSave(p, set);
  return (
    <>
      <PageHeader back={<PassportBack />} title="Mi perfil" />
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          void s.save({ alias: alias.trim(), zone_label: zone.trim(), language: lang });
        }}
      >
        <TextField label="Nombre que usas" value={alias} onChange={(e) => setAlias(e.target.value)} minLength={2} maxLength={80} required />
        <TextField label="Sector" value={zone} onChange={(e) => setZone(e.target.value)} maxLength={120} />
        <SelectField label="Idioma" value={lang} onChange={(e) => setLang(e.target.value as 'es' | 'ht')} hint="Solo para comunicarnos contigo; nunca se usa para seleccionar.">
          <option value="es">Español</option>
          <option value="ht">Kreyòl ayisyen</option>
        </SelectField>
        <div className="rounded-xl border border-linea px-4">
          <ListRow title="Mis preferencias" detail="Transporte, pago y traslado" onClick={() => navigate('/pasaporte/preferencias')} />
        </div>
        {s.error && <ErrorState compact error={s.error} onRetry={s.error.kind === 'conflict' ? reload : undefined} />}
        {s.saved && <Notice tone="ok">Cambios guardados.</Notice>}
        <Button type="submit" block busy={s.busy} disabled={alias.trim().length < 2}>
          Guardar cambios
        </Button>
      </form>
    </>
  );
}

/** W08b · Preferencias de trabajo: la persona define sus condiciones; null limpia. */
export function PassportPreferences() {
  useTitle('Mis preferencias');
  return <WithPassport>{(p, set, reload) => <PreferencesForm p={p} set={set} reload={reload} />}</WithPassport>;
}

function PreferencesForm({ p, set, reload }: { p: LaborPassport; set: (p: LaborPassport) => void; reload: () => void }) {
  const pr = p.preferences;
  const [transport, setTransport] = useState<string>(pr.transport_preferences[0] ?? '');
  const [minutes, setMinutes] = useState(pr.max_travel_minutes?.toString() ?? '');
  const [pay, setPay] = useState(pr.min_pay_minor?.toString() ?? '');
  const [continuity, setContinuity] = useState(pr.continuity_opt_in);
  const s = useProfileSave(p, set);
  const minutesN = minutes.trim() ? Number(minutes) : null;
  const payN = pay.trim() ? Number(pay) : null;
  const invalid = (minutesN !== null && (!Number.isInteger(minutesN) || minutesN < 5 || minutesN > 240)) || (payN !== null && (!Number.isInteger(payN) || payN < 0));
  return (
    <>
      <PageHeader back={<PassportBack to="/pasaporte/perfil" />} title="Mis preferencias" />
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          void s.save({
            transport_preferences: transport ? [transport] : [],
            max_travel_minutes: minutesN,
            min_pay_minor: payN,
            min_pay_unit: payN === null ? null : 'JORNADA',
            continuity_opt_in: continuity,
          });
        }}
      >
        <ChoiceGroup
          legend="Transporte preferido"
          value={transport}
          onChange={setTransport}
          options={[
            { value: 'BUS', label: 'Bus del contratista' },
            { value: 'SELF', label: 'Por mi cuenta' },
            { value: '', label: 'Sin preferencia' },
          ]}
        />
        <TextField label="Máximo tiempo de traslado (minutos)" inputMode="numeric" value={minutes} onChange={(e) => setMinutes(e.target.value.replace(/\D/g, ''))} optional hint="Entre 5 y 240 minutos. Déjalo vacío para no declararlo." />
        <TextField
          label="Pago mínimo por jornada (CLP)"
          inputMode="numeric"
          value={pay}
          onChange={(e) => setPay(e.target.value.replace(/\D/g, ''))}
          optional
          hint={payN !== null ? `Se guardará como ${fmtMoney(payN)}` : 'Déjalo vacío para no declararlo.'}
        />
        <Checkbox checked={continuity} onChange={setContinuity}>
          Quiero recibir nuevas ofertas de faenas anteriores.
        </Checkbox>
        {invalid && <Notice tone="error">Revisa los valores: minutos entre 5 y 240 y pago como número entero.</Notice>}
        {s.error && <ErrorState compact error={s.error} onRetry={s.error.kind === 'conflict' ? reload : undefined} />}
        {s.saved && <Notice tone="ok">Preferencias guardadas.</Notice>}
        <Button type="submit" block busy={s.busy} disabled={invalid}>
          Guardar preferencias
        </Button>
      </form>
    </>
  );
}

const SOURCE_LABEL: Record<string, string> = {
  MANUAL: 'Editado por ti',
  LLM_INTERVIEW: 'Confirmado por ti con ayuda de IA',
  LLM_ENRICHMENT: 'Confirmado por ti a pedido del contratista',
  REVIEW: 'Revisado por una persona autorizada',
};

const ACTION_LABEL: Record<string, string> = {
  PROFILE_UPDATED: 'Perfil actualizado',
  COMPETENCY_UPSERTED: 'Habilidad guardada',
  COMPETENCY_REMOVED: 'Habilidad eliminada',
  COMPETENCY_REVIEWED: 'Respaldo revisado',
  AVAILABILITY_ADDED: 'Horario agregado',
  AVAILABILITY_REMOVED: 'Horario eliminado',
  EVIDENCE_LINKED: 'Respaldo vinculado',
  EVIDENCE_UNLINKED: 'Respaldo quitado',
  INTERVIEW_CONFIRMED: 'Perfil confirmado con ayuda de IA',
  ENRICHMENT_CONFIRMED: 'Datos confirmados a pedido del contratista',
};

function humanize(code: string): string {
  const s = code.replace(/_/g, ' ').toLowerCase();
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/** W18 · Historial de cambios del pasaporte (solo revisiones propias del servidor). */
export function PassportRevisions() {
  useTitle('Cambios del pasaporte');
  const data = useRemote((api) => api.getPassportRevisions(), []);
  const [open, setOpen] = useState<string | null>(null);
  return (
    <>
      <PageHeader back={<PassportBack to="/pasaporte/historial" />} title="Cambios del pasaporte" />
      <Loadable state={data}>
        {(d) =>
          d.revisions.length === 0 ? (
            <EmptyState title="Sin cambios registrados" />
          ) : (
            <ol className="space-y-3">
              {d.revisions.map((r) => (
                <Card as="li" key={r.id}>
                  <p className="font-bold">{ACTION_LABEL[r.action] ?? humanize(r.action)}</p>
                  <p className="text-sm text-suave">
                    {SOURCE_LABEL[r.source] ?? humanize(r.source)} · {fmtDateTime(r.created_at)}
                  </p>
                  {Object.keys(r.changes).length > 0 && (
                    <>
                      <Button variant="link" aria-expanded={open === r.id} onClick={() => setOpen(open === r.id ? null : r.id)}>
                        {open === r.id ? 'Ocultar detalle' : 'Origen del cambio'}
                      </Button>
                      {open === r.id && (
                        <ul className="mt-1 text-sm text-suave">
                          {Object.keys(r.changes).map((k) => (
                            <li key={k}>· {humanize(k)}</li>
                          ))}
                          {r.reason && <li>· Motivo: {r.reason}</li>}
                        </ul>
                      )}
                    </>
                  )}
                </Card>
              ))}
            </ol>
          )
        }
      </Loadable>
      <p className="mt-4 text-xs text-suave">Este historial muestra cambios registrados, no conversaciones privadas.</p>
    </>
  );
}
