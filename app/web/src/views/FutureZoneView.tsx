import { Lock, ShieldOff } from 'lucide-react';

interface FutureModule {
  id: string;
  title: string;
  scopeNote: string;
}

const FUTURE_MODULES: FutureModule[] = [
  {
    id: 'boletas',
    title: 'Boletas',
    scopeNote:
      'Emisión o registro de boletas de honorarios/servicios. Fuera del P0; requiere integración y revisión tributaria.',
  },
  {
    id: 'liquidaciones',
    title: 'Liquidaciones',
    scopeNote:
      'Cálculo de remuneraciones, descuentos legales y nómina. Fuera del P0; no reemplaza sistemas oficiales.',
  },
  {
    id: 'facturas',
    title: 'Facturas',
    scopeNote:
      'Facturación entre contratista y predio/mandante. Fuera del P0; sin integración tributaria.',
  },
  {
    id: 'tramites',
    title: 'Trámites laborales y contractuales',
    scopeNote:
      'Contratos formales, anexos, firma electrónica y reportes institucionales (Mi DT / MiEst). Fuera del P0.',
  },
  {
    id: 'verificacion',
    title: 'Verificación, identidad y evidencia (Croma / Proof)',
    scopeNote:
      'Revisión de antecedentes, identidad, competencias o sellos de confianza. Sin convenios ni verificación real en el P0.',
  },
];

/**
 * Zona futura separada conforme a ADR 0003 D14 y especificación MVP §Límites de confianza.
 * No contiene montos, RUT, sellos, scores ni botones falsos activos.
 */
export function FutureZoneView() {
  return (
    <div className="space-y-6">
      <section
        role="region"
        aria-label="Zona futura no implementada"
        className="rounded-xl border-2 border-dashed border-slate-500 bg-slate-100 p-5 text-slate-900"
      >
        <div className="flex flex-wrap items-start gap-3">
          <div className="rounded-lg bg-slate-800 p-2.5 text-white">
            <ShieldOff className="h-6 w-6" aria-hidden="true" />
          </div>
          <div>
            <span className="inline-block rounded bg-slate-900 px-2.5 py-0.5 text-xs font-extrabold tracking-wide text-white uppercase">
              Futuro / no implementado / sin validez
            </span>
            <h1 className="mt-2 text-xl font-extrabold text-slate-950">
              Capacidades futuras fuera del P0 actual
            </h1>
            <p className="mt-1 max-w-3xl text-sm text-slate-700">
              Esta sección está intencionalmente separada del flujo operacional de cupos. Ningún
              elemento mostrado aquí emite documentos, calcula pagos reales, verifica identidad ni
              posee validez legal, laboral o tributaria.
            </p>
          </div>
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {FUTURE_MODULES.map((item) => (
          <article
            key={item.id}
            className="flex flex-col justify-between rounded-xl border border-dashed border-slate-400 bg-white/80 p-4 text-slate-800"
          >
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1 rounded bg-slate-200 px-2 py-0.5 text-[11px] font-bold text-slate-800 uppercase">
                  <Lock className="h-3 w-3" aria-hidden="true" />
                  Futuro / no implementado / sin validez
                </span>
              </div>
              <h2 className="mt-3 text-base font-extrabold text-slate-950">{item.title}</h2>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-700">{item.scopeNote}</p>
            </div>

            <div className="mt-4 rounded border border-slate-200 bg-slate-50 px-3 py-2 text-[11px] font-semibold text-slate-600">
              Estado: No disponible en P0 · Sin montos, RUT, sellos ni acciones activas
            </div>
          </article>
        ))}
      </section>
    </div>
  );
}
