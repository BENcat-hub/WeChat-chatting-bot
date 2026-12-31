'use strict';


const byId = (id) => document.getElementById(id);
const roomModule=()=>import('/room.js?v=29');
const searchOpen=byId('chat-search-open'), searchSheet=byId('chat-search');
const timeline = byId('timeline');
const messages = byId('messages');
const draft = byId('draft');
const settings = byId('settings');
const avatarKey = 'mobile_user_avatar';
let userAvatar = localValue(avatarKey) || '';

const state = {
  token: localValue('mobile_token') || '',
  deviceId: localValue('mobile_device_id') || '',
  ws: null, authenticated: false, synced: false, historyReady: false,
  cursor: 0, oldest: 0, moreHistory: false, earlierRequest: null,
  superseded: false, reconnect: 0, reconnectTimer: 0, retryTimer: 0, sending: null, sendingTimer: 0,
  rows: new Map(), streams: new Map(), pending: new Map(), typing: new Set(), attachments: [],
  view: 'chat', readingPosition: null, panelPosition: null, backgroundPosition: null, panelCommand: null,
  unseen: 0,
};

let identityEpoch=0;
let readingIntent=0, adjustedY=null, scrollTimer=0;
const readingAnchor='mobile_scroll_anchor', readingMeta=readingAnchor+'_v2';
let liveConnection=0;
const liveSockets=new WeakMap();
let composerSave=null, mic=null, micPermission=null;
let draftRevision=0, draftComposing=false, draftLife=0, draftLease=0;
let attachmentRevision=0, fileCheck=null;
const attachmentVersion=new WeakMap();
const legacyQueueOwner=Boolean(state.token) && localValue('mobile_queue_v3')!=='1';
try{localStorage.setItem('mobile_queue_v3','1');}catch{}
let queueOwner=state.token?(localValue('mobile_queue_owner')||''):'';

const draftKey='mobile_draft', branchKey='mobile_draft_branch_v1';
const profileKeys=['mobile_token','mobile_device_id','mobile_queue_owner'];
const hasDraftLock=()=>typeof navigator.locks?.request==='function';
const withDraftLock=run=>navigator.locks.request('astrbot-study-mobile-draft',run);
const profile=()=>[state.token,state.deviceId,queueOwner];
function localValue(key){try{return localStorage.getItem(key);}catch{return undefined;}}
const storedProfile=()=>profileKeys.map(key=>{const v=localValue(key);return v===null?'':v;});
const sameProfile=(a,b)=>a.every((value,i)=>value===b[i]);
function profileProof(){
  const seen=storedProfile(), expected=profile();
  return seen.some((v,i)=>v!==undefined&&v!==expected[i])?-1:seen.includes(undefined)?0:1;
}
const ownsProfile=()=>Boolean(state.token&&queueOwner&&profileProof()>0);
const draftStamp=()=>[identityEpoch,draftLease,draftRevision];
let baseDraft=null, branchSaved=true;
function holdBranch(text){
  try{
    if(text===null)sessionStorage.removeItem(branchKey);
    else sessionStorage.setItem(branchKey,JSON.stringify([queueOwner,state.deviceId,text]));
    branchSaved=true;
  }catch{branchSaved=false;}
}
function replaceDraft(text){
  draft.value=text;draftRevision++;autoGrow();syncComposer();
}
const vault=()=>roomModule().then(m=>m.draftVault);
function draftEvent(name,...args){
  const epoch=identityEpoch;
  return vault().then(v=>v[name](...args)).catch(()=>{
    if(epoch!==identityEpoch||!state.token)return;
    byId('draft-branch').hidden=false;
    byId('draft-branch-status').textContent='本窗口保留输入，共享草稿暂不可用。';
  });
}

const panels = new MobilePanels({request: api, sendCommand: sendPanelCommand, onUnauthorized: authLost});

const db = new Promise((resolve, reject) => {
  const request = indexedDB.open('astrbot-study-mobile', 1);
  request.onupgradeneeded = () => request.result.createObjectStore('outbox', {keyPath: 'id'});
  request.onsuccess = () => resolve(request.result);
  request.onerror = () => reject(request.error);
});

async function outbox(mode, operation) {
  const database = await db;
  return new Promise((resolve, reject) => {
    const transaction = database.transaction('outbox', mode);
    const request = operation(transaction.objectStore('outbox'));
    transaction.oncomplete = () => resolve(request?.result);
    transaction.onabort = () => reject(transaction.error);
  });
}

const queueConfirmed=new Set();
let queueBus=null, queueProbe=null, queueController=null, queueRevision=0;
function closeQueueBus(){queueBus?.close();queueBus=null;}
function announceQueue(){try{queueBus?.postMessage(null);}catch{}}
function wakeQueue(announce=false){
  if(!ownsProfile())return;
  if(announce)announceQueue();
  queueRevision++;
  if(queueController){queueController.wake();return;}
  if(queueProbe){queueProbe.again=true;return;}
  const probe=queueProbe={epoch:identityEpoch,again:false};
  const owned=()=>probe===queueProbe&&probe.epoch===identityEpoch&&ownsProfile();
  outbox('readonly',s=>s.count()).then(async count=>{
    if(!count||!owned())return;
    const module=await roomModule();
    if(owned()){queueController=module.sharedOutbox();queueController.wake();}
  }).catch(()=>{if(owned())banner('本机待发暂时无法读取。','error');}).finally(()=>{
    if(queueProbe!==probe)return;
    queueProbe=null;if(probe.again&&!queueController)wakeQueue();
  });
}
function bindQueue(){
  if(!ownsProfile())return;
  if(!queueBus)try{
    queueBus=new BroadcastChannel('astrbot-study-outbox-change');
    queueBus.onmessage=e=>{if(e.data===null)wakeQueue();};
  }catch{}
  wakeQueue();
}
window.addEventListener('focus',()=>wakeQueue());

/* ---------------------------------------------------------------- 提示 */

let toastTimer = 0;

function banner(text = '', tone = 'info', sticky = false) {
  const node = byId('banner');
  clearTimeout(toastTimer);
  if (!text) {
    node.hidden = true;
    node.classList.remove('show');
    return;
  }
  node.textContent = text;
  node.dataset.tone = tone;
  node.hidden = false;
  node.classList.remove('show');
  void node.offsetWidth;
  node.classList.add('show');
  if (!sticky) toastTimer = setTimeout(() => { node.hidden = true; }, tone === 'error' ? 6500 : 3800);
}

function presence(status) {
  const node=byId('presence');
  node.dataset.status=status;
  node.textContent=status==='online'&&state.typing.size?'正在输入…':{
    online:'在线', connecting:'正在连接', syncing:'正在同步', checking:'校验连接',
    retrying:'正在重连', offline:'离线', elsewhere:'另一个窗口在线',
  }[status];
  connectionStrip();
}

function connectionStrip() {
  const box=byId('conn'), retry=byId('conn-retry'), status=byId('presence').dataset.status;
  box.hidden=navigator.onLine&&(!state.token||status==='online');
  retry.hidden=!navigator.onLine||!state.token||!['retrying','elsewhere'].includes(status);
  retry.textContent=state.superseded?'在此窗口接管':'立即重连';
  byId('conn-text').textContent=!navigator.onLine?(state.token?'离线 · 草稿与待发保留':'离线 · 联网后再配对'):
    status==='elsewhere'?'另一个窗口正在使用此连接。':status==='retrying'?'连接无回应 · 待发保留':'等待 Mac 确认连接';
}
byId('conn-retry').onclick=()=>{
  if(state.ws||!state.token||!navigator.onLine||document.hidden)return;
  state.superseded=false;
  clearTimeout(state.reconnectTimer);state.reconnectTimer=0;
  connect();
};

