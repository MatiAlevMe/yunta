import { useState } from 'react';
import type { ProofEventsResponse } from '../../contracts/types';
import { fmtDay, fmtTime } from '../../app/format';
import { useAction, useRemote } from '../../app/session';
import { Button, Card, Chip, Notice, SelectField, TextArea, type Tone } from '../../ui/primitives';
import { EmptyState, ErrorState, Loadable } from '../../ui/states';
import { EvaluationFlow } from '../shared/Evaluation';

export const PROOF_STATUS: Record<string, { label: string; tone: Tone }> = {
  PENDING_CHECKIN: { label: 'Pendiente de llegada', tone: 'neutral' },
  CHECKIN_PENDING_SYNC: { label: 'Llegada por sincronizar', tone: 'warn' },
  ARRIVED: { label: 'Llegada registrada', tone: 'warn' },
  AWAITING_ACK: { label: 'Esperando confirmación', tone: 'warn' },
  VERIFIED_BILATERAL: { label: 'Verificada por ambos', tone: 'ok' },
  DISPUTED: { label: 'En disputa', tone: 'error' },
  CLOSED_UNVERIFIED: { label: 'Cerrada sin verificar', tone: 'neutral' },
};

export const PROOF_EVENT: Record<string, string> = {
  CHECKIN: 'Llegada registrada',
  CHECKOUT: 'Salida registrada',
  WORKER_ACK: 'Resumen confirmado por trabajador',
  CONTRACTOR_ACK: 'Resumen confirmado por contratista',
  DISPUTE: 'Disputa abierta',
  CORRECTION: 'Resumen corregido',
};

export function ProofTimeline({ data }: { data: ProofEventsResponse }) {
  if (data.events.length === 0) return <p className="text-sm text-suave">Aún no hay eventos registrados para esta jornada.</p>;
  return (
    <ol className="relative space-y-4 border-l-2 border-linea pl-5">
      {data.events.map((e) => (
        <li key={e.id} className="relative">
          <span className="absolute -left-[27px] top-1.5 h-3 w-3 rounded-full bg-accion" aria-hidden="true" />
          <p className="font-bold tabular-nums">
            {fmtTime(e.occurred_at)} · {PROOF_EVENT[e.kind] ?? e.kind}
          </p>
          {e.reason && <p className="text-sm text-suave">Motivo: {e.reason}</p>}
        </li>
      ))}
    </ol>
  );
}

type View = 'jornada' | 'corregir' | 'evaluar';

/** T04 Proof · T05 Disputa/corrección · T06/T07 Evaluación del contratista. */
export function ProofPanel() {
  const shifts = useRemote(async (api) => {
    const faenas = await api.getFaenas();
    return faenas.flatMap((f) =>
      f.assignments
        .filter((a) => ['CONFIRMADA', 'ASISTIO', 'NO_ASISTIO'].includes(a.state))
        .map((a) => ({ id: a.id, label: `${f.title} · ${a.worker_alias} · ${fmtDay(f.start_at)}` })),
    );
  }, []);
  const [sel, setSel] = useState('');
  const id = sel || shifts.data?.[0]?.id || '';

  return (
    <Loadable state={shifts}>
      {(list) =>
        list.length === 0 ? (
          <EmptyState title="Sin jornadas confirmadas">Las jornadas aparecen cuando una persona confirma su cupo.</EmptyState>
        ) : (
          <>
            <div className="mb-4 max-w-xl">
              <SelectField label="Jornada" value={id} onChange={(e) => setSel(e.target.value)}>
                {list.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label}
                  </option>
                ))}
              </SelectField>
            </div>
            <Shift key={id} assignmentId={id} title={list.find((s) => s.id === id)?.label ?? ''} />
          </>
        )
      }
    </Loadable>
  );
}

