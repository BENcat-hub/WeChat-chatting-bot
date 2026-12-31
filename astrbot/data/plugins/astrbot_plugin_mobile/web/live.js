'use strict';

/* Authenticated World view. Snapshot strings never enter SVG markup. */
const livePageToken=()=>typeof ownsProfile==='function'?(ownsProfile()?state.token:''):
  state.token===localStorage.getItem('mobile_token')?state.token:'';
(() => {
  const byId = id => document.getElementById(id);
  const strip = byId('live-strip'), sheet = byId('live-sheet'), card = byId('now-card');
  if (!strip || !sheet || !card) return;
  const ROOM = new Map([['卧室','bedroom'],['客厅','living'],['厨房','kitchen'],['浴室','bathroom'],['阳台','balcony'],['玄关','entry']]);
  const ACTIVITIES = new Map([
    ['music',['客厅','在窗边写歌','write']], ['bath',['浴室','在泡澡','bath']],
    ['noodle',['厨房','在厨房煮面','cook']], ['balcony',['阳台','在阳台发呆','gaze']],
    ['album',['卧室','在翻旧相册','album']], ['drama',['客厅','在追老剧','watch']],
    ['piano',['客厅','在弹琴','piano']], ['clean',['卧室','在收拾房间','tidy']],
  ]);
  const MOOD = new Map(Object.entries({calm:'平静',tease:'撩',sulk:'别扭',needy:'黏人',shy:'害羞',proud:'得意',soft:'软'}));
  const PHASE = new Map(Object.entries({idle:'闲着',activity:'在忙自己的事',intimate:'亲密',aftercare:'余韵',sleep:'休息',away:'外出',foreplay:'前戏',penetration:'正戏',peak:'临界',climax:'到了'}));
  const AUTONOMY = new Map(Object.entries({follow:'跟着他',react:'回应',lead:'自己来'}));
  const STALE_MS = 42000;
  const FALLBACK_MS = 2500;
  const clock = new Intl.DateTimeFormat('zh-CN',{hour:'2-digit',minute:'2-digit',hour12:false});
  const text = (id, value) => {const node=byId(id);if(node.textContent!==value)node.textContent=value;};
  const currentToken=livePageToken;
  const number = value => typeof value === 'number' && Number.isFinite(value) ? value : null;
  const measure = (value,fmt) => number(value)===null?'—':fmt(value);

  let stream=null, subscribed=false, request=null, pending=null, record=null;
  let generation=0, acceptedToken='', timer=0, proof=0, artModule=null, renderArt=null;
  let disconnected=!navigator.onLine, uncertain=false, disabled=false;
  const now = () => performance.now();
  const owner = () => !!acceptedToken && currentToken()===acceptedToken;

  function clearSensitive() {
    generation++;stream=null;subscribed=false;proof=0;
    if(request)request.controller.abort();request=null;
    pending=null;record=null;acceptedToken='';disconnected=!navigator.onLine;uncertain=false;disabled=false;
    byId('live-details').open=false;
    byId('live-details').querySelector('details').open=false;
    if (sheet.open) sheet.close();
    draw();
  }
  function syncOwner() {
    const token=currentToken();
    if(token!==acceptedToken){clearSensitive();acceptedToken=token;}
    return Boolean(token);
  }
  function latestServerTime(at) {
    return record ? record.server + Math.max(0, at-record.at)/1000 : 0;
  }
  function model(at) {
    const w=record?.snap.world||{}, phase=w.phase;
    const stale=Boolean(record && (disconnected || uncertain || at-record.verified>=STALE_MS));
    const place=w.her_place || (w.apart!==true ? w.place : undefined);
    const room=ROOM.get(place);
    const base={mode:'unknown',scene:'unknown',pose:'none',night:false,place:'地点未确认',action:'等她的状态更新'};
    if (disabled && !record) return {...base,action:'状态未开启'};
    if (!record || !owner()) return {...base,mode:disconnected||uncertain?'offline':'unknown',action:disconnected||uncertain?'连上后查看她的状态':base.action};
    if (w.presence?.at_home===false || phase==='away') {
      Object.assign(base,{scene:'away',mode:'away',place:'离家状态',action:w.presence?.at_home===false?'你不在家，居家活动暂停':'居家活动暂停'});
    } else if (phase==='sleep') {
      Object.assign(base,{scene:room==='bedroom'?'sleep':room||'unknown',mode:'sleep',pose:room==='bedroom'?'sleep':'none',
        place:room?place:'地点未确认',action:'她在休息'});
    } else if (room && w.presence?.at_home===true) {
      const activity=w.activity||{}, match=ACTIVITIES.get(activity.id), limit=number(activity.ends_at);
      const active=match && match[0]===place && activity.room===place && limit!==null &&
        limit>latestServerTime(at) && (phase==='idle'||phase==='activity');
      Object.assign(base,{scene:room,mode:active?'activity':'room',pose:active?match[2]:'none',
        place,action:active?match[1]:'没有确认在做什么',end:active?limit:null});
    } else {
      base.action='还不知她在哪里';
    }
    const hour=number(w.hour);
    if(base.scene!=='unknown' && hour!==null && hour>=0 && hour<24)base.night=hour<6||hour>=20;
    if(stale)base.mode='stale';
    return base;
  }
  function metrics(snap) {
    const d=snap?.derived||{}, w=snap?.world||{}, desire=snap?.desire||{}, p=snap?.purge||{};
    const mood=snap?.emotion_core?.mood||desire.mood;
    text('live-mood',MOOD.get(mood)||'—');
    if(MOOD.has(mood))document.documentElement.dataset.mood=mood;
    else delete document.documentElement.dataset.mood;
    text('live-arousal',measure(desire.arousal,v=>String(Math.round(v))));
    text('live-temp',measure(w.body?.temperature,v=>`${v.toFixed(1)} °C`));
    text('live-wet',measure(d.wetness,v=>`${Math.round(v*100)}%`));
    text('live-my-place',ROOM.has(w.place)?w.place:'—');
    text('live-weather',typeof w.weather?.text==='string' && w.weather.text?w.weather.text:'—');
    text('live-phase',PHASE.get(d.phase)||PHASE.get(w.phase)||'—');
    text('live-autonomy',AUTONOMY.get(p.autonomy)||'—');
    text('live-gate',typeof p.gate_reason==='string' && p.gate_reason?p.gate_reason:'—');
    const notes=Array.isArray(p.guard_notes)?p.guard_notes.filter(n=>typeof n==='string'):[];
    text('live-notes',notes.length?notes.join('；'):'—');
    const pieces=Array.isArray(w.outfit)?w.outfit.slice(0,5):[];
    byId('live-wear').replaceChildren(...(pieces.length?pieces:(w.wearing?[{name:w.wearing}]:[])).filter(v=>v&&typeof v==='object').map(v=>{
      const chip=document.createElement('span');
      chip.textContent=String(v.cn||v.name||v.slot||'').slice(0,32);
      if (v.state==='off') chip.dataset.state='off';
      return chip;
    }).filter(n=>n.textContent));
  }
  function paintArt(view) {
    if(renderArt){renderArt(byId('now-art'),view,record?.snap.world);return;}
    // Upon import, draw the current owned revision rather than the room that started loading it.
    if(!artModule)artModule=roomModule().then(module=>{
      renderArt=module.default;
      if(sheet.open&&owner())draw();
    }).catch(()=>{artModule=null;});
  }
  function draw() {
    clearTimeout(timer);
    const at=now(), view=model(at);
    strip.hidden=!owner();
    if(!owner()){
      metrics(null);byId('now-art').replaceChildren();byId('now-objects').replaceChildren();byId('now-objects').hidden=true;
      strip.dataset.mode='unknown';card.dataset.mode='unknown';card.dataset.scene='unknown';card.dataset.pose='none';
      text('now-place','地点未确认');text('now-action','等她的状态更新');text('now-time','等待同步');
      text('live-summary','等待状态');text('live-freshness','连接中');text('live-details-freshness','');
      byId('v3-sit').hidden=true;
      return;
    }
    strip.dataset.mode=view.mode;card.dataset.mode=view.mode;card.dataset.scene=view.scene;card.dataset.pose=view.pose;
    text('live-summary',view.mode==='unknown' || view.mode==='offline' ? view.action : (view.scene==='away'?view.action:`${view.place} · ${view.action}`));
    const hint=view.mode==='stale'?'上次同步':view.mode==='offline'?'离线':(!record?(disabled?'未开启':'等待同步'):'已同步');
    text('live-freshness',hint);
    text('now-place',view.place);text('now-action',view.action);
    const stamp=record?.stamp?clock.format(new Date(record.stamp*1000)):'';
    text('now-time',stamp?`${hint} · ${stamp}`:hint);
    text('live-details-freshness',view.mode==='stale'?'上次记录':'');
    byId('v3-sit').hidden=!(view.mode==='room' || view.mode==='activity') || view.scene!=='living';
    if(sheet.open)paintArt(view);
    if(record){
      const deadlines=[];
      if(!disconnected && !uncertain && record.verified+STALE_MS>at)deadlines.push(record.verified+STALE_MS-at);
      if(view.end)deadlines.push((view.end-latestServerTime(at))*1000);
      if(deadlines.length && !document.hidden)timer=window.setTimeout(draw,Math.max(25,Math.min(...deadlines)+12));
    }
  }
  function receive(snap, at, token, fromStream) {
    if(!owner()||acceptedToken!==token||!navigator.onLine||!snap||typeof snap!=='object'||
      number(snap.t)===null||snap.t<946684800||snap.t>4102444800||!Number.isInteger(snap.rev))return false;
    if(record && snap.t+0.001<record.server && !fromStream)return false;
    // WS is ordered and authoritative; a corroborating REST response must never replace it.
    const refresh=!record || record.snap.rev!==snap.rev;
    // Keep the recognized activity clock monotonic for an unchanged revision,
    // even if multiple frames share the same whole-second timestamp.
    const server=refresh?snap.t:Math.max(latestServerTime(at),snap.t);
    record={snap:refresh?snap:record.snap,server,stamp:snap.t,at,verified:fromStream?Math.max(at,proof):at};
    disconnected=false;uncertain=false;disabled=false;
    if(refresh)metrics(record.snap);
    draw();
    return true;
  }
  document.addEventListener('fish-identity',()=>{syncOwner();draw();if(owner())pull();});
  document.addEventListener('fish-unpair',clearSensitive);
  document.addEventListener('fish-ws-auth',e=>{
    if(!syncOwner())return;
    if(stream!==e.detail){stream=e.detail;subscribed=false;disabled=false;pending=null;proof=0;}
  });
  document.addEventListener('fish-ws-live',e=>{
    if(!syncOwner()||stream!==e.detail?.connection||!navigator.onLine)return;
    const update={snap:e.detail.snapshot,at:now(),token:acceptedToken,stream};
    if(!update.snap||!Number.isInteger(update.snap.rev)||number(update.snap.t)===null||update.snap.t<946684800||update.snap.t>4102444800)return;
    subscribed=true;
    if(request)request.controller.abort();
    if(document.hidden){pending=update;return;}
    receive(update.snap,update.at,update.token,true);
  });
  document.addEventListener('fish-ws-pong',e=>{
    if(!owner()||!subscribed||stream!==e.detail||!navigator.onLine)return;
    proof=now();
    if(record&&!disconnected&&!uncertain){record.verified=proof;if(!document.hidden)draw();}
  });
  document.addEventListener('fish-ws-down',e=>{
    if(stream!==e.detail)return;
    stream=null;subscribed=false;pending=null;proof=0;uncertain=true;draw();pull();
  });
  window.addEventListener('offline',()=>{
    disconnected=true;uncertain=true;pending=null;
    if(request)request.controller.abort();draw();
  });
  window.addEventListener('online',()=>{if(syncOwner())pull();});
  window.addEventListener('storage',e=>{if(e.key==='mobile_token'||e.key===null){syncOwner();draw();}});
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden){clearTimeout(timer);return;}
    if(!syncOwner())return;
    if(pending && pending.stream===stream){const update=pending;pending=null;receive(update.snap,update.at,update.token,true);}
    else draw();
    if(!subscribed)pull();
  });
  async function pull() {
    if(!owner()||document.hidden||request||subscribed||!navigator.onLine||disabled)return;
    const owned={gen:generation,token:acceptedToken,controller:new AbortController()};
    request=owned;
    const valid=()=>request===owned && generation===owned.gen && owner() && acceptedToken===owned.token && !subscribed && navigator.onLine;
    try{
      const r=await fetch('/api/live',{headers:{Authorization:`Bearer ${owned.token}`},cache:'no-store',signal:owned.controller.signal});
      if(!valid())return;
      if(r.status===401){document.dispatchEvent(new Event('fish-live-auth-lost'));return;}
      if(r.status===403){disabled=true;record=null;metrics(null);draw();return;}
      if(r.status===404){disabled=true;record=null;metrics(null);draw();return;}
      if(!r.ok)return;
      const candidate=await r.json();
      if(valid()&&!document.hidden)receive(candidate,now(),owned.token,false);
    }catch{}finally{if(request===owned)request=null;}
  }

  strip.addEventListener('click',()=>{
    if(!owner()||sheet.open)return;
    sheet.querySelector('[data-draft-feedback]')?.replaceChildren();
    sheet.showModal();strip.setAttribute('aria-expanded','true');draw();
  });
  sheet.addEventListener('close',()=>strip.setAttribute('aria-expanded','false'));
  byId('live-chat').addEventListener('click',()=>{
    if(!owner())return;
    sheet.close();document.dispatchEvent(new Event('fish-chat-focus'));
  });
  syncOwner();draw();pull();
  setInterval(()=>{if(!subscribed)pull();},FALLBACK_MS);
})();

