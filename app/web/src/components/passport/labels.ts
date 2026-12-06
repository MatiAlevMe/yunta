import type { BackingStatus } from '../../contracts/types';

export type Lang = 'es' | 'ht';

export const BACKING_LABEL: Record<BackingStatus, { es: string; ht: string; tone: string }> = {
  DECLARED: { es: 'Declarada por ti', ht: 'Ou menm ki deklare', tone: 'bg-slate-100 text-slate-800 border-slate-300' },
  OPERATIONAL_BACKED: {
    es: 'Respaldada por jornadas en Yunta',
    ht: 'Soutni pa jounen nan Yunta',
    tone: 'bg-emerald-50 text-emerald-900 border-emerald-300',
  },
  DOCUMENT_BACKED: {
    es: 'Revisada con documento',
    ht: 'Verifye ak dokiman',
    tone: 'bg-blue-50 text-blue-900 border-blue-300',
  },
  PENDING_REVIEW: { es: 'Pendiente de revisión', ht: 'Ap tann revizyon', tone: 'bg-amber-50 text-amber-900 border-amber-300' },
  DISPUTED: { es: 'En disputa', ht: 'An dispit', tone: 'bg-rose-50 text-rose-900 border-rose-300' },
};

export const AVAILABILITY_LABEL: Record<string, { es: string; ht: string }> = {
  AVAILABLE: { es: 'Disponible', ht: 'Disponib' },
  PARTIAL: { es: 'Disponible con restricciones', ht: 'Disponib ak restriksyon' },
  UNAVAILABLE: { es: 'No disponible', ht: 'Pa disponib' },
  UNKNOWN: { es: 'Aún no informada', ht: 'Poko di' },
};

export const WEEKDAYS: Record<Lang, string[]> = {
  es: ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'],
  ht: ['Lendi', 'Madi', 'Mèkredi', 'Jedi', 'Vandredi', 'Samdi', 'Dimanch'],
};

export const T = {
  profile: { es: 'Mi perfil', ht: 'Pwofil mwen' },
  competencies: { es: 'Mis competencias', ht: 'Konpetans mwen' },
  availability: { es: 'Mi disponibilidad', ht: 'Disponibilite mwen' },
  opportunities: { es: 'Mis oportunidades', ht: 'Opòtinite mwen' },
  history: { es: 'Mi historial', ht: 'Istwa travay mwen' },
  jornadas: { es: 'Mis jornadas y evaluaciones', ht: 'Jounen ak evalyasyon mwen' },
  share: { es: 'Compartir perfil', ht: 'Pataje pwofil' },
} as const;

export function fmtDate(iso: string | null | undefined, lang: Lang): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '—';
  return d.toLocaleString(lang === 'ht' ? 'fr-HT' : 'es-CL', {
    dateStyle: 'medium',
    timeStyle: 'short',
    timeZone: 'America/Santiago',
  });
}
