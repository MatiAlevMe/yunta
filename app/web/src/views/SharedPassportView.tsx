import { useEffect, useState } from 'react';
import { ArrowLeft, Calendar, CheckCircle2, ShieldCheck, ShieldOff } from 'lucide-react';
import type { YuntaApiClient } from '../api';
import { BACKING_LABEL, fmtDate, WEEKDAYS } from '../components/passport/labels';
import { YuntaApiError, type SharedPassportViewDTO } from '../contracts/types';

interface SharedPassportViewProps {
  api: YuntaApiClient;
  token: string;
  onExit: () => void;
}

export function SharedPassportView({ api, token, onExit }: SharedPassportViewProps) {
  const [data, setData] = useState<SharedPassportViewDTO | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [errorCode, setErrorCode] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setErrorMsg(null);
    setErrorCode(null);
    api
      .getSharedPassport(token)
      .then((res) => {
        if (!cancelled) setData(res as unknown as SharedPassportViewDTO);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof YuntaApiError) {
          setErrorCode(err.detail.code);
          if (err.status === 403 || err.detail.code === 'SHARE_EXPIRED') {
            setErrorMsg('Este enlace compartido expiró. Solicita un nuevo enlace al trabajador.');
          } else if (err.status === 404) {
            setErrorMsg('Enlace no encontrado o revocado.');
          } else {
            setErrorMsg(err.detail.message);
          }
        } else {
          setErrorMsg('No se pudo consultar el Pasaporte Laboral compartido.');
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [api, token]);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-3xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-lg font-black tracking-tight text-slate-950">YUNTA</span>
              <span className="rounded bg-emerald-100 px-2 py-0.5 text-xs font-bold text-emerald-950">
                Pasaporte Laboral · Solo lectura
              </span>
            </div>
            <p className="text-xs text-slate-600">
              Enlace temporal sin sesión · Alcance acotado por el trabajador
            </p>
          </div>
          <button
            type="button"
            onClick={onExit}
            className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-900 hover:bg-slate-100"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Ir a Yunta
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-3xl space-y-4 px-4 py-6">
        {loading && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm font-medium text-slate-700">
            Consultando enlace del Pasaporte Laboral...
          </div>
        )}

        {!loading && errorMsg && (
          <section
            role="alert"
            className="rounded-xl border border-rose-300 bg-rose-50 p-6 text-rose-950 space-y-2"
          >
            <div className="flex items-center gap-2 font-extrabold">
              <ShieldOff className="h-5 w-5" aria-hidden="true" />
              <span>Enlace no disponible {errorCode ? `(${errorCode})` : ''}</span>
            </div>
            <p className="text-sm">{errorMsg}</p>
          </section>
        )}

        {!loading && data && (
          <>
            <section className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950 space-y-1">
              <p className="font-bold">{data.disclaimer}</p>
              <p>
                Secciones autorizadas: <code>{data.shared_scope.join(', ')}</code> · Vigente hasta:{' '}
                <strong>{fmtDate(data.expires_at, 'es')}</strong>
              </p>
            </section>

            {data.basic_info && (
              <section className="rounded-xl border border-slate-300 bg-white p-4 space-y-1">
                <h1 className="text-xl font-extrabold text-slate-950">{data.basic_info.alias}</h1>
                <p className="text-sm text-slate-700">
                  Zona: <strong>{data.basic_info.zone_label || 'No informada'}</strong> · Idioma:{' '}
                  <strong>{data.basic_info.language}</strong> · Disponibilidad:{' '}
                  <strong>{data.basic_info.availability_status}</strong>
                </p>
              </section>
            )}

            {data.competencies && (
              <section className="rounded-xl border border-slate-300 bg-white p-4 space-y-2">
                <h2 className="text-base font-extrabold text-slate-950">
                  Competencias ({data.competencies.length})
                </h2>
                {data.competencies.length === 0 ? (
                  <p className="text-sm text-slate-600">Sin competencias registradas.</p>
                ) : (
                  <ul className="space-y-2">
                    {data.competencies.map((c) => {
                      const badge = BACKING_LABEL[c.backing_status] ?? BACKING_LABEL.DECLARED;
                      return (
                        <li key={c.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-bold text-slate-950">
                              {c.label_es}
                              {c.crop_code ? ` · ${c.crop_code}` : ''}
                            </span>
                            <span className={`rounded-full border px-2 py-0.5 text-xs font-bold ${badge.tone}`}>
                              {badge.es}
                            </span>
                          </div>
                          {c.tasks_description && <p className="mt-1 text-xs text-slate-600">{c.tasks_description}</p>}
                        </li>
                      );
                    })}
                  </ul>
                )}
              </section>
            )}

            {data.availability && (
              <section className="rounded-xl border border-slate-300 bg-white p-4 space-y-2">
                <h2 className="flex items-center gap-1.5 text-base font-extrabold text-slate-950">
                  <Calendar className="h-4 w-4" aria-hidden="true" />
                  Disponibilidad compartida (sin compromisos con otras faenas)
                </h2>
                {data.availability.rules.length === 0 ? (
                  <p className="text-sm text-slate-600">Sin ventanas declaradas.</p>
                ) : (
                  <ul className="space-y-1.5 text-sm">
                    {data.availability.rules.map((r) => (
                      <li key={r.id} className="rounded bg-slate-50 px-3 py-1.5">
                        {r.rule_kind === 'WEEKLY' && r.weekday !== null
                          ? `${WEEKDAYS.es[r.weekday]} ${r.start_time}–${r.end_time}`
                          : `${r.rule_kind}: ${fmtDate(r.start_at, 'es')} → ${fmtDate(r.end_at, 'es')}`}
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            )}

            {data.preferences && (
              <section className="rounded-xl border border-slate-300 bg-white p-4 text-sm space-y-1">
                <h2 className="text-base font-extrabold text-slate-950">Preferencias</h2>
                <p>Transporte: {data.preferences.transport_preferences.join(', ') || 'No especificado'}</p>
                <p>Zonas preferidas: {data.preferences.preferred_zones.join(', ') || 'No especificadas'}</p>
                {data.preferences.max_travel_minutes && (
                  <p>Viaje máximo: {data.preferences.max_travel_minutes} min</p>
                )}
              </section>
            )}

            {data.labor_history && (
              <section className="rounded-xl border border-slate-300 bg-white p-4 space-y-3">
                <h2 className="flex items-center gap-1.5 text-base font-extrabold text-slate-950">
                  <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                  Historial operacional
                </h2>
                <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                  <div className="rounded bg-slate-50 p-2">
                    <span className="text-slate-600">Verificadas bilateral</span>
                    <p className="text-lg font-black text-emerald-800">
                      {data.labor_history.indicators.bilaterally_verified_shifts}
                    </p>
                  </div>
                  <div className="rounded bg-slate-50 p-2">
                    <span className="text-slate-600">Faenas</span>
                    <p className="text-lg font-black">{data.labor_history.indicators.faenas_participated}</p>
                  </div>
                  <div className="rounded bg-slate-50 p-2">
                    <span className="text-slate-600">Pendientes ACK</span>
                    <p className="text-lg font-black">{data.labor_history.indicators.pending_confirmation_shifts}</p>
                  </div>
                  <div className="rounded bg-slate-50 p-2">
                    <span className="text-slate-600">Reconvocatoria +</span>
                    <p className="text-lg font-black">{data.labor_history.indicators.positive_reinvite_count}</p>
                  </div>
                </div>
              </section>
            )}

            {data.trust && (
              <section className="rounded-xl border border-slate-300 bg-white p-4 space-y-2 text-sm">
                <h2 className="flex items-center gap-1.5 text-base font-extrabold text-slate-950">
                  <ShieldCheck className="h-4 w-4 text-blue-800" aria-hidden="true" />
                  Evidencias y confianza
                </h2>
                {data.trust.evidence.length === 0 ? (
                  <p className="text-slate-600">Sin evidencias registradas.</p>
                ) : (
                  <ul className="space-y-1.5">
                    {data.trust.evidence.map((ev) => (
                      <li key={ev.id} className="rounded bg-slate-50 p-2 text-xs">
                        <strong>{ev.status}</strong> — {ev.summary}
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            )}
          </>
        )}
      </main>
    </div>
  );
}
