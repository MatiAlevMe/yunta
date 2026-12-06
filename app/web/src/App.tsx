import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  ClipboardList,
  HardHat,
  LogOut,
  ShieldOff,
  UserRound,
  WifiOff,
} from 'lucide-react';
import { createYuntaApiClient } from './api';
import { LoginPanel } from './components/LoginPanel';
import { ErrorBanner } from './components/ErrorBanner';
import { ProvenanceBanner } from './components/ProvenanceBanner';
import { COUNTRY_PACKS } from './contracts/formatters';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type AuthUser,
  type CapabilitiesResponse,
  type CountryPackId,
  type DashboardSnapshot,
} from './contracts/types';
import { DEMO_DATE } from './fixtures/demoScenario';
import { ContractorView } from './views/ContractorView';
import { FieldOfflineView } from './views/FieldOfflineView';
import { FutureZoneView } from './views/FutureZoneView';
import { WorkerView } from './views/WorkerView';

type ActiveTab = 'contractor' | 'worker' | 'terreno' | 'future';

const HTTP_MODE = import.meta.env.VITE_API_MODE === 'http';

const MOCK_USER: AuthUser = {
  username: 'contratista',
  display_name: 'Contratista demo (mock)',
  role: 'CONTRACTOR',
  actor_id: 'C01',
};

function defaultTab(role: AuthUser['role']): ActiveTab {
  return role === 'WORKER' ? 'worker' : 'contractor';
}

function allowedTabs(role: AuthUser['role']): ActiveTab[] {
  if (role === 'WORKER') return ['worker', 'future'];
  if (role === 'REVIEWER') return ['contractor', 'worker', 'future'];
  return ['contractor', 'worker', 'terreno', 'future'];
}

