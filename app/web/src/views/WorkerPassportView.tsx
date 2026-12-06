import { useCallback, useEffect, useState, type ReactNode } from 'react';
import type { YuntaApiClient } from '../api';
import { ErrorBanner } from '../components/ErrorBanner';
import { PassportAvailabilityPanel } from '../components/passport/PassportAvailabilityPanel';
import { PassportCompetenciesPanel } from '../components/passport/PassportCompetenciesPanel';
import { PassportEvaluationsProofPanel } from '../components/passport/PassportEvaluationsProofPanel';
import { PassportHistoryTrustPanel } from '../components/passport/PassportHistoryTrustPanel';
import { PassportProfilePanel } from '../components/passport/PassportProfilePanel';
import { PassportSharePanel } from '../components/passport/PassportSharePanel';
import { fmtDate, T, type Lang } from '../components/passport/labels';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type ContinuityResponse,
  type LaborPassport,
  type PassportAvailabilityInput,
  type PassportCompetencyInput,
  type PassportOpportunitiesResponse,
  type PassportProfileUpdate,
  type PassportRevisionItem,
} from '../contracts/types';

type TabKey = keyof typeof T;

interface Props {
  api: YuntaApiClient;
  workerId: string;
  isOffline: boolean;
  opportunities: ReactNode;
}

const TAB_ORDER: TabKey[] = ['profile', 'competencies', 'availability', 'opportunities', 'history', 'jornadas', 'share'];

