/* Original 移动助手 artwork, loaded only when opening the scene. SVG geometry and colors are constant. */
  const DRAPE = `<g class="curtain-open"><path d="M63 30h26q-1 67-24 112zm98 0h24l-2 112q-21-40-22-112Z" fill="var(--wood)" stroke="var(--edge)"/><path d="M65 110h14m93 0h13" class="art-line"/></g>
     <g class="curtain-closed"><path d="M63 32q26-12 61-5 35-7 61 5v116H63Z" fill="var(--paper-art)" stroke="var(--edge)"/><path d="M79 31v116m18-119v119m27-120v121m25-120v120m16-117v117" class="art-thread"/></g>`;
  const CURTAIN_EDGE = `<g transform="translate(-72 -25) scale(1.26)">${DRAPE}</g><g transform="translate(375 -25) scale(1.26)">${DRAPE}</g>`;
  const WALL_LAMP = `<g transform="translate(482 55)">
    <path class="lamp-glow" d="M-13 20h26l30 109h-86z" fill="#ffdb93" opacity=".52"/>
    <path d="M0-5v17m-16 5h32l-6-14h-20Z" fill="var(--cloth)" stroke="var(--edge)" stroke-width="1.5"/>
    <path class="lamp-core" d="M-5 18h10q0 8-5 8t-5-8Z" stroke="var(--edge)" stroke-width="1"/>
  </g>`;
  const ARCH = `<path class="art-window" d="M59 152V83a65 65 0 0 1 130 0v69Z"/><circle cx="149" cy="70" r="25" fill="var(--sun)" opacity=".86"/><path d="M61 130q38-38 72 0 32-38 54 0v21H61" fill="var(--sky-far)"/><path d="M61 144q41-42 96-12l31-7v27H61" fill="var(--sky-near)"/><path d="M124 19v133m-64-52h128M52 153h145" fill="none" stroke="var(--edge)" stroke-width="2"/>${DRAPE}`;
  const PLANT = '<path d="M17 48C20 22 16 16 6 12 3 25 10 39 17 48M18 47C19 23 24 17 36 17c0 13-5 22-18 30M17 49c-4-8-10-13-17-10 1 8 6 13 17 10" fill="var(--leaf)"/><path d="M8 49h23l-4 24H12Z" fill="var(--wood)"/><path d="M8 50h23" stroke="var(--edge)"/>';
  const BACK = {
    bedroom: `<g transform="translate(217 25)">${ARCH}</g><path d="M60 225v-65q0-20 18-20h114q22 0 22 20v65Z" fill="var(--cloth)"/><path d="M52 198h166v34H52zM70 198v-12q0-10 12-10h42q13 0 13 12v10" fill="var(--paper-art)" stroke="var(--edge)"/><path d="M138 199h76v28h-76z" fill="var(--wood)"/><path class="art-line" d="M68 233v14m134-14v14M435 193h68m-57 0v36m45-36v36"/><g transform="translate(457 127) scale(.9)">${PLANT}</g>`,
    living: `<g transform="translate(25 20) scale(.9)">${ARCH}</g><path d="M408 44h85v56h-85z" fill="var(--paper-art)" stroke="var(--edge)"/><path d="m420 89 17-20 16 13 14-19 14 26Z" fill="var(--sky-near)"/><path d="M274 211v-41q0-27 25-27h134q25 0 25 27v41Z" fill="var(--cloth)" stroke="var(--edge)"/><path d="M261 176q0-14 14-14t14 14v17h153v-17q0-14 14-14t14 14v42H261Z" fill="var(--paper-art)" stroke="var(--edge)"/><path d="m309 157 20-6 7 24-20 5Z" fill="var(--sun)"/><g transform="translate(76 151)">${PLANT}</g>`,
    kitchen: `<g transform="translate(219 21) scale(.82)">${ARCH}</g><path d="M29 70h120v49H29Zm60 0v49" fill="var(--paper-art)" stroke="var(--edge)"/><path d="M380 101h115m-103 0v20m50-20v20m40-20v20m-83 2h15" class="art-line"/><path d="M19 177h525v16H19Z" fill="var(--wood)" stroke="var(--edge)"/><path d="M24 194h512v45H24Zm125 0v45m290-45v45" fill="var(--paper-art)" stroke="var(--edge)"/><path d="M88 178v-16q0-11 13-11h12v8" class="art-line"/><ellipse cx="101" cy="178" rx="34" ry="5" fill="var(--cloth)" stroke="var(--edge)"/>`,
    bath: `<g transform="translate(86 26) scale(.85)">${ARCH}</g><path d="M2 148h556m-556 22h556M46 148v22m66-22v22m66-22v22m66-22v22m66-22v22m66-22v22m66-22v22m66-22v22" class="art-thread"/><path d="M412 105h97v7h-97Z" fill="var(--wood)"/><path d="M426 113h30v48h-30zm31 0h34v60h-34z" fill="var(--cloth)" stroke="var(--edge)"/><g transform="translate(465 158) scale(.86)">${PLANT}</g>`,
    balcony: `<path d="M0 0h560v177H0Z" fill="var(--sky)"/><circle cx="412" cy="67" r="36" fill="var(--sun)"/><path d="M0 134q82-51 168-18t119-5q110-55 273 20v43H0Z" fill="var(--sky-far)"/><path d="M0 159q88-36 169-20t119-6q66-29 167 5t105-4v45H0Z" fill="var(--sky-near)"/><path d="M20 170h520v11H20Zm12 12v50m45-50v50m45-50v50m45-50v50m45-50v50m45-50v50m45-50v50m45-50v50m45-50v50m45-50v50m45-50v50m45-50v50" class="art-line"/><g transform="translate(452 154) scale(1.2)">${PLANT}</g><g transform="translate(81 178) scale(.78)">${PLANT}</g>`,
    entry: `<path d="M78 231V77a52 52 0 0 1 104 0v154Z" fill="var(--wood)" stroke="var(--edge)"/><path d="M93 179h12m297-40h103m-92 0v92m82-92v92" class="art-line"/><g transform="translate(442 79) scale(.85)">${PLANT}</g>`,
    away: `<g transform="translate(178 14) scale(1.04)">${ARCH}</g><path class="art-line" d="M31 213h129v-17h-129zm12 0v25m103-25v25"/><g transform="translate(450 143)">${PLANT}</g>`,
    sleep: `<g transform="translate(24 21) scale(.92)">${ARCH}</g><path d="M427 185h67m-57 0v45m47-45v45" class="art-line"/><path d="M447 177h25l-7-17h-11zM460 176v9" fill="var(--sun)" stroke="var(--edge)"/><path d="M412 55h9m-4.5-4.5v9m-73 47h8m-4-4v8" class="art-thread"/>`,
    unknown: `<g transform="translate(178 14) scale(1.04)" opacity=".55">${ARCH}</g><path d="M82 197h396m-356 15h316m-271 10h226" class="art-thread"/>`,
  };
  const EYES = '<path d="M-22-60q8-7 15-1m14 0q8-6 15 1" fill="none" stroke="#384266" stroke-width="2.2"/><ellipse cx="-15" cy="-57" rx="4.7" ry="5.5" fill="#6683ad"/><ellipse cx="15" cy="-57" rx="4.7" ry="5.5" fill="#6683ad"/><circle cx="-13.7" cy="-58.7" r="1.6" fill="#fff5df"/><circle cx="16.3" cy="-58.7" r="1.6" fill="#fff5df"/>';
  function head(sleeping=false) {
    return `<g class="fish-head"><path d="M-38-62q-9 32-1 51 12 8 41 5 16 9 40-6 8-10-5-43Z" fill="#434f78" stroke="#344361" stroke-width="2"/><path d="M-30-55q-15-13-17-1 1 9 13 11m65-11q14-12 16-1-1 9-13 11" fill="#f5c7b5" stroke="#886465"/><path d="M-32-63q-9-26 14-39 19-9 36 0 18 8 18 33l-5 16q-1 15-11 22-20 14-36 1-11-6-16-22Z" fill="#f3cdc0" stroke="#886465" stroke-width="1.6"/>
      <path d="M-38-56q-8-35 17-49 33-16 53 9 11 14 8 41l-9-8-6-16-4 13q-9-1-23-16-4 8-10 16-12-4-16-16-3 24-10 26" fill="#53658f" stroke="#344361" stroke-width="1.7"/><path d="M-23-97q18-13 40 0m-39 4q15-7 28-2" fill="none" stroke="#90a6bc" stroke-width="2" opacity=".7"/>
      <path d="M-27-97q-9 6-14 19m62-24q13 6 18 17" fill="none" stroke="#fff2d8" stroke-width="4" stroke-linecap="round"/><path d="m29-89 12-7-2 10 8 8-13-2-8 5 2-8-6-5z" fill="#e5b989" stroke="#9b786f"/>
      ${sleeping?'<path d="M-22-58q7 7 15 0m14 0q9 7 15 0" fill="none" stroke="#384266" stroke-width="2"/>':EYES}<path d="M-27-48h7m41 0h7" stroke="#df9b98" stroke-width="2.5" stroke-linecap="round"/><path d="M-4-42q4 3 8 0" fill="none" stroke="#985f66" stroke-width="1.5" stroke-linecap="round"/></g>`;
  }
  function torso(tint='#6e7a95') {
    return `<path d="M-14-31h28v18h-28Z" fill="#edbfb0"/><path d="M-22-25q-19 5-21 26l-8 31 11 20h80l11-19-9-32q-4-20-21-26l-20 9Z" fill="${tint}" stroke="#374661" stroke-width="2"/><path d="m-15-25 15 9 15-9 7 8-11 16-11-12-10 12-12-16Z" fill="#fff0d2" stroke="#808892"/><path d="M0 0v42m-9-31h18m-14 8h10" stroke="#e1ba89" stroke-width="1.8" fill="none"/>`;
  }
  const ARM = {
    still:'M-33-7q-12 17-8 36 3 8 10 2l3-25M34-7q11 17 7 36-3 8-10 2l-3-25',
    write:'M-31-8q-12 19 1 33l30 3 5-7-25-12M33-8q10 9-2 23l-17 5-6-6 15-15',
    bath:'M-34-6q-18 18-26 16l-6-8m99-4q21 19 29 13l6-8',
    cook:'M-32-7q-4 24 22 24l15-3-4-7-11 2-16-16m60-3q7 17-7 24L9 23',
    gaze:'M-29-4q-15 16-4 22l22-33m40 9q16 21 2 24l-12-18',
    album:'M-33-9q-9 18 12 33l13-4 1-9-12-2-8-10m60-8q9 18-12 33l-13-4-1-9 12-2 8-10',
    watch:'M-32-7q-8 18 10 27l18-4 3-7-18 1m51-17q10 18-1 29l-14 2',
    piano:'M-32-8q-8 18 13 27l27 7m24-34q5 19-17 32l-11 7',
    tidy:'M-32-11q-13 23 10 34l28-3m26-28q9 23-11 25L3 29',
  };
  const TABLE = '<path d="M-81 33q0-5 8-5H78q7 0 7 5v8H-81z" fill="var(--wood)" stroke="var(--edge)"/><path d="M-68 42v22m140-22v22" class="art-line"/>';
  const PROP = {
    write: `<path d="M-41 19q21-8 42-2 13-7 33-2l-2 12H-41z" fill="#fff2d3" stroke="#8d7669"/><path d="M-29 21h17m-16 3h15M13 20h12m-14 3h13" class="art-thread"/><path class="pose-motion" d="m12 18 19-20" stroke="#b66a61" stroke-width="3" stroke-linecap="round"/>${TABLE}`,
    bath:'<path d="M-91 7h182l-10 28q-5 18-27 18H-54q-22 0-27-18Z" fill="var(--paper-art)" stroke="var(--edge)" stroke-width="2"/><path d="M-70 53v7m140-7v7m-163-53H93" class="art-line"/><path d="M-87 5q8-16 25-8 3-15 20-8 8-14 21-8 11-9 22 4 13-8 24 6 14-13 26-4 14-5 19 8 18-3 18 10Z" fill="#fff7e6"/><path class="pose-motion" d="M-65-19q-10-12 3-22m116 11q14-14 3-23m19 14q12-16 3-23" stroke="#fff7e6" stroke-width="2" fill="none"/>',
    cook:'<path d="M-77 20H73v10H-77Z" fill="var(--wood)" stroke="var(--edge)"/><path d="M5 1h37l-5 18H11Z" fill="#585e72" stroke="#3f4658"/><path d="M5 5H-8m50 0h12" stroke="#3f4658" stroke-width="3" stroke-linecap="round"/><path class="pose-motion" d="M16-5q-7-5 0-10t-1-10m11 20q8-7 1-12t1-10" stroke="#fff5dc" stroke-width="2" fill="none"/>',
    gaze:'<path d="M-63 21h126v12H-63zm7 13v40m37-40v40m38-40v40m37-40v40" fill="var(--cloth)" stroke="var(--edge)" stroke-width="1.5"/>',
    album:'<path d="m-31 13 30 5 31-5-4 22-27 6-27-6Z" fill="#b77e78" stroke="#6a5465"/><path d="m-28 14 27 5 27-5-3 16-24 5-24-5zm27 5v16" fill="#fff0d2" stroke="#9f7e70"/><path class="pose-motion" d="m0 19 19-9-4 16L0 34z" fill="#e8d1ad" stroke="#9f7e70"/>',
    watch:'<path d="M-18 10h23v9h-23z" fill="#333e59" rx="3"/><circle class="pose-motion" cx="-12" cy="14" r="1.5" fill="#f2ce95"/><path d="M43-63h89v53H43Z" fill="#3d4961" stroke="#313f53" stroke-width="2"/><path d="M50-57h75v41H50Z" fill="#a3b8bd"/><path d="m56-22 25-27 14 15 13-12 14 24z" fill="#d5c8a5"/><path d="M87-10v8m-18 0h35" class="art-line"/>',
    piano:'<path d="M-76 26H82v15H-76Z" fill="#49526e" stroke="#344361"/><path d="M-71 25H76v8H-71Z" fill="#fff1d9"/><path d="M-61 26v7m10-7v7m10-7v7m10-7v7m10-7v7m10-7v7m10-7v7m10-7v7m10-7v7m10-7v7m10-7v7m10-7v7m10-7v7m10-7v7M-64 42v21m133-21v21" class="art-line"/><path class="pose-motion" d="M43-16v-14l10-4v13m-10 5q-6-3-8 1 1 4 8-1m10-5q-6-3-8 1 1 4 8-1" stroke="#a37074" stroke-width="2" fill="none"/>',
    tidy:'<path d="M-25 23H35l-8 28H-17Z" fill="#d5b487" stroke="#8d7768"/><path d="M-21 29h51m-49 8h47m-44 8h41" class="art-line"/><path class="pose-motion" d="M-14 16 7 9l18 10-9 15-15-8-12 4z" fill="#f4d9bc" stroke="#aa8a84"/>',
  };
  const PLACEMENT = {still:[292,169,1.03],write:[284,164,1.14],bath:[289,160,1.11],cook:[279,151,.96],gaze:[274,151,1.04],
    album:[305,170,1.12],watch:[310,160,1.05],piano:[303,164,1.04],tidy:[301,167,1.09]};
  const PALETTES = {
    bedroom:['#e6d4c8','#c9aeb7','#f6e0b4','#f7d594','#cfabb8','#aaa6b4','#b98c86','#f4e0ce','#af9aa8','#797d99','#526765'],
    living:['#e5dec2','#bfc1a1','#f3e8ba','#f1ce8a','#c9c9a1','#a2b29b','#b58d70','#f2e8cd','#a6a783','#77765c','#6b846f'],
    kitchen:['#ece1c7','#cdb79a','#fae8b4','#f8cc87','#d8c69a','#bcc38e','#ba9172','#f4e6c8','#b0bf9c','#8a765e','#688873'],
    bath:['#d6e1d5','#acbeb7','#ecdfab','#f5d39c','#c7d1ac','#a7bdb3','#b1937b','#f1e9d5','#acc5b9','#637d77','#648f79'],
    balcony:['#e6dfc3','#b9ad9e','#e9c8ac','#f8d17c','#ceaeb0','#aaa9ad','#b58772','#f6e7cf','#b7b2a2','#7c7d83','#648375'],
    entry:['#e1d4c2','#b8a794','#ebd3af','#f7d299','#bfab9a','#aaa393','#c8a887','#f5e5cb','#acb6a0','#837161','#6b846e'],
    away:['#e3dcd0','#c0b2a6','#e6d8c0','#f1d7ac','#c9beb0','#abaeb0','#b8a58e','#eee2cf','#bcbaa9','#868078','#7d8977'],
    sleep:['#454b66','#383d56','#616a8e','#f5d297','#74799a','#555e83','#a28688','#d8c3bb','#727391','#aaa0ab','#6b7a8e'],
    unknown:['#e3dfd3','#d0cabc','#e7dfcc','#efdfb6','#d1ccba','#bdc2b5','#b8b29c','#eae4d6','#c7c6b1','#949084','#889588'],
  };
  function figure(pose, scene) {
    if (pose==='none') return '';
    if (pose==='sleep') {
      return `<path d="M186 216v-49q0-15 18-15h185q17 0 17 15v54Z" fill="var(--cloth)" stroke="var(--edge)"/><path d="M173 215h242v16H173Zm13 16v14m215-14v14" fill="var(--wood)" stroke="var(--edge)"/><path d="M203 194q-8-21 18-25h48q18 4 18 24z" fill="var(--paper-art)"/><g transform="translate(271 178) rotate(-63) scale(.62)"><g transform="translate(0 59)">${head(true)}</g></g><path d="M266 193q18-28 44-26 61-5 96 24v26H252Z" fill="var(--cloth)" stroke="var(--edge)"/><path d="M272 200q38-28 84-16m-90 21q50-20 84-16" class="art-thread"/>`;
    }
    const [x,y,k] = pose==='still' && scene==='kitchen' ? [282,149,.91] : (PLACEMENT[pose]||PLACEMENT.still);
    const turn = ({write:-7,cook:6,gaze:-17,album:9,watch:11,piano:7,tidy:12})[pose]||0;
    const tint = ({cook:'#7b938d',gaze:'#8b8398',album:'#84768b',piano:'#696f8f',tidy:'#8c7e83'})[pose]||'#6e7a95';
    const shape = pose==='bath' ? '' : torso(tint);
    return `<g transform="translate(${x} ${y}) scale(${k})"><ellipse cx="0" cy="49" rx="64" ry="10" fill="#3d394e" opacity=".16"/><g class="pose-body">${shape}
      <path d="${ARM[pose]||ARM.still}" fill="none" stroke="${pose==='bath'?'#edbfb0':tint}" stroke-width="12" stroke-linecap="round"/><g transform="rotate(${turn} 0 -44)">${head()}</g></g>${PROP[pose]||''}</g>`;
  }
