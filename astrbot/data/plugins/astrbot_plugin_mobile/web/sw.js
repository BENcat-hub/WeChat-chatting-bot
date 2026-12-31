const CACHE = 'astrbot-study-shell-v29';
const SHELL = new Set(['/', '/app.js?v=29', '/panels.js?v=19', '/live.js?v=21', '/room.js?v=29', '/room.css?v=24', '/style.css?v=13', '/live.css?v=15', '/manifest.webmanifest',
  '/icons/icon-192.png', '/icons/icon-512.png', '/icons/maskable-512.png',
  '/art/avatar.png', '/art/controls.png', '/art/world-cover.png']);

// An incomplete roll-forward must not evict an installed coherent offline shell.
const matchesIndex = (html) => html.includes('/app.js?v=29"') && html.includes('/panels.js?v=19"') && html.includes('/live.js?v=21"');
self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const index = await fetch('/', {cache:'no-store'});
    if (!index.ok || !matchesIndex(await index.clone().text())) throw new Error('shell version mismatch');
    const cache = await caches.open(CACHE);
    await cache.addAll([...SHELL].filter((file) => file !== '/'));
    await cache.put('/', index);
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((key) => key.startsWith('astrbot-study-shell-') && key !== CACHE)
    .map((key) => caches.delete(key)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || url.origin !== self.location.origin) return;

  // 页面本身：先走网络，断网才回落到缓存，这样改版不会被旧外壳粘住。
  if (event.request.mode === 'navigate' && url.pathname === '/') {
    event.respondWith(fetch(event.request).then((response) => {
      if (response.ok) {
        const copy = response.clone();
        event.waitUntil(copy.clone().text().then((html) => matchesIndex(html) ?
          caches.open(CACHE).then((cache) => cache.put('/', copy)) : null).catch(() => {}));
      }
      return response;
    }).catch(() => caches.match('/').then((cached) => cached || Response.error())));
    return;
  }

  if (!SHELL.has(url.pathname + url.search)) return;

  // 静态外壳：先用缓存立刻出画面，同时后台把新版本换进来。
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const cached = await cache.match(event.request);
    const fresh = fetch(event.request).then((response) => {
      if (response.ok) cache.put(event.request, response.clone());
      return response;
    }).catch(() => null);
    if (cached) {
      event.waitUntil(fresh.catch(() => {}));
      return cached;
    }
    const response = await fresh;
    return response || Response.error();
  })());
});

self.addEventListener('notificationclick', e=>{
  e.notification.close();
  e.waitUntil(clients.matchAll({type:'window',includeUncontrolled:true}).then(ws=>{
    const open=ws.find(w=>new URL(w.url).origin===self.location.origin);
    return open?open.focus():clients.openWindow('/');
  }));
});
