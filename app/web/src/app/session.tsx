import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { createYuntaApiClient, type YuntaApiClient } from '../api';
import type { ActorRole } from '../contracts/types';
import { toUiError, type UiError } from '../ui/states';

export interface SessionUser {
  username: string | null;
  displayName: string;
  role: ActorRole;
  actorId: string;
}

interface SessionValue {
  api: YuntaApiClient;
  user: SessionUser | null;
  checking: boolean;
  signIn: (u: SessionUser) => void;
  signOut: () => Promise<void>;
  expire: () => void;
}

const SessionContext = createContext<SessionValue | null>(null);
const api = createYuntaApiClient();

export function SessionProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<SessionUser | null>(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    let alive = true;
    api
      .me()
      .then((me) => {
        if (!alive) return;
        setUser({
          username: me.username,
          displayName: me.display_name ?? me.username ?? me.actor_id,
          role: me.role,
          actorId: me.actor_id,
        });
      })
      .catch(() => alive && setUser(null))
      .finally(() => alive && setChecking(false));
    return () => {
      alive = false;
    };
  }, []);

  const signOut = useCallback(async () => {
    try {
      await api.logout();
    } finally {
      setUser(null);
    }
  }, []);

  const value = useMemo<SessionValue>(
    () => ({ api, user, checking, signIn: setUser, signOut, expire: () => setUser(null) }),
    [user, checking, signOut],
  );
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionValue {
  const ctx = useContext(SessionContext);
  if (!ctx) throw new Error('SessionProvider ausente');
  return ctx;
}

export function useUser(): SessionUser {
  const { user } = useSession();
  if (!user) throw new Error('Sesión requerida');
  return user;
}

export interface Remote<T> {
  data: T | null;
  error: UiError | null;
  loading: boolean;
  reload: () => void;
  setData: (d: T) => void;
}

/** Lectura remota con recarga; un 401 expira la sesión (vuelve a A01). */
export function useRemote<T>(fn: (api: YuntaApiClient) => Promise<T>, deps: unknown[] = []): Remote<T> {
  const { expire } = useSession();
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<UiError | null>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);
  const fnRef = useRef(fn);
  fnRef.current = fn;

  useEffect(() => {
    let alive = true;
    setLoading(true);
    fnRef
      .current(api)
      .then((d) => {
        if (!alive) return;
        setData(d);
        setError(null);
      })
      .catch((e) => {
        if (!alive) return;
        const ui = toUiError(e);
        if (ui.kind === 'session') expire();
        setError(ui);
      })
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tick, ...deps]);

  return { data, error, loading, reload: () => setTick((t) => t + 1), setData };
}

/** Mutación explícita: nunca confirma visualmente antes de la respuesta exitosa. */
export function useAction() {
  const { expire } = useSession();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<UiError | null>(null);

  const run = useCallback(
    async <T,>(fn: (api: YuntaApiClient) => Promise<T>): Promise<T | undefined> => {
      setBusy(true);
      setError(null);
      try {
        return await fn(api);
      } catch (e) {
        const ui = toUiError(e);
        if (ui.kind === 'session') expire();
        setError(ui);
        return undefined;
      } finally {
        setBusy(false);
      }
    },
    [expire],
  );

  return { run, busy, error, clear: () => setError(null) };
}
