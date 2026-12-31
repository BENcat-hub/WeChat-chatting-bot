'use strict';

/* 把插件状态整理成卡片；无法识别的仍显示原行。 */

// 自动生成的标题常是「衣服、衣服、鞋 · 卧室 · 俯拍」，卡片上只留最后两段
function photoLabel(title) {
  const text = (title || '').trim();
  if (!text) return '私密照';
  const parts = text.split('·').map((part) => part.trim()).filter(Boolean);
  return parts.length > 2 ? parts.slice(-2).join(' · ') : text;
}

const PANEL_TITLES = {world: '世界', wardrobe: '衣柜', desire: '欲望', photos: '私密照', emotion: '情绪', dice: '骰子'};
// 一个面板两页的，用同一组分段控件切换。
const PANEL_PAIRS = {
  world: [{view: 'world', label: '此刻', glyph: 'home'}, {view: 'wardrobe', label: '衣柜', glyph: 'hanger'}],
  wardrobe: [{view: 'world', label: '此刻', glyph: 'home'}, {view: 'wardrobe', label: '衣柜', glyph: 'hanger'}],
  desire: [{view: 'desire', label: '状态', glyph: 'heart'}, {view: 'photos', label: '私密照', glyph: 'spark'}],
  photos: [{view: 'desire', label: '状态', glyph: 'heart'}, {view: 'photos', label: '私密照', glyph: 'spark'}],
};
const PANEL_CLOCK = new Intl.DateTimeFormat('zh-CN', {hour: '2-digit', minute: '2-digit', hour12: false});
const WEEKDAY = ['日', '一', '二', '三', '四', '五', '六'];
const EMOJI_HEAD = /^[\p{Extended_Pictographic}\p{Emoji_Presentation}\uFE0F\u200D\s]+/u;

const stripEmoji = (text) => String(text).replace(EMOJI_HEAD, '').trim();
const clamp = (value) => Math.max(0, Math.min(100, Number(value) || 0));

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined && text !== null && text !== '') element.textContent = text;
  if (className) element.className = className;
  return element;
}

function icon(name) {
  const element = node('span', '', `glyph glyph-${name}`);
  element.setAttribute('aria-hidden', 'true');
  return element;
}

function card(title, className = '') {
  const section = node('section', '', `card ${className}`.trim());
  if (title) section.append(node('span', title, 'card-kicker'));
  return section;
}

function cardWithTitle(title, extra) {
  const section = card('');
  const head = node('div', '', 'card-title');
  head.append(node('span', title));
  if (extra) head.append(node('span', extra));
  section.append(head);
  return section;
}

function panelFields(lines) {
  const map = new Map();
  for (const line of lines) {
    const pair = /^([^：:]{1,24})[：:]\s*(.+)$/.exec(line);
    if (pair) map.set(pair[1].trim(), pair[2].trim());
  }
  return map;
}

function meter(label, value, max = 100) {
  const wrap = node('div', '', 'meter');
  const caption = node('div', '', 'meter-caption');
  caption.append(node('span', label), node('strong', `${Math.round(Number(value) * 10) / 10}${max === 100 ? '' : ` / ${max}`}`));
  const track = node('div', '', 'meter-track');
  const fill = node('i', '', 'meter-fill');
  fill.style.setProperty('--value', String(clamp((Number(value) / max) * 100)));
  track.append(fill);
  wrap.append(caption, track);
  return wrap;
}

function ring(value, caption) {
  const wrap = node('div', '', 'ring');
  wrap.style.setProperty('--ring-value', String(clamp(value)));
  const body = node('div', '', 'ring-body');
  body.append(node('div', Math.round(Number(value)), 'ring-value'), node('div', caption, 'ring-caption'));
  wrap.append(body);
  return wrap;
}

function stats(entries) {
  const wrap = node('div', '', 'stats');
  for (const [value, label] of entries) {
    const cell = node('div', '', 'stat');
    cell.append(node('strong', value), node('small', label));
    wrap.append(cell);
  }
  return wrap;
}

function tags(items, className = '') {
  const wrap = node('div', '', 'tags');
  for (const item of items) wrap.append(node('span', item, `tag ${className}`.trim()));
  return wrap;
}

function facts(entries) {
  const wrap = node('dl', '', 'facts');
  for (const [label, value] of entries) {
    if (value === undefined || value === null || value === '') continue;
    const row = node('div');
    row.append(node('dt', label));
    const dd = node('dd');
    if (value instanceof Node) dd.append(value);
    else dd.textContent = value;
    row.append(dd);
    wrap.append(row);
  }
  return wrap;
}

function skeleton() {
  const wrap = node('div', '', 'skeleton');
  for (const className of ['sk sk-hero', 'sk sk-row', 'sk sk-row', 'sk sk-line short']) {
    wrap.append(node('div', '', className));
  }
  return wrap;
}

function messageCard({glyph = 'refresh', title, text, action, actionLabel}) {
  const wrap = node('section', '', 'card empty-card');
  const badge = node('span', '', 'empty-icon');
  badge.append(icon(glyph));
  wrap.append(badge, node('strong', title));
  if (text) wrap.append(node('p', text));
  if (action && actionLabel) {
    const button = node('button', actionLabel, 'btn btn-quiet');
    button.type = 'button';
    button.onclick = action;
    wrap.append(button);
  }
  return wrap;
}

function dayCell(text) {
  const match = /^(\d{1,2})-(\d{1,2})$/.exec(text);
  if (!match) return {label: text, weekday: ''};
  const now = new Date();
  let date = new Date(now.getFullYear(), Number(match[1]) - 1, Number(match[2]));
  if (date > now) date = new Date(now.getFullYear() - 1, Number(match[1]) - 1, Number(match[2]));
  return {label: String(Number(match[2])), weekday: WEEKDAY[date.getDay()]};
}

