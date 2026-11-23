import React from 'react';
import {cyberPaths,fieldDots,qrIllustrationRows} from './cyber-geometry.mjs';

const rows=qrIllustrationRows();

export function CyberBackdrop() {
    return <div className="cyber-backdrop" aria-hidden="true" data-cyber-backdrop>
        <div className="cyber-aura cyber-aura--one"/><div className="cyber-aura cyber-aura--two"/>
        <svg className="cyber-field" viewBox="0 0 1440 800" preserveAspectRatio="xMidYMid slice" fill="none" focusable="false">
            <g className="cyber-stars" fill="currentColor">{fieldDots.map((dot,i)=><circle key={i} cx={dot.x} cy={dot.y} r={dot.r}/>)}</g>
            <g className="cyber-paths" stroke="currentColor" strokeWidth=".7">{cyberPaths.map((d,i)=><path key={i} d={d}/>)}</g>
            <g className="cyber-trails" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round">{[1,3,5,7].map((index,i)=><path key={index} d={cyberPaths[index]} pathLength="100" style={{'--trail-delay':`${i*-2.9}s`}}/>)}</g>
            <g className="cyber-anchor--qr" transform="translate(1140 370)"><g className="cyber-glyph cyber-glyph--qr" data-cyber-shape="qr">
                <rect x="-113" y="-113" width="226" height="226" rx="22" className="cyber-glyph-frame"/>
                <g transform="translate(-84 -84)" fill="currentColor">{rows.map((row,y)=><g key={y} className="cyber-qr-row" style={{'--row-index':y}}>{row.map((cell,x)=>cell&&<rect key={x} x={x*8} y={y*8} width="5.5" height="5.5" rx=".8"/>)}</g>)}</g>
                <path className="cyber-scan-line" d="M-96 0H96" stroke="currentColor" strokeWidth="2"/>
                <path d="M-122-68v-40q0-14 14-14h40M68 122h40q14 0 14-14V68" stroke="currentColor" strokeWidth="1.4"/>
            </g></g>
            <g className="cyber-anchor--link" transform="translate(290 425)"><g className="cyber-glyph cyber-glyph--link" data-cyber-shape="link" stroke="currentColor" strokeWidth="4" strokeLinecap="round">
                <circle r="106" strokeWidth=".7" className="cyber-glyph-frame"/>
                <path d="M-15 15a34 34 0 0 0 48 0l32-32a34 34 0 0 0-48-48L0-48M15-15a34 34 0 0 0-48 0l-32 32a34 34 0 0 0 48 48L0 48M-26 26l52-52"/>
                <circle cx="-111" cy="18" r="3" fill="currentColor" stroke="none"/><circle cx="111" cy="-18" r="3" fill="currentColor" stroke="none"/>
            </g></g>
            <g transform="translate(730 565)"><g className="cyber-glyph cyber-glyph--shield" data-cyber-shape="shield" stroke="currentColor" strokeWidth="2.6" strokeLinejoin="round" strokeLinecap="round">
                <path d="M0-80 64-55v56c0 46-64 82-64 82S-64 47-64 1v-56Z"/>
                <path d="m-28 2 20 20 38-43"/>
                <ellipse cy="15" rx="124" ry="45" strokeWidth=".5" transform="rotate(-25)"/>
            </g></g>
        </svg>
        <div className="cyber-center-shade"/>
    </div>;
}