function Shift({ assignmentId, title }: { assignmentId: string; title: string }) {
  const proof = useRemote((api) => api.getProofEvents(assignmentId), [assignmentId]);
  const act = useAction();
  const [view, setView] = useState<View>('jornada');
  const [reason, setReason] = useState('');
  const [msg, setMsg] = useState<string | null>(null);

  async function event(kind: string, summaryVersion?: number, why?: string) {
    const r = await act.run((api) => api.recordProofEvent(assignmentId, { kind, summary_version: summaryVersion, reason: why }));
    if (r) {
      setMsg(PROOF_EVENT[kind] ?? 'Evento registrado');
      proof.reload();
    }
  }

  return (
    <Loadable state={proof}>
      {(p) => {
        const s = p.summary;
        const st = PROOF_STATUS[s.status] ?? { label: s.status, tone: 'neutral' as Tone };
        if (view === 'corregir') {
          return (
            <Card className="max-w-2xl">
              <div className="mb-2 flex items-center justify-between">
                <h2 className="text-lg font-bold">Corregir resumen de jornada</h2>
                <Chip tone="error">Corrección</Chip>
              </div>
              <p className="text-sm text-suave">
                {title} · versión {s.summary_version}
              </p>
              <p className="mt-3 text-[15px]">
                Resumen actual: Entrada {fmtTime(s.checkin_at)} · Salida {fmtTime(s.checkout_at)}
              </p>
              <div className="mt-3">
                <TextArea label="Motivo de corrección" value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Revisar hora de salida efectiva" />
              </div>
              <Notice tone="warn" className="mt-3" title="Se generará una nueva versión">
                La anterior queda registrada; requiere las confirmaciones correspondientes.
              </Notice>
              {act.error && <div className="mt-3"><ErrorState compact error={act.error} /></div>}
              <div className="mt-4 flex flex-wrap justify-end gap-2">
                <Button variant="secondary" onClick={() => setView('jornada')}>
                  Volver sin cambios
                </Button>
                <Button variant="secondary" busy={act.busy} disabled={reason.trim().length < 3} onClick={async () => { await event('DISPUTE', s.summary_version, reason.trim()); setView('jornada'); }}>
                  Abrir disputa
                </Button>
                <Button busy={act.busy} disabled={reason.trim().length < 3} onClick={async () => { const r = await act.run((api) => api.correctProof(assignmentId, reason.trim())); if (r) { setMsg('Corrección registrada; nueva versión del resumen.'); proof.reload(); setView('jornada'); } }}>
                  Registrar corrección
                </Button>
              </div>
            </Card>
          );
        }
        if (view === 'evaluar') {
          return (
            <div className="max-w-2xl">
              <h2 className="mb-1 text-lg font-bold">Evaluar jornada</h2>
              <p className="mb-3 text-sm text-suave">{title}</p>
              <EvaluationFlow assignmentId={assignmentId} direction="CONTRACTOR_TO_WORKER" onDone={(m) => { setMsg(m); setView('jornada'); }} />
              <Button variant="ghost" className="mt-2" onClick={() => setView('jornada')}>
                Volver a la jornada
              </Button>
            </div>
          );
        }
        return (
          <div className="grid gap-4 lg:grid-cols-[1fr_1fr]">
            <Card>
              <div className="mb-2 flex items-center justify-between gap-2">
                <h2 className="text-lg font-bold">Resumen de jornada</h2>
                <Chip tone={st.tone}>{st.label}</Chip>
              </div>
              <p className="text-[15px]">
                Entrada {fmtTime(s.checkin_at)} · Salida {fmtTime(s.checkout_at)}
              </p>
              <p className="mt-1 text-sm text-suave">
                Trabajador {s.worker_ack ? 'confirmó' : 'no ha confirmado'} · Contratista {s.contractor_ack ? 'confirmó' : 'no ha confirmado'}
              </p>
              {s.dispute_reason && <p className="mt-1 text-sm text-rojo-texto">Disputa: {s.dispute_reason}</p>}
              {msg && <Notice tone="ok" className="mt-3">{msg}</Notice>}
              {act.error && <div className="mt-3"><ErrorState compact error={act.error} onRetry={proof.reload} /></div>}
              <div className="mt-4 flex flex-wrap gap-2">
                {!s.checkin_at && <Button busy={act.busy} onClick={() => void event('CHECKIN')}>Registrar llegada</Button>}
                {s.checkin_at && !s.checkout_at && <Button busy={act.busy} onClick={() => void event('CHECKOUT')}>Registrar salida</Button>}
                {s.checkout_at && !s.contractor_ack && <Button busy={act.busy} onClick={() => void event('CONTRACTOR_ACK', s.summary_version)}>Confirmar resumen</Button>}
                <Button variant="secondary" onClick={() => setView('corregir')}>Abrir disputa / corregir resumen</Button>
                <Button variant="secondary" onClick={() => setView('evaluar')}>Evaluar jornada</Button>
              </div>
            </Card>
            <Card>
              <h2 className="mb-3 text-lg font-bold">Registro de eventos</h2>
              <ProofTimeline data={p} />
              <p className="mt-4 text-xs text-suave">Llegada no equivale a cierre de jornada.</p>
            </Card>
          </div>
        );
      }}
    </Loadable>
  );
}