function nextTarget(text) {
  const match = /(\d{1,2}):(\d{2})/.exec(text || '');
  if (!match) return null;
  const now = new Date();
  const at = new Date(now);
  at.setHours(Number(match[1]), Number(match[2]), 0, 0);
  if (at.getTime() < now.getTime() - 60000) at.setDate(at.getDate() + 1);
  return at;
}

function countdownText(at) {
  const minutes = Math.round((at.getTime() - Date.now()) / 60000);
  if (minutes <= 0) return '就在这一刻';
  if (minutes < 60) return `约 ${minutes} 分钟后`;
  return `约 ${Math.floor(minutes / 60)} 小时 ${minutes % 60} 分后`;
}

function svg(tag, attrs) {
  const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, String(value));
  return element;
}

class MobilePanels {
  constructor({request, sendCommand, onUnauthorized}) {
    this.request = request;
    this.sendCommand = sendCommand;
    this.onUnauthorized = onUnauthorized;
    this.root = document.getElementById('panel-view');
    this.title = document.getElementById('panel-title');
    this.stickyTitle = document.getElementById('panel-sticky-title');
    this.status = document.getElementById('panel-status');
    this.refresh = document.getElementById('panel-refresh');
    this.refreshLabel = document.getElementById('panel-refresh-label');
    this.worldSwitch = document.getElementById('world-switch');
    this.content = document.getElementById('panel-content');
    this.dialog = document.getElementById('panel-action');
    this.dialogTitle = document.getElementById('panel-action-title');
    this.dialogDescription = document.getElementById('panel-action-description');
    this.dialogSubmit = document.getElementById('panel-action-submit');
    this.dialogField = document.getElementById('panel-action-field');
    this.dialogName = document.getElementById('panel-action-name');
    this.cache = new Map();
    this.loading = new Map();
    this.errors = new Map();
    this.positions = new Map();
    this.view = '';
    this.refresh.onclick = () => this.load(this.view);
    this.root.addEventListener('scroll', () => this.syncScrolled(), {passive: true});
    this.bindPull();
    this.dialog.querySelector('form').onsubmit = (event) => this.submitAction(event);
    this.ticker = setInterval(() => this.tickCountdown(), 30000);
  }

  /* ------------------------------------------------------------ 生命周期 */

  show(view) {
    const changed = this.view !== view;
    if (this.view && changed) this.positions.set(this.view, this.root.scrollTop);
    this.view = view;
    this.root.hidden = !view;
    if (!view) return;
    if (changed) this.root.scrollTop = this.positions.get(view) || 0;
    this.pull(0);
    const title = PANEL_TITLES[view] || '';
    this.title.textContent = title;
    if (this.stickyTitle) this.stickyTitle.textContent = title;
    this.root.dataset.panel = view === 'wardrobe' ? 'world' : view === 'photos' ? 'desire' : view;
    this.syncSwitch(view);
    this.render();
    this.syncScrolled();
    const cached = this.cache.get(view);
    if (!cached || Date.now() - cached.fetched > 20000) this.load(view);
  }

  syncSwitch(view) {
    const pair = PANEL_PAIRS[view];
    this.worldSwitch.hidden = !pair;
    if (!pair) return;
    const key = pair.map((item) => item.view).join();
    if (this.worldSwitch.dataset.pair !== key) {
      this.worldSwitch.replaceChildren(...pair.map((item) => {
        const button = node('button');
        button.type = 'button';
        button.dataset.view = item.view;
        if (item.glyph) button.append(icon(item.glyph));
        button.append(document.createTextNode(item.label));
        return button;
      }));
      this.worldSwitch.dataset.pair = key;
    }
    for (const button of this.worldSwitch.querySelectorAll('button')) {
      button.setAttribute('aria-pressed', String(button.dataset.view === view));
    }
  }

  /* 下拉刷新：只在滚到顶部时接管，松手超过 72px 才真的重新取一次 */
  bindPull() {
    const root = this.root;
    this.pullLine = node('i', '', 'pull-line');
    this.pullLine.setAttribute('aria-hidden', 'true');
    const sticky = root.querySelector('.panel-sticky');
    if (sticky) sticky.append(this.pullLine);
    let startY = 0;
    let distance = 0;
    let armed = false;
    root.addEventListener('touchstart', (event) => {
      armed = event.touches.length === 1 && root.scrollTop <= 0 && !this.loading.size;
      startY = armed ? event.touches[0].clientY : 0;
      distance = 0;
    }, {passive: true});
    root.addEventListener('touchmove', (event) => {
      if (!armed) return;
      distance = root.scrollTop > 0 ? 0 : event.touches[0].clientY - startY;
      this.pull(distance);
    }, {passive: true});
    const release = () => {
      if (!armed) return;
      armed = false;
      const fire = distance > 72;
      this.pull(0);
      distance = 0;
      if (fire && this.view) {
        this.cache.delete(this.view);
        this.load(this.view);
      }
    };
    root.addEventListener('touchend', release, {passive: true});
    root.addEventListener('touchcancel', release, {passive: true});
  }

  pull(distance) {
    const value = Math.max(0, Math.min(distance, 120));
    const ready = value > 72;
    this.root.dataset.pull = ready ? 'ready' : value > 12 ? '1' : '0';
    this.root.style.setProperty('--pull', String(value));
  }

  syncScrolled() {
    this.root.dataset.scrolled = this.root.scrollTop > 22 ? '1' : '0';
  }

