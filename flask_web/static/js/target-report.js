/* Interactive tabs and copy controls for the AmanLink Link Scan technical dashboard. */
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

    function mountTargetReport(page) {
        const root = document.querySelector('.link-report');
        if (!root) {
            return;
        }
        const timers = new WeakMap();

        root.querySelectorAll('[data-technical-tabs]').forEach(container => {
            const tabs = [...container.querySelectorAll('[role="tab"]')];
            const panels = [...container.querySelectorAll('[role="tabpanel"]')];
            if (!tabs.length || !panels.length) {
                return;
            }

            const activate = (nextTab, moveFocus = false) => {
                const targetId = nextTab.getAttribute('aria-controls');
                tabs.forEach(tab => {
                    const selected = tab === nextTab;
                    tab.setAttribute('aria-selected', selected ? 'true' : 'false');
                    tab.tabIndex = selected ? 0 : -1;
                    tab.classList.toggle('is-active', selected);
                });
                panels.forEach(panel => {
                    const match = panel.id === targetId;
                    panel.hidden = !match;
                    panel.classList.toggle('is-active', match);
                });
                if (moveFocus) {
                    nextTab.focus();
                }
            };

            tabs.forEach((tab, index) => {
                page.listen(tab, 'click', () => activate(tab, false));
                page.listen(tab, 'keydown', event => {
                    const rtl = getComputedStyle(container).direction === 'rtl';
                    let nextIndex = null;
                    if (event.key === 'ArrowRight') {
                        nextIndex = rtl ? (index - 1 + tabs.length) % tabs.length : (index + 1) % tabs.length;
                    } else if (event.key === 'ArrowLeft') {
                        nextIndex = rtl ? (index + 1) % tabs.length : (index - 1 + tabs.length) % tabs.length;
                    } else if (event.key === 'Home') {
                        nextIndex = 0;
                    } else if (event.key === 'End') {
                        nextIndex = tabs.length - 1;
                    }
                    if (nextIndex !== null) {
                        event.preventDefault();
                        activate(tabs[nextIndex], true);
                    }
                });
            });
        });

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
                    const timer = setTimeout(() => {
                        button.removeAttribute('data-copied');
                        if (labelNode && defaultLabel) {
                            labelNode.textContent = defaultLabel;
                        }
                    }, 1800);
                    timers.set(button, timer);
                    page.onCleanup(() => clearTimeout(timer));
                }).catch(() => {});
            });
        });
    }

    if (window.AmanLinkPages && typeof window.AmanLinkPages.register === 'function') {
        window.AmanLinkPages.register('target-report', mountTargetReport);
    } else {
        document.addEventListener('DOMContentLoaded', () => {
            const controller = new AbortController();
            mountTargetReport({
                onCleanup: () => {},
                listen: (target, type, callback, options = {}) => target.addEventListener(type, callback, { ...options, signal: controller.signal }),
            });
        }, { once: true });
    }
})();
