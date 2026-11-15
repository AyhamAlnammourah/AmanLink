import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {File} from 'node:buffer';
import vm from 'node:vm';
const source=await readFile(new URL('../../public/js/universal.js',import.meta.url),'utf8');

class Element {
 constructor(tag='div'){this.tag=tag;this.children=[];this.events={};this.checked=false;this.required=false;this.hidden=false;this.value='';this.dataset={};this.classList={add(){},remove(){}};this.attrs={};this.ownText='';}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(...nodes){this.children=[...nodes];this.replaced=true;}
 set textContent(value){this.ownText=String(value);this.children=[];}
 get textContent(){return this.ownText+this.children.map(n=>n.textContent).join('');}
 addEventListener(name,fn){(this.events[name]??=[]).push(fn);}
 async emit(name,extra={}){for(const fn of this.events[name]||[])await fn({preventDefault(){},...extra});}
 setAttribute(name,value){this.attrs[name]=value;}
 removeAttribute(name){delete this.attrs[name];}
 focus(){this.focused=true;}
 setRangeText(value){this.value+=value;}
}
function harness({auth=true,clipboard={},language='en',advice=false}={}){
 const root=new Element(),form=new Element('form'),text=new Element('textarea'),picker=new Element('input'),status=new Element('p');picker.files=[];
 const keys=['review','inputs','options','run','confirm','filename','remove','reset','drop','paste','override','detected','note','expert','detect'];
 const nodes=Object.fromEntries(keys.map(k=>[k,new Element()]));nodes.review.hidden=true;
 const permissions=Object.fromEntries(['providers','dns','breach','registration'].map(name=>{const area=new Element();area.input=new Element('input');area.querySelector=()=>area.input;return [name,area];}));
 const checkboxes=[nodes.confirm,...Object.values(permissions).map(p=>p.input)],buttons=[nodes.run,nodes.remove,nodes.reset,nodes.paste,nodes.detect];
 const radios=()=>nodes.options.children.map(label=>label.children[0]);
 const labels={detecting:'Detecting',scanning:'Scanning',detected:'Detected :type, scan :scanner',error:'Unavailable',clipboard_hint:'Use keyboard paste',login:'Sign in first',invalid:'Invalid input',confidence:'Confidence',confidence_note:'Routing only',confidence_values:{high:'High',medium:'Medium',low:'Low'},scanners:{message:'Message check',link:'Link check',breach:'Exposure check',file:'File check',qr:'Picture code',combined:'Combined',domain:'Registration',email:'Email check'},coverage:'Limited coverage',ambiguous:'Choose an interpretation',choose:'Choose',expert:'Detection evidence',again:'Start again'};
 if(advice)labels.advice={banner_title:'Never share secrets',banner:'Do not share OTP or passwords',now:'Next steps',lost_title:'Money lost?',bank_first:'Call your bank first',report_second:'Then report',find_bank:'Find official bank',bank_empty:'Use a known number',reporting:'Reporting',reporting_empty:'No verified channel',psd_unavailable:'Channel unavailable',read:'Read advice',stop:'Stop reading',speech_unavailable:'Speech unavailable',speech_url:'/js/fraud-speech.mjs',directory_url:'/directory?type=bank'};
 root.dataset={labels:JSON.stringify(labels),auth:auth?'1':'0',detectUrl:'/scan/auto/detect',runUrl:'/scan/auto'};
 root.querySelector=selector=>{
  if(selector==='[data-smart-form]')return root.replaced?null:form;
  if(selector==='[data-smart-status]')return status;
  if(selector.startsWith('[data-smart-permission='))return permissions[selector.match(/"(.*?)"/)[1]];
  const key=selector.match(/^\[data-smart-(.+)\]$/)?.[1];return nodes[key]??null;
 };
 form.querySelector=selector=>selector==='[name=text]'?text:selector==='[name=file]'?picker:selector==='[name=scanner_override]:checked'?radios().find(r=>r.checked):null;
 form.querySelectorAll=selector=>selector==='button'?buttons:selector.includes('checkbox')?checkboxes:[];
 form.reportValidity=()=>!checkboxes.some(i=>i.required&&!i.checked)&&(!radios().some(i=>i.required)||radios().some(i=>i.checked));form.reset=()=>{};
 class Data {
  constructor(){this.values=new Map([['text',text.value],['_token','synthetic-csrf']]);const radio=radios().find(r=>r.checked);if(radio)this.values.set('scanner_override',radio.value);for(const [name,p] of Object.entries(permissions)){const field={providers:'consent',dns:'dns_consent',breach:'breach_consent',registration:'lookup_consent'}[name];if(p.input.checked)this.values.set(field,'1');}if(nodes.confirm.checked)this.values.set('confirmed','1');}
  delete(key){this.values.delete(key);}append(key,value){this.values.set(key,value);}set(key,value){this.values.set(key,value);}get(key){return this.values.get(key)??null;}
 }
 const calls=[],responses=[],windowEvents={};const document={documentElement:{lang:language},querySelectorAll:()=>[root],createElement:tag=>new Element(tag)};
 vm.runInNewContext(source,{document,navigator:{clipboard},window:{addEventListener:(name,fn)=>windowEvents[name]=fn},FormData:Data,File,AbortController,setTimeout,clearTimeout,fetch:async(url,options)=>{calls.push({url,options});const data=responses.shift();assert.ok(data,'Unexpected request');return {ok:true,json:async()=>data};}});
 return {root,form,text,picker,status,nodes,permissions,radios,calls,responses,windowEvents,labels};
}
const detected=(scanner='message',extra={})=>({detection:{type:'message',type_label:'a message',routed_scanner:scanner,alternatives:[scanner],...extra},auto_receipt:'synthetic-signed-review',requires_choice:false});
const result=()=>({presentation:{title:'Use caution',summary:'Observed guidance',action:'Verify independently'},parts:[{label:'Message',view:{summary:{ar:'إرشاد',en:'Guidance'},recommended_action:{ar:'تحقق',en:'Verify'},evidence:[{explanation:{ar:'ملاحظة',en:'Observation'}}],qr_urls:['https://example.test/<script>']}}],expert:false});

