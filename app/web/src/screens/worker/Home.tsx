import { useState } from 'react';
import type { AssignmentRecord, FaenaSummary, WorkerAssignmentsResponse } from '../../contracts/types';
import { assignmentLabel, firstName, fmtDay, fmtPay, fmtRange, fmtShift, skillLabel } from '../../app/format';
import { goBack, navigate, useTitle } from '../../app/router';
import { useRemote, useUser } from '../../app/session';
import { BackButton, Button, Card, Chip, ChevronLink, Notice, PageHeader } from '../../ui/primitives';
import { EmptyState, Loadable } from '../../ui/states';

export const OPEN_OFFER = (a: AssignmentRecord) => a.state === 'OFERTA_ENVIADA';

export function faenaOf(data: WorkerAssignmentsResponse, a: AssignmentRecord): FaenaSummary | undefined {
  return data.faenas.find((f) => f.id === a.faena_id);
}

/** W01 · Inicio del trabajador: lo confirmado primero; después las decisiones pendientes. */
export function WorkerHome() {
  useTitle('Inicio');
  const user = useUser();
  const data = useRemote((api) => api.getWorkerAssignments(user.actorId), [user.actorId]);
  return (
    <Loadable state={data}>
      {(d) => {
        const confirmed = d.assignments.filter((a) => a.state === 'CONFIRMADA');
        const offers = d.assignments.filter(OPEN_OFFER);
        const waiting = d.assignments.filter((a) => a.state === 'EN_ESPERA');
        return (
          <>
            <PageHeader title={`Hola, ${firstName(d.worker.alias)}`} subtitle="Tu trabajo, en un solo lugar." />
            {d.no_travel_notice.active && confirmed.length === 0 && (
              <Notice tone="warn" title="NO VIAJES" className="mb-4">
                {d.no_travel_notice.message}
              </Notice>
            )}
            {confirmed.map((a) => {
              const f = faenaOf(d, a);
              return (
                <Card key={a.id} tone="menta" className="mb-4">
                  <p className="text-sm font-bold text-accion">Cupo confirmado</p>
                  <p className="mt-1 text-xl font-black">{f?.title ?? `Faena ${a.faena_code}`}</p>
                  {f && <p className="text-suave">{fmtShift(f.start_at, f.end_at)}</p>}
                  {f && <p className="mt-1 text-lg font-bold">{fmtPay(f.declared_pay_minor, f.currency, f.pay_unit)}</p>}
                  <div className="flex justify-end">
                    <ChevronLink onClick={() => navigate(`/ofertas/${a.id}`)}>Ver cupo</ChevronLink>
                  </div>
                </Card>
              );
            })}
            {offers.length > 0 && <h2 className="mb-3 text-lg font-bold">{offers.length === 1 ? 'Oferta para ti' : 'Ofertas para ti'}</h2>}
            <div className="space-y-3">
              {offers.map((a) => {
                const f = faenaOf(d, a);
                return (
                  <Card key={a.id}>
                    <p className="text-[17px] font-bold">{f?.title ?? `Faena ${a.faena_code}`}</p>
                    {f && (
                      <p className="text-sm text-suave">
                        {fmtDay(f.start_at)} · {fmtPay(f.declared_pay_minor, f.currency, f.pay_unit)}
                      </p>
                    )}
                    <Button block className="mt-3" onClick={() => navigate(`/ofertas/${a.id}`)}>
                      Revisar oferta
                    </Button>
                  </Card>
                );
              })}
              {waiting.map((a) => {
                const f = faenaOf(d, a);
                return (
                  <Card key={a.id} tone="ambar">
                    <p className="font-bold">{f?.title ?? `Faena ${a.faena_code}`}</p>
                    <p className="text-sm">En lista de espera · no viajes hasta tener cupo confirmado.</p>
                    <div className="flex justify-end">
                      <ChevronLink onClick={() => navigate(`/ofertas/${a.id}`)}>Ver estado</ChevronLink>
                    </div>
                  </Card>
                );
              })}
            </div>
            {confirmed.length + offers.length + waiting.length === 0 && (
              <EmptyState title="Sin ofertas por ahora">Cuando un contratista te convoque, la oferta aparecerá aquí.</EmptyState>
            )}
            <div className="mt-4">
              <ChevronLink onClick={() => navigate('/oportunidades')}>Ver oportunidades compatibles</ChevronLink>
            </div>
            <PastAssignments d={d} />
          </>
        );
      }}
    </Loadable>
  );
}

