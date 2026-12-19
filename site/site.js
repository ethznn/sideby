'use strict';

function setupLanguagePicker() {
  const links = [...document.querySelectorAll('.languages a[lang]')];
  const destinations = new Map(links.map(link => [link.lang, link]));
  const picker = document.querySelector('details.languages');
  if (!picker) return;

  const key = 'sideby.homepage.language';
  function remember(language) {
    try { localStorage.setItem(key, language); } catch { /* Storage is optional. */ }
  }
  picker.addEventListener('keydown', event => {
    if (event.key === 'Escape' && picker.open) {
      picker.open = false;
      picker.querySelector('summary').focus();
    }
  });
  picker.addEventListener('focusout', event => {
    if (event.relatedTarget && !picker.contains(event.relatedTarget)) picker.open = false;
  });
  document.addEventListener('click', event => {
    if (picker.open && !picker.contains(event.target)) picker.open = false;
  });
  function syncLinks() {
    for (const link of links) link.hash = location.hash;
  }
  syncLinks();
  window.addEventListener('hashchange', syncLinks);
  for (const link of links) link.addEventListener('click', () => remember(link.lang));

  // The English home page and policy pages follow the visitor's language to the same page in it.
  // Localized pages never redirect.
  const current = new URL(location.href);
  if (document.documentElement.lang !== 'en' || !document.querySelector('.hero, main.policy')) return;
  if (current.searchParams.get('lang') === 'en') {
    remember('en');
    return;
  }
  let preference;
  try { preference = localStorage.getItem(key); } catch { /* Use browser preferences. */ }
  if (!destinations.has(preference)) {
    preference = undefined;
    for (const tag of navigator.languages || [navigator.language]) {
      let locale;
      try { locale = new Intl.Locale(tag); } catch { continue; }
      // Chinese pages differ by script: zh-TW and zh-HK read zh-Hant. Simplified Chinese (zh-CN, zh-SG)
      // has no pages yet, so those browsers try their next language and otherwise stay in English.
      const code = locale.language === 'zh' ? `zh-${locale.maximize().script}` : locale.language;
      preference = links.find(link => link.lang === code || link.lang.split('-')[0] === code)?.lang;
      if (preference) break;
    }
  }
  if (preference && preference !== 'en') {
    const target = new URL(destinations.get(preference).href);
    target.search = current.search;
    target.hash = current.hash;
    location.replace(target.href);
  }
}
setupLanguagePicker();

// A link from a channel can carry ?ref= and that channel's ?code=. They follow the visitor to the
// download page and into checkout, for this tab only. Anything that isn't a plain token is ignored.
const carry = (() => {
  const params = new URLSearchParams(location.search);
  const found = {};
  for (const [key, pattern] of [['ref', /^[\w.-]{1,64}$/], ['code', /^[\w-]{1,64}$/]]) {
    const stored = `sideby.${key}`;
    let value = params.get(key);
    if (value && pattern.test(value)) {
      try { sessionStorage.setItem(stored, value); } catch { /* Storage is optional. */ }
    } else {
      value = null;
      try { value = sessionStorage.getItem(stored); } catch { /* Storage is optional. */ }
    }
    if (value && pattern.test(value)) found[key] = value;
  }
  return found;
})();
for (const link of document.querySelectorAll('a[data-carry]')) {
  const url = new URL(link.href);
  for (const [key, value] of Object.entries(carry)) url.searchParams.set(key, value);
  link.href = url.href;
}

// /buy/ opens Dodo checkout with the visitor's ref and code. The list price and the coupon box
// stay as they are: a code is applied for the buyer, never typed (showDiscounts=false).
function setupCheckout() {
  const link = document.querySelector('#checkout');
  if (!link) return;
  const url = new URL(link.href);
  if (carry.ref) url.searchParams.set('metadata_ref', carry.ref);
  if (carry.code) url.searchParams.set('discountCode', carry.code);
  link.href = url.href;
  // Leave once the page has loaded so analytics counts the visit, or soon anyway if it is blocked.
  let left = false;
  const leave = () => {
    if (left) return;
    left = true;
    location.replace(link.href);
  };
  window.addEventListener('load', () => setTimeout(leave, 300), { once: true });
  setTimeout(leave, 2500);
}
setupCheckout();