test('two stages require explicit confirmation; raw HTML is text only and no content enters browser storage',async()=>{
 const h=harness();h.text.value='Harmless message';h.responses.push(detected());await h.form.emit('submit');assert.equal(h.calls.length,1);assert.equal(h.calls[0].options.body.get('text'),'Harmless message');assert.equal(h.nodes.review.hidden,false);
 await h.form.emit('submit');assert.equal(h.calls.length,1);h.nodes.confirm.checked=true;h.responses.push(result());await h.form.emit('submit');assert.equal(h.calls.length,2);assert.equal(h.calls[1].url,'/scan/auto');assert.equal(h.calls[1].options.body.get('auto_receipt'),'synthetic-signed-review');assert.equal(h.calls[1].options.body.get('consent'),null);assert.ok(h.root.textContent.includes('<script>'));assert.ok(!allNodes(h.root).some(n=>n.tag==='script'||n.tag==='img'));assert.equal(h.text.value,'');
 assert.doesNotMatch(source,/localStorage|sessionStorage|indexedDB|document\.write|innerHTML|createObjectURL/);
});
function allNodes(node){return [node,...node.children.flatMap(allNodes)];}
test('a bare email cannot run behind generic consent; HIBP permission is separate',async()=>{
 const h=harness();h.text.value='fixture@example.test';h.responses.push(detected('breach',{type:'email_address'}));await h.form.emit('submit');assert.equal(h.permissions.breach.hidden,false);assert.equal(h.permissions.breach.input.required,true);h.nodes.confirm.checked=true;h.permissions.providers.input.checked=true;await h.form.emit('submit');assert.equal(h.calls.length,1);h.permissions.breach.input.checked=true;h.responses.push(result());await h.form.emit('submit');assert.equal(h.calls[1].options.body.get('breach_consent'),'1');
});
test('ambiguous interpretation requires a one-tap explicit choice before confirmation',async()=>{
 const h=harness();h.text.value='From: fixture';h.responses.push({...detected('message',{alternatives:['message','email']}),requires_choice:true});await h.form.emit('submit');assert.equal(h.nodes.override.open,true);assert.ok(h.radios().every(r=>!r.checked));h.nodes.confirm.checked=true;await h.form.emit('submit');assert.equal(h.calls.length,1);h.radios()[1].checked=true;await h.radios()[1].emit('change');assert.ok(h.nodes.detected.textContent.includes('Email check'));h.responses.push(result());await h.form.emit('submit');assert.equal(h.calls[1].options.body.get('scanner_override'),'email');
});
test('picker and dropped files use original bytes without trusting or rendering the declared type',async()=>{
 const h=harness();const file=new File(['harmless bytes'],'renamed.txt',{type:'application/pdf'});h.picker.files=[file];await h.picker.emit('change');assert.equal(h.nodes.filename.textContent,'renamed.txt');h.responses.push(detected('qr'));await h.form.emit('submit');assert.equal(h.calls[0].options.body.get('file'),file);assert.equal(h.calls[0].options.body.get('file').type,'application/pdf');assert.ok(!allNodes(h.root).some(n=>n.tag==='img'));
 const other=harness();await other.nodes.drop.emit('drop',{dataTransfer:{files:[file,file],getData:()=>''}});assert.equal(other.status.textContent,'Invalid input');assert.equal(other.calls.length,0);
});
test('clipboard reads require the button, ignore HTML-only content, and never fetch remote images',async()=>{
 let reads=0;const h=harness({clipboard:{read:async()=>{reads++;return [{types:['text/html'],getType:()=>{throw new Error('HTML must not be read');}}];}}});assert.equal(reads,0);await h.nodes.paste.emit('click');assert.equal(reads,1);assert.equal(h.status.textContent,'Use keyboard paste');assert.equal(h.calls.length,0);
 const image=harness({clipboard:{read:async()=>[{types:['image/png'],getType:async()=>new Blob(['harmless fixture'])}]}});await image.nodes.paste.emit('click');assert.equal(image.nodes.filename.textContent,'clipboard-image.bin');assert.equal(image.calls.length,0);
});
test('guest input stays local; missing coverage is visible and pagehide clears ephemeral material',async()=>{
 const guest=harness({auth:false});guest.text.value='Private draft';await guest.form.emit('submit');assert.equal(guest.calls.length,0);assert.equal(guest.status.textContent,'Sign in first');
 const h=harness();h.text.value='Private draft';h.responses.push({...detected(),coverage_limited:true});await h.form.emit('submit');assert.equal(h.nodes.note.textContent,'Limited coverage');h.windowEvents.pagehide();assert.equal(h.text.value,'');
});
test('combined caution results stay readable and keep response steps in a closed disclosure',async()=>{
 const h=harness({advice:true});h.text.value='Harmless fixture';h.responses.push(detected());await h.form.emit('submit');h.nodes.confirm.checked=true;
 const response=result();response.presentation.tone='use_caution';response.presentation.fraud_advice={show_banner:true,steps:['Keep the file closed'],reporting:[],psd_available:false};h.responses.push(response);await h.form.emit('submit');
 assert.ok(h.root.textContent.includes('Never share secrets'));assert.ok(h.root.textContent.includes('Call your bank first'));assert.ok(h.root.textContent.includes('No verified channel'));
 const guide=allNodes(h.root).find(n=>n.tag==='details'&&n.dataset.fraudAdvice==='');
 assert.equal(guide.open,false);
 assert.ok(allNodes(h.root).find(n=>n.tag==='h2').focused);
 assert.doesNotMatch(h.root.textContent,/account is not frozen|Safe •/i);
 assert.equal(h.calls.length,2);
});
