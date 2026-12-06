import { useState } from 'react';
import { ChevronDown, ChevronUp, Sparkles } from 'lucide-react';

interface DemoStoryGuideProps {
  onNavigate: (tab: 'contractor' | 'worker' | 'terreno' | 'intelligence' | 'trust' | 'simulation') => void;
}

/**
 * Guía colapsable de 90 segundos para demo en vivo sin estorbar la operación cotidiana.
 */
export function DemoStoryGuide({ onNavigate }: DemoStoryGuideProps) {
  const [open, setOpen] = useState(false);

  return (
    <section className="mb-4 rounded-xl border border-indigo-200 bg-indigo-50/70 px-4 py-2.5 text-xs text-indigo-950">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 font-bold">
          <Sparkles className="h-4 w-4 text-indigo-700" aria-hidden="true" />
          Recorrido guiado E2E (90s): Demanda → Optimización → Recuperación → Terreno Offline → Evidencia F15
        </div>
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          className="inline-flex items-center gap-1 rounded border border-indigo-300 bg-white px-2.5 py-1 font-bold text-indigo-900 hover:bg-indigo-100"
        >
          {open ? (
            <>
              Ocultar guía <ChevronUp className="h-3.5 w-3.5" />
            </>
          ) : (
            <>
              Abrir guía 5 pasos <ChevronDown className="h-3.5 w-3.5" />
            </>
          )}
        </button>
      </div>

      {open && (
        <ol className="mt-3 grid gap-2 md:grid-cols-5">
          <li className="rounded-lg border border-indigo-200 bg-white p-2.5">
            <p className="font-extrabold">1. Demanda + Smart Filter</p>
            <p className="mt-1 text-slate-600">Interpreta requerimiento en español/krèyol y publica faena.</p>
            <button
              type="button"
              onClick={() => onNavigate('contractor')}
              className="mt-2 font-bold text-indigo-700 underline"
            >
              Ir a Contratista →
            </button>
          </li>
          <li className="rounded-lg border border-indigo-200 bg-white p-2.5">
            <p className="font-extrabold">2. Solver F05 + What-If</p>
            <p className="mt-1 text-slate-600">Propuesta global multifaena y retorno económico ROI.</p>
            <button
              type="button"
              onClick={() => onNavigate('intelligence')}
              className="mt-2 font-bold text-indigo-700 underline"
            >
              Ir a Inteligencia →
            </button>
          </li>
          <li className="rounded-lg border border-indigo-200 bg-white p-2.5">
            <p className="font-extrabold">3. Consentimiento explícito</p>
            <p className="mt-1 text-slate-600">El trabajador acepta/cancela y dispara recuperación F07.</p>
            <button
              type="button"
              onClick={() => onNavigate('worker')}
              className="mt-2 font-bold text-indigo-700 underline"
            >
              Ir a Trabajador →
            </button>
          </li>
          <li className="rounded-lg border border-indigo-200 bg-white p-2.5">
            <p className="font-extrabold">4. Terreno Offline real</p>
            <p className="mt-1 text-slate-600">Captura en IndexedDB, recarga sin red y sincronización idempotente.</p>
            <button
              type="button"
              onClick={() => onNavigate('terreno')}
              className="mt-2 font-bold text-indigo-700 underline"
            >
              Ir a Terreno →
            </button>
          </li>
          <li className="rounded-lg border border-indigo-200 bg-white p-2.5">
            <p className="font-extrabold">5. Benchmark F15 + Evidencia</p>
            <p className="mt-1 text-slate-600">Métricas B0/B1/B2 bajo CRN, IC 95% y cadena de prueba.</p>
            <button
              type="button"
              onClick={() => onNavigate('simulation')}
              className="mt-2 font-bold text-indigo-700 underline"
            >
              Ir a Simulación F15 →
            </button>
          </li>
        </ol>
      )}
    </section>
  );
}
