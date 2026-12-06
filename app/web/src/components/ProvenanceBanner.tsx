import { AlertTriangle, Wifi, WifiOff } from 'lucide-react';
import { COUNTRY_PACKS } from '../contracts/formatters';
import type { CountryPackId } from '../contracts/types';

interface ProvenanceBannerProps {
  apiMode: 'mock' | 'http';
  countryPackId: CountryPackId;
  onChangeCountryPack: (id: CountryPackId) => void;
  isOffline: boolean;
  simulatedAirplaneMode: boolean;
  onToggleAirplaneMode: () => void;
}

export function ProvenanceBanner({
  apiMode,
  countryPackId,
  onChangeCountryPack,
  isOffline,
  simulatedAirplaneMode,
  onToggleAirplaneMode,
}: ProvenanceBannerProps) {
  const pack = COUNTRY_PACKS[countryPackId];

  return (
    <div
      role="region"
      aria-label="Aviso de datos sintéticos y modo de demostración"
      className="border-b-2 border-amber-400 bg-amber-50 text-amber-950"
    >
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-2.5 text-sm">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-md bg-amber-900 px-2.5 py-0.5 text-xs font-bold tracking-wide text-amber-50 uppercase">
            <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
            Datos sintéticos · demo
          </span>
          <span className="font-medium">
            Prototipo sin validez real ·{' '}
            {apiMode === 'mock'
              ? 'Fixtures locales (mock) · Canal simulado · Sin conexión a backend real'
              : 'Conectado por HTTP a /api'}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-1.5 text-xs font-medium">
            <span>Pack (D21):</span>
            <select
              aria-label="Seleccionar country pack"
              value={countryPackId}
              onChange={(e) => onChangeCountryPack(e.target.value as CountryPackId)}
              className="rounded border border-amber-400 bg-white px-2 py-1 text-xs font-semibold text-slate-900"
            >
              <option value="cl">{COUNTRY_PACKS.cl.label}</option>
              <option value="lab">{COUNTRY_PACKS.lab.label}</option>
            </select>
          </label>

          <button
            type="button"
            onClick={onToggleAirplaneMode}
            aria-pressed={simulatedAirplaneMode}
            className={`inline-flex items-center gap-1.5 rounded border px-2.5 py-1 text-xs font-semibold transition ${
              isOffline
                ? 'border-rose-700 bg-rose-700 text-white hover:bg-rose-800'
                : 'border-slate-300 bg-white text-slate-900 hover:bg-slate-100'
            }`}
          >
            {isOffline ? (
              <>
                <WifiOff className="h-3.5 w-3.5" aria-hidden="true" />
                {simulatedAirplaneMode ? 'Modo avión (simulado)' : 'Sin conexión'}
              </>
            ) : (
              <>
                <Wifi className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                En línea ({pack.timezone})
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