'use strict';
/* Paired diary, pins and message operations. */
(() => {
  const $=id=>document.getElementById(id), paper=$('v3-diary'), actions=$('v3-action');
  if(!paper||!actions)return;
  const tag=n=>document.createElement(n);
  let dayItems=[],dayFetched=0,readGen=0,selection=0,selected='',dayOwner=null;
  let dayState='idle',dayRequest=null,pager=null,pinPanel=null,audio=null,sound='';
  const paired=()=>!!livePageToken();
  const auth=()=>({Authorization:'Bearer '+livePageToken()});
  const idKey=()=>livePageToken()&&/^[a-f0-9]{32}$/.test(state.deviceId)?'astrbot-study:v3:notes:'+state.deviceId:null;
  const keyDay=t=>{
    if(!Number.isFinite(t)||t<=0||t>4102444800)return '';
    const d=new Date(t*1000), pad=n=>String(n).padStart(2,'0');
    return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
  };
  const clock=t=>new Date(t*1000).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});
  $('v3-sit').onclick=()=>runDraftAction('sit','',$('live-sheet'));
  const rows=()=>Array.from($('messages').querySelectorAll('article[data-id]'));
  const today=()=>keyDay(Date.now()/1000);
  const diaryActive=()=>paper.open&&sameOwner(dayOwner);
  const note=words=>{const n=$('v3-diary-feedback');n.textContent=words;n.hidden=!words;};
  const order=(a,b)=>a.at-b.at||(a.id||0)-(b.id||0);
  function diaryData() {
    const days=new Set([today()]), seen=new Set(), memories=[], life=[];
    for(const item of dayItems){days.add(item.day);if(item.day===selected)life.push(item);}
    for(const row of rows()){
      const id=Number(row.dataset.id), at=Number(row.dataset.ts), day=keyDay(at);
      if(!day||!Number.isSafeInteger(id)||id<=0||seen.has(id))continue;
      seen.add(id);days.add(day);
      if(day!==selected)continue;
      const words=row.querySelector('.bubble')?.textContent.trim();
      if(words)memories.push({id,at,words:[...words].slice(0,120).join(''),who:row.classList.contains('user')?'我':'移动助手'});
    }
    return {dates:[...days].sort(),memories:memories.sort(order).slice(-8),life:life.sort(order)};
  }
  function renderDiary() {
    if(!diaryActive())return;
    const {dates,memories,life}=diaryData(), date=$('v3-selected-date');
    date.dateTime=selected;date.textContent=selected+(selected===today()?' · 今天':'');
    $('v3-prev').disabled=Boolean(pager)||(!dates.some(d=>d<selected)&&!earlierHistoryAvailable());
    $('v3-next').disabled=!dates.some(d=>d>selected);
    const dayStatus=$('v3-day-status');
    dayStatus.textContent={
      busy:'正在读取活动记录…', offline:'离线，只显示已加载的活动记录。',
      error:'活动记录暂时无法更新。', ok:life.length?'':'这一天没有活动记录。',
    }[dayState]||'';
    $('v3-day-retry').hidden=dayState!=='error';
    const list=(id,items,label)=>{
      $(id).replaceChildren(...items.map(item=>{
        const li=tag('li'),meta=tag('small'),words=tag('p');
        meta.textContent=clock(item.at)+(label(item)||'');words.textContent=item.words;
        li.append(meta,words);return li;
      }));
    };
    list('v3-day',life,item=>(item.room?' · '+item.room:'')+(item.kind==='completed'?' · 完成':''));
    $('v3-memory-empty').textContent=memories.length?'':'这一天没有已加载的聊天文字。';
    list('v3-memory',memories,item=>' · '+item.who);
  }
  function cleanDay(items) {
    if(!Array.isArray(items))return [];
    const result=[],unique=new Set();
    for(const row of items.slice(-24)){
      const day=keyDay(row?.at), words=typeof row?.text==='string'?row.text.trim():'';
      const room=typeof row?.room==='string'?row.room.slice(0,20):'';
      if(!day||!words)continue;
      const key=JSON.stringify([row.at,room,words]);
      if(unique.has(key))continue;
      unique.add(key);result.push({at:row.at,day,room,words:words.slice(0,160),kind:row.kind});
    }
    return result;
  }
  async function loadDay() {
    if(!diaryActive()||dayRequest)return;
    if(!navigator.onLine){dayState='offline';renderDiary();return;}
    const req={owner:dayOwner,epoch:readGen,controller:new AbortController()};
    dayRequest=req;dayState='busy';renderDiary();
    const current=()=>dayRequest===req && req.epoch===readGen && sameOwner(req.owner) && paper.open;
    try{
      const response=await fetch('/api/day',{headers:{Authorization:'Bearer '+req.owner.token},cache:'no-store',signal:req.controller.signal});
      if(!current())return;
      if(response.status===401){document.dispatchEvent(new Event('fish-live-auth-lost'));return;}
      if(!response.ok)throw Error();
      const body=await response.json();
      if(!current())return;
      dayItems=cleanDay(body.items);dayFetched=Date.now();dayState='ok';
    }catch{if(current())dayState=navigator.onLine?'error':'offline';}
    finally {if(current()){dayRequest=null;renderDiary();}}
  }
  function chooseDate(next) {
    if(!next)return;
    selected=next;selection++;note('');renderDiary();
  }
  $('v3-prev').onclick=async()=>{
    if(!diaryActive()||pager)return;
    const previous=diaryData().dates.filter(d=>d<selected).at(-1);
    if(previous){chooseDate(previous);return;}
    if(!earlierHistoryAvailable())return;
    if(!navigator.onLine){note('离线，暂时不能加载更早的聊天。');return;}
    const req={identity:dayOwner,epoch:readGen,selection,day:selected};
    pager=req;note('正在加载一页更早的聊天…');renderDiary();
    const ok=await loadEarlier({reportError:false});
    if(pager!==req||readGen!==req.epoch||!sameOwner(req.identity)||!paper.open)return;
    pager=null;
    if(selection===req.selection&&selected===req.day){
      const older=diaryData().dates.filter(d=>d<selected).at(-1);
      if(older)chooseDate(older);
      else note(!ok?'暂时没能加载，请稍后再试。':earlierHistoryAvailable()?'这一页没有更早日期。可再加载一页。':'没有更早的已保存日期。');
    }
    renderDiary();renderPins();
  };
  $('v3-next').onclick=()=>{if(diaryActive())chooseDate(diaryData().dates.find(d=>d>selected));};
  $('v3-day-retry').onclick=()=>{loadDay();};
  function stopDiaryRequests() {
    readGen++;selection++;pager=null;pinPanel?.close();pinPanel=null;
    if(dayRequest)dayRequest.controller.abort();
    dayRequest=null;
  }
  function clearDiary() {
    stopDiaryRequests();
    dayOwner=null;dayItems=[];dayFetched=0;dayState='idle';selected='';
    for(const id of ['v3-day','v3-memory','v3-notes','v3-day-status','v3-memory-empty'])$(id).replaceChildren();
    const date=$('v3-selected-date');date.textContent='';date.removeAttribute('datetime');note('');
    paper.close();
  }
  function openDiary(){
    cancelRowPress();
    const owner=idKey(), token=livePageToken();
    if(!owner||!token||paper.open||actions.open)return;
    if(dayOwner&&!sameOwner(dayOwner))clearDiary();
    dayOwner={owner,token};selected=today();selection++;note('');
    $('live-sheet').close();paper.showModal();
    dayState=navigator.onLine&&dayFetched?'ok':navigator.onLine?'idle':'offline';
    renderDiary();renderPins();
    if(keyDay(dayFetched/1000)!==selected||Date.now()-dayFetched>15000)loadDay();
  }
  $('v3-book').onclick=openDiary;$('v3-done').onclick=()=>paper.close();
  paper.addEventListener('close',()=>{
    if(paper.open)return;
    stopDiaryRequests();if(sameOwner(dayOwner))$('live-strip').focus({preventScroll:true});
  });
  const diaryChanges=new MutationObserver(()=>{if(diaryActive())renderDiary();});
  diaryChanges.observe($('messages'),{childList:true});
  window.addEventListener('storage',e=>{if((e.key==='mobile_token'||e.key===null)&&dayOwner&&!sameOwner(dayOwner))clearDiary();});
  window.addEventListener('online',()=>{if(diaryActive())loadDay();});
  window.addEventListener('offline',()=>{if(diaryActive()){pinPanel?.offline();if(dayRequest){dayRequest.controller.abort();dayRequest=null;}dayState='offline';renderDiary();}});
  let edgeY=0;
  $('timeline').addEventListener('touchstart',e=>{edgeY=$('timeline').scrollTop<=1 && e.touches.length===1?e.touches[0].clientY:0;},{passive:true});
  $('timeline').addEventListener('touchend',e=>{if(edgeY && $('timeline').scrollTop<=1 && e.changedTouches[0].clientY-edgeY>82)openDiary();edgeY=0;},{passive:true});
  const messageHost=$('messages'), feedback=$('v3-action-status');
  let menu=null, rowPress=null;
  function cancelRowPress(){if(rowPress){clearTimeout(rowPress.timer);rowPress=null;}}
  function actionStatus(words=''){feedback.textContent=words;feedback.hidden=!words;}
  const validRow=row=>row?.isConnected && row.closest('#messages')===messageHost &&
    row.matches('article[data-id]:not(.pending):not(.streaming)') && /^[1-9]\d*$/.test(row.dataset.id||'') &&
    Number.isSafeInteger(Number(row.dataset.id));
  const interactive=node=>node instanceof Element && node.closest('a,button,img,audio,video,textarea,input,select,summary,[contenteditable]');
  const selectedText=()=>{const sel=window.getSelection();return Boolean(sel && !sel.isCollapsed && sel.toString());};
  const sameOwner=ctx=>Boolean(ctx?.owner && ctx.owner===idKey() && ctx.token===livePageToken());
  const stillChosen=ctx=>menu===ctx && actions.open && sameOwner(ctx) && validRow(ctx.row);
  const messageText=ctx=>ctx.row.querySelector('.bubble')?.textContent.trim()||'';

  function action(row) {
    cancelRowPress();
    if(!paired()||!validRow(row)||actions.open||paper.open||document.querySelector('dialog[open]'))return false;
    const trigger=row.querySelector('button.message-ops');
    const owner=idKey();
    if(!trigger||!owner)return false;
    menu={row,trigger,owner,token:livePageToken()};
    trigger.setAttribute('aria-expanded','true');
    actionStatus();
    actions.showModal();
    return true;
  }
  function endAction(focus='trigger') {
    cancelRowPress();
    const done=menu;menu=null;
    if(done)done.trigger.setAttribute('aria-expanded','false');
    actionStatus();
    if(actions.open)actions.close();
    if(!sameOwner(done))return;
    if(focus==='draft')$('draft').focus({preventScroll:true});
    else if(focus==='trigger' && done.trigger.isConnected)done.trigger.focus({preventScroll:true});
  }
  actions.addEventListener('cancel',e=>{e.preventDefault();endAction();});
  actions.addEventListener('close',()=>{if(menu&&!actions.open)endAction();});
  messageHost.addEventListener('click',e=>{
    const trigger=e.target.closest('button.message-ops');
    if(trigger)action(trigger.closest('article[data-id]'));
  });
  messageHost.addEventListener('contextmenu',e=>{
    const row=e.target.closest('article[data-id]');
    if(!interactive(e.target)&&!selectedText()&&action(row))e.preventDefault();
  });
  messageHost.addEventListener('pointerdown',e=>{
    if(!e.isPrimary || e.button!==0)return;
    cancelRowPress();
    const row=e.target.closest('article[data-id]'), owner=idKey();
    if(interactive(e.target)||selectedText()||!validRow(row)||!owner||!paired()||paper.open||actions.open)return;
    const press={row,owner,token:livePageToken(),id:e.pointerId,x:e.clientX,y:e.clientY};
    rowPress=press;
    press.timer=setTimeout(()=>{
      if(rowPress!==press)return;
      cancelRowPress();
      if(sameOwner(press)&&!selectedText()&&validRow(row))action(row);
    },600);
  },{passive:true});
  for(const name of ['pointerup','pointercancel','pointermove','lostpointercapture']){
    document.addEventListener(name,e=>{
      if(rowPress?.id!==e.pointerId)return;
      if(name!=='pointermove'||Math.hypot(e.clientX-rowPress.x,e.clientY-rowPress.y)>8)cancelRowPress();
    },{capture:true,passive:true});
  }
  $('timeline').addEventListener('scroll',cancelRowPress,{passive:true});

  const pins=()=>{try{const key=idKey(),v=key?JSON.parse(localStorage.getItem(key)||'[]'):[];return Array.isArray(v)?v.slice(-24).filter(p=>p&&/^\d+$/.test(p.id)):[];}catch{return [];}};
  const save=v=>{const key=idKey();if(key)localStorage.setItem(key,JSON.stringify(v.slice(-24)));};
  $('v3-pin').onclick=()=>{
    const active=menu;if(!stillChosen(active))return;
    const id=active.row.dataset.id;
    try{save([...pins().filter(p=>p.id!==id),{id,x:0,y:0}]);}
    catch{actionStatus('便签暂时没有保存，请重试。');return;}
    endAction('none');openDiary();
  };
  $('v3-copy').onclick=async()=>{
    const active=menu;if(!stillChosen(active))return;
    const words=messageText(active);
    if(!words){actionStatus('这条消息没有可复制的文字。');return;}
    try{
      if(typeof navigator.clipboard?.writeText!=='function')throw Error('clipboard unavailable');
      await navigator.clipboard.writeText(words);
    }catch{
      if(stillChosen(active))actionStatus('复制失败。可以选择这条消息的文字后手动复制。');
      return;
    }
    if(stillChosen(active))endAction();
  };
  function safePrefix(words,budget) {
    let kept='';
    for(const ch of words){
      if(kept.length+ch.length>budget)break;
      if(ch.length===1 && /[\uD800-\uDFFF]/.test(ch))continue;
      kept+=ch;
    }
    return kept.trimEnd();
  }
  $('v3-quote').onclick=()=>{
    const active=menu;if(!stillChosen(active))return;
    const draft=$('draft'), original=draft.value, words=messageText(active);
    if(!words){actionStatus('这条消息没有可引用的文字。');return;}
    const space=Math.min(180,draft.maxLength-original.length-'「」\n'.length);
    const excerpt=space>0?safePrefix(words,space):'';
    if(!excerpt){actionStatus('草稿空间不足，请先删掉一些文字再引用。');return;}
    draft.value='「'+excerpt+'」\n'+original;
    draft.dispatchEvent(new Event('input',{bubbles:true}));
    endAction('draft');
  };
  $('v3-cancel').onclick=()=>endAction();
  async function renderPins() {
    const gen=readGen, owner=dayOwner, host=$('v3-notes');
    const active=()=>gen===readGen && owner===dayOwner && diaryActive();
    try{
      const module=await roomModule();
      if(!active())return;
      if(!pinPanel)pinPanel=module.pinBoard(host,{active,token:owner.token,pins,save,rows,
        unauthorized:()=>document.dispatchEvent(new Event('fish-live-auth-lost'))});
      pinPanel.render();
    }catch{if(active())host.textContent='便签暂时无法显示。';}
  }
  const avatar=$('v3-avatar');let press=0,start=null,suppress=false,lastClick=0;
  function pose(cls){avatar.className='v3-avatar '+cls;setTimeout(()=>avatar.classList.remove(cls),400);}
  async function touch(){if(!paired()||document.hidden)return;pose('lift');try{await fetch('/api/touch',{method:'POST',headers:auth(),cache:'no-store'});}catch{}}
  avatar.onpointerdown=e=>{clearTimeout(press);suppress=false;start=[e.clientX,e.clientY];press=setTimeout(()=>{suppress=true;touch();},600);};
  avatar.onpointermove=e=>{if(start&&Math.hypot(e.clientX-start[0],e.clientY-start[1])>10){clearTimeout(press);suppress=true;pose(e.clientX<start[0]?'left':'right');}};
  avatar.onpointerup=avatar.onpointercancel=avatar.onlostpointercapture=()=>{clearTimeout(press);start=null;};
  avatar.onclick=e=>{if(suppress)return;if(e.detail===0){touch();return;}const t=Date.now();if(t-lastClick<350)pose('blink');lastClick=t;};
  function stopSound(){const old=audio;audio=null;if(old)old.close().catch(()=>{});}
  function startSound(kind){stopSound();if(!kind || document.hidden || !navigator.onLine)return;try{audio=new (window.AudioContext||window.webkitAudioContext)();const ctx=audio;
    const n=ctx.sampleRate*8,buf=ctx.createBuffer(1,n,ctx.sampleRate),a=buf.getChannelData(0);let prior=0;
    for(let i=0;i<n;i++){const v=Math.random()*2-1;prior=(prior+.025*v)/1.025;a[i]=kind==='rain'?v*.5+prior*.6:prior*(kind==='fan'?3:5)*(kind==='city'?.7+.3*Math.sin(2*Math.PI*i/n):1);}
    const loop=ctx.createBufferSource(),filter=ctx.createBiquadFilter(),gain=ctx.createGain();loop.buffer=buf;loop.loop=true;filter.type='lowpass';filter.frequency.value={rain:2600,fan:650,city:380}[kind]||700;gain.gain.value=.15;loop.connect(filter).connect(gain).connect(ctx.destination);loop.start();ctx.resume().catch(()=>{});}catch{stopSound();}}
  $('v3-audio').onchange=e=>{sound=e.target.value;startSound(sound);};
  function stop(){stopSound();sound='';$('v3-audio').value='';clearTimeout(press);cancelRowPress();}
  document.addEventListener('visibilitychange',()=>{document.documentElement.classList.toggle('fish-hidden',document.hidden);if(document.hidden)stop();});
  window.addEventListener('offline', stop);
  document.addEventListener('fish-unpair',()=>{
    if(typeof ownsProfile!=='function'){const k=idKey();if(k)localStorage.removeItem(k);}
    stop();endAction('none');clearDiary();
  });
})();
