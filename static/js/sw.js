const CACHE_NAME = 'grace-dieu-v2';
const ASSETS = [
    '/',
    '/login',
    '/formulaire',
    '/registre',
    '/carte',
    '/scan',
    '/static/css/style.css',
    '/static/js/app.js',
    '/manifest.json',
    '/static/img/icon-192.png'
];

self.addEventListener('install', event => {
    event.waitUntil(
        caches.open(CACHE_NAME).then(cache =>
            cache.addAll(ASSETS).catch(err => console.log('SW cache skip', err))
        )
    );
    self.skipWaiting();
});

self.addEventListener('activate', event => {
    event.waitUntil(
        caches.keys().then(keys =>
            Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))
        )
    );
    self.clients.claim();
});

self.addEventListener('fetch', event => {
    const req = event.request;
    const url = new URL(req.url);

    // API et POST : réseau uniquement (pas de cache)
    if (req.method !== 'GET' || url.pathname.startsWith('/api/')) {
        event.respondWith(
            fetch(req).catch(() =>
                new Response(
                    JSON.stringify({ error: 'offline', message: 'Pas de connexion' }),
                    { status: 503, headers: { 'Content-Type': 'application/json' } }
                )
            )
        );
        return;
    }

    // Pages et assets : network-first, fallback cache
    event.respondWith(
        fetch(req)
            .then(response => {
                if (response && response.status === 200 && response.type === 'basic') {
                    const clone = response.clone();
                    caches.open(CACHE_NAME).then(cache => cache.put(req, clone));
                }
                return response;
            })
            .catch(() =>
                caches.match(req).then(cached => {
                    if (cached) return cached;
                    // Page offline minimale
                    if (req.headers.get('accept') && req.headers.get('accept').includes('text/html')) {
                        return new Response(
                            '<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">' +
                            '<meta name="viewport" content="width=device-width,initial-scale=1">' +
                            '<title>Hors ligne</title></head><body style="font-family:sans-serif;text-align:center;padding:2rem;">' +
                            '<h1>Hors ligne</h1><p>Reconnectez-vous pour utiliser l\'application.</p>' +
                            '<button onclick="location.reload()">Réessayer</button></body></html>',
                            { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
                        );
                    }
                    return new Response('Hors ligne', { status: 503 });
                })
            )
    );
});