function paired(on) {
  byId('pair').hidden = on;
  byId('app-nav').hidden = !on;
  byId('revoke').disabled = !on;
  if (on) showView(state.view);
  else {
    timeline.hidden = true;
    byId('footer').hidden = true;
    byId('latest').hidden = true;
    byId('draw').hidden=true;searchOpen?.toggleAttribute('hidden',true);
    panels.show('');
  }
  connectionStrip();
  syncComposer();
  syncFooterHeight();
}

function showView(view) {
  if (view !== 'chat' && !Object.hasOwn(PANEL_TITLES, view)) return;
  const previous = state.view;
  const chat = view === 'chat';
  if(previous!==view)draftViewChanged();
  if (previous === 'chat' && !chat) {
    ++readingIntent;
    if (chatShown()) state.panelPosition=readPosition();
    cancelMic();
  }
  state.view = view;
  timeline.hidden = !chat;
  byId('footer').hidden = !chat;
  byId('draw').hidden=!chat;searchOpen?.toggleAttribute('hidden',!chat);
  panels.show(chat ? '' : view);
  for (const button of byId('app-nav').querySelectorAll('button')) {
    const owner = view === 'wardrobe' ? 'world' : view === 'photos' ? 'desire' : view;
    if (button.dataset.view === owner) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  }
  if (chat && previous !== 'chat') {
    ++readingIntent;
    moveToPosition(state.panelPosition, !state.unseen);
    state.panelPosition=null;
  }
  rememberPosition();
  updateLatest();
  syncFooterHeight();
  document.dispatchEvent(new Event('fish-reading-view'));
}

async function api(path, options = {}) {
  const headers = new Headers(options.headers);
  if(path!=='/api/pair'){
    if(!ownsProfile())throw Error('当前窗口无法确认配对。');
    headers.set('Authorization', `Bearer ${state.token}`);
  }
  const response = await fetch(path, {...options, headers, cache: 'no-store'});
  if (response.ok) return response.status === 204 ? null : response.json();
  const body = await response.json().catch(() => ({}));
  throw Object.assign(new Error(body.message || `请求失败（${response.status}）`), {status: response.status});
}

const latest=byId('latest');
const chatShown=()=>Boolean(state.token && state.view==='chat' && !timeline.hidden && timeline.clientHeight);
const chatActive=()=>chatShown() && !document.hidden;
const readingChat=()=>chatActive()&&!searchSheet?.open;
const endGap=()=>Math.max(0,timeline.scrollHeight-timeline.scrollTop-timeline.clientHeight);
const atBottom=()=>endGap()<=2;
const nearBottom=()=>endGap()<90;

function readPosition() {
  const edge=timeline.getBoundingClientRect().top+timeline.clientTop;
  const rows=messages.querySelectorAll('article[data-id]');
  let lo=0, hi=rows.length;
  while(lo<hi){
    const i=(lo+hi)>>>1;
    if(rows[i].getBoundingClientRect().bottom>edge)hi=i;else lo=i+1;
  }
  const row=rows[lo], top=row?.getBoundingClientRect().top;
  const visible=row && top<edge+timeline.clientHeight;
  return {id:visible?Number(row.dataset.id):0, offset:visible?top-edge:0, y:timeline.scrollTop, tail:atBottom()};
}
function rememberPosition() {if(chatShown())state.readingPosition=readPosition();}
function setTimelineY(y) {
  const before=timeline.scrollTop;
  timeline.scrollTop=y;
  if(Math.abs(timeline.scrollTop-before)>.5)adjustedY=timeline.scrollTop;
}
function moveToPosition(position, followTail=false) {
  if(!chatShown()||!position)return;
  if(followTail && position.tail){setTimelineY(timeline.scrollHeight);return;}
  const row=state.rows.get(position.id);
  if(row?.isConnected){
    const edge=timeline.getBoundingClientRect().top+timeline.clientTop;
    setTimelineY(timeline.scrollTop+row.getBoundingClientRect().top-edge-position.offset);
  }else setTimelineY(position.y);
}
function updateLatest() {
  const inspecting=readingChat();
  if(inspecting && atBottom())state.unseen=0;
  const label=state.unseen?`${state.unseen} 条新消息`:'回到最新';
  if(byId('latest-text').textContent!==label)byId('latest-text').textContent=label;
  latest.setAttribute('aria-label',state.unseen?`回到最新，${label}`:label);
  latest.hidden=!inspecting||atBottom();
}
function bottom() {
  if(!chatShown())return;
  setTimelineY(timeline.scrollHeight);rememberPosition();updateLatest();
}
const streamKey = (frame) => `${frame.turn_id}:${frame.seq || 1}`;

/* ---------------------------------------------------------------- 时间 */

const clock = new Intl.DateTimeFormat('zh-CN', {hour: '2-digit', minute: '2-digit', hour12: false});
const GAP = 15 * 60;

function dayKey(date) { return `${date.getFullYear()}/${date.getMonth() + 1}/${date.getDate()}`; }

function dayLabel(date) {
  const now = new Date();
  const yesterday = new Date(now);
  yesterday.setDate(now.getDate() - 1);
  if (dayKey(date) === dayKey(now)) return '今天';
  if (dayKey(date) === dayKey(yesterday)) return '昨天';
  if (date.getFullYear() === now.getFullYear()) return `${date.getMonth() + 1} 月 ${date.getDate()} 日`;
  return `${date.getFullYear()} 年 ${date.getMonth() + 1} 月 ${date.getDate()} 日`;
}

function dividerText(ts) {
  const date = new Date(ts * 1000);
  return `${dayLabel(date)} ${clock.format(date)}`;
}

/* ---------------------------------------------------------------- Markdown */

function inlineMarkdown(container, text) {
  const tokens = /(`[^`\n]+`|\*\*[^*\n]+\*\*|\[[^\]\n]+\]\((?:https?:\/\/)[^\s)]+\))/g;
  for (const token of text.split(tokens)) {
    let node;
    if (token.startsWith('`') && token.endsWith('`') && token.length > 2) {
      node = document.createElement('code');
      node.textContent = token.slice(1, -1);
    } else if (token.startsWith('**') && token.endsWith('**') && token.length > 4) {
      node = document.createElement('strong');
      node.textContent = token.slice(2, -2);
    } else {
      const link = /^\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)$/.exec(token);
      if (link) {
        node = document.createElement('a');
        node.textContent = link[1];
        node.href = link[2];
        node.target = '_blank';
        node.rel = 'noopener noreferrer';
      }
    }
    container.append(node || document.createTextNode(token));
  }
}

function markdown(text) {
  const fragment = document.createDocumentFragment();
  let code = null;
  let list = null;
  for (const line of text.split('\n')) {
    if (line.startsWith('```')) {
      if (!code) {
        const pre = document.createElement('pre');
        code = document.createElement('code');
        pre.append(code);
        fragment.append(pre);
      } else code = null;
      list = null;
    } else if (code) {
      code.append(document.createTextNode(line + '\n'));
    } else {
      const item = /^\s*(?:([-*])|\d+\.)\s+(.*)$/.exec(line);
      if (item) {
        const type = item[1] ? 'UL' : 'OL';
        if (list?.tagName !== type) {
          list = document.createElement(type);
          fragment.append(list);
        }
        const li = document.createElement('li');
        inlineMarkdown(li, item[2]);
        list.append(li);
        continue;
      }
      list = null;
      if (!line.trim()) continue;
      const heading = /^(#{1,3})\s+(.*)$/.exec(line);
      const block = document.createElement(heading ? `h${heading[1].length + 1}` : 'p');
      inlineMarkdown(block, heading ? heading[2] : line);
      fragment.append(block);
    }
  }
  return fragment;
}

/* ---------------------------------------------------------------- 附件 */

