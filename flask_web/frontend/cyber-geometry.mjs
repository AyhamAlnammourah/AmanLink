// Decorative, deterministic artwork only. No QR encoder, payload or scan state.
export function qrIllustrationRows() {
    const finders=[[0,0],[14,0],[0,14]];
    return Array.from({length:21},(_,y)=>Array.from({length:21},(_,x)=>{
        for(const [left,top] of finders) {
            const dx=x-left,dy=y-top;
            if(dx>=-1&&dx<=7&&dy>=-1&&dy<=7) {
                return dx>=0&&dx<=6&&dy>=0&&dy<=6 && (dx===0||dy===0||dx===6||dy===6||(dx>=2&&dx<=4&&dy>=2&&dy<=4));
            }
        }
        return (x*3+y*5+x*y)%11<4;
    }));
}

export const cyberPaths=Array.from({length:9},(_,i)=>{
    const y=238+i*38,bend=(i-4)*13;
    return `M-80 ${y} C260 ${y+bend} 370 ${410+bend} 670 ${410+bend} M770 ${410+bend} C1070 ${410+bend} 1180 ${y+bend} 1520 ${y}`;
});

export const fieldDots=Array.from({length:44},(_,i)=>({
    x:((i*137+71)%1380)+30,y:((i*i*37+83)%640)+70,r:i%7===0?1.5:.8,
}));
