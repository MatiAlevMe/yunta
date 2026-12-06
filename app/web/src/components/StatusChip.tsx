import {
  Ban,
  CheckCircle2,
  Clock,
  HelpCircle,
  Mail,
  Send,
  TimerOff,
  UserCheck,
  UserX,
  XCircle,
} from 'lucide-react';
import type { AssignmentState, DeliveryState } from '../contracts/types';

interface StatusMeta {
  label: string;
  classes: string;
  Icon: typeof CheckCircle2;
}

const ASSIGNMENT_META: Record<AssignmentState, StatusMeta> = {
  CONFIRMADA: {
    label: 'CONFIRMADA',
    classes: 'border-emerald-700 bg-emerald-50 text-emerald-950',
    Icon: CheckCircle2,
  },
  OFERTA_ENVIADA: {
    label: 'OFERTA ENVIADA (sin reserva)',
    classes: 'border-blue-700 bg-blue-50 text-blue-950',
    Icon: Send,
  },
  EN_ESPERA: {
    label: 'EN ESPERA (NO VIAJES)',
    classes: 'border-amber-700 bg-amber-100 text-amber-950',
    Icon: Clock,
  },
  RECHAZADA: {
    label: 'RECHAZADA',
    classes: 'border-slate-500 bg-slate-100 text-slate-900',
    Icon: XCircle,
  },
  EXPIRADA: {
    label: 'EXPIRADA',
    classes: 'border-orange-700 bg-orange-50 text-orange-950',
    Icon: TimerOff,
  },
  CANCELADA: {
    label: 'CANCELADA',
    classes: 'border-rose-700 bg-rose-50 text-rose-950',
    Icon: XCircle,
  },
  BLOQUEADA: {
    label: 'BLOQUEADA',
    classes: 'border-purple-700 bg-purple-50 text-purple-950',
    Icon: Ban,
  },
  ASISTIO: {
    label: 'ASISTIÓ (llegada)',
    classes: 'border-teal-800 bg-teal-50 text-teal-950',
    Icon: UserCheck,
  },
  NO_ASISTIO: {
    label: 'NO ASISTIÓ (revisado)',
    classes: 'border-zinc-700 bg-zinc-100 text-zinc-950',
    Icon: UserX,
  },
};

const DELIVERY_META: Record<DeliveryState, StatusMeta> = {
  PREPARED: {
    label: 'Mensaje: preparado',
    classes: 'border-slate-400 bg-slate-50 text-slate-800',
    Icon: Mail,
  },
  SUBMITTED: {
    label: 'Mensaje: aceptado proveedor',
    classes: 'border-slate-500 bg-slate-50 text-slate-800',
    Icon: Mail,
  },
  SENT: {
    label: 'Mensaje: enviado',
    classes: 'border-sky-600 bg-sky-50 text-sky-900',
    Icon: Send,
  },
  DELIVERED: {
    label: 'Mensaje: entregado',
    classes: 'border-indigo-600 bg-indigo-50 text-indigo-900',
    Icon: CheckCircle2,
  },
  READ: {
    label: 'Mensaje: leído',
    classes: 'border-teal-600 bg-teal-50 text-teal-900',
    Icon: CheckCircle2,
  },
  FAILED: {
    label: 'Mensaje: falló envío',
    classes: 'border-rose-700 bg-rose-50 text-rose-950',
    Icon: XCircle,
  },
  UNKNOWN: {
    label: 'Mensaje: desconocido',
    classes: 'border-slate-400 bg-slate-50 text-slate-700',
    Icon: HelpCircle,
  },
};

export function AssignmentStatusChip({ state }: { state: AssignmentState }) {
  const meta = ASSIGNMENT_META[state];
  const Icon = meta.Icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-bold ${meta.classes}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{meta.label}</span>
    </span>
  );
}

export function DeliveryStatusChip({ state }: { state: DeliveryState }) {
  const meta = DELIVERY_META[state];
  const Icon = meta.Icon;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-medium ${meta.classes}`}
    >
      <Icon className="h-3 w-3 shrink-0" aria-hidden="true" />
      <span>{meta.label}</span>
    </span>
  );
}
