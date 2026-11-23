/* React page adapter; native fallback remains supported. */
(function (init) {
    if (typeof window !== 'undefined' && window.AmanLinkPages) window.AmanLinkPages.register('image-privacy', init);
    else {
        const start = () => init({ listen: (target, ...args) => target.addEventListener(...args), onCleanup() {} });
        if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once:true}); else start();
    }
})(function (lifecycle) {
document.querySelectorAll('[data-image-privacy]').forEach(page => {
    const form = page.querySelector('#image-privacy-form');
    const input = form.querySelector('input[type=file]');
    const entry = page.querySelector('[data-image-entry]');
    const result = page.querySelector('[data-image-result]');
    const status = page.querySelector('[data-image-status]');
    let pending;
    let previewUrl;

    function showStatus(message = '', error = false) {
        status.textContent = message;
        status.hidden = !message;
        status.classList.toggle('is-error', error);
    }

    function clear() {
        pending?.abort();
        pending = null;
        if (previewUrl) URL.revokeObjectURL(previewUrl);
        previewUrl = null;
        result.replaceChildren();
        document.dispatchEvent(new Event('amanlink:result-updated'));
        entry.hidden = false;
        form.removeAttribute('aria-busy');
        showStatus();
    }

    function enhanceReport() {
        const map = result.querySelector('[data-image-map]');
        if (map) map.hidden = false;
        const search = result.querySelector('[data-image-search]');
        if (!search) return;
        result.querySelector('[data-image-search-control]').hidden = false;
        const empty = result.querySelector('[data-image-search-empty]');
        const groups = Array.from(result.querySelectorAll('[data-image-group]'), element => ({
            element,
            rows: Array.from(element.querySelectorAll('[data-image-tag]'), row => ({row, text: row.textContent.toLocaleLowerCase()})),
        }));
        let previous;
        search.addEventListener('input', () => {
            const query = search.value.trim().toLocaleLowerCase();
            if (query && !previous) previous = groups.map(group => group.element.open);
            let found = false;
            groups.forEach(({element, rows}, index) => {
                let matches = false;
                rows.forEach(({row, text}) => {
                    row.hidden = !text.includes(query);
                    matches ||= !row.hidden;
                });
                element.hidden = Boolean(query && !matches);
                if (query) element.open = matches;
                else if (previous) element.open = previous[index];
                found ||= matches;
            });
            if (!query) previous = null;
            empty.hidden = !query || found;
        });
    }

    form.addEventListener('submit', async event => {
        if ((event.submitter?.value || 'inspect') !== 'inspect' || !input.files[0]) return;
        event.preventDefault();
        if (pending) return;
        const file = input.files[0];
        const request = new AbortController();
        pending = request;
        form.setAttribute('aria-busy', 'true');
        showStatus(page.dataset.checking);
        const body = new FormData(form);
        body.set('action', 'inspect');

        try {
            const response = await fetch(form.getAttribute('action'), {
                method: 'POST', body, headers: {Accept: 'application/json'},
                credentials: 'same-origin', cache: 'no-store', signal: request.signal,
            });
            const data = await response.json();
            if (pending !== request) return;
            if (!response.ok || typeof data.html !== 'string') {
                showStatus(data.errors?.image?.[0] || data.message || page.dataset.failed, true);
                return;
            }

            const fragment = document.createElement('template');
            fragment.innerHTML = data.html;
            const preview = fragment.content.querySelector('[data-image-preview-img]');
            if (!preview) throw new Error('Missing image result');
            if (previewUrl) URL.revokeObjectURL(previewUrl);
            previewUrl = URL.createObjectURL(file.slice(0, file.size, preview.dataset.mime));
            preview.addEventListener('error', () => {
                preview.closest('[data-image-preview]').hidden = true;
                result.querySelector('[data-image-overview]')?.classList.remove('has-preview');
                showStatus(page.dataset.previewFailed, true);
            }, {once: true});
            preview.src = previewUrl;
            preview.closest('[data-image-preview]').hidden = false;
            fragment.content.querySelector('[data-image-overview]').classList.add('has-preview');
            result.replaceChildren(fragment.content);
            document.dispatchEvent(new Event('amanlink:result-updated'));
            entry.hidden = true;
            enhanceReport();
            showStatus();
            result.querySelector('[data-image-heading]').focus();
        } catch {
            if (pending === request) showStatus(page.dataset.failed, true);
        } finally {
            if (pending === request) {
                pending = null;
                form.removeAttribute('aria-busy');
            }
        }
    });

    input.addEventListener('change', () => {
        if (pending || result.firstElementChild) clear();
        else showStatus();
    });
    result.addEventListener('click', event => {
        const reset = event.target.closest('[data-image-reset]');
        if (reset && previewUrl) {
            event.preventDefault();
            clear();
            input.value = '';
            input.dispatchEvent(new Event('change', {bubbles: true}));
            input.focus();
            return;
        }
        const technical = event.target.closest('a[href="#image-report-technical"]');
        if (technical) result.querySelector('[data-image-technical]').open = true;
        const loadMap = event.target.closest('[data-image-load-map]');
        if (!loadMap) return;
        const map = loadMap.closest('[data-image-map]');
        const frame = map.querySelector('[data-image-map-frame]');
        const link = map.querySelector('[data-image-map-link]');
        frame.src = loadMap.dataset.mapSrc;
        link.href = link.dataset.mapHref;
        frame.hidden = link.hidden = map.querySelector('[data-image-map-credit]').hidden = false;
        loadMap.hidden = true;
        link.focus();
    });
    lifecycle.listen(window, 'pagehide', () => {
        clear();
        input.value = '';
        input.dispatchEvent(new Event('change', {bubbles: true}));
    });
    enhanceReport();
});

});
