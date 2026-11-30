import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Icon } from './icons';
import { Home, Catalog } from './screens';
import { TransitionCoordinator, historyDestination, internalDestination } from './navigation.mjs';
import { localizeContext, LocalePreference } from './locale.mjs';
import { Notifications } from './notifications';
import { PageAtmosphere } from './page-atmosphere';
import { attachResultMotion } from './result-motion.mjs';
import { attachMessageEditor } from './message-editor.mjs';
import { LiveScan } from './live-scan';

function readPage(doc, currentContext) {
    const root = doc.querySelector('#amanlink-app');
    const context = root ? JSON.parse(root.dataset.context) : currentContext;
    const main = doc.querySelector('#main');
    const screen = main?.querySelector('[data-react-screen]')?.dataset.reactScreen;
    const copy = (main || doc.body).cloneNode(true);
    copy.querySelectorAll('script:not([type="application/json"]),[data-react-screen]').forEach(node => node.remove());
    return { context, contentLocale:context.locale, title: doc.title, html: copy.innerHTML, screen, hasResult:Boolean(copy.querySelector('[data-result-hero]')),
        hasLinkReport: Boolean(copy.querySelector('#link-report-title')),
        family: doc.querySelector('[data-family-shell]')?.innerHTML || '',
        body: { ...doc.body.dataset },
        scripts: [...doc.querySelectorAll('script[src]')].map(node => ({ src: node.src, type: node.type }))
            .filter(node => new URL(node.src, location.href).origin === location.origin && !/\/build\/|page-lifecycle/.test(node.src)),
    };
}

const loaded = new Set([...document.querySelectorAll('script[src]')].map(script => script.src));
async function loadAdapters(scripts) {
    for (const { src, type } of scripts) {
        if (loaded.has(src)) continue;
        await new Promise((resolve, reject) => {
            const script = document.createElement('script');
            script.src = src; script.async = false;
            if (type) script.type = type;
            script.onload = () => { loaded.add(src); resolve(); };
            script.onerror = () => { script.remove(); reject(new Error('adapter_unavailable')); };
            document.head.appendChild(script);
        });
    }
}

function Brand({ home }) {
    return <a className="studio-brand" href={home} aria-label="AmanLink"><span className="studio-brand-mark"><Icon name="shield"/></span><span>Aman<span className="brand-light">Link</span><span className="brand-period">.</span></span></a>;
}

function Header({ context, pathname, onLanguage, pageKey, navigating }) {
    const [open, setOpen] = useState(false);
    const panel = useRef(null);
    const toggle = useRef(null);
    const c = context.copy;
    useEffect(() => { setOpen(false); }, [pathname, context.locale]);
    useEffect(() => {
        const close = event => { if (event.key === 'Escape') { setOpen(false); toggle.current?.focus(); } };
        document.addEventListener('keydown', close);
        return () => document.removeEventListener('keydown', close);
    }, []);
    return <header className="studio-header"><div className="studio-header-inner"><Brand home={context.home}/>
        {context.nav.filter(link=>link.pinned).map(link=><a className="studio-directory-pinned" key={link.url} href={link.url} aria-current={pathname==='/tools/directory'?'page':undefined}>{link.label}</a>)}
        <button ref={toggle} className="studio-menu-button" type="button" aria-expanded={open} aria-controls="studio-navigation" aria-label={open?c.close_menu:c.open_menu} onClick={()=>setOpen(!open)}><span/>{open?'×':'☰'}</button>
        <div ref={panel} id="studio-navigation" className={`studio-navigation ${open?'is-open':''}`}>
            <nav aria-label={c.menu}>{context.nav.filter(link=>!link.pinned).map(link=><a key={link.url} href={link.url} aria-current={new URL(link.url, location.href).pathname === pathname && !link.url.includes('#') ? 'page':undefined}>{link.label}</a>)}</nav>
            <div className="studio-utilities"><form method="POST" action={context.language} data-native
                onSubmit={event=>{if(!context.nativeLanguageReturn){event.preventDefault();onLanguage(context.locale==='ar'?'en':'ar');}}}>
                <input type="hidden" name="csrf" value={context.csrf}/>
                <input type="hidden" name="return_to" value={context.nativeLanguageReturn || context.workspace}/>
                <button className="studio-language" type="submit" name="locale" value={context.locale==='ar'?'en':'ar'} aria-label={c.language}>{context.locale==='ar'?'EN':'عربي'}</button></form>
            {context.user ? <details className="studio-account"><summary><span className="studio-avatar">{context.user.name.slice(0,1)}</span><bdi>{context.user.name}</bdi><span aria-hidden="true">⌄</span></summary><div className="studio-account-panel">{context.account.map(link=><a key={link.url} href={link.url}>{link.label}</a>)}<form method="POST" action={context.logout} data-native><input type="hidden" name="csrf" value={context.csrf}/><button type="submit">{c.logout}</button></form></div></details> : <a className="studio-button studio-button--dark studio-button--small" href={context.login}>{context.locale === 'ar' ? 'تسجيل الدخول' : 'Sign in'}<Icon name="arrow" className="studio-arrow"/></a>}
            </div>
        </div>{context.notifications&&<Notifications context={context} pageKey={pageKey} navigating={navigating}/>}</div></header>;
}