const RENDERED = new WeakMap();
const ROOM_LABEL = new Map([['bedroom','卧室'],['sleep','卧室'],['living','客厅'],['kitchen','厨房'],['bathroom','浴室'],['entry','玄关'],['balcony','阳台']]);
function eligibleObjects(view, world) {
    if(!ROOM_LABEL.has(view.scene)||!world||world.presence?.at_home!==true||world.phase==='away')return {};
    const known=world.her_place || (world.apart!==true?world.place:null), objects=world.objects;
    if(!objects||objects.room!==known||known!==view.place||ROOM_LABEL.get(view.scene)!==known)return {};
    return {
      light:objects.light==='on'||objects.light==='off'?objects.light:'',
      curtain:objects.curtain==='open'||objects.curtain==='closed'?objects.curtain:'',
    };
}
export default function illustration(host, view, world) {
    const {pose,night}=view, scene=view.scene==='bathroom'?'bath':view.scene;
    const {light='',curtain=''}=eligibleObjects(view,world), stale=view.mode==='stale';
    const signature=`${scene}/${pose}/${night}/${light}/${curtain}/${stale}`;
    if(host.firstChild&&RENDERED.get(host)===signature)return;
    RENDERED.set(host,signature);
    const labels=document.getElementById('now-objects');
    const make=words=>{const span=document.createElement('span');span.textContent=(stale?'上次：':'')+words;return span;};
    labels.replaceChildren(
      ...(light?[make(light==='on'?'灯开着':'灯关着')]:[]),
      ...(curtain?[make(curtain==='open'?'窗帘打开':'窗帘拉上')]:[]),
    );
    labels.hidden=labels.childElementCount===0;
    const colors = [...(PALETTES[scene]||PALETTES.unknown)];
    if(night && scene!=='sleep'){
      colors.splice(2,4,'#585e81','#f7e1ab','#666887','#616d88');
      if(scene==='balcony'){
        colors[0]='#73738e';colors[1]='#8d8596';colors[9]='#a0a0ba';colors[10]='#9ca89b';
      }
    }
    const order = ['wall','floor','sky','sun','sky-far','sky-near','wood','paper-art','cloth','edge','leaf'];
    const id='fish-now-';
    // A single inline SVG for the focused sheet; no asset request, canvas, or per-frame DOM writes.
    host.innerHTML = `<svg viewBox="0 0 560 257" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false" data-light="${light}" data-curtain="${curtain}">
      <defs><linearGradient id="${id}wall" x2="100%" y2="100%"><stop stop-color="var(--wall)"/><stop offset="1" stop-color="var(--floor)"/></linearGradient>
      <pattern id="${id}paper" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M1 2h1m4 4h1" opacity=".15" stroke="var(--edge)" stroke-width=".8"/></pattern></defs>
      <rect width="560" height="257" fill="url(#${id}wall)"/><rect y="203" width="560" height="54" fill="var(--floor)"/>
      <path d="M0 233q150-20 276 0t284-6m-560 17q150-20 276 0t284-6" class="art-thread"/>${BACK[scene]||BACK.unknown}
      ${curtain&&(scene==='entry'||scene==='balcony')?CURTAIN_EDGE:''}${light?WALL_LAMP:''}
      ${figure(pose,scene)}<rect width="560" height="257" fill="url(#${id}paper)" pointer-events="none"/>
      <path d="M12 37V13h22m492 0h22v24M12 220v24h22m492 0h22v-24" class="art-corner"/></svg>`;
    const svg=host.firstElementChild;
    for(const [i,name] of order.entries())svg.style.setProperty('--'+name,colors[i]);
  }

