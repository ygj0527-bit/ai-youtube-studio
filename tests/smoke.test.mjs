import { readFileSync } from 'node:fs';
import { Script } from 'node:vm';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import core from '../studio-core.js';

const html=readFileSync(new URL('../IssueKing_Studio.html',import.meta.url),'utf8');
const scripts=[...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)];
test('v2 HTML retains title and key production controls',()=>{
 assert.match(html,/<title>[^<]+<\/title>/i);
 for(const id of ['generateBtn','exportBtn','fastMp4','audioMode','quizWait','ttsStatus','play','script']){
   assert.match(html,new RegExp('id=["\\\']?'+id+'\\b','i'));
 }
 assert.ok(scripts.some(([,attrs])=>attrs.includes('studio-core.js')));
});
test('inline JavaScript parses without syntax errors',()=>{
 for(const [,attrs,body] of scripts)if(!/\btype\s*=\s*["']application\/json/i.test(attrs))new Script(body);
});
test('v2 scene plan and explicit quiz marker retain text; overlong scene rejected',()=>{
 const scenes=core.scenes('Quality control','First scene. Second scene.\n[퀴즈] 질문?\n[정답] 답!');
 assert.deepEqual(scenes.map(s=>s.text),['Quality control','First scene.','Second scene.','질문?','답!']);
 assert.equal(scenes[3].quiz,true);
 const est=core.estimate(scenes,20,3);
 assert.ok(Math.abs(est.timeline[3].waitEnd-est.timeline[3].speechEnd-3)<1e-8);
 assert.throws(()=>core.scenes('Quality control','[퀴즈] '+'가'.repeat(161)));
});
