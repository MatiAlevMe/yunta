import { useEffect, useSyncExternalStore } from 'react';

/** Router mínimo con History API: sin dependencias nuevas (no hay ADR para agregar una). */
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

if (typeof window !== 'undefined') {
  window.addEventListener('popstate', emit);
}

export function navigate(to: string, opts: { replace?: boolean } = {}) {
  if (to === window.location.pathname + window.location.search) return;
  if (opts.replace) window.history.replaceState(window.history.state, '', to);
  else window.history.pushState({ yunta: true }, '', to);
  emit();
  window.scrollTo({ top: 0 });
}

export function goBack(fallback: string) {
  if (window.history.state?.yunta) window.history.back();
  else navigate(fallback, { replace: true });
}

function subscribe(cb: () => void) {
  listeners.add(cb);
  return () => listeners.delete(cb);
}

export function usePath(): string {
  return useSyncExternalStore(subscribe, () => window.location.pathname, () => '/');
}

export function useQuery(): URLSearchParams {
  const search = useSyncExternalStore(subscribe, () => window.location.search, () => '');
  return new URLSearchParams(search);
}

/** Coincide `/faenas/:id/convocar` con un path y devuelve parámetros, o null. */
export function match(pattern: string, path: string): Record<string, string> | null {
  const p = pattern.split('/').filter(Boolean);
  const s = path.split('/').filter(Boolean);
  if (p.length !== s.length) return null;
  const params: Record<string, string> = {};
  for (let i = 0; i < p.length; i += 1) {
    if (p[i].startsWith(':')) params[p[i].slice(1)] = decodeURIComponent(s[i]);
    else if (p[i] !== s[i]) return null;
  }
  return params;
}

export function useTitle(title: string) {
  useEffect(() => {
    document.title = title ? `${title} · Yunta` : 'Yunta';
  }, [title]);
}
