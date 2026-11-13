/* Small, progressive enhancements. Every scan also works without JavaScript. */
document.addEventListener('DOMContentLoaded', () => {
    const menuToggle = document.querySelector('.menu-toggle');
    const menu = document.getElementById('header-menu');
    if (menuToggle && menu) {
        const mobile = window.matchMedia('(max-width: 900px)');
        const header = menuToggle.closest('.header');
        const isOpen = () => menuToggle.getAttribute('aria-expanded') === 'true';
        const setOpen = (open) => {
            if (!open && mobile.matches && menu.contains(document.activeElement)) {
                menuToggle.focus({preventScroll: true});
            }
            menuToggle.setAttribute('aria-expanded', String(open));
            menu.inert = mobile.matches && !open;
        };
        const syncMenu = () => {
            menuToggle.hidden = !mobile.matches;
            setOpen(false);
        };

        menuToggle.addEventListener('click', () => setOpen(!isOpen()));
        document.addEventListener('click', event => {
            if (isOpen() && (!header.contains(event.target) || event.target.closest('#header-menu a'))) {
                setOpen(false);
            }
        });
        document.addEventListener('keydown', event => {
            if (event.key === 'Escape' && isOpen()) setOpen(false);
        });
        mobile.addEventListener('change', syncMenu);
        syncMenu();
    }

    document.querySelectorAll('[data-print-report]').forEach(button => button.addEventListener('click', () => {
        document.querySelectorAll('.technical-response').forEach(section => { section.open = true; });
        window.print();
    }));
    const badge = document.querySelector('[data-family-count]');
    if (badge) {
        let last = 0;
        let latestId = null;
        const refresh = async () => {
            if (document.hidden) return;
            try {
                const response = await fetch(badge.dataset.alertUrl, {headers: {Accept: 'application/json'}, cache: 'no-store'});
                if (!response.ok) return;
                const data = await response.json();
                badge.textContent = data.unread ? `(${data.unread})` : '';
                badge.closest('a').setAttribute('aria-label', `Family Circle, ${data.unread} unread alerts`);
                if (data.unread > last) badge.closest('a').classList.add('has-alert');
                else if (!data.unread) badge.closest('a').classList.remove('has-alert');
                const latest = data.latest.find(item => !item.read_at);
                if (latest && latest.id !== latestId) {
                    let notice = document.querySelector('[data-family-notice]');
                    if (!notice) {
                        notice = document.createElement('div');
                        notice.dataset.familyNotice = '';
                        notice.className = 'family-alert is-unread';
                        notice.setAttribute('role', 'status');
                        document.querySelector('main').prepend(notice);
                    }
                    notice.replaceChildren();
                    const text = document.createElement('span');
                    text.textContent = `Family safety alert: ${latest.data.member_name} received a red result. `;
                    const link = document.createElement('a');
                    link.href = badge.closest('a').href;
                    link.textContent = 'Review safety alerts →';
                    notice.append(text, link);
                    latestId = latest.id;
                }
                last = data.unread;
            } catch (_) { /* Keep navigation usable when offline. */ }
        };
        refresh();
        setInterval(refresh, 15000);
        document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
    }
    const dashboard = document.querySelector('[data-threat-dashboard]');
    if (dashboard) {
        const initial = JSON.parse(dashboard.dataset.initial);
        const colors = ['#b54746', '#bd8c28', '#28634f'];
        const charts = typeof Chart === 'undefined' ? [] : [
            new Chart(dashboard.querySelector('[data-level-chart]'), {type: 'doughnut', data: {labels: ['Potential threat', 'Use caution', 'No warning'], datasets: [{data: Object.values(initial.levels), backgroundColor: colors}]}, options: {responsive: true, maintainAspectRatio: false}}),
            new Chart(dashboard.querySelector('[data-daily-chart]'), {type: 'line', data: {labels: Object.keys(initial.daily), datasets: [{label: 'Saved scans', data: Object.values(initial.daily), borderColor: '#28634f', tension: 0.25}]}, options: {responsive: true, maintainAspectRatio: false, scales: {y: {beginAtZero: true, ticks: {precision: 0}}}}})
        ];
        const rows = (selector, entries, empty) => {
            const body = dashboard.querySelector(selector);
            body.replaceChildren();
            if (!entries.length) entries = [[empty, '']];
            entries.forEach(([label, value]) => {
                const row = document.createElement('tr');
                [label, value].forEach(text => { const cell = document.createElement('td'); cell.textContent = text; row.appendChild(cell); });
                body.appendChild(row);
            });
        };
        setInterval(async () => {
            if (document.hidden) return;
            const status = dashboard.querySelector('[data-intel-status]');
            try {
                const response = await fetch(dashboard.dataset.source, {headers: {Accept: 'application/json'}, cache: 'no-store'});
                if (!response.ok) throw new Error();
                const data = await response.json();
                rows('[data-level-rows]', Object.entries(data.levels).map(([key, value]) => [key.replaceAll('_', ' '), value]));
                rows('[data-day-rows]', Object.entries(data.daily));
                rows('[data-domain-rows]', Object.entries(data.domains), 'No matching domains in this period.');
                charts.forEach((chart, index) => { const values = index ? data.daily : data.levels; if (index) chart.data.labels = Object.keys(values); chart.data.datasets[0].data = Object.values(values); chart.update('none'); });
                status.textContent = 'Updated ' + new Date().toLocaleTimeString(undefined, {timeZone: dashboard.dataset.timezone});
            } catch (_) { status.textContent = 'Refresh unavailable · showing last data'; }
        }, 30000);
    }
    const search = document.querySelector('#tool-search');
    if (search) {
        search.addEventListener('input', () => {
            const term = search.value.trim().toLowerCase();
            let matches = 0;
            document.querySelectorAll('[data-scan-card]').forEach(card => {
                card.hidden = !card.dataset.search.includes(term);
                if (!card.hidden) matches++;
            });
            document.querySelector('.search-empty').hidden = matches > 0;
        });
    }

    document.querySelectorAll('input[type="file"]').forEach(input => {
        const upload = input.closest('.file-upload');
        const label = upload?.querySelector('.file-upload__text');
        if (!upload || !label) return;
        const originalLabel = label.textContent;
        label.setAttribute('aria-live', 'polite');
        input.addEventListener('change', () => {
            const file = input.files[0];
            input.setCustomValidity('');
            upload.classList.toggle('has-file', !!file);
            label.textContent = file ? file.name : originalLabel;
            if (file && Number(input.dataset.maxSize) && file.size > Number(input.dataset.maxSize)) {
                const limit = Number(input.dataset.maxSize) / 1024 / 1024;
                input.setCustomValidity(`Please choose a file smaller than ${limit} MB.`);
                label.textContent = `${file.name} — exceeds the ${limit} MB limit`;
                input.reportValidity();
            }
        });
        ['dragenter', 'dragover'].forEach(event => upload.addEventListener(event, () => upload.classList.add('is-dragging')));
        ['dragleave', 'drop'].forEach(event => upload.addEventListener(event, () => upload.classList.remove('is-dragging')));
    });

    document.querySelectorAll('.scan-form').forEach(form => {
        const button = form.querySelector('button[type="submit"]');
        if (!button) return;
        const originalContent = button.innerHTML;
        const reset = () => {
            button.disabled = false;
            button.classList.remove('btn--loading');
            button.innerHTML = originalContent;
            form.removeAttribute('aria-busy');
        };
        window.addEventListener('pageshow', reset);
        form.addEventListener('submit', () => {
            button.disabled = true;
            button.classList.add('btn--loading');
            button.textContent = form.dataset.loadingText || 'Checking…';
            form.setAttribute('aria-busy', 'true');
        });
    });
});

