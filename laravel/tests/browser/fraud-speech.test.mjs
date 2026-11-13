import test from 'node:test';
import assert from 'node:assert/strict';
import {speakAdvice} from '../../public/js/fraud-speech.mjs';
const messages={unavailable:'unavailable',ready:'reading',error:'stopped'};
test('Arabic advice selects a local Arabic voice and never records input',()=>{
 let spoken; const local={lang:'ar-JO',localService:true};
 const synth={getVoices:()=>[{lang:'ar-SA',localService:false},local],cancel(){},speak(value){spoken=value;}};
 const status={textContent:''};
 assert.equal(speakAdvice('تواصل مع البنك أولًا','ar',synth,class{constructor(text){this.text=text;}},status,messages),true);
 assert.equal(spoken.voice,local);assert.equal(spoken.lang,'ar-JO');assert.equal(status.textContent,'reading');
});
test('missing or remote-only voices stay explicit without speaking',()=>{
 let calls=0;const status={textContent:''};
 const synth={getVoices:()=>[{lang:'ar-SA',localService:false}],speak(){calls++;}};
 assert.equal(speakAdvice('إرشاد','ar',synth,class{},status,messages),false);
 assert.equal(calls,0);assert.equal(status.textContent,'unavailable');
 assert.equal(speakAdvice('Advice','en',null,null,status,messages),false);
});
test('browser speech failures are reported without an uncaught error',()=>{
 const status={textContent:''};const synth={getVoices:()=>[{lang:'ar-JO',localService:true}],cancel(){},speak(){throw new Error('test-only browser failure');}};
 assert.equal(speakAdvice('إرشاد','ar',synth,class{},status,messages),false);
 assert.equal(status.textContent,'stopped');
});