function mediaOwner(node) {
  const epoch=identityEpoch,token=state.token;
  return ()=>{
    const ws=state.ws;
    return ()=>node.isConnected&&epoch===identityEpoch&&ws===state.ws&&
      token===state.token&&ownsProfile();
  };
}
const refreshPart=(frame,part,current)=>roomModule().then(m=>m.refreshMedia(frame,part.file_id,current));
let audioHelper,audioLookup,audioNetwork=0;
const audioTool=()=>audioHelper||=new Promise((resolve,reject)=>{
  const script=document.createElement('script');
  script.src='/extras.js?v=29';
  script.onload=script.onerror=()=>{
    script.remove();
    if(audioLookup)resolve();
    else{audioHelper=null;reject();}
  };
  document.head.append(script);
});
function audioFailure(node,id,fileId){
  const row=state.rows.get(id), template=byId('audio-template');
  const mounted=()=>row?.parentElement===messages&&row.contains(node)&&state.rows.get(id)===row&&ownsProfile();
  if(!mounted()||!template)return;
  const panel=template.content.firstElementChild.cloneNode(true), [label,button]=panel.children;
  const show=kind=>label.textContent=template.dataset[navigator.onLine?kind:'offline'];
  const failed=()=>{panel.hidden=button.hidden=false;show('failed');};
  node.after(panel);
  failed();
  node.onerror=failed;
  node.onplaying=()=>{panel.hidden=true;};
  button.onclick=async()=>{
    if(button.getAttribute('aria-busy')||!micView()||!mounted())return;
    if(!navigator.onLine){show('failed');return;}
    const life=draftLife, owns=mediaOwner(node)(), network=audioNetwork;
    const current=()=>network===audioNetwork&&owns()&&mounted()&&life===draftLife&&micView()&&navigator.onLine&&!panel.hidden;
    button.setAttribute('aria-busy','true');
    show('loading');
    try{
      await audioTool();
      if(current())await audioLookup(node,id,fileId,label,button,current);
    }catch{
      if(current())show('retry');
    }finally{
      button.removeAttribute('aria-busy');
      if(!current()&&mounted()&&!button.hidden&&!panel.hidden)show('paused');
    }
  };
}

function mediaSource(node, part, frame, thumbnail = false) {
  node.src = (thumbnail && part.thumbnail_url) || part.url;
  const owned=mediaOwner(node);
  node.addEventListener('error', async () => {
    if(part.type==='audio'){
      audioFailure(node,frame.id,part.file_id);
      return;
    }
    const current=owned();
    try {
      const updated=await refreshPart(frame,part,current);
      if(!current())return;
      node.src = (thumbnail && updated.thumbnail_url) || updated.url;
      node.addEventListener('error', () => { node.title = '附件已过期或被清理'; }, {once: true});
    } catch { if(current())node.title = '附件已过期或被清理'; }
  }, {once: true});
}

function drawParts(bubble, frame, streaming) {
  bubble.replaceChildren();
  const parts = frame.parts || [];
  const hasText = parts.some((part) => ['text', 'quote', 'file', 'local-file'].includes(part.type));
  const hasMedia = parts.some((part) => ['image', 'video'].includes(part.type));
  bubble.dataset.media = !hasText && hasMedia ? 'media' : 'text';
  for (const part of parts) {
    if (part.type === 'text' || part.type === 'quote') {
      const item = document.createElement(part.type === 'quote' ? 'blockquote' : 'div');
      if (frame.direction === 'user' || streaming || part.type === 'quote') {
        item.className = 'plain';
        item.textContent = part.text;
      } else item.append(markdown(part.text));
      if(part.type==='text'&&frame.id&&!streaming)item.toggleAttribute('data-search-text',true);
      bubble.append(item);
    } else if (part.type === 'image' && part.url) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'image-button';
      button.setAttribute('aria-label', '查看原图');
      const image = document.createElement('img');
      image.alt = '图片';
      image.loading = 'lazy';
      if (part.width && part.height) {
        image.width = part.width;
        image.height = part.height;
      }
      mediaSource(image, part, frame, true);
      button.append(image);
      button.onclick = () => {
        const old = byId('full-image');
        const full = old.cloneNode(false);
        old.replaceWith(full);
        mediaSource(full, part, frame);
        byId('lightbox').showModal();
      };
      bubble.append(button);
    } else if ((part.type === 'audio' || part.type === 'video') && part.url) {
      const media = document.createElement(part.type);
      media.controls = true;
      media.preload = 'none';
      media.playsInline = true;
      mediaSource(media, part, frame);
      bubble.append(media);
    } else if (part.type === 'file' && part.url) {
      const link = document.createElement('a');
      link.href = part.url;
      link.textContent = part.name || '下载附件';
      link.download = part.name || '附件';
      const owned=mediaOwner(link);
      link.onclick = async event=>{
        if(!frame.id)return;
        event.preventDefault();
        const current=owned();
        try{
          const updated=await refreshPart(frame,part,current);
          if(current())location.href=updated.url;
        }catch(error){if(current())banner(error.message,'error');}
      };
      bubble.append(link);
    } else if (part.type === 'local-file') {
      const label = document.createElement('p');
      label.textContent = '附件 · ' + part.name;
      bubble.append(label);
    }
  }
}

function messageNode(frame, streaming = false, pending = null) {
  const row = document.createElement('article');
  row.className = `message ${frame.direction || 'assistant'}${streaming ? ' streaming' : ''}${pending ? ' pending' : ''}${pending?.error ? ' failed' : ''}`;
  if (frame.id) row.dataset.id = frame.id;
  row.dataset.key = frame.id ? `id:${frame.id}` : pending ? `p:${pending.id}` : `s:${streamKey(frame)}`;
  row.dataset.ts = String(frame.created_at || (pending ? pending.created / 1000 : Date.now() / 1000));
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  if(frame.direction!=='user')bubble.dataset.mood=document.documentElement.dataset.mood||'calm';
  if(frame.direction==='assistant' && (frame.kind==='note' || frame.parts?.some(p=>p.type==='text' && /^[【(（]便签[】)）]/u.test(p.text||''))))bubble.dataset.kind='note';
  drawParts(bubble, frame, streaming);
  if (frame.direction === 'user') {
    const avatar = document.createElement('img');
    avatar.className = 'user-avatar-image message-user-avatar';
    avatar.alt = '';
    showUserAvatar(avatar);
    row.append(avatar);
  }
  if (pending) {
    const note = document.createElement('small');
    note.textContent = pending.error || '待发送';
    if (pending.error && !pending.uploadStop) {
      const retry = document.createElement('button');
      retry.type = 'button';
      retry.textContent = '重试';
      retry.onclick=()=>{
        if(row.isConnected&&state.pending.get(pending.id)?.node===row&&pending.owner===queueOwner)
          queueController?.retry(pending.id);
      };
      note.append(' ', retry);
    }
    row.append(bubble, note);
  } else {
    row.append(bubble);
  }
  if(frame.id && !streaming && !pending){
    const open=document.createElement('button');
    open.type='button';
    open.className='message-ops';
    open.setAttribute('aria-label','消息操作');
    open.setAttribute('aria-haspopup','dialog');
    open.setAttribute('aria-expanded','false');
    const icon=document.createElement('span');
    icon.className='glyph glyph-more';
    icon.setAttribute('aria-hidden','true');
    open.append(icon);
    row.append(open);
    row.classList.add('has-ops');
  }
  return row;
}