export function App() {
  const api = useMemo(() => createYuntaApiClient(), []);
  const [user, setUser] = useState<AuthUser | null>(HTTP_MODE ? null : MOCK_USER);
  const [authLoading, setAuthLoading] = useState<boolean>(HTTP_MODE);
  const [loginBusy, setLoginBusy] = useState<boolean>(false);
  const [authError, setAuthError] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState<ActiveTab>('contractor');
  const [countryPackId, setCountryPackId] = useState<CountryPackId>('cl');
  const [selectedWorkerId, setSelectedWorkerId] = useState<string>('W03');

  const [browserOffline, setBrowserOffline] = useState<boolean>(
    typeof navigator !== 'undefined' ? !navigator.onLine : false,
  );
  const [simulatedAirplaneMode, setSimulatedAirplaneMode] = useState<boolean>(false);
  const isOffline = browserOffline || simulatedAirplaneMode;

  const [dashboard, setDashboard] = useState<DashboardSnapshot | null>(null);
  const [capabilities, setCapabilities] = useState<CapabilitiesResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);

  useEffect(() => {
    const onOnline = () => setBrowserOffline(false);
    const onOffline = () => setBrowserOffline(true);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
    };
  }, []);

  // Restaura la sesión desde la cookie HttpOnly; el navegador no guarda el token en JS.
  useEffect(() => {
    if (!HTTP_MODE) {
      setAuthLoading(false);
      return;
    }
    let cancelled = false;
    api
      .me()
      .then((me) => {
        if (cancelled) return;
        const restored: AuthUser = {
          username: me.username ?? 'demo',
          display_name: me.display_name ?? me.username ?? 'Demo',
          role: me.role,
          actor_id: me.actor_id,
        };
        setUser(restored);
        setActiveTab(defaultTab(restored.role));
        setSelectedWorkerId(restored.role === 'WORKER' ? restored.actor_id : 'W03');
      })
      .catch(() => {
        if (!cancelled) setUser(null);
      })
      .finally(() => {
        if (!cancelled) setAuthLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [api]);

  const refreshAll = useCallback(async () => {
    if (!user) {
      setLoading(false);
      return;
    }
    setError(null);
    setLoading(true);
    try {
      if (user.role === 'WORKER') {
        // El trabajador no puede leer el dashboard completo; su vista consulta sus asignaciones.
        const caps = await api.getCapabilities();
        setCapabilities(caps);
      } else {
        const [dash, caps] = await Promise.all([
          api.getDashboard(DEMO_DATE),
          api.getCapabilities(),
        ]);
        setDashboard(dash);
        setCapabilities(caps);
      }
    } catch (err) {
      if (err instanceof YuntaApiError) {
        setError(err.detail);
      } else {
        setError('No se pudo cargar el estado inicial.');
      }
    } finally {
      setLoading(false);
    }
  }, [api, user]);

  useEffect(() => {
    if (user) void refreshAll();
    else setLoading(false);
  }, [user, refreshAll]);

  useEffect(() => {
    if (!user) return;
    if (!allowedTabs(user.role).includes(activeTab)) {
      setActiveTab(defaultTab(user.role));
    }
  }, [user, activeTab]);

  const handleLogin = async (username: string, password: string) => {
    setLoginBusy(true);
    setAuthError(null);
    try {
      const session = await api.login(username, password);
      setUser(session.user);
      setActiveTab(defaultTab(session.user.role));
      setSelectedWorkerId(session.user.role === 'WORKER' ? session.user.actor_id : 'W03');
    } catch (err) {
      if (err instanceof YuntaApiError) {
        setAuthError(err.detail.message);
      } else {
        setAuthError('No se pudo iniciar sesión.');
      }
    } finally {
      setLoginBusy(false);
    }
  };

  const handleLogout = async () => {
    try {
      await api.logout();
    } finally {
      setUser(HTTP_MODE ? null : MOCK_USER);
      setDashboard(null);
      setCapabilities(null);
      setError(null);
      setAuthError(null);
      setActiveTab('contractor');
    }
  };

  const pack = COUNTRY_PACKS[countryPackId];
  const role = user?.role;
  const canContract = role === 'CONTRACTOR';
  const canSeeContractor = role === 'CONTRACTOR' || role === 'REVIEWER';
  const canSeeWorker = role === 'CONTRACTOR' || role === 'WORKER' || role === 'REVIEWER';
  const canSeeTerreno = role === 'CONTRACTOR';
  const workerReadOnly = role !== 'WORKER';

  const handleOpenWorker = (workerId: string) => {
    setSelectedWorkerId(workerId);
    setActiveTab('worker');
  };

  if (authLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-100 text-sm font-semibold text-slate-700">
        Verificando sesión demo…
      </div>
    );
  }

  if (HTTP_MODE && !user) {
    return <LoginPanel onSubmit={handleLogin} busy={loginBusy} error={authError} />;
  }

  if (!user) {
    return <LoginPanel onSubmit={handleLogin} busy={loginBusy} error={authError} />;
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <ProvenanceBanner
        apiMode={api.mode}
        countryPackId={countryPackId}
        onChangeCountryPack={setCountryPackId}
        isOffline={isOffline}
        simulatedAirplaneMode={simulatedAirplaneMode}
        onToggleAirplaneMode={() => setSimulatedAirplaneMode((prev) => !prev)}
      />

      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xl font-black tracking-tight text-slate-950">YUNTA</span>
              <span className="rounded border border-slate-300 bg-slate-100 px-2 py-0.5 text-xs font-bold text-slate-800">
                Prototipo P0 · Coordinación de cuadrillas
              </span>
            </div>
            <p className="text-xs text-slate-600">
              Sesión demo (ADR 0006) · Sin autenticación real de producción
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-bold text-slate-900">
              <UserRound className="h-4 w-4" aria-hidden="true" />
              {user.display_name} · {user.role} · {user.actor_id}
            </span>
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-100"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              Salir
            </button>
          </div>

          <nav aria-label="Vistas del prototipo" className="flex flex-wrap gap-1.5" role="tablist">
            {canSeeContractor && (
              <button
                type="button"
                role="tab"
                aria-selected={activeTab === 'contractor'}
                onClick={() => setActiveTab('contractor')}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-2 text-xs font-bold transition ${
                  activeTab === 'contractor'
                    ? 'bg-slate-900 text-white'
                    : 'border border-slate-300 bg-white text-slate-900 hover:bg-slate-100'
                }`}
              >
                <ClipboardList className="h-4 w-4" aria-hidden="true" />
                Contratista
              </button>
            )}

            {canSeeWorker && (
              <button
                type="button"
                role="tab"
                aria-selected={activeTab === 'worker'}
                onClick={() => setActiveTab('worker')}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-2 text-xs font-bold transition ${
                  activeTab === 'worker'
                    ? 'bg-slate-900 text-white'
                    : 'border border-slate-300 bg-white text-slate-900 hover:bg-slate-100'
                }`}
              >
                <HardHat className="h-4 w-4" aria-hidden="true" />
                Trabajador ({role === 'WORKER' ? user.actor_id : selectedWorkerId})
              </button>
            )}

            {canSeeTerreno && (
              <button
                type="button"
                role="tab"
                aria-selected={activeTab === 'terreno'}
                onClick={() => setActiveTab('terreno')}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-2 text-xs font-bold transition ${
                  activeTab === 'terreno'
                    ? 'bg-slate-900 text-white'
                    : 'border border-slate-300 bg-white text-slate-900 hover:bg-slate-100'
                }`}
              >
                <WifiOff className="h-4 w-4" aria-hidden="true" />
                Terreno (Offline)
              </button>
            )}

            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'future'}
              onClick={() => setActiveTab('future')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-2 text-xs font-bold transition ${
                activeTab === 'future'
                  ? 'bg-slate-700 text-white'
                  : 'border border-dashed border-slate-400 bg-slate-100 text-slate-800 hover:bg-slate-200'
              }`}
            >
              <ShieldOff className="h-4 w-4" aria-hidden="true" />
              Futuro / sin validez
            </button>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6">
        <ErrorBanner error={error} onRetry={() => void refreshAll()} onDismiss={() => setError(null)} />

        {loading && !dashboard && role !== 'WORKER' ? (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm font-medium text-slate-700">
            Cargando escenario sintético de coordinación...
          </div>
        ) : (
          <>
            {activeTab === 'contractor' && dashboard && capabilities && (
              <ContractorView
                api={api}
                dashboard={dashboard}
                capabilities={capabilities}
                pack={pack}
                isOffline={isOffline}
                onRefresh={refreshAll}
                onOpenWorker={handleOpenWorker}
                readOnly={!canContract}
              />
            )}

            {activeTab === 'worker' && (
              <WorkerView
                api={api}
                selectedWorkerId={role === 'WORKER' ? user.actor_id : selectedWorkerId}
                onSelectWorkerId={setSelectedWorkerId}
                pack={pack}
                isOffline={isOffline}
                onMutated={refreshAll}
                readOnly={workerReadOnly}
                canSelectWorker={role !== 'WORKER'}
              />
            )}

            {activeTab === 'terreno' && dashboard && (
              <FieldOfflineView
                api={api}
                dashboard={dashboard}
                pack={pack}
                isOffline={isOffline}
                simulatedAirplaneMode={simulatedAirplaneMode}
                onToggleAirplaneMode={() => setSimulatedAirplaneMode((prev) => !prev)}
                onSynced={refreshAll}
              />
            )}

            {activeTab === 'future' && <FutureZoneView />}
          </>
        )}
      </main>
    </div>
  );
}

export default App;