// /download/ starts the installer on a Mac. Phones, tablets and PCs get the link to send instead;
// iPads ask for desktop pages as a Mac but report touch points.
function setupDownload() {
  const get = document.querySelector('#get');
  const elsewhere = document.querySelector('#elsewhere');
  if (!get || !elsewhere) return;
  const mac = /Macintosh/.test(navigator.userAgent) && !(navigator.maxTouchPoints > 1);
  if (mac) {
    const status = get.querySelector('#get-status');
    status.textContent = status.dataset.started;
    setTimeout(() => { location.href = get.querySelector('#dmg').href; }, 800);
    return;
  }
  get.hidden = true;
  elsewhere.hidden = false;
  const send = elsewhere.querySelector('#send');
  const target = new URL(send.dataset.url);
  for (const [key, value] of Object.entries(carry)) target.searchParams.set(key, value);
  send.addEventListener('click', async () => {
    if (navigator.share) {
      try {
        await navigator.share({ title: send.dataset.subject, url: target.href });
        return;
      } catch (error) {
        if (error.name === 'AbortError') return;
      }
    }
    location.href = `mailto:?subject=${encodeURIComponent(send.dataset.subject)}&body=${encodeURIComponent(target.href)}`;
  });
}
setupDownload();

// /thanks/ says so when Dodo reports a failed or cancelled payment (read in the page's head).
function setupThanks() {
  const unpaid = document.querySelector('#unpaid');
  if (!unpaid || !['failed', 'cancelled'].includes(document.documentElement.dataset.payment)) return;
  document.querySelector('#paid').hidden = true;
  unpaid.hidden = false;
}
setupThanks();

const calm = window.matchMedia('(prefers-reduced-motion: reduce)');

