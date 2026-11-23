// Event-driven motion policy. CSS performs the animation; there is no JavaScript frame loop.
export function attachHomeMotion(root, { document=globalThis.document,
    media=globalThis.matchMedia?.('(prefers-reduced-motion: reduce)'),
    Observer=globalThis.IntersectionObserver, onChange=()=>{}, heroSelector='.studio-hero', initialPaused=false } = {}) {
    const hero=root.querySelector(heroSelector);
    const reveals=[...root.querySelectorAll('[data-motion-reveal]')];
    let paused=Boolean(initialPaused), inView=false, disposed=false, observer;
    let supported=typeof Observer==='function';
    function showAll() { reveals.forEach(node=>{node.dataset.motionReveal='visible';observer?.unobserve(node);}); }
    function update() {
        if(disposed)return;
        const reduced=Boolean(media?.matches);
        root.dataset.motion=supported && inView && !document.hidden && !reduced && !paused ? 'playing':'paused';
        root.dataset.motionPaused=String(paused);
        if(reduced || paused || !supported)showAll();
        onChange({paused,reduced,supported});
    }
    if(supported) try {
        observer=new Observer(entries=>{
            if(disposed)return;
            for(const entry of entries) {
                if(entry.target===hero)inView=entry.isIntersecting;
                else if(entry.isIntersecting) {
                    entry.target.dataset.motionReveal='visible';observer.unobserve(entry.target);
                }
            }
            update();
        },{threshold:0.08});
        if(hero)observer.observe(hero);
        for(const node of reveals) {
            // Only defer content below the viewport; never hide already visible/above-fold content.
            if(!media?.matches && node.getBoundingClientRect().top>=document.documentElement.clientHeight) {
                node.dataset.motionReveal='pending';observer.observe(node);
            } else node.dataset.motionReveal='visible';
        }
    } catch { observer?.disconnect();observer=null;supported=false; }
    const focus=event=>{
        const node=event.target.closest?.('[data-motion-reveal]');
        if(node && root.contains(node)) {node.dataset.motionReveal='visible';observer?.unobserve(node);}
    };
    root.addEventListener('focusin',focus);
    document.addEventListener('visibilitychange',update);
    if(media?.addEventListener)media.addEventListener('change',update);else media?.addListener?.(update);
    update();
    return {
        toggle() { paused=!paused;update(); },
        dispose() {
            disposed=true;observer?.disconnect();document.removeEventListener('visibilitychange',update);root.removeEventListener('focusin',focus);
            if(media?.removeEventListener)media.removeEventListener('change',update);else media?.removeListener?.(update);
            root.dataset.motion='paused';
            reveals.forEach(node=>{node.dataset.motionReveal='visible';});
        },
    };
}