function pinId(raw) {
  if(typeof raw!=='string'&&typeof raw!=='number')return null;
  const exact=String(raw), id=Number(exact);
  return /^[1-9]\d*$/.test(exact)&&Number.isSafeInteger(id)&&id<Number.MAX_SAFE_INTEGER&&String(id)===exact?id:null;
}

export function pinBoard(host, {active, token, pins, save, rows, unauthorized}) {
  let request=null, preview=null;
  const make=tag=>document.createElement(tag);
  const button=(words,run)=>{
    const node=make('button');node.type='button';node.textContent=words;node.onclick=run;return node;
  };
  const attached=id=>pins().some(p=>pinId(p.id)===id);
  const excerpt=parts=>{
    if(!Array.isArray(parts))return '';
    const words=parts.slice(0,8).filter(p=>['text','quote'].includes(p?.type)&&typeof p.text==='string').map(p=>p.text.trim()).filter(Boolean).join(' ');
    return [...words].slice(0,160).join('');
  };
  const storedText=()=>new Map(rows().map(row=>[pinId(row.dataset.id),[...(row.querySelector('.bubble')?.textContent.trim()||'')].slice(0,160).join('')]));
  function paint(id) {
    if(!active())return;
    const card=host.querySelector(`article[data-pin-id="${id}"]`);
    if(!card||card.dataset.loaded==='true')return;
    const body=card.querySelector('.v3-pin-body'),lookup=card.querySelector('.v3-pin-lookup');
    const recent=preview?.id===id?preview:null;
    body.textContent=recent?.text||'这条便签的正文尚未载入。';
    if(lookup){
      lookup.textContent=recent?.busy?'正在读取…':recent?.done?'再次查看原文':recent?'重试原文':'查看原文';
      lookup.setAttribute('aria-busy',String(Boolean(recent?.busy)));
    }
  }
  function show(id,text,{busy=false,done=false}={}) {
    const old=preview;
    preview={id,text,busy,done};
    if(old&&old.id!==id)paint(old.id);
    paint(id);
  }
  async function lookup(id) {
    if(!active()||!attached(id)||request?.id===id)return;
    if(!navigator.onLine){show(id,'离线，原文暂时不可用。');return;}
    request?.controller.abort();
    const attempt={id,controller:new AbortController()};
    request=attempt;show(id,'正在读取这条原文…',{busy:true});
    const valid=()=>request===attempt&&active()&&attached(id);
    try{
      const response=await fetch(`/api/history?before=${id+1}&limit=1`,{
        headers:{Authorization:'Bearer '+token},cache:'no-store',signal:attempt.controller.signal,
      });
      if(!valid())return;
      if(response.status===401){unauthorized();return;}
      if(!response.ok)throw Error();
      const data=await response.json();
      if(!valid())return;
      const result=Array.isArray(data.messages)&&data.messages.length===1?data.messages[0]:null;
      if(result?.id!==id){show(id,'这条原文暂时不可用。');return;}
      const words=excerpt(result.parts);
      show(id,words||'这条消息没有可显示的文字。',{done:true});
    }catch{
      if(valid())show(id,navigator.onLine?'这条原文暂时不可用。':'离线，原文暂时不可用。');
    }finally{
      if(request===attempt)request=null;
    }
  }
  function remove(previous,id) {
    if(!active())return;
    try{save(pins().filter(q=>q.id!==previous));}
    catch{if(id!==null)show(id,'暂时未能取消固定。');return;}
    if(id!==null&&request?.id===id){request.controller.abort();request=null;}
    if(id!==null&&preview?.id===id)preview=null;
    render();
  }
  function render() {
    if(!active())return;
    const known=storedText();
    host.replaceChildren();
    for(const p of pins()) {
      const id=pinId(p.id),el=make('article'),body=make('span'),actions=make('div');
      el.className='v3-note';el.tabIndex=0;body.className='v3-pin-body';body.setAttribute('aria-live','polite');
      actions.className='v3-pin-actions';
      if(id!==null)el.dataset.pinId=String(id);
      if(id!==null&&known.has(id)){el.dataset.loaded='true';body.textContent=known.get(id)||'这条消息没有可显示的文字。';}
      else{
        body.textContent='这条便签的正文尚未载入。';
        if(id!==null){const btn=button('查看原文',()=>lookup(id));btn.className='v3-pin-lookup';actions.append(btn);}
      }
      actions.append(button('取消固定',()=>remove(p.id,id)));
      el.append(body,actions);host.append(el);if(id!==null)paint(id);
      let x=Number(p.x)||0,y=Number(p.y)||0,prev=null;
      const pos=()=>{x=Math.max(-15,Math.min(60,x));y=Math.max(-25,Math.min(65,y));el.style.transform='translate('+x+'px,'+y+'px) rotate(-1deg)';};
      const done=()=>{if(active())try{save(pins().map(q=>q.id===p.id?{id:p.id,x,y}:q));}catch{}};
      pos();
      el.onpointerdown=e=>{if(e.target.closest('button'))return;prev=[e.clientX,e.clientY];el.setPointerCapture(e.pointerId);};
      el.onpointermove=e=>{if(prev){x+=e.clientX-prev[0];y+=e.clientY-prev[1];prev=[e.clientX,e.clientY];pos();}};
      el.onpointerup=el.onpointercancel=()=>{if(prev){prev=null;done();}};
      el.onkeydown=e=>{if(e.target!==el)return;const d={ArrowLeft:[-4,0],ArrowRight:[4,0],ArrowUp:[0,-4],ArrowDown:[0,4]}[e.key];if(d){e.preventDefault();x+=d[0];y+=d[1];pos();done();}};
    }
    if(!host.childNodes.length)host.textContent='还没有便签。打开一条已发送消息的操作菜单即可固定。';
  }
  return {
    render,
    close(){request?.controller.abort();request=null;preview=null;host.replaceChildren();},
    offline(){if(request){const id=request.id;request.controller.abort();request=null;show(id,'离线，原文暂时不可用。');}},
  };
}

export async function toWav(blob) {
  const context = new AudioContext();
  try {
    const audio = await context.decodeAudioData(await blob.arrayBuffer());
    const samples = audio.getChannelData(0);
    const wav = new DataView(new ArrayBuffer(44 + samples.length * 2));
    const label = (at, text) => [...text].forEach((letter, i) => wav.setUint8(at + i, letter.charCodeAt(0)));
    label(0, 'RIFF'); wav.setUint32(4, wav.byteLength - 8, true); label(8, 'WAVE'); label(12, 'fmt ');
    wav.setUint32(16, 16, true); wav.setUint16(20, 1, true); wav.setUint16(22, 1, true);
    wav.setUint32(24, audio.sampleRate, true); wav.setUint32(28, audio.sampleRate * 2, true);
    wav.setUint16(32, 2, true); wav.setUint16(34, 16, true); label(36, 'data');
    wav.setUint32(40, samples.length * 2, true);
    samples.forEach((sample, i) => wav.setInt16(44 + i * 2, Math.max(-1, Math.min(1, sample)) * 32767, true));
    return new File([wav.buffer], '语音.wav', {type: 'audio/wav'});
  } finally { await context.close(); }
}

// Pure composer decisions; no authenticated state, storage, or side effects.
export function draftShortcut(kind, value, raw, limit) {
  const trimmed=raw.trimStart(), command=/^[\/／]/.test(trimmed);
  let next;
  if(kind==='draw'){
    if(/^[\/／]画图(?:\s|$)/.test(trimmed))return {next:raw};
    if(command)return '草稿已有其他指令，未加画图前缀。';
    next='/画图 '+raw;
  }else if(kind==='sit'){
    const sit='（在沙发上坐下了）';
    if(command || raw.split('\n').some(line=>line.trim()===sit))return '草稿已有指令或同一动作，未更改。';
    next=raw+(raw&&!raw.endsWith('\n')?'\n':'')+sit;
  }else{
    if(raw!=='')return '草稿不是空的，原内容已保留。';
    next=kind==='pledge'?'/承诺':kind==='suggestion'&&typeof value==='string'&&!/^[\s]*[\/／]/.test(value)?value:'';
    if(!next)return '没有可以添加的内容。';
  }
  if(next.length>limit)return '草稿空间不足，原内容已保留。';
  return {next};
}

