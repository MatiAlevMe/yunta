import type { ReactNode } from 'react';
import { YuntaApiError } from '../contracts/types';
import { Button, Spinner } from './primitives';

export type ErrorKind = 'session' | 'forbidden' | 'conflict' | 'rate' | 'ai' | 'offline' | 'notfound' | 'validation' | 'server';

export interface UiError {
  kind: ErrorKind;
  title: string;
  message: string;
  code?: string;
  status?: number;
}

/** Traduce un error real del backend a un estado reutilizable (página QA del diseño). */
export function toUiError(err: unknown): UiError {
  if (err instanceof YuntaApiError) {
    const msg = err.detail.message || 'El servidor no pudo completar la acción.';
    const base = { code: err.detail.code, status: err.status };
    switch (err.status) {
      case 401:
        return { ...base, kind: 'session', title: 'Tu sesión terminó', message: 'Vuelve a ingresar para continuar.' };
      case 403:
        return { ...base, kind: 'forbidden', title: 'No tienes permiso', message: msg };
      case 404:
        return { ...base, kind: 'notfound', title: 'No encontrado', message: msg };
      case 409:
        return { ...base, kind: 'conflict', title: 'Datos cambiaron', message: msg };
      case 422:
      case 400:
        return { ...base, kind: 'validation', title: 'Revisa los datos', message: msg };
      case 429:
        return { ...base, kind: 'rate', title: 'Demasiados intentos', message: msg };
      case 503:
        return { ...base, kind: 'ai', title: 'Servicio no disponible', message: msg };
      default:
        return { ...base, kind: 'server', title: 'No se completó la acción', message: msg };
    }
  }
  if (typeof navigator !== 'undefined' && !navigator.onLine) {
    return { kind: 'offline', title: 'Sin conexión', message: 'Puedes consultar datos guardados. No se confirma un cupo sin conexión.' };
  }
  const message = err instanceof Error ? err.message : 'Error inesperado.';
  return { kind: 'server', title: 'No se completó la acción', message };
}

export function ErrorState({
  error,
  onRetry,
  onBack,
  compact,
}: {
  error: UiError;
  onRetry?: () => void;
  onBack?: () => void;
  compact?: boolean;
}) {
  const tone = error.kind === 'conflict' || error.kind === 'ai' || error.kind === 'rate' ? 'warn' : 'error';
  const cls = tone === 'warn' ? 'bg-ambar text-ambar-texto' : 'bg-rojo text-rojo-texto';
  const retryLabel = error.kind === 'conflict' ? 'Actualizar datos' : 'Reintentar';
  return (
    <div role="alert" className={`rounded-xl px-4 ${compact ? 'py-3' : 'py-4'} ${cls}`}>
      <p className="font-bold">{error.title}</p>
      <p className="mt-0.5 text-sm">{error.message}</p>
      {(onRetry || onBack) && (
        <div className="mt-3 flex flex-wrap gap-2">
          {onRetry && error.kind !== 'forbidden' && (
            <Button variant="secondary" onClick={onRetry}>
              {retryLabel}
            </Button>
          )}
          {onBack && (
            <Button variant="secondary" onClick={onBack}>
              Volver
            </Button>
          )}
        </div>
      )}
    </div>
  );
}

export function EmptyState({ title = 'Sin resultados', children, action }: { title?: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-linea bg-white px-4 py-6 text-center">
      <p className="font-bold text-tinta">{title}</p>
      {children && <p className="mt-1 text-sm text-suave">{children}</p>}
      {action && <div className="mt-3 flex justify-center">{action}</div>}
    </div>
  );
}

/** Envoltorio para datos remotos: cargando → error → contenido. */
export function Loadable<T>({
  state,
  children,
  loadingLabel,
}: {
  state: { data: T | null; error: UiError | null; loading: boolean; reload: () => void };
  children: (data: T) => ReactNode;
  loadingLabel?: string;
}) {
  if (state.error && !state.data) return <ErrorState error={state.error} onRetry={state.reload} />;
  if (!state.data) return <Spinner label={loadingLabel} />;
  return (
    <>
      {state.error && <ErrorState compact error={state.error} onRetry={state.reload} />}
      {children(state.data)}
    </>
  );
}
