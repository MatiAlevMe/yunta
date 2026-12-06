import { useState } from 'react';
import type { AssignmentRecord, FaenaSummary } from '../../contracts/types';
import { fmtDateTime, fmtLongDay, fmtPay, fmtTime, newKey } from '../../app/format';
import { goBack, navigate, useTitle } from '../../app/router';
import { useAction, useRemote, useUser } from '../../app/session';
import { BackButton, Button, Card, Checkbox, ChoiceGroup, KeyValues, Notice, PageHeader, TextField } from '../../ui/primitives';
import { ErrorState, Loadable } from '../../ui/states';
import { faenaOf } from './Home';

type Step = 'detalle' | 'aceptar' | 'rechazar' | 'cancelar';

/** W02 Detalle · W03 Aceptar · W04 Cupo confirmado · W05 Sin cupo · W06 Cancelar o rechazar. */
export function WorkerOffer({ id }: { id: string }) {
  const user = useUser();
  const data = useRemote((api) => api.getWorkerAssignments(user.actorId), [user.actorId]);
  return (
    <Loadable state={data}>
      {(d) => {
        const a = d.assignments.find((x) => x.id === id);
        const f = a && faenaOf(d, a);
        if (!a || !f) {
          return <ErrorState error={{ kind: 'notfound', title: 'Oferta no disponible', message: 'Esta oferta ya no está asociada a tu cuenta.' }} onBack={() => navigate('/inicio')} />;
        }
        return <OfferFlow a={a} f={f} onChanged={data.reload} />;
      }}
    </Loadable>
  );
}

function OfferFlow({ a, f, onChanged }: { a: AssignmentRecord; f: FaenaSummary; onChanged: () => void }) {
  const [step, setStep] = useState<Step>('detalle');
  const back = () => (step === 'detalle' ? goBack('/inicio') : setStep('detalle'));
  const done = () => {
    setStep('detalle');
    onChanged();
  };
  if (a.state === 'CONFIRMADA' && step !== 'cancelar') return <Confirmed a={a} f={f} onCancel={() => setStep('cancelar')} />;
  if (step === 'aceptar') return <Accept a={a} f={f} onBack={back} onDone={done} />;
  if (step === 'rechazar' || step === 'cancelar') return <Release a={a} f={f} mode={step} onBack={back} onDone={done} />;
  if (a.state === 'OFERTA_ENVIADA') return <Detail a={a} f={f} onAccept={() => setStep('aceptar')} onDecline={() => setStep('rechazar')} />;
  return <NoSlot a={a} f={f} onChanged={onChanged} />;
}

function Header({ title }: { title: string }) {
  useTitle(title);
  return <PageHeader back={<BackButton onClick={() => goBack('/inicio')} />} title={title} />;
}

function Detail({ a, f, onAccept, onDecline }: { a: AssignmentRecord; f: FaenaSummary; onAccept: () => void; onDecline: () => void }) {
  return (
    <>
      <Header title="Revisar oferta" />
      <Card>
        <p className="text-sm font-bold text-ambar-texto">Oferta pendiente</p>
        <p className="mt-1 text-xl font-black">{f.title}</p>
        <p className="text-lg font-bold">{fmtPay(f.declared_pay_minor, f.currency, f.pay_unit)}</p>
        <div className="mt-3">
          <KeyValues
            items={[
              ['Día', fmtLongDay(f.start_at)],
              ['Horario', `${fmtTime(f.start_at)} a ${fmtTime(f.end_at)}`],
              ['Lugar', `${f.location_label} · ${f.meeting_point_label}`],
              ['Actividad', f.task_label],
              ...(a.offer ? ([['Responder antes de', fmtTime(a.offer.expires_at)]] as Array<[string, string]>) : []),
            ]}
          />
        </div>
      </Card>
      <p className="mt-3 text-sm text-suave">Abrir la oferta no reserva ni confirma un cupo.</p>
      <div className="mt-5 space-y-2">
        <Button block onClick={onAccept}>
          Elegir transporte
        </Button>
        <Button block variant="secondary" onClick={onDecline}>
          Rechazar oferta
        </Button>
      </div>
    </>
  );
}

