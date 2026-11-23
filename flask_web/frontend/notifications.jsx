import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Icon } from './icons';
import { NotificationFeed } from './notification-feed.mjs';

function syncInbox(data) {
    const inbox=document.querySelector('[data-family-inbox]');
    const read=document.querySelector('[data-family-read-form]');
    if(read) read.hidden=data.unread===0;
    if(!inbox) return;
    const template=inbox.querySelector('[data-family-template]');
    const rows=data.latest.map(alert=>{
        const row=template.content.firstElementChild.cloneNode(true);
        row.dataset.familyAlertId=alert.id;
        row.querySelector('[data-family-alert-member]').textContent=alert.member;
        row.querySelector('[data-family-alert-unread]').hidden=!alert.unread;
        const check=row.querySelector('[data-family-alert-check]');
        check.textContent=alert.check||''; check.hidden=!alert.check;
        const time=row.querySelector('[data-family-alert-time]');
        time.dateTime=alert.datetime; time.textContent=alert.time;
        return row;
    });
    inbox.querySelector('[data-family-list]').replaceChildren(...rows);
    inbox.querySelector('[data-family-empty]').hidden=rows.length>0;
    inbox.querySelector('[data-family-older]').hidden=!data.has_older;
}

export function Notifications({context,pageKey,navigating=false}) {
    const [open,setOpen]=useState(false);
    const [state,setState]=useState({status:'loading',data:null});
    const [reading,setReading]=useState(false);
    const [readFailed,setReadFailed]=useState(false);
    const root=useRef(null), bell=useRef(null), closeButton=useRef(null), feed=useRef(null), readRequest=useRef(null);
    const source=context.notifications;
    const copy=context.translations[context.locale].family;
    const c=context.copy;
    useEffect(()=>{
        if(!source) return;
        const poller=new NotificationFeed({url:source.source,locale:context.locale,update:setState,navigating});
        feed.current=poller;
        poller.setVisible(!document.hidden);
        const visible=()=>poller.setVisible(!document.hidden);
        const focus=()=>{if(!document.hidden)poller.refresh();};
        const hide=()=>{poller.setVisible(false);readRequest.current?.abort();};
        const show=()=>poller.setVisible(!document.hidden);
        document.addEventListener('visibilitychange',visible);window.addEventListener('focus',focus);
        window.addEventListener('pagehide',hide);window.addEventListener('pageshow',show);
        return ()=>{poller.dispose();readRequest.current?.abort();document.removeEventListener('visibilitychange',visible);window.removeEventListener('focus',focus);window.removeEventListener('pagehide',hide);window.removeEventListener('pageshow',show);};
    },[source?.source]);
    useEffect(()=>{feed.current?.setNavigating(navigating);},[navigating]);
    useEffect(()=>{feed.current?.setLocale(context.locale);},[context.locale]);
    useEffect(()=>{
        if(state.data) syncInbox(state.data);
    },[state.data,pageKey]);
    useEffect(()=>{
        if(!open)return;
        closeButton.current?.focus({preventScroll:true});
        const outside=event=>{if(!root.current?.contains(event.target))setOpen(false);};
        const key=event=>{if(event.key==='Escape'){event.stopPropagation();setOpen(false);bell.current?.focus();}};
        document.addEventListener('pointerdown',outside);document.addEventListener('click',outside);document.addEventListener('keydown',key,true);
        return ()=>{document.removeEventListener('pointerdown',outside);document.removeEventListener('click',outside);document.removeEventListener('keydown',key,true);};
    },[open]);
    useLayoutEffect(()=>{setOpen(false);},[pageKey]);
    async function markRead() {
        if(readRequest.current)return;
        const controller=new AbortController();readRequest.current=controller;setReading(true);setReadFailed(false);
        const timer=setTimeout(()=>controller.abort(),5000);
        try {
            const response=await fetch(source.read,{method:'POST',credentials:'same-origin',cache:'no-store',redirect:'error',signal:controller.signal,
                headers:{Accept:'application/json','X-CSRF-TOKEN':context.csrf,'X-AmanLink-Locale':context.locale}});
            if(!response.ok || (await response.json()).read!==true)throw new Error('unavailable');
            feed.current?.suspend();feed.current?.refresh();
        } catch {if(root.current)setReadFailed(true);}
        finally{clearTimeout(timer);readRequest.current=null;setReading(false);}
    }
    if(!source)return null;
    const data=state.data;
    return <div className="studio-notifications" ref={root} data-notifications-react data-poll-interval-ms={state.intervalMs} data-response-ms={state.responseMs}>
        <button className="studio-notification-bell" ref={bell} type="button" aria-label={copy.popup_title} aria-expanded={open} aria-controls="notification-panel" onClick={()=>{setOpen(value=>!value);if(!open)feed.current?.refresh();}}><Icon name="bell"/>{!!data?.unread&&<span className="studio-notification-count">{data.unread>99?'99+':new Intl.NumberFormat(context.locale).format(data.unread)}</span>}</button>
        <span className="visually-hidden" role="status" aria-live="polite">{data?.unread?`${copy.unread}: ${new Intl.NumberFormat(context.locale).format(data.unread)}`:''}</span>
        {open&&<section id="notification-panel" className="studio-notification-panel" aria-label={copy.popup_title}>
            <header><div><h2>{copy.popup_title}</h2><p>{copy.popup_hint}</p></div><button type="button" ref={closeButton} aria-label={copy.popup_close} onClick={()=>{setOpen(false);bell.current?.focus();}}><Icon name="close"/></button></header>
            {state.status==='loading'&&<p className="notification-message" role="status">{copy.popup_loading}</p>}
            {state.status==='signed_out'&&<p className="notification-message" role="alert">{copy.popup_signin}</p>}
            {state.status==='unavailable'&&<p className="notification-message notification-message--error" role="status">{data?copy.popup_stale:copy.popup_unavailable}<button type="button" onClick={()=>feed.current?.refresh()}>{c.retry}</button></p>}
            {data?.latest.length===0&&state.status==='ready'&&<div className="notification-empty"><Icon name="bell"/><p>{copy.popup_empty}</p></div>}
            {!!data?.latest.length&&<ul className="studio-notification-list">{data.latest.map(alert=><li key={alert.id} className={alert.unread?'is-unread':''}><span className="notification-symbol"><Icon name="shield"/></span><div><strong><bdi>{alert.member}</bdi></strong><p>{copy.alert_title}{alert.check&&<> · {copy.check_types[alert.check_code]||alert.check}</>}</p><time dateTime={alert.datetime}>{alert.time}</time></div>{alert.unread&&<span className="notification-unread" aria-label={copy.unread}/>}</li>)}</ul>}
            <footer>{!!data?.unread&&<button type="button" onClick={markRead} disabled={reading}>{copy.read}</button>}<a href={source.manage}>{copy.popup_manage}<Icon name="arrow" className="studio-arrow"/></a></footer>
            {readFailed&&<p className="notification-message notification-message--error" role="alert">{copy.popup_read_failed}</p>}
        </section>}
    </div>;
}
