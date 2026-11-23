export function validateAlerts(data) {
    if (!Number.isSafeInteger(data?.unread) || data.unread<0 || !Array.isArray(data.latest) || data.latest.length>20 || typeof data.has_older!=='boolean') throw new Error('invalid_alerts');
    const ids=new Set();
    for(const row of data.latest) {
        if(typeof row.id!=='string' || ids.has(row.id) || typeof row.member!=='string' || typeof row.unread!=='boolean' ||
            (row.check!==null && typeof row.check!=='string') || typeof row.time!=='string' || typeof row.datetime!=='string' || !Number.isFinite(Date.parse(row.datetime))) throw new Error('invalid_alert');
        ids.add(row.id);
    }
    return data;
}

export class NotificationFeed {
    constructor({url,locale,update,navigating=false,fetcher=(...args)=>globalThis.fetch(...args),clock=()=>Date.now(),schedule=(...args)=>globalThis.setTimeout(...args),cancel=(...args)=>globalThis.clearTimeout(...args)}) {
        Object.assign(this,{url,locale,update,fetcher,clock,schedule,cancel});
        this.state={status:'loading',data:null}; this.visible=true; this.stopped=false; this.generation=0;
        this.navigating=navigating;
    }
    emit(status,data=this.state.data) { this.state={status,data,intervalMs:this.intervalMs,responseMs:this.responseMs}; this.update(this.state); }
    async refresh() {
        if(this.active || !this.visible || this.navigating || this.stopped) return;
        this.cancel(this.timer);
        const controller=new AbortController();
        this.active=controller;
        const generation=++this.generation, started=this.clock();
        this.intervalMs=this.lastStarted===undefined?undefined:started-this.lastStarted;
        this.lastStarted=started;
        const timeout=this.schedule(()=>controller.abort(),5000);
        let delay=3000;
        try {
            const response=await this.fetcher(this.url,{headers:{Accept:'application/json','X-AmanLink-Locale':this.locale},cache:'no-store',credentials:'same-origin',redirect:'error',signal:controller.signal});
            if(controller.signal.aborted || generation!==this.generation) return;
            if(response.status===401 || response.status===403) { this.stopped=true; this.emit('signed_out',null); return; }
            if(response.status===429) {
                delay=Math.max(3000,Math.min(60000,Number(response.headers?.get('Retry-After'))*1000 || 3000));
                throw new Error('rate_limited');
            }
            if(!response.ok) throw new Error('unavailable');
            const data=validateAlerts(await response.json());
            this.responseMs=this.clock()-started;
            if(!controller.signal.aborted && generation===this.generation) this.emit('ready',data);
        } catch {
            if(!controller.signal.aborted && generation===this.generation) this.emit('unavailable');
            else if(this.visible && !this.stopped && generation===this.generation) this.emit('unavailable');
        } finally {
            this.cancel(timeout);
            if(generation===this.generation) {
                this.active=null;
                if(this.visible && !this.navigating && !this.stopped) this.timer=this.schedule(()=>this.refresh(),Math.max(0,delay-(this.clock()-started)));
            }
        }
    }
    setVisible(visible) {
        this.visible=visible;
        if(!visible) this.suspend(); else this.refresh();
    }
    setLocale(locale) {
        if(locale===this.locale) return;
        this.locale=locale; this.suspend(); this.refresh();
    }
    setNavigating(navigating) {
        if(this.navigating===navigating)return;
        this.navigating=navigating;
        if(navigating)this.suspend();else this.refresh();
    }
    suspend() {
        this.cancel(this.timer); this.generation++; this.active?.abort(); this.active=null;
    }
    dispose() { this.stopped=true; this.suspend(); this.state={status:'loading',data:null}; }
}
