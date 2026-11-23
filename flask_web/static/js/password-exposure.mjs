/* Browser-only protocol. No raw-password, full-hash or suffix request exists. */
export function parseRange(body, suffix) {
    const rows = body.trim().split(/\r?\n/);
    if (!body.trim() || body.length > 1024 * 1024) return { status: 'inconclusive', reason: 'invalid_response' };
    const seen = new Set();
    let count = 0;
    for (const row of rows) {
        const match = /^([A-F0-9]{35}):([0-9]+)$/i.exec(row);
        if (!match) return { status: 'inconclusive', reason: 'invalid_response' };
        const hash = match[1].toUpperCase();
        const value = Number(match[2]);
        if (!Number.isSafeInteger(value) || seen.has(hash)) return { status: 'inconclusive', reason: 'invalid_response' };
        seen.add(hash);
        if (hash === suffix.toUpperCase() && value > 0) count = value;
    }
    return { status: count > 0 ? 'found' : 'not_found', count };
}

export async function passwordExposure(password, { consent = false, cryptoAPI = globalThis.crypto,
    fetcher = globalThis.fetch, timeoutMs = 5000, consentRecorder } = {}) {
    const fail = reason => ({ status: 'inconclusive', reason });
    if (consent !== true) return fail('consent_required');
    if (!cryptoAPI?.subtle) return fail('unsupported');
    if (typeof password !== 'string' || !password.length || password.length > 4096) return fail('empty');
    const bytes = new TextEncoder().encode(password);
    let digest;
    try {
        digest = new Uint8Array(await cryptoAPI.subtle.digest('SHA-1', bytes));
    } catch {
        return fail('unsupported');
    } finally {
        bytes.fill(0);
        password = '';
    }
    const hash = Array.from(digest, byte => byte.toString(16).padStart(2, '0')).join('').toUpperCase();
    digest.fill(0);
    // Receipt contains no password, hash, prefix or result. Fail closed before HIBP.
    if (consentRecorder) {
        try { await consentRecorder(); } catch { return fail('consent_log_unavailable'); }
    }
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
        const response = await fetcher('https://api.pwnedpasswords.com/range/' + hash.slice(0, 5), {
            method: 'GET', headers: { 'Add-Padding': 'true' }, cache: 'no-store',
            credentials: 'omit', referrerPolicy: 'no-referrer', redirect: 'error', signal: controller.signal,
        });
        if (response.status === 429) {
            const seconds = Number(response.headers.get('Retry-After'));
            return { ...fail('rate_limited'), retry_after_seconds: Number.isInteger(seconds) && seconds > 0 ? Math.min(seconds, 86400) : 60 };
        }
        if (response.status !== 200) return fail('provider_error');
        const reader = response.body?.getReader();
        if (!reader) return fail('invalid_response');
        const decoder = new TextDecoder();
        let body = '', size = 0;
        while (true) {
            const { value, done } = await reader.read();
            if (done) break;
            size += value.byteLength;
            if (size > 1024 * 1024) {
                await reader.cancel();
                return fail('invalid_response');
            }
            body += decoder.decode(value, { stream: true });
        }
        body += decoder.decode();
        return parseRange(body, hash.slice(5));
    } catch {
        return fail(controller.signal.aborted ? 'timeout' : 'network_error');
    } finally {
        clearTimeout(timer);
    }
}

export function passwordResultState(result) {
    if(result?.status==='found' && Number.isSafeInteger(result.count) && result.count>0)return 'found';
    if(result?.status==='not_found' && result.count===0)return 'not_found';
    return 'inconclusive';
}

export function renderPasswordResult(section,result,messages) {
    const state=passwordResultState(result);
    const message=(state==='inconclusive'?messages.inconclusive+' '+(messages[result?.reason]||''):messages[state])
        .replace(':count',String(state==='found'?result.count:0)).replace(':seconds',String(result?.retry_after_seconds??60));
    const target=section.querySelector('[data-password-result]');
    const template=section.querySelector(`[data-password-result-template="${state}"]`);
    if(target && template){
        const fragment=template.content.cloneNode(true);
        fragment.querySelector('[data-result-summary]').textContent=message;
        target.replaceChildren(fragment);target.hidden=false;
        document.dispatchEvent(new Event('amanlink:result-updated'));
    }
    return message;
}

function attachPassword(lifecycle) {
    for (const section of document.querySelectorAll('[data-password-exposure]')) {
        const form = section.querySelector('[data-password-form]');
        const input = section.querySelector('[data-password-input]');
        const consent = section.querySelector('[data-password-consent]');
        const submit = section.querySelector('[data-password-submit]');
        const status = section.querySelector('[data-password-status]');
        const messages = JSON.parse(section.dataset.messages);
        const supported = globalThis.isSecureContext && Boolean(globalThis.crypto?.subtle);
        if (supported) {
            input.disabled = consent.disabled = submit.disabled = false;
            status.textContent = '';
        }
        let busy = false, generation=0;
        const clearResult=()=>{generation++;const target=section.querySelector('[data-password-result]');if(target){target.replaceChildren();target.hidden=true;document.dispatchEvent(new Event('amanlink:result-updated'));}};
        form.addEventListener('submit', async event => {
            event.preventDefault();
            if (busy) return;
            if (!supported) { status.textContent = messages.unsupported; return; }
            if (!consent.checked) { status.textContent = messages.consent_required; return; }
            busy = true;
            clearResult();const current=generation;
            submit.disabled = true;
            status.textContent = messages.loading;
            const pending = passwordExposure(input.value, { consent: true, consentRecorder: async () => {
                const controller = new AbortController();
                const timer = setTimeout(() => controller.abort(), 5000);
                try {
                    const url = new URL(section.dataset.consentUrl, location.href);
                    if (url.origin !== location.origin) throw new Error('invalid consent endpoint');
                    const response = await fetch(url, { method: 'POST', credentials: 'same-origin', cache: 'no-store',
                        redirect: 'error', referrerPolicy: 'no-referrer', signal: controller.signal,
                        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json',
                            'X-CSRF-TOKEN': document.querySelector('meta[name="csrf-token"]').content },
                        body: JSON.stringify({ consent: true }) });
                    if (!response.ok || (await response.json()).recorded !== true) throw new Error('receipt unavailable');
                } finally { clearTimeout(timer); }
            } });
            input.value = '';
            input.disabled = true;
            try {
                const result = await pending;
                if(current===generation)status.textContent=renderPasswordResult(section,result,messages);
            } finally {
                busy = false;
                input.disabled = submit.disabled = false;
                consent.checked = false;
            }
        });
        lifecycle.listen(globalThis, 'pagehide', () => { input.value = ''; clearResult(); });
    }
}

if (typeof document !== 'undefined') {
    if (window.AmanLinkPages) window.AmanLinkPages.register('password-exposure', attachPassword);
    else attachPassword({listen: (target, ...args) => target.addEventListener(...args)});
}
