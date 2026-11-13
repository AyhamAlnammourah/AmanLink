/* Only public shell assets. Never cache authenticated HTML, APIs, results, or POSTs. */
const VERSION = 'amanlink-public-shell-security-3';
const PUBLIC = ['/offline.html', '/css/app.css', '/css/legal.css', '/js/offline.js', '/js/vendor/jsQR.js', '/favicon.svg', '/manifest.webmanifest', '/icons/amanlink-192.png', '/icons/amanlink-512.png'];
self.addEventListener('install', event => event.waitUntil(caches.open(VERSION).then(cache => cache.addAll(PUBLIC))));
self.addEventListener('activate', event => event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('amanlink-public-shell-') && key !== VERSION).map(key => caches.delete(key)))).then(() => self.clients.claim())));
self.addEventListener('fetch', event => {
    const url = new URL(event.request.url);
    if (event.request.method !== 'GET' || url.origin !== self.location.origin) return;
    if (PUBLIC.includes(url.pathname)) {
        event.respondWith(fetch(event.request).then(async response => {
            if (response.ok) await caches.open(VERSION).then(cache => cache.put(url.pathname, response.clone())).catch(() => {});
            return response;
        }).catch(() => caches.match(url.pathname)));
    } else if (event.request.mode === 'navigate') {
        event.respondWith(fetch(event.request).catch(() => caches.match('/offline.html')));
    }
});
