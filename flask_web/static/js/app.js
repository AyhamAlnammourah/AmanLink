/* React page adapter; native fallback remains supported. */
(function (init) {
    if (typeof window !== 'undefined' && window.AmanLinkPages) window.AmanLinkPages.register('app', init);
    else {
        const start = () => init({ listen: (target, ...args) => target.addEventListener(...args), onCleanup() {} });
        if (!document.readyState || document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once:true}); else start();
    }
})(function (lifecycle) {
/* Small, progressive enhancements. Every scan also works without JavaScript. */
const readUiMessages = () => JSON.parse(document.body?.dataset?.uiMessages || '{}');
(() => {
    const ui = readUiMessages();
    const fontScale = Math.max(100, Math.min(200, Number(document.body?.dataset.fontScale) || 100));
    if (document.documentElement) {
        document.documentElement.style.fontSize = fontScale + '%';
        document.documentElement.classList.toggle('reading-enlarged', fontScale >= 150);
    }

    const contents = document.querySelector('[data-policy-contents]');
    if (contents) contents.open = !window.matchMedia('(max-width: 720px)').matches;

    const menuToggle = document.querySelector('.menu-toggle');
    const menu = document.getElementById('header-menu');
    if (menuToggle && menu) {
        const mobile = window.matchMedia('(max-width: ' + Math.round(1180 * fontScale / 100) + 'px)');
        const header = menuToggle.closest('.header');
        const isOpen = () => menuToggle.getAttribute('aria-expanded') === 'true';
        const setOpen = (open) => {
            if (!open && mobile.matches && menu.contains(document.activeElement)) {
                menuToggle.focus({preventScroll: true});
            }
            menuToggle.setAttribute('aria-expanded', String(open));
            menu.hidden = mobile.matches && !open;
            menu.inert = mobile.matches && !open;
        };
        const syncMenu = () => {
            header.classList.toggle('is-compact', mobile.matches);
            menuToggle.hidden = !mobile.matches;
            setOpen(false);
        };

        menuToggle.addEventListener('click', () => setOpen(!isOpen()));
        lifecycle.listen(document, 'click', event => {
            if (isOpen() && (!header.contains(event.target) || event.target.closest('#header-menu a'))) {
                setOpen(false);
            }
        });
        lifecycle.listen(document, 'keydown', event => {
            if (event.key === 'Escape' && isOpen()) setOpen(false);
        });
        lifecycle.listen(mobile, 'change', syncMenu);
        syncMenu();
    }

    document.querySelectorAll('[data-print-report]').forEach(button => button.addEventListener('click', () => {
        document.querySelectorAll('.technical-response').forEach(section => { section.open = true; });
        window.print();
    }));
    document.querySelectorAll('[data-directory-copy]').forEach(button => {
        if (!navigator.clipboard?.writeText) return;
        button.hidden = false;
        button.addEventListener('click', async () => {
            const status = button.nextElementSibling;
            try {
                await navigator.clipboard.writeText(button.dataset.directoryCopy);
                status.textContent = button.dataset.copied;
            } catch {
                status.textContent = button.dataset.copyFailed;
            }
        });
    });

    const dashboard = document.querySelector('[data-threat-dashboard]');
    if (dashboard) {
        const initial = JSON.parse(dashboard.dataset.initial);
        const colors = ['#b54746', '#bd8c28', '#28634f'];
        const hasCharts = typeof Chart !== 'undefined';
        if (hasCharts) {
            dashboard.querySelectorAll('.admin-chart').forEach(container => { container.hidden = false; });
            dashboard.querySelector('[data-chart-data]').open = false;
        }
        const charts = !hasCharts ? [] : [
            new Chart(dashboard.querySelector('[data-level-chart]'), {type: 'doughnut', data: {labels: Object.keys(initial.levels).map(key => ui.levels?.[key] || key), datasets: [{data: Object.values(initial.levels), backgroundColor: colors}]}, options: {responsive: true, maintainAspectRatio: false}}),
            new Chart(dashboard.querySelector('[data-daily-chart]'), {type: 'line', data: {labels: Object.keys(initial.daily), datasets: [{label: ui.chart?.saved_scans || 'Saved scans', data: Object.values(initial.daily), borderColor: '#28634f', tension: 0.25}]}, options: {responsive: true, maintainAspectRatio: false, scales: {y: {beginAtZero: true, ticks: {precision: 0}}}}})
        ];
        const rows = (selector, entries, empty) => {
            const body = dashboard.querySelector(selector);
            body.replaceChildren();
            if (!entries.length && empty) {
                const cell = body.insertRow().insertCell();
                cell.colSpan = 2;
                cell.textContent = empty;
                return;
            }
            entries.forEach(([label, value]) => {
                const row = body.insertRow();
                const key = document.createElement('th');
                key.scope = 'row';
                const name = document.createElement('bdi');
                name.textContent = label;
                key.appendChild(name);
                row.appendChild(key);
                row.insertCell().textContent = value;
            });
        };
        const refreshTimer = setInterval(async () => {
            if (document.hidden) return;
            const status = dashboard.querySelector('[data-intel-status]');
            try {
                const response = await fetch(dashboard.dataset.source, {headers: {Accept: 'application/json', 'X-Requested-With': 'XMLHttpRequest'}, cache: 'no-store'});
                if (!response.ok) throw new Error();
                const data = await response.json();
                rows('[data-level-rows]', Object.entries(data.levels).map(([key, value]) => [ui.levels?.[key] || key.replaceAll('_', ' '), value]));
                rows('[data-day-rows]', Object.entries(data.daily));
                rows('[data-domain-rows]', Object.entries(data.domains), ui.chart?.empty_domains || 'No matching domains in this period.');
                charts.forEach((chart, index) => { const values = index ? data.daily : data.levels; if (index) chart.data.labels = Object.keys(values); else chart.data.labels = Object.keys(values).map(key => ui.levels?.[key] || key); chart.data.datasets[0].data = Object.values(values); chart.update('none'); });
                const time = new Date().toLocaleTimeString(document.documentElement.lang, {timeZone: dashboard.dataset.timezone});
                status.textContent = (ui.chart?.updated || 'Updated :time').replace(':time', time);
            } catch (_) { status.textContent = ui.chart?.offline || 'Refresh unavailable · showing last data'; }
        }, 30000);
        lifecycle.onCleanup(() => { clearInterval(refreshTimer); charts.forEach(chart => chart.destroy()); });
    }
    const search = document.querySelector('#tool-search');
    if (search) {
        const normalize = text => text.normalize('NFKD').toLocaleLowerCase(document.documentElement.lang)
            .replace(/\p{M}|\u0640/gu, '').trim();
        const cards = [...document.querySelectorAll('[data-scan-card]')].map(card => ({
            card,
            keywords: normalize(card.textContent + ' ' + card.dataset.search),
        }));
        search.addEventListener('input', () => {
            const terms = normalize(search.value).split(/\s+/);
            let matches = 0;
            cards.forEach(({card, keywords}) => {
                card.hidden = !terms.every(term => keywords.includes(term));
                if (!card.hidden) matches++;
            });
            document.querySelector('.search-empty').hidden = matches > 0;
        });
    }

    const report = document.querySelector('[data-report-form]');
    if (report) {
        const category = report.querySelector('#report-category');
        const field = report.querySelector('[data-report-reference]');
        const target = report.querySelector('#report-target');
        const label = report.querySelector('[data-report-label]');
        const hint = report.querySelector('[data-report-message]');
        const updateTarget = () => {
            const isMessage = category.value === 'message';
            field.hidden = isMessage;
            hint.hidden = !isMessage;
            target.disabled = isMessage;
            target.required = !isMessage;
            if (isMessage) {
                target.value = '';
            } else {
                const isPhone = category.value === 'phone';
                label.textContent = isPhone ? label.dataset.phoneLabel : label.dataset.urlLabel;
                target.inputMode = isPhone ? 'tel' : 'url';
            }
        };
        category.addEventListener('change', updateTarget);
        updateTarget();
    }

    document.querySelectorAll('.scan-form').forEach(form => {
        const button = form.querySelector('button[type="submit"]');
        if (!button) return;
        const originalContent = button.innerHTML;
        const reset = () => {
            button.disabled = false;
            button.innerHTML = originalContent;
            form.removeAttribute('aria-busy');
        };
        lifecycle.listen(window, 'pageshow', reset);
        form.addEventListener('submit', () => {
            button.disabled = true;
            button.textContent = form.dataset.loadingText || ui.upload?.checking || 'Checking…';
            form.setAttribute('aria-busy', 'true');
        });
    });
})();

(() => {
    const input = document.querySelector('#screenshot');
    const button = document.querySelector('#extract-screenshot');
    if (!input || !button) return;

    const ui = readUiMessages().ocr;
    const preview = document.querySelector('#screenshot-preview');
    const status = document.querySelector('#ocr-status');
    const text = document.querySelector('#message-text');
    const qrEvidence = document.querySelector('#qr-evidence');
    const qrPanel = document.querySelector('#qr-extraction');
    const qrList = document.querySelector('#qr-extraction-links');
    let previewUrl;
    let request;

    lifecycle.onCleanup(() => { request?.abort(); clearPreview(); });
    function clearPreview() {
        if (previewUrl) URL.revokeObjectURL(previewUrl);
        previewUrl = null;
        preview.removeAttribute('src');
        preview.hidden = true;
    }

    input.addEventListener('change', () => {
        request?.abort();
        clearPreview();
        qrEvidence.value = '';
        qrPanel.hidden = true;
        qrList.replaceChildren();
        text.required = true;
        button.disabled = true;

        const file = input.files[0];
        if (!file) {
            status.textContent = status.dataset.emptyMessage;
            return;
        }
        if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || !file.size || file.size > 5 * 1024 * 1024) {
            status.textContent = ui.choose;
            return;
        }
        previewUrl = URL.createObjectURL(file);
        preview.src = previewUrl;
        preview.hidden = false;
        button.disabled = false;
        status.textContent = ui.ready;
    });

    button.addEventListener('click', async () => {
        const file = input.files[0];
        if (!file || !previewUrl) return;
        const controller = new AbortController();
        request = controller;
        const payload = new FormData();
        payload.append('image', file);
        button.disabled = true;
        status.textContent = ui.reading;
        try {
            const response = await fetch(input.dataset.extractUrl, {
                method: 'POST', body: payload, credentials: 'same-origin', signal: controller.signal,
                headers: {'X-CSRF-TOKEN': document.querySelector('meta[name="csrf-token"]').content, 'Accept': 'application/json'},
            });
            const result = await response.json();
            if (controller.signal.aborted) return;
            if (!response.ok) {
                status.textContent = result.message || ui.failed;
                return;
            }
            text.value = result.text || '';
            qrEvidence.value = result.qr_evidence || '';
            const qrUrls = Array.isArray(result.qr_urls) ? result.qr_urls : [];
            qrList.replaceChildren();
            qrUrls.forEach(url => {
                const item = document.createElement('li');
                item.textContent = url;
                qrList.appendChild(item);
            });
            qrPanel.hidden = qrUrls.length === 0;
            text.required = !qrEvidence.value;
            text.focus();
            status.textContent = result.warning || ui.review;
        } catch {
            if (!controller.signal.aborted) status.textContent = ui.error;
        } finally {
            if (request === controller && !controller.signal.aborted) button.disabled = false;
        }
    });

    lifecycle.listen(window, 'pagehide', () => {
        input.value = '';
        input.dispatchEvent(new Event('change', {bubbles: true}));
    });
})();

(() => {
    document.querySelectorAll('[data-google-avatar]').forEach(image => {
        const fallback = () => { image.hidden = true; };
        image.addEventListener('error', fallback, {once:true});
        if (image.complete && image.naturalWidth === 0) fallback();
    });
})();

});
