import { useState } from 'react';
import type { LaborPassport, PassportAvailabilityInput, PassportAvailabilityRule } from '../../contracts/types';
import { fmtDay, fmtRange, localInputToIso } from '../../app/format';
import { navigate, useTitle } from '../../app/router';
import { useAction } from '../../app/session';
import { Button, Card, Checkbox, Chip, ChoiceGroup, PageHeader, SectionTitle, SelectField, TextField } from '../../ui/primitives';
import { ErrorState } from '../../ui/states';
import { AVAILABILITY, CommitmentList } from '../shared/passportParts';
import { PassportBack, WithPassport } from './Passport';

const WEEKDAY = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'];

function ruleText(r: PassportAvailabilityRule): string {
  if (r.weekday !== null && r.start_time && r.end_time) return `${WEEKDAY[r.weekday]} · ${r.start_time}–${r.end_time}`;
  if (r.start_at && r.end_at) return `${fmtDay(r.start_at)} · ${fmtRange(r.start_at, r.end_at)}`;
  return r.reason || 'Sin detalle';
}

/** W11 · Disponibilidad y compromisos: horarios declarados separados de trabajos confirmados. */
export function PassportSchedule() {
  useTitle('Mis horarios');
  return <WithPassport>{(p, set) => <ScheduleView p={p} set={set} />}</WithPassport>;
}

function ScheduleView({ p, set }: { p: LaborPassport; set: (p: LaborPassport) => void }) {
  const del = useAction();
  const av = AVAILABILITY[p.availability.status] ?? AVAILABILITY.UNKNOWN;
  const groups: Array<[string, PassportAvailabilityRule[]]> = [
    ['Horario semanal', p.availability.rules.filter((r) => r.rule_kind === 'WEEKLY')],
    ['Fechas exactas', p.availability.rules.filter((r) => r.rule_kind === 'EXACT')],
    ['Excepciones', p.availability.rules.filter((r) => r.rule_kind === 'EXCEPTION_UNAVAILABLE')],
    ['Preferencias', p.availability.rules.filter((r) => r.rule_kind === 'PREFERENCE')],
  ];
  return (
    <>
      <PageHeader back={<PassportBack />} title="Mis horarios" />
      <Chip tone={av.tone}>{av.label}</Chip>
      {del.error && <div className="mt-3"><ErrorState compact error={del.error} /></div>}
      {groups.map(([title, rules]) =>
        rules.length === 0 ? null : (
          <section key={title}>
            <SectionTitle>{title}</SectionTitle>
            <ul className="space-y-2">
              {rules.map((r) => (
                <Card as="li" key={r.id} tone={r.rule_kind === 'EXCEPTION_UNAVAILABLE' ? 'panel' : 'white'} className="flex items-center justify-between gap-2">
                  <span>
                    <span className="block font-bold">{ruleText(r)}</span>
                    <span className="block text-sm text-suave">
                      {r.rule_kind === 'EXCEPTION_UNAVAILABLE' ? 'No disponible' : r.is_hard_constraint ? 'Condición obligatoria' : 'Preferencia'}
                      {r.reason && r.weekday !== null ? ` · ${r.reason}` : ''}
                    </span>
                  </span>
                  <Button
                    variant="link"
                    disabled={del.busy}
                    aria-label={`Eliminar horario ${ruleText(r)}`}
                    onClick={async () => {
                      const res = await del.run((api) => api.deletePassportAvailability(r.id));
                      if (res) set(res);
                    }}
                  >
                    Eliminar
                  </Button>
                </Card>
              ))}
            </ul>
          </section>
        ),
      )}
      {p.availability.rules.length === 0 && <p className="mt-4 text-sm text-suave">Aún no declaras horarios. Sin horarios, tu disponibilidad se muestra como desconocida.</p>}
      <SectionTitle>Compromisos</SectionTitle>
      <Card>
        <CommitmentList items={p.availability.commitments} />
      </Card>
      {p.availability.conflicts.length > 0 && (
        <Card tone="ambar" className="mt-3">
          <p className="font-bold">Conflictos detectados</p>
          <ul className="text-sm">
            {p.availability.conflicts.map((c, i) => (
              <li key={i}>· {c.detail}</li>
            ))}
          </ul>
        </Card>
      )}
      <Button block className="mt-5" onClick={() => navigate('/pasaporte/horarios/nuevo')}>
        + Agregar horario
      </Button>
    </>
  );
}