function Accept({ a, f, onBack, onDone }: { a: AssignmentRecord; f: FaenaSummary; onBack: () => void; onDone: () => void }) {
  useTitle('Aceptar oferta');
  const [transport, setTransport] = useState<string | null>(f.transport_options.length === 1 ? f.transport_options[0].id : null);
  const [waitlist, setWaitlist] = useState(false);
  const act = useAction();
  const [result, setResult] = useState<AssignmentRecord | null>(null);
  const options = f.transport_options.map((t) => ({
    value: t.id,
    label: t.mode === 'BUS' ? `Bus ${t.pickup_zone}` : 'Por mi cuenta',
    detail:
      t.mode === 'BUS'
        ? `Punto de encuentro · ${fmtTime(t.departure_at)} · ${Math.max(t.seats - t.occupied_seats, 0)} asientos libres`
        : `Llegar antes de las ${fmtTime(f.start_at)}`,
  }));

  async function submit() {
    const r = await act.run((api) =>
      api.acceptAssignment(a.id, {
        terms_version: a.terms_version,
        expected_version: a.version,
        explicit_acceptance: true,
        opt_in_waitlist: waitlist,
        transport_option_id: transport,
        idempotency_key: newKey(),
      }),
    );
    if (r) setResult(r);
  }

  if (result) {
    return (
      <>
        <PageHeader title={result.state === 'CONFIRMADA' ? 'Cupo confirmado' : 'Estado de tu oferta'} />
        {result.state === 'CONFIRMADA' ? (
          <Notice tone="ok" title="Tu cupo quedó confirmado">Confirmación registrada · {fmtTime(result.confirmed_at)}</Notice>
        ) : (
          <Notice tone="warn" title="NO VIAJES">
            {result.state === 'EN_ESPERA' ? 'Quedaste en lista de espera. Te avisaremos si se libera un lugar.' : result.reason_label ?? 'Todavía no tienes un cupo confirmado.'}
          </Notice>
        )}
        <Button block className="mt-5" onClick={onDone}>
          Continuar
        </Button>
      </>
    );
  }

  return (
    <>
      <PageHeader back={<BackButton onClick={onBack} />} title="Aceptar oferta" subtitle={`${f.title} · ${fmtLongDay(f.start_at)} · ${fmtPay(f.declared_pay_minor, f.currency, f.pay_unit)}`} />
      {options.length > 0 ? (
        <ChoiceGroup legend="¿Cómo llegarás?" options={options} value={transport} onChange={setTransport} />
      ) : (
        <p className="text-sm text-suave">Esta faena no declara opciones de transporte.</p>
      )}
      <div className="mt-3">
        <Checkbox checked={waitlist} onChange={setWaitlist}>
          Si no queda cupo, quiero quedar en espera.
        </Checkbox>
      </div>
      <Notice tone="warn" title="Aún no tienes cupo" className="mt-3">
        Espera confirmación antes de viajar.
      </Notice>
      {act.error && <div className="mt-3"><ErrorState compact error={act.error} /></div>}
      <Button block className="mt-5" busy={act.busy} disabled={options.length > 0 && !transport} onClick={() => void submit()}>
        Aceptar condiciones
      </Button>
    </>
  );
}

function Confirmed({ a, f, onCancel }: { a: AssignmentRecord; f: FaenaSummary; onCancel: () => void }) {
  const t = f.transport_options.find((x) => x.id === a.transport_option_id);
  return (
    <>
      <Header title="Tu cupo" />
      <Card tone="menta">
        <p className="text-sm font-bold text-accion">Cupo confirmado</p>
        <p className="mt-1 text-xl font-black">{f.title}</p>
        <p>
          {fmtLongDay(f.start_at)} · {fmtTime(f.start_at)}–{fmtTime(f.end_at)}
        </p>
        <p className="font-bold">{fmtPay(f.declared_pay_minor, f.currency, f.pay_unit)}</p>
        <p className="mt-2">{t ? (t.mode === 'BUS' ? `Bus ${t.pickup_zone} · ${fmtTime(t.departure_at)}` : 'Por tu cuenta') : a.transport_label}</p>
        <p className="mt-1 text-sm text-suave">Punto de encuentro: {f.meeting_point_label}</p>
        {a.acceptance_receipt && (
          <p className="mt-2 text-sm text-suave">
            Confirmación registrada · {fmtDateTime(a.acceptance_receipt.accepted_at)}
            <span className="block">{a.acceptance_receipt.operational_note}</span>
          </p>
        )}
      </Card>
      <Button block variant="secondary" className="mt-5" onClick={onCancel}>
        Cancelar mi cupo
      </Button>
    </>
  );
}

