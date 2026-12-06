import type { BackingStatus, PassportCompetency, PassportHistoryItem } from '../../contracts/types';
import { fmtDay, fmtShift } from '../../app/format';
import { Card, Chip, DataTable, type Tone } from '../../ui/primitives';

export const BACKING: Record<BackingStatus, { label: string; tone: Tone }> = {
  DECLARED: { label: 'Declarado', tone: 'neutral' },
  OPERATIONAL_BACKED: { label: 'Con respaldo operativo', tone: 'ok' },
  DOCUMENT_BACKED: { label: 'Respaldo documental revisado', tone: 'ok' },
  PENDING_REVIEW: { label: 'Pendiente de revisión', tone: 'warn' },
  DISPUTED: { label: 'En disputa', tone: 'error' },
};

export const AVAILABILITY: Record<string, { label: string; tone: Tone }> = {
  AVAILABLE: { label: 'Disponible', tone: 'ok' },
  PARTIAL: { label: 'Disponible con restricciones', tone: 'warn' },
  UNAVAILABLE: { label: 'No disponible', tone: 'neutral' },
  UNKNOWN: { label: 'Aún no informada', tone: 'neutral' },
};

export function BackingChip({ status }: { status: string }) {
  const b = BACKING[status as BackingStatus] ?? { label: status, tone: 'neutral' as Tone };
  return <Chip tone={b.tone}>{b.label}</Chip>;
}

export function experienceText(c: Pick<PassportCompetency, 'seasons_declared' | 'years_declared'>): string {
  if (c.seasons_declared) return `${c.seasons_declared} ${c.seasons_declared === 1 ? 'temporada declarada' : 'temporadas declaradas'}`;
  if (c.years_declared) return `${c.years_declared} ${c.years_declared === 1 ? 'año declarado' : 'años declarados'}`;
  return 'Experiencia sin cuantificar';
}

export function competencyTitle(c: Pick<PassportCompetency, 'label_es'>): string {
  return c.label_es.split(' / ')[0];
}

export function CompetencyList({ items, onEdit }: { items: PassportCompetency[]; onEdit?: (c: PassportCompetency) => void }) {
  if (items.length === 0) return <p className="text-sm text-suave">Sin competencias declaradas.</p>;
  return (
    <ul className="space-y-3">
      {items.map((c) => (
        <Card as="li" key={c.id} className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="text-[17px] font-bold">{competencyTitle(c)}</p>
            <p className="text-sm text-suave">{experienceText(c)}</p>
            {c.operational_shifts_count > 0 && <p className="text-sm text-suave">{c.operational_shifts_count} jornadas registradas en Yunta</p>}
            <div className="mt-2">
              <BackingChip status={c.backing_status} />
            </div>
          </div>
          {onEdit && (
            <button type="button" onClick={() => onEdit(c)} className="min-h-11 shrink-0 px-2 text-sm font-bold text-accion">
              Editar
            </button>
          )}
        </Card>
      ))}
    </ul>
  );
}

export function proofLabel(item: Pick<PassportHistoryItem, 'proof_status' | 'worker_ack' | 'contractor_ack' | 'dispute_reason'>): { label: string; tone: Tone } {
  if (item.dispute_reason || item.proof_status === 'DISPUTED') return { label: 'En disputa', tone: 'error' };
  if (item.proof_status === 'VERIFIED_BILATERAL') return { label: 'Verificada por ambos', tone: 'ok' };
  const pending = Number(!item.worker_ack) + Number(!item.contractor_ack);
  if (item.proof_status === 'AWAITING_ACK') return { label: `${pending} ${pending === 1 ? 'confirmación pendiente' : 'confirmaciones pendientes'}`, tone: 'warn' };
  if (item.proof_status === 'CLOSED_UNVERIFIED') return { label: 'Cerrada sin verificar', tone: 'neutral' };
  return { label: 'Pendiente', tone: 'neutral' };
}

export function HistoryTable({ items }: { items: PassportHistoryItem[] }) {
  return (
    <DataTable<PassportHistoryItem>
      caption="Historial de jornadas"
      rows={items}
      rowKey={(i) => i.assignment_id}
      empty="Aún no hay jornadas registradas."
      columns={[
        { key: 'f', header: 'Faena', render: (i) => i.faena_title },
        { key: 'd', header: 'Fecha', render: (i) => fmtDay(i.start_at) },
        { key: 'a', header: 'Actividad', render: (i) => i.activities.join(' · ') || '—' },
        { key: 'r', header: 'Respaldo', render: (i) => <Chip tone={proofLabel(i).tone}>{proofLabel(i).label}</Chip> },
      ]}
    />
  );
}

export function CommitmentList({ items }: { items: Array<{ assignment_id: string; title: string; start_at: string; end_at: string }> }) {
  if (items.length === 0) return <p className="text-sm text-suave">Sin compromisos confirmados.</p>;
  return (
    <ul className="divide-y divide-linea">
      {items.map((c) => (
        <li key={c.assignment_id} className="py-2.5">
          <p className="font-bold">{c.title}</p>
          <p className="text-sm text-suave">{fmtShift(c.start_at, c.end_at)}</p>
        </li>
      ))}
    </ul>
  );
}