function syncDividers() {
  const keys = new Set();
  for (const node of messages.children) if (node.dataset.key) keys.add(node.dataset.key);
  for (const node of [...messages.children]) {
    if (node.classList.contains('day-divider') && !keys.has(node.dataset.before)) node.remove();
  }
  let prevTs = 0;
  let prevDir = '';
  for (const node of [...messages.children]) {
    if (!node.classList.contains('message')) continue;
    const ts = Number(node.dataset.ts) || 0;
    const dir = node.classList.contains('user') ? 'user' : 'assistant';
    const date = new Date(ts * 1000);
    const prevDate = prevTs ? new Date(prevTs * 1000) : null;
    const needs = !prevTs || dayKey(date) !== dayKey(prevDate) || (ts - prevTs) > GAP;
    node.dataset.first = needs || dir !== prevDir ? '1' : '0';
    const before = node.previousElementSibling;
    const has = before?.classList.contains('day-divider') && before.dataset.before === node.dataset.key;
    if (needs && !has) {
      const divider = document.createElement('div');
      divider.className = 'day-divider';
      divider.dataset.before = node.dataset.key;
      divider.append(document.createElement('span'));
      divider.firstChild.textContent = dividerText(ts);
      node.before(divider);
    } else if (!needs && has) before.remove();
    prevTs = ts;
    prevDir = dir;
  }
}

function addSaved(frame, deferDividers=false) {
  const id=Number(frame.id);
  if(!Number.isSafeInteger(id)||id<=0)return false;
  if(frame.direction==='user'&&typeof frame.client_msg_id==='string'){
    const client=frame.client_msg_id;
    queueConfirmed.add(client);wakeQueue();
  }
  if(state.rows.has(id))return false;
  if(frame.id!==id)frame={...frame,id};
  if (frame.direction === 'assistant') {
    state.streams.get(streamKey(frame))?.remove();
    state.streams.delete(streamKey(frame));
  }
  const node = messageNode(frame);
  if(deferDividers)node.classList.add('from-history');
  let previous = messages.lastElementChild;
  while (previous && (Number(previous.dataset.id) || Infinity) > frame.id) previous = previous.previousElementSibling;
  if (previous) previous.after(node);
  else messages.prepend(node);
  state.rows.set(frame.id, node);
  state.oldest = state.oldest ? Math.min(frame.id, state.oldest) : frame.id;
  byId('empty').hidden = true;
  if(!deferDividers)syncDividers();
  return true;
}

function renderPending(item, defer=false) {
  if (state.pending.has(item.id)) state.pending.get(item.id).node.remove();
  const parts = item.text ? [{type: 'text', text: item.text}] : [];
  parts.push(...item.files.map((file) => ({type: 'local-file', name: file.name})));
  const node = messageNode({direction: 'user', parts}, false, item);
  messages.append(node);
  state.pending.set(item.id, {item, node});
  byId('empty').hidden = true;
  if(!defer)syncDividers();
}

function renderStream(frame) {
  const key = streamKey(frame);
  const last = state.streams.get(key);
  const node = messageNode(frame, true);
  if (last) last.replaceWith(node);
  else { messages.append(node); syncDividers(); }
  state.streams.set(key, node);
  byId('empty').hidden = true;
}

function mergeHistory(rows) {
  let changed=false;
  for(const row of [...rows].reverse())changed=addSaved(row,true)||changed;
  if(changed)syncDividers();
}

function earlierHistoryAvailable() {
  return Boolean(state.historyReady && state.moreHistory && state.oldest);
}
async function loadEarlier({guard,reportError=true}={}) {
  if(state.earlierRequest||!earlierHistoryAvailable())return false;
  const request={epoch:identityEpoch,before:state.oldest};
  state.earlierRequest=request;
  const current=()=>state.earlierRequest===request&&request.epoch===identityEpoch&&(!guard||guard());
  try {
    const result=await api(`/api/history?limit=50&before=${request.before}`);
    if(!current())return false;
    const position=chatActive()?readPosition():null;
    mergeHistory(result.messages);
    state.moreHistory=result.more;
    byId('history').hidden=!state.moreHistory;
    if(position){moveToPosition(position);rememberPosition();}
    updateLatest();
    return true;
  } catch(error) {
    if(current()&&reportError)banner(error.message,'error');
    return false;
  } finally {
    if(state.earlierRequest===request)state.earlierRequest=null;
  }
}

async function loadHistory(ws) {
  if(state.historyReady)return;
  const anchor=localValue(readingAnchor), intent=readingIntent, epoch=identityEpoch, view=draftLife;
  const result=await api('/api/history?limit=50');
  if(!socketLife(ws))return;
  const current=chatActive()?readPosition():null;
  mergeHistory(result.messages);
  state.cursor=Number(result.messages[0]?.id)||0;
  state.moreHistory=result.more;
  byId('history').hidden=!result.more;
  byId('empty').hidden=Boolean(messages.children.length);
  if(current){
    if(current.tail)bottom();
    else{moveToPosition(current);rememberPosition();}
  }
  state.historyReady=true;
  if(chatActive())rememberPosition();
  updateLatest();
  if(anchor)return {anchor,intent,epoch,view};
}

/* ---------------------------------------------------------------- 协议 */

function send(frame, ws = state.ws) {
  if (ws?.readyState !== WebSocket.OPEN || !socketLife(ws)) return false;
  ws.send(JSON.stringify(frame));
  return true;
}

async function handleFrame(frame, ws) {
  const life=socketLife(ws);
  if(!life || !state.authenticated && !['auth_ok','auth_error'].includes(frame?.type))return;
  let position=null, follow=false, changed=false, unread=0;
  const prepare=()=>{
    if(chatActive()){
      position=readPosition();follow=readingChat()&&nearBottom();
    }
  };
  const commit=(row,deferDividers=false)=>{
    const inserted=addSaved(row,deferDividers);
    changed=inserted||changed;
    if(inserted && row.direction==='assistant' && !follow)unread++;
  };
  switch (frame.type) {
    case 'live':
      if(state.authenticated && state.ws===ws && frame.data) {
        document.dispatchEvent(new CustomEvent('fish-ws-live',{detail:{connection:liveSockets.get(ws).id,snapshot:frame.data}}));
      }
      return;
    case 'pong':
      if(state.authenticated && !document.hidden && life.ping!==null && frame.t===life.ping){
        life.ping=null;life.proof=performance.now();life.checking=false;
        beatTimer(ws,25000-(life.proof-life.sent));
        document.dispatchEvent(new CustomEvent('fish-ws-pong',{detail:life.id}));
        linkStatus(life);
      }
      return;
    case 'auth_ok':
      if(state.authenticated)return;
      state.authenticated=true;state.reconnect=0;
      if(!byId('draft-branch').hidden)draftEvent('changed');
      life.proof=life.sent=performance.now();
      linkStatus(life);
      banner();
      beatTimer(ws,25000);
      document.dispatchEvent(new CustomEvent('fish-ws-auth',{detail:life.id}));
      try{
        const prior=await loadHistory(ws);
        send({type:'sync', after_id:state.cursor},ws);
        if(prior)roomModule().then(m=>m.resumeReading(prior)).catch(()=>{});
      }catch(error){
        if(socketLife(ws)){
          if(error.status===401)authLost();else retireSocket(ws);
        }
      }
      return;
    case 'auth_error': authLost(); return;
    case 'sync_result':
      if (!state.historyReady || frame.after_id !== state.cursor) return;
      prepare();
      for (const row of frame.messages) {
        commit(row,true);
        if (row.direction === 'assistant') send({type: 'ack', id: row.id});
      }
      if(changed)syncDividers();
      state.cursor = frame.messages.at(-1)?.id || state.cursor;
      if (frame.more) send({type: 'sync', after_id: state.cursor}, ws);
      else{state.synced=true;linkStatus(life);wakeQueue();}
      break;
    case 'message_ack':
      if(frame.direction!=='user'||typeof frame.client_msg_id!=='string'||!Number.isSafeInteger(Number(frame.id))||Number(frame.id)<1)break;
      prepare();changed=addSaved(frame);
      if(frame.direction==='user'&&queueConfirmed.has(frame.client_msg_id)&&state.sending?.id===frame.client_msg_id){
        state.sending=null;clearTimeout(state.sendingTimer);wakeQueue();
      }
      break;
    case 'assistant_message':
      prepare();commit(frame);
      send({type: 'ack', id: frame.id});
      if(frame.proactive&&document.hidden)roomModule().then(m=>m.notify(()=>socketLife(ws))).catch(()=>{});
      break;
    case 'assistant_start':
    case 'assistant_break':
    case 'assistant_delta': prepare();renderStream(frame);changed=true;break;
    case 'assistant_done':
      prepare();
      if(frame.id) {
        commit(frame);
        send({type:'ack',id:frame.id});
      }else{
        const key=streamKey(frame),stream=state.streams.get(key);
        if(stream){stream.remove();state.streams.delete(key);changed=true;syncDividers();}
      }
      break;
    case 'assistant_error': {
      prepare();
      const key=streamKey(frame),stream=state.streams.get(key);
      if(stream){stream.remove();state.streams.delete(key);changed=true;syncDividers();}
      banner(frame.message, 'error');
      break;
    }
    case 'typing':
      if (frame.on) state.typing.add(frame.turn_id);
      else state.typing.delete(frame.turn_id);
      linkStatus(life);
      break;
    case 'reaction': if (frame.emoji) banner(frame.emoji, 'reaction'); break;
    case 'error':
      if(queueConfirmed.has(frame.client_msg_id))break;
      if (frame.client_msg_id && state.sending?.id === frame.client_msg_id) {
        clearTimeout(state.sendingTimer);
        await queueController?.failed(ws,state.sending,frame.message||'消息发送失败',['rate_limited','busy'].includes(frame.code));
      } else banner(frame.message || '消息发送失败，请重试。', 'error');
      break;
  }
  if(!socketLife(ws))return;
  if ((frame.type === 'assistant_message' || frame.type === 'assistant_done') && frame.id && frame.turn_id === state.panelCommand?.id) {
    panels.invalidate(state.panelCommand.view);
    state.panelCommand = null;
  }
  if(changed && position && chatActive()){
    if(follow)bottom();
    else{moveToPosition(position);rememberPosition();}
  }
  if(unread)state.unseen+=unread;
  if(changed)updateLatest();
}