function PastAssignments({ d }: { d: WorkerAssignmentsResponse }) {
  const rest = d.assignments.filter((a) => !['CONFIRMADA', 'OFERTA_ENVIADA', 'EN_ESPERA'].includes(a.state));
  const [open, setOpen] = useState(false);
  if (rest.length === 0) return null;
  return (
    <div className="mt-2">
      <Button variant="link" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
        {open ? 'Ocultar ofertas anteriores' : `Ver ofertas anteriores (${rest.length})`}
      </Button>
      {open && (
        <ul className="mt-2 divide-y divide-linea rounded-xl border border-linea">
          {rest.map((a) => {
            const st = assignmentLabel(a.state);
            return (
              <li key={a.id} className="flex items-center justify-between gap-2 px-4 py-3">
                <span className="font-bold">{faenaOf(d, a)?.title ?? `Faena ${a.faena_code}`}</span>
                <Chip tone={st.tone}>{st.label}</Chip>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

/** W19 · Oportunidades compatibles: sugerencias que no reservan cupo. */
export function Opportunities() {
  useTitle('Oportunidades compatibles');
  const data = useRemote((api) => api.getPassportOpportunities(), []);
  const catalog = useRemote((api) => api.getSkillsCatalog(), []);
  const [showExcluded, setShowExcluded] = useState(false);
  const cat = catalog.data?.catalog;
  return (
    <>
      <PageHeader back={<BackButton onClick={() => goBack('/inicio')} />} title="Oportunidades compatibles" subtitle="Sugerencias según tu perfil." />
      <Notice tone="warn" title="Todavía no son ofertas" className="mb-4">
        Estas oportunidades no reservan cupos. Para trabajar necesitas una oferta del contratista.
      </Notice>
      <Loadable state={data}>
        {(o) => (
          <>
            {o.compatible.length === 0 ? (
              <EmptyState title="Sin oportunidades compatibles">Completa tus competencias y horarios en el pasaporte para mejorar las sugerencias.</EmptyState>
            ) : (
              <ul className="space-y-3">
                {o.compatible.map((x) => (
                  <Card as="li" key={x.faena_id}>
                    <p className="text-[17px] font-bold">{x.title}</p>
                    <p className="text-sm text-suave">
                      {fmtRange(x.start_at, x.end_at)} · {x.location_label}
                    </p>
                    {x.required_skills.length > 0 && (
                      <p className="mt-1 text-sm text-accion">Coincide con tu actividad: {x.required_skills.map((s) => skillLabel(s, cat)).join(', ')}</p>
                    )}
                  </Card>
                ))}
              </ul>
            )}
            {o.excluded.length > 0 && (
              <div className="mt-4">
                <Button variant="link" aria-expanded={showExcluded} onClick={() => setShowExcluded((v) => !v)}>
                  {showExcluded ? 'Ocultar las que no coinciden' : 'Ver por qué otras no coinciden'}
                </Button>
                {showExcluded && (
                  <ul className="mt-2 space-y-2">
                    {o.excluded.map((x) => (
                      <Card as="li" tone="panel" key={x.faena_id}>
                        <p className="font-bold">{x.title}</p>
                        <p className="text-sm text-suave">{(x.reasons ?? []).join(' · ') || 'No coincide con tu perfil.'}</p>
                      </Card>
                    ))}
                  </ul>
                )}
              </div>
            )}
            {o.note && <p className="mt-4 text-xs text-suave">{o.note}</p>}
          </>
        )}
      </Loadable>
      <Button variant="secondary" block className="mt-6" onClick={() => navigate('/inicio')}>
        Volver a mis ofertas
      </Button>
    </>
  );
}