  clear() {
    for (const request of this.loading.values()) request.abort();
    this.loading.clear();
    this.cache.clear();
    this.errors.clear();
    this.positions.clear();
    this.action = null;
    if (this.dialog.open) this.dialog.close();
    this.content.replaceChildren();
  }

  invalidate(view) {
    const related = view === 'world' || view === 'wardrobe' ? ['world', 'wardrobe'] : [view];
    for (const name of related) {
      const existing = this.cache.get(name);
      if (existing) existing.fetched = 0;
    }
    if (related.includes(this.view)) this.load(this.view);
  }

  async load(view) {
    if (!view || this.loading.has(view)) return;
    if (!navigator.onLine) { if (this.view === view) this.render(); return; }
    const controller = new AbortController();
    this.loading.set(view, controller);
    this.errors.delete(view);
    if (this.view === view) this.render();
    try {
      const path = view === 'photos' ? '/api/photos' : `/api/panels/${view}`;
      const result = await this.request(path, {signal: controller.signal});
      if (!controller.signal.aborted) this.cache.set(view, {...result, fetched: Date.now()});
    } catch (error) {
      if (controller.signal.aborted) return;
      if (error.status === 401) this.onUnauthorized();
      else this.errors.set(view, error.status ? error.message : '连接失败，稍后再试。');
    } finally {
      if (this.loading.get(view) === controller) {
        this.loading.delete(view);
        if (this.view === view) this.render();
      }
    }
  }

  /* ------------------------------------------------------------ 渲染 */

  render() {
    const view = this.view;
    if (!view) return;
    const item = this.cache.get(view);
    const loading = this.loading.has(view);
    const error = this.errors.get(view);
    this.refresh.disabled = loading || !navigator.onLine;
    this.refreshLabel.textContent = loading ? '刷新中' : '刷新';
    this.content.setAttribute('aria-busy', String(loading));
    const time = item?.updated_at ? PANEL_CLOCK.format(new Date(item.updated_at * 1000)) : '';
    if (!navigator.onLine) this.status.textContent = time ? `离线 · 上次 ${time}` : '当前离线';
    else if (loading) this.status.textContent = time ? `${time} 更新 · 正在刷新` : '正在读取…';
    else if (error) this.status.textContent = time ? `刷新失败 · 上次 ${time}` : '暂时读不到';
    else this.status.textContent = time ? `${time} 更新` : '';

    this.content.replaceChildren();
    if (view === 'photos') { this.renderPhotos(item, loading, error); return; }
    if (!item) {
      if (loading) { this.content.append(skeleton()); return; }
      if (error) {
        this.content.append(messageCard({
          glyph: 'refresh', title: '面板没有读出来', text: error,
          action: () => this.load(view), actionLabel: '重试',
        }));
        return;
      }
      this.content.append(messageCard({
        glyph: 'leaf', title: navigator.onLine ? '还没有状态' : '现在离线',
        text: navigator.onLine ? '她在后台还没写好这一页，过一会儿再看看。' : '连上 Mac 之后就能看到这一页。',
      }));
      return;
    }

    if (error) {
      const stale = node('div', '', 'stale');
      stale.append(node('span', `刚刚没刷新成功 · ${error}`));
      const retry = node('button', '重试');
      retry.type = 'button';
      retry.onclick = () => this.load(view);
      stale.append(retry);
      this.content.append(stale);
    }

    const lines = item.text.split('\n').map((line) => stripEmoji(line.trim())).filter((line, index, all) => line || all[index - 1]);
    let cards;
    try {
      cards = (this[view] || this.fallback).call(this, lines);
    } catch {
      cards = this.fallback(lines);
    }
    this.content.append(...cards.filter(Boolean), this.details(item.text));
  }

  tickCountdown() {
    for (const element of this.content.querySelectorAll('[data-target]')) {
      const at = new Date(Number(element.dataset.target));
      if (!Number.isNaN(at.getTime())) element.textContent = countdownText(at);
    }
  }

  /* ------------------------------------------------------------ 私密照 */

  renderPhotos(item, loading, error) {
    if (!item) {
      if (loading) { this.content.append(skeleton()); return; }
      if (error) {
        this.content.append(messageCard({
          glyph: 'refresh', title: '图库没有读出来', text: error,
          action: () => this.load('photos'), actionLabel: '重试',
        }));
        return;
      }
      this.content.append(messageCard({
        glyph: 'spark', title: '还没有私密照',
        text: '在聊天里说「拍一张……」，穿什么、在哪儿、什么姿势都行，她拍好就会收进这里。',
      }));
      return;
    }
    if (error) {
      const stale = node('div', '', 'stale');
      stale.append(node('span', `刚刚没刷新成功 · ${error}`));
      const retry = node('button', '重试');
      retry.type = 'button';
      retry.onclick = () => this.load('photos');
      stale.append(retry);
      this.content.append(stale);
    }
    const items = Array.isArray(item.items) ? item.items : [];
    if (!items.length) {
      this.content.append(messageCard({
        glyph: 'spark', title: '还没有私密照',
        text: '在聊天里说「拍一张……」，她拍好就会收进这里。',
      }));
      return;
    }
    const grid = node('div', '', 'gallery');
    for (const photo of items) grid.append(this.photoTile(photo));
    this.content.append(grid, node('p', `共 ${items.length} 张 · 点开看大图，只在这台手机上打开。`, 'note'));
  }

