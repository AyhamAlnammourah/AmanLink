/* Retire the previous AmanLink offline shell on this shared origin. */
self.addEventListener('install', event => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', event => {
    event.waitUntil((async () => {
        const keys = await caches.keys();
        await Promise.all(keys.filter(key => key.startsWith('amanlink-public-shell-')).map(key => caches.delete(key)));
        await self.clients.claim();
        await self.registration.unregister();
    })());
});
