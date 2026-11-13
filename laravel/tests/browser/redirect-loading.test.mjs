import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';

test('redirect submission announces localized loading and recovers on back navigation',async()=>{
 const source=await readFile(new URL('../../public/js/app.js',import.meta.url),'utf8');
 const ready=[],events={},formEvents={},attributes={};
 const button={innerHTML:'Observe',disabled:false,classList:{add(){},remove(){}}};
 const form={dataset:{loadingText:'جارٍ تتبّع التحويلات…'},querySelector:()=>button,addEventListener:(name,fn)=>formEvents[name]=fn,setAttribute:(name,v)=>attributes[name]=v,removeAttribute:name=>delete attributes[name]};
 const document={addEventListener:(name,fn)=>{if(name==='DOMContentLoaded')ready.push(fn);},querySelector:()=>null,getElementById:()=>null,querySelectorAll:selector=>selector==='.scan-form'?[form]:[]};
 vm.runInNewContext(source,{document,window:{addEventListener:(name,fn)=>events[name]=fn}});
 ready.forEach(fn=>fn());formEvents.submit();
 assert.equal(button.textContent,'جارٍ تتبّع التحويلات…');assert.equal(button.disabled,true);assert.equal(attributes['aria-busy'],'true');
 events.pageshow();assert.equal(button.disabled,false);assert.equal(button.innerHTML,'Observe');assert.equal(attributes['aria-busy'],undefined);
});
