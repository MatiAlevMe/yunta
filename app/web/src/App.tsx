import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  BarChart3,
  ClipboardList,
  Cpu,
  HardHat,
  LogOut,
  MessageSquare,
  ShieldCheck,
  ShieldOff,
  UserRound,
  WifiOff,
} from 'lucide-react';
import { createYuntaApiClient } from './api';
import { ConfirmDialog } from './components/ConfirmDialog';
import { DemoStoryGuide } from './components/DemoStoryGuide';
import { ErrorBanner } from './components/ErrorBanner';
import { LoginPanel } from './components/LoginPanel';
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
import {
  countPendingEvents,
  getOfflineCache,
  purgeUserOfflineData,
  putOfflineCache,
} from './offline/arrivalQueue';
import { ContractorView } from './views/ContractorView';
import { FieldOfflineView } from './views/FieldOfflineView';
import { FutureZoneView } from './views/FutureZoneView';
import { IntelligenceView } from './views/IntelligenceView';
import { LiveChatView } from './views/LiveChatView';
import { SharedPassportView } from './views/SharedPassportView';
import { SimulationView } from './views/SimulationView';
import { TrustProofView } from './views/TrustProofView';
import { WorkerPassportView } from './views/WorkerPassportView';
import { WorkerView } from './views/WorkerView';

type ActiveTab =
  | 'contractor'
  | 'intelligence'
  | 'trust'
  | 'simulation'
  | 'worker'
  | 'chat'
  | 'passport'
  | 'terreno'
  | 'future';

const HTTP_MODE = import.meta.env.VITE_API_MODE === 'http';
const UI_USER_CACHE_KEY = 'yunta_ui_user_v2';
const UI_TAB_CACHE_KEY = 'yunta_ui_tab_v2';

