import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
const source=await readFile(new URL('../../public/service-worker.js',import.meta.url),'utf8');
test('offline HTML enforces self-only scripts without inline JavaScript and sends no referrer',async()=>{
 const html=await readFile(new URL('../../public/offline.html',import.meta.url),'utf8');
 assert.match(html,/http-equiv="Content-Security-Policy"/);assert.match(html,/script-src 'self'/);
 assert.match(html,/name="referrer" content="no-referrer"/);assert.doesNotMatch(html,/'unsafe-inline'|'unsafe-eval'/);
 assert.match(html,/Take a moment/);assert.match(html,/خذ لحظة/);assert.match(html,/offline-result/);
 assert.match(html,/stylesheet.*css\/app\.css/s);assert.doesNotMatch(html,/<style|\sstyle=/i);
 assert.match(html,/\?lang=ar/);assert.doesNotMatch(html,/css\/(?:legal|redesign|universal)\.css/);
});
test('PWA manifest keeps its install scope without visual assets',async()=>{
 const manifest=JSON.parse(await readFile(new URL('../../public/manifest.webmanifest',import.meta.url),'utf8'));
 assert.equal(manifest.short_name,'AmanLink');assert.equal(manifest.start_url,'/');assert.equal(manifest.scope,'/');
 assert.equal(manifest.theme_color,'#FAF8F2');assert.equal(manifest.background_color,'#FAF8F2');assert.equal('icons' in manifest,false);
});
function worker() {
 const listeners={}, assets=[], writes=[];
 const context={URL, self:{location:{origin:'https://amanlink.example'},clients:{claim:async()=>{}},addEventListener:(name,fn)=>listeners[name]=fn},
  caches:{open:async()=>({addAll:async paths=>assets.push(...paths),put:async(...args)=>writes.push(args)}),keys:async()=>[],match:async path=>({offline:path})},
  fetch:async()=>({ok:true,clone(){return this;}})};
 vm.runInNewContext(source,context);return {listeners,assets,writes,context};
}
test('offline shell caches only its functional assets and never precaches private HTML',async()=>{
 const w=worker();let done;w.listeners.install({waitUntil:p=>done=p});await done;
 assert.deepEqual(w.assets,['/offline.html','/css/app.css','/js/offline.js','/js/vendor/jsQR.js','/manifest.webmanifest']);
 assert.ok(w.assets.includes('/manifest.webmanifest'));
 for(const path of ['/privacy','/terms','/contact','/admin/legal','/profile','/scan/link']) assert.ok(!w.assets.includes(path));
});
test('offline QR feedback explains local decoding in Arabic and English',async()=>{
 const js=await readFile(new URL('../../public/js/offline.js',import.meta.url),'utf8');
 assert.match(js,/const bilingual =/);assert.match(js,/تمت القراءة محلياً/);assert.match(js,/Decoded locally/);
 assert.match(js,/Password hidden/);assert.match(js,/كلمة المرور مخفية/);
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
