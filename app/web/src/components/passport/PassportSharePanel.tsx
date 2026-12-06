import { useState } from 'react';
import { Link2, Trash2 } from 'lucide-react';
import type { LaborPassport } from '../../contracts/types';
import { fmtDate, type Lang } from './labels';

interface Props {
  passport: LaborPassport;
  lang: Lang;
  busy: boolean;
  onCreate: (sections: string[]) => Promise<void>;
  onRevoke: (id: string) => Promise<void>;
}

const SECTIONS: Array<{ key: string; es: string; ht: string }> = [
  { key: 'basic_info', es: 'Datos básicos', ht: 'Done debaz' },
  { key: 'competencies', es: 'Competencias', ht: 'Konpetans' },
  { key: 'labor_history', es: 'Historial de jornadas', ht: 'Istwa jounen' },
  { key: 'trust', es: 'Evidencias', ht: 'Prèv' },
];

export function PassportSharePanel({ passport, lang, busy, onCreate, onRevoke }: Props) {
  const [selected, setSelected] = useState<string[]>(['basic_info', 'competencies']);
  const [copied, setCopied] = useState<string | null>(null);
  const toggle = (k: string) => setSelected((s) => (s.includes(k) ? s.filter((x) => x !== k) : [...s, k]));
  const shares = (passport.shares ?? []).filter((s) => !s.revoked_at);

  return (
    <section className="space-y-4">
      <div className="space-y-3 rounded-xl border border-slate-300 bg-white p-4">
        <p className="text-sm text-slate-700">
          {lang === 'ht'
            ? 'Chwazi sa ou vle pataje. Se yon rejis operasyonèl, pa yon sètifika ofisyèl.'
            : 'Elige qué quieres compartir. Es un registro operacional, no un certificado oficial.'}
        </p>
        {SECTIONS.map((s) => (
          <label key={s.key} className="flex items-center gap-3 text-base font-semibold text-slate-900">
            <input type="checkbox" className="h-5 w-5" checked={selected.includes(s.key)} onChange={() => toggle(s.key)} />
            {s[lang]}
          </label>
        ))}
        <button
          type="button"
          disabled={busy || selected.length === 0}
          onClick={() => void onCreate(selected)}
          className="flex w-full items-center justify-center gap-2 rounded-md bg-slate-900 px-4 py-3 text-base font-bold text-white disabled:opacity-50"
        >
          <Link2 className="h-4 w-4" aria-hidden="true" />
          {lang === 'ht' ? 'Kreye lyen' : 'Crear enlace (72 horas)'}
        </button>
      </div>
      {shares.map((s) => (
        <div key={s.id} className="flex items-center justify-between gap-2 rounded-xl border border-slate-300 bg-white p-3 text-sm">
          <div className="min-w-0">
            <p className="truncate font-mono text-xs">
              {lang === 'ht' ? 'Kòd' : 'Código'}: {s.token}
            </p>
            <p className="text-slate-600">
              {lang === 'ht' ? 'Ekspire' : 'Vence'}: {fmtDate(s.expires_at, lang)}
            </p>
          </div>
          <button
            type="button"
            aria-label={lang === 'ht' ? 'Revoke' : 'Revocar'}
            disabled={busy}
            onClick={() => void onRevoke(s.id)}
            className="rounded-md border border-slate-300 p-2 hover:bg-slate-100"
          >
            <Trash2 className="h-4 w-4" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={() => {
              void navigator.clipboard?.writeText(s.token).then(() => setCopied(s.id));
            }}
            className="rounded-md border border-slate-300 px-2 py-1 text-xs font-bold hover:bg-slate-100"
          >
            {copied === s.id ? (lang === 'ht' ? 'Kopye' : 'Copiado') : lang === 'ht' ? 'Kopye lyen' : 'Copiar enlace'}
          </button>
        </div>
      ))}
    </section>
  );
}
