interface CapacityBarProps {
  published: number;
  confirmed: number;
  available: number;
  waitlist: number;
  label: string;
}

/**
 * Barra segmentada (F11): confirmados + disponibles = publicados.
 * La lista de espera se muestra explícitamente fuera de la barra para no confundir con cupos ocupados.
 */
export function CapacityBar({
  published,
  confirmed,
  available,
  waitlist,
  label,
}: CapacityBarProps) {
  const safePublished = Math.max(published, 1);
  const confirmedPct = Math.min(100, Math.round((confirmed / safePublished) * 100));
  const availablePct = Math.max(0, 100 - confirmedPct);

  return (
    <div className="space-y-1.5">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-semibold text-slate-700">
        <span>
          Cupos: {confirmed} confirmados + {available} disponibles = {published} publicados
        </span>
        <span className="rounded bg-amber-100 px-2 py-0.5 text-amber-950">
          Espera fuera de barra: {waitlist}
        </span>
      </div>
      <div
        role="img"
        aria-label={`${label}: ${confirmed} confirmados de ${published} cupos publicados, ${available} disponibles, ${waitlist} en lista de espera`}
        className="flex h-3.5 w-full overflow-hidden rounded-full border border-slate-300 bg-slate-100"
      >
        <div
          style={{ width: `${confirmedPct}%` }}
          className="bg-emerald-700 transition-all"
          title={`Confirmados: ${confirmed}`}
        />
        <div
          style={{ width: `${availablePct}%` }}
          className="bg-slate-200 transition-all"
          title={`Disponibles: ${available}`}
        />
      </div>
    </div>
  );
}
