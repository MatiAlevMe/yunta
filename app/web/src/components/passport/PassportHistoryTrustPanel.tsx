import { ShieldCheck } from 'lucide-react';
import type { LaborPassport } from '../../contracts/types';
import { fmtDate, type Lang } from './labels';

interface Props {
  passport: LaborPassport;
  lang: Lang;
}

const PROOF_LABEL: Record<string, { es: string; ht: string }> = {
  VERIFIED_BILATERAL: { es: 'Confirmada por ambas partes', ht: 'Toude konfime' },
  AWAITING_ACK: { es: 'Falta confirmación', ht: 'Ap tann konfimasyon' },
  ARRIVED: { es: 'Llegada registrada', ht: 'Rive anrejistre' },
  DISPUTED: { es: 'En revisión por diferencia', ht: 'An revizyon' },
  PENDING_CHECKIN: { es: 'Sin llegada registrada', ht: 'Pa gen rive' },
  NO_INICIADA: { es: 'Sin registro', ht: 'Pa gen done' },
};

export function PassportHistoryTrustPanel({ passport, lang }: Props) {
  const ind = passport.labor_history.indicators;
  const agg = passport.trust.evaluation_aggregates;

  return (
    <section className="space-y-4">
      <div className="grid grid-cols-2 gap-3">
        <div className="rounded-xl border border-slate-300 bg-white p-4">
          <p className="text-3xl font-black text-emerald-800">{ind.bilaterally_verified_shifts}</p>
          <p className="text-sm text-slate-700">
            {lang === 'ht' ? 'Jounen toude konfime' : 'Jornadas confirmadas por ambas partes'}
          </p>
        </div>
        <div className="rounded-xl border border-slate-300 bg-white p-4">
          <p className="text-3xl font-black text-slate-900">{ind.faenas_participated}</p>
          <p className="text-sm text-slate-700">{lang === 'ht' ? 'Travay ou patisipe' : 'Faenas con participación'}</p>
        </div>
        <div className="rounded-xl border border-slate-300 bg-white p-4">
          <p className="text-3xl font-black text-slate-900">{ind.pending_confirmation_shifts}</p>
          <p className="text-sm text-slate-700">{lang === 'ht' ? 'Ap tann konfimasyon' : 'Pendientes de confirmar'}</p>
        </div>
        <div className="rounded-xl border border-slate-300 bg-white p-4">
          <p className="text-3xl font-black text-slate-900">{ind.positive_reinvite_count}</p>
          <p className="text-sm text-slate-700">{lang === 'ht' ? 'Envitasyon pozitif ankò' : 'Quieren volver a convocarte'}</p>
        </div>
      </div>

      <div className="rounded-xl border border-slate-300 bg-white p-4">
        <h3 className="text-base font-extrabold text-slate-950">
          {lang === 'ht' ? 'Travay ou te fè' : 'Faenas anteriores'}
        </h3>
        {passport.labor_history.items.length === 0 ? (
          <p className="mt-2 text-sm text-slate-700">
            {lang === 'ht' ? 'Poko gen travay anrejistre.' : 'Todavía no hay faenas registradas.'}
          </p>
        ) : (
          <ul className="mt-2 divide-y divide-slate-200 text-sm">
            {passport.labor_history.items.map((it) => (
              <li key={it.assignment_id} className="py-2">
                <p className="font-bold text-slate-950">{it.faena_title}</p>
                <p className="text-slate-700">
                  {fmtDate(it.start_at, lang)} · {it.activities.join(', ') || '—'}
                </p>
                <p className="text-slate-600">{(PROOF_LABEL[it.proof_status] ?? PROOF_LABEL.NO_INICIADA)[lang]}</p>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="rounded-xl border border-slate-300 bg-white p-4">
        <h3 className="flex items-center gap-2 text-base font-extrabold text-slate-950">
          <ShieldCheck className="h-4 w-4" aria-hidden="true" />
          {lang === 'ht' ? 'Konfyans ak prèv' : 'Mi confianza'}
        </h3>
        <ul className="mt-2 space-y-2 text-sm">
          {passport.trust.evidence.length === 0 && (
            <li className="text-slate-700">
              {lang === 'ht' ? 'Poko gen prèv anrejistre.' : 'Todavía no hay evidencias registradas.'}
            </li>
          )}
          {passport.trust.evidence.map((e) => (
            <li key={e.id} className="rounded-md bg-slate-50 p-2">
              {e.summary}
              <span className="ml-1 text-xs text-slate-600">
                ({e.status === 'EVIDENCIA_REVISADA' ? (lang === 'ht' ? 'revize' : 'revisada') : lang === 'ht' ? 'ap tann' : 'pendiente'})
              </span>
            </li>
          ))}
        </ul>
        {agg.insufficient_sample && (
          <p className="mt-3 text-sm text-slate-700">
            {lang === 'ht'
              ? 'Echantiyon pa ase pou montre evalyasyon yo.'
              : 'Muestra insuficiente para mostrar evaluaciones agregadas.'}
          </p>
        )}
        <p className="mt-3 text-xs text-slate-600">{passport.disclaimer}</p>
      </div>
    </section>
  );
}