function readCachedJson<T>(key: string): T | null {
  try {
    const raw = window.sessionStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

function writeCachedJson(key: string, value: unknown): void {
  try {
    window.sessionStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Ignorar límites de almacenamiento
  }
}

function clearSessionUiCaches(): void {
  try {
    window.sessionStorage.removeItem(UI_USER_CACHE_KEY);
    window.sessionStorage.removeItem(UI_TAB_CACHE_KEY);
    // Limpiar también claves legadas v1 si existieran
    window.sessionStorage.removeItem('yunta_ui_user_v1');
    window.sessionStorage.removeItem('yunta_ui_dashboard_v1');
    window.sessionStorage.removeItem('yunta_ui_tab_v1');
  } catch {
    // Ignorar errores de sessionStorage
  }
}

function extractSharedPassportToken(): string | null {
  if (typeof window === 'undefined') return null;
  const match = window.location.pathname.match(/^\/passport\/s\/([^/]+)\/?$/);
  return match ? decodeURIComponent(match[1]) : null;
}

const MOCK_USER: AuthUser = {
  username: 'contratista',
  display_name: 'Contratista demo (mock)',
  role: 'CONTRACTOR',
  actor_id: 'C01',
  tenant_id: 'T_DEMO',
  user_id: 'contratista',
};

function defaultTab(role: AuthUser['role']): ActiveTab {
  return role === 'WORKER' ? 'worker' : 'contractor';
}

function allowedTabs(role: AuthUser['role']): ActiveTab[] {
  if (role === 'WORKER') return ['worker', 'chat', 'passport', 'future'];
  if (role === 'REVIEWER') {
    return ['contractor', 'intelligence', 'trust', 'simulation', 'worker', 'chat', 'future'];
  }
  return ['contractor', 'intelligence', 'trust', 'simulation', 'worker', 'chat', 'terreno', 'future'];
}

export function App() {
  const api = useMemo(() => createYuntaApiClient(), []);
  const [sharedToken, setSharedToken] = useState<string | null>(() => extractSharedPassportToken());
  const [user, setUser] = useState<AuthUser | null>(HTTP_MODE ? null : MOCK_USER);
  const [authLoading, setAuthLoading] = useState<boolean>(HTTP_MODE && !extractSharedPassportToken());
  const [loginBusy, setLoginBusy] = useState<boolean>(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [authNotice, setAuthNotice] = useState<string | null>(null);
  const [logoutPendingCount, setLogoutPendingCount] = useState<number | null>(null);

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
    const onPopState = () => setSharedToken(extractSharedPassportToken());
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    window.addEventListener('popstate', onPopState);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
      window.removeEventListener('popstate', onPopState);
    };
  }, []);

  // Restaura la sesión desde la cookie HttpOnly; el navegador no guarda el token en JS.
  useEffect(() => {
    if (sharedToken) {
      setAuthLoading(false);
      return;
    }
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
          tenant_id: me.tenant_id,
          user_id: me.user_id ?? me.username ?? me.actor_id,
        };
        writeCachedJson(UI_USER_CACHE_KEY, restored);
        setUser(restored);
        const savedTab = readCachedJson<ActiveTab>(UI_TAB_CACHE_KEY);
        setActiveTab(
          savedTab && allowedTabs(restored.role).includes(savedTab)
            ? savedTab
            : defaultTab(restored.role),
        );
        setSelectedWorkerId(restored.role === 'WORKER' ? restored.actor_id : 'W03');
      })
      .catch(async (err) => {
        if (cancelled) return;
        const isAuthFailure =
          err instanceof YuntaApiError && (err.status === 401 || err.status === 403);
        if (isAuthFailure) {
          const prev = readCachedJson<AuthUser>(UI_USER_CACHE_KEY);
          if (prev) {
            await purgeUserOfflineData(prev.tenant_id ?? 'T_DEMO', prev.user_id ?? prev.username, {
              includeQueue: false,
            });
          }
          clearSessionUiCaches();
          setUser(null);
          return;
        }
        // Error de red (modo offline real tras reload con Service Worker): conservar perfil UI no secreto + caché IndexedDB aislado
        const cachedUser = readCachedJson<AuthUser>(UI_USER_CACHE_KEY);
        const cachedTab = readCachedJson<ActiveTab>(UI_TAB_CACHE_KEY);
        if (cachedUser) {
          setUser(cachedUser);
          if (cachedUser.role !== 'WORKER') {
            const cachedDash = await getOfflineCache<DashboardSnapshot>(
              cachedUser.tenant_id ?? 'T_DEMO',
              cachedUser.user_id ?? cachedUser.username,
              'dashboard',
            );
            if (cachedDash) setDashboard(cachedDash.data);
          }
          if (cachedTab && allowedTabs(cachedUser.role).includes(cachedTab)) {
            setActiveTab(cachedTab);
          } else {
            setActiveTab(cachedUser.role === 'CONTRACTOR' ? 'terreno' : defaultTab(cachedUser.role));
          }
          setSelectedWorkerId(cachedUser.role === 'WORKER' ? cachedUser.actor_id : 'W03');
          return;
        }
        setUser(null);
      })
      .finally(() => {
        if (!cancelled) setAuthLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [api, sharedToken]);

  const refreshAll = useCallback(async () => {
    if (!user || sharedToken) {
      setLoading(false);
      return;
    }
    setError(null);
    setLoading(true);
    const tenantKey = user.tenant_id ?? 'T_DEMO';
    const userKey = user.user_id ?? user.username ?? user.actor_id;
    try {
      if (user.role === 'WORKER') {
        const caps = await api.getCapabilities();
        setCapabilities(caps);
      } else {
        const [dash, caps] = await Promise.all([
          api.getDashboard(DEMO_DATE),
          api.getCapabilities(),
        ]);
        setDashboard(dash);
        await putOfflineCache(tenantKey, userKey, 'dashboard', dash.demo_run_id, dash);
        setCapabilities(caps);
      }
    } catch (err) {
      if (err instanceof YuntaApiError) {
        if (err.status === 401 || err.status === 403) {
          await purgeUserOfflineData(tenantKey, userKey, { includeQueue: false });
          clearSessionUiCaches();
          setUser(HTTP_MODE ? null : MOCK_USER);
          if (err.status === 401) {
            setAuthNotice('Sesión expirada. Si tenías capturas pendientes en Terreno, siguen seguras en IndexedDB.');
          }
        }
        setError(err.detail);
      } else {
        const cachedDash =
          user.role !== 'WORKER'
            ? await getOfflineCache<DashboardSnapshot>(tenantKey, userKey, 'dashboard')
            : null;
        if (cachedDash) {
          setDashboard(cachedDash.data);
        } else {
          setError('No se pudo cargar el estado inicial.');
        }
      }
    } finally {
      setLoading(false);
    }
  }, [api, sharedToken, user]);

  useEffect(() => {
    if (user && !sharedToken) void refreshAll();
    else setLoading(false);
  }, [user, sharedToken, refreshAll]);

  useEffect(() => {
    if (!user) return;
    if (!allowedTabs(user.role).includes(activeTab)) {
      setActiveTab(defaultTab(user.role));
    } else {
      writeCachedJson(UI_TAB_CACHE_KEY, activeTab);
    }
  }, [user, activeTab]);

  const handleLogin = async (username: string, password: string) => {
    setLoginBusy(true);
    setAuthError(null);
    setAuthNotice(null);
    try {
      const session = await api.login(username, password);
      let hydrated: AuthUser = { ...session.user };
      if (HTTP_MODE) {
        try {
          const me = await api.me();
          hydrated = {
            ...session.user,
            tenant_id: me.tenant_id,
            user_id: me.user_id ?? me.username ?? me.actor_id,
          };
        } catch {
          // Mantener datos base si /me falla transitoriamente
        }
      }
      writeCachedJson(UI_USER_CACHE_KEY, hydrated);
      setUser(hydrated);
      setActiveTab(defaultTab(hydrated.role));
      setSelectedWorkerId(hydrated.role === 'WORKER' ? hydrated.actor_id : 'W03');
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

  const executeSecureLogout = async () => {
    const tenantKey = user?.tenant_id ?? 'T_DEMO';
    const userKey = user?.user_id ?? user?.username ?? user?.actor_id ?? '';
    try {
      await api.logout();
    } catch {
      // Continuar limpieza local incluso si el logout HTTP falla por red
    } finally {
      if (userKey) {
        await purgeUserOfflineData(tenantKey, userKey, { includeQueue: true });
      }
      clearSessionUiCaches();
      setLogoutPendingCount(null);
      setUser(HTTP_MODE ? null : MOCK_USER);
      setDashboard(null);
      setCapabilities(null);
      setError(null);
      setAuthError(null);
      setAuthNotice('Sesión cerrada y caché local del usuario purgada de este navegador.');
      setActiveTab('contractor');
    }
  };

  const handleLogoutClick = async () => {
    if (user) {
      const pending = await countPendingEvents(
        user.tenant_id ?? 'T_DEMO',
        user.user_id ?? user.username ?? user.actor_id,
      );
      if (pending > 0) {
        setLogoutPendingCount(pending);
        return;
      }
    }
    await executeSecureLogout();
  };

  const handleSessionExpiredFromOffline = (message: string) => {
    clearSessionUiCaches();
    setUser(HTTP_MODE ? null : MOCK_USER);
    setAuthNotice(message);
  };

  // Ruta SPA pública de Pasaporte compartido sin sesión (/passport/s/{token})
  if (sharedToken) {
    return (
      <SharedPassportView
        api={api}
        token={sharedToken}
        onExit={() => {
          window.history.pushState({}, '', '/');
          setSharedToken(null);
        }}
      />
    );
  }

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

  if (!user) {
    return <LoginPanel onSubmit={handleLogin} busy={loginBusy} error={authError} notice={authNotice} />;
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
                Coordinación de cuadrillas · Operación real HTTP
              </span>
            </div>
            <p className="text-xs text-slate-600">
              Sesión demo (ADR 0006) · Tenant <code>{user.tenant_id ?? 'T_DEMO'}</code>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-bold text-slate-900">
              <UserRound className="h-4 w-4" aria-hidden="true" />
              {user.display_name} · {user.role} · {user.actor_id}
            </span>
            <button
              type="button"
              onClick={() => void handleLogoutClick()}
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

            {canSeeContractor && (
              <>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'intelligence'}
                  onClick={() => setActiveTab('intelligence')}
                  className={`inline-flex items-center gap-1.5 rounded-md px-3 py-2 text-xs font-bold transition ${
                    activeTab === 'intelligence'
                      ? 'bg-emerald-800 text-white'
                      : 'border border-slate-300 bg-white text-slate-900 hover:bg-slate-100'
                  }`}
                >
                  <Cpu className="h-4 w-4" aria-hidden="true" />
                  Inteligencia
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'trust'}
                  onClick={() => setActiveTab('trust')}
                  className={`inline-flex items-center gap-1.5 rounded-md px-3 py-2 text-xs font-bold transition ${
                    activeTab === 'trust'
                      ? 'bg-blue-800 text-white'
                      : 'border border-slate-300 bg-white text-slate-900 hover:bg-slate-100'
                  }`}
                >
                  <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                  Confianza
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'simulation'}
                  onClick={() => setActiveTab('simulation')}
                  className={`inline-flex items-center gap-1.5 rounded-md px-3 py-2 text-xs font-bold transition ${
                    activeTab === 'simulation'
                      ? 'bg-amber-700 text-white'
                      : 'border border-slate-300 bg-white text-slate-900 hover:bg-slate-100'
                  }`}
                >
                  <BarChart3 className="h-4 w-4" aria-hidden="true" />
                  Simulación F15
                </button>
              </>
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

            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'chat'}
              onClick={() => setActiveTab('chat')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-2 text-xs font-bold transition ${
                activeTab === 'chat'
                  ? 'bg-emerald-800 text-white'
                  : 'border border-slate-300 bg-white text-slate-900 hover:bg-slate-100'
              }`}
            >
              <MessageSquare className="h-4 w-4" aria-hidden="true" />
              Chat en vivo
            </button>

            {role === 'WORKER' && (
              <button
                type="button"
                role="tab"
                aria-selected={activeTab === 'passport'}
                onClick={() => setActiveTab('passport')}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-2 text-xs font-bold transition ${
                  activeTab === 'passport'
                    ? 'bg-emerald-800 text-white'
                    : 'border border-slate-300 bg-white text-slate-900 hover:bg-slate-100'
                }`}
              >
                <UserRound className="h-4 w-4" aria-hidden="true" />
                Pasaporte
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
        {canSeeContractor && <DemoStoryGuide onNavigate={setActiveTab} />}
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
                onNavigateTab={setActiveTab}
                readOnly={!canContract}
              />
            )}

            {activeTab === 'intelligence' && dashboard && (
              <IntelligenceView
                api={api}
                dashboard={dashboard}
                isOffline={isOffline}
                onMutated={refreshAll}
              />
            )}

            {activeTab === 'trust' && dashboard && (
              <TrustProofView api={api} dashboard={dashboard} isOffline={isOffline} />
            )}

            {activeTab === 'simulation' && <SimulationView api={api} isOffline={isOffline} />}

            {activeTab === 'worker' && (
              <WorkerView
                api={api}
                user={user}
                selectedWorkerId={role === 'WORKER' ? user.actor_id : selectedWorkerId}
                onSelectWorkerId={setSelectedWorkerId}
                pack={pack}
                isOffline={isOffline}
                onMutated={refreshAll}
                readOnly={workerReadOnly}
                canSelectWorker={role !== 'WORKER'}
              />
            )}

            {activeTab === 'chat' && role && (
              <LiveChatView
                api={api}
                role={role}
                actorId={user.actor_id}
                selectedWorkerId={selectedWorkerId}
                onSelectWorkerId={setSelectedWorkerId}
                isOffline={isOffline}
                onMutated={refreshAll}
                readOnly={role === 'REVIEWER'}
              />
            )}

            {activeTab === 'passport' && role === 'WORKER' && (
              <WorkerPassportView
                api={api}
                workerId={user.actor_id}
                isOffline={isOffline}
                opportunities={
                  <WorkerView
                    api={api}
                    user={user}
                    selectedWorkerId={user.actor_id}
                    onSelectWorkerId={setSelectedWorkerId}
                    pack={pack}
                    isOffline={isOffline}
                    onMutated={refreshAll}
                    readOnly={false}
                    canSelectWorker={false}
                  />
                }
              />
            )}

            {activeTab === 'terreno' && dashboard && (
              <FieldOfflineView
                api={api}
                user={user}
                dashboard={dashboard}
                pack={pack}
                isOffline={isOffline}
                simulatedAirplaneMode={simulatedAirplaneMode}
                onToggleAirplaneMode={() => setSimulatedAirplaneMode((prev) => !prev)}
                onSessionExpired={handleSessionExpiredFromOffline}
                onSynced={refreshAll}
              />
            )}

            {activeTab === 'future' && <FutureZoneView />}
          </>
        )}
      </main>

      <ConfirmDialog
        open={logoutPendingCount !== null}
        title="Tienes capturas offline sin sincronizar"
        description={
          <p>
            Hay <strong>{logoutPendingCount ?? 0}</strong> evento(s) pendientes en IndexedDB para esta
            sesión. Cerrar sesión purgará la caché y la cola local de este usuario en el navegador para
            evitar fugas entre cuentas. ¿Deseas salir de todas formas?
          </p>
        }
        confirmLabel="Salir y purgar caché local"
        confirmTone="danger"
        onCancel={() => setLogoutPendingCount(null)}
        onConfirm={() => void executeSecureLogout()}
      />
    </div>
  );
}

export default App;