function Footer({ context }) {
    return <footer className="studio-footer"><div className="studio-footer-top"><div><Brand home={context.home}/><p>{context.copy.footer_note}</p></div><nav aria-label={context.copy.nav.about}>{context.footer.map(link=><a key={link.url} href={link.url}>{link.label}</a>)}</nav></div><div className="studio-footer-bottom"><small>© {context.year} AmanLink</small><small>{context.copy.footer_guidance}</small><span className="studio-footer-star" aria-hidden="true">✳</span></div></footer>;
}

function App({ initial }) {
    const [page, setPage] = useState(initial);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState(null);
    const [revision, setRevision] = useState(0);
    const [motionPaused,setMotionPaused] = useState(false);
    const coordinator = useRef(new TransitionCoordinator());
    const pageRef = useRef(page);
    const transition = useRef(null);
    const mounted = useRef(0);
    const requestId = useRef(0);
    const postPending = useRef(false);
    const preferredLocale = useRef(initial.context.locale);
    const preference = useRef(null);
    const localeStarted = useRef(null);
    const navigationStarted=useRef(null);
    pageRef.current = page;

    useLayoutEffect(() => {
        document.documentElement.lang = page.context.locale;
        document.documentElement.dir = page.context.locale === 'ar' ? 'rtl' : 'ltr';
        document.title = page.title;
        document.querySelector('meta[name="csrf-token"]').content = page.context.csrf;
        Object.entries(page.body).forEach(([key,value]) => { document.body.dataset[key] = value; });
        document.body.className = page.context.user ? 'is-authenticated' : 'is-guest';
        if(localeStarted.current!==null) {
            document.documentElement.dataset.localeSwitchMs=(performance.now()-localeStarted.current).toFixed(1);
            localeStarted.current=null;
        }
    }, [page.context.locale,page.context.csrf,page.title,page.body,page.context.user]);
    useLayoutEffect(()=>{
        document.documentElement.dataset.pageBusy='false';
        if(navigationStarted.current!==null){document.documentElement.dataset.navigationMs=(performance.now()-navigationStarted.current).toFixed(1);navigationStarted.current=null;}
    },[revision]);

    useEffect(() => {
        const version = ++mounted.current;
        loadAdapters(page.scripts).then(() => {
            if (version === mounted.current) window.AmanLinkPages?.mount();
        }).catch(() => { if (version === mounted.current) setError({ retry:false }); });
        return () => { mounted.current++; window.AmanLinkPages?.dispose(); };
    }, [page.html,page.screen,revision]);

    useEffect(()=>{
        let controls=[];
        const mount=()=>{
            controls.forEach(control=>control.dispose());
            controls=[...document.querySelectorAll('#main [data-verdict-motion],#main [data-login-motion]')].map(root=>attachResultMotion(root,{heroSelector:root.hasAttribute('data-login-motion')?'.access-art-stage':'.verdict-scene',initialPaused:motionPaused,onChange:state=>setMotionPaused(state.paused)}));
        };
        mount();
        document.addEventListener('amanlink:result-updated',mount);
        return ()=>{document.removeEventListener('amanlink:result-updated',mount);controls.forEach(control=>control.dispose());};
    },[page.html,page.screen,revision,motionPaused]);

    const applyLocale = locale => {
        preferredLocale.current=locale;
        setPage(current=>{
            const context=localizeContext(current.context,locale);
            const title=current.screen==='home'?context.copy.home.page_title+' · AmanLink':current.screen==='catalog'?context.copy.catalog.title+' · AmanLink':current.title;
            return {...current,context,title};
        });
    };
    if(!preference.current) preference.current=new LocalePreference({initial:initial.context.locale,
        apply:applyLocale, failed:()=>setError({language:true,retry:false}),
        save:async(locale,signal)=>{
            const current=pageRef.current.context;
            const timeout=setTimeout(()=>preference.current.controller?.abort(),5000);
            try {
                const response=await fetch(current.language,{method:'POST',credentials:'same-origin',cache:'no-store',redirect:'error',signal,
                    headers:{Accept:'application/json','Content-Type':'application/json','X-CSRF-TOKEN':current.csrf},body:JSON.stringify({locale})});
                if(!response.ok || (await response.json()).locale!==locale)throw new Error('locale_unavailable');
            } finally {clearTimeout(timeout);}
        },
    });
    function switchLanguage(locale) {
        if(postPending.current)return;
        localeStarted.current=performance.now();
        setError(null);
        preference.current.choose(locale);
        if(!pageRef.current.screen) {
            const url=new URL(location.href);
            if(url.searchParams.has('lang')) {url.searchParams.set('lang',locale);history.replaceState(null,'',url.href);}
            transition.current(url.href,{},true);
        }
    }

    transition.current = async (url, options = {}, pop = false) => {
        const method = options.method || 'GET';
        // Prevent double clicks from sending the same expensive POST twice.
        if (postPending.current) return;
        postPending.current = method !== 'GET';
        const identity = ++requestId.current;
        navigationStarted.current=performance.now();
        document.documentElement.dataset.pageBusy='true';
        setBusy(true); setError(null);
        let committed=false;
        try {
            const requestedLocale=preferredLocale.current;
            const result = await coordinator.current.run(url, { ...options, method, headers:{...options.headers,'X-AmanLink-Locale':requestedLocale} });
            if (!result || identity !== requestId.current) return;
            document.documentElement.dataset.navigationRequestMs=(performance.now()-navigationStarted.current).toFixed(1);
            document.documentElement.dataset.navigationHeadersMs=result.timings.headersMs.toFixed(1);
            document.documentElement.dataset.navigationBodyMs=result.timings.bodyMs.toFixed(1);
            // Expired sessions require a fresh authenticated document and token. Never replay a POST.
            if (result.response.status === 419) { location.assign(location.href); return; }
            const doc = new DOMParser().parseFromString(result.html, 'text/html');
            const next = readPage(doc, pageRef.current.context);
            // A rapid language toggle may overtake a response; public React copy follows the newest choice.
            if(next.screen) next.context=localizeContext(next.context,preferredLocale.current);
            const destination = historyDestination(method, url, result.response, location.href);
            window.AmanLinkPages?.dispose();
            if (!pop && destination !== location.href) history.pushState(null, '', destination);
            committed=true;setPage(next); setRevision(value=>value+1);
            window.scrollTo({top:0,behavior:'instant'});
            requestAnimationFrame(() => {
                const hash = new URL(destination).hash;
                const target = hash && document.getElementById(decodeURIComponent(hash.slice(1)));
                if (target) target.scrollIntoView(); else document.getElementById('main')?.focus({preventScroll:true});
            });
        } catch (failure) {
            if (identity === requestId.current) {
                setError({ retry: method === 'GET', url });
                window.dispatchEvent(new Event('pageshow'));
            }
        } finally { if (identity === requestId.current) { if(!committed)document.documentElement.dataset.pageBusy='false';postPending.current = false; setBusy(false); } }
    };

    useEffect(() => {
        const click = event => {
            const link = event.target.closest('a[href]');
            if (!link || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || link.hasAttribute('data-native')) return;
            const url = internalDestination(link.href, location.href, { download:link.hasAttribute('download'), target:link.target });
            if (!url) return;
            event.preventDefault(); transition.current(url.href);
        };
        const submit = event => {
            const form = event.target;
            if (event.defaultPrevented || !(form instanceof HTMLFormElement) || form.hasAttribute('data-native')) return;
            const method = (form.getAttribute('method') || 'GET').toUpperCase();
            const destination = internalDestination(form.getAttribute('action') || location.href, location.href, {target:form.target,method});
            if (!destination || !['GET','POST'].includes(method)) return;
            event.preventDefault();
            const body = new FormData(form);
            if (event.submitter?.name) body.set(event.submitter.name,event.submitter.value);
            if (method === 'GET') {
                destination.search = new URLSearchParams([...body].filter(([,value])=>typeof value==='string')).toString();
                transition.current(destination.href);
            } else transition.current(destination.href,{method,body});
        };
        const pop = () => transition.current(location.href,{},true);
        const clear = () => { coordinator.current.cancel(); window.AmanLinkPages?.dispose(); };
        document.addEventListener('click',click); document.addEventListener('submit',submit);
        window.addEventListener('popstate',pop); window.addEventListener('pagehide',clear);
        return () => { document.removeEventListener('click',click); document.removeEventListener('submit',submit); window.removeEventListener('popstate',pop); window.removeEventListener('pagehide',clear); clear(); };
    }, []);
    useEffect(() => attachMessageEditor(), [revision]);
    const c = page.context.copy;
    return <><a className="skip-link" href="#main">{c.skip}</a><Header context={page.context} pathname={location.pathname} onLanguage={switchLanguage} pageKey={revision} navigating={busy&&!postPending.current}/>
        <div className={`studio-progress ${busy?'is-active':''}`} aria-hidden="true"/>
        {page.context.tester&&<aside className="tester-session-banner"><span>{page.context.access.banner}</span><form method="POST" action={page.context.logout}><input type="hidden" name="_token" value={page.context.csrf}/><button type="submit">{page.context.access.end}</button></form></aside>}
        <div className="visually-hidden" role="status" aria-live="polite">{busy?c.loading:''}</div>
        {error && <div className="studio-network-error" role="alert"><span>{error.language?c.language_failed:c.failed}</span>{error.retry && <button type="button" onClick={()=>transition.current(error.url)}>{c.retry}</button>}<button type="button" onClick={()=>{setError(null); window.dispatchEvent(new Event('pageshow'));}}>{c.cancel}</button></div>}
        <main id="main" className={`main studio-main ${page.screen?'studio-main--native':''} ${page.screen!=='home'?'studio-page-main':''}`} tabIndex="-1" aria-busy={busy} data-transition-revision={revision} data-cyber-page={page.context.visual?.key} data-cyber-group={page.context.visual?.group} key={revision}>
            {page.screen!=='home' && page.context.visual?.key!=='login' && !page.hasResult && <PageAtmosphere context={page.context} motionPaused={motionPaused} onMotionPause={setMotionPaused}/>}
            <div className="studio-server-content" lang={page.contentLocale} dir={page.contentLocale==='ar'?'rtl':'ltr'} dangerouslySetInnerHTML={{__html:page.html}}/>
            {page.screen!=='home' && !page.hasLinkReport && <LiveScan locale={page.context.locale} csrf={page.context.csrf} hasResult={page.hasResult}/>}
            {page.screen==='home' && <Home context={page.context} motionPaused={motionPaused} onMotionPause={setMotionPaused}/>}{page.screen==='catalog' && <Catalog context={page.context}/>}
        </main><Footer context={page.context}/></>;
}

const root = document.getElementById('amanlink-app');
if (root) {
    const initial = readPage(document);
    document.documentElement.setAttribute('data-react-active','');
    window.AmanLinkPages?.dispose();
    createRoot(root).render(<App initial={initial}/>);
}
