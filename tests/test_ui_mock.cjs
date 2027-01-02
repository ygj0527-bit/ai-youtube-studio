/* Front-end wiring test using DOM/MediaRecorder doubles, not a real browser or video encoder. */
const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process');
const root=path.resolve(__dirname,'..');
const html=fs.readFileSync(path.join(root,'IssueKing_Studio.html'),'utf8'),src=html.split('<script>')[1].split('</script>')[0];
function makeEnv(){
 const downloads=[],recorders=[],draws=[];
 function el(id=''){
  let classes=new Set();
  return {id,value:'',children:[],files:[],style:{},dataset:{},textContent:'',innerText:'',innerHTML:'',disabled:false,
    classList:{contains:x=>classes.has(x),toggle(x,v){if(v)classes.add(x);else classes.delete(x)}},
    append(x){this.children.push(x)},replaceChildren(x){this.children=[x]},
    click(){if(this.download)downloads.push(this.download)},scrollIntoView(){},select(){},showModal(){this.open=true},close(){this.open=false},
    addEventListener(){},getContext(){return ctx},toDataURL(){return 'data:image/jpeg;base64,AA=='},captureStream(){return stream('video')}
  };
 }
 const ctx=new Proxy({}, {get(t,k){if(k==='measureText')return s=>({width:s.length*20});if(k==='createLinearGradient')return ()=>({addColorStop(){}});if(k==='fillText')return (s)=>draws.push(s);return t[k]||(()=>{})}});
 function stream(kind){const tr={kind,readyState:'live',stop(){}};return {tracks:[tr],addTrack(x){this.tracks.push(x)},getTracks(){return this.tracks},getAudioTracks(){return this.tracks.filter(x=>x.kind==='audio')}}}
 const ids={};for(const m of html.matchAll(/\bid=([A-Za-z][A-Za-z0-9]*)/g))ids[m[1]]=el(m[1]);
 const nav=el('nav');nav.children=Array.from({length:4},()=>el());nav.children.forEach(x=>x.parentElement=nav);
 for(const k of ['ratio','stylePick']){ids[k].children=Array.from({length:k==='ratio'?2:3},()=>el());ids[k].children[0].classList.toggle('on',true)}
 Object.assign(ids.topic,{value:'AI가 바꾸는 미래 도시'});Object.assign(ids.duration,{value:'15'});Object.assign(ids.audioMode,{value:'auto'});Object.assign(ids.speechRate,{value:'.9'});Object.assign(ids.quizWait,{value:'3'});
 const document={getElementById:k=>ids[k],querySelectorAll:k=>k==='nav button'?nav.children:[],createElement:()=>el()};
 const fixture=(body)=>JSON.parse(cp.execFileSync(process.env.PYTHON||'python',['-c','import sys,json,server; r=server.synthesize(json.loads(sys.stdin.read()),server.fixture_wav);r["engine"]="fixture";print(json.dumps(r))'],{cwd:root,input:JSON.stringify(body),maxBuffer:12e6,encoding:'utf8'}));
 class FakeAudio{pause(){}load(){}removeAttribute(){}}
 class AC{resume(){return Promise.resolve()}close(){return Promise.resolve()}createBufferSource(){return {connect(){},start(){},stop(){}}}createMediaStreamDestination(){return {stream:stream('audio')}}async decodeAudioData(buf){return {duration:(buf.byteLength-44)/48000}}}
 class Recorder{static isTypeSupported(){return true}constructor(s,opt){this.stream=s;this.mimeType=opt.mimeType;this.state='inactive';recorders.push(this)}start(){this.state='recording'}stop(){this.state='inactive';this.ondataavailable?.({data:new Blob(['fake'])});this.onstop?.()}}
 let tick=0;const c={...ids,document,localStorage:{},Audio:FakeAudio,AudioContext:AC,MediaRecorder:Recorder,Blob,Uint8Array,ArrayBuffer,AbortController,
    URL:{createObjectURL:()=> 'blob:mock',revokeObjectURL(){}},atob,btoa,structuredClone,console,
    setTimeout:(f,ms)=>{let t=setTimeout(f,ms===33?0:ms);if(ms!==33)t.unref();return t},clearTimeout,requestAnimationFrame:()=>0,cancelAnimationFrame(){},performance:{now:()=>tick+=5000},
    fetch:async(url,opt)=>({ok:true,json:async()=>url==='/api/status'?{token:'test',available:true,engine:'fixture',label:'테스트 전용',ffmpeg:true}:fixture(JSON.parse(opt.body))}),
    confirm:()=>true,alert(){},scrollTo(){},navigator:{},IKCore:require('../studio-core.js')};
 c.window=c;
 vm.createContext(c);vm.runInContext(src,c);
 return {c,ids,recorders,downloads,draws,run:code=>vm.runInContext(code,c)};
}
test('generated audio actually routed into recorder and no-file manual fails closed (mock)',async()=>{
 const e=makeEnv();
 // Await initial async server status and generate() finally.
 await new Promise(r=>setImmediate(r));
 e.ids.script.value='[퀴즈] 무엇일까요?\n[정답] 품질입니다.';
 assert.equal(await e.run('generate()'),true);
 assert.match(e.ids.ttsStatus.textContent,/테스트 전용 신호음/);
 assert.ok(e.run('audioBlob.size')>44);
 assert.equal(e.run('p.timeline[1].waitEnd-p.timeline[1].speechEnd'),3);
 await e.run('renderVideo()');
 assert.ok(e.recorders[0].stream.tracks.some(x=>x.kind==='audio'));
 assert.ok(e.downloads.some(x=>x.endsWith('.webm')));
 const old=e.downloads.length;
 e.ids.audioMode.value='manual';
 assert.equal(await e.run('generate()'),false);
 await e.run('renderVideo()');
 assert.equal(e.downloads.length,old);
 assert.match(e.ids.ttsStatus.textContent,/선택/);
});