// The desk drawing: Sideby's gallery opens, a workspace is picked, and every display
// slides to its desktop, or one big display rearranges the windows it already shows.
function setupStage() {
  const stage = document.querySelector('#stage');
  const source = document.querySelector('#stage-data');
  if (!stage || !source) return;
  const copy = JSON.parse(source.textContent);
  const esc = text => String(text).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  let seed = 11;
  const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const pal = ['#7aa2f7', '#9ece6a', '#e0af68', '#bb9af7', '#c0caf5', '#7dcfff'];
  const rows = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('');
  const BODY = {
    code: () => rows(11, i => `<i class="ln" style="width:${(18 + rnd() * 58) | 0}%;margin-left:${(i % 4) * 6}%;background:${pal[i % 6]}"></i>`),
    term: () => rows(9, i => `<i class="ln" style="width:${(25 + rnd() * 60) | 0}%;background:${i % 3 ? '#5c6370' : '#9ece6a'}"></i>`),
    docs: () => `<i class="ln" style="width:55%;height:7px;background:#2b2b2b"></i>` + rows(4, () => `<i class="ln" style="width:${(60 + rnd() * 35) | 0}%"></i>`) + `<i class="ln" style="height:16%;width:100%;background:#dfe6f5;border-radius:3px"></i>` + rows(3, () => `<i class="ln" style="width:${(50 + rnd() * 40) | 0}%"></i>`),
    chat: () => rows(6, i => `<i class="bub${i % 2 ? ' me' : ''}"></i>`),
    notes: () => `<i class="ln" style="width:50%;height:6px;background:#6b5a1e"></i>` + rows(6, () => `<i class="ln" style="width:${(45 + rnd() * 45) | 0}%;background:#e3cf7a"></i>`),
    canvas: () => `<span class="arts">${['#c9b8ff', '#ffd0a8', '#b7e3c9'].map(c => `<i style="--c:${c}"></i>`).join('')}</span>`,
    sheet: () => `<span class="sheet">${rows(35, i => `<i class="${i < 5 ? 'h' : i % 7 === 3 ? 'v' : ''}"></i>`)}</span>`,
    cal: () => `<span class="cal">${rows(20, i => `<i class="${i === 3 || i === 11 ? 'ev' : i === 7 ? 'ev2' : ''}"></i>`)}</span>`
  };
  const DARK = { code: 1, term: 1 };
  const win = (k, t, x, y, w, h, z, id) => `<div class="win k-${k}${DARK[k] ? ' dk' : ''}"${id ? ` id="${id}"` : ''} style="left:${x}%;top:${y}%;width:${w}%;height:${h}%;z-index:${z || 1}"><div class="tb"><i></i><i></i><i></i>${esc(t)}</div><div class="bd">${BODY[k]()}</div></div>`;

  // Three kinds of work: development, design and office planning.
  const T = copy.windows;
  const WS = [
    { name: copy.names[0], wall: ['#c8d2e4', '#a6b4cf'] },
    { name: copy.names[1], wall: ['#ddd3ea', '#b9a6d1'] },
    { name: copy.names[2], wall: ['#ecdfc6', '#d4c09b'] }
  ];
  const MAC = [[['term', T.term, 5, 9, 90, 84]], [['chat', T.chat, 5, 9, 90, 84]], [['notes', T.notes, 6, 9, 88, 84]]];
  const STUDIO = [
    [['code', T.code, 3, 8, 57, 87], ['docs', T.docs, 57, 14, 40, 76]],
    [['canvas', T.canvas, 3, 8, 64, 87], ['docs', T.preview, 62, 16, 35, 72]],
    [['sheet', T.sheet, 3, 8, 60, 87], ['cal', T.cal, 58, 22, 39, 66]]
  ];
  // One desktop: the same four windows stay open and visible in every workspace.
  const ONE = { code: T.code, canvas: T.canvas_short, docs: T.browser, chat: T.chat_short };
  const ONE_WALL = ['#d3dbe6', '#aeb9cb'];
  const LAYOUT = [
    { code: [2, 8, 52, 88, 1], docs: [55, 8, 43, 54, 2], canvas: [72, 58, 26, 38, 3], chat: [53, 60, 22, 36, 4] },
    { canvas: [2, 8, 58, 88, 1], docs: [61, 8, 37, 50, 2], chat: [78, 54, 20, 42, 3], code: [60, 56, 20, 40, 4] },
    { docs: [2, 8, 40, 88, 1], chat: [43, 8, 27, 88, 2], canvas: [71, 8, 27, 45, 3], code: [69, 50, 29, 46, 4] }
  ];
  const desk = (ws, list) => `<div class="desk" style="background:linear-gradient(160deg,${ws.wall[0]},${ws.wall[1]})"><i class="mb"></i>${list.map((w, i) => win(...w, i + 1)).join('')}</div>`;
  const tMac = stage.querySelector('#t-mac'), tStudio = stage.querySelector('#t-studio'), dWide = stage.querySelector('#d-wide');
  tMac.innerHTML = WS.map((ws, i) => desk(ws, MAC[i])).join('');
  tStudio.innerHTML = WS.map((ws, i) => desk(ws, STUDIO[i])).join('');
  dWide.style.background = `linear-gradient(160deg,${ONE_WALL[0]},${ONE_WALL[1]})`;
  dWide.innerHTML = `<i class="mb"></i>` + Object.keys(ONE).map(k => win(k, ONE[k], 0, 0, 10, 10, 1, 'w-' + k)).join('');

  const tabs = stage.querySelector('#tabs');
  tabs.innerHTML = WS.map((ws, i) => `<button type="button" data-ws="${i}" aria-pressed="false"><span style="background:${ws.wall[1]}"></span>${esc(ws.name)}</button>`).join('');
  const live = stage.querySelector('#live');
  const dual = stage.querySelector('#dual'), single = stage.querySelector('#single');
  let mode = 'dual', idx = 0;

  // The gallery's pictures mirror each workspace's own windows.
  const TONE = { code: '#1e2430', term: '#15181e', notes: '#fbf0bd', canvas: '#d9cff5', sheet: '#d5e8da' };
  const mini = (list, wall) => `<i style="background:linear-gradient(160deg,${wall[0]},${wall[1]})">${list.map(([k, x, y, w, h]) => `<u style="left:${x}%;top:${y}%;width:${w}%;height:${h}%;background:${TONE[k] || '#fff'}"></u>`).join('')}</i>`;
  const fromDesk = l => l.map(([k, , x, y, w, h]) => [k, x, y, w, h]);
  const fromLayout = o => Object.entries(o).sort((a, b) => a[1][4] - b[1][4]).map(([k, [x, y, w, h]]) => [k, x, y, w, h]);
  const galHTML = one => WS.map((ws, i) => `<div class="gc gc${i}"><span class="gn"><b>${i + 1}</b>${esc(ws.name)}</span><span class="gp${one ? ' one' : ''}">${one ? mini(fromLayout(LAYOUT[i]), ONE_WALL) : mini(fromDesk(MAC[i]), ws.wall) + mini(fromDesk(STUDIO[i]), ws.wall)}</span></div>`).join('')
    + `<span class="gsave">${esc(copy.save)}</span><svg class="gcur" viewBox="0 0 26 34"><path d="M1 1l1 30 8-8 6 11 5-3-6-11 11-1z" fill="#fff" stroke="#283647" stroke-width="2" stroke-linejoin="round"/></svg>`;
  const gStudio = stage.querySelector('#g-studio'), gWide = stage.querySelector('#g-wide');
  gStudio.innerHTML = galHTML(false);
  gWide.innerHTML = galHTML(true);

  const press = i => tabs.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.ws === i)));
  const go = i => {
    idx = i;
    tMac.style.transform = tStudio.style.transform = `translateX(${-100 * i}%)`;
    for (const k in LAYOUT[i]) {
      const [x, y, w, h, z] = LAYOUT[i][k], el = stage.querySelector('#w-' + k);
      Object.assign(el.style, { left: x + '%', top: y + '%', width: w + '%', height: h + '%', zIndex: z });
    }
    press(i);
    live.textContent = (mode === 'dual' ? copy.live_multi : copy.live_single).replace('{name}', WS[i].name);
  };
  const setMode = m => {
    mode = m;
    dual.classList.toggle('off', m !== 'dual');
    single.classList.toggle('off', m !== 'single');
    stage.querySelectorAll('.seg button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.mode === m)));
  };

  let auto = !calm.matches, onScreen = true;
  const stop = () => { auto = false; };
  const wait = ms => new Promise(r => setTimeout(r, ms));
  let busy = false, queued = null;
  // Open the gallery, move the pointer to the chosen workspace, click, then switch.
  const pick = async (i, quick) => {
    if (calm.matches || i === idx) { go(i); return; }
    if (busy) { queued = i; return; }
    busy = true;
    press(i);
    const [open, travel, hold, settle] = quick ? [170, 320, 140, 260] : [300, 380, 200, 380];
    const g = mode === 'dual' ? gStudio : gWide, cur = g.querySelector('.gcur'), cards = [...g.querySelectorAll('.gc')];
    cards.forEach((c, n) => { c.classList.toggle('cur', n === idx); c.classList.remove('hit'); });
    cur.style.transition = 'none'; cur.style.left = '50%'; cur.style.top = '66%'; cur.getBoundingClientRect(); cur.style.transition = '';
    g.classList.add('on');
    await wait(open);
    const box = g.getBoundingClientRect(), p = cards[i].querySelector('.gp').getBoundingClientRect();
    cur.style.left = ((p.left + p.width * .42 - box.left) / box.width * 100) + '%';
    cur.style.top = ((p.top + p.height * .55 - box.top) / box.height * 100) + '%';
    await wait(travel);
    cards[i].classList.add('hit');
    await wait(hold);
    g.classList.remove('on');
    go(i);
    await wait(settle);
    busy = false;
    if (queued !== null) { const q = queued; queued = null; if (q !== idx) pick(q, true); }
  };
  tabs.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { stop(); pick(+b.dataset.ws, true); } });
  stage.querySelector('.seg').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { stop(); setMode(b.dataset.mode); go(idx); } });
  new IntersectionObserver(es => { onScreen = es[0].isIntersecting; }).observe(stage);
  const tick = () => {
    if (!auto || !onScreen || document.hidden || busy) return;
    if (idx === WS.length - 1) { setMode(mode === 'dual' ? 'single' : 'dual'); go(0); }
    else pick(idx + 1);
  };
  setMode('dual');
  go(0);
  stage.hidden = false;
  const caption = document.querySelector('#stage-cap');
  if (caption) caption.hidden = false;
  // The first switch comes early so a new visitor sees it move.
  setTimeout(() => { tick(); setInterval(tick, 3900); }, 1100);
}
setupStage();

