import { useState } from 'react';
import type { LaborPassport, PassportHistoryItem, ProofSummaryItem } from '../../contracts/types';
import { fmtDay, fmtLongDay, fmtTime } from '../../app/format';
import { navigate, useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { BackButton, Button, Card, Chip, ChevronLink, ListRow, Metric, Notice, PageHeader, SectionTitle, TextArea } from '../../ui/primitives';
import { EmptyState, ErrorState, Loadable } from '../../ui/states';
import { PROOF_STATUS } from '../contractor/TrustProof';
import { EvaluationFlow } from '../shared/Evaluation';
import { proofLabel } from '../shared/passportParts';
import { PassportBack, WithPassport } from './Passport';

/** W13 · Historial y jornadas: asistencia registrada ≠ jornada verificada por ambos. */
export function PassportHistory() {
  useTitle('Mi historial');
  return (
    <WithPassport>
      {(p) => {
        const ind = p.labor_history.indicators;
        return (
          <>
            <PageHeader back={<PassportBack />} title="Mi historial" />
            <div className="grid grid-cols-2 gap-3">
              <Metric label="Faenas" value={ind.faenas_participated} />
              <Metric label="Jornadas verificadas" value={ind.bilaterally_verified_shifts} hint="Por ti y el contratista" />
            </div>
            <SectionTitle>Jornadas recientes</SectionTitle>
            {p.labor_history.items.length === 0 ? (
              <EmptyState title="Sin jornadas registradas">Tus jornadas aparecerán aquí cuando trabajes en una faena con Yunta.</EmptyState>
            ) : (
              <div className="rounded-xl border border-linea px-4">
                {p.labor_history.items.map((h) => {
                  const st = proofLabel(h);
                  return (
                    <ListRow
                      key={h.assignment_id}
                      title={h.faena_title}
                      detail={`${fmtDay(h.start_at)} · ${!h.worker_ack && h.assignment_state === 'CONFIRMADA' ? 'Tu confirmación está pendiente' : st.label}`}
                      onClick={() => navigate(`/pasaporte/historial/${encodeURIComponent(h.assignment_id)}`)}
                    />
                  );
                })}
              </div>
            )}
            <div className="mt-4">
              <ChevronLink onClick={() => navigate('/pasaporte/cambios')}>Ver cambios de mi pasaporte</ChevronLink>
            </div>
          </>
        );
      }}
    </WithPassport>
  );
}

type View = 'jornada' | 'disputa' | 'evaluar';

/** W14 Confirmación bilateral · W15/W16 Evaluación por hechos (enviar, rectificar, retirar o apelar). */
export function PassportShift({ id }: { id: string }) {
  useTitle('Revisar mi jornada');
  return (
    <WithPassport>
      {(p, _set, reload) => {
        const h = p.labor_history.items.find((x) => x.assignment_id === id);
        if (!h) return <EmptyState title="Jornada no encontrada" action={<Button onClick={() => navigate('/pasaporte/historial')}>Volver</Button>} />;
        return <Shift p={p} h={h} reload={reload} />;
      }}
    </WithPassport>
  );
}

function Shift({ p, h, reload }: { p: LaborPassport; h: PassportHistoryItem; reload: () => void }) {
  const [view, setView] = useState<View>('jornada');
  const [msg, setMsg] = useState<string | null>(null);
  const proof = useRemote((api) => api.getProof(h.assignment_id), [h.assignment_id]);
  const existing = (p.evaluations ?? []).find((e) => e.assignment_id === h.assignment_id && e.direction === 'WORKER_TO_CONTRACTOR' && e.status !== 'WITHDRAWN');

  return (
    <>
      <PageHeader
        back={view === 'jornada' ? <PassportBack to="/pasaporte/historial" /> : <BackButton label="Volver a la jornada" onClick={() => setView('jornada')} />}
        title={view === 'evaluar' ? 'Evaluar la jornada' : view === 'disputa' ? 'No estoy de acuerdo' : 'Revisar mi jornada'}
        subtitle={`${h.faena_title} · ${fmtLongDay(h.start_at)}`}
      />
      {msg && <Notice tone="ok" className="mb-4">{msg}</Notice>}
      <Loadable state={proof}>
        {(s) =>
          view === 'jornada' ? (
            <ShiftSummary assignmentId={h.assignment_id} s={s} onAck={(r) => { proof.setData(r); setMsg('Confirmaste tu jornada.'); reload(); }} onDispute={() => setView('disputa')} onEvaluate={() => setView('evaluar')} hasEvaluation={Boolean(existing)} />
          ) : view === 'disputa' ? (
            <Dispute assignmentId={h.assignment_id} s={s} onDone={(r) => { proof.setData(r); setView('jornada'); setMsg('Registramos tu desacuerdo con el motivo indicado.'); reload(); }} />
          ) : (
            <>
              <EvaluationFlow
                assignmentId={h.assignment_id}
                direction="WORKER_TO_CONTRACTOR"
                stepper
                existingId={existing?.id ?? null}
                onDone={(m) => { setMsg(m); setView('jornada'); reload(); }}
              />
              {existing && <PriorEvaluation id={existing.id} onDone={(m) => { setMsg(m); setView('jornada'); reload(); }} />}
            </>
          )
        }
      </Loadable>
    </>
  );
}

function ShiftSummary({ assignmentId, s, onAck, onDispute, onEvaluate, hasEvaluation }: { assignmentId: string; s: ProofSummaryItem; onAck: (r: ProofSummaryItem) => void; onDispute: () => void; onEvaluate: () => void; hasEvaluation: boolean }) {
  const act = useAction();
  const st = PROOF_STATUS[s.status] ?? { label: s.status, tone: 'neutral' as const };
  const canAck = s.status === 'AWAITING_ACK' && !s.worker_ack;
  return (
    <>
      <Card>
        <div className="grid grid-cols-2 gap-3 text-center">
          <div>
            <p className="text-sm text-suave">Entrada registrada</p>
            <p className="text-2xl font-black tabular-nums">{s.checkin_at ? fmtTime(s.checkin_at) : '—'}</p>
          </div>
          <div>
            <p className="text-sm text-suave">Salida registrada</p>
            <p className="text-2xl font-black tabular-nums">{s.checkout_at ? fmtTime(s.checkout_at) : '—'}</p>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          <Chip tone={st.tone}>{st.label}</Chip>
          {s.worker_ack && <Chip tone="ok">Confirmada por ti</Chip>}
          {s.contractor_ack && <Chip tone="ok">Confirmada por el contratista</Chip>}
        </div>
        {s.dispute_reason && <p className="mt-2 text-sm text-suave">Desacuerdo: {s.dispute_reason}</p>}
      </Card>
      {act.error && <div className="mt-3"><ErrorState compact error={act.error} /></div>}
      {canAck ? (
        <>
          <p className="mt-4 font-bold">¿Estás de acuerdo con este resumen?</p>
          <div className="mt-3 space-y-2">
            <Button
              block
              busy={act.busy}
              onClick={async () => {
                const r = await act.run((api) => api.recordProofEvent(assignmentId, { kind: 'WORKER_ACK', summary_version: s.summary_version, actorMode: 'worker' }));
                if (r) onAck(r);
              }}
            >
              Confirmar mi jornada
            </Button>
            <Button block variant="secondary" onClick={onDispute}>
              No estoy de acuerdo
            </Button>
          </div>
        </>
      ) : (
        !s.checkout_at && <p className="mt-4 text-sm text-suave">Podrás confirmar cuando el contratista registre la salida.</p>
      )}
      {s.checkout_at && (
        <Button block variant={canAck ? 'ghost' : 'primary'} className="mt-3" onClick={onEvaluate}>
          {hasEvaluation ? 'Revisar mi evaluación' : 'Evaluar la jornada'}
        </Button>
      )}
    </>
  );
}

function Dispute({ assignmentId, s, onDone }: { assignmentId: string; s: ProofSummaryItem; onDone: (r: ProofSummaryItem) => void }) {
  const [reason, setReason] = useState('');
  const act = useAction();
  return (
    <>
      <TextArea label="¿Qué no coincide?" value={reason} onChange={(e) => setReason(e.target.value)} maxLength={300} placeholder="Ej.: salí a las 16:00, no a las 15:00" />
      <p className="mt-2 text-sm text-suave">El contratista verá tu motivo. La jornada quedará en revisión.</p>
      {act.error && <div className="mt-3"><ErrorState compact error={act.error} /></div>}
      <Button
        block
        className="mt-4"
        busy={act.busy}
        disabled={reason.trim().length < 3}
        onClick={async () => {
          const r = await act.run((api) => api.recordProofEvent(assignmentId, { kind: 'DISPUTE', summary_version: s.summary_version, reason: reason.trim(), actorMode: 'worker' }));
          if (r) onDone(r);
        }}
      >
        Enviar desacuerdo
      </Button>
    </>
  );
}

function PriorEvaluation({ id, onDone }: { id: string; onDone: (m: string) => void }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');
  const act = useAction();
  async function run(kind: 'withdraw' | 'appeal') {
    const r = await act.run((api) => (kind === 'withdraw' ? api.withdrawEvaluation(id, reason.trim()) : api.appealEvaluation(id, reason.trim())));
    if (r) onDone(kind === 'withdraw' ? 'Retiraste tu evaluación.' : 'Registramos tu apelación.');
  }
  return (
    <div className="mt-6 border-t border-linea pt-4">
      <Button variant="link" aria-expanded={open} onClick={() => setOpen((v) => !v)}>
        Retirar o apelar evaluación previa
      </Button>
      {open && (
        <div className="mt-2 space-y-3">
          <TextArea label="Motivo" value={reason} onChange={(e) => setReason(e.target.value)} maxLength={300} />
          {act.error && <ErrorState compact error={act.error} />}
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" busy={act.busy} disabled={reason.trim().length < 3} onClick={() => void run('withdraw')}>
              Retirar evaluación
            </Button>
            <Button variant="secondary" busy={act.busy} disabled={reason.trim().length < 3} onClick={() => void run('appeal')}>
              Apelar evaluación
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
