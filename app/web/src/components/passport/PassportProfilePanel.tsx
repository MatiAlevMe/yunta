import { useState, type FormEvent } from 'react';
import { MessageCircle } from 'lucide-react';
import type { LaborPassport, PassportProfileUpdate } from '../../contracts/types';
import { AVAILABILITY_LABEL, type Lang } from './labels';

interface Props {
  passport: LaborPassport;
  lang: Lang;
  busy: boolean;
  onSave: (payload: PassportProfileUpdate) => Promise<void>;
}

export function PassportProfilePanel({ passport, lang, busy, onSave }: Props) {
  const info = passport.basic_info;
  const prefs = passport.preferences;
  const [zone, setZone] = useState(info.zone_label);
  const [maxTravel, setMaxTravel] = useState<string>(prefs.max_travel_minutes?.toString() ?? '');
  const [minPay, setMinPay] = useState<string>(prefs.min_pay_minor ? String(prefs.min_pay_minor) : '');
  const [continuity, setContinuity] = useState(prefs.continuity_opt_in);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const payload: PassportProfileUpdate = {
      expected_profile_version: info.profile_version,
      zone_label: zone.trim(),
      continuity_opt_in: continuity,
    };
    if (maxTravel) payload.max_travel_minutes = Number(maxTravel);
    if (minPay) {
      payload.min_pay_minor = Number(minPay);
      payload.min_pay_unit = 'JORNADA';
    }
    void onSave(payload);
  };

  const status = AVAILABILITY_LABEL[info.availability_status] ?? AVAILABILITY_LABEL.UNKNOWN;

  return (
    <section className="space-y-4">
      <div className="flex items-start gap-3 rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-sm text-emerald-950">
        <MessageCircle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
        <p>
          {lang === 'ht'
            ? 'Pou konstwi pwofil ou, voye yon mesaj oswa yon odyo bay Yunta sou WhatsApp. Isit la ou ka revize ak korije sa ki anrejistre.'
            : 'Para armar tu perfil, cuéntale a Yunta por WhatsApp con un mensaje o un audio. Aquí puedes revisar y corregir lo que quedó guardado.'}
        </p>
      </div>

      <div className="rounded-xl border border-slate-300 bg-white p-4">
        <h2 className="text-lg font-extrabold text-slate-950">{info.alias}</h2>
        <p className="text-sm text-slate-700">
          {lang === 'ht' ? 'Disponibilite' : 'Disponibilidad'}: <strong>{status[lang]}</strong>
        </p>
      </div>

      <form onSubmit={submit} className="space-y-4 rounded-xl border border-slate-300 bg-white p-4">
        <label className="block text-sm font-bold text-slate-900">
          {lang === 'ht' ? 'Zòn kote ou rete' : 'Zona donde vives'}
          <input
            value={zone}
            onChange={(e) => setZone(e.target.value)}
            className="mt-1 w-full rounded-md border border-slate-400 px-3 py-3 text-base"
          />
        </label>
        <label className="block text-sm font-bold text-slate-900">
          {lang === 'ht' ? 'Maksimòm minit pou vwayaje (si ou vle)' : 'Máximo de minutos de viaje (opcional)'}
          <input
            type="number"
            min={5}
            max={240}
            value={maxTravel}
            onChange={(e) => setMaxTravel(e.target.value)}
            className="mt-1 w-full rounded-md border border-slate-400 px-3 py-3 text-base"
          />
        </label>
        <label className="block text-sm font-bold text-slate-900">
          {lang === 'ht' ? 'Pi ba lajan pa jounen (CLP, si ou vle)' : 'Pago mínimo por jornada en CLP (opcional)'}
          <input
            type="number"
            min={0}
            value={minPay}
            onChange={(e) => setMinPay(e.target.value)}
            className="mt-1 w-full rounded-md border border-slate-400 px-3 py-3 text-base"
          />
        </label>
        <label className="flex items-center gap-3 text-sm font-semibold text-slate-900">
          <input type="checkbox" checked={continuity} onChange={(e) => setContinuity(e.target.checked)} className="h-5 w-5" />
          {lang === 'ht' ? 'M dakò pou m kontinye nan lòt travay' : 'Acepto continuar en otras faenas seguidas'}
        </label>
        <p className="text-xs text-slate-600">
          {lang === 'ht'
            ? 'Sa yo se preferans. Ou ka chanje yo oswa retire yo nenpòt lè.'
            : 'Estas son preferencias, no obligaciones. Puedes cambiarlas o quitarlas cuando quieras.'}
        </p>
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-md bg-slate-900 px-4 py-3 text-base font-bold text-white hover:bg-slate-800 disabled:opacity-50"
        >
          {busy ? '…' : lang === 'ht' ? 'Anrejistre chanjman' : 'Guardar cambios'}
        </button>
      </form>
    </section>
  );
}