// The demo plays muted while it is on screen. Without JavaScript the native controls remain.
function setupFilm() {
  const film = document.querySelector('#film');
  const button = document.querySelector('#play');
  if (!film || !button) return;
  const PLAY = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15l13-7.5z"/></svg>';
  const PAUSE = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 4h4v16H6zM14 4h4v16h-4z"/></svg>';
  let userPaused = false, inView = false;
  const label = document.createElement('span');
  const sync = () => {
    button.innerHTML = film.paused ? PLAY : PAUSE;
    label.textContent = film.paused ? button.dataset.play : button.dataset.pause;
    button.append(label);
  };
  const toggle = () => {
    if (film.paused) { userPaused = false; film.play().catch(() => { /* The button stays on Play. */ }); }
    else { userPaused = true; film.pause(); }
  };
  const resume = () => {
    if (!calm.matches && !userPaused) film.play().catch(() => { /* Play stays available. */ });
  };
  film.removeAttribute('controls');
  button.hidden = false;
  film.addEventListener('play', sync);
  film.addEventListener('pause', sync);
  film.addEventListener('click', toggle);
  button.addEventListener('click', toggle);
  new IntersectionObserver(entries => {
    for (const entry of entries) {
      inView = entry.isIntersecting;
      if (inView) resume();
      else film.pause();
    }
  }, { threshold: .35 }).observe(film);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) film.pause();
    else if (inView) resume();
  });
  sync();
}
setupFilm();