function removeOutbox(owner) {
  if(!owner)return Promise.resolve();
  return outbox('readwrite',store=>{
    const cursor=store.openCursor();
    cursor.onsuccess=()=>{const x=cursor.result;if(x){
      if(x.value.owner===owner||(!x.value.owner&&legacyQueueOwner))x.delete();
      x.continue();
    }};
    return cursor;
  });
}

function clearPrivateView() {
  cancelMic();
  ++identityEpoch;++readingIntent;fileCheck=composerSave=null;draftRevision++;draftComposing=false;draftLease++;
  clearTimeout(scrollTimer);adjustedY=null;
  document.dispatchEvent(new Event('fish-unpair'));
  closeQueueBus();queueProbe=queueController=null;queueConfirmed.clear();queueRevision++;
  resetConnectionAndClose();
  removeOutbox(queueOwner).catch(()=>{});
  holdBranch(null);baseDraft=null;
  state.rows.clear();state.streams.clear();state.pending.clear();state.typing.clear();
  Object.assign(state,{attachments:[],oldest:0,cursor:0,historyReady:false,moreHistory:false,earlierRequest:null,readingPosition:null,panelPosition:null,backgroundPosition:null,unseen:0,panelCommand:null});
  messages.replaceChildren();byId('panel-content').replaceChildren();
  for(const dlg of document.querySelectorAll('dialog[open]'))dlg.close();
  const light=byId('lightbox');light?.querySelector('img')?.removeAttribute('src');
  draft.value='';
  renderAttachments();panels.clear();
}

function dropProfile() {
  if(!state.token)return;
  clearPrivateView();
  state.token=state.deviceId=queueOwner='';
  state.view='chat';
  reconnectNow();
  byId('pair-error').textContent='配对已失效，请使用新的配对码。';
  byId('pair-error').hidden=false;
}

function forgetReading(){for(const key of [readingMeta,readingAnchor])localStorage.removeItem(key);}
function forgetProfilePrefs(id){
  forgetReading();localStorage.removeItem('mobile_notify');
  if(/^[a-f0-9]{32}$/.test(id))localStorage.removeItem('astrbot-study:v3:notes:'+id);
}

function authLost() {
  const expected=profile();
  if(!expected[0])return;
  dropProfile();
  const clear=(locked=false)=>{
    if(!sameProfile(expected,storedProfile()))return;
    if(locked)localStorage.removeItem(draftKey);
    profileKeys.forEach(k=>localStorage.removeItem(k));forgetProfilePrefs(expected[1]);
  };
  Promise.resolve().then(()=>hasDraftLock()?withDraftLock(()=>clear(true)):clear()).catch(()=>{
    try{clear();}catch{}
  });
}

document.addEventListener('fish-live-auth-lost',()=>{
  if(ownsProfile())authLost();
});

function socketLife(ws) {
  const life=ws&&liveSockets.get(ws);
  return life&&ws===state.ws&&life.epoch===identityEpoch&&life.token===state.token&&
    ownsProfile()?life:null;
}

function linkStatus(life) {
  presence(!state.synced?'syncing':life.checking?'checking':'online');
}

function beatTimer(ws, delay=11000) {
  const life=socketLife(ws);
  if(!life)return;
  clearTimeout(life.timer);life.timer=0;
  if(document.hidden)return;
  life.timer=setTimeout(()=>{
    life.timer=0;
    if(!socketLife(ws)||document.hidden)return;
    if(!state.authenticated||life.ping!==null){retireSocket(ws);return;}
    const t=life.ping=life.serial=Math.max(Date.now(),life.serial+1);
    life.sent=performance.now();
    if(send({type:'ping',t},ws))beatTimer(ws);
    else retireSocket(ws);
  },Math.max(0,delay));
}

function wakeSocket() {
  if(!navigator.onLine){presence('offline');return;}
  if(state.superseded){presence('elsewhere');return;}
  if(!state.ws){if(!state.reconnectTimer)connect();return;}
  const life=socketLife(state.ws);
  if(!life||life.timer||document.hidden)return;
  if(!state.authenticated){beatTimer(state.ws);return;}
  const now=performance.now();
  if(now-life.proof>=25000){life.checking=true;linkStatus(life);}
  beatTimer(state.ws,25000-(now-life.sent));
}

function retryLater() {
  if(!navigator.onLine){presence('offline');return;}
  presence('retrying');
  const epoch=identityEpoch, delay=Math.min(15000,2**state.reconnect++*500)+Math.random()*500;
  const timer=setTimeout(()=>{
    if(epoch!==identityEpoch||state.reconnectTimer!==timer)return;
    state.reconnectTimer=0;connect();
  },delay);
  state.reconnectTimer=timer;
}

function retireSocket(ws, elsewhere=false) {
  if(!socketLife(ws))return;
  state.superseded=elsewhere;
  if(elsewhere){draftLease++;draftEvent('displaced');}
  resetConnection();
  try{ws.close();}catch{}
  if(elsewhere)presence(navigator.onLine?'elsewhere':'offline');else retryLater();
}

