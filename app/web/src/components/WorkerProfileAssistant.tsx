import { useState, type FormEvent } from 'react';
import { Check, MessageSquare, Route } from 'lucide-react';
import type { YuntaApiClient } from '../api';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type ContinuityResponse,
  type ProfileConfirmResponse,
  type ProfileInterviewResponse,
} from '../contracts/types';

interface WorkerProfileAssistantProps {
  api: YuntaApiClient;
  workerId: string;
  isOffline: boolean;
  onUpdated: () => Promise<void>;
  onNotify: (msg: string) => void;
  onError: (err: ApiErrorDetail | string) => void;
}

export function WorkerProfileAssistant({
  api,
  workerId,
  isOffline,
  onUpdated,
  onNotify,
  onError,
}: WorkerProfileAssistantProps) {
  const [language, setLanguage] = useState<'es' | 'ht'>('es');
  const [message, setMessage] = useState('Sé hacer cosecha y poda, tengo bus y estoy disponible toda la semana');
  const [session, setSession] = useState<ProfileInterviewResponse | null>(null);
  const [confirmed, setConfirmed] = useState<ProfileConfirmResponse | null>(null);
  const [continuity, setContinuity] = useState<ContinuityResponse | null>(null);
  const [busy, setBusy] = useState(false);

  const handleInterview = async (e: FormEvent) => {
    e.preventDefault();
    if (isOffline) {
      onError('Sin conexión: el asistente de perfil requiere comunicación con el servidor.');
      return;
    }
    setBusy(true);
    try {
      const res = await api.interviewProfile({
        worker_id: workerId,
        message,
        language,
        session_id: session && session.worker_id === workerId && session.status !== 'CONFIRMED'
          ? session.session_id
          : undefined,
      });
      setSession(res);
      setConfirmed(null);
    } catch (err) {
      onError(err instanceof YuntaApiError ? err.detail : 'Error en Smart Profile.');
    } finally {
      setBusy(false);
    }
  };

  const handleConfirm = async () => {
    if (!session || isOffline) return;
    setBusy(true);
    try {
      const res = await api.confirmProfile(session.session_id, workerId);
      setConfirmed(res);
      setSession((prev) => (prev ? { ...prev, status: 'CONFIRMED' } : null));
      await onUpdated();
      onNotify(
        `Perfil ${workerId} actualizado (v${res.profile_version}): ${res.skills_declared.join(', ')}.`,
      );
    } catch (err) {
      onError(err instanceof YuntaApiError ? err.detail : 'No se pudo confirmar el perfil.');
    } finally {
      setBusy(false);
    }
  };

  const handleLoadContinuity = async () => {
    if (isOffline) return;
    setBusy(true);
    try {
      const res = await api.getWorkerContinuity(workerId);
      setContinuity(res);
    } catch (err) {
      onError(err instanceof YuntaApiError ? err.detail : 'No se pudo consultar continuidad.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 text-base font-extrabold text-slate-950">
            <MessageSquare className="h-4 w-4 text-blue-800" aria-hidden="true" />
            Smart Profile (F03 · es / kreyòl) y continuidad voluntaria (F07)
          </h2>
          <p className="text-xs text-slate-600">
            Prepara competencias, transporte y disponibilidad sin guardar cambios hasta tu confirmación explícita.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <select
            aria-label="Idioma entrevista perfil"
            value={language}
            onChange={(e) => setLanguage(e.target.value as 'es' | 'ht')}
            className="rounded border border-slate-300 px-2 py-1 font-semibold"
          >
            <option value="es">Español (es)</option>
            <option value="ht">Kreyòl Ayisyen (ht)</option>
          </select>
          <button
            type="button"
            disabled={busy}
            onClick={() => void handleLoadContinuity()}
            className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2.5 py-1 font-bold hover:bg-slate-100"
          >
            <Route className="h-3.5 w-3.5" aria-hidden="true" />
            Ver rutas de continuidad
          </button>
        </div>
      </div>

      <form onSubmit={(e) => void handleInterview(e)} className="flex flex-wrap gap-2 text-xs">
        <input
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          aria-label="Mensaje de entrevista laboral"
          className="min-w-64 flex-1 rounded border border-slate-300 px-3 py-2"
        />
        <button
          type="submit"
          disabled={busy || isOffline}
          className="rounded-md bg-slate-900 px-3 py-2 font-bold text-white hover:bg-slate-800 disabled:opacity-40"
        >
          Preparar propuesta
        </button>
      </form>

      {session && (
        <div className="rounded border border-blue-200 bg-blue-50 p-3 text-xs space-y-2 text-blue-950">
          <p className="font-semibold">{session.assistant_reply}</p>
          <p>
            Estado sesión: <strong>{session.status}</strong> · Cambios propuestos:{' '}
            <code>{JSON.stringify(session.proposed_patch)}</code>
          </p>
          {session.status === 'AWAITING_CONFIRMATION' && (
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleConfirm()}
              className="inline-flex items-center gap-1 rounded bg-emerald-700 px-3 py-1.5 font-bold text-white hover:bg-emerald-800"
            >
              <Check className="h-3.5 w-3.5" aria-hidden="true" />
              Confirmar cambios en mi perfil
            </button>
          )}
          {confirmed && (
            <p className="font-bold text-emerald-900">
              Perfil confirmado (v{confirmed.profile_version}): [{confirmed.skills_declared.join(', ')}]
            </p>
          )}
        </div>
      )}

      {continuity && (
        <div className="rounded border border-slate-200 bg-slate-50 p-3 text-xs">
          <p className="font-bold">Rutas sugeridas de continuidad voluntaria ({continuity.continuity.length})</p>
          {continuity.continuity.length === 0 ? (
            <p className="mt-1 text-slate-600">Sin compromisos activos o turnos posteriores compatibles hoy.</p>
          ) : (
            <ul className="mt-1 space-y-1">
              {continuity.continuity.map((c) => (
                <li key={c.commitment_id}>
                  Desde Faena {c.current_faena_id}:{' '}
                  {c.routes.map((r) => `${r.faena_id} (${r.option_id})`).join(', ') || 'sin opciones sin solape'}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
