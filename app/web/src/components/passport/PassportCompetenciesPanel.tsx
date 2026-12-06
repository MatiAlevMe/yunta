import { useEffect, useState, type FormEvent } from 'react';
import { Pencil, Trash2 } from 'lucide-react';
import type { LaborPassport, PassportCompetency, PassportCompetencyInput } from '../../contracts/types';
import { BACKING_LABEL, type Lang } from './labels';

interface Props {
  passport: LaborPassport;
  lang: Lang;
  busy: boolean;
  catalog: Array<{ code: string; label_es: string; label_ht: string }>;
  onAdd: (payload: PassportCompetencyInput) => Promise<void>;
  onUpdate: (id: string, payload: PassportCompetencyInput) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
}

export function PassportCompetenciesPanel({
  passport,
  lang,
  busy,
  catalog,
  onAdd,
  onUpdate,
  onDelete,
}: Props) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [code, setCode] = useState(catalog[0]?.code ?? '');
  const [crop, setCrop] = useState('');
  const [seasons, setSeasons] = useState('');
  const [tasks, setTasks] = useState('');

  useEffect(() => {
    if (!code && catalog.length > 0) setCode(catalog[0].code);
  }, [catalog, code]);

  const startEdit = (comp: PassportCompetency) => {
    setEditingId(comp.id);
    setCode(comp.activity_code);
    setCrop(comp.crop_code ?? '');
    setSeasons(comp.seasons_declared !== null ? String(comp.seasons_declared) : '');
    setTasks(comp.tasks_description ?? '');
  };

  const resetForm = () => {
    setEditingId(null);
    setCrop('');
    setSeasons('');
    setTasks('');
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!code) return;
    const payload: PassportCompetencyInput = {
      activity_code: code,
      crop_code: crop.trim() || null,
      seasons_declared: seasons ? Number(seasons) : null,
      tasks_description: tasks.trim(),
    };
    const action = editingId ? onUpdate(editingId, payload) : onAdd(payload);
    void action.then(() => resetForm());
  };

  return (
    <section className="space-y-4">
      {passport.competencies.length === 0 ? (
        <p className="rounded-xl border border-dashed border-slate-400 bg-white p-4 text-sm text-slate-700">
          {lang === 'ht' ? 'Poko gen konpetans anrejistre.' : 'Aún no hay competencias guardadas.'}
        </p>
      ) : (
        <ul className="space-y-3">
          {passport.competencies.map((c) => {
            const badge = BACKING_LABEL[c.backing_status];
            return (
              <li key={c.id} className="rounded-xl border border-slate-300 bg-white p-4">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-base font-extrabold text-slate-950">
                      {lang === 'ht' ? c.label_ht : c.label_es}
                      {c.crop_code ? ` · ${c.crop_code}` : ''}
                    </p>
                    <p className="text-sm text-slate-700">
                      {c.seasons_declared !== null
                        ? `${c.seasons_declared} ${lang === 'ht' ? 'sezon' : 'temporadas'}`
                        : lang === 'ht'
                          ? 'Esperyans pa di'
                          : 'Experiencia no informada'}
                      {c.operational_shifts_count > 0
                        ? ` · ${c.operational_shifts_count} ${lang === 'ht' ? 'jounen nan Yunta' : 'jornadas en Yunta'}`
                        : ''}
                    </p>
                    {c.tasks_description && <p className="mt-1 text-sm text-slate-600">{c.tasks_description}</p>}
                  </div>
                  {!c.id.startsWith('LEGACY-') && (
                    <div className="flex gap-1.5">
                      <button
                        type="button"
                        aria-label={lang === 'ht' ? 'Modifye' : 'Editar'}
                        disabled={busy}
                        onClick={() => startEdit(c)}
                        className="rounded-md border border-slate-300 p-2 text-slate-700 hover:bg-slate-100"
                      >
                        <Pencil className="h-4 w-4" aria-hidden="true" />
                      </button>
                      <button
                        type="button"
                        aria-label={lang === 'ht' ? 'Retire' : 'Quitar'}
                        disabled={busy}
                        onClick={() => void onDelete(c.id)}
                        className="rounded-md border border-slate-300 p-2 text-slate-700 hover:bg-slate-100"
                      >
                        <Trash2 className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </div>
                  )}
                </div>
                <span className={`mt-2 inline-block rounded-full border px-2.5 py-1 text-xs font-bold ${badge.tone}`}>
                  {badge[lang]}
                </span>
              </li>
            );
          })}
        </ul>
      )}

      <form onSubmit={submit} className="space-y-3 rounded-xl border border-slate-300 bg-white p-4">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-base font-extrabold text-slate-950">
            {editingId
              ? lang === 'ht'
                ? 'Modifye konpetans'
                : 'Editar competencia'
              : lang === 'ht'
                ? 'Ajoute yon konpetans'
                : 'Agregar una competencia'}
          </h3>
          {editingId && (
            <button type="button" onClick={resetForm} className="text-xs font-bold text-slate-700 underline">
              {lang === 'ht' ? 'Anile' : 'Cancelar edición'}
            </button>
          )}
        </div>
        <select
          value={code}
          onChange={(e) => setCode(e.target.value)}
          className="w-full rounded-md border border-slate-400 px-3 py-3 text-base"
        >
          {catalog.map((c) => (
            <option key={c.code} value={c.code}>
              {lang === 'ht' ? c.label_ht : c.label_es}
            </option>
          ))}
        </select>
        <input
          value={crop}
          onChange={(e) => setCrop(e.target.value)}
          placeholder={lang === 'ht' ? 'Kilti (egzanp: cereza)' : 'Cultivo (ej. cereza, opcional)'}
          className="w-full rounded-md border border-slate-400 px-3 py-3 text-base"
        />
        <input
          type="number"
          min={0}
          value={seasons}
          onChange={(e) => setSeasons(e.target.value)}
          placeholder={lang === 'ht' ? 'Konbyen sezon (si ou konnen)' : 'Cuántas temporadas (si lo sabes)'}
          className="w-full rounded-md border border-slate-400 px-3 py-3 text-base"
        />
        <input
          value={tasks}
          onChange={(e) => setTasks(e.target.value)}
          placeholder={lang === 'ht' ? 'Ki sa ou te fè?' : '¿Qué hacías? (opcional)'}
          className="w-full rounded-md border border-slate-400 px-3 py-3 text-base"
        />
        <button
          type="submit"
          disabled={busy || !code}
          className="w-full rounded-md bg-slate-900 px-4 py-3 text-base font-bold text-white hover:bg-slate-800 disabled:opacity-50"
        >
          {editingId ? (lang === 'ht' ? 'Anrejistre' : 'Guardar cambios') : lang === 'ht' ? 'Ajoute' : 'Agregar'}
        </button>
      </form>
    </section>
  );
}