  photoTile(photo) {
    const tile = node('button', '', 'shot');
    tile.type = 'button';
    const image = node('img');
    image.src = photo.url;
    image.alt = photo.title || '私密照';
    image.loading = 'lazy';
    image.decoding = 'async';
    const meta = node('span', '', 'shot-meta');
    meta.append(node('strong', photoLabel(photo.title)));
    if (photo.created) {
      const date = new Date(photo.created * 1000);
      meta.append(node('small', `${date.getMonth() + 1} 月 ${date.getDate()} 日 ${PANEL_CLOCK.format(date)}`));
    }
    tile.append(image, meta);
    tile.title = photo.title || '私密照';
    tile.onclick = () => this.openPhoto(photo.url, photo.title);
    return tile;
  }

  openPhoto(url, title) {
    const current = document.getElementById('full-image');
    const image = current.cloneNode(false);
    image.alt = title || '私密照';
    image.src = url;
    current.replaceWith(image);
    const box = document.getElementById('lightbox');
    if (!box.open) box.showModal();
  }

  /* ------------------------------------------------------------ 通用块 */

  details(text) {
    const details = node('details', '', 'panel-details');
    details.append(node('summary', '完整状态'), node('p', text));
    return details;
  }

  fallback(lines) {
    const map = panelFields(lines);
    const section = cardWithTitle('状态');
    if (map.size) section.append(facts([...map]));
    const loose = lines.filter((line) => line && !/^[^：:]{1,24}[：:]/.test(line));
    if (loose.length) section.append(node('p', loose.join('\n'), 'note'));
    return [section];
  }

  /* ------------------------------------------------------------ 世界 */

  world(lines) {
    const map = panelFields(lines);
    const place = map.get('地点') || '';
    const location = /^(.+?)（(.+)）$/.exec(place);
    const room = location ? location[1] : place || '不确定';
    const note = location ? location[2] : '';
    const her = map.get('她') || '';
    const activity = map.get('正在') || '';
    const done = map.get('刚做完') || '';
    const weather = [...map].find(([label]) => /^窗外/.test(label));
    const wardrobe = map.get('衣柜') || '';
    const count = /(\d+)\s*件/.exec(wardrobe)?.[1];
    const cards = [];

    const hero = node('section', '', 'world-hero');
    const heroTop = node('div', '', 'world-hero-top');
    heroTop.append(node('span', '你在这里', 'hero-kicker'));
    if (count) {
      const entry = node('button', '', 'glass-btn');
      entry.type = 'button';
      entry.dataset.view = 'wardrobe';
      entry.append(icon('hanger'), document.createTextNode(`衣柜 ${count}`));
      heroTop.append(entry);
    }
    const heroBody = node('div', '', 'world-hero-body');
    heroBody.append(node('h2', room, 'world-room'));
    if (note) heroBody.append(node('p', note, 'world-note'));
    const chips = node('div', '', 'world-chips');
    if (her) {
      const chip = node('span', '', 'glass-chip');
      chip.append(icon(her === '和你在一起' ? 'heart' : 'leaf'), document.createTextNode(her));
      chips.append(chip);
    }
    if (weather) {
      const chip = node('span', '', 'glass-chip quiet');
      chip.append(icon('spark'), document.createTextNode(weather[1]));
      chips.append(chip);
    }
    if (chips.childElementCount) heroBody.append(chips);
    hero.append(heroTop, heroBody);
    cards.push(hero);

    if (activity || done) {
      const now = card('');
      now.append(node('span', '她此刻', 'card-kicker'));
      if (activity) {
        const line = node('p', '', 'activity-line');
        line.append(icon('leaf'), document.createTextNode(activity));
        now.append(line);
      }
      if (done) {
        const line = node('p', '', 'activity-sub');
        line.append(icon('spark'), document.createTextNode(activity ? `刚做完 · ${done}` : done));
        now.append(line);
      }
      cards.push(now);
    }

    const rooms = (map.get('可去') || '').split('、').map((value) => value.trim()).filter(Boolean);
    if (rooms.length) {
      const section = cardWithTitle('去哪儿', `现在在${room}`);
      const grid = node('div', '', 'room-grid');
      for (const name of rooms) {
        const button = node('button', '', 'room-button');
        button.type = 'button';
        const current = name === room;
        if (current) button.classList.add('current-room');
        button.append(icon('door'), node('span', name));
        if (current) {
          button.disabled = true;
          button.append(node('span', '', 'room-flag'));
          button.setAttribute('aria-label', `${name} · 就在这里`);
        } else {
          button.setAttribute('aria-label', `去${name}`);
          button.onclick = () => this.openAction(`前往${name}`, `/去 ${name}`, '发出去以后，她会自己走过去，聊天里能看到。');
        }
        grid.append(button);
      }
      section.append(grid);
      cards.push(section);
    }

    const wearing = map.get('穿着');
    const desk = map.get('手边');
    const home = map.get('他');
    const gift = map.get('最近收到');
    const body = map.get('身材');
    if (wearing || desk || home || gift || body) {
      const section = cardWithTitle('此刻');
      const deskTags = desk && desk !== '—' ? tags(desk.split('、').filter(Boolean), 'plain') : null;
      section.append(facts([
        ['穿着', wearing && wearing !== '—' ? wearing : ''],
        ['手边', deskTags],
        ['他', home],
        ['最近收到', gift],
      ]));
      if (body) {
        const cells = body.split('｜').map((value) => value.trim()).filter(Boolean);
        const height = /([\d.]+)\s*cm/.exec(cells[0] || '');
        const weight = /([\d.]+)\s*kg/.exec(cells[1] || '');
        const cup = /([A-Za-z]+)\s*罩杯/.exec(cells[2] || '');
        const tri = cells[3] || '';
        if (height || weight || cup || tri) {
          const block = node('div', '', 'body-block');
          block.append(node('span', '身材', 'card-kicker'));
          if (height || weight || cup) {
            block.append(stats([
              [height ? height[1] : '—', '身高 cm'],
              [weight ? weight[1] : '—', '体重 kg'],
              [cup ? cup[1] : '—', '罩杯'],
            ]));
          }
          if (tri) block.append(node('p', `三围 ${tri}`, 'note'));
          section.append(block);
        }
      }
      cards.push(section);
    }
    return cards;
  }

