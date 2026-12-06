import { useState } from 'react';
import type { ProfileInterviewResponse } from '../../contracts/types';
import { fmtRange, fmtDay, skillLabel } from '../../app/format';
import { navigate, useTitle } from '../../app/router';
import { useAction, useRemote, useUser } from '../../app/session';
import { Button, Card, Chip, Notice, PageHeader, TextArea } from '../../ui/primitives';
import { ErrorState } from '../../ui/states';
import { PassportBack } from './Passport';

const TRANSPORT: Record<string, string> = { BUS: 'Bus del contratista', SELF: 'Por mi cuenta' };

/** W20 · Entrevista de perfil (una pregunta a la vez) · W21 · Confirmar perfil sugerido. */
export function ProfileInterview() {
  useTitle('Actualizar con IA');
  const user = useUser();
  const catalog = useRemote((api) => api.getSkillsCatalog(), []);
  const [session, setSession] = useState<ProfileInterviewResponse | null>(null);
  const [answer, setAnswer] = useState('');
  const [done, setDone] = useState<string | null>(null);
  const ask = useAction();
  const fin = useAction();

  async function send() {
    const r = await ask.run((api) => api.interviewProfile({ worker_id: user.actorId, message: answer.trim(), session_id: session?.session_id }));
    if (r) {
      setSession(r);
      setAnswer('');
    }
  }

  if (done) {
    return (
      <>
        <PageHeader title="Actualizar con IA" />
        <Notice tone="ok" title={done} />
        <Button block className="mt-5" onClick={() => navigate('/pasaporte')}>
          Volver a mi pasaporte
        </Button>
      </>
    );
  }

  const aiDown = ask.error?.kind === 'ai';
  const p = session?.proposed_patch;
  const awaiting = session?.status === 'AWAITING_CONFIRMATION';
  const pending = (session?.missing_fields ?? []).length > 0;

  if (awaiting && p) {
    return (
      <>
        <PageHeader back={<PassportBack />} title="Revisa tus datos" />
        <Card>
          <p className="text-sm font-bold text-accion">Cambios sugeridos por IA</p>
          <ul className="mt-2 space-y-3">
            {(p.skills_add ?? []).map((s) => (
              <li key={s}>
                <p className="text-sm text-suave">Nueva habilidad</p>
                <p className="font-bold">{skillLabel(s, catalog.data?.catalog)}</p>
              </li>
            ))}
            {(p.transport_preferences_add ?? []).map((t) => (
              <li key={t}>
                <p className="text-sm text-suave">Transporte</p>
                <p className="font-bold">{TRANSPORT[t] ?? t}</p>
              </li>
            ))}
            {(p.availability_windows ?? []).map((w) => (
              <li key={w.start_at}>
                <p className="text-sm text-suave">Disponibilidad</p>
                <p className="font-bold">
                  {fmtDay(w.start_at)} · {fmtRange(w.start_at, w.end_at)}
                </p>
              </li>
            ))}
          </ul>
          <div className="mt-3">
            <Chip tone="warn">Por confirmar</Chip>
          </div>
        </Card>
        <p className="mt-4 font-bold">¿Está correcto?</p>
        <p className="text-sm text-suave">No guardaremos nada hasta que confirmes.</p>
        {fin.error && <div className="mt-3"><ErrorState compact error={fin.error} /></div>}
        <div className="mt-4 space-y-2">
          <Button block busy={fin.busy} onClick={async () => (await fin.run((api) => api.confirmProfile(session.session_id, user.actorId))) && setDone('Tu perfil quedó actualizado.')}>
            Confirmar mi perfil
          </Button>
          <Button block variant="secondary" onClick={() => navigate('/pasaporte/competencias')}>
            Corregir datos
          </Button>
          <Button block variant="ghost" busy={fin.busy} onClick={async () => (await fin.run((api) => api.cancelProfileInterview(session.session_id))) && setDone('Descartaste los cambios sugeridos. Tu perfil no cambió.')}>
            Descartar cambios
          </Button>
        </div>
      </>
    );
  }

  return (
    <>
      <PageHeader back={<PassportBack />} title="Actualizar con IA" subtitle="Paso guiado · tus datos" />
      <Card tone="menta">
        <p className="text-[17px]">{session?.assistant_reply || 'Cuéntame qué trabajo agrícola has hecho. Puedes responder con tus propias palabras.'}</p>
        {pending && <p className="mt-2 text-sm text-suave">Falta: {session!.missing_fields.join(', ')}</p>}
      </Card>
      <div className="mt-4">
        <TextArea label="Tu respuesta" value={answer} onChange={(e) => setAnswer(e.target.value)} maxLength={1000} disabled={aiDown} />
      </div>
      {aiDown ? (
        <Notice tone="warn" title="IA no disponible" className="mt-3">
          Puedes actualizar tu pasaporte manualmente. No se guardó ningún cambio.
        </Notice>
      ) : (
        ask.error && <div className="mt-3"><ErrorState compact error={ask.error} /></div>
      )}
      <div className="mt-4 space-y-2">
        {!aiDown && (
          <Button block busy={ask.busy} disabled={!answer.trim()} onClick={() => void send()}>
            Continuar
          </Button>
        )}
        <Button block variant={aiDown ? 'primary' : 'secondary'} onClick={() => navigate('/pasaporte/competencias')}>
          Prefiero editar manualmente
        </Button>
      </div>
    </>
  );
}