function connect() {
  if(!state.token||state.ws||state.superseded||document.hidden||
     !ownsProfile())return;
  if(!navigator.onLine){presence('offline');return;}
  let ws;
  try{ws=new WebSocket(`${location.protocol==='https:'?'wss:':'ws:'}//${location.host}/ws`);}
  catch{retryLater();return;}
  state.ws=ws;
  const life={id:++liveConnection,epoch:identityEpoch,token:state.token,ping:null,serial:0};
  liveSockets.set(ws,life);
  presence('connecting');beatTimer(ws);
  ws.onopen=()=>send({type:'auth',token:life.token,live:true,device:byId('device-name').value},ws);
  ws.onmessage=e=>{
    if(!socketLife(ws))return;
    try{handleFrame(JSON.parse(e.data),ws).catch(()=>{
      if(socketLife(ws))banner('回复暂时无法显示。','error');
    });}catch{}
  };
  ws.onclose=e=>{
    if(!socketLife(ws))return;
    if(e.code===4001)authLost();else retireSocket(ws,e.code===4000);
  };
}

function resetConnection() {
  const lifetime=state.ws && liveSockets.get(state.ws);
  if(state.earlierRequest?.ws===state.ws && state.ws)state.earlierRequest=null;
  state.ws = null;
  if(lifetime){
    clearTimeout(lifetime.timer);
    document.dispatchEvent(new CustomEvent('fish-ws-down',{detail:lifetime.id}));
  }
  state.synced = false;
  state.authenticated = false;
  if(!byId('draft-branch').hidden) draftEvent('changed');
  state.sending = null;
  state.typing.clear();
  clearTimeout(state.reconnectTimer);state.reconnectTimer=0;
  clearTimeout(state.sendingTimer);
  clearTimeout(state.retryTimer);
  state.retryTimer = 0;
  if(state.streams.size){
    const position=chatActive()?readPosition():null;
    for(const node of state.streams.values())node.remove();
    state.streams.clear();syncDividers();
    if(position){moveToPosition(position,true);rememberPosition();}
    updateLatest();
  }
}

function reconnectNow() {
  resetConnectionAndClose();
  state.superseded=false;
  paired(Boolean(state.token));
  presence(navigator.onLine?'connecting':'offline');
  connect();
}

/* ---------------------------------------------------------------- 输入区 */

const previews = new Set();

function fileSize(bytes) {
  if(bytes<1024)return `${bytes} B`;
  if(bytes<1048576)return `${Math.round(bytes/1024)} KB`;
  return `${(bytes/1048576).toFixed(1)} MB`;
}

function draftViewChanged(){
  draftLife++;
  if(fileCheck){fileCheck=null;syncComposer();}
}

function autoGrow() {
  draft.style.height = 'auto';
  draft.style.height = `${Math.min(Math.max(draft.scrollHeight, 42), 132)}px`;
}

function syncComposer() {
  const form = byId('composer');
  const filled = Boolean(draft.value.trim() || state.attachments.length);
  const record=byId('record'), phase=mic?.phase;
  form.dataset.mode = phase ? 'recording' : filled ? 'text' : 'idle';
  const busy=Boolean(composerSave||fileCheck);
  byId('send').disabled = !state.token || busy;
  byId('send').setAttribute('aria-busy',String(busy));
  byId('send').setAttribute('aria-hidden',String(!filled || Boolean(phase)));
  record.setAttribute('aria-hidden',String(!phase && filled));
  record.setAttribute('aria-pressed',String(phase==='record'));
  record.setAttribute('aria-busy',String(Boolean(phase && phase!=='record')));
  record.setAttribute('aria-label', {ask:'正在等待麦克风权限',record:'结束录音并添加附件',finish:'正在处理录音'}[phase]||'录制语音');
}

function syncFooterHeight() {
  const footer = byId('footer');
  const height = footer.hidden ? 0 : Math.round(footer.getBoundingClientRect().height);
  const nav = byId('app-nav');
  document.documentElement.style.setProperty('--footer-h', `${height}px`);
  document.documentElement.style.setProperty('--chat-nav-h', `${nav.hidden?0:Math.round(nav.getBoundingClientRect().height)}px`);
}

function renderAttachments() {
  const node = byId('attachments');
  node.replaceChildren();
  for (const url of previews) URL.revokeObjectURL(url);
  previews.clear();
  node.hidden = !state.attachments.length;
  state.attachments.forEach((file, index) => {
    const chip = document.createElement('div');
    chip.className = 'attach-chip';
    const thumb = document.createElement('div');
    thumb.className = 'attach-thumb';
    const audio=file.type.trimStart().startsWith('audio/');
    const preview=document.createElement(audio?'span':'img');
    if(audio){
      preview.className='glyph glyph-mic';
      preview.setAttribute('aria-hidden','true');
    }else{
      const url=URL.createObjectURL(file);
      previews.add(url);preview.src=url;preview.alt='';
    }
    thumb.append(preview);
    const meta = document.createElement('div');
    meta.className = 'attach-meta';
    const name = document.createElement('strong');
    name.textContent = file.name;
    const detail = document.createElement('small');
    detail.textContent = `${fileSize(file.size)} · ${audio?'语音':'图片'}`;
    meta.append(name, detail);
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.className = 'attach-remove';
    remove.setAttribute('aria-label', `移除 ${file.name}`);
    const cross = document.createElement('span');
    cross.className = 'glyph glyph-close';
    cross.setAttribute('aria-hidden', 'true');
    remove.append(cross);
    remove.onclick = () => { state.attachments.splice(index, 1); renderAttachments(); };
    chip.append(thumb, meta, remove);
    node.append(chip);
  });
  syncComposer();
  syncFooterHeight();
}

function addFiles(files) {
  const selected=files.filter(file=>!state.attachments.includes(file)).slice(0,5-state.attachments.length);
  for(const file of selected)attachmentVersion.set(file,++attachmentRevision);
  state.attachments.push(...selected);
  renderAttachments();
}

async function queueMessage(text, files = []) {
  const epoch=identityEpoch,owner=queueOwner;
  if(!owner || !state.token)throw Error('请先配对');
  const item = {id: crypto.randomUUID(), owner, text, files, created: Date.now()};
  await outbox('readwrite', (store) => {
    if(epoch!==identityEpoch || owner!==queueOwner || !ownsProfile())throw Error('身份已变更');
    return store.add(item);
  });
  if(epoch!==identityEpoch || owner!==queueOwner || !ownsProfile())throw Error('身份已变更');
  renderPending(item);wakeQueue(true);
  return item.id;
}

async function sendPanelCommand({command, view}) {
  if (!state.token) throw new Error('请先配对手机。');
  try {
    state.panelCommand = {id: await queueMessage(command), view};
  } catch {
    throw new Error('无法保存待发送操作，请检查本机存储空间。');
  }
  showView('chat');
  bottom();
}

byId('composer').onsubmit = async (event) => {
  event.preventDefault();
  if(composerSave || fileCheck || !state.token || !queueOwner)return;
  const raw=draft.value, text=raw.trim(), files=[...state.attachments];
  if(!text && !files.length)return;
  const sentFiles=new Map(files.map(file=>[file,attachmentVersion.get(file)]));
  const save={epoch:identityEpoch,owner:queueOwner,token:state.token,draftRevision};
  const owns=()=>composerSave===save&&save.epoch===identityEpoch&&save.owner===queueOwner&&save.token===state.token&&ownsProfile();
  composerSave=save;
  syncComposer();
  try {
    await queueMessage(text,files);
    if(!owns())return;
    if(draftRevision===save.draftRevision && draft.value===raw){
      replaceDraft('');holdBranch('');
      draftEvent('save',draftStamp(),raw);
    }
    state.attachments=state.attachments.filter(file=>!sentFiles.has(file) || sentFiles.get(file)!==attachmentVersion.get(file));
    renderAttachments();
    autoGrow();
    bottom();
  } catch {
    if(owns())banner('没有加入待发送队列，草稿和附件仍在。请重试。','error');
  } finally {
    if(owns()){composerSave=null;syncComposer();}
  }
};