// Equivalent post-import draft apply; its caller owns the view and takes the
// draft revision before awaiting this already-lazy module.
export function applyDraftShortcut(kind,value,raw,rev){
  const failure=draftBlocked(kind)||(rev!==draftRevision||raw!==draft.value?'草稿已变化。':'');
  if(failure)return failure;
  const result=draftShortcut(kind,value,raw,draft.maxLength);
  if(typeof result==='string')return result;
  if(result.next!==raw){
    draft.value=result.next;draft.dispatchEvent(new Event('input',{bubbles:true}));
  }
  return '';
}

const AGENDA_STATES={active:'进行中',ready:'可开始',upcoming:'待开始',done:'已完成'};
const agendaRooms=new Set(['卧室','客厅','厨房','浴室','阳台','玄关']);
const agendaClock=new Intl.DateTimeFormat('zh-CN',{
  month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',hour12:false,timeZone:'Asia/Shanghai',
});

function presentAgenda(items) {
  if(!Array.isArray(items)||items.length>3)throw Error('agenda format');
  const seen=new Set();
  return items.map(item=>{
    if(!item||!Number.isSafeInteger(item.id)||item.id<1||seen.has(item.id)||
       typeof item.state!=='string'||!Object.hasOwn(AGENDA_STATES,item.state)||
       !['time','return'].includes(item.trigger))throw Error('agenda item');
    seen.add(item.id);
    const hasDue=typeof item.due==='number'&&item.due>=946684800&&item.due<=4102444800;
    if(!hasDue&&!(item.due===null&&item.trigger==='return'&&item.state==='upcoming'))throw Error('agenda due');
    const row=document.createElement('li'), head=document.createElement('div'), number=document.createElement('b'),
          phase=document.createElement('span'), details=document.createElement('small');
    row.className='agenda-row';row.dataset.state=item.state;
    number.textContent='#'+item.id;phase.textContent=AGENDA_STATES[item.state];
    details.textContent=(hasDue?'原定 '+agendaClock.format(new Date(item.due*1000)):'回家后，尚无固定时间')+
      (agendaRooms.has(item.room)?' · '+item.room:'');
    head.append(number,phase);row.append(head,details);
    return row;
  });
}

function mountAgenda(pane) {
  const list=document.getElementById('agenda-rows'), status=document.getElementById('agenda-status'),
        feedback=pane.querySelector('[data-draft-feedback]'), copy=document.getElementById('agenda-copy');
  let lease=null;
  function same(m) {
    return Boolean(m && m.epoch===identityEpoch && m.token===state.token &&
      m.token===localStorage.getItem('mobile_token') && m.device===(localStorage.getItem('mobile_device_id')||'') &&
      m.device===state.deviceId);
  }
  const visible=m=>m===lease&&pane.open&&m?.from.open&&!document.hidden&&same(m);
  const note=words=>{feedback.textContent=words;feedback.hidden=!words;};
  const scrub=()=>{list.replaceChildren();status.textContent='';note('');};

  function clear(close,restore=false) {
    const previous=lease;
    lease=null;previous?.controller.abort();
    scrub();
    if(close&&pane.open)pane.close();
    if(restore&&same(previous)&&previous.from.open)previous.trigger.focus({preventScroll:true});
  }
  async function open(trigger) {
    const from=trigger.closest('dialog');
    if(pane.open||!from?.open||!chatActive()||!state.token||!trigger.isConnected)return;
    const m={from,trigger,token:state.token,device:state.deviceId,epoch:identityEpoch,controller:new AbortController()};
    if(!same(m))return;
    lease=m;pane.showModal();
    if(!navigator.onLine){status.textContent='现在离线，暂不能读取约定。';return;}
    status.textContent='正在读取近期约定…';
    const current=()=>visible(m)&&!m.controller.signal.aborted;
    try{
      const response=await fetch('/api/agenda',{
        headers:{Authorization:'Bearer '+m.token},cache:'no-store',signal:m.controller.signal,
      });
      if(!current())return;
      if(response.status===401){document.dispatchEvent(new Event('fish-live-auth-lost'));return;}
      if(response.status===404){status.textContent='当前服务不支持在这里直接查看约定。可回到聊天使用 /承诺。';return;}
      if(response.status===429){status.textContent='读取太频繁，请稍后再打开。';return;}
      if(!response.ok)throw Error('agenda read');
      const body=await response.json();
      if(!current())return;
      const rows=presentAgenda(body.items);
      list.replaceChildren(...rows);
      status.textContent=rows.length?'':'目前没有可显示的近期约定。';
    }catch{
      if(current())status.textContent=navigator.onLine?'暂时无法读取约定。':'现在离线，暂不能读取约定。';
    }
  }

  for(const trigger of document.querySelectorAll('[data-agenda-entry]')) {
    trigger.disabled=false;
    trigger.onclick=()=>open(trigger);
  }
  document.getElementById('agenda-draft').onclick=async()=>{
    const m=lease;
    if(!visible(m))return;
    if(await runDraftAction('pledge','',pane) && same(m)){
      if(m.from.open)m.from.close();
      draft.focus({preventScroll:true});
    }
  };
  copy.onclick=async()=>{
    const m=lease;
    if(!visible(m))return;
    try{
      if(typeof navigator.clipboard?.writeText!=='function')throw Error();
      await navigator.clipboard.writeText('/承诺');
      if(visible(m))note('已复制 /承诺，还没有发送。');
    }catch{
      if(visible(m))note('无法复制。可以手动输入 /承诺。');
    }
  };
  pane.addEventListener('beforetoggle',e=>{
    if(e.newState==='closed'){lease?.controller.abort();scrub();}
  });
  pane.addEventListener('close',()=>{if(!pane.open)clear(false,true);});
  document.addEventListener('fish-unpair',()=>clear(true));
  document.addEventListener('fish-identity',()=>{if(lease&&!same(lease))clear(true);});
  window.addEventListener('storage',()=>{if(lease&&!same(lease))clear(true);});
  window.addEventListener('pagehide',()=>clear(true));
  document.addEventListener('visibilitychange',()=>{if(document.hidden)clear(true);});
  window.addEventListener('offline',()=>{
    if(!visible(lease))return;
    lease.controller.abort();list.replaceChildren();status.textContent='现在离线，暂不能读取约定。';
  });
}

const agendaPane=document.getElementById('v3-agenda');
if(agendaPane)mountAgenda(agendaPane);

export async function refreshMedia(frame,fileId,current) {
  if(!current())throw Error('身份已变更');
  if (!frame.id || !fileId) throw new Error('附件尚未保存。');
  const {messages: rows} = await api(`/api/history?before=${frame.id + 1}&limit=1`);
  if(!current())throw Error('身份已变更');
  const updated = rows[0]?.id === frame.id && rows[0].parts.find((p) => p.file_id === fileId);
  if (!updated) throw new Error('附件已无法读取。');
  return updated;
}

export async function notify(current) {
  if (!current() || !document.hidden || localStorage.getItem('mobile_notify') !== 'true' || !('Notification' in window) || Notification.permission !== 'granted') return;
  const registration = await navigator.serviceWorker?.getRegistration();
  if(current()&&document.hidden)await registration?.showNotification('移动助手', {body: '你收到了一条消息', icon: '/icons/icon-192.png'});
}

async function avatarFromFile(file) {
  if (!file.type.startsWith('image/') || file.type === 'image/svg+xml' || file.size > 20 * 1024 * 1024) {
    throw new Error('请选择 20 MB 以内的照片或图片。');
  }
  const image = new Image();
  const source = URL.createObjectURL(file);
  try {
    image.src = source;
    await image.decode();
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 256;
    const size = Math.min(image.naturalWidth, image.naturalHeight);
    canvas.getContext('2d').drawImage(image, (image.naturalWidth - size) / 2,
      (image.naturalHeight - size) / 2, size, size, 0, 0, 256, 256);
    return canvas.toDataURL('image/png');
  } finally {
    URL.revokeObjectURL(source);
  }
}

function userAvatarStatus(message) {
  const status = byId('user-avatar-status');
  status.textContent = message;
  status.hidden = !message;
}

const avatarPicker = byId('user-avatar-file');
const chooseAvatar = byId('choose-user-avatar');
const removeAvatar = byId('remove-user-avatar');
chooseAvatar.disabled=removeAvatar.disabled=false;
chooseAvatar.onclick = () => avatarPicker.click();
avatarPicker.onchange = async () => {
  const file = avatarPicker.files[0];
  avatarPicker.value = '';
  if (!file) return;
  chooseAvatar.disabled = removeAvatar.disabled = true;
  userAvatarStatus('');
  try {
    const avatar=await avatarFromFile(file);
    localStorage.setItem(avatarKey, avatar);
    userAvatar = avatar;
    refreshUserAvatar();
    userAvatarStatus('头像已更新。');
  } catch (error) {
    userAvatarStatus(error.name === 'QuotaExceededError' ? '本机空间不足，头像未保存。' :
      error.name === 'Error' ? error.message : '这张图片读不出来，请换一张。');
  } finally {
    chooseAvatar.disabled = removeAvatar.disabled = false;
  }
};
removeAvatar.onclick = () => {
  localStorage.removeItem(avatarKey);
  userAvatar = '';
  refreshUserAvatar();
  userAvatarStatus('头像已移除。');
};

