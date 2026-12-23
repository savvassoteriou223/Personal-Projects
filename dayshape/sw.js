// Shows reminders while the app is closed, and lets it open without internet.
const C = 'dayshape-v1';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.addAll(['./', 'icon-192.png', 'manifest.webmanifest'])).catch(() => {})); });
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || !u.href.startsWith(self.registration.scope)) return;
  const nav = e.request.mode === 'navigate';
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const k = r.clone(); caches.open(C).then(c => c.put(nav ? './' : e.request, k)); } return r; }).catch(async () => (await caches.match(nav ? './' : e.request)) || Response.error()));
});
self.addEventListener('push', e => {
  let m = {}; try { m = e.data.json(); } catch (x) {}
  e.waitUntil(self.registration.showNotification(m.title || 'Josephine\'s Day', { body: m.body || '', tag: m.tag || 'dayshape', icon: 'icon-192.png', badge: 'icon-192.png' }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(w => { const a = w.find(c => c.url.startsWith(self.registration.scope)); return a ? a.focus() : self.clients.openWindow('./'); }));
});
