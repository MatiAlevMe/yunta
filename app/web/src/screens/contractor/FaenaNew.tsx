import { useState, type FormEvent } from 'react';
import type { FaenaCreatePayload } from '../../contracts/types';
import { fmtMoney, fmtRange, fmtDay, localInputToIso, skillLabel } from '../../app/format';
import { goBack, navigate, useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { BackButton, Button, Card, Chip, KeyValues, Notice, PageHeader, SelectField, TextField } from '../../ui/primitives';
import { ErrorState } from '../../ui/states';

const UNITS: Array<{ value: FaenaCreatePayload['pay_unit']; label: string }> = [
  { value: 'JORNADA', label: 'Jornada' },
  { value: 'HORA', label: 'Hora' },
  { value: 'TRATO', label: 'Trato' },
];

interface Draft {
  title: string;
  pay: string;
  skill: string;
  location: string;
  start: string;
  end: string;
  unit: FaenaCreatePayload['pay_unit'];
  capacity: string;
}

const EMPTY: Draft = { title: '', pay: '', skill: '', location: '', start: '', end: '', unit: 'JORNADA', capacity: '' };

function validate(d: Draft): Partial<Record<keyof Draft, string>> {
  const e: Partial<Record<keyof Draft, string>> = {};
  if (!d.title.trim()) e.title = 'Escribe un nombre reconocible.';
  if (!d.location.trim()) e.location = 'Indica el sector o punto general.';
  if (!d.skill) e.skill = 'Elige la actividad requerida.';
  const pay = Number(d.pay);
  if (!d.pay || !Number.isInteger(pay) || pay < 0) e.pay = 'Ingresa un monto entero en pesos.';
  const cap = Number(d.capacity);
  if (!d.capacity || !Number.isInteger(cap) || cap < 1) e.capacity = 'Al menos 1 cupo.';
  if (!d.start) e.start = 'Indica fecha y hora de inicio.';
  if (!d.end) e.end = 'Indica fecha y hora de término.';
  if (d.start && d.end && d.end <= d.start) e.end = 'El término debe ser posterior al inicio.';
  return e;
}

/** C03 · Crear faena (paso 1) y C03b · Revisar y publicar (paso 2). */
export function FaenaNew() {
  useTitle('Nueva faena');
  const catalog = useRemote((api) => api.getSkillsCatalog(), []);
  const [draft, setDraft] = useState<Draft>(EMPTY);
  const [errors, setErrors] = useState<Partial<Record<keyof Draft, string>>>({});
  const [step, setStep] = useState<1 | 2>(1);
  const [created, setCreated] = useState<{ id: string; version: number } | null>(null);
  const action = useAction();

  const set = (k: keyof Draft) => (e: { target: { value: string } }) => setDraft((d) => ({ ...d, [k]: e.target.value }));

  function toReview(e: FormEvent) {
    e.preventDefault();
    const v = validate(draft);
    setErrors(v);
    if (Object.keys(v).length === 0) setStep(2);
  }

  async function publish() {
    // Si la publicación falla se conserva el borrador creado y solo se reintenta publicar.
    let target = created;
    if (!target) {
      const payload: FaenaCreatePayload = {
        title: draft.title.trim(),
        location_label: draft.location.trim(),
        start_at: localInputToIso(draft.start),
        end_at: localInputToIso(draft.end),
        timezone: 'America/Santiago',
        capacity: Number(draft.capacity),
        currency: 'CLP',
        declared_pay_minor: Number(draft.pay),
        pay_unit: draft.unit,
        required_skills: [draft.skill.toUpperCase()],
      };
      const res = await action.run((api) => api.createFaenaDraft(payload));
      if (!res) return;
      target = res;
      setCreated(res);
    }
    const ok = await action.run((api) => api.publishFaena(target!.id, target!.version));
    if (ok !== undefined) navigate(`/faenas/${encodeURIComponent(target.id)}`, { replace: true });
  }

  const skills = catalog.data?.catalog ?? [];

  if (step === 2) {
    const startIso = localInputToIso(draft.start);
    const endIso = localInputToIso(draft.end);
    return (
      <>
        <PageHeader title="Revisar nueva faena" subtitle="Paso 2 de 2 · Confirma lo que se publicará" />
        <Card className="max-w-2xl">
          <div className="mb-2 flex items-center justify-between gap-3">
            <h2 className="text-lg font-bold">{draft.title}</h2>
            <Chip tone="neutral">{created ? 'Borrador guardado' : 'Borrador'}</Chip>
          </div>
          <KeyValues
            items={[
              ['Sector', draft.location],
              ['Fecha y horario', `${fmtDay(startIso)} · ${fmtRange(startIso, endIso)}`],
              ['Cupos', `${draft.capacity} ${Number(draft.capacity) === 1 ? 'persona' : 'personas'}`],
              ['Remuneración', `${fmtMoney(Number(draft.pay))} / ${UNITS.find((u) => u.value === draft.unit)?.label.toLowerCase()}`],
              ['Actividad', skillLabel(draft.skill, skills)],
            ]}
          />
        </Card>
        <div className="mt-4 max-w-2xl space-y-3">
          <Notice tone="neutral" title="Publicar no confirma trabajadores">
            Después podrás enviar convocatorias.
          </Notice>
          {action.error && <ErrorState compact error={action.error} />}
          {created && action.error && <p className="text-sm text-suave">El borrador quedó guardado; puedes reintentar la publicación.</p>}
          <div className="flex flex-wrap justify-between gap-2">
            <BackButton label="Editar condiciones" onClick={() => setStep(1)} />
            <Button size="lg" busy={action.busy} onClick={() => void publish()}>
              Publicar faena
            </Button>
          </div>
        </div>
      </>
    );
  }

  return (
    <>
      <PageHeader title="Nueva faena" subtitle="Paso 1 de 2 · Condiciones de trabajo" />
      <form onSubmit={toReview} noValidate className="max-w-3xl">
        <div className="grid gap-4 sm:grid-cols-3">
          <TextField label="Nombre de la faena" placeholder="Fundo C · Poda de cerezos" value={draft.title} onChange={set('title')} error={errors.title} disabled={!!created} />
          <TextField label="Pago (CLP)" inputMode="numeric" placeholder="25000" value={draft.pay} onChange={set('pay')} error={errors.pay} disabled={!!created} />
          <SelectField label="Actividad requerida" value={draft.skill} onChange={set('skill')} error={errors.skill ?? (catalog.error ? catalog.error.message : null)} disabled={!!created}>
            <option value="">Elegir…</option>
            {skills.map((s) => (
              <option key={s.code} value={s.code}>
                {s.label_es}
              </option>
            ))}
          </SelectField>
          <TextField label="Sector" placeholder="Curicó Sur" value={draft.location} onChange={set('location')} error={errors.location} disabled={!!created} />
          <TextField label="Inicio" type="datetime-local" value={draft.start} onChange={set('start')} error={errors.start} disabled={!!created} />
          <TextField label="Término" type="datetime-local" value={draft.end} onChange={set('end')} error={errors.end} disabled={!!created} />
          <TextField label="Cupos" inputMode="numeric" placeholder="3" value={draft.capacity} onChange={set('capacity')} error={errors.capacity} disabled={!!created} />
          <SelectField label="Unidad" value={draft.unit} onChange={set('unit')} disabled={!!created}>
            {UNITS.map((u) => (
              <option key={u.value} value={u.value}>
                {u.label}
              </option>
            ))}
          </SelectField>
        </div>
        <p className="mt-3 text-sm text-suave">Horario en hora de Chile (America/Santiago).</p>
        <div className="mt-6 flex flex-wrap justify-end gap-2">
          <Button variant="secondary" onClick={() => goBack('/faenas')}>
            Cancelar
          </Button>
          <Button type="submit">Revisar condiciones</Button>
        </div>
      </form>
    </>
  );
}