type Kind = PassportAvailabilityInput['rule_kind'];

/** W12 · Declarar horario: un tipo de regla por vez. */
export function PassportScheduleNew() {
  useTitle('Agregar horario');
  return <WithPassport>{(p, set) => <ScheduleForm p={p} set={set} />}</WithPassport>;
}

function ScheduleForm({ p, set }: { p: LaborPassport; set: (p: LaborPassport) => void }) {
  const [kind, setKind] = useState<Kind>('WEEKLY');
  const [weekday, setWeekday] = useState('0');
  const [from, setFrom] = useState('07:00');
  const [to, setTo] = useState('15:00');
  const [date, setDate] = useState('');
  const [hard, setHard] = useState(true);
  const [reason, setReason] = useState('');
  const act = useAction();
  const timed = kind === 'WEEKLY' || kind === 'PREFERENCE';
  const valid = timed ? from < to : Boolean(date) && from < to;

  async function save() {
    const payload: PassportAvailabilityInput & { expected_profile_version: number } = timed
      ? { rule_kind: kind, weekday: Number(weekday), start_time: from, end_time: to, is_hard_constraint: kind === 'WEEKLY' ? hard : false, reason: reason.trim(), expected_profile_version: p.basic_info.profile_version }
      : { rule_kind: kind, start_at: localInputToIso(`${date}T${from}`), end_at: localInputToIso(`${date}T${to}`), is_hard_constraint: true, reason: reason.trim(), expected_profile_version: p.basic_info.profile_version };
    const r = await act.run((api) => api.addPassportAvailability(payload));
    if (r) {
      set(r);
      navigate('/pasaporte/horarios', { replace: true });
    }
  }

  return (
    <>
      <PageHeader back={<PassportBack to="/pasaporte/horarios" />} title="Agregar horario" />
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          void save();
        }}
      >
        <ChoiceGroup
          legend="Tipo"
          value={kind}
          onChange={setKind}
          options={[
            { value: 'WEEKLY', label: 'Todas las semanas' },
            { value: 'EXACT', label: 'Una fecha exacta' },
            { value: 'EXCEPTION_UNAVAILABLE', label: 'No disponible ese día' },
            { value: 'PREFERENCE', label: 'Preferencia (no obligatoria)' },
          ]}
        />
        {timed ? (
          <SelectField label="Día" value={weekday} onChange={(e) => setWeekday(e.target.value)}>
            {WEEKDAY.map((d, i) => (
              <option key={d} value={i}>
                {d}
              </option>
            ))}
          </SelectField>
        ) : (
          <TextField label="Fecha" type="date" value={date} onChange={(e) => setDate(e.target.value)} required />
        )}
        <div className="grid grid-cols-2 gap-3">
          <TextField label="Desde" type="time" value={from} onChange={(e) => setFrom(e.target.value)} required />
          <TextField label="Hasta" type="time" value={to} onChange={(e) => setTo(e.target.value)} required error={from >= to ? 'Debe ser posterior a «Desde».' : null} />
        </div>
        {kind === 'WEEKLY' && (
          <Checkbox checked={hard} onChange={setHard}>
            Este horario es una condición obligatoria.
          </Checkbox>
        )}
        <TextField label="Nota" optional value={reason} onChange={(e) => setReason(e.target.value)} maxLength={200} />
        <p className="text-xs text-suave">Horas en hora de Chile (America/Santiago).</p>
        {act.error && <ErrorState compact error={act.error} />}
        <Button type="submit" block busy={act.busy} disabled={!valid}>
          Guardar horario
        </Button>
      </form>
    </>
  );
}
