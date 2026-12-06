import { useState } from 'react';
import { ExternalLink, Link2, Trash2 } from 'lucide-react';
import type { LaborPassport } from '../../contracts/types';
import { QrCodeSvg } from '../QrCodeSvg';
import { fmtDate, type Lang } from './labels';

interface Props {
  passport: LaborPassport;
  lang: Lang;
  busy: boolean;
  onCreate: (sections: string[], ttlHours: number) => Promise<void>;
  onRevoke: (id: string) => Promise<void>;
}

const SECTIONS: Array<{ key: string; es: string; ht: string }> = [
  { key: 'basic_info', es: 'Datos básicos', ht: 'Done debaz' },
  { key: 'competencies', es: 'Competencias', ht: 'Konpetans' },
  { key: 'experience', es: 'Experiencia', ht: 'Eksperyans' },
  { key: 'availability', es: 'Disponibilidad (sin compromisos ajenos)', ht: 'Disponibilite' },
  { key: 'preferences', es: 'Preferencias', ht: 'Preferans' },
  { key: 'labor_history', es: 'Historial de jornadas', ht: 'Istwa jounen' },
  { key: 'attendance', es: 'Asistencia', ht: 'Prezans' },
  { key: 'trust', es: 'Evidencias y confianza', ht: 'Prèv ak konfyans' },
];

export function PassportSharePanel({ passport, lang, busy, onCreate, onRevoke }: Props) {
  const [selected, setSelected] = useState<string[]>(['basic_info', 'competencies', 'labor_history', 'trust']);
  const [ttlHours, setTtlHours] = useState<number>(72);
  const [copied, setCopied] = useState<string | null>(null);
  const toggle = (k: string) => setSelected((s) => (s.includes(k) ? s.filter((x) => x !== k) : [...s, k]));
  const shares = (passport.shares ?? []).filter((s) => !s.revoked_at);

  const shareUrl = (token: string) => {
    const origin = typeof window !== 'undefined' ? window.location.origin : '';
    return `${origin}/passport/s/${encodeURIComponent(token)}`;
  };

  return (
    <section className="space-y-4">
      <div className="space-y-3 rounded-xl border border-slate-300 bg-white p-4">
        <p className="text-sm text-slate-700">
          {lang === 'ht'
            ? 'Chwazi sa ou vle pataje. Se yon rejis operasyonèl, pa yon sètifika ofisyèl.'
            : 'Elige qué quieres compartir. Es un registro operacional de solo lectura, no un certificado oficial.'}
        </p>
        <div className="grid gap-2 sm:grid-cols-2">
          {SECTIONS.map((s) => (
            <label key={s.key} className="flex items-center gap-2.5 text-sm font-semibold text-slate-900">
              <input type="checkbox" className="h-4 w-4" checked={selected.includes(s.key)} onChange={() => toggle(s.key)} />
              {s[lang]}
            </label>
          ))}
        </div>
        <label className="block text-sm font-bold text-slate-900">
          {lang === 'ht' ? 'Dire lyen an (èdtan, 1–720)' : 'Vigencia del enlace (horas, 1–720)'}
          <input
            type="number"
            min={1}
            max={720}
            value={ttlHours}
            onChange={(e) => setTtlHours(Math.min(720, Math.max(1, Number(e.target.value) || 72)))}
            className="mt-1 w-32 rounded-md border border-slate-400 px-3 py-2 text-sm"
          />
        </label>
        <button
          type="button"
          disabled={busy || selected.length === 0}
          onClick={() => void onCreate(selected, ttlHours)}
          className="flex w-full items-center justify-center gap-2 rounded-md bg-slate-900 px-4 py-3 text-base font-bold text-white disabled:opacity-50"
        >
          <Link2 className="h-4 w-4" aria-hidden="true" />
          {lang === 'ht' ? `Kreye lyen (${ttlHours} èdtan)` : `Crear enlace compartido (${ttlHours} horas)`}
        </button>
      </div>

      {shares.map((s) => {
        const url = shareUrl(s.token);
        return (
          <div key={s.id} className="space-y-3 rounded-xl border border-slate-300 bg-white p-4 text-sm">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0 flex-1 space-y-1">
                <p className="break-all font-mono text-xs font-bold text-slate-900">{url}</p>
                <p className="text-xs text-slate-600">
                  {lang === 'ht' ? 'Ekspire' : 'Vence'}: {fmtDate(s.expires_at, lang)} ·{' '}
                  {(s.scope?.sections ?? []).join(', ')}
                </p>
                <div className="flex flex-wrap gap-2 pt-1">
                  <a
                    href={`/passport/s/${encodeURIComponent(s.token)}`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded-md bg-blue-700 px-3 py-1.5 text-xs font-bold text-white hover:bg-blue-800"
                  >
                    <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                    {lang === 'ht' ? 'Louvri lyen an' : 'Abrir enlace'}
                  </a>
                  <button
                    type="button"
                    onClick={() => {
                      void navigator.clipboard?.writeText(url).then(() => setCopied(s.id));
                    }}
                    className="rounded-md border border-slate-300 px-3 py-1.5 text-xs font-bold hover:bg-slate-100"
                  >
                    {copied === s.id
                      ? lang === 'ht'
                        ? 'Kopye'
                        : 'Copiado'
                      : lang === 'ht'
                        ? 'Kopye lyen'
                        : 'Copiar enlace'}
                  </button>
                  <button
                    type="button"
                    aria-label={lang === 'ht' ? 'Revoke' : 'Revocar enlace'}
                    disabled={busy}
                    onClick={() => void onRevoke(s.id)}
                    className="inline-flex items-center gap-1 rounded-md border border-rose-300 bg-rose-50 px-3 py-1.5 text-xs font-bold text-rose-900 hover:bg-rose-100"
                  >
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    {lang === 'ht' ? 'Revoke' : 'Revocar'}
                  </button>
                </div>
              </div>
              <QrCodeSvg value={url} size={96} label="QR del enlace compartido del pasaporte" />
            </div>
          </div>
        );
      })}
    </section>
  );
}