  /* ------------------------------------------------------------ 衣柜 */

  wardrobe(lines) {
    const items = lines.flatMap((line) => {
      const entry = /^(\d+)[.、]\s*(.+)$/.exec(line);
      if (!entry) return [];
      const match = /^(.+)（([^（）]+)）$/.exec(entry[2]);
      return [{
        index: entry[1].padStart(2, '0'),
        name: match ? match[1] : entry[2],
        description: match ? match[2] : '',
      }];
    });
    const head = lines.find((line) => line.startsWith('衣柜 ·')) || '衣柜';
    if (!items.length) {
      const hint = lines.find((line) => /^衣柜(?:还是空|记录)/.test(line)) || '衣柜还是空的。';
      return [messageCard({
        glyph: 'hanger', title: '衣柜里还没有东西',
        text: hint.replace(/^衣柜还是空的。?/, '').replace(/\//g, '') || '挑一件送她，这里就会挂起来。',
      })];
    }
    const section = cardWithTitle('挂着的东西', head.replace(/^衣柜\s*·\s*/, ''));
    const list = node('div', '', 'wardrobe-list');
    for (const item of items) {
      const row = node('div', '', 'wardrobe-item');
      const index = node('span', item.index, 'wardrobe-index');
      const info = node('div', '', 'wardrobe-info');
      info.append(node('strong', item.name));
      if (item.description) info.append(node('small', item.description));
      const button = node('button', '换上', 'chip-button');
      button.type = 'button';
      button.setAttribute('aria-label', `换上${item.name}`);
      button.onclick = () => this.openAction('换装', `/穿 ${item.name}`, '换好以后，聊天里会看到她穿着这件。', item.name);
      row.append(index, info, button);
      list.append(row);
    }
    section.append(list);
    section.append(node('p', '点「换上」会把指令发到聊天里，她自己来换。', 'note'));
    return [section];
  }

  /* ------------------------------------------------------------ 欲望 */

  desire(lines) {
    const map = panelFields(lines);
    const level = /^欲望 ·\s*(\d+)\s*\/\s*100/.exec(lines.find((line) => /^欲望 ·/.test(line)) || '')?.[1];
    const levelLine = lines.find((line) => /^[█░▰▱]/.test(line)) || '';
    const levelWords = levelLine.replace(/[█░▰▱\s]/g, '');
    const moodRaw = map.get('心情') || '';
    const [moodName, jealousyRaw] = moodRaw.split('｜');
    const jealousy = /(\d+)/.exec(jealousyRaw || '')?.[1];
    const axesLine = lines.find((line) => /^害羞\s+\d/.test(line)) || '';
    const axes = /害羞\s+(\d+).*主动\s+(\d+)/.exec(axesLine);
    const prose = lines.find((line) => /^(有点放不开|嘴上还不太敢|不太遮着掩着|半推半就)/.test(line)) || '';
    const skillLine = lines.find((line) => /^熟练度\s/.test(line)) || '';
    const skill = /熟练度\s+(\d+)\/(\d+)/.exec(skillLine);
    const total = /累计\s+(\d+)\s*次/.exec(skillLine)?.[1];
    const climax = /她自己到过\s+(\d+)\s*次/.exec(lines.find((line) => /^她自己到过/.test(line)) || '')?.[1];
    const care = map.get('事后照顾');
    const progressLine = lines.find((line) => /^高潮进度/.test(line)) || '';
    const progressValue = /(\d+)\s*\/\s*100/.exec(progressLine)?.[1];
    const progress = progressValue === undefined ? null : Number(progressValue);
    const mark = Number(/（(\d+)\s*到边上）/.exec(progressLine)?.[1] || 94);
    const wordsLine = progressLine ? lines[lines.indexOf(progressLine) + 1] || '' : '';
    const progressWords = wordsLine.split('（')[0].replace(/[█░▰▱\s]/g, '');
    const lastClimax = map.get('上次高潮') || '';
    const statsLine = lines.find((line) => /^独处\s/.test(line)) || '';
    const statsCells = statsLine.split('｜').map((value) => stripEmoji(value)).filter(Boolean);
    const weekLine = map.get('近七天') || '';
    const cards = [];

    const hero = node('section', '', 'hero');
    const grid = node('div', '', 'hero-grid');
    grid.append(ring(level ?? 0, '欲望'));
    const main = node('div', '', 'hero-main');
    main.append(node('span', '此刻', 'hero-label'));
    main.append(node('div', moodName || levelWords || '—', 'hero-value'));
    const notes = [levelWords && levelWords !== moodName ? levelWords : '', Number(jealousy) > 0 ? `吃醋 ${jealousy}` : ''].filter(Boolean);
    if (notes.length) main.append(node('p', notes.join(' · '), 'hero-note'));
    grid.append(main);
    hero.append(grid);
    if (prose) hero.append(node('p', prose, 'hero-quote'));
    const axesMeters = node('div', '', 'meters two');
    if (axes) {
      axesMeters.style.marginTop = '14px';
      axesMeters.append(meter('害羞', axes[1]), meter('主动', axes[2]));
      hero.append(axesMeters);
    }
    cards.push(hero);

    const gaugeCard = cardWithTitle('这一场', progress === null ? '未记录' : `${progress} / 100`);
    if (progress !== null) {
      const gauge = node('div', '', 'gauge');
      gauge.style.setProperty('--value', String(progress));
      gauge.style.setProperty('--mark', String(mark));
      const track = node('div', '', 'gauge-track');
      track.append(node('span', '', 'gauge-edge'), node('i', '', 'gauge-fill'), node('span', '', 'gauge-mark'));
      gauge.append(track);
      const caption = node('div', '', 'gauge-caption');
      caption.append(node('strong', progressWords || '还早'));
      const gap = Math.round(mark - progress);
      caption.append(node('span', gap > 0 ? `还差 ${gap}` : '已经过线了'));
      gauge.append(caption);
      gaugeCard.append(gauge);
      gaugeCard.append(node('p', `到 ${mark} 才算到 · 只有直接刺激小穴才涨`, 'note'));
    } else {
      gaugeCard.append(node('p', '这一场还没开始记。', 'agreement-hint'));
    }
    if (lastClimax) gaugeCard.append(node('p', `上次高潮 ${lastClimax}`, 'note'));
    cards.push(gaugeCard);

    const section = cardWithTitle('慢一点说', `熟练度 ${skill ? skill[1] : '—'}/${skill ? skill[2] : '10'}`);
    if (skill) {
      const pips = node('div', '', 'pips');
      const filled = Number(skill[1]);
      const max = Number(skill[2]) || 10;
      for (let index = 0; index < max; index++) pips.append(node('i', '', `pip${index < filled ? ' on' : ''}`));
      section.append(pips);
      if (total) section.append(node('p', `累计 ${total} 次 · 每 8 次升一级`, 'note'));
    }
    if (statsCells.length) section.append(stats(statsCells.map((cell) => {
      const match = /^(.*?)\s*(\d+)\s*\S*$/.exec(cell);
      return match ? [match[2], match[1]] : [cell, ''];
    })));
    if (climax) section.append(node('p', `她自己到过 ${climax} 次`, 'note'));
    if (care) section.append(node('p', `事后照顾：${care}`, 'note'));
    cards.push(section);

    const skillStart = lines.indexOf('各体位：');
    if (skillStart >= 0) {
      const chips = [];
      let learned = '';
      for (const line of lines.slice(skillStart + 1)) {
        if (!line) continue;
        if (line.startsWith('最近学的：')) { learned = line.slice('最近学的：'.length); break; }
        if (!/级|未试/.test(line)) break;
        for (const cell of line.split('｜')) {
          const text = cell.trim();
          if (!text) continue;
          const untried = /未试$/.test(text);
          const match = /^(.*?)\s+(?:(\d+)\s*级)?(?:\((.+)\))?$/.exec(text);
          const name = untried ? text.replace(/\s*未试$/, '') : (match?.[1] || text);
          const detail = untried ? '未试' : [match?.[2] ? `${match[2]} 级` : '', match?.[3] || ''].filter(Boolean).join(' · ');
          chips.push({name, detail, untried});
        }
      }
      if (chips.length && chips.every((chip) => chip.untried)) {
        const shape = cardWithTitle('各体位', `${chips.length} 项都没试过`);
        shape.append(node('p', '都还没试过，慢慢来。', 'agreement-hint'));
        cards.push(shape);
      } else if (chips.length) {
        const shape = cardWithTitle('各体位');
        const list = node('div', '', 'skill-chips');
        for (const chip of chips) {
          const cell = node('div', '', `skill-chip${chip.untried ? ' untried' : ''}`);
          cell.append(node('strong', chip.name), node('small', chip.detail || '—'));
          list.append(cell);
        }
        shape.append(list);
        if (learned) shape.append(node('p', `最近学的：${learned}`, 'note'));
        cards.push(shape);
      }
    }

    const days = weekLine.split('｜').flatMap((entry) => {
      const match = /^(\d{2}-\d{2})\s+(\d+)$/.exec(entry.trim());
      return match ? [[match[1], Number(match[2])]] : [];
    });
    if (days.length) {
      const total = days.reduce((sum, [, value]) => sum + value, 0);
      const week = cardWithTitle('近七天', `共 ${total} 次`);
      if (total) {
        const gridDays = node('div', '', 'week');
        const max = Math.max(1, ...days.map(([, value]) => value));
        for (const [day, value] of days) {
          const cell = node('div', '', 'week-day');
          const bar = node('div', '', 'week-bar');
          if (!value) bar.dataset.empty = '1';
          const fill = node('i');
          fill.style.setProperty('--value', String(Math.round((value / max) * 100)));
          bar.append(fill);
          const label = dayCell(day);
          cell.append(node('span', String(value), 'week-count'), bar, node('small', label.weekday ? `${label.label} · ${label.weekday}` : label.label, 'week-label'));
          gridDays.append(cell);
        }
        week.append(gridDays);
      } else {
        week.append(node('p', '这七天还没有记录。', 'agreement-hint'));
      }
      cards.push(week);
    }

    const start = lines.indexOf('约定');
    if (start >= 0) {
      const tail = lines.slice(start + 1);
      const hintIndex = tail.findIndex((line) => /^可回复[：:]/.test(line));
      const empty = tail.find((line) => /^暂时没有约定/.test(line));
      const entries = (hintIndex >= 0 ? tail.slice(0, hintIndex) : tail)
        .filter((line) => line && !/^暂时没有约定/.test(line));
      const sectionPlan = cardWithTitle('约定');
      if (entries.length) {
        const list = node('div', '', 'agreements');
        entries.forEach(entry=>{
          const m=/^#([1-9]\d*)\s+(.+)$/.exec(entry);
          if(!m||!Number.isSafeInteger(+m[1])){list.append(node('p',entry,'agreement-hint'));return;}
          const row=node('div','','agreement');
          row.append(node('span','#'+m[1],'agreement-no'),node('span',m[2]));list.append(row);
        });
        sectionPlan.append(list);
      } else {
        sectionPlan.append(node('p', empty || '没有可显示的约定。', 'agreement-hint'));
      }
      cards.push(sectionPlan);
    }
    return cards;
  }

  /* ------------------------------------------------------------ 情绪 */

  emotion(lines) {
    const map = panelFields(lines);
    const status = map.get('状态') || '';
    const [moodText, blameText] = status.split('｜');
    const blame = /(\d+)/.exec(blameText || '')?.[1];
    const expectation = /(\d+)/.exec(lines.find((line) => /^期待/.test(line)) || '')?.[1];
    const comfort = /(\d+)/.exec(map.get('真哄进度') || '')?.[1];
    const cards = [];

    const hero = node('section', '', 'hero');
    hero.append(node('span', '当前心境', 'hero-label'));
    hero.append(node('div', moodText || '—', 'hero-value'));
    if (Number(comfort) > 0) {
      const line = node('div', '', 'tags');
      line.append(node('span', `真哄 ${comfort} 次`, 'tag tone'));
      line.style.marginTop = '10px';
      hero.append(line);
    }
    const meters = node('div', '', 'meters two');
    meters.style.marginTop = '14px';
    if (expectation !== undefined) meters.append(meter('期待', expectation));
    if (blame !== undefined) meters.append(meter('责怪', blame));
    if (meters.childElementCount) hero.append(meters);
    cards.push(hero);

    const driveStart = lines.indexOf('心境');
    const drives = [];
    if (driveStart >= 0) {
      for (const line of lines.slice(driveStart + 1)) {
        const match = /^(\S+)\s+(\d+(?:\.\d+)?)\s+\S/.exec(line);
        if (!match) break;
        drives.push([match[1], Number(match[2])]);
      }
    }

    if (drives.length >= 3) {
      const shape = cardWithTitle('情绪全貌');
      shape.append(this.radar(drives));
      cards.push(shape);
    }

    if (drives.length) {
      const grid = cardWithTitle('九项');
      const cells = node('div', '', 'grid-3');
      for (const [label, value] of drives) {
        const cell = node('div', '', 'mini-stat');
        const track = node('div', '', 'mini-track');
        const fill = node('i');
        fill.style.setProperty('--value', String(clamp(value)));
        track.append(fill);
        cell.append(node('span', label), node('strong', String(Math.round(value * 10) / 10)), track);
        cells.append(cell);
      }
      grid.append(cells);
      cards.push(grid);
    }

    const thoughts = lines.filter((line) => /^(念头|心情)：/.test(line));
    if (thoughts.length) {
      const section = cardWithTitle('她心里', '');
      const list = node('div', '', 'thought');
      for (const line of thoughts) {
        const match = /^(念头|心情)：(.+)$/.exec(line);
        if (!match) continue;
        const item = node('div', '', 'thought-item');
        item.append(node('span', match[1], 'thought-kind'), document.createTextNode(match[2].split('；').join('；')));
        list.append(item);
      }
      section.append(list);
      cards.push(section);
    }

    const last = lines.find((line) => /^上次主动说话：/.test(line));
    if (last) cards.push(node('p', last.replace(/^上次主动说话：/, '上次主动说话 · '), 'note'));
    return cards;
  }

  radar(drives) {
    const size = 240;
    const center = 120;
    const radius = 74;
    const labelRadius = 96;
    const count = drives.length;
    const angle = (index) => -Math.PI / 2 + (index * 2 * Math.PI) / count;
    const point = (index, length) => [center + Math.cos(angle(index)) * length, center + Math.sin(angle(index)) * length];
    const chart = svg('svg', {viewBox: '-14 -8 268 256', class: 'radar', role: 'img', 'aria-label': '九项情绪分布'});
    for (const ratio of [0.25, 0.5, 0.75, 1]) {
      const points = drives.map((_, index) => point(index, radius * ratio).map((value) => value.toFixed(1)).join(','));
      chart.append(svg('polygon', {points: points.join(' '), class: 'radar-ring'}));
    }
    for (let index = 0; index < count; index++) {
      const [x, y] = point(index, radius);
      chart.append(svg('line', {x1: center, y1: center, x2: x.toFixed(1), y2: y.toFixed(1), class: 'radar-axis'}));
    }
    const shapePoints = drives.map(([, value], index) => point(index, radius * (clamp(value) / 100)).map((value) => value.toFixed(1)).join(','));
    chart.append(svg('polygon', {points: shapePoints.join(' '), class: 'radar-shape'}));
    drives.forEach(([label, value], index) => {
      const [x, y] = point(index, radius * (clamp(value) / 100));
      chart.append(svg('circle', {cx: x.toFixed(1), cy: y.toFixed(1), r: 2.6, class: 'radar-dot'}));
      const [lx, ly] = point(index, labelRadius);
      const cos = Math.cos(angle(index));
      const text = svg('text', {
        x: lx.toFixed(1), y: ly.toFixed(1), class: 'radar-label',
        'text-anchor': cos > 0.25 ? 'start' : cos < -0.25 ? 'end' : 'middle',
        'dominant-baseline': 'middle',
      });
      text.textContent = label;
      chart.append(text);
    });
    const wrap = node('div', '', 'radar-wrap');
    wrap.append(chart);
    return wrap;
  }

  /* ------------------------------------------------------------ 骰子 */

  dice(lines) {
    const map = panelFields(lines);
    const stateLine = lines.find((line) => /^骰子 ·/.test(line)) || '';
    const enabled = /^骰子 ·\s*(开|关)/.exec(stateLine)?.[1];
    const running = enabled === '开';
    const intervalRaw = map.get('间隔') || '';
    const [interval, nextRaw] = intervalRaw.split('｜');
    const next = /下次约\s*(.+)$/.exec(nextRaw || '')?.[1] || '';
    const quiet = map.get('静默') || '';
    const facesRaw = map.get('骰面') || '';
    const todayLine = lines.find((line) => /^今天掷了/.test(line)) || '';
    const rolls = /今天掷了\s*(\d+)\s*次/.exec(todayLine)?.[1];
    const detail = /次[：:]\s*(.+)$/.exec(todayLine)?.[1] || '';
    const last = map.get('最近一次') || '';
    const proactive = map.get('今日主动说话') || '';
    const scenes = map.get('连着场景') || '';
    const media = map.get('素材') || /^素材\s+(.+)$/.exec(lines.find((line) => /^素材/.test(line)) || '')?.[1] || '';
    const cards = [];

    const hero = node('section', '', 'hero');
    const top = node('div', '', 'dice-top');
    const count = node('div', '', 'dice-count');
    count.append(node('strong', rolls || '0'), node('span', '次 · 今天'));
    top.append(count);
    const badge = node('span', enabled === '开' ? '运行中' : '已关闭', `status-chip${enabled === '开' ? '' : ' off'}`);
    top.append(badge);
    hero.append(top);

    if (running && next) {
      const target = nextTarget(next);
      const line = node('p', '', 'dice-next');
      line.append(document.createTextNode('下次'));
      line.append(node('strong', target ? ` ${next}` : ` ${next}`));
      if (target) {
        const span = node('span', countdownText(target), 'countdown');
        span.dataset.target = String(target.getTime());
        line.append(document.createTextNode(' · '), span);
      }
      hero.append(line);
    }
    if (running && interval) hero.append(node('p', `间隔 ${interval.replace(/\s*±15%/, '')} · 静默 ${quiet.replace(/（.*$/, '') || '—'}`, 'note'));
    if (!running) hero.append(node('p', '现在关着，她不会自己动弹。想看她反应，就手动掷一次。', 'note'));

    const button = node('button', '', 'btn btn-primary');
    button.type = 'button';
    button.append(icon('dice'), document.createTextNode('手动掷一次'));
    button.onclick = () => this.openAction('手动掷一次', '/骰子试 roll!', '按正常门槛运行一次，结果会出现在聊天里。');
    button.style.marginTop = '12px';
    hero.append(button);
    cards.push(hero);

    if (detail) {
      const section = cardWithTitle('今日分布');
      section.append(tags(detail.split('·').map((value) => value.trim()).filter(Boolean), 'tone'));
      cards.push(section);
    }

    const faces = facesRaw.split('·').flatMap((entry) => {
      const match = /^(.+?)\s+(\d+)$/.exec(entry.trim());
      return match ? [[match[1], Number(match[2])]] : [];
    });
    if (faces.length) {
      const section = cardWithTitle('骰面权重');
      const list = node('div', '', 'faces');
      const max = Math.max(1, ...faces.map(([, weight]) => weight));
      for (const [name, weight] of faces) {
        const row = node('div', '', 'face');
        const track = node('div', '', 'face-track');
        const fill = node('i');
        fill.style.setProperty('--value', String(Math.round((weight / max) * 100)));
        track.append(fill);
        row.append(node('span', name, 'face-name'), track, node('span', String(weight), 'face-weight'));
        list.append(row);
      }
      section.append(list);
      cards.push(section);
    }

    const meters = node('div', '', 'meters');
    const proactiveMatch = /^(\d+)\s*\/\s*(\d+)$/.exec(proactive.trim());
    if (proactiveMatch) meters.append(meter('今日主动说话', proactiveMatch[1], Number(proactiveMatch[2])));
    const section = cardWithTitle('运行');
    if (meters.childElementCount) section.append(meters);
    section.append(facts([
      ['最近一次', last.replace('｜', ' · ')],
      ['主动说话', proactiveMatch ? '' : proactive],
      ['场景', scenes.replace('｜', ' · ')],
      ['素材', media],
    ]));
    cards.push(section);
    return cards;
  }

  /* ------------------------------------------------------------ 动作确认 */

  openAction(title, command, description, name = null) {
    this.action = {view: this.view, command, named: name !== null};
    this.dialogTitle.textContent = title;
    this.dialogDescription.textContent = description;
    this.dialogField.hidden = name === null;
    this.dialogName.value = name || '';
    this.dialogSubmit.textContent = '发送到聊天';
    this.dialogSubmit.disabled = false;
    this.dialog.showModal();
    this.dialog.focus();
  }

  async submitAction(event) {
    if (event.submitter?.value !== 'send' || !this.action) return;
    event.preventDefault();
    const action = this.action;
    const name = this.dialogName.value.trim();
    if (action.named && !name) {
      this.dialogDescription.textContent = '请输入衣物名称。';
      this.dialogName.focus();
      return;
    }
    this.dialogSubmit.disabled = true;
    try {
      await this.sendCommand({view: action.view, command: action.named ? `${action.command} ${name}` : action.command});
      if (this.action === action) {
        this.dialog.close();
        this.action = null;
        this.invalidate(action.view);
      }
    } catch (error) {
      if (this.action === action) this.dialogDescription.textContent = error.message;
    } finally { this.dialogSubmit.disabled = false; }
  }
}
