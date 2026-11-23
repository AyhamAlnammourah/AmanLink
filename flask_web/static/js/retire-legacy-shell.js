if ('serviceWorker' in navigator) {
    navigator.serviceWorker.getRegistration('/').then(registration => {
        const worker = registration?.active || registration?.waiting;
        if (worker && new URL(worker.scriptURL).pathname === '/service-worker.js') {
            return registration.update();
        }
    }).catch(() => {});
}
