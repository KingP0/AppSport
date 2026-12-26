// Hors ligne. Les fichiers de l'app : réseau d'abord (mises à jour immédiates), cache en secours. Les images : cache d'abord.
const V = 'appsport-v4', IMG = 'appsport-img-v1';
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'css/style.css', 'js/app.js', 'js/core.js', 'js/store.js', 'js/sync.js', 'js/art.js', 'js/ui.js', 'js/heros.js', 'js/carte.js', 'vendor/qrcode.mjs', 'data/exercises.json', 'fonts/chakra-petch-latin-500-normal.woff2', 'fonts/chakra-petch-latin-700-normal.woff2', 'fonts/barlow-latin-400-normal.woff2', 'fonts/barlow-latin-600-normal.woff2', 'img/icon-v2-192.png', ...['ignar', 'roghal', 'givrax', 'umbrok'].map((n) => `img/boss/${n}.webp`)];
// Toutes les formes du personnage, pour qu'il évolue aussi sans réseau. Une image qui manque ne bloque pas l'installation.
const HEROS = ['m', 'f'].flatMap((k) => ['e1', 'e2', 'd1', 'd2', 'c', 'b', 'a', 's', 'ss', 'sss'].flatMap((r) => (r === 'sss' ? [r] : [r, r + 'p']).map((n) => `img/hero/${k}-${n}.webp`)));
const neuf = (u) => new Request(u, { cache: 'reload' });
self.addEventListener('install', (e) => e.waitUntil(caches.open(V).then(async (c) => { await c.addAll(SHELL.map(neuf)); await Promise.allSettled(HEROS.map((u) => c.add(neuf(u)))); }).then(() => self.skipWaiting())));
// Ne supprime que NOS anciens caches : d'autres apps vivent sur la même adresse github.io.
self.addEventListener('activate', (e) => e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((n) => n.startsWith('appsport-') && n !== V && n !== IMG).map((n) => caches.delete(n)))).then(() => self.clients.claim())));
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  const still = /\/(img|fonts)\//.test(u.pathname);
  e.respondWith((async () => {
    if (still) { const hit = await caches.match(e.request, { ignoreSearch: true }); if (hit) return hit; const r = await fetch(e.request); if (r.ok) (await caches.open(IMG)).put(e.request, r.clone()); return r; }
    const cache = await caches.open(V), old = await cache.match(e.request, { ignoreSearch: true });
    const net = fetch(e.request, { cache: 'no-cache' }).then((r) => { if (r.ok) cache.put(e.request, r.clone()); return r; });
    if (!old) return net;
    return Promise.race([net.catch(() => old), new Promise((ok) => setTimeout(() => ok(old), 3000))]);
  })());
});
