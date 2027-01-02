const test=require('node:test');
const assert=require('node:assert/strict');
const core=require('../studio-core.js');
test('default script and original title retained',()=>{
 const a=core.scenes('AI가 바꾸는 미래 도시','');
 assert.equal(a.length,6);assert.equal(a[0].text,'AI가 바꾸는 미래 도시');assert.ok(a.every(x=>!x.quiz));
});
test('quiz markers stripped, explicit quiz only, question punctuation retained',()=>{
 const a=core.scenes('제목','[퀴즈] 정답은 무엇일까요?\n[정답] 품질입니다.\n다른 질문? 다음 문장.');
 assert.deepEqual(a,[{text:'제목',quiz:false},{text:'정답은 무엇일까요?',quiz:true},{text:'품질입니다.',quiz:false},{text:'다른 질문?',quiz:false},{text:'다음 문장.',quiz:false}]);
});
test('empty or oversized quiz rejected',()=>{
 assert.throws(()=>core.scenes('제목','[퀴즈] '));
 assert.throws(()=>core.scenes('제목','[퀴즈] '+'가'.repeat(161)));
});
test('long normal line split without dropping characters',()=>{
 const a=core.scenes('제목','가'.repeat(160));assert.equal(a.slice(1).map(x=>x.text).join('').length,160);assert.ok(a.slice(1).every(x=>x.text.length<=72));
});
test('estimate extends target and exact wait',()=>{
 const sc=core.scenes('제목','[퀴즈] 질문\n[정답] 답');
 const r=core.estimate(sc,2,3);assert.ok(r.duration>2);const q=r.timeline[1];assert.ok(Math.abs(q.waitEnd-q.speechEnd-3)<1e-8);
 assert.equal(core.sceneAt(r.timeline,q.speechEnd).countdown,3);
 assert.equal(core.sceneAt(r.timeline,q.waitEnd).i,2);
});
test('correct SRT, inclusive start/exclusive end & time rollover',()=>{
 const sc=[{text:'질문',quiz:true},{text:'정답',quiz:false}];
 const tl=[{...sc[0],start:0,speechEnd:1,waitEnd:4,end:4},{...sc[1],start:4,speechEnd:5,waitEnd:5,end:6}];
 core.validateTimeline(tl,sc,6,3);
 assert.equal(core.sceneAt(tl,1.1).countdown,3);assert.equal(core.sceneAt(tl,3.1).countdown,1);assert.equal(core.sceneAt(tl,4).i,1);
 assert.equal(core.toSrt(tl),'1\n00:00:00,000 --> 00:00:04,000\n질문\n\n2\n00:00:04,000 --> 00:00:06,000\n정답\n');
 assert.equal(core.stamp(59.9999),'00:01:00,000');
});
test('timeline corruption fails closed',()=>{
 const sc=[{text:'x',quiz:true}];
 assert.throws(()=>core.validateTimeline([{...sc[0],start:0,speechEnd:1,waitEnd:3,end:3}],sc,3,3));
 assert.throws(()=>core.validateTimeline([{...sc[0],start:0,speechEnd:1,waitEnd:4,end:4}],sc,5,3));
 assert.throws(()=>core.validateTimeline([{...sc[0],text:'other',start:0,speechEnd:1,waitEnd:4,end:4}],sc,4,3));
});
test('invalid wave rejected',()=>assert.throws(()=>core.wavBlob('aGVsbG8=')));
