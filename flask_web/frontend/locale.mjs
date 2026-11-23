export function localizeContext(context, locale) {
    const pack = context.translations?.[locale];
    if (!pack) return context;
    const navKeys = ['tools','directory','learn','about'];
    const accountKeys = ['profile','cases','family','settings','privacy','admin','models'];
    return { ...context, locale, copy:pack.copy,access:pack.access||context.access,
        nav: context.nav.map((link,index)=>({...link,label:pack.copy.nav[navKeys[index]]})),
        account: context.account.map((link,index)=>({...link,label:pack.copy.nav[link.key||accountKeys[index]]})),
        tools: context.tools.map(tool=>({...tool,...pack.copy.tools[tool.id]})),
        footer: context.footer.map((link,index)=>{
            const url=new URL(link.url, globalThis.location?.href); url.searchParams.set('lang',locale);
            return {...link,url:url.href,label:pack.legalTitles[index]};
        }),
    };
}

// UI updates synchronously. Preference mutations are serialized, never raced or blindly retried.
export class LocalePreference {
    constructor({initial,save,apply,failed}) {
        this.confirmed=initial; this.desired=initial; this.save=save; this.apply=apply; this.failed=failed;
    }
    choose(locale) {
        if (!['ar','en'].includes(locale)) return;
        this.desired=locale; this.apply(locale);
        if (!this.running) this.start();
        return this.running;
    }
    start() {
        this.running=this.drain().finally(()=>{
            this.running=null;
            if(!this.disposed && this.desired!==this.confirmed)this.start();
        });
    }
    async drain() {
        while(this.desired!==this.confirmed && !this.disposed) {
            const target=this.desired;
            this.controller=new AbortController();
            try {
                await this.save(target,this.controller.signal);
                if (!this.disposed) this.confirmed=target;
            } catch {
                if (this.disposed) return;
                if (this.desired===target) {
                    this.desired=this.confirmed; this.apply(this.confirmed); this.failed(); return;
                }
            }
        }
    }
    dispose() { this.disposed=true; this.controller?.abort(); }
}