function restoreDraft(){
  if(ownsProfile()){
    baseDraft=localValue(draftKey);
    let saved;
    try{saved=JSON.parse(sessionStorage.getItem(branchKey));}catch{}
    const valid=Array.isArray(saved)&&saved.length===3&&saved[0]===queueOwner&&saved[1]===state.deviceId&&typeof saved[2]==='string';
    draft.value=valid?saved[2]:(baseDraft??'');
    if(valid&&saved[2]!== (baseDraft??''))draftEvent('restored');
    if(!valid&&saved!==null)holdBranch(null);
  }else holdBranch(null);
}
draft.oninput=()=>{
  draftRevision++;autoGrow();syncComposer();
  if(state.token&&queueOwner){
    const proof=profileProof();
    if(proof<0){dropProfile();return;}
    holdBranch(draft.value);draftEvent(proof?'save':'limited',draftStamp());
  }
};
draft.onkeydown = (event) => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing && matchMedia('(pointer:fine)').matches) {
    event.preventDefault();
    byId('composer').requestSubmit();
  }
};

byId('app-nav').onclick = byId('world-switch').onclick = (event) => {
  const button = event.target.closest('button[data-view]');
  if (button) showView(button.dataset.view);
};
byId('panel-content').addEventListener('click', (event) => {
  const button = event.target.closest('button[data-view]');
  if (button) showView(button.dataset.view);
});
draft.addEventListener('compositionstart',()=>{draftComposing=true;});
draft.addEventListener('compositionend',()=>{draftComposing=false;});
document.addEventListener('pointerdown',e=>{
  if(draftComposing && e.target.closest?.('#draw,[data-suggestion],[data-draft-shortcut]'))e.preventDefault();
},true);

function draftBlocked(kind) {
  if(draftComposing)return '请完成输入。';
  if(composerSave||mic||micPermission)return '正在提交或录音。';
  if(kind!=='draw'&&state.attachments.length)return '已有附件，草稿未改。';
  return '';
}

async function runDraftAction(kind,value='',sheet=null) {
  const epoch=identityEpoch, life=draftLife;
  const current=()=>life===draftLife && epoch===identityEpoch && chatActive() && queueOwner &&
    ownsProfile() &&
    (sheet?sheet.open&&sheet.contains(document.activeElement):!document.querySelector('dialog[open]'));
  if(!current())return false;
  let failure=draftBlocked(kind);
  if(!failure){
    const rev=draftRevision, raw=draft.value;
    try{
      const {applyDraftShortcut}=await roomModule();
      if(!current())return false;
      failure=applyDraftShortcut(kind,value,raw,rev);
    }catch{
      if(!current())return false;
      failure='暂不能填入。';
    }
  }
  const status=sheet?.querySelector('[data-draft-feedback]');
  if(status){status.textContent=failure;status.hidden=!failure;}
  else if(failure)banner(failure);
  if(failure)return false;
  sheet?.close();draft.focus({preventScroll:true});return true;
}

byId('draw').onclick=()=>runDraftAction('draw');
byId('attach').onclick=()=>{if(!fileCheck)byId('files').click();};
byId('files').onchange=async({target})=>{
  const files=[...target.files];target.value='';
  if(fileCheck||!files.length)return;
  const current=()=>fileCheck===current&&chatShown()&&ownsProfile();
  fileCheck=current;syncComposer();
  try{
    const {selectUploadFiles}=await roomModule();
    if(current())selectUploadFiles(files);
  }catch{if(current())banner('无法检查附件。','error');}
  finally{if(current===fileCheck){fileCheck=null;syncComposer();}}
};

for(const button of document.querySelectorAll('[data-suggestion]')){
  button.onclick=()=>runDraftAction('suggestion',button.dataset.suggestion);
}

/* ---------------------------------------------------------------- 录音 */

const micView=()=>chatActive() && !document.querySelector('dialog[open]');
const ownsMic=m=>mic===m && micView() && m.epoch===identityEpoch && m.token===state.token &&
  m.device===state.deviceId && ownsProfile();
const offMic=stream=>stream?.getTracks().forEach(track=>track.stop());
const releaseMic=m=>{offMic(m.stream);m.stream=null;};

function cancelMic(m=mic) {
  if(!m || mic!==m)return;
  mic=null;clearTimeout(m.timer);m.chunks.length=0;
  const r=m.recorder;
  if(r){
    r.onstop=r.ondataavailable=r.onerror=null;
    try{if(r.state!=='inactive')r.stop();}catch{}
  }
  releaseMic(m);
  if(m.notice===byId('banner').textContent)banner();
  syncComposer();
}

byId('record').onclick = async () => {
  if(!micView())return;
  if(mic){
    const m=mic;
    if(!ownsMic(m)){cancelMic(m);return;}
    if(m.phase==='record' && m.recorder.state==='recording'){
      m.phase='finish';clearTimeout(m.timer);syncComposer();
      try{m.recorder.stop();releaseMic(m);}
      catch{cancelMic(m);banner('录音未能保存。','error');}
    }
    return;
  }
  // Keep the one browser permission request owned even after its capture lease is cancelled.
  if(micPermission){banner('上一条麦克风权限请求还未结束。');return;}
  if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder){banner('这个浏览器没法录音，可以添加音频文件。');return;}
  if(state.attachments.length>=5){banner('一条消息最多五个附件。');return;}

  const m=mic=micPermission={epoch:identityEpoch,token:state.token,device:state.deviceId,phase:'ask',chunks:[]};
  if(!ownsMic(m)){cancelMic(m);micPermission=null;return;}
  syncComposer();
  try{
    const stream=await navigator.mediaDevices.getUserMedia({audio:true});
    if(!ownsMic(m)){offMic(stream);cancelMic(m);return;}
    m.stream=stream;
    const mp4=MediaRecorder.isTypeSupported('audio/mp4');
    const r=m.recorder=mp4?new MediaRecorder(stream,{mimeType:'audio/mp4'}):new MediaRecorder(stream);
    r.ondataavailable=e=>{if(ownsMic(m)&&e.data.size)m.chunks.push(e.data);};
    r.onerror=()=>{const valid=ownsMic(m);cancelMic(m);if(valid)banner('录音中断，未添加语音。','error');};
    r.onstop=async()=>{
      releaseMic(m);
      if(!ownsMic(m)||m.phase!=='finish'){
        const interrupted=ownsMic(m);
        cancelMic(m);
        if(interrupted)banner('录音中断，未添加语音。');
        return;
      }
      const chunks=m.chunks.splice(0);
      if(!chunks.length){cancelMic(m);banner('这段录音没有声音内容。');return;}
      try{
        const file=mp4?new File(chunks,'语音.m4a',{type:'audio/mp4'}):await roomModule()
          .then(module=>ownsMic(m)?module.toWav(new Blob(chunks)):null);
        if(!ownsMic(m)){cancelMic(m);return;}
        cancelMic(m);
        if(state.attachments.length>=5)banner('附件已满，未添加录音。');
        else addFiles([file]);
      }catch{const valid=ownsMic(m);cancelMic(m);if(valid)banner('这段录音没法转换，可以添加音频文件。','error');}
    };
    r.start();
    m.phase='record';
    m.timer=setTimeout(()=>{
      if(!ownsMic(m)){cancelMic(m);return;}
      cancelMic(m);banner('已达60秒上限，未添加录音。');
    },60000);
    m.notice='录音中 · 再按一次结束';banner(m.notice,'info',true);
    syncComposer();
  }catch{
    const valid=ownsMic(m);
    cancelMic(m);
    if(valid)banner('没能用上麦克风，检查一下浏览器权限。','error');
  }finally{if(micPermission===m)micPermission=null;}
};