document.addEventListener('DOMContentLoaded', () => {
    const input = document.querySelector('#screenshot');
    const button = document.querySelector('#extract-screenshot');
    const preview = document.querySelector('#screenshot-preview');
    const status = document.querySelector('#ocr-status');
    const text = document.querySelector('#message-text');
    const qrEvidence = document.querySelector('#qr-evidence');
    const qrPanel = document.querySelector('#qr-extraction');
    const qrList = document.querySelector('#qr-extraction-links');
    if (!input || !button) return;
    let previewUrl;
    input.addEventListener('change', () => {
        if (previewUrl) URL.revokeObjectURL(previewUrl);
        const file = input.files[0];
        qrEvidence.value = '';
        qrPanel.hidden = true;
        qrList.replaceChildren();
        text.required = true;
        button.disabled = !file;
        preview.hidden = true;
        if (!file) return;
        if (!['image/png','image/jpeg','image/webp'].includes(file.type) || file.size > 5 * 1024 * 1024) {
            status.textContent = 'Choose a PNG, JPEG, or WebP screenshot smaller than 5 MB.';
            button.disabled = true;
            return;
        }
        previewUrl = URL.createObjectURL(file);
        preview.src = previewUrl;
        preview.hidden = false;
        status.textContent = 'Ready. Extract text locally, then review it before analysis.';
    });
    button.addEventListener('click', async () => {
        if (!input.files[0]) return;
        const form = new FormData();
        form.append('image', input.files[0]);
        button.disabled = true;
        status.textContent = 'Reading the screenshot locally…';
        try {
            const response = await fetch(input.dataset.extractUrl, {method:'POST', body:form, headers:{'X-CSRF-TOKEN':document.querySelector('meta[name="csrf-token"]').content,'Accept':'application/json'}, credentials:'same-origin'});
            const result = await response.json();
            if (!response.ok) throw new Error(result.message || 'Screenshot extraction failed. Try a clearer crop.');
            text.value = result.text || '';
            qrEvidence.value = result.qr_evidence || '';
            const qrUrls = Array.isArray(result.qr_urls) ? result.qr_urls : [];
            qrList.replaceChildren();
            qrUrls.forEach(url => { const item = document.createElement('li'); item.textContent = url; qrList.appendChild(item); });
            qrPanel.hidden = qrUrls.length === 0;
            text.required = !qrEvidence.value;
            text.focus();
            status.textContent = result.warning || 'Review the extracted text, then analyze.';
        } catch (error) { status.textContent = error.message || 'Could not extract text. Paste the message instead.'; }
        finally { button.disabled = false; }
    });
});

document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('[data-google-avatar]').forEach(image => {
        const fallback = () => { image.hidden = true; };
        image.addEventListener('error', fallback, {once:true});
        if (image.complete && image.naturalWidth === 0) fallback();
    });
});
