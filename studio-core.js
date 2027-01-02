/* Pure timeline/format utilities, also runnable under Node for tests. */
(function(root){
  'use strict';
  const clamp=(x,min,max)=>Math.min(max,Math.max(min,x));
  function scenes(title, body){
    const fallback=title==='AI가 바꾸는 미래 도시'
      ? ['퇴근길 신호등이 차의 흐름을 읽는다면?','버스는 승객이 몰리는 시간에 더 자주 올 수 있어요.','건물은 사람이 없는 층의 냉방을 줄일 수 있죠.','그런데 누가 우리 이동 기록을 관리할까요?','여러분이 바라는 미래 도시는 어떤 모습인가요?']
      : ['‘'+title+'’ 하면 무엇이 먼저 떠오르나요?','이 변화가 내 일상에 어떤 영향을 줄까요?','가장 큰 혜택은 누구에게 돌아갈까요?','반대로 우리가 놓치고 있는 점은 뭘까요?','여러분의 생각을 댓글로 남겨 주세요.'];
    const result=[{text:title.trim(),quiz:false}];
    for (let line of body.trim()?body.split(/\r?\n+/):fallback){
      line=line.trim();if(!line)continue;
      let match=line.match(/^\[(퀴즈|정답)\]\s*(.*)$/);
      if(match){
        const text=match[2].trim();
        if(!text)throw Error('퀴즈 또는 정답 다음에 문장을 입력하세요.');
        if(Array.from(text).length>160)throw Error('퀴즈·정답은 장면당 160자 이하로 입력하세요.');
        result.push({text,quiz:match[1]==='퀴즈'});continue;
      }
      for(const sentence of line.split(/(?<=[.!?。！？])\s+/)){
        // Keep short sentences intact; split long sentences on word boundaries where possible.
        let part='';
        for(const word of sentence.trim().split(/\s+/)){
          if(!word)continue;
          const chars=Array.from(word);
          if(chars.length>72){
            if(part){result.push({text:part,quiz:false});part='';}
            for(let i=0;i<chars.length;i+=72)result.push({text:chars.slice(i,i+72).join(''),quiz:false});
          }else if(Array.from(part+' '+word).length>72){
            if(part)result.push({text:part,quiz:false});
            part=word;
          }else part=(part+' '+word).trim();
        }
        if(part)result.push({text:part,quiz:false});
      }
    }
    if(result.length>65)throw Error('장면을 65개 이하로 줄여 주세요.');
    return result;
  }
  function estimate(sc,target,wait){
    // Used only for silent/manual mode and before real audio arrives.
    wait=clamp(Number(wait)||0,0,15);
    const gaps=sc.map(s=>s.quiz?wait:0);
    const totalGap=gaps.reduce((a,b)=>a+b,0);
    const speaking=Math.max(Number(target)-totalGap,sc.length*.8);
    const per=speaking/sc.length;
    let pos=0;
    const timeline=sc.map((s,i)=>{
      const start=pos, speechEnd=start+per, waitEnd=speechEnd+gaps[i];
      pos=waitEnd;return {...s,start,speechEnd,waitEnd,end:pos};
    });
    return {timeline,duration:pos};
  }
  function validateTimeline(timeline,sc,duration,wait){
    if(!Array.isArray(timeline)||timeline.length!==sc.length||!Number.isFinite(duration)||duration<=0||duration>180)throw Error('음성 시간 정보 오류');
    let last=0;
    timeline.forEach((s,i)=>{
      if(s.text!==sc[i].text||s.quiz!==sc[i].quiz||![s.start,s.speechEnd,s.waitEnd,s.end].every(Number.isFinite)||
        Math.abs(s.start-last)>.002||s.speechEnd<=s.start||s.waitEnd<s.speechEnd-.002||s.end<s.waitEnd-.002||
        Math.abs(s.waitEnd-s.speechEnd-(s.quiz?wait:0))>.002)throw Error('장면 동기화 데이터 오류');
      last=s.end;
    });
    if(Math.abs(last-duration)>.002)throw Error('영상과 음성 길이가 일치하지 않습니다.');
    return timeline;
  }
  function sceneAt(timeline,sec){
    const index=timeline.findIndex(x=>sec<x.end);
    const i=index<0?timeline.length-1:index, s=timeline[i];
    return {i,s,f:clamp((sec-s.start)/Math.max(.001,s.end-s.start),0,1),countdown:s.quiz&&sec>=s.speechEnd&&sec<s.waitEnd?Math.ceil(s.waitEnd-sec):0};
  }
  function stamp(sec){
    let ms=Math.max(0,Math.round(sec*1000));
    const h=Math.floor(ms/3600000);ms%=3600000;const m=Math.floor(ms/60000);ms%=60000;const s=Math.floor(ms/1000);ms%=1000;
    return [h,m,s].map(x=>String(x).padStart(2,'0')).join(':')+','+String(ms).padStart(3,'0');
  }
  function toSrt(timeline){
    // Match the burned-in scene captions, including the quiz hold.
    return timeline.map((s,i)=>(i+1)+'\n'+stamp(s.start)+' --> '+stamp(s.end)+'\n'+s.text+'\n').join('\n');
  }
  function wavBlob(base64){
    if(typeof base64!=='string'||!base64)throw Error('음성 파일이 비어 있습니다.');
    const binary=atob(base64), bytes=new Uint8Array(binary.length);
    for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);
    if(String.fromCharCode(...bytes.slice(0,4))!=='RIFF'||String.fromCharCode(...bytes.slice(8,12))!=='WAVE')throw Error('WAV 음성 파일 오류');
    return new Blob([bytes],{type:'audio/wav'});
  }
  const api={scenes,estimate,validateTimeline,sceneAt,toSrt,wavBlob,stamp};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.IKCore=api;
})(typeof globalThis!=='undefined'?globalThis:this);
