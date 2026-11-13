/* Raw inputs/receipts live only in this page's memory. No storage, rendering or URL fetches. */
document.querySelectorAll('[data-smart-entry]').forEach(root => {
    const labels=JSON.parse(root.dataset.labels), form=root.querySelector('[data-smart-form]');
    const text=form.querySelector('[name=text]'), picker=form.querySelector('[name=file]'), status=root.querySelector('[data-smart-status]');
    const review=root.querySelector('[data-smart-review]'), inputs=root.querySelector('[data-smart-inputs]'), options=root.querySelector('[data-smart-options]');
    let file=null, receipt=null, detection=null, busy=false;
    const button=root.querySelector('[data-smart-run]');
    function reset(){receipt=null;detection=null;review.hidden=true;inputs.hidden=false;root.querySelector('[data-smart-confirm]').required=false;options.replaceChildren();form.querySelectorAll('[data-smart-review] input[type=checkbox]').forEach(i=>{i.checked=false;i.required=false;});status.textContent='';}
    function setFile(value){file=value;picker.value='';root.querySelector('[data-smart-filename]').textContent=file?file.name:'';root.querySelector('[data-smart-remove]').hidden=!file;reset();}
    function data(){const result=new FormData(form);result.delete('file');if(file)result.append('file',file,file.name);return result;}
    function selected(){return form.querySelector('[name=scanner_override]:checked')?.value||null;}
    function permissions(){
        const scanner=selected();
        root.querySelector('[data-smart-detected]').textContent=labels.detected.replace(':type',detection.type_label).replace(':scanner',labels.scanners[scanner||detection.routed_scanner]);
        for(const [name,show,required] of [['breach',scanner==='breach',scanner==='breach'],['registration',scanner==='domain',scanner==='domain'],['dns',scanner==='email'||scanner==='combined',false],['providers',!['domain','breach'].includes(scanner),false]]){
            const area=root.querySelector(`[data-smart-permission="${name}"]`);area.hidden=!show;area.querySelector('input').required=required;
        }
    }
    function show(result){
        receipt=result.auto_receipt;detection=result.detection;inputs.hidden=true;review.hidden=false;options.replaceChildren();
        root.querySelector('[data-smart-note]').textContent=result.requires_choice?labels.ambiguous:(result.coverage_limited?labels.coverage:'');
        detection.alternatives.forEach(scanner=>{
            const label=document.createElement('label'), radio=document.createElement('input'), span=document.createElement('span');
            radio.type='radio';radio.name='scanner_override';radio.value=scanner;radio.required=true;radio.checked=!result.requires_choice&&scanner===detection.routed_scanner;
            radio.addEventListener('change',permissions);span.textContent=labels.scanners[scanner];label.append(radio,span);options.append(label);
        });
        root.querySelector('[data-smart-override]').open=!!result.requires_choice;
        const expert=root.querySelector('[data-smart-expert]');expert.replaceChildren();
        if(detection.confidence){const p=document.createElement('p');p.textContent=`${labels.confidence}: ${labels.confidence_values[detection.confidence]}. ${labels.confidence_note}`;expert.append(p);const list=document.createElement('ul');for(const e of detection.evidence){const li=document.createElement('li');li.textContent=e.explanation[document.documentElement.lang==='ar'?'ar':'en'];list.append(li);}expert.append(list);}
        root.querySelector('[data-smart-confirm]').required=true;permissions();status.textContent='';root.querySelector('[data-smart-detected]').tabIndex=-1;root.querySelector('[data-smart-detected]').focus();
    }
    function resultView(data){
        const lang=document.documentElement.lang==='ar'?'ar':'en';
        const element=(tag,value)=>{const node=document.createElement(tag);if(value!==undefined)node.textContent=value;return node;};
        const panel=element('section'), heading=element('h2',data.presentation.title);panel.className='smart-result';panel.append(heading,element('p',data.presentation.summary),element('p',data.presentation.action));
        const advice=data.presentation.fraud_advice;
        if(advice&&labels.advice){
            const copy=labels.advice,guide=element('section');guide.className='result-section';
            if(advice.show_banner){const banner=element('aside');banner.className='privacy-notice';banner.append(element('h3',copy.banner_title),element('p',copy.banner));guide.append(banner);}
            guide.append(element('h3',copy.now));const steps=element('ol');for(const step of advice.steps)steps.append(element('li',step));guide.append(steps);
            const lost=element('details');lost.append(element('summary',copy.lost_title));const lostSteps=element('ol');lostSteps.append(element('li',copy.bank_first),element('li',copy.report_second));lost.append(lostSteps);guide.append(lost);
            const bank=element('a',copy.find_bank);bank.href=copy.directory_url;guide.append(element('p',copy.bank_empty),bank,element('h3',copy.reporting));
            if(!advice.reporting.length)guide.append(element('p',copy.reporting_empty));
            for(const channel of advice.reporting)guide.append(element('p',`${channel.name} · ${channel.value}`));
            if(!advice.psd_available)guide.append(element('p',copy.psd_unavailable));
            const read=element('button',copy.read),stop=element('button',copy.stop),speech=element('p');read.type=stop.type='button';read.className=stop.className='btn btn--ghost';speech.setAttribute('role','status');
            read.addEventListener('click',async()=>{try{const module=await import(copy.speech_url);module.speakAdvice(advice.steps.join('\n')+'\n'+copy.bank_first+'\n'+copy.report_second,lang,window.speechSynthesis,window.SpeechSynthesisUtterance,speech,{unavailable:copy.speech_unavailable,error:copy.speech_error,ready:copy.speech_ready});}catch{speech.textContent=copy.speech_unavailable;}});
            stop.addEventListener('click',()=>{window.speechSynthesis?.cancel();speech.textContent='';});guide.append(read,stop,speech);panel.append(guide);
        }
        for(const part of data.parts){const section=element('section');section.className='result-section';section.append(element('h3',part.label),element('p',part.view.summary[lang]),element('p',part.view.recommended_action[lang]));const list=element('ul');for(const e of part.view.evidence)list.append(element('li',e.explanation[lang]));section.append(list);for(const url of part.view.qr_urls){const p=element('p');p.dir='ltr';p.className='smart-url';p.append(element('code',url));section.append(p);}if(part.view.attribution)section.append(element('p',part.view.attribution));for(const breach of part.view.breaches||[]){section.append(element('p',`${breach.name||''} · ${breach.date||''}`));const classes=element('ul');for(const value of breach.data_classes||[])classes.append(element('li',value));section.append(classes);}panel.append(section);}
        if(data.expert){const details=element('details');details.append(element('summary',labels.expert));const list=element('ul');for(const e of data.detection.evidence)list.append(element('li',e.explanation[lang]));const pre=element('pre');pre.append(element('code',data.technical));details.append(element('p',`${labels.confidence}: ${labels.confidence_values[data.detection.confidence]}. ${labels.confidence_note}`),list,pre);panel.append(details);}
        const again=element('a',labels.again);again.href=root.dataset.runUrl;panel.append(again);root.replaceChildren(panel);heading.tabIndex=-1;heading.focus();file=null;receipt=null;text.value='';
    }
    picker.addEventListener('change',()=>setFile(picker.files[0]||null));
    text.addEventListener('input',()=>{if(receipt)reset();});
    root.querySelector('[data-smart-remove]').addEventListener('click',()=>setFile(null));
    root.querySelector('[data-smart-reset]').addEventListener('click',reset);
    const drop=root.querySelector('[data-smart-drop]');
    for(const event of ['dragenter','dragover'])drop.addEventListener(event,e=>{e.preventDefault();drop.classList.add('is-dragging');});
    drop.addEventListener('dragleave',()=>drop.classList.remove('is-dragging'));
    drop.addEventListener('drop',e=>{e.preventDefault();drop.classList.remove('is-dragging');if(e.dataTransfer.files.length>1){status.textContent=labels.invalid;return;}if(e.dataTransfer.files[0])setFile(e.dataTransfer.files[0]);else{const value=e.dataTransfer.getData('text/plain');if(value){text.value=value;reset();}}});
    text.addEventListener('paste',e=>{if(e.clipboardData?.files?.length){e.preventDefault();if(e.clipboardData.files.length>1){status.textContent=labels.invalid;return;}setFile(e.clipboardData.files[0]);const value=e.clipboardData.getData('text/plain');if(value)text.setRangeText(value,text.selectionStart,text.selectionEnd,'end');}});
    root.querySelector('[data-smart-paste]').addEventListener('click',async()=>{
        try{
            if(navigator.clipboard?.read){const items=await navigator.clipboard.read();let image=null,value='';for(const item of items){if(item.types.includes('text/plain'))value=await(await item.getType('text/plain')).text();const mime=item.types.find(t=>['image/png','image/jpeg','image/webp','image/gif'].includes(t));if(mime){if(image)throw new Error('multiple');image=new File([await item.getType(mime)],'clipboard-image.bin',{type:mime});}}if(!value&&!image)throw new Error('unsupported');if(value)text.value=value;if(image)setFile(image);else reset();}
            else if(navigator.clipboard?.readText){text.value=await navigator.clipboard.readText();reset();}else throw new Error('unsupported');
        }catch{status.textContent=labels.clipboard;}
    });
    form.addEventListener('submit',async event=>{
        event.preventDefault();if(busy)return;if(root.dataset.auth!=='1'){status.textContent=labels.login;return;}
        if(!form.reportValidity())return;
        if(!text.value.trim()&&!file){status.textContent=labels.invalid;return;}
        if(file&&(!file.size||file.size>16*1024*1024)){status.textContent=labels.invalid;return;}
        const running=!!receipt, payload=data();if(running){payload.set('auto_receipt',receipt);payload.set('phase','run');}
        busy=true;form.setAttribute('aria-busy','true');form.querySelectorAll('button').forEach(b=>b.disabled=true);status.textContent=running?labels.scanning:labels.detecting;
        const controller=new AbortController(), timeout=setTimeout(()=>controller.abort(),running?180000:80000);
        try{
            const response=await fetch(running?root.dataset.runUrl:root.dataset.detectUrl,{method:'POST',body:payload,credentials:'same-origin',cache:'no-store',headers:{'Accept':'application/json'},signal:controller.signal});
            if(!response.ok){let message=labels.error;if(response.headers.get('content-type')?.includes('json')){const err=await response.json();message=err.message||labels.error;}throw new Error(message);}
            if(!running)show(await response.json());
            else resultView(await response.json());
        }catch(error){status.textContent=error.name==='AbortError'?labels.error:error.message;}
        finally{clearTimeout(timeout);busy=false;form.removeAttribute('aria-busy');form.querySelectorAll('button').forEach(b=>b.disabled=false);}
    });
    window.addEventListener('pagehide',()=>{receipt=null;file=null;text.value='';picker.value='';});
    window.addEventListener('pageshow',event=>{if(event.persisted&&root.querySelector('[data-smart-form]')){form.reset();reset();root.querySelector('[data-smart-filename]').textContent='';root.querySelector('[data-smart-remove]').hidden=true;}});
});
