'use strict';
// This inert helper is loaded only by an explicit online press on the native audio error action.
if(typeof audioTool==='function')audioLookup=async function(node,id,fileId,label,button,current){
  const canFind=Number.isSafeInteger(id)&&id>0&&id<Number.MAX_SAFE_INTEGER&&
    typeof fileId==='string'&&/^f_[a-f0-9]{32}$/.test(fileId);
  if(!canFind){label.textContent='找不到可用的语音链接。';return;}
  // An old request may still resolve in a browser after the owning view goes away.
  const controller=new AbortController(), stop=()=>controller.abort(), options={signal:controller.signal};
  window.addEventListener('offline',stop,options);
  document.addEventListener('fish-ws-down',stop,options);
  window.addEventListener('pagehide',stop,options);
  document.addEventListener('fish-unpair',stop,options);
  document.addEventListener('fish-reading-view',()=>{if(state.view!=='chat')stop();},options);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();},options);
  document.addEventListener('beforetoggle',e=>{
    if(e.target.tagName==='DIALOG'&&e.newState==='open')stop();
  },{...options,capture:true});
  try {
    const result=await api(`/api/history?before=${id+1}&limit=1`,{signal:controller.signal});
    if(controller.signal.aborted||!current())return;
    const saved=Array.isArray(result?.messages)&&result.messages.length===1&&result.messages[0]?.id===id
      ?result.messages[0]:null;
    const part=Array.isArray(saved?.parts)&&saved.parts.find(p=>p?.file_id===fileId&&p.type==='audio');
    const url=typeof part?.url==='string'?new URL(part.url,location.origin):null;
    if(!url||url.origin!==location.origin||url.pathname!==`/api/media/${fileId}`||url.username||url.password||url.hash||
       !/^\d{1,12}$/.test(url.searchParams.get('exp')||'')||
       !/^[a-f0-9]{64}$/.test(url.searchParams.get('sig')||'')||
       (url.searchParams.get('thumb')||'0')!=='0'){
      label.textContent='找不到可用的语音链接。';return;
    }
    node.pause();
    node.src=url.href;
    node.load(); // Even an identical renewed URL must clear the native error state.
    const refocus=document.activeElement===button;
    button.hidden=true;
    label.textContent='链接已刷新，请点播放。';
    if(refocus)node.focus({preventScroll:true});
  } finally {
    controller.abort();
  }
};
