/* Copy control and authorized inline expert toggle for Simple Mode scan reports. */
(() => {
    function copyText(value) {
        if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
            return navigator.clipboard.writeText(value).catch(() => fallbackCopy(value));
        }
        return Promise.resolve(fallbackCopy(value));
    }

    function fallbackCopy(value) {
        const helper = document.createElement('textarea');
        helper.value = value;
        helper.setAttribute('readonly', '');
        helper.style.position = 'fixed';
        helper.style.opacity = '0';
        document.body.appendChild(helper);
        helper.select();
        let ok = false;
        try {
            ok = document.execCommand('copy');
        } catch {
            ok = false;
        }
        helper.remove();
        if (!ok) {
            throw new Error('copy_failed');
        }
    }

    function mountSimpleReport(page) {
        const root = document.querySelector('[data-simple-report]');
        if (!root) {
            return;
        }
        const timers = new WeakMap();

        root.querySelectorAll('[data-copy-value]').forEach(button => {
            page.listen(button, 'click', () => {
                const value = button.getAttribute('data-copy-value') || '';
                if (!value) {
                    return;
                }
                const labelNode = button.querySelector('[data-copy-label]');
                const defaultLabel = button.getAttribute('data-copy-default') || '';
                const copiedLabel = button.getAttribute('data-copy-done') || defaultLabel;
                copyText(value).then(() => {
                    button.setAttribute('data-copied', 'true');
                    if (labelNode && copiedLabel) {
                        labelNode.textContent = copiedLabel;
                    }
                    const existing = timers.get(button);
                    if (existing) {
                        clearTimeout(existing);
                    }
                    timers.set(button, setTimeout(() => {
                        button.removeAttribute('data-copied');
                        if (labelNode && defaultLabel) {
                            labelNode.textContent = defaultLabel;
                        }
                    }, 1800));
                }).catch(() => {});
            });
        });

        const toggle = root.querySelector('[data-toggle-expert]');
        const panel = root.querySelector('[data-expert-inline-panel]');
        if (toggle && panel) {
            page.listen(toggle, 'click', () => {
                const open = panel.hidden;
                panel.hidden = !open;
                toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
                if (open) {
                    panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            });
        }
    }

    if (typeof window !== 'undefined' && window.AmanLinkPages) {
        window.AmanLinkPages.register('simple-report', mountSimpleReport);
    } else {
        const start = () => mountSimpleReport({
            listen: (target, ...args) => target.addEventListener(...args),
            onCleanup() {},
        });
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', start, { once: true });
        } else {
            start();
        }
    }
})();
