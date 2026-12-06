import type { LocalOfflineEvent, OfflineNamespace } from '../contracts/releaseTypes';

const DB_NAME = 'yunta_terreno_offline_v2';
const DB_VERSION = 2;
const EVENTS_STORE = 'offline_events';
const CACHE_STORE = 'offline_cache';

export interface OfflineCacheRecord<T> {
  cache_key: string;
  user_key: string;
  tenant_id: string;
  user_id: string;
  kind: 'dashboard' | 'worker_assignments';
  demo_run_id: string;
  saved_at: string;
  data: T;
}

export function buildUserKey(tenantId: string, userId: string): string {
  return `${tenantId || 'default'}::${userId || 'anon'}`;
}

export function buildNamespaceKey(ns: OfflineNamespace): string {
  return `${ns.tenant_id || 'default'}::${ns.user_id || 'anon'}::${ns.demo_run_id || 'local'}`;
}

function openDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === 'undefined') {
      reject(new Error('IndexedDB no está disponible en este entorno.'));
      return;
    }
    const request = indexedDB.open(DB_NAME, DB_VERSION);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains(EVENTS_STORE)) {
        const store = db.createObjectStore(EVENTS_STORE, { keyPath: 'local_id' });
        store.createIndex('by_user', 'user_key', { unique: false });
        store.createIndex('by_namespace', 'namespace_key', { unique: false });
      }
      if (!db.objectStoreNames.contains(CACHE_STORE)) {
        const cache = db.createObjectStore(CACHE_STORE, { keyPath: 'cache_key' });
        cache.createIndex('by_user', 'user_key', { unique: false });
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error('Error abriendo IndexedDB.'));
  });
}

export async function listQueuedEvents(ns: OfflineNamespace): Promise<LocalOfflineEvent[]> {
  const db = await openDb();
  const userKey = buildUserKey(ns.tenant_id, ns.user_id);
  return new Promise((resolve, reject) => {
    const tx = db.transaction(EVENTS_STORE, 'readonly');
    const idx = tx.objectStore(EVENTS_STORE).index('by_user');
    const req = idx.getAll(IDBKeyRange.only(userKey));
    req.onsuccess = () => {
      const items = (req.result as LocalOfflineEvent[]).sort((a, b) =>
        a.created_local_at.localeCompare(b.created_local_at),
      );
      resolve(items);
    };
    req.onerror = () => reject(req.error ?? new Error('Error leyendo cola offline.'));
    tx.oncomplete = () => db.close();
  });
}

export async function putQueuedEvent(event: LocalOfflineEvent): Promise<void> {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(EVENTS_STORE, 'readwrite');
    tx.objectStore(EVENTS_STORE).put(event);
    tx.oncomplete = () => {
      db.close();
      resolve();
    };
    tx.onerror = () => {
      db.close();
      reject(tx.error ?? new Error('Error guardando evento offline en IndexedDB.'));
    };
  });
}

export async function deleteQueuedEvent(localId: string): Promise<void> {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(EVENTS_STORE, 'readwrite');
    tx.objectStore(EVENTS_STORE).delete(localId);
    tx.oncomplete = () => {
      db.close();
      resolve();
    };
    tx.onerror = () => {
      db.close();
      reject(tx.error ?? new Error('Error eliminando evento offline.'));
    };
  });
}

/** Recupera eventos que quedaron en SENDING si la pestaña se cerró en medio del envío (F16). */
export async function recoverStuckSendingEvents(ns: OfflineNamespace): Promise<number> {
  const items = await listQueuedEvents(ns);
  const stuck = items.filter((item) => item.state === 'SENDING');
  for (const item of stuck) {
    await putQueuedEvent({
      ...item,
      state: 'PENDING',
      last_error: 'Envío interrumpido antes de recibir confirmación del servidor; reintentar con la misma clave.',
    });
  }
  return stuck.length;
}

