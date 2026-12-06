import { useCallback, useEffect, useMemo, useState } from 'react';
import { ClipboardList, HardHat, KeyRound, ShieldOff, WifiOff } from 'lucide-react';
import { createYuntaApiClient } from './api';
import { DemoAccessPanel } from './components/DemoAccessPanel';
import { ErrorBanner } from './components/ErrorBanner';
import { ProvenanceBanner } from './components/ProvenanceBanner';
import { COUNTRY_PACKS } from './contracts/formatters';
import {
  YuntaApiError,
  type ApiErrorDetail,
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
const CONTRACTOR_ACCESS_KEY = 'yunta.demo.contractor';
const WORKER_ACCESS_KEY = 'yunta.demo.worker';

function readSessionValue(key: string): string {
  try {
    return window.sessionStorage.getItem(key) ?? '';
  } catch {
    return '';
  }
}

export function App() {
  const [contractorAccess, setContractorAccess] = useState(() =>
    readSessionValue(CONTRACTOR_ACCESS_KEY),
  );
  const [workerAccess, setWorkerAccess] = useState(() =>
    readSessionValue(WORKER_ACCESS_KEY),
  );
  const [showAccessPanel, setShowAccessPanel] = useState(
    HTTP_MODE && !readSessionValue(CONTRACTOR_ACCESS_KEY),
  );
  const api = useMemo(
    () => createYuntaApiClient(contractorAccess, workerAccess),
    [contractorAccess, workerAccess],
  );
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
  const [loading, setLoading] = useState<boolean>(true);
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

  const refreshAll = useCallback(async () => {
    if (HTTP_MODE && !contractorAccess) {
      setLoading(false);
      return;
    }
    setError(null);
    try {
      const [dash, caps] = await Promise.all([
        api.getDashboard(DEMO_DATE),
        api.getCapabilities(),
      ]);
      setDashboard(dash);
      setCapabilities(caps);
    } catch (err) {
      if (err instanceof YuntaApiError) {
        setError(err.detail);
      } else {
        setError('No se pudo cargar el estado inicial.');
      }
    } finally {
      setLoading(false);
    }
  }, [api, contractorAccess]);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  const pack = COUNTRY_PACKS[countryPackId];

  const handleOpenWorker = (workerId: string) => {
    setSelectedWorkerId(workerId);
    setActiveTab('worker');
  };

  const handleAccessSubmit = (contractor: string, worker: string) => {
    setContractorAccess(contractor);
    setWorkerAccess(worker);
    try {
      window.sessionStorage.setItem(CONTRACTOR_ACCESS_KEY, contractor);
      window.sessionStorage.setItem(WORKER_ACCESS_KEY, worker);
    } catch {
      // sessionStorage puede estar bloqueado; la sesión sigue en memoria.
    }
    setShowAccessPanel(false);
  };

  if (showAccessPanel || (HTTP_MODE && !contractorAccess)) {
    return (
      <DemoAccessPanel
        contractorAccess={contractorAccess}
        workerAccess={workerAccess}
        onSubmit={handleAccessSubmit}
        onCancel={contractorAccess ? () => setShowAccessPanel(false) : undefined}
      />
    );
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
              Acceso demo simulado (D16) · Sin autenticación real de producción
            </p>
          </div>

          {HTTP_MODE && (
            <button
              type="button"
              onClick={() => setShowAccessPanel(true)}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-100"
            >
              <KeyRound className="h-4 w-4" aria-hidden="true" />
              Acceso demo
            </button>
          )}

          <nav aria-label="Vistas del prototipo" className="flex flex-wrap gap-1.5" role="tablist">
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
              Trabajador ({selectedWorkerId})
            </button>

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

        {loading && !dashboard ? (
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
              />
            )}

            {activeTab === 'worker' && (
              <WorkerView
                api={api}
                selectedWorkerId={selectedWorkerId}
                onSelectWorkerId={setSelectedWorkerId}
                pack={pack}
                isOffline={isOffline}
                onMutated={refreshAll}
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
