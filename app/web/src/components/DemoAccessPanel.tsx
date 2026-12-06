import { FormEvent, useState } from 'react';
import { KeyRound, LogIn, X } from 'lucide-react';

interface DemoAccessPanelProps {
  contractorAccess: string;
  workerAccess: string;
  onSubmit: (contractorAccess: string, workerAccess: string) => void;
  onCancel?: () => void;
}

export function DemoAccessPanel({
  contractorAccess,
  workerAccess,
  onSubmit,
  onCancel,
}: DemoAccessPanelProps) {
  const [contractor, setContractor] = useState(contractorAccess);
  const [worker, setWorker] = useState(workerAccess);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSubmit(contractor.trim(), worker.trim());
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 px-4 py-10">
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-xl rounded-2xl border border-slate-300 bg-white p-6 shadow-sm"
      >
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="rounded-lg bg-slate-900 p-2 text-white">
              <KeyRound className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h1 className="text-xl font-extrabold text-slate-950">Acceso a la demo HTTP</h1>
              <p className="mt-1 text-sm text-slate-600">
                La API exige <code>X-Demo-Access</code>. Los códigos se derivan del secreto
                <code> DEMO_ACCESS_CODE</code> del entorno; no son credenciales de producción.
              </p>
            </div>
          </div>
          {onCancel && (
            <button
              type="button"
              onClick={onCancel}
              aria-label="Cerrar acceso demo"
              className="rounded-md border border-slate-300 bg-white p-2 text-slate-700 hover:bg-slate-100"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          )}
        </div>

        <div className="mt-6 space-y-4">
          <label className="block">
            <span className="text-sm font-bold text-slate-900">
              Código del contratista (lectura)
            </span>
            <input
              type="password"
              autoComplete="off"
              value={contractor}
              onChange={(event) => setContractor(event.target.value)}
              placeholder="<secreto>-C"
              className="mt-1 w-full rounded-md border border-slate-400 px-3 py-2 text-sm text-slate-950"
              required
            />
            <span className="mt-1 block text-xs text-slate-500">
              Habilita panel, faenas, capacidades y lectura de cualquier trabajador del tenant.
            </span>
          </label>

          <label className="block">
            <span className="text-sm font-bold text-slate-900">
              Código del trabajador (acciones)
            </span>
            <input
              type="password"
              autoComplete="off"
              value={worker}
              onChange={(event) => setWorker(event.target.value)}
              placeholder="<secreto>-W03"
              className="mt-1 w-full rounded-md border border-slate-400 px-3 py-2 text-sm text-slate-950"
            />
            <span className="mt-1 block text-xs text-slate-500">
              Solo se usa para aceptar, rechazar o cancelar. Si falta, la demo queda en modo
              lectura.
            </span>
          </label>
        </div>

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-md bg-slate-900 px-4 py-2 text-sm font-bold text-white hover:bg-slate-800"
          >
            <LogIn className="h-4 w-4" aria-hidden="true" />
            Entrar a la demo
          </button>
          <p className="text-xs text-slate-500">
            Los códigos se guardan solo en esta pestaña (<code>sessionStorage</code>).
          </p>
        </div>
      </form>
    </div>
  );
}
