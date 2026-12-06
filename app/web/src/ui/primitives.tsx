import {
  forwardRef,
  useEffect,
  useId,
  useRef,
  type ButtonHTMLAttributes,
  type InputHTMLAttributes,
  type ReactNode,
  type SelectHTMLAttributes,
  type TextareaHTMLAttributes,
} from 'react';
import { ChevronLeft, ChevronRight, Loader2, X } from 'lucide-react';

export function cx(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(' ');
}

/* ---------- Marca ---------- */

export function Logo({ size = 'md', className }: { size?: 'sm' | 'md' | 'lg'; className?: string }) {
  const text = size === 'lg' ? 'text-[28px]' : size === 'sm' ? 'text-lg' : 'text-[21px]';
  const icon = size === 'lg' ? 'h-6 w-9' : size === 'sm' ? 'h-4 w-6' : 'h-[18px] w-7';
  return (
    <span className={cx('inline-flex items-center gap-1.5 font-black tracking-tight text-accion', text, className)}>
      <svg viewBox="46.5 31.5 26 14" className={icon} aria-hidden="true" fill="none">
        <path d="M48 33 C50 43 57 44 59 34" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
        <path d="M56 34 C58.4 44 66.6 44 70.8 35.6" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
      </svg>
      yunta
    </span>
  );
}

/* ---------- Botones ---------- */

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'link';
const VARIANTS: Record<Variant, string> = {
  primary: 'bg-accion text-white hover:bg-accion-hover disabled:bg-accion/45',
  secondary: 'bg-white text-accion border border-linea hover:bg-panel disabled:text-suave/60',
  ghost: 'bg-transparent text-accion hover:bg-menta disabled:text-suave/60',
  danger: 'bg-rojo-texto text-white hover:bg-[#8a2a20] disabled:bg-rojo-texto/45',
  link: 'bg-transparent text-accion underline-offset-4 hover:underline px-0 min-h-0',
};

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  busy?: boolean;
  block?: boolean;
  size?: 'md' | 'lg';
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = 'primary', busy, block, size = 'md', className, children, disabled, type = 'button', ...rest },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      className={cx(
        'inline-flex items-center justify-center gap-2 rounded-lg font-bold transition-colors disabled:cursor-not-allowed',
        variant === 'link' ? 'min-h-11' : size === 'lg' ? 'min-h-12 px-5 text-base' : 'min-h-11 px-4 text-[15px]',
        VARIANTS[variant],
        block && 'w-full',
        className,
      )}
      {...rest}
    >
      {busy && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
      {children}
    </button>
  );
});

/* ---------- Chips de estado (texto siempre presente) ---------- */

export type Tone = 'ok' | 'warn' | 'neutral' | 'error' | 'info';
const TONES: Record<Tone, string> = {
  ok: 'bg-menta text-accion',
  warn: 'bg-ambar text-ambar-texto',
  neutral: 'bg-gris text-gris-texto',
  error: 'bg-rojo text-rojo-texto',
  info: 'bg-white text-accion border border-linea',
};

