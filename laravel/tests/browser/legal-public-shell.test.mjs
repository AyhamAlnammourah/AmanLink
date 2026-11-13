import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
const source=await readFile(new URL('../../public/service-worker.js',import.meta.url),'utf8');
test('offline HTML enforces self-only scripts without inline JavaScript and sends no referrer',async()=>{
 const html=await readFile(new URL('../../public/offline.html',import.meta.url),'utf8');
 assert.match(html,/http-equiv="Content-Security-Policy"/);assert.match(html,/script-src 'self'/);
 assert.match(html,/name="referrer" content="no-referrer"/);assert.doesNotMatch(html,/'unsafe-inline'|'unsafe-eval'/);
});
function worker() {
 const listeners={}, assets=[], writes=[];
 const context={URL, self:{location:{origin:'https://amanlink.example'},clients:{claim:async()=>{}},addEventListener:(name,fn)=>listeners[name]=fn},
  caches:{open:async()=>({addAll:async paths=>assets.push(...paths),put:async(...args)=>writes.push(args)}),keys:async()=>[],match:async path=>({offline:path})},
  fetch:async()=>({ok:true,clone(){return this;}})};
 vm.runInNewContext(source,context);return {listeners,assets,writes,context};
}
test('offline shell includes legal styles and never precaches policy, account or result HTML',async()=>{
 const w=worker();let done;w.listeners.install({waitUntil:p=>done=p});await done;
 assert.ok(w.assets.includes('/css/legal.css'));assert.ok(w.assets.includes('/offline.html'));
 for(const path of ['/privacy','/terms','/contact','/admin/legal','/profile','/scan/link']) assert.ok(!w.assets.includes(path));
});
test('legal pages use network without persistent caching and POST requests are not intercepted',async()=>{
 const w=worker();let response;
 w.listeners.fetch({request:{url:'https://amanlink.example/privacy?lang=ar',method:'GET',mode:'navigate'},respondWith:p=>response=p});
 assert.equal((await response).ok,true);assert.equal(w.writes.length,0);
 let intercepted=false;w.listeners.fetch({request:{url:'https://amanlink.example/legal/requests/rights',method:'POST',mode:'navigate'},respondWith:()=>intercepted=true});
 assert.equal(intercepted,false);
 w.context.fetch=async()=>{throw new Error('offline');};
 w.listeners.fetch({request:{url:'https://amanlink.example/contact',method:'GET',mode:'navigate'},respondWith:p=>response=p});
 assert.equal((await response).offline,'/offline.html');assert.equal(w.writes.length,0);
});
