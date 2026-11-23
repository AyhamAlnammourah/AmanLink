/* Page-scoped adapters for React-hosted Laravel forms. Never retains page snapshots. */
(() => {
    const factories = new Map();
    let scopes = [];
    let active = false;
    function mount(factory) {
        const controller = new AbortController();
        const cleanups = [];
        const page = {
            signal: controller.signal,
            onCleanup: callback => cleanups.push(callback),
            listen(target, type, callback, options = {}) {
                target.addEventListener(type, callback, { ...options, signal: controller.signal });
                if (type === 'pagehide') cleanups.push(() => callback(new Event('pagehide')));
            },
        };
        scopes.push(() => { controller.abort(); cleanups.reverse().forEach(callback => { try { callback(); } catch {} }); });
        factory(page);
    }
    window.AmanLinkPages = {
        register(name, factory) { factories.set(name, factory); if (active) mount(factory); },
        mount() { this.dispose(); active = true; factories.forEach(mount); },
        dispose() { active = false; scopes.reverse().forEach(dispose => dispose()); scopes = []; },
    };
    // Native fallback remains enhanced even if the React bundle cannot be loaded.
    document.addEventListener('DOMContentLoaded', () => {
        if (!document.documentElement.hasAttribute('data-react-active')) window.AmanLinkPages.mount();
    }, { once: true });
})();