/* The shared draft stays a plain legacy string. A newer tab's own backup is session-local. */
export const draftVault=byId('draft-choices')?(()=>{
  const readShared=()=>localValue(draftKey);
  const draftDialog=byId('draft-choices'), review=byId('draft-review');
  const useShared=byId('draft-use-shared'), promote=byId('draft-promote');
  const canResolve=()=>ownsProfile()&&state.authenticated&&!state.superseded&&!document.hidden&&!composerSave&&!draftComposing;
  const stateMatches=(stamp)=>sameProfile(stamp,draftStamp())&&ownsProfile();
  let conflicted=false, sharedError=false, inFlight=false, queued=null, viewed=null, sharedRevision=0;

  function renderDraftStatus() {
    const strip=byId('draft-branch'), note=byId('draft-branch-status');
    if(!state.token){strip.hidden=true;return;}
    const shared=readShared(), hasOther=typeof shared!=='undefined' && draft.value!==(shared??'');
    const risk=!branchSaved && (shared===undefined||hasOther);
    note.textContent=risk?'本窗草稿暂存内存，刷新可能丢失。':
      !ownsProfile()||!hasDraftLock()||sharedError||shared===undefined?'共享草稿暂不可用，只保留本窗口。':
      state.superseded?'另一窗口在线，当前输入只保留在本窗口。':
      conflicted?'两个草稿分别保留，比较后可以选择。':'';
    strip.hidden=!note.textContent;
    review.hidden=strip.hidden||!ownsProfile()||shared===undefined||!(conflicted||state.superseded||risk||(!hasDraftLock()&&hasOther));
    useShared.disabled=promote.disabled=!canResolve()||!hasDraftLock()||shared===undefined;
  }

  function prepComparison(message='') {
    const actual=readShared();
    viewed={shared:actual,current:draft.value,stamp:draftStamp(),sharedRevision};
    byId('draft-own-text').textContent=viewed.current||'（空草稿）';
    byId('draft-shared-text').textContent=actual===undefined?'（暂时读取不到）':actual||'（空草稿）';
    byId('draft-choices-status').textContent=message||
      (state.superseded?'当前只能比较；在此窗口重新接管后才能选择。':
        '可替换本窗或共享草稿，不会发送消息。');
    renderDraftStatus();
  }

  review.onclick=()=>{
    if(!ownsProfile()||draftDialog.open)return;
    prepComparison();
    draftDialog.showModal();
  };
  byId('draft-keep').onclick=()=>draftDialog.close();
  function forgetComparison(){
    viewed=null;
    byId('draft-own-text').textContent='';
    byId('draft-shared-text').textContent='';
    byId('draft-choices-status').textContent='';
  }
  draftDialog.addEventListener('close',()=>{
    forgetComparison();
    if(ownsProfile()&&!byId('footer').hidden)(review.hidden?draft:review).focus({preventScroll:true});
  });

  async function settleDraft(keepOwn) {
    const shown=viewed;
    if(!shown||!canResolve()||!hasDraftLock())return;
    try{
      await withDraftLock(()=>{
        if(!draftDialog.open||shown!==viewed||!canResolve())return;
        const current=readShared();
        if(!stateMatches(shown.stamp)||shown.current!==draft.value||viewed.sharedRevision!==sharedRevision||current!==shown.shared||current===undefined){
          prepComparison('草稿已变化。这里是最新两份，请重新选择。');
          return;
        }
        if(keepOwn){
          localStorage.setItem(draftKey,shown.current);
          baseDraft=shown.current;
        }else{
          baseDraft=current;
          replaceDraft(current??'');
        }
        holdBranch(keepOwn?shown.current:(current??''));
        sharedError=conflicted=false;
        renderDraftStatus();
        draftDialog.close();
      });
    }catch{
      sharedError=true;renderDraftStatus();
      byId('draft-choices-status').textContent='无法调整共享草稿。原文没有改动。';
    }
  }
  useShared.onclick=()=>settleDraft(false);
  promote.onclick=()=>settleDraft(true);

  function freshShared(external=false) {
    if(!ownsProfile())return;
    if(external)sharedRevision++;
    const actual=readShared();
    if(actual!==undefined && actual!==baseDraft){
      if((actual??'')!==draft.value)conflicted=true;
      else if(!conflicted)baseDraft=actual;
    }
    renderDraftStatus();
  }

  async function runDraftWrites(){
    inFlight=true;
    try{
      while(queued){
        const task=queued;queued=null;
        if(!hasDraftLock()){renderDraftStatus();continue;}
        try{
          await withDraftLock(()=>{
            if(!stateMatches(task.stamp)||state.superseded||conflicted)return;
            const actual=readShared();
            if(actual===undefined){sharedError=true;return;}
            if(actual!==baseDraft){freshShared();return;}
            if(task.submitted!==undefined){
              if(actual!==task.submitted){
                if(actual)conflicted=true;
                return;
              }
              localStorage.removeItem(draftKey);
              baseDraft=null;
            }else{
              const value=draft.value;
              if(value!==actual){
                localStorage.setItem(draftKey,value);
                baseDraft=value;
              }
            }
            sharedError=false;
          });
        }catch{sharedError=true;}
        renderDraftStatus();
      }
    }finally{inFlight=false;}
  }

  function changeSharedProfile(expected,next,locked){
    if(expected.includes(undefined)||!sameProfile(expected,storedProfile()))throw Error('配对已在别的窗口变化，请刷新页面。');
    const old=readShared();
    if(old===undefined)throw Error('浏览器存储不可用。请检查存储设置。');
    if(!locked&&old!==null)throw Error('无法安全清除上一个配对的草稿。请启用同源锁，或清除此网站的数据后再配对。');
    // The prior text belongs to the verified departing profile only. Leave the legacy
    // key inaccessible if this browser cannot acquire the same lock.
    if(locked&&old!==null)localStorage.removeItem(draftKey);
    try{
      profileKeys.forEach((key,i)=>localStorage.setItem(key,next[i]));
    }catch(error){
      // Do not leave a half-published identity. Restore the prior text when possible.
      try{
        profileKeys.forEach((key,i)=>expected[i]?localStorage.setItem(key,expected[i]):localStorage.removeItem(key));
        if(locked&&old!==null&&readShared()===null)localStorage.setItem(draftKey,old);
      }catch{}
      throw error;
    }
    try{forgetProfilePrefs(expected[1]);}catch{}
  }

  const controller={
    restored(){conflicted=true;renderDraftStatus();},
    changed:freshShared,
    limited:renderDraftStatus,
    displaced(){freshShared();},
    save(stamp,submitted){
      if(!stateMatches(stamp))return;
      if(state.superseded){conflicted=true;renderDraftStatus();return;}
      queued={stamp,submitted};
      if(!inFlight)runDraftWrites();
    },
    checkPair(expected) {
      if(!sameProfile(expected,storedProfile()))throw Error('另一个窗口更新了配对，请刷新页面。');
      const old=readShared();
      if(expected.includes(undefined)||old===undefined || !hasDraftLock()&&old!==null)throw Error('无法安全读取或清除旧草稿；请检查浏览器存储设置后再配对。');
    },
    async restoreOwner(expected) {
      if(!hasDraftLock())throw Error('No Web Lock for legacy owner restore');
      return withDraftLock(()=>{
        const stored=storedProfile();
        if(expected[0]!==stored[0]||expected[1]!==stored[1])throw Error('Profile changed');
        if(stored[2])return stored[2];
        const id=crypto.randomUUID();
        localStorage.setItem(profileKeys[2],id);
        return id;
      });
    },
    async switchProfile(expected,next) {
      if(hasDraftLock())return withDraftLock(()=>changeSharedProfile(expected,next,true));
      return changeSharedProfile(expected,next,false);
    },
    async clearCurrent(stamp,raw){
      const allowed=()=>stateMatches(stamp)&&draft.value===raw;
      if(!allowed())return false;
      if(hasDraftLock()){
        await withDraftLock(()=>{
          if(!allowed()||state.superseded||conflicted)return;
          const actual=readShared();
          if(actual===baseDraft&&actual===raw){localStorage.removeItem(draftKey);baseDraft=null;}
        });
      }
      if(!allowed())return false;
      replaceDraft('');holdBranch('');
      return true;
    },
  };
  document.addEventListener('fish-unpair',()=>{
    queued=null;conflicted=sharedError=false;sharedRevision++;
    forgetComparison();byId('draft-branch').hidden=true;
  });

  return controller;
})():null;

function settingsNote(text) {
  byId('settings-note').textContent = text;
  byId('settings-note').hidden = !text;
}

function syncChoices() {
  for(const input of settings.querySelectorAll('input[name="theme"],input[name="font-size"]')){
    const theme=input.name==='theme',key=theme?'mobile_theme':'mobile_font',fallback=theme?'auto':'normal';
    input.checked=input.value===(localValue(key)||fallback);
    input.onchange=()=>{
      if(!input.checked)return;
      (theme?applyTheme:applyFont)(input.value);localStorage.setItem(key,input.value);
    };
  }
}
export function openMobileSettings() {
  syncChoices();
  byId('server-url').value = location.origin;
  byId('settings-token').value = '';
  byId('notifications').checked = localValue('mobile_notify') === 'true';
  settingsNote('');
  settings.showModal();
  settings.focus();
}
// An already open v20 shell may ask this origin for a lazy asset after the worker
// switches. Do not start v21-only listeners or replace old settings handlers there.
if (draftVault) {
  settings.addEventListener('click',(event)=>{if(event.target===settings)settings.close();});
  byId('open-server').onclick=()=>{
    try{
      const server=new URL(byId('server-url').value);
      if(server.protocol!=='https:'&&!['localhost','127.0.0.1'].includes(server.hostname))throw Error();
      location.assign(server.origin);
    }catch{settingsNote('请输入有效的 HTTPS 地址。');}
  };
  byId('save-token').onclick=async()=>{
    const token=byId('settings-token').value.trim();
    if(!/^[A-Za-z0-9_-]{43}$/.test(token)){settingsNote('请输入配对时获得的有效令牌。');return;}
    try{await setIdentity(token,'',state.token?profile():storedProfile());settings.close();}
    catch(error){settingsNote(error.message);}
  };
  byId('notifications').onchange=async(event)=>{
    const input=event.target;
    if(input.checked){
      const granted='Notification' in window&&await Notification.requestPermission()==='granted';
      input.checked=granted;
      settingsNote(granted?'页面开着时，她的主动消息会弹一条通知。':'浏览器没给通知权限。');
    }
    localStorage.setItem('mobile_notify',input.checked);
  };
  byId('clear-cache').onclick=async()=>{
    if(!confirm('清除本窗口草稿和此配对的待发消息？不会覆盖另一个窗口的草稿。'))return;
    const owner=profile(), stamp=draftStamp(), raw=draft.value;
    try{
      if(!await draftVault.clearCurrent(stamp,raw))return;
      resetConnectionAndClose();
      await removeOutbox(owner[2]);
      if(!ownsProfile()||!sameProfile(owner,profile()))return;
      if(typeof forgetReading==='function')forgetReading();
      else localStorage.removeItem('mobile_scroll_anchor');
      if('caches' in window){
        const registration=await navigator.serviceWorker?.getRegistration();
        if(!ownsProfile()||!sameProfile(owner,profile()))return;
        await registration?.unregister();
        await Promise.all((await caches.keys()).filter(k=>k.startsWith('astrbot-study-shell-')).map(k=>caches.delete(k)));
      }
      if(ownsProfile()&&sameProfile(owner,profile()))location.reload();
    }catch{settingsNote('本地缓存暂时清不掉，稍后再试。');connect();}
  };
  byId('revoke').onclick=async()=>{
    if(!confirm('解除这台手机的配对？'))return;
    const owner=profile();
    const current=()=>ownsProfile()&&sameProfile(owner,profile());
    cancelMic();
    try{
      if(!current())return;
      const id=state.deviceId||(await api('/api/devices')).devices.find(row=>!row.revoked_at)?.id;
      if(!current())return;
      if(id)await api(`/api/devices/${id}`,{method:'DELETE'});
      if(current())authLost();
      settings.close();
    }catch(error){if(current())settingsNote(error.message);}
  };
}