function NoSlot({ a, f, onChanged }: { a: AssignmentRecord; f: FaenaSummary; onChanged: () => void }) {
  const act = useAction();
  const canJoin = a.state === 'RECHAZADA' || a.state === 'EXPIRADA' || a.state === 'BLOQUEADA';
  return (
    <>
      <Header title="Estado de tu oferta" />
      <Notice tone="warn" title="NO VIAJES">
        Todavía no tienes un cupo confirmado.
      </Notice>
      <Card className="mt-4">
        <p className="text-[17px] font-bold">{f.title}</p>
        {a.state === 'EN_ESPERA' ? (
          <>
            <p className="mt-1 font-bold text-ambar-texto">En lista de espera</p>
            <p className="text-sm text-suave">Te avisaremos si se libera un lugar.</p>
          </>
        ) : (
          <p className="mt-1 text-sm text-suave">{a.reason_label ?? a.compatibility_explanation}</p>
        )}
      </Card>
      <p className="mt-3 text-sm text-suave">Si tienes otro compromiso, el sistema no asignará un cupo superpuesto.</p>
      {act.error && <div className="mt-3"><ErrorState compact error={act.error} /></div>}
      {canJoin && a.state !== 'BLOQUEADA' && (
        <Button
          block
          variant="secondary"
          className="mt-4"
          busy={act.busy}
          onClick={async () => {
            if (await act.run((api) => api.joinWaitlist(a.id, { expected_version: a.version, idempotency_key: newKey() }))) onChanged();
          }}
        >
          Quedar en lista de espera
        </Button>
      )}
      <Button block className="mt-3" onClick={() => navigate('/inicio')}>
        Volver a mis ofertas
      </Button>
    </>
  );
}

function Release({ a, f, mode, onBack, onDone }: { a: AssignmentRecord; f: FaenaSummary; mode: 'rechazar' | 'cancelar'; onBack: () => void; onDone: () => void }) {
  const cancel = mode === 'cancelar';
  useTitle(cancel ? 'Cancelar mi cupo' : 'Rechazar oferta');
  const [reason, setReason] = useState('No podré asistir');
  const act = useAction();
  async function submit() {
    const r = await act.run((api) =>
      cancel
        ? api.cancelAssignment(a.id, { expected_version: a.version, actor_role: 'WORKER', reason: reason.trim(), explicit_confirmation: 'SI CANCELO', idempotency_key: newKey() })
        : api.declineAssignment(a.id, { expected_version: a.version, reason: reason.trim(), idempotency_key: newKey() }),
    );
    if (r) onDone();
  }
  return (
    <>
      <PageHeader back={<BackButton onClick={onBack} />} title={cancel ? 'Cancelar mi cupo' : 'Rechazar oferta'} />
      <Card>
        <p className="text-[17px] font-bold">{f.title}</p>
        <p className="text-sm text-suave">
          {fmtLongDay(f.start_at)} · {fmtTime(f.start_at)}–{fmtTime(f.end_at)}
        </p>
      </Card>
      <p className="mt-3">{cancel ? 'Si cancelas, otra persona podrá ocupar este lugar.' : 'La oferta quedará rechazada y no tendrás cupo en esta faena.'}</p>
      <div className="mt-3">
        <TextField label="Motivo" value={reason} onChange={(e) => setReason(e.target.value)} maxLength={200} />
      </div>
      {cancel && (
        <Notice tone="neutral" title="Tu cupo sigue confirmado" className="mt-3">
          Se liberará solo al registrar la cancelación.
        </Notice>
      )}
      {act.error && <div className="mt-3"><ErrorState compact error={act.error} /></div>}
      <Button block variant="danger" className="mt-5" busy={act.busy} disabled={reason.trim().length < 3} onClick={() => void submit()}>
        {cancel ? 'Confirmar cancelación' : 'Confirmar rechazo'}
      </Button>
    </>
  );
}