export function Chip({ tone = 'neutral', children, className }: { tone?: Tone; children: ReactNode; className?: string }) {
  return (
    <span
      className={cx(
        'inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-bold',
        TONES[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

/* ---------- Superficies ---------- */

export function Card({
  children,
  className,
  tone = 'white',
  as: Tag = 'section',
}: {
  children: ReactNode;
  className?: string;
  tone?: 'white' | 'menta' | 'ambar' | 'rojo' | 'panel';
  as?: 'section' | 'div' | 'article' | 'li';
}) {
  const tones = {
    white: 'bg-white border-linea',
    menta: 'bg-menta border-linea',
    ambar: 'bg-ambar border-ambar-borde',
    rojo: 'bg-rojo border-rojo-borde',
    panel: 'bg-panel border-linea',
  };
  return <Tag className={cx('rounded-xl border p-4', tones[tone], className)}>{children}</Tag>;
}

export function Notice({
  tone = 'warn',
  title,
  children,
  action,
  className,
}: {
  tone?: 'warn' | 'error' | 'ok' | 'neutral';
  title?: ReactNode;
  children?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  const map = {
    warn: 'bg-ambar text-ambar-texto',
    error: 'bg-rojo text-rojo-texto',
    ok: 'bg-menta text-accion',
    neutral: 'bg-panel text-suave',
  };
  return (
    <div
      role={tone === 'error' ? 'alert' : 'status'}
      className={cx('rounded-xl px-4 py-3', map[tone], className)}
    >
      {title && <p className="font-bold">{title}</p>}
      {children && <div className={cx('text-sm', title ? 'mt-0.5' : '')}>{children}</div>}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

export function Metric({ label, value, hint }: { label: string; value: ReactNode; hint?: ReactNode }) {
  return (
    <div className="rounded-xl border border-linea bg-white p-4">
      <p className="text-sm font-bold text-tinta">{label}</p>
      <p className="mt-1 text-3xl font-black text-tinta tabular-nums">{value}</p>
      {hint && <p className="mt-1 text-sm text-suave">{hint}</p>}
    </div>
  );
}

export function Progress({ value, max, label }: { value: number; max: number; label: string }) {
  const pct = max > 0 ? Math.min(100, Math.round((value / max) * 100)) : 0;
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={max}
      aria-valuenow={value}
      className="h-2 w-full overflow-hidden rounded-full bg-linea"
    >
      <div className="h-full rounded-full bg-accion" style={{ width: `${pct}%` }} />
    </div>
  );
}

export function Avatar({ name, size = 'md' }: { name: string; size?: 'sm' | 'md' | 'lg' }) {
  const initials = name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join('');
  const s = size === 'lg' ? 'h-14 w-14 text-lg' : size === 'sm' ? 'h-8 w-8 text-xs' : 'h-10 w-10 text-sm';
  return (
    <span aria-hidden="true" className={cx('inline-flex shrink-0 items-center justify-center rounded-full bg-menta font-bold text-accion', s)}>
      {initials || '·'}
    </span>
  );
}

/* ---------- Encabezados y navegación local ---------- */

export function PageHeader({
  title,
  subtitle,
  actions,
  back,
}: {
  title: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
  back?: ReactNode;
}) {
  return (
    <header className="mb-5">
      {back && <div className="mb-2">{back}</div>}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h1 className="text-2xl font-black sm:text-[28px]">{title}</h1>
          {subtitle && <p className="mt-1 text-[15px] text-suave">{subtitle}</p>}
        </div>
        {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
      </div>
    </header>
  );
}

export function SectionTitle({ children, actions }: { children: ReactNode; actions?: ReactNode }) {
  return (
    <div className="mb-3 mt-6 flex flex-wrap items-center justify-between gap-2">
      <h2 className="text-lg font-bold">{children}</h2>
      {actions}
    </div>
  );
}

export function BackButton({ onClick, label = 'Volver' }: { onClick: () => void; label?: string }) {
  return (
    <button type="button" onClick={onClick} className="inline-flex min-h-11 items-center gap-1 font-bold text-accion">
      <ChevronLeft className="h-4 w-4" aria-hidden="true" />
      {label}
    </button>
  );
}

export function ChevronLink({ children, onClick }: { children: ReactNode; onClick: () => void }) {
  return (
    <button type="button" onClick={onClick} className="inline-flex min-h-11 items-center gap-0.5 text-sm font-bold text-accion">
      {children}
      <ChevronRight className="h-4 w-4" aria-hidden="true" />
    </button>
  );
}

/** Fila navegable de lista: título, detalle y chevron (patrón de pasaporte y menús). */
export function ListRow({
  title,
  detail,
  onClick,
  trailing,
}: {
  title: ReactNode;
  detail?: ReactNode;
  onClick?: () => void;
  trailing?: ReactNode;
}) {
  const inner = (
    <>
      <span className="min-w-0 flex-1">
        <span className="block font-bold text-tinta">{title}</span>
        {detail && <span className="block text-sm text-suave">{detail}</span>}
      </span>
      {trailing}
      {onClick && <ChevronRight className="h-5 w-5 shrink-0 text-accion" aria-hidden="true" />}
    </>
  );
  const cls = 'flex w-full min-h-14 items-center gap-3 border-b border-linea py-3 text-left last:border-b-0';
  return onClick ? (
    <button type="button" onClick={onClick} className={cx(cls, 'hover:bg-panel/60')}>
      {inner}
    </button>
  ) : (
    <div className={cls}>{inner}</div>
  );
}

export function Tabs<T extends string>({
  tabs,
  value,
  onChange,
  label,
}: {
  tabs: Array<{ id: T; label: string }>;
  value: T;
  onChange: (id: T) => void;
  label: string;
}) {
  return (
    <div role="tablist" aria-label={label} className="mb-4 flex gap-1 overflow-x-auto border-b border-linea">
      {tabs.map((t) => {
        const active = t.id === value;
        return (
          <button
            key={t.id}
            role="tab"
            type="button"
            aria-selected={active}
            onClick={() => onChange(t.id)}
            className={cx(
              'min-h-11 whitespace-nowrap border-b-[3px] px-3 text-[15px] font-bold',
              active ? 'border-accion text-tinta' : 'border-transparent text-suave hover:text-tinta',
            )}
          >
            {t.label}
          </button>
        );
      })}
    </div>
  );
}

/* ---------- Formularios ---------- */

function FieldShell({
  id,
  label,
  hint,
  error,
  optional,
  children,
}: {
  id: string;
  label: ReactNode;
  hint?: ReactNode;
  error?: string | null;
  optional?: boolean;
  children: ReactNode;
}) {
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-bold text-tinta">
        {label}
        {optional && <span className="font-normal text-suave"> (opcional)</span>}
      </label>
      {children}
      {hint && !error && (
        <p id={`${id}-hint`} className="mt-1 text-xs text-suave">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${id}-err`} className="mt-1 text-sm font-bold text-rojo-texto">
          {error}
        </p>
      )}
    </div>
  );
}

type FieldBase = { label: ReactNode; hint?: ReactNode; error?: string | null; optional?: boolean };

export function TextField({ label, hint, error, optional, id, ...rest }: FieldBase & InputHTMLAttributes<HTMLInputElement>) {
  const auto = useId();
  const fid = id ?? auto;
  return (
    <FieldShell id={fid} label={label} hint={hint} error={error} optional={optional}>
      <input
        id={fid}
        className="y-input"
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${fid}-err` : hint ? `${fid}-hint` : undefined}
        {...rest}
      />
    </FieldShell>
  );
}

export function SelectField({
  label,
  hint,
  error,
  optional,
  id,
  children,
  ...rest
}: FieldBase & SelectHTMLAttributes<HTMLSelectElement>) {
  const auto = useId();
  const fid = id ?? auto;
  return (
    <FieldShell id={fid} label={label} hint={hint} error={error} optional={optional}>
      <select
        id={fid}
        className="y-input"
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${fid}-err` : hint ? `${fid}-hint` : undefined}
        {...rest}
      >
        {children}
      </select>
    </FieldShell>
  );
}

export function TextArea({ label, hint, error, optional, id, ...rest }: FieldBase & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  const auto = useId();
  const fid = id ?? auto;
  return (
    <FieldShell id={fid} label={label} hint={hint} error={error} optional={optional}>
      <textarea
        id={fid}
        rows={3}
        className="y-input"
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${fid}-err` : hint ? `${fid}-hint` : undefined}
        {...rest}
      />
    </FieldShell>
  );
}

export function Checkbox({
  checked,
  onChange,
  children,
  disabled,
}: {
  checked: boolean;
  onChange: (v: boolean) => void;
  children: ReactNode;
  disabled?: boolean;
}) {
  return (
    <label className={cx('flex min-h-11 cursor-pointer items-start gap-3 py-2', disabled && 'opacity-60')}>
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={(e) => onChange(e.target.checked)}
        className="mt-0.5 h-5 w-5 shrink-0 accent-accion"
      />
      <span className="text-[15px]">{children}</span>
    </label>
  );
}

/** Opciones visibles (no menú escondido): radio con tarjeta. */
export function ChoiceGroup<T extends string>({
  legend,
  options,
  value,
  onChange,
  layout = 'stack',
}: {
  legend: ReactNode;
  options: Array<{ value: T; label: ReactNode; detail?: ReactNode }>;
  value: T | null;
  onChange: (v: T) => void;
  layout?: 'stack' | 'row';
}) {
  const name = useId();
  return (
    <fieldset>
      <legend className="mb-2 text-[15px] font-bold text-tinta">{legend}</legend>
      <div className={layout === 'row' ? 'flex flex-wrap gap-2' : 'space-y-2'}>
        {options.map((o) => {
          const checked = value === o.value;
          return (
            <label
              key={o.value}
              className={cx(
                'flex min-h-11 cursor-pointer items-center gap-3 rounded-lg border px-3 py-2',
                checked ? 'border-accion bg-menta' : 'border-linea bg-white hover:bg-panel',
                layout === 'row' && 'flex-1 basis-[7.5rem] justify-center text-center',
              )}
            >
              <input
                type="radio"
                name={name}
                value={o.value}
                checked={checked}
                onChange={() => onChange(o.value)}
                className={cx('h-4 w-4 shrink-0 accent-accion', layout === 'row' && 'sr-only')}
              />
              <span className="min-w-0">
                <span className="block text-[15px] font-bold">{o.label}</span>
                {o.detail && <span className="block text-sm text-suave">{o.detail}</span>}
              </span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

/* ---------- Tabla que refluye a lista en móvil ---------- */

export interface Column<T> {
  key: string;
  header: string;
  render: (row: T) => ReactNode;
  className?: string;
}

export function DataTable<T>({
  columns,
  rows,
  rowKey,
  caption,
  empty,
}: {
  columns: Array<Column<T>>;
  rows: T[];
  rowKey: (row: T) => string;
  caption: string;
  empty?: ReactNode;
}) {
  if (rows.length === 0) {
    return <div className="rounded-xl border border-linea bg-white p-4 text-sm text-suave">{empty ?? 'Sin registros.'}</div>;
  }
  return (
    <div className="rounded-xl border border-linea bg-white">
      <table className="hidden w-full text-left text-[15px] md:table">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-linea text-sm text-suave">
            {columns.map((c) => (
              <th key={c.key} scope="col" className={cx('px-4 py-3 font-bold', c.className)}>
                {c.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={rowKey(r)} className="border-b border-linea last:border-b-0">
              {columns.map((c) => (
                <td key={c.key} className={cx('px-4 py-3 align-middle', c.className)}>
                  {c.render(r)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <ul className="divide-y divide-linea md:hidden" aria-label={caption}>
        {rows.map((r) => (
          <li key={rowKey(r)} className="space-y-1 px-4 py-3">
            {columns.map((c, i) => (
              <div key={c.key} className={i === 0 ? 'font-bold' : 'flex justify-between gap-3 text-sm'}>
                {i > 0 && <span className="text-suave">{c.header}</span>}
                <span className={i === 0 ? '' : 'text-right'}>{c.render(r)}</span>
              </div>
            ))}
          </li>
        ))}
      </ul>
    </div>
  );
}

export function KeyValues({ items }: { items: Array<[string, ReactNode]> }) {
  return (
    <dl className="divide-y divide-linea">
      {items.map(([k, v]) => (
        <div key={k} className="flex flex-wrap justify-between gap-x-4 gap-y-1 py-2.5 text-[15px]">
          <dt className="text-suave">{k}</dt>
          <dd className="text-right font-bold text-tinta">{v}</dd>
        </div>
      ))}
    </dl>
  );
}

/* ---------- Diálogo modal accesible ---------- */

export function Modal({
  open,
  title,
  onClose,
  children,
  footer,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
  footer?: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-labelledby="y-modal-title"
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      className="m-auto w-[min(92vw,520px)] rounded-2xl border border-linea bg-white p-0 text-tinta shadow-xl backdrop:bg-tinta/40"
    >
      {open && (
        <div className="p-5">
          <div className="mb-3 flex items-start justify-between gap-3">
            <h2 id="y-modal-title" className="text-xl font-black">
              {title}
            </h2>
            <button type="button" onClick={onClose} aria-label="Cerrar" className="-m-2 inline-flex h-11 w-11 items-center justify-center rounded-lg text-suave hover:bg-panel">
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
          </div>
          <div className="space-y-3 text-[15px]">{children}</div>
          {footer && <div className="mt-5 flex flex-wrap justify-end gap-2">{footer}</div>}
        </div>
      )}
    </dialog>
  );
}

export function Spinner({ label = 'Consultando datos actuales…' }: { label?: string }) {
  return (
    <p role="status" className="flex items-center gap-2 py-6 text-suave">
      <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
      {label}
    </p>
  );
}
