// No page cache, input persistence, prefetching, or scan replay.
export function internalDestination(href, current, { download = false, target = '', method = 'GET' } = {}) {
    if (!href || download || (target && target !== '_self')) return null;
    const url = new URL(href, current);
    if (!['http:', 'https:'].includes(url.protocol) || url.origin !== new URL(current).origin) return null;
    if (/^\/auth\/(google|facebook)(\/|$)/.test(url.pathname)) return null;
    if (/\.(csv|json|zip|pdf)$|\/(download|export|template)$/.test(url.pathname)) return null;
    const here = new URL(current);
    if (method === 'GET' && url.pathname === here.pathname && url.search === here.search && url.hash) return null;
    return url;
}

export function historyDestination(method, requested, response, current) {
    // Only a GET destination may enter history. POST output stays at the last GET URL.
    if (method !== 'GET' && !response.redirected) return current;
    const destination = new URL(response.url || requested, current);
    return destination.origin === new URL(current).origin ? destination.href : current;
}

export function normalizeSearch(value) {
    return value.normalize('NFKD').toLocaleLowerCase().replace(/[\p{M}\u0640]/gu, '').trim();
}

export class TransitionCoordinator {
    constructor(fetcher = (...args) => globalThis.fetch(...args), clock=()=>performance.now()) { this.fetcher = fetcher; this.clock=clock; this.sequence = 0; }
    run(url, options = {}) {
        const key=(options.method||'GET')==='GET'?JSON.stringify([url,Object.entries(options.headers||{}).sort()]):null;
        if(key && this.pendingGet?.key===key && this.controller && !this.controller.signal.aborted)return this.pendingGet.promise;
        const promise=this.request(url,options);
        if(key){
            this.pendingGet={key,promise};
            const clear=()=>{if(this.pendingGet?.promise===promise)this.pendingGet=null;};
            promise.then(clear,clear);
        }
        return promise;
    }
    async request(url, options = {}) {
        this.cancel();
        const controller = new AbortController();
        this.controller = controller;
        const sequence = ++this.sequence;
        // A finite timeout includes response body reads. No duplicate POST retries.
        const timer = setTimeout(() => controller.abort(), options.method === 'POST' ? 180000 : 30000);
        try {
            const started=this.clock();
            const response = await this.fetcher(url, { ...options, signal: controller.signal,
                credentials: 'same-origin', cache: 'no-store', headers: { Accept: 'text/html', ...options.headers } });
            const headersReceived=this.clock();
            if (response.url && new URL(response.url).origin !== new URL(url).origin) throw new Error('external_redirect');
            if (!response.headers.get('content-type')?.includes('text/html')) throw new Error('unsupported_response');
            const html = await response.text();
            const bodyReceived=this.clock();
            if (sequence !== this.sequence || controller.signal.aborted) return null;
            return { html, response, timings:{headersMs:headersReceived-started,bodyMs:bodyReceived-headersReceived} };
        } finally { clearTimeout(timer); if (sequence === this.sequence) this.controller = null; }
    }
    cancel() { this.controller?.abort(); this.controller = null; this.pendingGet=null; this.sequence++; }
}
