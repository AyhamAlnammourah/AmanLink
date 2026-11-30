import React, { useEffect, useRef, useState } from 'react';
import { Icon } from './icons';
import { normalizeSearch } from './navigation.mjs';
import { attachHomeMotion } from './home-motion.mjs';
import { CyberBackdrop } from './cyber-backdrop';

export function ToolCard({ tool, index = 0 }) {
    return <a className={`studio-tool studio-tool--${index % 4}`} href={tool.url} data-tool={tool.id}>
        <span className="studio-tool-top"><span className="studio-tool-icon"><Icon name={tool.icon}/></span><Icon name="arrow" className="studio-arrow"/></span>
        <h3>{tool.title}</h3><p>{tool.description}</p>
    </a>;
}

export function Home({ context,motionPaused=false,onMotionPause=()=>{} }) {
    const c = context.copy.home;
    const start = context.comprehensive;
    const root=useRef(null), motion=useRef(null);
    const [motionState,setMotionState]=useState({paused:motionPaused,reduced:false,supported:false});
    useEffect(()=>{
        motion.current=attachHomeMotion(root.current,{initialPaused:motionPaused,onChange:next=>{
            setMotionState(current=>current.paused===next.paused && current.reduced===next.reduced && current.supported===next.supported?current:next);
            onMotionPause(next.paused);
        }});
        return ()=>motion.current?.dispose();
    },[]);
    return <div className="studio-home studio-home--cyber" ref={root}>
        <section className="studio-hero" aria-labelledby="home-title"><CyberBackdrop/><div className="studio-hero-copy">
            <span className="studio-kicker"><span className="studio-dot"/>{c.eyebrow}</span>
            <h1 id="home-title">{c.title}<br/><span>{c.accent}</span></h1>
            <p className="studio-lead">{c.intro}</p>
            <div className="studio-actions"><a href={start} className="studio-button studio-button--dark">{context.user ? c.start : c.guest_start}<Icon name="arrow" className="studio-arrow"/></a><a href={context.workspace} className="studio-text-link">{c.explore}<Icon name="arrow" className="studio-arrow"/></a></div>
            <p className="studio-permission"><Icon name="lock"/>{c.note}</p>
        </div>{motionState.supported&&!motionState.reduced&&<button type="button" className="studio-motion-toggle" onClick={()=>motion.current?.toggle()} aria-label={motionState.paused?c.resume_motion:c.pause_motion} aria-pressed={motionState.paused}><Icon name={motionState.paused?'play':'pause'}/><span>{motionState.paused?c.resume_motion:c.pause_motion}</span></button>}</section>
        <div className="studio-principles">{c.strip.map(text => <span key={text}><Icon name="spark"/>{text}</span>)}</div>
        <section className="studio-explore" id="explore" data-motion-reveal aria-labelledby="home-tools-title"><div className="studio-section-head"><div><span className="studio-kicker">{c.tools_kicker}</span><h2 id="home-tools-title">{c.tools_title}</h2></div><p>{c.tools_intro}</p></div>
            <div className="studio-tool-grid">{context.tools.slice(0,4).map((tool,index) => <ToolCard key={tool.id} tool={tool} index={index}/>)}</div>
            <a className="studio-text-link" href={context.workspace}>{c.all_tools}<Icon name="arrow" className="studio-arrow"/></a>
        </section>
        <section className="studio-process" data-motion-reveal><div className="studio-process-head"><span className="studio-kicker">{c.process_kicker}</span><h2>{c.process_title}</h2><span className="process-asterisk" aria-hidden="true">✳</span></div><ol>{c.steps.map((step,index) => <li key={step.title}><span className="step-index">0{index+1}</span><h3>{step.title}</h3><p>{step.text}</p></li>)}</ol></section>
        <section id="all-tools" className="studio-more" data-motion-reveal><div className="studio-section-head"><h2>{c.all_tools}</h2></div><div className="studio-quick-links">{context.tools.slice(4).map(tool => <a key={tool.id} href={tool.url}><Icon name={tool.icon}/><span>{tool.title}</span><Icon name="arrow" className="studio-arrow"/></a>)}</div></section>
        <section className="studio-values" data-motion-reveal><article><Icon name="lock"/><h2>{c.privacy_title}</h2><p>{c.privacy_text}</p><a className="studio-text-link" href={context.footer[0].url}>{c.privacy_link}<Icon name="arrow" className="studio-arrow"/></a></article><article><Icon name="shield"/><h2>{c.awareness_title}</h2><p>{c.awareness_text}</p><a className="studio-text-link" href="/tools/learn">{context.copy.nav.learn}<Icon name="arrow" className="studio-arrow"/></a></article></section>
        <section className="studio-closing" data-motion-reveal><Icon name="spark"/><h2>{c.closing}</h2><a className="studio-button studio-button--dark" href={start}>{context.user ? c.start : c.guest_start}<Icon name="arrow" className="studio-arrow"/></a><p>{c.closing_note}</p></section>
    </div>;
}

export function Catalog({ context }) {
    const [query, setQuery] = useState('');
    const [group, setGroup] = useState('all');
    const c = context.copy.catalog;
    const terms = normalizeSearch(query).split(/\s+/);
    const tools = context.tools.filter(tool => (group === 'all' || tool.group === group) && terms.every(term => normalizeSearch(`${tool.title} ${tool.description} ${tool.id}`).includes(term)));
    return <div className="studio-catalog"><header className="studio-catalog-head"><div><span className="studio-kicker">{c.eyebrow}</span><h1>{c.title}</h1><p>{c.intro}</p></div></header>
        <aside className="studio-universal"><span className="studio-universal-symbol"><Icon name="spark"/></span><div><h2>{c.universal}</h2><p>{c.universal_text}</p></div><a href={context.tools.find(t=>t.id==='auto').url} className="studio-button studio-button--dark">{c.universal_action}<Icon name="arrow" className="studio-arrow"/></a></aside>
        <div className="studio-filter-bar"><div className="studio-filter-group" aria-label={c.search}>{['all','checks','support'].map(id=><button key={id} type="button" aria-pressed={group===id} onClick={()=>setGroup(id)}>{c[id]}</button>)}</div><label className="studio-search"><Icon name="search"/><span className="visually-hidden">{c.search}</span><input type="search" value={query} onChange={e=>setQuery(e.target.value)} placeholder={c.placeholder}/></label></div>
        <p className="studio-tool-count" role="status">{c.count.replace(':count',tools.length)}</p><div className="studio-tool-grid">{tools.map((tool,index)=><ToolCard key={tool.id} tool={tool} index={index}/>)}</div>{!tools.length && <p className="studio-empty">{c.empty}</p>}
    </div>;
}
