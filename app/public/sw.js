const CACHE_NAME = 'travelmind-shell-v3';
const APP_SHELL = '/index.html';
const OFFLINE_ASSETS = [
  '/manifest.webmanifest',
  '/travelmind-mark.png',
  '/trip-planner-badge.png',
  '/travel-preferences-logo.png',
  '/escape-travel-logo.png',
  '/dietary/vegetarian.jpg',
  '/dietary/vegan.jpg',
  '/dietary/halal.jpg',
  '/dietary/kosher.jpg',
  '/dietary/gluten-free.jpg',
  '/dietary/dairy-free.jpg',
  '/dietary/nut-free.jpg',
  '/dietary/seafood-free.jpg',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    Promise.all([
      caches.open(CACHE_NAME).then((cache) => cache.addAll([APP_SHELL, ...OFFLINE_ASSETS])),
      self.skipWaiting(),
    ])
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key.startsWith('travelmind-shell-') && key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;
  if (url.pathname.startsWith('/api/')) return;

  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request)
        .then(async (response) => {
          if (response.ok) {
            const cache = await caches.open(CACHE_NAME);
            await cache.put(APP_SHELL, response.clone());
          }
          return response;
        })
        .catch(async (error) => {
          const cachedShell = await caches.match(APP_SHELL);
          if (cachedShell) return cachedShell;
          throw error;
        })
    );
    return;
  }

  const isAppAsset =
    url.pathname.startsWith('/assets/') ||
    url.pathname === '/manifest.webmanifest' ||
    url.pathname === '/travelmind-mark.png' ||
    url.pathname === '/trip-planner-badge.png' ||
    url.pathname === '/travel-preferences-logo.png' ||
    url.pathname === '/escape-travel-logo.png' ||
    url.pathname.startsWith('/dietary/');
  if (!isAppAsset) return;

  event.respondWith(
    caches.match(request).then((cached) => {
      if (cached) return cached;
      return fetch(request).then((response) => {
        if (!response.ok) return response;
        return caches.open(CACHE_NAME).then((cache) =>
          cache.put(request, response.clone()).then(() => response)
        );
      });

      self.addEventListener('push', (event) => {
        let payload = {};
        try {
          payload = event.data ? event.data.json() : {};
        } catch {
          payload = { body: event.data?.text() || 'A tracked journey has a status update.' };
        }

        event.waitUntil(
          self.registration.showNotification(payload.title || 'TravelMind travel alert', {
            body: payload.body || 'A tracked journey has a status update.',
            tag: payload.tag || 'travelmind-transport-alert',
            data: { url: payload.url || '/' },
            icon: '/travelmind-mark.png',
            badge: '/travelmind-mark.png',
          })
        );
      });

      self.addEventListener('notificationclick', (event) => {
        event.notification.close();
        const targetUrl = new URL(event.notification.data?.url || '/', self.location.origin).href;
        event.waitUntil(
          self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clients) => {
            for (const client of clients) {
              if (client.url.startsWith(self.location.origin) && 'focus' in client) {
                return client.navigate(targetUrl).then(() => client.focus());
              }
            }
            return self.clients.openWindow(targetUrl);
          })
        );
      });
    })
  );
});