export function WorkerPassportView({ api, workerId, isOffline, opportunities }: Props) {
  const [lang, setLang] = useState<Lang>('es');
  const [tab, setTab] = useState<TabKey>('opportunities');
  const [passport, setPassport] = useState<LaborPassport | null>(null);
  const [catalog, setCatalog] = useState<Array<{ code: string; label_es: string; label_ht: string }>>([]);
  const [revisions, setRevisions] = useState<PassportRevisionItem[]>([]);
  const [passportOpps, setPassportOpps] = useState<PassportOpportunitiesResponse | null>(null);
  const [continuity, setContinuity] = useState<ContinuityResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);

  const reload = useCallback(async () => {
    try {
      const data = await api.getMyPassport();
      setPassport(data);
      if (api.mode === 'http') {
        const [revRes, oppRes, contRes] = await Promise.allSettled([
          api.getPassportRevisions(),
          api.getPassportOpportunities(),
          api.getWorkerContinuity(workerId),
        ]);
        if (revRes.status === 'fulfilled') setRevisions(revRes.value.revisions);
        if (oppRes.status === 'fulfilled') setPassportOpps(oppRes.value);
        if (contRes.status === 'fulfilled') setContinuity(contRes.value);
      }
    } catch (err) {
      setError(err instanceof YuntaApiError ? err.detail : 'No se pudo cargar tu pasaporte.');
    }
  }, [api, workerId]);

  useEffect(() => {
    void reload();
    void api
      .getSkillsCatalog()
      .then((res) => setCatalog(res.catalog))
      .catch(() => setCatalog([]));
  }, [api, reload]);

  const mutate = async (fn: () => Promise<LaborPassport | unknown>) => {
    if (isOffline) {
      setError('Sin conexión: tus cambios se guardan solo cuando hay red.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await fn();
      if (res && typeof res === 'object' && 'basic_info' in (res as object)) {
        setPassport(res as LaborPassport);
        if (api.mode === 'http') {
          void api.getPassportRevisions().then((r) => setRevisions(r.revisions)).catch(() => {});
        }
      } else {
        await reload();
      }
    } catch (err) {
      setError(err instanceof YuntaApiError ? err.detail : 'No se pudo guardar.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <h1 className="text-xl font-extrabold text-slate-950">
          {lang === 'ht' ? 'Pasaj Travay Mwen' : 'Mi Pasaporte Laboral'}
        </h1>
        <div role="group" aria-label="Idioma" className="flex overflow-hidden rounded-md border border-slate-400 text-sm font-bold">
          {(['es', 'ht'] as Lang[]).map((l) => (
            <button
              key={l}
              type="button"
              aria-pressed={lang === l}
              onClick={() => setLang(l)}
              className={`px-3 py-2 ${lang === l ? 'bg-slate-900 text-white' : 'bg-white text-slate-900'}`}
            >
              {l === 'es' ? 'Español' : 'Kreyòl'}
            </button>
          ))}
        </div>
      </div>

      <nav aria-label="Secciones del pasaporte" className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1">
        {TAB_ORDER.map((k) => (
          <button
            key={k}
            type="button"
            aria-pressed={tab === k}
            onClick={() => setTab(k)}
            className={`shrink-0 rounded-full border px-4 py-2 text-sm font-bold ${
              tab === k ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-300 bg-white text-slate-900'
            }`}
          >
            {T[k][lang]}
          </button>
        ))}
      </nav>

      <ErrorBanner error={error} onDismiss={() => setError(null)} />

      {tab === 'opportunities' && (
        <div className="space-y-4">
          {opportunities}
          {passportOpps && (
            <section className="rounded-xl border border-slate-300 bg-white p-4 text-sm space-y-2">
              <h2 className="font-extrabold text-slate-950">
                {lang === 'ht' ? 'Konpatibilite Pasaj ou (pa rezève plas)' : 'Compatibilidad con tu Pasaporte (no reserva cupo)'}
              </h2>
              <p className="text-xs text-slate-600">
                Compatibles: <strong>{passportOpps.compatible.length}</strong> · Excluidas:{' '}
                <strong>{passportOpps.excluded.length}</strong>
              </p>
              {passportOpps.excluded.length > 0 && (
                <ul className="space-y-1 text-xs text-slate-700">
                  {passportOpps.excluded.map((ex) => (
                    <li key={ex.faena_id} className="rounded bg-slate-50 px-2.5 py-1.5">
                      <strong>{ex.title ?? ex.faena_id}</strong>: {(ex.reasons ?? []).join(', ') || 'No compatible'}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}
          {continuity && continuity.continuity.length > 0 && (
            <section className="rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-xs text-emerald-950 space-y-1">
              <h2 className="font-extrabold">Continuidad operacional sugerida (F07)</h2>
              {continuity.continuity.map((c) => (
                <p key={c.commitment_id}>
                  Tras <strong>{c.current_faena_id}</strong>:{' '}
                  {c.routes.map((r) => r.faena_id).join(', ') || 'Sin rutas encadenadas'}
                </p>
              ))}
            </section>
          )}
        </div>
      )}

      {tab !== 'opportunities' && !passport && (
        <p className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-700">…</p>
      )}
      {passport && tab === 'profile' && (
        <PassportProfilePanel
          passport={passport}
          lang={lang}
          busy={busy}
          onSave={(p: PassportProfileUpdate) => mutate(() => api.updateMyPassportProfile(p))}
        />
      )}
      {passport && tab === 'competencies' && (
        <PassportCompetenciesPanel
          passport={passport}
          lang={lang}
          busy={busy}
          catalog={catalog}
          onAdd={(p: PassportCompetencyInput) => mutate(() => api.addPassportCompetency(p))}
          onUpdate={(id, p) => mutate(() => api.updatePassportCompetency(id, p))}
          onDelete={(id) => mutate(() => api.deletePassportCompetency(id))}
        />
      )}
      {passport && tab === 'availability' && (
        <PassportAvailabilityPanel
          passport={passport}
          lang={lang}
          busy={busy}
          onAdd={(p: PassportAvailabilityInput) => mutate(() => api.addPassportAvailability(p))}
          onDelete={(id) => mutate(() => api.deletePassportAvailability(id))}
        />
      )}
      {passport && tab === 'history' && (
        <div className="space-y-4">
          <PassportHistoryTrustPanel passport={passport} lang={lang} />
          {revisions.length > 0 && (
            <section className="rounded-xl border border-slate-300 bg-white p-4 text-xs space-y-2">
              <h3 className="text-sm font-extrabold text-slate-950">
                {lang === 'ht' ? 'Istwa chanjman pwofil' : 'Historial inmutable de revisiones del Pasaporte'}
              </h3>
              <ul className="divide-y divide-slate-200">
                {revisions.slice(0, 10).map((rev) => (
                  <li key={rev.id} className="flex flex-wrap justify-between gap-2 py-1.5">
                    <span>
                      <strong>v{rev.profile_version}</strong> · {rev.source} ({rev.actor_type}:{rev.actor_id})
                    </span>
                    <span className="text-slate-600">{fmtDate(rev.created_at, lang)}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      )}
      {passport && tab === 'jornadas' && (
        <PassportEvaluationsProofPanel api={api} passport={passport} lang={lang} onChanged={reload} onError={setError} />
      )}
      {passport && tab === 'share' && (
        <PassportSharePanel
          passport={passport}
          lang={lang}
          busy={busy}
          onCreate={(sections, ttlHours) =>
            mutate(async () => {
              await api.createPassportShare(sections, ttlHours);
            })
          }
          onRevoke={(id) =>
            mutate(async () => {
              await api.revokePassportShare(id);
            })
          }
        />
      )}
    </div>
  );
}
