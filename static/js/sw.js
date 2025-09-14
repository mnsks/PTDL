// Service Worker pour PTDL PWA
const CACHE_NAME = 'ptdl-v1.0.0';
const STATIC_CACHE = 'ptdl-static-v1';
const DYNAMIC_CACHE = 'ptdl-dynamic-v1';

// Ressources à mettre en cache
const STATIC_ASSETS = [
  '/',
  '/dashboard/',
  '/static/css/bootstrap.min.css',
  '/static/js/bootstrap.bundle.min.js',
  '/static/js/chart.min.js',
  '/static/css/dashboard.css',
  '/static/js/dashboard_charts.js',
  '/offline/',
];

// Installation du Service Worker
self.addEventListener('install', event => {
  console.log('[SW] Installation...');
  event.waitUntil(
    caches.open(STATIC_CACHE)
      .then(cache => {
        console.log('[SW] Mise en cache des ressources statiques');
        return cache.addAll(STATIC_ASSETS);
      })
      .catch(err => console.log('[SW] Erreur cache statique:', err))
  );
});

// Activation du Service Worker
self.addEventListener('activate', event => {
  console.log('[SW] Activation...');
  event.waitUntil(
    caches.keys().then(cacheNames => {
      return Promise.all(
        cacheNames.map(cacheName => {
          if (cacheName !== STATIC_CACHE && cacheName !== DYNAMIC_CACHE) {
            console.log('[SW] Suppression ancien cache:', cacheName);
            return caches.delete(cacheName);
          }
        })
      );
    })
  );
});

// Stratégie de cache
self.addEventListener('fetch', event => {
  const { request } = event;
  const url = new URL(request.url);

  // Ignorer les requêtes non-HTTP
  if (!request.url.startsWith('http')) return;

  // API requests - Network First
  if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/ai/api/')) {
    event.respondWith(networkFirst(request));
    return;
  }

  // Pages HTML - Stale While Revalidate
  if (request.headers.get('accept')?.includes('text/html')) {
    event.respondWith(staleWhileRevalidate(request));
    return;
  }

  // Ressources statiques - Cache First
  if (url.pathname.startsWith('/static/')) {
    event.respondWith(cacheFirst(request));
    return;
  }

  // Autres requêtes - Network First avec fallback
  event.respondWith(networkFirst(request));
});

// Stratégie Cache First
async function cacheFirst(request) {
  try {
    const cachedResponse = await caches.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }

    const networkResponse = await fetch(request);
    if (networkResponse.ok) {
      const cache = await caches.open(STATIC_CACHE);
      cache.put(request, networkResponse.clone());
    }
    return networkResponse;
  } catch (error) {
    console.log('[SW] Cache First error:', error);
    return new Response('Ressource non disponible hors ligne', { status: 503 });
  }
}

// Stratégie Network First
async function networkFirst(request) {
  try {
    const networkResponse = await fetch(request);
    if (networkResponse.ok) {
      const cache = await caches.open(DYNAMIC_CACHE);
      cache.put(request, networkResponse.clone());
    }
    return networkResponse;
  } catch (error) {
    console.log('[SW] Network First fallback to cache');
    const cachedResponse = await caches.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    
    // Fallback pour les pages HTML
    if (request.headers.get('accept')?.includes('text/html')) {
      return caches.match('/offline/');
    }
    
    return new Response('Non disponible hors ligne', { status: 503 });
  }
}

// Stratégie Stale While Revalidate
async function staleWhileRevalidate(request) {
  const cache = await caches.open(DYNAMIC_CACHE);
  const cachedResponse = await cache.match(request);

  const fetchPromise = fetch(request).then(networkResponse => {
    if (networkResponse.ok) {
      cache.put(request, networkResponse.clone());
    }
    return networkResponse;
  }).catch(() => cachedResponse);

  return cachedResponse || fetchPromise;
}

// Gestion des messages depuis l'application
self.addEventListener('message', event => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

// Synchronisation en arrière-plan
self.addEventListener('sync', event => {
  if (event.tag === 'background-sync') {
    console.log('[SW] Synchronisation en arrière-plan');
    event.waitUntil(syncData());
  }
});

// Fonction de synchronisation des données
async function syncData() {
  try {
    // Synchroniser les données en attente
    const pendingData = await getStoredData('pending-sync');
    if (pendingData && pendingData.length > 0) {
      for (const data of pendingData) {
        await fetch(data.url, {
          method: data.method,
          headers: data.headers,
          body: data.body
        });
      }
      await clearStoredData('pending-sync');
    }
  } catch (error) {
    console.log('[SW] Erreur synchronisation:', error);
  }
}

// Utilitaires pour le stockage local
async function getStoredData(key) {
  return new Promise((resolve) => {
    const request = indexedDB.open('ptdl-offline', 1);
    request.onsuccess = () => {
      const db = request.result;
      const transaction = db.transaction(['data'], 'readonly');
      const store = transaction.objectStore('data');
      const getRequest = store.get(key);
      getRequest.onsuccess = () => resolve(getRequest.result?.data || []);
    };
  });
}

async function clearStoredData(key) {
  return new Promise((resolve) => {
    const request = indexedDB.open('ptdl-offline', 1);
    request.onsuccess = () => {
      const db = request.result;
      const transaction = db.transaction(['data'], 'readwrite');
      const store = transaction.objectStore('data');
      store.delete(key);
      transaction.oncomplete = () => resolve();
    };
  });
}