function searchSnippet(text, at, length) {
  let from=Math.max(0,at-36), to=Math.min(text.length,at+length+63);
  const split=(i)=>i>0 && text.charCodeAt(i)>=0xdc00 && text.charCodeAt(i)<=0xdfff &&
    text.charCodeAt(i-1)>=0xd800 && text.charCodeAt(i-1)<=0xdbff;
  if(split(from))from--;
  if(split(to))to++;
  return (from?'…':'')+text.slice(from,to)+(to<text.length?'…':'');
}

function loadedSearchRow(id, row=state.rows.get(id)) {
  return Number.isSafeInteger(id)&&id>0&&row?.isConnected&&row.parentNode===messages&&
    row.dataset.id===String(id)&&!row.hidden&&row.matches('article:not(.pending,.streaming)') ? row : null;
}

function visibleTextChunks(row) {
  return row ? [...row.querySelectorAll(':scope > .bubble > [data-search-text]')]
    .filter(part=>!part.hidden&&part.getClientRects().length&&getComputedStyle(part).visibility==='visible') : [];
}

function loadedMatches(query) {
  // Every special character is escaped; the query is a literal substring, not a regular expression.
  const literal=Array.from(query,c=>'\\^$.*+?()[]{}|'.includes(c)?'\\'+c:c).join('');
  const find=new RegExp(literal,'iu'), list=[];
  let loaded=0,scanned=0,hits=0;
  for(const [id,row] of [...state.rows].sort((a,b)=>b[0]-a[0])){
    const chunks=visibleTextChunks(loadedSearchRow(id,row));
    if(!chunks.length)continue;
    loaded++;
    if(scanned>=500)continue;
    scanned++;
    for(const chunk of chunks){
      const text=chunk.innerText, hit=find.exec(text);
      if(!hit)continue;
      hits++;
      if(list.length<20){
        const at=Number(row.dataset.ts);
        list.push({id,row,person:row.classList.contains('user')?'你':'她',
          when:Number.isFinite(at)&&at>0&&at<8.64e12?dividerText(at):'', text:searchSnippet(text,hit.index,hit[0].length)});
      }
      break;
    }
  }
  return {loaded,scanned,hits,list};
}

let openSearch;
export function openChatSearch(epoch) {
  if(epoch!==identityEpoch||!chatActive()||!ownsProfile())return;
  if(!state.historyReady){banner('先加载聊天记录，再搜索。');return;}
  if(!openSearch)openSearch=mountChatSearch();
  openSearch();
}

function watchSearchViewport(pane, own) {
  const properties=['--search-vv-x','--search-vv-y','--search-vv-w','--search-vv-h'];
  let viewport=null, frame=0, scrolled=false, applied=null;
  function scrollWatch(on){
    if(scrolled===on)return;
    if(on)viewport.addEventListener('scroll',schedule);
    else viewport?.removeEventListener('scroll',schedule);
    scrolled=on;
  }
  function clearGeometry(){
    scrollWatch(false);
    if(!applied)return;
    pane.classList.remove('search-zoom','search-zoom-tight','search-zoom-short');
    for(const name of properties)pane.style.removeProperty(name);
    applied=null;
  }
  function stop(){
    if(frame){cancelAnimationFrame(frame);frame=0;}
    clearGeometry();
    viewport?.removeEventListener('resize',schedule);
    viewport=null;
  }
  function paint(){
    frame=0;
    if(!viewport||!own()){stop();return;}
    const {scale,offsetLeft:x,offsetTop:y,width:w,height:h}=viewport;
    if(![scale,x,y,w,h].every(Number.isFinite)||scale<=1.0001||x<0||y<0||w<=0||h<=0){
      clearGeometry();return;
    }
    const next=[x,y,w,h];
    scrollWatch(true);
    if(applied&&next.every((value,i)=>value===applied[i]))return;
    applied=next;
    for(let i=0;i<properties.length;i++)pane.style.setProperty(properties[i],next[i]+'px');
    pane.classList.toggle('search-zoom-tight',w<244);
    pane.classList.toggle('search-zoom-short',h<170);
    pane.classList.add('search-zoom');
  }
  function schedule(){if(!frame)frame=requestAnimationFrame(paint);}
  return {
    start(){
      if(!pane.hasAttribute('data-viewport-layout')||!own()||!window.visualViewport)return;
      stop();viewport=window.visualViewport;
      viewport.addEventListener('resize',schedule);
      paint();
    },
    stop,
  };
}

function mountChatSearch() {
  const pane=byId('chat-search'), trigger=byId('chat-search-open');
  const status=byId('chat-search-status'), field=byId('chat-search-query'), results=byId('chat-search-results');
  const body=byId('chat-search-body'), listView=byId('chat-search-list-view'), preview=byId('chat-search-preview');
  const back=byId('chat-search-preview-back'), previewText=byId('chat-search-preview-text');
  const caption=byId('chat-search-preview-caption'), note=byId('chat-search-preview-note'), title=byId('chat-search-title');
  const canPreview=Boolean(body&&listView&&preview&&back&&previewText&&caption&&note);
  let lease=null, composing=false, selected=null;
  const valid=()=>pane.open&&lease?.epoch===identityEpoch&&ownsProfile()&&chatActive();
  const zoom=watchSearchViewport(pane,valid);
  function previewNote(text='', anchor=null){
    if(!note||!listView)return;
    if(anchor&&results.contains(anchor))anchor.after(note);
    else listView.append(note);
    note.hidden=!text;note.textContent=text;
  }
  function resetPreview(){
    selected=null;observer.disconnect();
    if(!canPreview)return;
    preview.hidden=true;listView.hidden=false;
    previewText.replaceChildren();caption.textContent='';title.textContent='找聊天文字';
  }
  function scrub(){
    resetPreview();previewNote();
    field.value='';status.textContent='';results.replaceChildren();composing=false;
  }
  function viewSource(result){
    const live=loadedSearchRow(result.id);
    return live===result.row?visibleTextChunks(live):[];
  }
  function returnToList(unavailable=false){
    if(!selected)return;
    const previous=selected;
    resetPreview();
    previewNote(unavailable?'这条正文已变化或不在本窗口；请重新打开。':'', unavailable?previous.button:null);
    if(!valid()||previous.lease!==lease)return;
    if(results.contains(previous.button))previous.button.focus({preventScroll:true});
    else field.focus({preventScroll:true});
    body.scrollTop=previous.scroll;
  }
  const observer=new MutationObserver(()=>{
    if(!selected)return;
    if(!valid()||selected.lease!==lease){lose();return;}
    const source=viewSource(selected.result), shown=[...previewText.children];
    if(source.length!==shown.length||source.some((part,i)=>part.innerText!==shown[i].textContent))returnToList(true);
  });
  function showFull(result,button,owned,label){
    if(!canPreview||!valid()||owned!==lease||selected||composing||!results.contains(button))return;
    const texts=viewSource(result).map(part=>part.innerText);
    if(!texts.some(text=>text.trim())){
      previewNote('这条正文现在不在本窗口的已加载消息中。',button);
      return;
    }
    selected={lease:owned,result,button,scroll:body.scrollTop};
    previewNote();caption.textContent=label;
    for(const text of texts){
      const chunk=document.createElement('p');chunk.textContent=text;previewText.append(chunk);
    }
    listView.hidden=true;preview.hidden=false;title.textContent='消息全文';
    back.focus({preventScroll:true});body.scrollTop=0;
    observer.observe(messages,{childList:true});
    observer.observe(result.row,{childList:true,subtree:true,attributes:true,
      attributeFilter:['class','style','hidden','data-id','data-search-text']});
  }
  if(back)back.onclick=()=>returnToList();
  function hide(){
    zoom.stop();scrub();if(pane.open)pane.close();
  }
  function lose(){
    lease=null;hide();
  }
  field.addEventListener('compositionstart',()=>{composing=true;});
  field.addEventListener('compositionend',()=>{composing=false;});
  function cancelSearch(){
    if(selected)returnToList();else hide();
  }
  pane.addEventListener('keydown',e=>{
    if(e.key==='Escape'&&!e.isComposing&&!composing&&e.keyCode!==229){
      e.preventDefault();cancelSearch();
    }else if(e.target===field&&e.key==='Enter'&&(e.isComposing||composing||e.keyCode===229))e.preventDefault();
  });
  pane.addEventListener('cancel',e=>{
    e.preventDefault();
    if(!composing)cancelSearch();
  });
  byId('chat-search-form').onsubmit=(event)=>{
    event.preventDefault();
    if(!valid()||composing||selected)return;
    previewNote();results.replaceChildren();
    const query=field.value.trim();
    if(!query||query.length>field.maxLength){status.textContent='请填写 1 到 120 字的关键词。';return;}
    const {loaded,scanned,hits,list}=loadedMatches(query);
    const reach=loaded>scanned?`在 ${loaded} 条已加载消息正文中查了最近 ${scanned} 条`:`已查 ${scanned} 条已加载消息正文`;
    status.textContent=`${reach}，找到 ${hits} 条${hits>20?'，显示最近 20 条':''}。`;
    for(const result of list){
      const item=document.createElement('li'), caption=document.createElement('small'), excerpt=document.createElement('p');
      caption.textContent=[result.person,result.when].filter(Boolean).join(' · ');
      excerpt.textContent=result.text;item.append(caption,excerpt);
      if(canPreview){
        const button=document.createElement('button'), owned=lease;
        button.type='button';button.className='btn btn-quiet search-preview-open';
        button.dataset.searchPreview='';
        button.textContent='查看全文';
        button.onclick=()=>showFull(result,button,owned,caption.textContent);
        item.append(button);
      }
      results.append(item);
    }
  };
  pane.addEventListener('beforetoggle',e=>{if(e.newState==='closed'){zoom.stop();scrub();}});
  pane.addEventListener('close',()=>{
    if(pane.open)return;
    const previous=lease;lease=null;zoom.stop();scrub();
    if(previous?.epoch!==identityEpoch||!ownsProfile()||!chatActive()||trigger.hidden)return;
    moveToPosition(previous.position);rememberPosition();updateLatest();
    trigger.focus({preventScroll:true});
  });
  document.addEventListener('fish-unpair',lose);
  window.addEventListener('pagehide',lose);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)lose();});
  return ()=>{
    if(pane.open)return;
    lease={epoch:identityEpoch,position:readPosition()};
    scrub();pane.showModal();zoom.start();
    updateLatest();
    field.focus({preventScroll:true});
  };
}

