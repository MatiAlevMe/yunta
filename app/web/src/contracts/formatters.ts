import type { CountryPack, CountryPackId, PayUnit } from './types';

export const COUNTRY_PACKS: Record<CountryPackId, CountryPack> = {
  cl: {
    id: 'cl',
    label: 'Chile (cl)',
    locale: 'es-CL',
    currency: 'CLP',
    timezone: 'America/Santiago',
    note: 'Pack demo principal · CLP entero · America/Santiago',
  },
  lab: {
    id: 'lab',
    label: 'Laboratorio (lab · D21)',
    locale: 'en-US',
    currency: 'XTS',
    timezone: 'Pacific/Auckland',
    note: 'Pack de laboratorio ADR 0003 D21 · XTS · Pacific/Auckland',
  },
};

const PAY_UNIT_LABEL: Record<CountryPackId, Record<PayUnit, string>> = {
  cl: {
    JOURNEY: 'jornada',
    HOUR: 'hora',
    UNIT: 'unidad',
  },
  lab: {
    JOURNEY: 'shift',
    HOUR: 'hour',
    UNIT: 'unit',
  },
};

export function formatDeclaredPay(
  amountMinor: number,
  declaredCurrency: 'CLP' | 'XTS',
  unit: PayUnit,
  pack: CountryPack,
): string {
  // For the D21 lab pack, display in XTS (explicitly labeled) while keeping integer minor units.
  const currency = pack.id === 'lab' ? 'XTS' : declaredCurrency;
  const formatted = new Intl.NumberFormat(pack.locale, {
    style: 'currency',
    currency,
    maximumFractionDigits: 0,
    minimumFractionDigits: 0,
  }).format(amountMinor);
  return `${formatted} / ${PAY_UNIT_LABEL[pack.id][unit]}`;
}

export function formatTimeInZone(isoUtc: string, pack: CountryPack): string {
  const date = new Date(isoUtc);
  if (Number.isNaN(date.getTime())) {
    return isoUtc;
  }
  return new Intl.DateTimeFormat(pack.locale, {
    timeZone: pack.timezone,
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(date);
}

export function formatDateTimeInZone(isoUtc: string, pack: CountryPack): string {
  const date = new Date(isoUtc);
  if (Number.isNaN(date.getTime())) {
    return isoUtc;
  }
  return new Intl.DateTimeFormat(pack.locale, {
    timeZone: pack.timezone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  }).format(date);
}

/**
 * Formatea intervalos semiabiertos [start_at, end_at) conforme a 01_CONTRATOS_COMUNES.md.
 */
export function formatHalfOpenInterval(
  startAtUtc: string,
  endAtUtc: string,
  pack: CountryPack,
): string {
  const start = formatTimeInZone(startAtUtc, pack);
  const end = formatTimeInZone(endAtUtc, pack);
  return `[${start}, ${end}) ${pack.timezone}`;
}
