/* Atlas — service worker (network-first، مفيش رقم نسخة تلمسه).
   بيجيب من النت الأول، بيخزّن في الكاش، ولو مفيش نت بيرجع للكاش. */
const CACHE = 'atlas';

self.addEventListener('install', (e) => {
  self.skipWaiting();
  e.waitUntil((async () => {
    try {
      const c = await caches.open(CACHE);
      await c.add(new Request('./', { cache: 'reload' }));
      await c.add(new Request('./index.html', { cache: 'reload' })).catch(() => {});
    } catch (err) {}
  })());
});

self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  let url;
  try { url = new URL(req.url); } catch (err) { return; }
  if (url.origin !== self.location.origin) return;  // أي حاجة برّه الموقع تعدي زي ما هي

  e.respondWith((async () => {
    try {
      const res = await fetch(req, { cache: 'no-cache' });
      if (res && res.ok && res.type === 'basic') {
        const c = await caches.open(CACHE);
        c.put(req, res.clone()).catch(() => {});
      }
      return res;
    } catch (err) {
      const hit = await caches.match(req, { ignoreSearch: true });
      if (hit) return hit;
      if (req.mode === 'navigate') {
        const idx = (await caches.match('./', { ignoreSearch: true })) ||
                    (await caches.match('./index.html', { ignoreSearch: true }));
        if (idx) return idx;
      }
      throw err;
    }
  })());
});
