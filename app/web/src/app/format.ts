import type { AssignmentState } from '../contracts/types';
import type { Tone } from '../ui/primitives';

const TZ = 'America/Santiago';
const LOCALE = 'es-CL';

function valid(iso: string | null | undefined): Date | null {
  if (!iso) return null;
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? null : d;
}

export function fmtTime(iso: string | null | undefined): string {
  const d = valid(iso);
  return d ? new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, hour: '2-digit', minute: '2-digit', hour12: false }).format(d) : '—';
}

export function fmtDay(iso: string | null | undefined): string {
  const d = valid(iso);
  return d ? new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, day: 'numeric', month: 'short' }).format(d).replace('.', '') : '—';
}

export function fmtLongDay(iso: string | null | undefined): string {
  const d = valid(iso);
  if (!d) return '—';
  const s = new Intl.DateTimeFormat(LOCALE, { timeZone: TZ, weekday: 'long', day: 'numeric', month: 'long' }).format(d);
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function fmtDateTime(iso: string | null | undefined): string {
  const d = valid(iso);
  return d ? `${fmtDay(iso)} · ${fmtTime(iso)}` : '—';
}

export function fmtRange(start: string | null | undefined, end: string | null | undefined): string {
  return `${fmtTime(start)}–${fmtTime(end)}`;
}

export function fmtShift(start: string, end: string): string {
  return `${fmtDay(start)} · ${fmtRange(start, end)}`;
}

/** El backend entrega enteros en unidad mínima; CLP no tiene decimales (country pack cl). */
export function fmtMoney(minor: number | string | null | undefined, currency = 'CLP'): string {
  if (minor === null || minor === undefined || minor === '') return 'N/D';
  const n = typeof minor === 'string' ? Number(minor) : minor;
  if (!Number.isFinite(n)) return 'N/D';
  const decimals = currency === 'CLP' ? 0 : 2;
  const value = n / 10 ** decimals;
  return new Intl.NumberFormat(LOCALE, { style: 'currency', currency, maximumFractionDigits: decimals, minimumFractionDigits: decimals }).format(value);
}

const UNIT: Record<string, string> = {
  JOURNEY: 'jornada',
  JORNADA: 'jornada',
  HOUR: 'hora',
  HORA: 'hora',
  UNIT: 'unidad',
  TRATO: 'trato',
};

export function fmtPay(minor: number | null | undefined, currency: string, unit: string): string {
  return `${fmtMoney(minor, currency)} / ${UNIT[unit] ?? unit.toLowerCase()}`;
}

export function fmtPct(rate: number | null | undefined, digits = 0): string {
  if (rate === null || rate === undefined || !Number.isFinite(rate)) return 'N/D';
  return `${(rate * 100).toFixed(digits)}%`;
}

export const ASSIGNMENT_LABEL: Record<AssignmentState, { label: string; tone: Tone }> = {
  OFERTA_ENVIADA: { label: 'Ofrecido', tone: 'warn' },
  EN_ESPERA: { label: 'En espera', tone: 'warn' },
  CONFIRMADA: { label: 'Confirmado', tone: 'ok' },
  RECHAZADA: { label: 'Rechazado', tone: 'neutral' },
  EXPIRADA: { label: 'Expirado', tone: 'neutral' },
  CANCELADA: { label: 'Cancelado', tone: 'error' },
  BLOQUEADA: { label: 'Bloqueado', tone: 'error' },
  ASISTIO: { label: 'Asistencia registrada', tone: 'ok' },
  NO_ASISTIO: { label: 'Sin asistencia', tone: 'neutral' },
};

export function assignmentLabel(state: string): { label: string; tone: Tone } {
  return ASSIGNMENT_LABEL[state as AssignmentState] ?? { label: state, tone: 'neutral' };
}

export const DELIVERY_LABEL: Record<string, string> = {
  PREPARED: 'Pendiente',
  SUBMITTED: 'Enviado',
  SENT: 'Enviado',
  DELIVERED: 'Entregado',
  READ: 'Leído',
  FAILED: 'Falló',
  UNKNOWN: 'Sin confirmar',
};

export const FAENA_STATUS: Record<string, { label: string; tone: Tone }> = {
  DRAFT: { label: 'Borrador', tone: 'neutral' },
  PUBLISHED: { label: 'Publicada', tone: 'ok' },
  CLOSED: { label: 'Cerrada', tone: 'neutral' },
  CANCELLED: { label: 'Cancelada', tone: 'error' },
};

export function coverageChip(confirmed: number, capacity: number): { label: string; tone: Tone } {
  const gap = capacity - confirmed;
  if (capacity > 0 && gap <= 0) return { label: 'Completa', tone: 'ok' };
  return { label: `${gap} ${gap === 1 ? 'vacante' : 'vacantes'}`, tone: 'warn' };
}

export function newKey(): string {
  return typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

/** Fecha local YYYY-MM-DD en America/Santiago. */
export function todayLocal(): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
}

export function greeting(): string {
  const h = Number(new Intl.DateTimeFormat('en-GB', { timeZone: TZ, hour: '2-digit', hour12: false }).format(new Date()));
  if (h < 12) return 'Buenos días';
  if (h < 20) return 'Buenas tardes';
  return 'Buenas noches';
}

export function firstName(display: string | null | undefined): string {
  return (display ?? '').trim().split(/\s+/)[0] || '';
}

/** Convierte 'YYYY-MM-DDTHH:mm' en hora de Chile a ISO con desfase explícito. */
export function localInputToIso(local: string): string {
  const [d, t] = local.split('T');
  const [y, m, day] = d.split('-').map(Number);
  const [hh, mm] = (t ?? '00:00').split(':').map(Number);
  const guess = Date.UTC(y, m - 1, day, hh, mm);
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: TZ,
    hourCycle: 'h23',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).formatToParts(new Date(guess));
  const get = (k: string) => Number(parts.find((p) => p.type === k)?.value);
  const asLocal = Date.UTC(get('year'), get('month') - 1, get('day'), get('hour'), get('minute'));
  const offsetMin = Math.round((asLocal - guess) / 60000);
  const sign = offsetMin <= 0 ? '-' : '+';
  const abs = Math.abs(offsetMin);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d}T${pad(hh)}:${pad(mm)}:00${sign}${pad(Math.floor(abs / 60))}:${pad(abs % 60)}`;
}

/** ISO → valor para <input type="datetime-local"> en hora de Chile. */
export function isoToLocalInput(iso: string | null | undefined): string {
  const d = valid(iso);
  if (!d) return '';
  const p = new Intl.DateTimeFormat('en-CA', { timeZone: TZ, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(d);
  const g = (k: string) => p.find((x) => x.type === k)?.value ?? '00';
  return `${g('year')}-${g('month')}-${g('day')}T${g('hour')}:${g('minute')}`;
}

export function skillLabel(code: string, catalog?: Array<{ code: string; label_es: string }>): string {
  const hit = catalog?.find((c) => c.code.toLowerCase() === code.toLowerCase());
  if (hit) return hit.label_es.split(' / ')[0];
  const s = code.toLowerCase().replace(/_/g, ' ');
  return s.charAt(0).toUpperCase() + s.slice(1);
}
