import { useState, type FormEvent } from 'react';
import { navigate, useTitle } from '../../app/router';
import { useAction, useRemote, useSession } from '../../app/session';
import { Button, Logo, Notice, TextField } from '../../ui/primitives';

/** A01 · Ingresar a Yunta. Una entrada común; la sesión define el rol. */
export function Login() {
  useTitle('Ingresar');
  const { signIn } = useSession();
  const { run, busy, error } = useAction();
  const salud = useRemote((api) => api.getSalud(), []);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [missing, setMissing] = useState<string | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!username.trim() || !password) {
      setMissing('Ingresa usuario y contraseña.');
      return;
    }
    setMissing(null);
    const res = await run((api) => api.login(username.trim(), password));
    if (res) {
      signIn({ username: res.user.username, displayName: res.user.display_name, role: res.user.role, actorId: res.user.actor_id });
      navigate('/inicio', { replace: true });
    }
  }

  const credError = error?.status === 401 ? 'Usuario o contraseña incorrectos.' : null;

  return (
    <main className="flex min-h-dvh items-center justify-center bg-panel px-4 py-10">
      <form onSubmit={submit} noValidate className="w-full max-w-[410px] rounded-2xl border border-linea bg-white p-7 sm:p-8">
        <Logo />
        <h1 className="mt-6 text-2xl font-black">Bienvenido a Yunta</h1>
        <p className="mt-1 text-[15px] text-suave">Ingresa con tu cuenta.</p>
        <div className="mt-6 space-y-4">
          <TextField label="Usuario" name="username" autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} />
          <TextField
            label="Contraseña"
            name="password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={credError ?? missing}
          />
        </div>
        {error && error.status !== 401 && (
          <Notice tone={error.kind === 'rate' ? 'warn' : 'error'} className="mt-4" title={error.title}>
            {error.kind === 'rate' ? 'Espera unos minutos antes de volver a intentar.' : error.message}
          </Notice>
        )}
        <Button type="submit" block size="lg" busy={busy} className="mt-6">
          Entrar
        </Button>
        {salud.data?.modo_demo && <p className="mt-4 text-sm text-suave">Entorno demo · datos de prueba</p>}
      </form>
    </main>
  );
}
