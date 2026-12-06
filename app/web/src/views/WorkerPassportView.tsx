import { useCallback, useEffect, useState, type ReactNode } from 'react';
import type { YuntaApiClient } from '../api';
import { ErrorBanner } from '../components/ErrorBanner';
import { PassportAvailabilityPanel } from '../components/passport/PassportAvailabilityPanel';
import { PassportCompetenciesPanel } from '../components/passport/PassportCompetenciesPanel';
import { PassportEvaluationsProofPanel } from '../components/passport/PassportEvaluationsProofPanel';
import { PassportHistoryTrustPanel } from '../components/passport/PassportHistoryTrustPanel';
import { PassportProfilePanel } from '../components/passport/PassportProfilePanel';
import { PassportSharePanel } from '../components/passport/PassportSharePanel';
import { T, type Lang } from '../components/passport/labels';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type LaborPassport,
  type PassportAvailabilityInput,
  type PassportCompetencyInput,
  type PassportProfileUpdate,
} from '../contracts/types';

type TabKey = keyof typeof T;

interface Props {
  api: YuntaApiClient;
  isOffline: boolean;
  opportunities: ReactNode;
}

const TAB_ORDER: TabKey[] = ['profile', 'competencies', 'availability', 'opportunities', 'history', 'jornadas', 'share'];

export function WorkerPassportView({ api, isOffline, opportunities }: Props) {
  const [lang, setLang] = useState<Lang>('es');
  const [tab, setTab] = useState<TabKey>('opportunities');
  const [passport, setPassport] = useState<LaborPassport | null>(null);
  const [catalog, setCatalog] = useState<Array<{ code: string; label_es: string; label_ht: string }>>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);

  const reload = useCallback(async () => {
    try {
      setPassport(await api.getMyPassport());
    } catch (err) {
      setError(err instanceof YuntaApiError ? err.detail : 'No se pudo cargar tu pasaporte.');
    }
  }, [api]);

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
      if (res && typeof res === 'object' && 'basic_info' in (res as object)) setPassport(res as LaborPassport);
      else await reload();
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

      {tab === 'opportunities' && opportunities}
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
      {passport && tab === 'history' && <PassportHistoryTrustPanel passport={passport} lang={lang} />}
      {passport && tab === 'jornadas' && (
        <PassportEvaluationsProofPanel api={api} passport={passport} lang={lang} onChanged={reload} onError={setError} />
      )}
      {passport && tab === 'share' && (
        <PassportSharePanel
          passport={passport}
          lang={lang}
          busy={busy}
          onCreate={(sections) => mutate(async () => { await api.createPassportShare(sections); })}
          onRevoke={(id) => mutate(async () => { await api.revokePassportShare(id); })}
        />
      )}
    </div>
  );
}
