interface MetricCardProps {
  title: string;
  value: string | number;
  denominator?: string;
  hint?: string;
  tone?: 'neutral' | 'emerald' | 'amber' | 'rose';
}

const TONE_BORDER: Record<NonNullable<MetricCardProps['tone']>, string> = {
  neutral: 'border-slate-200 bg-white',
  emerald: 'border-emerald-300 bg-emerald-50/40',
  amber: 'border-amber-300 bg-amber-50/50',
  rose: 'border-rose-300 bg-rose-50/40',
};

export function MetricCard({
  title,
  value,
  denominator,
  hint,
  tone = 'neutral',
}: MetricCardProps) {
  return (
    <div className={`rounded-lg border p-3.5 shadow-xs ${TONE_BORDER[tone]}`}>
      <p className="text-xs font-semibold tracking-wide text-slate-600 uppercase">{title}</p>
      <div className="mt-1 flex items-baseline gap-1.5">
        <span className="text-2xl font-extrabold text-slate-950 tabular-nums">{value}</span>
        {denominator && (
          <span className="text-sm font-semibold text-slate-600 tabular-nums">{denominator}</span>
        )}
      </div>
      {hint && <p className="mt-1 text-xs text-slate-600">{hint}</p>}
    </div>
  );
}
