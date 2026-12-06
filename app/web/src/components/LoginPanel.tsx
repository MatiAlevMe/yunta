import { FormEvent, useState } from 'react';
import { KeyRound, LogIn } from 'lucide-react';

interface LoginPanelProps {
  onSubmit: (username: string, password: string) => void;
  busy: boolean;
  error: string | null;
  notice?: string | null;
}

/**
 * Login de demo con usuario/contraseña (ADR 0006).
 * La sesión vive en una cookie HttpOnly; este formulario no guarda credenciales en el navegador.
 */
export function LoginPanel({ onSubmit, busy, error, notice }: LoginPanelProps) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSubmit(username.trim(), password);
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 px-4 py-10">
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-md rounded-2xl border border-slate-300 bg-white p-6 shadow-sm"
      >
        <div className="flex items-start gap-3">
          <div className="rounded-lg bg-slate-900 p-2 text-white">
            <KeyRound className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-extrabold text-slate-950">Acceso a la demo</h1>
            <p className="mt-1 text-sm text-slate-600">
              Sesión demo con usuario y contraseña. No es autenticación de producción y no usa
              datos reales.
            </p>
          </div>
        </div>

        <div className="mt-6 space-y-4">
          <label className="block">
            <span className="text-sm font-bold text-slate-900">Usuario</span>
            <input
              type="text"
              autoComplete="username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              placeholder="contratista"
              className="mt-1 w-full rounded-md border border-slate-400 px-3 py-2 text-sm text-slate-950"
              required
            />
          </label>

          <label className="block">
            <span className="text-sm font-bold text-slate-900">Contraseña</span>
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Contraseña demo"
              className="mt-1 w-full rounded-md border border-slate-400 px-3 py-2 text-sm text-slate-950"
              required
            />
          </label>
        </div>

        {notice && (
          <p role="status" className="mt-4 rounded-md border border-amber-400 bg-amber-50 px-3 py-2 text-sm font-semibold text-amber-950">
            {notice}
          </p>
        )}

        {error && (
          <p role="alert" className="mt-4 rounded-md border border-rose-300 bg-rose-50 px-3 py-2 text-sm font-semibold text-rose-950">
            {error}
          </p>
        )}

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={busy}
            className="inline-flex items-center gap-2 rounded-md bg-slate-900 px-4 py-2 text-sm font-bold text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <LogIn className="h-4 w-4" aria-hidden="true" />
            {busy ? 'Entrando…' : 'Entrar'}
          </button>
          <p className="text-xs text-slate-500">
            La sesión se guarda en una cookie <code>HttpOnly</code> por 7 días. La contraseña nunca
            se guarda en el navegador.
          </p>
        </div>

        <div className="mt-5 rounded-md border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
          <p className="font-semibold text-slate-800">Usuarios demo</p>
          <p className="mt-1">
            <code>contratista</code> · <code>trabajador</code> · <code>trabajador2</code> ·{' '}
            <code>trabajador3</code> · <code>trabajador4</code> · <code>revisor</code>
          </p>
          <p className="mt-1">
            Las contraseñas se entregan fuera de Git y se rotan antes de publicar. El autorregistro público
            no está habilitado en ADR 0006; los contratistas pueden dar de alta trabajadores desde su panel.
          </p>
        </div>
      </form>
    </div>
  );
}
