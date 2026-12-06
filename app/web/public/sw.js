/* Service Worker minimalista de Yunta para recarga offline real de Terreno y Trabajador (F16 / B-134).
 * Nunca cachea rutas `/api/*`; precachea shell HTML y assets compilados de Vite desde la primera visita.
 */
const CACHE_NAME = 'yunta-shell-v3';
const SHELL_URLS = ['/', '/index.html'];

async function precacheShellAndAssets() {
  const cache = await caches.open(CACHE_NAME);
  await cache.addAll(SHELL_URLS);
  try {
    const resp = await fetch('/index.html', { cache: 'no-store' });
    if (resp && resp.ok) {
      const html = await resp.text();
      const matches = Array.from(html.matchAll(/(?:src|href)="(\/assets\/[^"]+)"/g));
      const assetUrls = Array.from(new Set(matches.map((m) => m[1])));
      if (assetUrls.length > 0) {
        await cache.addAll(assetUrls);
      }
    }
  } catch {
    // Si falla el precache de assets opcionales, la red o runtime cache los completará
  }
}

self.addEventListener('install', (event) => {
  event.waitUntil(precacheShellAndAssets().then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith('/api/')) return;

  // Navegación HTML: network-first con fallback a shell cacheado para reload offline
  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request)
        .then((resp) => {
          if (resp && resp.ok) {
            const copy = resp.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put('/index.html', copy));
          }
          return resp;
        })
        .catch(async () => {
          const cachedIndex = await caches.match('/index.html');
          if (cachedIndex) return cachedIndex;
          return caches.match('/');
        }),
    );
    return;
  }

  // Assets estáticos (/assets/*.js, .css, etc.): network-first con cache-fallback
  event.respondWith(
    fetch(request)
      .then((resp) => {
        if (resp && resp.ok) {
          const copy = resp.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
        }
        return resp;
      })
      .catch(() => caches.match(request)),
  );
});
