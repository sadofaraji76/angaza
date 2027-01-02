const CACHE_VERSION = 'angaza-cyber-svg-v93';
const CACHE = 'angaza-pwa-v93';

const CORE = [
  '/angaza/',
  '/angaza/index.html',
  '/angaza/manifest.webmanifest',
  '/angaza/icons/angaza-192.png',
  '/angaza/icons/angaza-512.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then(cache =>
        Promise.all(
          CORE.map(url => cache.add(url).catch(() => null))
        )
      )
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then(keys =>
        Promise.all(
          keys
            .filter(key => key !== CACHE)
            .map(key => caches.delete(key))
        )
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const request = event.request;

  if (request.method !== 'GET') return;

  const url = new URL(request.url);

  // Do not intercept external requests.
  if (url.origin !== self.location.origin) return;

  // Only handle requests belonging to the Angaza deployment.
  if (!url.pathname.startsWith('/angaza/')) return;

  // Never cache API, authentication, orders, payments or live media.
  if (
    /\/(api|auth|orders|payments|checkout|live|media|ws)(\/|$)/i
      .test(url.pathname)
  ) {
    return;
  }

  // Navigation: network first, app shell as offline fallback.
  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request).catch(async () => {
        return (
          await caches.match('/angaza/index.html')
        ) || Response.error();
      })
    );
    return;
  }

  // Cache only static application assets.
  const isStaticAsset =
    /\.(?:js|css|png|jpg|jpeg|webp|svg|ico|woff2?|ttf|webmanifest)$/i
      .test(url.pathname);

  if (!isStaticAsset) return;

  event.respondWith(
    fetch(request)
      .then(response => {
        if (response.ok && response.type === 'basic') {
          const copy = response.clone();

          caches.open(CACHE)
            .then(cache => cache.put(request, copy))
            .catch(() => {});
        }

        return response;
      })
      .catch(async () => {
        return (
          await caches.match(request)
        ) || Response.error();
      })
  );
});

self.addEventListener('push', (event) => {
  let data = {};

  try {
    data = event.data ? event.data.json() : {};
  } catch (error) {
    data = {
      title: 'ANGAZA',
      body: event.data ? event.data.text() : ''
    };
  }

  event.waitUntil(
    self.registration.showNotification(data.title || 'ANGAZA', {
      body: data.body || '',
      icon: '/angaza/icons/angaza-192.png',
      badge: '/angaza/icons/angaza-192.png',
      data: {
        url: data.url || '/angaza/'
      }
    })
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();

  const url =
    (event.notification.data && event.notification.data.url) ||
    '/angaza/';

  event.waitUntil(
    self.clients.openWindow(url)
  );
});