window.addEventListener('pagehide',()=>{draftViewChanged();cancelMic();});
window.addEventListener('pageshow',e=>{if(e.persisted)cancelMic();});
document.addEventListener('visibilitychange',()=>{if(document.hidden){draftViewChanged();cancelMic();}});
document.addEventListener('beforetoggle',e=>{if(e.target.tagName==='DIALOG'){draftViewChanged();if(e.newState==='open')cancelMic();}},true);
function checkProfile() {if(state.token&&queueOwner&&profileProof()<0)dropProfile();}
window.addEventListener('storage',e=>{
  if(e.key===null||profileKeys.includes(e.key))checkProfile();
  if(e.key===draftKey&&ownsProfile())draftEvent('changed',true);
});

/* ---------------------------------------------------------------- 配对 */

async function setIdentity(token, deviceId, expected=storedProfile()) {
  if(token===state.token&&!deviceId)deviceId=state.deviceId;
  if(token!==state.token||deviceId!==state.deviceId){
    const next=[token,deviceId,crypto.randomUUID()];
    await (await vault()).switchProfile(expected,next);
    if(!sameProfile(next,storedProfile()))throw Error('另一个窗口更新了配对，请刷新页面。');
    clearPrivateView();queueOwner=next[2];
  }else cancelMic();
  panels.clear();
  state.view = 'chat';
  state.panelCommand = null;
  state.token = token;
  state.deviceId = deviceId;
  state.historyReady = false;
  state.rows.clear();
  state.oldest = 0;
  state.cursor = 0;
  messages.replaceChildren();
  state.pending.clear();
  reconnectNow();bindQueue();
  document.dispatchEvent(new Event('fish-identity'));
}

byId('pair-form').onsubmit = async (event) => {
  event.preventDefault();
  const submit = event.submitter;
  submit.disabled = true;
  const feedback = byId('pair-error');
  feedback.hidden = true;
  const expected=storedProfile();
  try {
    if(expected[0])throw Error('另一个窗口已有配对，请刷新此页。');
    await (await vault()).checkPair(expected);
    const result = await api('/api/pair', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({code: byId('pair-code').value, device_name: byId('device-name').value}),
    });
    byId('pair-code').value = '';
    await setIdentity(result.token,result.device_id,expected);
  } catch (error) { feedback.textContent = error.message; feedback.hidden = false; }
  finally { submit.disabled = false; }
};

/* ---------------------------------------------------------------- 滚动 */

byId('history').onclick=()=>loadEarlier();
latest.onclick=()=>{++readingIntent;bottom();saveReading('latest');};

function saveReading(mode) {
  if(!state.historyReady||!chatShown()||!ownsProfile())return;
  const point=readPosition(), epoch=identityEpoch, intent=readingIntent;
  roomModule().then(m=>m.saveReadingPosition(point,epoch,intent,mode)).catch(()=>{});
}
timeline.addEventListener('scroll',()=>{
  if(!chatActive())return;
  const automatic=adjustedY!==null && Math.abs(adjustedY-timeline.scrollTop)<=1;
  adjustedY=null;
  if(!automatic)++readingIntent;
  rememberPosition();updateLatest();
  if(!automatic && readingChat() && timeline.scrollTop<45 && !atBottom())loadEarlier();
  if(!automatic){clearTimeout(scrollTimer);scrollTimer=setTimeout(()=>saveReading('scroll'),250);}
},{passive:true});
window.addEventListener('pagehide',()=>saveReading());
document.addEventListener('visibilitychange',()=>{
  if(document.hidden){
    if(chatShown())state.backgroundPosition=readPosition();
    return;
  }
  if(state.backgroundPosition && chatShown()){
    moveToPosition(state.backgroundPosition,!state.unseen);rememberPosition();
  }
  state.backgroundPosition=null;updateLatest();
});

function layoutPreserve() {
  if(!chatActive())return;
  const prior=state.readingPosition;
  if(prior && Math.abs(prior.y-timeline.scrollTop)<=2)
    moveToPosition(prior,readingChat());
  rememberPosition();updateLatest();
}

/* ---------------------------------------------------------------- 设置 */

function showUserAvatar(image) {
  image.hidden = !userAvatar;
  if (userAvatar) image.src = userAvatar;
  else image.removeAttribute('src');
}

function refreshUserAvatar() {
  const follow = state.view === 'chat' && !timeline.hidden && nearBottom();
  messages.classList.toggle('has-user-avatar', Boolean(userAvatar));
  document.querySelectorAll('.user-avatar-image').forEach(showUserAvatar);
  byId('user-avatar-placeholder').hidden = Boolean(userAvatar);
  byId('remove-user-avatar').hidden = !userAvatar;
  if (follow) bottom();
}

refreshUserAvatar();

function updateThemeColor() {
  const color = getComputedStyle(document.documentElement).getPropertyValue('--paper').trim();
  document.querySelector('meta[name="theme-color"]').content = color;
}

function applyTheme(value) {
  document.documentElement.dataset.theme = value;
  updateThemeColor();
}

function applyFont(value) {
  document.documentElement.dataset.font = value;
}

applyTheme(localValue('mobile_theme')||'auto');
applyFont(localValue('mobile_font')||'normal');
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',updateThemeColor);
byId('open-settings').onclick=()=>roomModule().then(m=>m.openMobileSettings()).catch(()=>banner('设置暂时无法打开。','error'));
searchOpen?.addEventListener("click",()=>{
  const epoch=identityEpoch;
  roomModule().then(m=>m.openChatSearch(epoch)).catch(()=>{
    if(epoch===identityEpoch)banner('搜索暂时无法打开。','error');
  });
});

function resetConnectionAndClose() {
  const ws=state.ws;
  resetConnection();
  try{ws?.close();}catch{}
}

/* ---------------------------------------------------------------- 视口 */

const viewport = window.visualViewport;

function fitViewport() {
  const height = viewport ? viewport.height : window.innerHeight;
  document.documentElement.style.setProperty('--app-height', `${Math.round(height)}px`);
  if (viewport && viewport.offsetTop === 0 && window.scrollY) window.scrollTo(0, 0);
}

fitViewport();
viewport?.addEventListener('resize', fitViewport);
viewport?.addEventListener('scroll', fitViewport);
window.addEventListener('orientationchange', () => setTimeout(fitViewport, 240));
window.addEventListener('resize', syncFooterHeight);
if('ResizeObserver' in window){
  const controlsObserver=new ResizeObserver(syncFooterHeight);
  controlsObserver.observe(byId('footer'));
  controlsObserver.observe(byId('app-nav'));
  const readingObserver=new ResizeObserver(layoutPreserve);
  readingObserver.observe(messages);readingObserver.observe(timeline);
}else window.addEventListener('resize',layoutPreserve);

/* ---------------------------------------------------------------- 启动 */

window.addEventListener('online',wakeSocket);
window.addEventListener('offline',()=>{
  audioNetwork++;resetConnectionAndClose();
  presence('offline');panels.render();
});
function pauseSocket(){
  const life=socketLife(state.ws);
  if(life){clearTimeout(life.timer);life.timer=0;life.ping=null;}
}
window.addEventListener('pagehide',()=>{pauseSocket();closeQueueBus();});
window.addEventListener('pageshow',e=>{if(e.persisted){checkProfile();wakeSocket();bindQueue();}});
document.addEventListener('visibilitychange',()=>{
  if(document.hidden)pauseSocket();else{checkProfile();wakeSocket();wakeQueue();}
});

document.addEventListener('fish-chat-focus',()=>{
  if(!state.token)return;
  showView('chat');
  draft.focus({preventScroll:true});
});

function start(){
  checkProfile();restoreDraft();syncComposer();autoGrow();syncFooterHeight();
  paired(ownsProfile());
  bindQueue();connect();
}
if(state.token&&!queueOwner)vault().then(v=>v.restoreOwner(profile())).then(id=>{queueOwner=id;}).catch(dropProfile).finally(start);
else start();

if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
