/* Mosque Finder offline support: app files are saved on install; map tiles you have viewed are kept (up to 400). */
const VERSION = 'v4';
const APP = 'mf-app-' + VERSION;
const TILES = 'mf-tiles';
const FILES = ['./', 'index.html', 'manifest.webmanifest', 'data/cities.json', 'data/gjilan/mosques.json', 'data/prishtina/mosques.json', 'data/gjilan/walk-graph.json', 'data/prishtina/walk-graph.json', 'vendor/leaflet/leaflet.js', 'vendor/leaflet/leaflet.css', 'icon-180.png', 'icon-192.png', 'icon-512.png'];
const MAX_TILES = 400;

self.addEventListener('install', e => e.waitUntil(caches.open(APP).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(keys => Promise.all(keys.filter(k => k !== APP && k !== TILES).map(k => caches.delete(k)))).then(() => self.clients.claim())
));

async function trimTiles(cache) {
  const keys = await cache.keys();
  for (let i = 0; i < keys.length - MAX_TILES; i++) await cache.delete(keys[i]);
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.hostname === 'tile.openstreetmap.org') {
    /* viewed tiles: saved copy first, otherwise fetch and keep it */
    e.respondWith(caches.open(TILES).then(async cache => {
      const hit = await cache.match(req);
      if (hit) return hit;
      const res = await fetch(req);
      if (res.ok) { cache.put(req, res.clone()); trimTiles(cache); }
      return res;
    }));
    return;
  }
  if (url.origin !== self.location.origin) return;
  if (url.pathname.endsWith('/mosques.json') || url.pathname.endsWith('/cities.json')) {
    /* city and mosque lists: fresh copy when online, saved copy when offline */
    e.respondWith(fetch(req).then(res => { const copy = res.clone(); caches.open(APP).then(c => c.put(req, copy)); return res; }).catch(() => caches.match(req)));
    return;
  }
  if (req.mode === 'navigate') {
    /* the page itself: newest version when online (4 s limit), saved copy when offline */
    e.respondWith((async () => {
      try {
        const ctrl = new AbortController(), timer = setTimeout(() => ctrl.abort(), 4000);
        const res = await fetch(req, { signal: ctrl.signal, cache: 'no-store' });
        clearTimeout(timer);
        if (res.ok) { const copy = res.clone(); caches.open(APP).then(c => c.put('./', copy)); }
        return res;
      } catch (err) {
        return (await caches.match(req, { ignoreSearch: true })) || caches.match('./');
      }
    })());
    return;
  }
  e.respondWith(caches.match(req, { ignoreSearch: true }).then(hit => hit || fetch(req)));
});
