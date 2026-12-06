import { useState, type FormEvent } from 'react';
import { AlertTriangle, Trash2 } from 'lucide-react';
import type { LaborPassport, PassportAvailabilityInput } from '../../contracts/types';
import { fmtDate, WEEKDAYS, type Lang } from './labels';

interface Props {
  passport: LaborPassport;
  lang: Lang;
  busy: boolean;
  onAdd: (payload: PassportAvailabilityInput) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
}

function toUtcIso(local: string): string {
  return new Date(local).toISOString();
}

export function PassportAvailabilityPanel({ passport, lang, busy, onAdd, onDelete }: Props) {
  const [mode, setMode] = useState<'WEEKLY' | 'EXACT' | 'EXCEPTION_UNAVAILABLE'>('WEEKLY');
  const [weekday, setWeekday] = useState(0);
  const [startTime, setStartTime] = useState('08:00');
  const [endTime, setEndTime] = useState('17:00');
  const [startAt, setStartAt] = useState('');
  const [endAt, setEndAt] = useState('');
  const [reason, setReason] = useState('');
  const av = passport.availability;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (mode === 'WEEKLY') {
      void onAdd({ rule_kind: 'WEEKLY', weekday, start_time: startTime, end_time: endTime });
    } else if (startAt && endAt) {
      void onAdd({
        rule_kind: mode,
        start_at: toUtcIso(startAt),
        end_at: toUtcIso(endAt),
        reason: reason.trim(),
      });
    }
  };

  return (
    <section className="space-y-4">
      {av.conflicts.length > 0 && (
        <div role="alert" className="rounded-xl border border-amber-400 bg-amber-50 p-4 text-sm text-amber-950">
          <p className="flex items-center gap-2 font-extrabold">
            <AlertTriangle className="h-4 w-4" aria-hidden="true" />
            {lang === 'ht' ? 'Gen konfli nan orè ou' : 'Hay conflictos en tu horario'}
          </p>
          <ul className="mt-1 list-disc pl-5">
            {av.conflicts.map((c, i) => (
              <li key={i}>{c.detail}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="rounded-xl border border-slate-300 bg-white p-4">
        <h3 className="text-base font-extrabold text-slate-950">
          {lang === 'ht' ? 'Sa Yunta konnen sou disponibilite ou' : 'Lo que Yunta sabe de tu disponibilidad'}
        </h3>
        {av.rules.length === 0 && av.exact_windows.length === 0 ? (
          <p className="mt-2 text-sm text-slate-700">
            {lang === 'ht'
              ? 'Poko gen anyen. Yunta pa sipoze ou disponib.'
              : 'Todavía no hay nada. Yunta no asume que estás disponible.'}
          </p>
        ) : (
          <ul className="mt-2 space-y-2 text-sm">
            {av.rules.map((r) => (
              <li key={r.id} className="flex items-center justify-between gap-2 rounded-md bg-slate-50 p-2">
                <span>
                  {r.rule_kind === 'WEEKLY' && r.weekday !== null
                    ? `${WEEKDAYS[lang][r.weekday]} ${r.start_time}–${r.end_time}`
                    : `${r.rule_kind === 'EXCEPTION_UNAVAILABLE' ? (lang === 'ht' ? 'Pa disponib' : 'No disponible') : lang === 'ht' ? 'Disponib' : 'Disponible'}: ${fmtDate(r.start_at, lang)} → ${fmtDate(r.end_at, lang)}`}
                  {r.reason ? ` · ${r.reason}` : ''}
                </span>
                <button
                  type="button"
                  aria-label={lang === 'ht' ? 'Retire' : 'Quitar'}
                  disabled={busy}
                  onClick={() => void onDelete(r.id)}
                  className="rounded-md border border-slate-300 p-2 hover:bg-slate-100"
                >
                  <Trash2 className="h-4 w-4" aria-hidden="true" />
                </button>
              </li>
            ))}
          </ul>
        )}
        {av.commitments.length > 0 && (
          <div className="mt-3 border-t border-slate-200 pt-3 text-sm">
            <p className="font-bold">{lang === 'ht' ? 'Travay ou deja konfime' : 'Faenas ya confirmadas'}</p>
            <ul className="mt-1 space-y-1">
              {av.commitments.map((c) => (
                <li key={c.assignment_id}>
                  {c.title} · {fmtDate(c.start_at, lang)}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <form onSubmit={submit} className="space-y-3 rounded-xl border border-slate-300 bg-white p-4">
        <h3 className="text-base font-extrabold text-slate-950">
          {lang === 'ht' ? 'Ajoute disponibilite' : 'Agregar disponibilidad'}
        </h3>
        <select
          value={mode}
          onChange={(e) => setMode(e.target.value as typeof mode)}
          className="w-full rounded-md border border-slate-400 px-3 py-3 text-base"
        >
          <option value="WEEKLY">{lang === 'ht' ? 'Chak semèn' : 'Todas las semanas'}</option>
          <option value="EXACT">{lang === 'ht' ? 'Yon dat egzak' : 'Un horario exacto'}</option>
          <option value="EXCEPTION_UNAVAILABLE">{lang === 'ht' ? 'Mwen pa kapab' : 'No puedo en este horario'}</option>
        </select>
        {mode === 'WEEKLY' ? (
          <>
            <select
              value={weekday}
              onChange={(e) => setWeekday(Number(e.target.value))}
              className="w-full rounded-md border border-slate-400 px-3 py-3 text-base"
            >
              {WEEKDAYS[lang].map((d, i) => (
                <option key={d} value={i}>
                  {d}
                </option>
              ))}
            </select>
            <div className="flex gap-3">
              <input type="time" value={startTime} onChange={(e) => setStartTime(e.target.value)} className="w-full rounded-md border border-slate-400 px-3 py-3" />
              <input type="time" value={endTime} onChange={(e) => setEndTime(e.target.value)} className="w-full rounded-md border border-slate-400 px-3 py-3" />
            </div>
          </>
        ) : (
          <>
            <input type="datetime-local" value={startAt} onChange={(e) => setStartAt(e.target.value)} className="w-full rounded-md border border-slate-400 px-3 py-3" />
            <input type="datetime-local" value={endAt} onChange={(e) => setEndAt(e.target.value)} className="w-full rounded-md border border-slate-400 px-3 py-3" />
            {mode === 'EXCEPTION_UNAVAILABLE' && (
              <input
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder={lang === 'ht' ? 'Rezon (si ou vle)' : 'Motivo (opcional)'}
                className="w-full rounded-md border border-slate-400 px-3 py-3"
              />
            )}
          </>
        )}
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-md bg-slate-900 px-4 py-3 text-base font-bold text-white hover:bg-slate-800 disabled:opacity-50"
        >
          {lang === 'ht' ? 'Anrejistre' : 'Guardar'}
        </button>
      </form>
    </section>
  );
}