/* This is the browser upload route allowlist, not the broader internal media table.
   Do not relabel files: content decoding and final size limits remain server-side. */
const UPLOAD_EXTENSIONS=new Map([
  ['image/jpeg',['jpg','jpeg']],['image/png',['png']],
  ['image/webp',['webp']],['image/gif',['gif']],
  ['audio/mpeg',['mp3']],['audio/mp4',['m4a','mp4']],['audio/x-m4a',['m4a','mp4']],
  ['audio/wav',['wav']],['audio/x-wav',['wav']],['audio/wave',['wav']],
]);

export function selectUploadFiles(files){
  const accepted=[];
  let untyped=0, unsupported=0, empty=0, heic=0;
  for(const file of files){
    const mime=file.type.split(';',1)[0].trim().toLowerCase();
    const dot=file.name.lastIndexOf('.');
    if(!mime){untyped++;continue;}
    if(/^image\/(?:heic|heif)(?:-sequence)?$/.test(mime)){heic++;continue;}
    if(!file.size){empty++;continue;}
    if(dot<=0||file.name.includes('/')||file.name.includes('\\')||[...file.name].length>255||
       !UPLOAD_EXTENSIONS.get(mime)?.includes(file.name.slice(dot+1).toLowerCase())){
      unsupported++;continue;
    }
    accepted.push(file);
  }
  const remaining=Math.max(0,5-state.attachments.length);
  if(remaining&&accepted.length)addFiles(accepted);
  const notices=[];
  if(untyped)notices.push('系统未提供文件格式，请重新导出为 JPEG、PNG 或受支持的音频');
  if(heic)notices.push('HEIC 或 HEIF 照片未添加，请导出为 JPEG 或 PNG');
  if(unsupported)notices.push('文件格式或扩展名不受支持，请换成 JPEG、PNG、WebP、GIF、MP3、M4A 或 WAV');
  if(empty)notices.push('空文件未添加');
  if(accepted.length>remaining)notices.push('一条消息最多五个附件');
  if(notices.length)banner(notices.join('；')+'。','error');
}

const uploadRejections=new Map([
  [413,'附件太大，未发送。正文和附件仍保留，请换小一点的文件另发。'],
  [415,'附件格式或内容不受支持，未发送。正文和附件仍保留，请换成受支持的文件另发。'],
]);
const stoppedUpload=row=>uploadRejections.has(row?.uploadStop);

/* IndexedDB remains the only queue. BroadcastChannel has no row payload and cannot send. */
const queueId=(id)=>typeof id==='string'&&/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(id);
const queueSort=(a,b)=>a.created-b.created||a.id.localeCompare(b.id);

export function sharedOutbox(){
  const epoch=identityEpoch, owner=queueOwner;
  const owned=()=>epoch===identityEpoch&&owner===queueOwner&&ownsProfile();
  const belongs=(row,id)=>row?.owner===owner&&row.id===id&&queueId(id);
  const usable=(row)=>typeof row?.text==='string'&&Number.isFinite(row.created)&&
    Array.isArray(row.files)&&row.files.length<=5&&row.files.every(file=>file instanceof File);
  const canFlush=(ws)=>owned()&&state.authenticated&&state.synced&&!state.superseded&&
    ws?.readyState===WebSocket.OPEN&&Boolean(socketLife(ws));
  let refreshing=false;
  let applied=-1;
  let recovering=null;

  const recoverable=row=>usable(row)&&stoppedUpload(row)&&typeof row.error==='string'&&row.error&&
    row.files.length>0&&row.text.length<=draft.maxLength&&row.text.trim()&&!row.text.includes('\r');

  function recoveryBlock(){
    if(draft.value!=='')return '草稿不是空的，没有覆盖。';
    if(state.attachments.length)return '草稿里已有附件，没有填入正文。';
    if(composerSave||fileCheck||draftComposing||mic||micPermission)return '正在编辑或处理附件，没有填入正文。';
    return '';
  }

  async function recoverDraftText(id,node,button){
    const visible=()=>owned()&&chatActive()&&!document.querySelector('dialog[open]');
    const attached=()=>node.isConnected&&button.isConnected&&state.pending.get(id)?.node===node;
    if(!visible()||!attached()||!queueId(id)||queueConfirmed.has(id)||recovering)return;
    const blocked=recoveryBlock();
    if(blocked){banner(blocked);return;}

    const lease=recovering={revision:draftRevision,view:draftLife};
    const current=()=>visible()&&attached()&&!queueConfirmed.has(id)&&recovering===lease&&
      draftRevision===lease.revision&&draftLife===lease.view&&!recoveryBlock();
    button.setAttribute('aria-busy','true');
    let used=false;
    try{
      await outbox('readonly',store=>{
        let closed=false;
        const end=()=>{closed=true;};
        store.transaction.addEventListener('complete',end,{once:true});
        store.transaction.addEventListener('abort',end,{once:true});
        if(!current())return;
        const read=store.get(id);
        read.onsuccess=()=>{
          const row=read.result;
          if(closed||!current()||!belongs(row,id)||!recoverable(row))return;
          // Apply within the exact read event while the store still holds the
          // transaction; there is no stale data to reuse after that turn.
          draft.value=row.text;
          if(draft.value!==row.text){draft.value='';return;}
          used=true;
          draft.dispatchEvent(new Event('input',{bubbles:true}));
          if(visible()&&attached()){
            draft.focus({preventScroll:true});
            banner('只取回了正文，未发送。附件未带入，原失败记录不变。');
          }
        };
        return read;
      });
      if(!used&&visible()&&attached()&&draftLife===lease.view&&!queueConfirmed.has(id))
        banner(recoveryBlock()||'没有填入正文，旧记录或草稿已变化。');
    }catch{
      if(visible()&&attached()&&draftLife===lease.view)banner('暂时读不到这条待发记录。','error');
    }finally{
      if(recovering===lease)recovering=null;
      button.removeAttribute('aria-busy');
    }
  }

  function offerRecovery(row){
    if(!recoverable(row))return;
    const id=row.id, node=state.pending.get(id)?.node;
    const small=node?.querySelector(':scope > small');
    if(!small)return;
    small.classList.add('draft-buttons');
    const button=document.createElement('button');
    button.type='button';
    button.dataset.recoverText=id;
    button.textContent='把正文填入空草稿';
    button.onclick=()=>recoverDraftText(id,node,button);
    small.append(button);
  }

  async function readRows(){
    const items=[];
    let deleted=false;
    await outbox('readwrite',store=>{
      const request=store.openCursor();
      request.onsuccess=()=>{
        const cursor=request.result;
        if(!cursor||!owned())return;
        let row=cursor.value;
        const id=cursor.primaryKey;
        if(epoch===0&&legacyQueueOwner&&row&&!row.owner&&row.id===id&&queueId(id)){
          row={...row,owner};cursor.update(row);
        }
        if(belongs(row,id)){
          if(queueConfirmed.has(id)){cursor.delete();deleted=true;}
          else if(usable(row))items.push(row);
        }
        cursor.continue();
      };
      return request;
    });
    if(owned()&&deleted)announceQueue();
    return items.sort(queueSort);
  }

  async function withRow(id,current,update){
    if(!queueId(id)||!current())return;
    let result, fault;
    try{
      await outbox('readwrite',store=>{
        const request=store.get(id);
        request.onsuccess=()=>{
          if(!current()||queueConfirmed.has(id)||!belongs(request.result,id))return;
          try{result=update(request.result,store);}
          catch(error){fault=error;store.transaction.abort();}
        };
        return request;
      });
    }catch(error){throw fault??error??new Error('待发操作中止。');}
    return result;
  }

  function render(rows){
    const prior=chatActive()?readPosition():null;
    const present=new Set(rows.map(row=>row.id));
    let changed=false;
    for(const [id,{node}] of state.pending){
      if(!present.has(id)){node.remove();state.pending.delete(id);changed=true;}
    }
    for(const row of rows){
      const existing=state.pending.get(row.id), item=existing?.item;
      const same=Array.isArray(item?.files)&&item.owner===row.owner&&item.text===row.text&&item.error===row.error&&
        item.uploadStop===row.uploadStop&&item.files.length===row.files.length&&item.files.every((f,i)=>f.name===row.files[i].name);
      if(same)existing.item=row;
      else{renderPending(row,true);offerRecovery(row);changed=true;}
    }
    if(!changed)return;
    syncDividers();
    byId('empty').hidden=Boolean(state.rows.size||state.pending.size||state.streams.size);
    if(prior){moveToPosition(prior);rememberPosition();}
    updateLatest();
  }

  async function failed(ws,ticket,message,retry,uploadStop){
    const current=()=>canFlush(ws)&&state.sending===ticket;
    if(!current())return;
    try{
      const present=await withRow(ticket.id,current,(row,store)=>{
        if(stoppedUpload(row))return false;
        if(!retry){
          row.error=message;
          if(uploadRejections.has(uploadStop))row.uploadStop=uploadStop;
          store.put(row);
        }
        return true;
      });
      if(!current())return;
      state.sending=null;
      if(present&&retry){
        banner(message);
        clearTimeout(state.retryTimer);
        state.retryTimer=setTimeout(()=>{
          if(canFlush(ws)){state.retryTimer=0;wakeQueue();}
        },15000);
      }
      wakeQueue(Boolean(present&&!retry));
    }catch{
      if(!current())return;
      state.sending=null;
      // Do not spin on storage failure; the next ordinary sync/focus/change can retry.
      banner('本机待发暂时无法更新。','error');
    }
  }

  async function deliver(ws,ticket){
    const current=()=>canFlush(ws)&&state.sending===ticket;
    let sent=false;
    try{
      while(current()){
        const row=await withRow(ticket.id,current,item=>usable(item)&&!item.error&&!stoppedUpload(item)?item:null);
        if(!row||!current())return;
        const uploads=row.uploaded??[];
        if(!Array.isArray(uploads)||uploads.length>row.files.length)throw Error('无法读取待发的附件状态。');
        if(uploads.length===row.files.length)break;
        const index=uploads.length, file=row.files[index], data=new FormData();
        data.append('file',file,file.name);
        let part;
        try{part=await api('/api/upload',{method:'POST',body:data});}
        catch(error){
          const status=error?.status;
          if(!uploadRejections.has(status))throw error;
          await failed(ws,ticket,uploadRejections.get(status),false,status);
          return;
        }
        if(!current())return;
        const updated=await withRow(ticket.id,current,(latest,store)=>{
          if(!usable(latest)||latest.error||stoppedUpload(latest)||latest.files.length!==row.files.length||
             (latest.uploaded?.length??0)!==index)return false;
          latest.uploaded=[...(latest.uploaded??[]),{file_id:part.file_id,type:part.type}];
          store.put(latest);
          return true;
        });
        if(!updated)return;
      }
      await withRow(ticket.id,current,(row)=>{
        if(!usable(row)||row.error||stoppedUpload(row))return;
        const files=row.uploaded??[];
        if(!Array.isArray(files)||files.length!==row.files.length||
           !files.every(p=>typeof p?.file_id==='string'&&['image','audio'].includes(p.type)))
          throw Object.assign(Error('无法读取待发的附件状态。'),{status:400});
        // Same transaction: no await between the matched row and send.
        const attachments=files.map(({file_id,type})=>({file_id,type}));
        sent=send({type:'message',client_msg_id:row.id,text:row.text,attachments},ws);
        if(sent)state.sendingTimer=setTimeout(()=>retireSocket(ws),12000);
        else retireSocket(ws);
      });
    }catch(error){
      if(!current())return;
      if(error?.status===401){authLost();return;}
      await failed(ws,ticket,error?.message||'本机待发暂时无法更新。',error?.status===429||!error?.status);
    }finally{
      if(!sent&&current()){state.sending=null;wakeQueue();}
    }
  }

  function flush(rows){
    const ws=state.ws;
    if(!canFlush(ws)||state.sending||state.retryTimer)return;
    const next=rows.find(row=>!row.error&&!stoppedUpload(row)&&!queueConfirmed.has(row.id));
    if(!next)return;
    const ticket=state.sending={id:next.id,owner};
    deliver(ws,ticket);
  }

  async function wake(){
    if(refreshing||!owned())return;
    refreshing=true;
    try{
      while(owned()&&applied!==queueRevision){
        const revision=queueRevision;
        applied=revision;
        const rows=await readRows();
        if(!owned())return;
        // If a local commit or remote hint arrived while reading, discard this
        // snapshot, then read the new database state. Actual read failure removes nothing.
        if(revision!==queueRevision)continue;
        render(rows);
        flush(rows);
      }
    }catch{
      if(owned())banner('本机待发暂时无法读取。','error');
    }finally{
      refreshing=false;
      if(owned()&&applied!==queueRevision)wake();
    }
  }

  async function retry(id){
    try{
      const saved=await withRow(id,owned,(row,store)=>{
        if(!usable(row)||!row.error||stoppedUpload(row))return false;
        delete row.error;delete row.uploaded;
        store.put(row);
        return true;
      });
      if(owned())wakeQueue(Boolean(saved));
    }catch{if(owned())banner('本机待发暂时无法更新。','error');}
  }
  return {wake,retry,failed};
}

