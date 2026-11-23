/* React page adapter; native fallback remains supported. */
(function (init) {
    if (typeof window !== 'undefined' && window.AmanLinkPages) window.AmanLinkPages.register('universal', init);
    else {
        const start = () => init({ listen: (target, ...args) => target.addEventListener(...args), onCleanup() {} });
        if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once:true}); else start();
    }
})(function (lifecycle) {
/* Raw inputs/receipts live only in this page's memory. No storage, rendering or URL fetches. */
document.querySelectorAll('[data-smart-entry]').forEach(root => {
    const labels=JSON.parse(root.dataset.labels), form=root.querySelector('[data-smart-form]');
    const text=form.querySelector('[name=text]'), picker=form.querySelector('[name=file]'), status=root.querySelector('[data-smart-status]');
    const review=root.querySelector('[data-smart-review]'), inputs=root.querySelector('[data-smart-inputs]'), options=root.querySelector('[data-smart-options]');
    let file=null, receipt=null, detection=null, busy=false, activeRequest=null, disposed=false;
    lifecycle.onCleanup(() => { disposed=true; activeRequest?.abort(); });
    const button=root.querySelector('[data-smart-run]');
    function reset(){receipt=null;detection=null;review.hidden=true;inputs.hidden=false;root.querySelector('[data-smart-confirm]').required=false;options.replaceChildren();form.querySelectorAll('[data-smart-review] input[type=checkbox]').forEach(i=>{i.checked=false;i.required=false;});status.textContent='';}
    function setFile(value){file=value;picker.value='';root.querySelector('[data-smart-filename]').textContent=file?file.name:'';root.querySelector('[data-smart-remove]').hidden=!file;reset();}
    function data(){const result=new FormData(form);result.delete('file');if(file)result.append('file',file,file.name);return result;}
    function selected(){return form.querySelector('[name=scanner_override]:checked')?.value||null;}
    function permissions(){
        const scanner=selected();
        root.querySelector('[data-smart-detected]').textContent=labels.detected.replace(':type',detection.type_label).replace(':scanner',labels.scanners[scanner||detection.routed_scanner]);
        for(const [name,show,required] of [['breach',scanner==='breach',scanner==='breach'],['registration',scanner==='domain',scanner==='domain'],['dns',scanner==='email'||scanner==='combined',false],['providers',!['domain','breach'].includes(scanner),false]]){
            const area=root.querySelector(`[data-smart-permission="${name}"]`);area.hidden=!show;const input=area.querySelector('input');input.required=required;input.disabled=!show;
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
        const expert = root.querySelector('[data-smart-expert]');
        expert.replaceChildren();
        expert.hidden = !detection.confidence;
        if (detection.confidence) {
            const lang = document.documentElement.lang;
            const details = element('details', null, 'result-disclosure');
            details.append(element('summary', labels.expert), detectionEvidence(detection, lang));
            expert.append(details);
        }
        root.querySelector('[data-smart-confirm]').required=true;permissions();status.textContent='';root.querySelector('[data-smart-detected]').tabIndex=-1;root.querySelector('[data-smart-detected]').focus();
    }
    function element(tag, value, className) {
        const node = document.createElement(tag);
        if (value != null) node.textContent = value;
        if (className) node.className = className;
        return node;
    }
    function paragraphsList(values) {
        const list = element('ul');
        for (const value of values) list.append(element('li', value));
        return list;
    }
    function detectionEvidence(detection, lang) {
        const body = element('div', null, 'result-disclosure__body');
        body.append(element('p', `${labels.confidence}: ${labels.confidence_values[detection.confidence]}. ${labels.confidence_note}`));
        body.append(paragraphsList(detection.evidence.map(item => item.explanation[lang])));
        return body;
    }
    function factsRow(label, ...values) {
        const row = element('div');
        row.append(element('dt', label));
        for (const value of values.filter(Boolean)) {
            const cell = element('dd');
            cell.append(element('bdi', value));
            row.append(cell);
        }
        return row;
    }
    function resultFacts(title, rows) {
        const section = element('section', null, 'result-facts');
        const list = element('dl', null, 'result-facts__grid');
        list.append(...rows);
        section.append(element('h3', title), list);
        return section;
    }
    function renderRegistration(registration, lang) {
        if (registration.retry) return element('p', registration.retry);
        if (!registration.rows.length && !registration.signals.length) return null;
        const section = resultFacts(labels.registration_title, registration.rows.map(row => factsRow(row.label, row.value)));
        section.dataset.registrationRecord = '';
        if (registration.signals.length) {
            const list = element('ul');
            for (const signal of registration.signals) {
                const item = element('li');
                const source = element('small', signal.source);
                source.dir = 'ltr';
                item.append(element('strong', lang === 'ar' ? signal.label_ar : signal.label), element('p', signal.explanation[lang]), source);
                list.append(item);
            }
            section.append(element('h4', labels.registration_signals), list);
        }
        return section;
    }
    function renderAdvice(advice) {
        const copy = labels.advice;
        const guide = element('details', null, 'result-disclosure');
        guide.dataset.fraudAdvice = '';
        guide.open = !!advice.money_lost;
        const body = element('div', null, 'result-disclosure__body');
        guide.append(element('summary', copy.now), body);
        if (advice.show_banner) {
            const banner = element('aside');
            banner.append(element('h3', copy.banner_title), element('p', copy.banner));
            body.append(banner);
        }
        const steps = element('ol');
        for (const step of advice.steps) steps.append(element('li', step));
        const lost = element('details');
        lost.open = !!advice.money_lost;
        const lostSteps = element('ol');
        lostSteps.append(element('li', copy.bank_first), element('li', copy.report_second));
        lost.append(element('summary', copy.lost_title), lostSteps);
        const bank = element('a', copy.find_bank);
        bank.href = copy.directory_url;
        body.append(steps, lost, bank, element('h3', copy.reporting));
        if (!advice.reporting.length) body.append(element('p', copy.reporting_empty));
        for (const channel of advice.reporting) {
            const line = element('p', `${channel.name} · ${channel.value}`);
            if (channel.source_url?.startsWith('https://')) {
                const source = element('a', copy.source);
                source.href = channel.source_url;
                source.rel = 'noreferrer';
                line.append(document.createTextNode(' · '), source);
            }
            body.append(line);
        }
        if (!advice.psd_available) body.append(element('p', copy.psd_unavailable));
        return guide;
    }
    function appendSpeech(panel, spoken, lang) {
        const copy = labels.speech;
        const control = element('div', null, 'speech-control');
        const button = element('button', copy.listen, 'button button-secondary');
        button.type = 'button';
        button.dataset.speechToggle = '';
        Object.assign(button.dataset, {
            speechStopLabel: copy.stop, speechUnavailable: copy.unavailable,
            speechError: copy.error, speechPlaying: copy.playing,
        });
        const output = element('span');
        output.setAttribute('role', 'status');
        button.disabled = true;
        control.append(button, output);
        panel.append(control);
        import(copy.url).then(module => {
            if (disposed) return;
            const controller = module.bindSpeech(button, output, () => spoken, lang, window.speechSynthesis, window.SpeechSynthesisUtterance);
            lifecycle.onCleanup(() => controller.stop());
            button.disabled = false;
            if (document.body?.dataset.autoRead === '1') controller.start();
        }).catch(() => { output.textContent = copy.unavailable; });
    }
    function resultView(data) {
        const lang = document.documentElement.lang === 'ar' ? 'ar' : 'en';
        const view = data.presentation;
        const tone = view.tone || 'inconclusive';
        const panel = element('section', null, 'result-workspace');
        panel.dataset.tone = tone;
        const header = element('div', null, 'result-summary-card');
        const row = element('div', null, 'result-heading');
        const mark = element('span', {potential_threat: '!', use_caution: '•', no_warning: '✓', information: 'i'}[tone] || '?', 'result-state-mark');
        mark.setAttribute('aria-hidden', 'true');
        const title = element('div');
        const heading = element('h2', view.title);
        title.append(element('span', labels.result, 'eyebrow'), heading);
        row.append(mark, title);
        const action = element('div', null, 'recommended-action');
        action.append(element('strong', labels.action), element('p', view.action));
        header.append(row, element('p', view.summary, 'result-summary'), action);
        panel.append(header);
        if (labels.speech) appendSpeech(panel, [view.title, view.summary, view.action].join('. '), lang);

        if (view.registration) {
            const registration = renderRegistration(view.registration, lang);
            if (registration) panel.append(registration);
        }
        if (view.file_coverage) {
            const file = view.file_coverage;
            panel.append(resultFacts(labels.file_title, [
                factsRow(labels.file_local, file.local, ...file.notes),
                factsRow(labels.file_reputation, file.reputation, file.reason, file.retry),
            ]));
        }
        if (view.fraud_advice) panel.append(renderAdvice(view.fraud_advice));

        for (const part of data.parts) {
            const detail = part.view;
            if (view.registration && data.parts.length === 1) continue;
            const section = element('section', null, 'result-facts');
            section.append(element('h3', part.label));
            if (detail.summary[lang] !== view.summary) section.append(element('p', detail.summary[lang]));
            if (detail.evidence.length) section.append(paragraphsList(detail.evidence.map(item => item.explanation[lang])));
            for (const url of detail.qr_urls) {
                const preview = element('p');
                preview.dir = 'ltr';
                preview.append(element('code', url));
                section.append(preview);
            }
            if (detail.attribution) section.append(element('p', detail.attribution));
            for (const breach of detail.breaches || []) {
                section.append(element('p', `${breach.name || ''} · ${breach.date || ''}`), paragraphsList(breach.data_classes || []));
            }
            panel.append(section);
        }
        if (data.expert) {
            const tools = element('details', null, 'result-disclosure');
            tools.dataset.expertTools = '';
            const content = detectionEvidence(data.detection, lang);
            const technical = element('details');
            const pre = element('pre');
            pre.tabIndex = 0;
            pre.dir = 'ltr';
            pre.append(element('code', data.technical));
            technical.append(element('summary', labels.technical), pre);
            content.append(technical);
            tools.append(element('summary', labels.expert), content);
            panel.append(tools);
        }
        const again = element('a', labels.again, 'button button-secondary');
        again.href = root.dataset.restartUrl;
        panel.append(again);

        root.replaceChildren(panel);
        heading.tabIndex = -1;
        heading.focus();
        file = null;
        receipt = null;
        text.value = '';
    }
    picker.addEventListener('change',()=>setFile(picker.files[0]||null));
    text.addEventListener('input',()=>{if(receipt)reset();});
    root.querySelector('[data-smart-remove]').addEventListener('click',()=>setFile(null));
    root.querySelector('[data-smart-reset]').addEventListener('click',reset);
    const drop=root.querySelector('[data-smart-drop]');
    for(const event of ['dragenter','dragover'])drop.addEventListener(event,e=>e.preventDefault());

    drop.addEventListener('drop',e=>{e.preventDefault();if(e.dataTransfer.files.length>1){status.textContent=labels.invalid;return;}if(e.dataTransfer.files[0])setFile(e.dataTransfer.files[0]);else{const value=e.dataTransfer.getData('text/plain');if(value){text.value=value;reset();}}});
    text.addEventListener('paste',e=>{if(e.clipboardData?.files?.length){e.preventDefault();if(e.clipboardData.files.length>1){status.textContent=labels.invalid;return;}setFile(e.clipboardData.files[0]);const value=e.clipboardData.getData('text/plain');if(value)text.setRangeText(value,text.selectionStart,text.selectionEnd,'end');}});
    root.querySelector('[data-smart-paste]').addEventListener('click',async()=>{
        try{
            if(navigator.clipboard?.read){const items=await navigator.clipboard.read();let image=null,value='';for(const item of items){if(item.types.includes('text/plain'))value=await(await item.getType('text/plain')).text();const mime=item.types.find(t=>['image/png','image/jpeg','image/webp','image/gif'].includes(t));if(mime){if(image)throw new Error('multiple');image=new File([await item.getType(mime)],'clipboard-image.bin',{type:mime});}}if(!value&&!image)throw new Error('unsupported');if(value)text.value=value;if(image)setFile(image);else reset();}
            else if(navigator.clipboard?.readText){text.value=await navigator.clipboard.readText();reset();}else throw new Error('unsupported');
        }catch{status.textContent=labels.clipboard_hint;}
    });
    form.addEventListener('submit',async event=>{
        event.preventDefault();if(busy)return;if(root.dataset.auth!=='1'){status.textContent=labels.login;return;}
        if(!form.reportValidity())return;
        if(!text.value.trim()&&!file){status.textContent=labels.invalid;return;}
        if(file&&(!file.size||file.size>16*1024*1024)){status.textContent=labels.invalid;return;}
        const running=!!receipt, payload=data();if(running){payload.set('auto_receipt',receipt);payload.set('phase','run');}
        busy=true;form.setAttribute('aria-busy','true');form.querySelectorAll('button').forEach(b=>b.disabled=true);status.textContent=running?labels.scanning:labels.detecting;
        const controller=new AbortController(); activeRequest=controller;
        const timeout=setTimeout(()=>controller.abort(),running?180000:80000);
        try{
            const response=await fetch(running?root.dataset.runUrl:root.dataset.detectUrl,{method:'POST',body:payload,credentials:'same-origin',cache:'no-store',headers:{'Accept':'application/json'},signal:controller.signal});
            if(!response.ok){let message=labels.error;if(response.headers.get('content-type')?.includes('json')){const err=await response.json();message=err.message||labels.error;}throw new Error(message);}
            if(!running)show(await response.json());
            else resultView(await response.json());
        }catch(error){status.textContent=error.name==='AbortError'?labels.error:error.message;}
        finally{clearTimeout(timeout);activeRequest=null;busy=false;form.removeAttribute('aria-busy');form.querySelectorAll('button').forEach(b=>b.disabled=false);}
    });
    lifecycle.listen(window, 'pagehide',()=>{receipt=null;file=null;text.value='';picker.value='';});
    lifecycle.listen(window, 'pageshow',event=>{if(event.persisted&&root.querySelector('[data-smart-form]')){form.reset();reset();root.querySelector('[data-smart-filename]').textContent='';root.querySelector('[data-smart-remove]').hidden=true;}});
});

});
