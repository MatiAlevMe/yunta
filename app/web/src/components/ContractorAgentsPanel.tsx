import { useEffect, useState, type FormEvent } from 'react';
import { Download, Pencil, PlusCircle, Play, Search, UserPlus, Users } from 'lucide-react';
import type { YuntaApiClient } from '../api';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type FaenaDetail,
  type FilterParseResponse,
  type WorkerDirectoryItem,
} from '../contracts/types';

interface ContractorAgentsPanelProps {
  api: YuntaApiClient;
  selectedFaena: FaenaDetail | null;
  isOffline: boolean;
  onRefresh: () => Promise<void>;
  onNotify: (msg: string) => void;
  onError: (err: ApiErrorDetail | string) => void;
}

export function ContractorAgentsPanel({
  api,
  selectedFaena,
  isOffline,
  onRefresh,
  onNotify,
  onError,
}: ContractorAgentsPanelProps) {
  const [nlQuery, setNlQuery] = useState('Necesito 3 trabajadores para poda con bus mañana a $25000');
  const [filterResult, setFilterResult] = useState<FilterParseResponse | null>(null);
  const [workers, setWorkers] = useState<WorkerDirectoryItem[] | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [showEditFaena, setShowEditFaena] = useState(false);
  const [showCreateWorker, setShowCreateWorker] = useState(false);

  const [newTitle, setNewTitle] = useState('Faena C — Poda en Vivo');
  const [newZone, setNewZone] = useState('Curicó Sur');
  const [newSkill, setNewSkill] = useState('PODA');
  const [newCapacity, setNewCapacity] = useState(3);
  const [newWage, setNewWage] = useState(25000);
  const [newPayUnit, setNewPayUnit] = useState<'JORNADA' | 'HORA' | 'TRATO'>('JORNADA');
  const [editTitle, setEditTitle] = useState('');
  const [editZone, setEditZone] = useState('');
  const [editCapacity, setEditCapacity] = useState(2);
  const [editWage, setEditWage] = useState(25000);

  const [workerAlias, setWorkerAlias] = useState('');
  const [workerLang, setWorkerLang] = useState<'es' | 'ht'>('es');
  const [workerSkills, setWorkerSkills] = useState('cosecha');
  const [workerTransport, setWorkerTransport] = useState<'BUS' | 'SELF'>('BUS');
  const [workerOptIn, setWorkerOptIn] = useState(true);
  const [autoOfferOnCreate, setAutoOfferOnCreate] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    if (!selectedFaena) return;
    setEditTitle(selectedFaena.title);
    setEditZone(selectedFaena.location_label);
    setEditCapacity(selectedFaena.capacity);
    setEditWage(selectedFaena.declared_pay_minor);
  }, [selectedFaena]);

  const runSafe = async (key: string, fn: () => Promise<void>) => {
    if (isOffline) {
      onError('Sin conexión: esta acción requiere HTTP con el servidor.');
      return;
    }
    setBusy(key);
    try {
      await fn();
    } catch (err) {
      onError(err instanceof YuntaApiError ? err.detail : 'Operación no completada.');
    } finally {
      setBusy(null);
    }
  };

  const handleSmartFilter = (e: FormEvent) => {
    e.preventDefault();
    void runSafe('filter', async () => {
      const res = await api.parseFilterQuery(nlQuery, 'es');
      setFilterResult(res);
    });
  };

  const handleBatchOffer = () =>
    runSafe('batch', async () => {
      if (!selectedFaena) return;
      const res = await api.offerBatchFifo(
        selectedFaena.id,
        undefined,
        selectedFaena.available_count || 3,
      );
      await onRefresh();
      onNotify(
        `Lote FIFO (${selectedFaena.id}): ${res.dispatched.length} oferta(s) enviada(s), ${res.skipped.length} omitida(s).`,
      );
    });

  const handleCreateFaena = (e: FormEvent) => {
    e.preventDefault();
    void runSafe('create-faena', async () => {
      const start = new Date(Date.now() + 36 * 3600 * 1000);
      const end = new Date(start.getTime() + 8 * 3600 * 1000);
      const created = await api.createAndPublishFaena({
        title: newTitle.trim(),
        location_label: newZone.trim(),
        start_at: start.toISOString(),
        end_at: end.toISOString(),
        timezone: 'America/Santiago',
        capacity: Math.max(1, newCapacity),
        currency: 'CLP',
        declared_pay_minor: Math.max(1000, newWage),
        pay_unit: newPayUnit,
        required_skills: newSkill
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
      });
      let dispatchedCount = 0;
      if (autoOfferOnCreate) {
        try {
          const batchRes = await api.offerBatchFifo(
            created.id,
            undefined,
            Math.max(created.capacity, 5),
          );
          dispatchedCount = batchRes.dispatched.length;
        } catch {
          // Si ningún trabajador cumple filtros duros, la faena sigue publicada y abierta.
        }
      }
      await onRefresh();
      setShowCreate(false);
      onNotify(
        autoOfferOnCreate
          ? `Faena ${created.id} publicada (${created.capacity} cupos) · ${dispatchedCount} oferta(s) enviadas en vivo.`
          : `Faena ${created.id} creada y publicada con ${created.capacity} cupos.`,
      );
    });
  };

  const handleLoadWorkers = () =>
    runSafe('workers', async () => {
      const res = await api.listWorkers();
      setWorkers(res.workers);
    });

  const handleEditFaena = (e: FormEvent) => {
    e.preventDefault();
    if (!selectedFaena) return;
    void runSafe('edit-faena', async () => {
      const updated = await api.updateFaena(selectedFaena.id, {
        expected_version: selectedFaena.version,
        title: editTitle.trim(),
        location_label: editZone.trim(),
        capacity: Math.max(1, editCapacity),
        declared_pay_minor: Math.max(1000, editWage),
      });
      await onRefresh();
      setShowEditFaena(false);
      onNotify(`Faena ${updated.id} actualizada (v${updated.version}, ${updated.capacity} cupos).`);
    });
  };

  const handleCreateWorker = (e: FormEvent) => {
    e.preventDefault();
    if (!workerAlias.trim()) return;
    void runSafe('create-worker', async () => {
      const created = await api.createWorker({
        alias: workerAlias.trim(),
        language: workerLang,
        skills: workerSkills
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        transport_preferences: [workerTransport],
        opt_in: workerOptIn,
      });
      const res = await api.listWorkers();
      setWorkers(res.workers);
      setWorkerAlias('');
      setShowCreateWorker(false);
      await onRefresh();
      onNotify(`Trabajador ${created.id} (${created.alias}) registrado en el tenant.`);
    });
  };

  const handleDownloadCsv = () =>
    runSafe('csv', async () => {
      if (!selectedFaena) return;
      await api.downloadRosterCsv(selectedFaena.id);
      onNotify(
        `CSV roster-${selectedFaena.id}.csv descargado (listado operacional F12 — no equivale a contrato ni formalización legal).`,
      );
    });

  const handleRunCycle = () =>
    runSafe('jobs', async () => {
      const res = await api.runJobsCycle();
      await onRefresh();
      onNotify(
        `Ciclo mantenimiento: ${res.expired_offers} expiradas · ${res.faenas_checked} faenas revisadas · outbox enviado=${res.outbox.sent ?? 0}.`,
      );
    });

  return (
    <section className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-extrabold text-slate-950">
          Operación inteligente: Smart Filter (F04), Faenas, CSV y mantenimiento autónomo
        </h2>
        <div className="flex flex-wrap gap-2 text-xs">
          <button
            type="button"
            onClick={() => setShowCreate((prev) => !prev)}
            className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-bold text-slate-900 hover:bg-slate-100"
          >
            <PlusCircle className="h-3.5 w-3.5" aria-hidden="true" />
            {showCreate ? 'Ocultar nueva' : 'Nueva faena'}
          </button>
          <button
            type="button"
            disabled={!selectedFaena}
            onClick={() => setShowEditFaena((prev) => !prev)}
            className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-bold text-slate-900 hover:bg-slate-100 disabled:opacity-40"
          >
            <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
            Editar faena ({selectedFaena?.code ?? '-'})
          </button>
          <button
            type="button"
            onClick={() => setShowCreateWorker((prev) => !prev)}
            className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-bold text-slate-900 hover:bg-slate-100"
          >
            <UserPlus className="h-3.5 w-3.5" aria-hidden="true" />
            Registrar trabajador
          </button>
          <button
            type="button"
            disabled={!selectedFaena || busy !== null}
            onClick={() => void handleDownloadCsv()}
            title="Listado operacional CSV (F12): no equivale a contrato ni formalización"
            className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-bold text-slate-900 hover:bg-slate-100 disabled:opacity-40"
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            Descargar listado operacional (CSV)
          </button>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => void handleRunCycle()}
            className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-bold text-slate-900 hover:bg-slate-100 disabled:opacity-40"
          >
            <Play className="h-3.5 w-3.5" aria-hidden="true" />
            Ejecutar ciclo recovery/outbox
          </button>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => void handleLoadWorkers()}
            className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-bold text-slate-900 hover:bg-slate-100 disabled:opacity-40"
          >
            <Users className="h-3.5 w-3.5" aria-hidden="true" />
            Directorio trabajadores
          </button>
        </div>
      </div>

      {showCreate && (
        <form
          onSubmit={handleCreateFaena}
          className="grid gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs sm:grid-cols-3"
        >
          <label className="block">
            <span className="font-bold text-slate-800">Título faena</span>
            <input
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              required
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            />
          </label>
          <label className="block">
            <span className="font-bold text-slate-800">Unidad de pago</span>
            <select
              value={newPayUnit}
              onChange={(e) => setNewPayUnit(e.target.value as 'JORNADA' | 'HORA' | 'TRATO')}
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            >
              <option value="JORNADA">Por jornada</option>
              <option value="HORA">Por hora</option>
              <option value="TRATO">Por trato</option>
            </select>
          </label>
          <label className="block">
            <span className="font-bold text-slate-800">Zona general</span>
            <input
              value={newZone}
              onChange={(e) => setNewZone(e.target.value)}
              required
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            />
          </label>
          <label className="block">
            <span className="font-bold text-slate-800">Habilidades (coma)</span>
            <input
              value={newSkill}
              onChange={(e) => setNewSkill(e.target.value)}
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            />
          </label>
          <label className="block">
            <span className="font-bold text-slate-800">Cupos</span>
            <input
              type="number"
              min={1}
              max={50}
              value={newCapacity}
              onChange={(e) => setNewCapacity(Number(e.target.value) || 1)}
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            />
          </label>
          <label className="block">
            <span className="font-bold text-slate-800">Pago declarado (CLP)</span>
            <div className="mt-1 flex gap-2">
              <input
                type="number"
                min={1000}
                value={newWage}
                onChange={(e) => setNewWage(Number(e.target.value) || 1000)}
                className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
              />
              <button
                type="submit"
                disabled={busy !== null}
                className="rounded bg-slate-900 px-3 py-1.5 font-bold text-white hover:bg-slate-800"
              >
                Publicar
              </button>
            </div>
          </label>
          <label className="sm:col-span-3 flex items-center gap-2 rounded border border-emerald-200 bg-emerald-50 px-2.5 py-2 text-xs font-semibold text-emerald-950">
            <input
              type="checkbox"
              checked={autoOfferOnCreate}
              onChange={(e) => setAutoOfferOnCreate(e.target.checked)}
            />
            <span>
              Convocar automáticamente a trabajadores compatibles (lote FIFO) al publicar para que aparezca en vivo en su perfil y chat.
            </span>
          </label>
        </form>
      )}

      {showEditFaena && selectedFaena && (
        <form
          onSubmit={handleEditFaena}
          className="grid gap-3 rounded-lg border border-blue-200 bg-blue-50 p-3 text-xs sm:grid-cols-4"
        >
          <label className="block sm:col-span-2">
            <span className="font-bold text-slate-800">Editar título ({selectedFaena.id} · v{selectedFaena.version})</span>
            <input
              value={editTitle}
              onChange={(e) => setEditTitle(e.target.value)}
              required
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            />
          </label>
          <label className="block">
            <span className="font-bold text-slate-800">Zona</span>
            <input
              value={editZone}
              onChange={(e) => setEditZone(e.target.value)}
              required
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            />
          </label>
          <label className="block">
            <span className="font-bold text-slate-800">Cupos</span>
            <input
              type="number"
              min={1}
              max={100}
              value={editCapacity}
              onChange={(e) => setEditCapacity(Number(e.target.value) || 1)}
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            />
          </label>
          <label className="block sm:col-span-2">
            <span className="font-bold text-slate-800">Pago declarado (CLP)</span>
            <input
              type="number"
              min={1000}
              value={editWage}
              onChange={(e) => setEditWage(Number(e.target.value) || 1000)}
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            />
          </label>
          <div className="flex items-end gap-2 sm:col-span-2">
            <button
              type="submit"
              disabled={busy !== null}
              className="rounded bg-blue-800 px-3 py-1.5 font-bold text-white hover:bg-blue-900"
            >
              Guardar cambios de faena
            </button>
            <button
              type="button"
              onClick={() => setShowEditFaena(false)}
              className="rounded border border-slate-300 bg-white px-3 py-1.5 font-semibold text-slate-800"
            >
              Cancelar
            </button>
          </div>
        </form>
      )}

      {showCreateWorker && (
        <form
          onSubmit={handleCreateWorker}
          className="grid gap-3 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs sm:grid-cols-4"
        >
          <label className="block">
            <span className="font-bold text-slate-800">Alias sintético / operacional</span>
            <input
              value={workerAlias}
              onChange={(e) => setWorkerAlias(e.target.value)}
              placeholder="Ej: Trabajador W11"
              required
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            />
          </label>
          <label className="block">
            <span className="font-bold text-slate-800">Idioma comunicación</span>
            <select
              value={workerLang}
              onChange={(e) => setWorkerLang(e.target.value as 'es' | 'ht')}
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            >
              <option value="es">Español (es)</option>
              <option value="ht">Kreyòl (ht)</option>
            </select>
          </label>
          <label className="block">
            <span className="font-bold text-slate-800">Habilidades (coma)</span>
            <input
              value={workerSkills}
              onChange={(e) => setWorkerSkills(e.target.value)}
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            />
          </label>
          <label className="block">
            <span className="font-bold text-slate-800">Transporte</span>
            <select
              value={workerTransport}
              onChange={(e) => setWorkerTransport(e.target.value as 'BUS' | 'SELF')}
              className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
            >
              <option value="BUS">Bus</option>
              <option value="SELF">Propio (SELF)</option>
            </select>
          </label>
          <label className="flex items-center gap-2 font-semibold text-slate-900 sm:col-span-2">
            <input
              type="checkbox"
              checked={workerOptIn}
              onChange={(e) => setWorkerOptIn(e.target.checked)}
            />
            Consentimiento de contacto operacional (opt-in)
          </label>
          <div className="flex items-end gap-2 sm:col-span-2">
            <button
              type="submit"
              disabled={busy !== null}
              className="rounded bg-emerald-800 px-3 py-1.5 font-bold text-white hover:bg-emerald-900"
            >
              Crear trabajador en backend
            </button>
            <button
              type="button"
              onClick={() => setShowCreateWorker(false)}
              className="rounded border border-slate-300 bg-white px-3 py-1.5 font-semibold text-slate-800"
            >
              Cancelar
            </button>
          </div>
        </form>
      )}

      {/* Smart Filter NL */}
      <form onSubmit={handleSmartFilter} className="flex flex-wrap gap-2 text-xs">
        <input
          value={nlQuery}
          onChange={(e) => setNlQuery(e.target.value)}
          aria-label="Describir necesidad de cuadrilla en lenguaje natural"
          placeholder="Ej: Necesito 3 personas para cosecha en Curicó con bus a $25.000"
          className="min-w-64 flex-1 rounded-md border border-slate-300 px-3 py-2 text-xs text-slate-950"
        />
        <button
          type="submit"
          disabled={busy !== null}
          className="inline-flex items-center gap-1.5 rounded-md bg-blue-700 px-3 py-2 font-bold text-white hover:bg-blue-800 disabled:opacity-40"
        >
          <Search className="h-3.5 w-3.5" aria-hidden="true" />
          Analizar con Smart Filter
        </button>
        <button
          type="button"
          disabled={!selectedFaena || busy !== null}
          onClick={() => void handleBatchOffer()}
          className="rounded-md bg-slate-900 px-3 py-2 font-bold text-white hover:bg-slate-800 disabled:opacity-40"
        >
          Convocar lote FIFO compatible
        </button>
      </form>

      {filterResult && (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2 font-bold text-slate-900">
            <span>
              Condiciones extraídas ({filterResult.extraction_mode}): habilidades [
              {filterResult.extracted.required_skills.join(', ') || 'ninguna'}] · cupos:{' '}
              {filterResult.extracted.capacity ?? 'sin definir'} · pago:{' '}
              {filterResult.extracted.wage_clp ? `$${filterResult.extracted.wage_clp}` : 'sin definir'}
            </span>
            <span className="text-emerald-800">{filterResult.eligible_count} compatibles</span>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => {
                if (filterResult.extracted.required_skills.length > 0) {
                  setNewSkill(filterResult.extracted.required_skills.join(', '));
                }
                if (filterResult.extracted.capacity) {
                  setNewCapacity(filterResult.extracted.capacity);
                }
                if (filterResult.extracted.wage_clp) {
                  setNewWage(filterResult.extracted.wage_clp);
                }
                if (filterResult.extracted.location_hint) {
                  setNewZone(filterResult.extracted.location_hint);
                }
                setShowCreate(true);
              }}
              className="rounded border border-blue-400 bg-blue-50 px-2.5 py-1 font-bold text-blue-950 hover:bg-blue-100"
            >
              Prellenar Crear Faena
            </button>
          </div>
          {filterResult.warnings.length > 0 && (
            <p className="text-amber-900">Alertas: {filterResult.warnings.join(' · ')}</p>
          )}
          <div className="flex flex-wrap gap-1.5">
            {filterResult.ranked_workers.slice(0, 6).map((w) => (
              <span
                key={w.worker_id}
                className={`rounded border px-2 py-0.5 font-semibold ${
                  w.eligible
                    ? 'border-emerald-300 bg-emerald-50 text-emerald-900'
                    : 'border-slate-300 bg-white text-slate-600'
                }`}
              >
                {w.worker_id} ({w.matched_skills.join(', ') || w.compatibility_status})
              </span>
            ))}
          </div>
        </div>
      )}

      {workers && (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
          <p className="font-bold text-slate-900">Trabajadores activos en tenant ({workers.length})</p>
          <div className="mt-2 grid gap-2 sm:grid-cols-3">
            {workers.map((w) => (
              <div key={w.id} className="rounded border border-slate-200 bg-white p-2">
                <span className="font-bold">{w.id}</span> ({w.language} · v{w.profile_version})
                <p className="text-[11px] text-slate-600">
                  Habilidades: {w.skills_declared.join(', ') || '—'} · Transporte:{' '}
                  {w.transport_preferences.join(', ') || '—'}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
