/* React page adapter; native fallback remains supported. */
(function (init) {
    if (typeof window !== 'undefined' && window.AmanLinkPages) window.AmanLinkPages.register('family-alerts', init);
    else {
        const start = () => init({ listen: (target, ...args) => target.addEventListener(...args), onCleanup() {} });
        if (!document.readyState || document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once:true}); else start();
    }
})(function (lifecycle) {
/* Live in-app family alerts. Only notification IDs are kept in memory between checks. */
(() => {
    // The persistent React panel owns polling and synchronizes the family inbox itself.
    if (document.querySelector('[data-notifications-react]')) return;
    const bell = document.querySelector('[data-family-bell]');
    if (!bell) return;
    const badge = bell.querySelector('[data-family-badge]');
    const toast = document.querySelector('[data-family-toast]');
    const announcement = document.querySelector('[data-family-live]');
    const readForm = document.querySelector('[data-family-read-form]');
    const inbox = document.querySelector('[data-family-inbox]');
    const number = new Intl.NumberFormat(document.documentElement.lang);
    const interval = 3000;
    let timer;
    let active;
    let seen;
    let inboxSignature;
    let paused = false;
    let stopped = false;

    function closeNotice() {
        toast.hidden = true;
        announcement.textContent = '';
    }
    toast.querySelector('[data-family-dismiss]').addEventListener('click', () => {
        closeNotice();
        bell.focus({preventScroll: true});
    });
    toast.querySelector('a').addEventListener('click', closeNotice);

    function drawInbox(latest, hasOlder) {
        if (!inbox) return;
        const signature = JSON.stringify([hasOlder, ...latest.map(({id, unread}) => [id, unread])]);
        if (inboxSignature === signature) return;
        inboxSignature = signature;
        const template = inbox.querySelector('[data-family-template]');
        const rows = latest.map(alert => {
            const row = template.content.firstElementChild.cloneNode(true);
            row.dataset.familyAlertId = alert.id;
            row.querySelector('[data-family-alert-member]').textContent = alert.member;
            row.querySelector('[data-family-alert-unread]').hidden = !alert.unread;
            const check = row.querySelector('[data-family-alert-check]');
            check.hidden = !alert.check;
            check.textContent = alert.check || '';
            const time = row.querySelector('[data-family-alert-time]');
            time.dateTime = alert.datetime;
            time.textContent = alert.time;
            return row;
        });
        inbox.querySelector('[data-family-list]').replaceChildren(...rows);
        inbox.querySelector('[data-family-empty]').hidden = latest.length > 0;
        inbox.querySelector('[data-family-older]').hidden = !hasOlder;
    }

    function show({unread, latest, has_older: hasOlder}) {
        if (!Number.isSafeInteger(unread) || unread < 0 || !Array.isArray(latest)) {
            throw new Error('Unread data unavailable');
        }

        badge.hidden = unread === 0;
        badge.textContent = unread > 99 ? number.format(99) + '+' : number.format(unread);
        if (readForm) readForm.hidden = unread === 0;
        drawInbox(latest, hasOlder);

        if (seen && latest.some(alert => alert.unread && !seen.has(alert.id))) {
            announcement.textContent = toast.dataset.message;
            toast.hidden = false;
        } else if (unread === 0) {
            closeNotice();
        }
        seen = new Set(latest.map(alert => alert.id));
    }

    async function refresh() {
        clearTimeout(timer);
        if (active || stopped || paused || document.hidden) return;
        const request = new AbortController();
        active = request;
        const abort = setTimeout(() => request.abort(), 8000);
        let delay = interval;
        try {
            const response = await fetch(inbox ? bell.dataset.source : bell.dataset.summary, {
                headers: {'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest'},
                cache: 'no-store',
                credentials: 'same-origin',
                redirect: 'error',
                signal: request.signal,
            });
            if (response.status === 401 || response.status === 403) {
                stopped = true;
                badge.hidden = true;
                closeNotice();
                return;
            }
            if (!response.ok) throw new Error('Could not update alerts');
            const data = await response.json();
            if (!request.signal.aborted) show(data);
        } catch {
            if (!paused && !document.hidden) delay = 10000;
        } finally {
            clearTimeout(abort);
            active = null;
            if (!stopped && !paused && !document.hidden) timer = setTimeout(refresh, delay);
        }
    }

    function suspend() {
        clearTimeout(timer);
        active?.abort();
    }
    lifecycle.listen(document, 'visibilitychange', () => document.hidden ? suspend() : refresh());
    lifecycle.listen(window, 'focus', refresh);
    lifecycle.listen(window, 'pagehide', () => { paused = true; suspend(); });
    lifecycle.listen(window, 'pageshow', event => { if (event.persisted) { paused = false; refresh(); } });
    refresh();
})();

});
