/* Moneta Service Worker — Static Asset Cache + Network-First Live Financial Data */
const CACHE_NAME = 'moneta-static-v1';
const STATIC_ASSETS = [
  '/static/css/fintech-theme.css',
  '/static/icons/icon.svg',
  '/static/icons/icon-192.png',
  '/static/icons/icon-512.png',
  '/manifest.json'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') {
    return;
  }

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) {
    return;
  }

  const acceptHeader = req.headers.get('accept') || '';
  const isHtmlNavigation = req.mode === 'navigate' || acceptHeader.includes('text/html');
  const isDynamicEndpoint =
    url.pathname.startsWith('/api/') ||
    url.pathname.startsWith('/export/') ||
    url.pathname.startsWith('/backup/') ||
    url.pathname.startsWith('/receipts/') ||
    url.pathname === '/health';

  // HTML sayfaları ve finansal API uçları her zaman Network-First (canlı veri asla bayatlamaz)
  if (isHtmlNavigation || isDynamicEndpoint) {
    event.respondWith(
      fetch(req).catch(() => caches.match(req))
    );
    return;
  }

  // Yalnızca statik CSS / JS / ikon varlıkları için Stale-While-Revalidate
  if (url.pathname.startsWith('/static/') || url.pathname === '/manifest.json') {
    event.respondWith(
      caches.match(req).then((cachedResp) => {
        const networkFetch = fetch(req)
          .then((netResp) => {
            if (netResp && netResp.status === 200) {
              const clone = netResp.clone();
              caches.open(CACHE_NAME).then((cache) => cache.put(req, clone));
            }
            return netResp;
          })
          .catch(() => cachedResp);
        return cachedResp || networkFetch;
      })
    );
  }
});