/* Reading location is a numeric local hint, not a history cache or an instruction to fetch. */
let resumePoint=null, resumeAttempt=null, resumeGestureAt=-Infinity;
const resumeStrip=byId('resume-reading-strip'), resumeButton=byId('resume-reading');
const resumeStatus=byId('resume-reading-status'), resumeDismiss=byId('resume-reading-dismiss');
const resumeView=()=>readingChat()&&!document.querySelector('dialog[open]');

function resumeLayout(update){
  const prior=chatActive()?readPosition():null;
  update();
  if(!prior)return;
  // A wrapped hint can resize the timeline and clamp its y before the
  // explicit snap. Do not read that internal adjustment as a new scroll.
  if(Math.abs(timeline.scrollTop-prior.y)>.5)adjustedY=timeline.scrollTop;
  moveToPosition(prior,readingChat());rememberPosition();updateLatest();
}
function resumeStripState(){
  const hidden=!resumePoint||!chatShown();
  if(hidden!==resumeStrip.hidden)resumeLayout(()=>{resumeStrip.hidden=hidden;});
}
function resumeNotice(text,{more=true,working=false}={}){
  resumeLayout(()=>{
    resumeStatus.textContent=text;
    resumeButton.hidden=!more;
    resumeButton.disabled=working;
    resumeButton.setAttribute('aria-busy',String(working));
  });
}
function cleanResume(){
  resumePoint=resumeAttempt=null;
  resumeNotice('');
  resumeStripState();
}
function placeReading(point){
  const row=state.rows.get(point.id);
  if(!row?.isConnected||!resumeView())return false;
  const height=row.getBoundingClientRect().height;
  if(height<=0||timeline.clientHeight<=0)return false;
  if(resumePoint===point)cleanResume();
  const offset=Math.max(1-height,Math.min(point.offset,timeline.clientHeight-1));
  moveToPosition({id:point.id,offset});rememberPosition();updateLatest();
  return true;
}

export function resumeReading(prior){
  const {anchor,intent,epoch,view}=prior;
  if(epoch!==identityEpoch||intent!==readingIntent||!ownsProfile()||localValue(readingAnchor)!==anchor)return;
  if(!/^[1-9]\d*$/.test(anchor))return;
  const id=Number(anchor);
  if(!Number.isSafeInteger(id))return;
  const saved=localValue(readingMeta);
  let offset=0;
  if(saved!==null){
    try{
      const meta=JSON.parse(saved);
      if(Array.isArray(meta)&&meta.length===4){
        const [owner,device,row,px]=meta;
        if(owner!==queueOwner||device!==state.deviceId)return;
        if(row===id&&Number.isFinite(px))offset=px;
      }
    }catch{}
  }
  const point={id,offset,epoch};
  if(view===draftLife&&state.rows.has(id)&&placeReading(point))return;
  resumePoint=point;
  if(state.rows.has(id)||state.moreHistory&&state.oldest>id)
    resumeNotice('上次的阅读位置已保留。');
  else resumeNotice('找不到上次读到的消息，可能已不在可用记录中。',{more:false});
  resumeStripState();
}

export function saveReadingPosition(point,epoch,intent,mode) {
  const write=()=>{
    if(epoch!==identityEpoch||intent!==readingIntent||state.superseded||!ownsProfile())return;
    const latestChoice=mode==='latest';
    const reading=mode==='scroll'&&performance.now()-resumeGestureAt<1500;
    if(resumePoint&&!latestChoice&&!reading)return;
    if(latestChoice)cleanResume();
    if(!point.tail&&!point.id)return;
    const id=point.tail?0:point.id;
    if(id>0){
      localStorage.setItem(readingMeta,JSON.stringify([queueOwner,state.deviceId,id,point.offset]));
      localStorage.setItem(readingAnchor,String(id));
    }else forgetReading();
  };
  return hasDraftLock()?withDraftLock(write):write();
}

if(resumeButton){
  // Layout and history repaints can emit real scroll events too. Only a nearby
  // trusted gesture can let a new reading position supersede a parked old one.
  for(const name of ['pointerdown','touchmove','wheel','keydown']){
    timeline.addEventListener(name,event=>{if(event.isTrusted)resumeGestureAt=performance.now();},{passive:true});
  }
  document.addEventListener('fish-reading-view',resumeStripState);
  document.addEventListener('fish-unpair',()=>{resumeGestureAt=-Infinity;cleanResume();});
  resumeDismiss.onclick=()=>{
    if(!resumePoint||!resumeView()||!ownsProfile())return;
    cleanResume();saveReading();timeline.focus({preventScroll:true});
  };
  resumeButton.onclick=async()=>{
    const point=resumePoint;
    if(!point||resumeAttempt||!resumeView()||point.epoch!==identityEpoch||!ownsProfile())return;
    const intent=++readingIntent, view=draftLife;
    const own=()=>resumePoint===point&&point.epoch===identityEpoch&&ownsProfile();
    const current=()=>own()&&resumeView()&&readingIntent===intent&&draftLife===view;
    const found=()=>{
      if(!current()||!placeReading(point))return false;
      saveReading();timeline.focus({preventScroll:true});banner('已回到上次位置。');
      return true;
    };
    if(found())return;
    if(!navigator.onLine){resumeNotice('离线，连上后可继续找。');return;}
    const work=resumeAttempt={};
    resumeNotice('正在找上次读到的消息…',{working:true});
    try{
      for(let step=0;step<3&&current()&&earlierHistoryAvailable()&&state.oldest>point.id;step++){
        const before=state.oldest;
        if(!await loadEarlier({guard:current,reportError:false})){
          if(current())resumeNotice('暂时没能加载。可再点一次重试。');
          return;
        }
        if(!current())return;
        if(found())return;
        if(state.oldest>=before){
          resumeNotice('没有更多可用记录，未能找到上次的消息。',{more:false});
          resumeDismiss.focus({preventScroll:true});
          return;
        }
      }
      if(current()){
        if(!earlierHistoryAvailable()||state.oldest<=point.id){
          resumeNotice('找不到上次读到的消息，可能已不在可用记录中。',{more:false});
          resumeDismiss.focus({preventScroll:true});
        }else resumeNotice('还没找到。可再点一次，继续往前找。');
      }
    } finally {
      if(resumeAttempt===work){
        resumeAttempt=null;
        if(own()&&!current())resumeNotice('已暂停。回到聊天后可继续找。');
      }
    }
  };
}