export async function countPendingEvents(tenantId: string, userId: string): Promise<number> {
  try {
    const items = await listQueuedEvents({
      tenant_id: tenantId,
      user_id: userId,
      actor_id: userId,
      demo_run_id: '',
    });
    return items.filter((i) => i.state === 'PENDING' || i.state === 'SENDING' || i.state === 'FAILED').length;
  } catch {
    return 0;
  }
}

export async function clearUserQueuedEvents(tenantId: string, userId: string): Promise<void> {
  const db = await openDb();
  const userKey = buildUserKey(tenantId, userId);
  return new Promise((resolve, reject) => {
    const tx = db.transaction(EVENTS_STORE, 'readwrite');
    const store = tx.objectStore(EVENTS_STORE);
    const req = store.index('by_user').getAllKeys(IDBKeyRange.only(userKey));
    req.onsuccess = () => {
      for (const key of req.result) {
        store.delete(key);
      }
    };
    tx.oncomplete = () => {
      db.close();
      resolve();
    };
    tx.onerror = () => {
      db.close();
      reject(tx.error ?? new Error('Error limpiando cola del usuario.'));
    };
  });
}

export async function putOfflineCache<T>(
  tenantId: string,
  userId: string,
  kind: 'dashboard' | 'worker_assignments',
  demoRunId: string,
  data: T,
): Promise<void> {
  try {
    const db = await openDb();
    const userKey = buildUserKey(tenantId, userId);
    const record: OfflineCacheRecord<T> = {
      cache_key: `${userKey}::${kind}`,
      user_key: userKey,
      tenant_id: tenantId,
      user_id: userId,
      kind,
      demo_run_id: demoRunId,
      saved_at: new Date().toISOString(),
      data,
    };
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(CACHE_STORE, 'readwrite');
      tx.objectStore(CACHE_STORE).put(record);
      tx.oncomplete = () => {
        db.close();
        resolve();
      };
      tx.onerror = () => {
        db.close();
        reject(tx.error ?? new Error('Error guardando caché offline.'));
      };
    });
  } catch {
    // Entornos sin IndexedDB no rompen la UI
  }
}

export async function getOfflineCache<T>(
  tenantId: string,
  userId: string,
  kind: 'dashboard' | 'worker_assignments',
): Promise<OfflineCacheRecord<T> | null> {
  try {
    const db = await openDb();
    const cacheKey = `${buildUserKey(tenantId, userId)}::${kind}`;
    return await new Promise<OfflineCacheRecord<T> | null>((resolve, reject) => {
      const tx = db.transaction(CACHE_STORE, 'readonly');
      const req = tx.objectStore(CACHE_STORE).get(cacheKey);
      req.onsuccess = () => resolve((req.result as OfflineCacheRecord<T> | undefined) ?? null);
      req.onerror = () => reject(req.error ?? new Error('Error leyendo caché offline.'));
      tx.oncomplete = () => db.close();
    });
  } catch {
    return null;
  }
}

/** Purga estricta de caché y cola del usuario/tenant al cerrar sesión segura (F16 O07). */
export async function purgeUserOfflineData(
  tenantId: string,
  userId: string,
  options: { includeQueue?: boolean } = { includeQueue: true },
): Promise<void> {
  try {
    const db = await openDb();
    const userKey = buildUserKey(tenantId, userId);
    const stores = options.includeQueue ? [CACHE_STORE, EVENTS_STORE] : [CACHE_STORE];
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(stores, 'readwrite');
      for (const storeName of stores) {
        const store = tx.objectStore(storeName);
        const req = store.index('by_user').getAllKeys(IDBKeyRange.only(userKey));
        req.onsuccess = () => {
          for (const key of req.result) {
            store.delete(key);
          }
        };
      }
      tx.oncomplete = () => {
        db.close();
        resolve();
      };
      tx.onerror = () => {
        db.close();
        reject(tx.error ?? new Error('Error purgando IndexedDB del usuario.'));
      };
    });
  } catch {
    // Silencioso si IndexedDB no existe
  }
}
