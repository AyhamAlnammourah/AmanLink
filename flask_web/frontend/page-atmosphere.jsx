import React,{useEffect,useRef,useState} from 'react';
import {Icon} from './icons';
import {attachHomeMotion} from './home-motion.mjs';

export function PageAtmosphere({context,motionPaused=false,onMotionPause=()=>{}}) {
    const root=useRef(null),motion=useRef(null);
    const [state,setState]=useState({paused:motionPaused,reduced:false,supported:false});
    useEffect(()=>{
        motion.current=attachHomeMotion(root.current,{heroSelector:'.cyber-page-sentinel',initialPaused:motionPaused,onChange:next=>{
            setState(current=>current.paused===next.paused&&current.reduced===next.reduced&&current.supported===next.supported?current:next);
            onMotionPause(next.paused);
        }});
        return ()=>motion.current?.dispose();
    },[]);
    const c=context.copy.home;
    return <div className="cyber-page-motion" ref={root}>
        <div className="cyber-page-sentinel" aria-hidden="true">
            <svg className="cyber-page-lines" viewBox="0 0 1200 260" preserveAspectRatio="none" fill="none" focusable="false">
                <g stroke="currentColor" strokeWidth=".7">{[0,1,2,3,4].map(i=><path key={i} d={`M-40 ${34+i*30} C280 ${190-i*17} 770 ${80+i*20} 1240 ${20+i*42}`}/>)}</g>
                <path className="cyber-page-trail" d="M-40 64C280 173 770 100 1240 62" pathLength="100" stroke="currentColor" strokeWidth="1.6"/>
            </svg>
            <div className="cyber-page-watermark"><Icon name={context.visual?.icon||'shield'}/><span/><span/></div>
        </div>
        {state.supported&&!state.reduced&&<button className="cyber-page-pause" type="button" onClick={()=>motion.current?.toggle()} aria-label={state.paused?c.resume_motion:c.pause_motion} aria-pressed={state.paused}>
            <Icon name={state.paused?'play':'pause'}/><span>{state.paused?c.resume_motion:c.pause_motion}</span>
        </button>}
    </div>;
}
