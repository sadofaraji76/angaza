const CACHE = 'angaza-pwa-v2';
const CORE = ['/angaza/', '/angaza/index.html', '/angaza/manifest.webmanifest', '/angaza/icons/icon-192.png', '/angaza/icons/icon-512.png'];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE).then(c => {
      return Promise.all(CORE.map(url => c.add(url).catch(() => null)));
    }).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  e.respondWith(
    fetch(e.request).then(res => {
      const copy = res.clone();
      caches.open(CACHE).then(c => c.put(e.request, copy)).catch(() => {});
      return res;
    }).catch(() => caches.match(e.request).then(hit => hit || caches.match('/angaza/index.html')))
  );
});
      return res;
    }).catch(() => caches.match(req).then(hit => hit || caches.match('/angaza/index.html')))
  );
});


self.addEventListener('push', (event) => {
  let data = {};
  try { data = event.data ? event.data.json() : {}; } catch(e) { data = { title: 'ANGAZA', body: event.data ? event.data.text() : '' }; }
  event.waitUntil(
    self.registration.showNotification(data.title || 'ANGAZA', {
      body: data.body || '',
      icon: '/angaza/icons/icon-192.png',
      badge: '/angaza/icons/icon-192.png',
      data: { url: data.url || '/angaza/' }
    })
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const url = (event.notification.data && event.notification.data.url) || '/angaza/';
  event.waitUntil(clients.openWindow(url));
});
