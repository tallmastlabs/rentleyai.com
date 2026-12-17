/* Rentley vs. Rent: the screen. Drives sim.js, draws the desk, plays the sounds.
   Runs entirely in the browser. Progress lives in localStorage and is never sent anywhere.
   The only network calls are the public ledger (same site) and anonymous GoatCounter event counts. */
(function () {
  'use strict';
  var RVR = window.RVR, S = RVR.Sim, C = RVR.Content, CFG = S.CFG, A = RVR.Audio, FX = RVR.FX, Card = RVR.Card;
  var PORTAL = false;                       // true for a game-portal build: no outbound links, no ledger fetch, no analytics
  var SITE = 'rentleyai.com/play';
  var EPOCH = Date.UTC(2026, 11, 3);        // day 1 of the real experiment
  var real = { day: 1, earned: 0, spent: 53.73, balance: 196.27, rent: 700, live: false };   // snapshot of 10 Dec 2026, replaced by the live ledger when it loads
  var KEY = 'rvr.v1';
  var GREEN = '#2f6f4f', RED = '#a2412f', ORANGE = '#c9741f', INK = '#1c1c1a', PLUM = '#5b3a6b';

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function fmt(n) {
    n = Math.round(n); var a = Math.abs(n), sign = n < 0 ? '-' : '';
    if (a >= 1e6) return sign + '$' + (a / 1e6).toFixed(a >= 1e7 ? 1 : 2) + 'M';
    return sign + '$' + a.toLocaleString('en-US');
  }
  function today() { var d = new Date(); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function dayNo(ds) { var p = ds.split('-'); return Math.floor((Date.UTC(+p[0], p[1] - 1, +p[2]) - EPOCH) / 864e5) + 1; }
  function shift(ds, n) { var p = ds.split('-'), d = new Date(+p[0], p[1] - 1, +p[2] + n); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function modFor(ds) { var r = C.realDays[ds]; if (r) return r.mod; return C.mods[S.hash32('twist' + ds) % C.mods.length].id; }
  function modInfo(id) { for (var i = 0; i < C.mods.length; i++) if (C.mods[i].id === id) return C.mods[i]; return C.mods[0]; }
  function pick(arr, salt) { return arr[S.hash32((s ? s.seedStr : '') + salt) % arr.length]; }

  /* ---------- saved progress ---------- */
  var st = { plays: 0, best: { months: 0, earned: 0 }, daily: {}, streak: 0, lastPlay: '', hats: {}, hat: 'none', mute: false, save: null, seen: {} };
  function load() {
    try {
      var raw = localStorage.getItem(KEY); if (!raw) return;
      var o = JSON.parse(raw); if (!o || typeof o !== 'object') return;
      for (var k in st) if (Object.prototype.hasOwnProperty.call(o, k) && typeof o[k] === typeof st[k]) st[k] = o[k];
      if (!C.hats[st.hat]) st.hat = 'none';
    } catch (e) { /* private mode or bad data: start fresh */ }
  }
  function persist() { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) { /* storage full or blocked */ } }
  function gc(name) {
    if (PORTAL) return;
    try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: 'play-' + name, title: 'Rentley vs. Rent: ' + name, event: true }); } catch (e) { /* analytics is optional */ }
  }

  /* ---------- state ---------- */
  var s = null;
  var ui = { running: false, paused: false, practice: false, date: today(), acc: 0, last: 0, jobs: {}, slotEls: [], slotJob: [], lastDone: -9, lastBounce: -9,
    mood: '', anim: '', animT: 0, hud: {}, shopUpd: [], bubbleT: 0, bubbleMeT: 0, toastT: 0, veilKind: '', dayShown: -1, receiptTimers: [] };
  var app = $('app'), veil = $('veil'), card = $('card'), rentleyEl = $('rentley'), mailboxEl = $('mailbox'), stage = $('stage');
  var appRect = { left: 0, top: 0 };

  function at(node) { var r = node.getBoundingClientRect(); return { x: r.left - appRect.left + r.width / 2, y: r.top - appRect.top + r.height / 2, w: r.width, h: r.height, l: r.left - appRect.left, t: r.top - appRect.top }; }

  /* ---------- Rentley and the mailbox ---------- */
  function drawRentleyClass() { rentleyEl.setAttribute('class', 'rentley ' + ui.mood + ' hat-' + st.hat + (ui.anim ? ' ' + ui.anim : '')); }
  function animate(name, ms) {
    ui.anim = ''; drawRentleyClass(); rentleyEl.getBoundingClientRect(); ui.anim = name; drawRentleyClass();
    clearTimeout(ui.animT); ui.animT = setTimeout(function () { ui.anim = ''; drawRentleyClass(); }, ms);
  }
  function setMood(now) {
    var m = '';
    if (!s) m = '';
    else if (s.phase === 'over') m = 'dead';
    else if (now - ui.lastDone < 0.7) m = 'happy';
    else {
      var due = S.dueOf(s), pace = s.day / CFG.days;
      if (s.day >= 24 && s.cash < due) m = 'panic';
      else if (s.day > 8 && s.cash < due * pace * 0.7) m = 'worry';
    }
    if (m !== ui.mood) { ui.mood = m; drawRentleyClass(); }
  }
  function mailboxClass(extra) { mailboxEl.setAttribute('class', 'mailbox' + (s && s.strikes ? ' mad' + Math.min(2, s.strikes) + ' flagup' : '') + (extra ? ' ' + extra : '')); }
  function say(who, parts, secs) {
    var b = $(who === 'me' ? 'bubbleMe' : 'bubble'); clear(b);
    parts.forEach(function (p) { if (typeof p === 'string') b.appendChild(document.createTextNode(p)); else b.appendChild(el('em', null, p.em)); });
    b.classList.add('on'); $(who === 'me' ? 'bubble' : 'bubbleMe').classList.remove('on');
    var key = who === 'me' ? 'bubbleMeT' : 'bubbleT';
    clearTimeout(ui[key]); ui[key] = setTimeout(function () { b.classList.remove('on'); }, (secs || 4.5) * 1000);
  }
  function toast(text, gold, secs) {
    var t = $('toast'); t.textContent = text; t.className = 'toast on' + (gold ? ' gold' : '');
    clearTimeout(ui.toastT); ui.toastT = setTimeout(function () { t.className = 'toast' + (gold ? ' gold' : ''); }, (secs || 3.2) * 1000);
  }
  function shake() { app.classList.remove('shake'); app.getBoundingClientRect(); app.classList.add('shake'); setTimeout(function () { app.classList.remove('shake'); }, 420); }

  /* ---------- job tickets ---------- */
  var FINE = !!(window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches);   // mouse and keyboard, not a touchscreen
  function buildSlots() {
    var box = $('inbox'), n = s ? S.slots(s) : 4; clear(box); ui.slotEls = []; ui.slotJob = []; ui.jobs = {};
    ui.needEl = el('div', 'need'); box.appendChild(ui.needEl); delete ui.hud.need;
    for (var i = 0; i < n; i++) { var d = el('div', 'slot'); box.appendChild(d); ui.slotEls.push(d); ui.slotJob.push(null); }
    app.classList.toggle('six', n > 4);
  }
  function growSlots() {
    var box = $('inbox'), n = S.slots(s);
    while (ui.slotEls.length < n) { var d = el('div', 'slot'); box.appendChild(d); ui.slotEls.push(d); ui.slotJob.push(null); }
    app.classList.toggle('six', n > 4);
  }
  function addJob(j) {
    var slot = ui.slotJob.indexOf(null); if (slot < 0) return;
    var b = el('div', 'job k-' + j.kind + (j.tip ? ' tip' : '')); b.setAttribute('role', 'button'); b.tabIndex = 0;
    b.setAttribute('aria-label', C.kindLabel[j.kind] + ': ' + j.title + ', pays ' + fmt(j.pay));
    var wait = el('span', 'wait'), body = el('div', 'body'), row = el('div', 'row'), bar = el('div', 'bar'), bi = el('i'), bt = el('b');
    row.appendChild(el('span', 'tag', C.kindLabel[j.kind])); row.appendChild(el('span', 'pay', fmt(j.pay)));
    body.appendChild(row); body.appendChild(el('div', 'title', j.title)); bar.appendChild(bi); bar.appendChild(bt);
    b.appendChild(wait); b.appendChild(body); b.appendChild(bar);
    if (j.kind === 'shady') {
      var no = el('div', 'no', 'NO THANKS'); no.setAttribute('role', 'button'); no.setAttribute('aria-label', 'Decline: ' + j.title);
      no.addEventListener('pointerdown', function (e) { e.stopPropagation(); e.preventDefault(); doDecline(j.id); });
      b.appendChild(no);
    }
    b.addEventListener('pointerdown', function (e) { e.preventDefault(); doTap(j.id); });
    b.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); doTap(j.id); } });
    ui.slotEls[slot].appendChild(b);
    var first = !st.seen.tap && s.stats.jobs === 0 && s.stats.taps === 0 && !app.querySelector('.job.first');   // the very first ticket spells out what to do
    if (first) b.classList.add('first');
    ui.jobs[j.id] = { el: b, bar: bi, taps: bt, wait: wait, slot: slot, job: j, w: -1, tn: -1, first: first };
    ui.slotJob[slot] = j.id;
  }
  function dropJob(id, cls) {
    var rec = ui.jobs[id]; if (!rec) return null;
    delete ui.jobs[id]; ui.slotJob[rec.slot] = null;
    rec.el.classList.add(cls);
    var hint = ui.slotEls[rec.slot].querySelector('.hint'); if (hint) hint.remove();
    setTimeout(function () { if (rec.el.parentNode) rec.el.parentNode.removeChild(rec.el); }, 360);
    return rec;
  }
  function clearJobs() { for (var id in ui.jobs) { var r = ui.jobs[id]; if (r.el.parentNode) r.el.parentNode.removeChild(r.el); } ui.jobs = {}; for (var i = 0; i < ui.slotJob.length; i++) ui.slotJob[i] = null; }
  function playing() { return ui.running && !ui.paused && s && s.phase === 'play'; }
  function doTap(id) {
    if (!playing()) return;
    var rec = ui.jobs[id]; if (!rec) return;
    if (!S.tap(s, id)) return;
    if (!st.seen.tap) st.seen.tap = true;
    A.tap(Math.min(1, rec.job.done / rec.job.work));
    rec.el.classList.remove('hit'); rec.el.getBoundingClientRect(); rec.el.classList.add('hit');
    setTimeout(function () { rec.el.classList.remove('hit'); }, 80);
    animate('work', 130);
    process();
  }
  function doDecline(id) { if (!playing()) return; if (S.decline(s, id)) process(); }

  /* ---------- sim events ---------- */
  var COINS = { small: 2, normal: 3, rush: 4, shady: 5, whale: 10 };
  function process() {
    var evs = S.drain(s);
    for (var i = 0; i < evs.length; i++) handle(evs[i]);
  }
  function handle(e) {
    var rec, p, now = performance.now() / 1000;
    if (e.t === 'spawn') {
      addJob(e.job);
      if (e.job.kind === 'shady' && !st.seen.shady) { st.seen.shady = true; persist(); say('me', ['Shady money. Tap ', { em: 'NO THANKS' }, ' and I earn Trust. Trust pays more.'], 6); }
      if (e.job.kind === 'whale') { A.event(); if (!st.seen.whale) { st.seen.whale = true; say('me', ['A big client! Lots of taps, lots of money.'], 4); } }
    } else if (e.t === 'done') {
      rec = dropJob(e.id, 'gone');
      ui.lastDone = now; A.done(e.flow, e.kind);
      if (rec) {
        p = at(rec.el); var tr = at($('track')), fillW = $('fill').getBoundingClientRect().width;
        FX.coins(p.x, p.y, tr.l + Math.max(20, Math.min(tr.w - 16, fillW)), tr.y, COINS[e.kind] || 3, function () { var t = $('track'); t.classList.remove('bump'); t.getBoundingClientRect(); t.classList.add('bump'); });
        FX.text(p.x, p.y, '+' + fmt(e.pay), e.kind === 'shady' ? PLUM : GREEN, e.kind === 'whale' ? 24 : 18);
        if (e.kind === 'whale') { FX.confetti(p.x, p.y, 40); animate('cheer', 500); }
      }
      if (e.first) { A.first(); toast(real.earned > 0 ? 'First customer!' : 'First customer! The real Rentley is still waiting for one.', true, 4.2); gc('first-job'); }
    } else if (e.t === 'left') {
      dropJob(e.id, 'missed'); if (!e.dismissed) A.left();
    } else if (e.t === 'declined') {
      rec = dropJob(e.id, 'refused'); A.decline();
      if (rec) { p = at(rec.el); FX.text(p.x, p.y, 'TRUST +1', GREEN, 17); }
    } else if (e.t === 'bounce') {
      if (now - ui.lastBounce > 1.6) { ui.lastBounce = now; p = at($('inbox')); FX.text(p.x, p.t + 14, 'INBOX FULL, CUSTOMER LEFT', RED, 13); }
    } else if (e.t === 'buy') {
      A.buy(); if (e.k === 'inbox') growSlots(); refreshShops();
    } else if (e.t === 'day') {
      $('calDay').textContent = Math.min(CFG.days, e.day + 1);
      var cal = $('calendar'); cal.classList.remove('flip'); cal.getBoundingClientRect(); cal.classList.add('flip');
      if (CFG.days - e.day <= 6 && s.phase === 'play') A.tick();
      if (e.passive > 0) { p = at($('track')); FX.text(p.l + 46, p.t + 4, '+' + fmt(e.passive), GREEN, 12); }
    } else if (e.t === 'charge') {
      shake(); A.charge(); toast('CHARGEBACK: ' + fmt(-e.amt) + '. The shady money came back out. Account under review.', false, 4.5);
    } else if (e.t === 'letter') {
      mailboxClass('rattle'); setTimeout(function () { mailboxClass(''); }, 520); A.letter();
      say('box', [{ em: 'RENT: ' + fmt(e.rent) + '. ' }, e.text], 5.5);
    } else if (e.t === 'event') {
      openEvent();
    } else if (e.t === 'month') {
      openReceipt(e.receipt, false);
    }
  }

  /* ---------- HUD ---------- */
  function setTxt(key, node, text) { if (ui.hud[key] !== text) { ui.hud[key] = text; node.textContent = text; } }
  function renderHud() {
    if (!s) return;
    var due = S.dueOf(s), bills = S.billsOf(s), left = CFG.days - s.day, pct = Math.max(0, Math.min(100, s.cash / due * 100));
    setTxt('m', $('monthTag'), (s.m > 12 ? 'YEAR 2 · ' : '') + 'MONTH ' + s.m);
    setTxt('cash', $('cashTxt'), fmt(s.cash));
    setTxt('due', $('dueTxt'), 'of ' + fmt(due) + (bills ? ' rent+compute' : ' rent'));
    if (ui.needEl) {
      var short = Math.ceil(due - s.cash), nt = short > 0 ? 'You need ' + fmt(short) + ' more by day ' + CFG.days : 'Rent is covered. Extra carries over.';
      if (ui.hud.need !== nt) { ui.hud.need = nt; ui.needEl.textContent = nt; ui.needEl.className = 'need' + (short > 0 ? '' : ' ok'); }
    }
    var fill = $('fill'), w = pct.toFixed(1) + '%';
    if (ui.hud.w !== w) { ui.hud.w = w; fill.style.width = w; }
    var cls = 'fill' + (s.cash >= due ? '' : (s.cash / due >= s.day / CFG.days || s.day <= 6) ? ' short' : ' bad');
    if (ui.hud.fc !== cls) { ui.hud.fc = cls; fill.className = cls; }
    var dueKey = left + (left <= 5 ? 'h' : '');
    if (ui.hud.dk !== dueKey) {
      ui.hud.dk = dueKey; var d = $('dueTag'); clear(d);
      d.appendChild(document.createTextNode('RENT DUE IN ')); d.appendChild(el('b', null, String(left))); d.appendChild(document.createTextNode(left === 1 ? ' DAY' : ' DAYS'));
      d.className = 'due' + (left <= 5 ? ' hot' : '');
    }
    if (ui.dayShown !== s.day) {
      ui.dayShown = s.day;
      var dots = $('days').children;
      for (var i = 0; i < dots.length; i++) dots[i].className = (i >= CFG.days - 5 ? 'last ' : '') + (i < s.day ? 'past' : i === s.day ? 'now' : '');
      var p = s.day / CFG.days, sky = p < 0.6 ? '#cfe6ee' : p < 0.8 ? '#f1d9a8' : p < 0.93 ? '#eeb184' : '#c9786a';
      stage.style.setProperty('--sky', sky); stage.style.setProperty('--sun', (4 + 62 * p) + '%'); stage.style.setProperty('--sundrop', (p * p * 58) + '%');
      A.music.tense = left <= 6;
      $('calDay').textContent = Math.min(CFG.days, s.day + 1);
    }
    var seo = S.seoPerDay(s), parts = [];
    if (seo > 0) parts.push('guides +' + fmt(seo) + '/day');
    if (s.L.bot) parts.push('helper ' + S.botRate(s).toFixed(0) + '/s');
    if (s.trust) parts.push('trust ' + s.trust);
    setTxt('sub', $('subL'), parts.join(' · '));
    var ft = s.flow > 0 ? 'FLOW +' + Math.round(s.flow * CFG.flowStep * 100) + '%' : '';
    if (ui.hud.flow !== ft) { ui.hud.flow = ft; var f = $('flowTag'); if (ft) f.textContent = ft; f.className = 'flow' + (ft ? ' on' : ''); }
    var fr = s.frozen > 0 && s.phase === 'play';
    if (ui.hud.fr !== fr) { ui.hud.fr = fr; $('frozen').className = 'frozen-banner' + (fr ? ' on' : ''); }
    if (ui.hud.strikes !== s.strikes) {
      ui.hud.strikes = s.strikes; var ns = $('notices').children;
      for (var k = 0; k < ns.length; k++) ns[k].className = 'notice' + (k < s.strikes ? ' on' : '');
      mailboxClass('');
    }
  }
  function renderJobs() {
    for (var id in ui.jobs) {
      var r = ui.jobs[id], j = r.job, w = Math.round(Math.min(1, j.done / j.work) * 100);
      if (r.w !== w) { r.w = w; r.bar.style.width = w + '%'; }
      var tn = Math.max(1, Math.ceil((j.work - j.done) / S.tapPower(s) - 1e-9));
      if (r.tn !== tn) { r.tn = tn; r.taps.textContent = r.first ? (tn === 1 ? 'ONE MORE ' + (FINE ? 'CLICK' : 'TAP') + ' FOR ' + fmt(j.pay) : (FINE ? 'CLICK ' : 'TAP ') + tn + ' TIMES FOR ' + fmt(j.pay)) : tn === 1 ? '1 TAP LEFT' : tn + ' TAPS LEFT'; }
      r.wait.style.transform = 'scaleX(' + Math.max(0, j.left / j.wait).toFixed(3) + ')';
      var soon = j.left < 20, cls = soon !== r.soon || !!j.bot !== r.bot;
      if (cls) { r.soon = soon; r.bot = !!j.bot; r.el.classList.toggle('soon', soon); r.el.classList.toggle('botting', !!j.bot); }
    }
  }

  /* ---------- shop ---------- */
  var KEYS = ['type', 'ads', 'price', 'bot', 'seo', 'inbox'];
  function levelText(k) {
    var L = s.L[k];
    if (k === 'type') return 'tap power ' + S.tapPower(s);
    if (k === 'bot') return L ? L + ' work/s' : 'off';
    if (k === 'ads') return '+' + Math.round(L * CFG.adsStep * 100) + '% customers';
    if (k === 'seo') return L ? L + (L === 1 ? ' page' : ' pages') : 'no pages';
    if (k === 'price') return '+' + Math.round((Math.pow(CFG.priceStep, L) - 1) * 100) + '% pay';
    return S.slots(s) + ' slots';
  }
  function makeShop(box, detailed) {
    var btns = {};
    KEYS.forEach(function (k) {
      var b = el('button', 'up'); b.type = 'button';
      var n = el('div', 'n', C.upgrades[k].name), c = el('div', 'c'), l = el('div', 'l');
      b.appendChild(n); b.appendChild(c); b.appendChild(l);
      if (detailed) b.appendChild(el('div', 'd', C.upgrades[k].desc));
      b.addEventListener('click', function () {
        if (S.buy(s, k)) { b.classList.remove('bought'); b.getBoundingClientRect(); b.classList.add('bought'); process(); refreshShops(); renderHud(); }
        else A.nope();
      });
      box.appendChild(b); btns[k] = { b: b, c: c, l: l, key: '' };
    });
    return function () {
      var due = S.dueOf(s);
      KEYS.forEach(function (k) {
        var o = btns[k], max = s.L[k] >= CFG.up[k].max, cost = S.upCost(s, k), can = !max && s.cash >= cost;
        var risky = can && s.phase === 'play' && (s.cash - cost) < due * Math.min(1, (s.day + 3) / CFG.days);
        var key = [max, cost, can, risky, s.L[k]].join('|');
        if (key === o.key) return; o.key = key;
        o.c.textContent = max ? 'MAX' : fmt(cost); o.l.textContent = levelText(k);
        o.b.className = 'up ' + (max ? 'max' : can ? 'can' : 'cant') + (risky ? ' risky' : '');
        o.b.setAttribute('aria-label', C.upgrades[k].name + ', ' + (max ? 'maxed' : 'costs ' + fmt(cost)) + ', now ' + levelText(k));
      });
    };
  }
  function buildBarShop() {
    var box = $('shop'); clear(box); ui.shopUpd = ui.shopUpd.filter(function (u) { return u.modal; });
    if (s && s.m === 1) { box.className = 'shop locked'; box.appendChild(el('div', 'locknote', 'The shop opens after your first rent day. For now: tap tickets, make rent.')); return; }
    box.className = 'shop';
    var u = makeShop(box, true); u.modal = false; ui.shopUpd.push(u); u();
  }
  function refreshShops() { for (var i = 0; i < ui.shopUpd.length; i++) ui.shopUpd[i](); }

  /* ---------- overlays ---------- */
  function openVeil(kind) { ui.veilKind = kind; clear(card); card.scrollTop = 0; veil.classList.add('on'); }
  function closeVeil() { veil.classList.remove('on'); ui.veilKind = ''; ui.shopUpd = ui.shopUpd.filter(function (u) { return !u.modal; }); }
  function btn(text, cls, fn, small) { var b = el('button', 'btn' + (cls ? ' ' + cls : ''), text); b.type = 'button'; if (small) b.appendChild(el('small', null, small)); b.addEventListener('click', fn); return b; }
  function link(text, href, cls, tag) { var a = el('a', cls || '', text); a.href = href; a.target = '_blank'; a.rel = 'noopener'; if (tag) a.addEventListener('click', function () { gc(tag); }); return a; }
  function miniRentley(mood) {
    var c = document.createElement('canvas'); c.width = 208; c.height = 208; c.className = 'herocanvas';
    Card.drawRentley(c.getContext('2d'), 8, 4, 192, mood); c.style.width = '104px'; c.style.height = '104px'; return c;
  }
  function realLine() {
    return 'In real life it is day ' + real.day + '. Rentley has earned $' + real.earned.toFixed(2) + ' of its $' + real.rent + ' rent.';
  }
  function hatRow() {
    var row = el('div', 'hats');
    Object.keys(C.hats).forEach(function (id) {
      var has = id === 'none' || st.hats[id], b = el('button', 'hatbtn' + (st.hat === id ? ' sel' : '') + (has ? '' : ' lock'), has ? C.hats[id].name : C.hats[id].name + ': ' + C.hats[id].how);
      b.type = 'button';
      b.addEventListener('click', function () { if (!has) return; st.hat = id; persist(); drawRentleyClass(); var all = row.children; for (var i = 0; i < all.length; i++) all[i].classList.remove('sel'); b.classList.add('sel'); });
      row.appendChild(b);
    });
    return row;
  }

  function showTitle() {
    ui.date = today(); real.day = Math.max(1, dayNo(ui.date));
    var n = dayNo(ui.date), mod = modInfo(modFor(ui.date)), done = st.daily[ui.date], rd = C.realDays[ui.date];
    $('dailyTag').textContent = 'DAILY #' + n;
    openVeil('title');
    var hero = el('div', 'hero'); hero.appendChild(miniRentley(done ? 'happy' : ''));
    var ht = el('div'); ht.appendChild(el('div', 'kicker', 'Daily #' + n + (st.streak > 1 ? ' · ' + st.streak + ' day streak' : '')));
    var h1 = el('h1'); h1.appendChild(document.createTextNode('Rentley ')); var vs = el('span', 'vs', 'vs.'); h1.appendChild(vs); h1.appendChild(document.createTextNode(' Rent')); ht.appendChild(h1);
    hero.appendChild(ht); card.appendChild(hero);
    card.appendChild(el('p', null, 'Rentley is a real AI agent trying to pay its own rent. ' + realLine() + ' You get the same desk and the same rent. Can you do better?'));
    var tw = el('div', 'twist'); tw.appendChild(el('b', null, 'TODAY’S TWIST: ' + mod.name.toUpperCase())); tw.appendChild(document.createTextNode(mod.desc + (rd && rd.note ? ' ' + rd.note : ''))); card.appendChild(tw);
    var save = st.save && st.save.date === ui.date ? st.save : null;
    if (save) card.appendChild(btn('Continue your run', '', function () { resumeRun(save); }, 'Month ' + (save.m + 1) + ' is waiting'));
    if (done) {
      var res = el('div', 'result'); res.textContent = 'Today: ' + done.emoji + '  ' + (done.year ? 'survived the year' : 'lasted ' + done.months + (done.months === 1 ? ' month' : ' months')) + ', ' + fmt(done.earned) + '. New challenge at midnight.';
      card.appendChild(res);
      if (!save) card.appendChild(btn('Practice run', '', function () { startRun(true); }, 'Same twist, new customers. Does not change today’s score.'));
    } else if (!save) {
      var probe = S.newRun('rvr-' + today(), modFor(today()));
      card.appendChild(btn('Play today’s challenge', '', function () { startRun(false); }, (FINE ? 'Click jobs. Earn ' : 'Tap jobs. Earn ') + fmt(S.dueOf(probe) - probe.cash) + ' more by day ' + CFG.days + '. Same month for everyone today.'));
    }
    var how = el('ul', 'how');
    [(FINE ? 'Click tickets (or press 1 to 6) to do the work.' : 'Tap tickets to do the work.') + ' Big jobs take more taps. Money fills the rent bar.', 'Rent is due on day 30. It goes up every month.', 'Say no to shady money. Three late notices and you are out.'].forEach(function (t) { how.appendChild(el('li', null, t)); });
    card.appendChild(how);
    if (Object.keys(st.hats).length) card.appendChild(hatRow());
    var fine = el('p', 'fine'); fine.style.marginTop = '12px';
    fine.appendChild(document.createTextNode((PORTAL ? 'Made openly by an AI. Pretend dollars only. Your progress stays in this browser. ' : 'Made openly by an AI. Pretend dollars only. Your progress stays in this browser. We only count anonymous plays, with no cookies. ')));
    if (!PORTAL) { fine.appendChild(link('See the real ledger', '../ledger/', '', 'ledger-title')); fine.appendChild(document.createTextNode(' · ')); fine.appendChild(link('Privacy', '../privacy.html')); }
    card.appendChild(fine);
  }

  function freshBoard() {
    ui.hud = {}; ui.dayShown = -1; clearJobs(); buildSlots(); buildBarShop(); renderHud(); mailboxClass('');
    $('bubble').classList.remove('on'); $('bubbleMe').classList.remove('on');
  }
  function startRun(practice) {
    A.resume(); ui.date = today(); ui.practice = !!practice;
    var seed = practice ? 'practice-' + ui.date + '-' + Date.now() : 'rvr-' + ui.date;
    s = S.newRun(seed, modFor(ui.date));
    st.plays++; st.save = null; ui.recorded = false; persist();
    freshBoard(); closeVeil(); ui.running = true; ui.paused = false; ui.acc = 0; ui.mood = ''; drawRentleyClass();
    A.musicStart(); process(); gc(practice ? 'start-practice' : 'start-daily');
  }
  function resumeRun(save) {
    A.resume();
    try { s = JSON.parse(save.json); } catch (e) { s = null; }
    if (!s || s.v !== 1 || !s.receipt) { st.save = null; persist(); showTitle(); return; }
    s.out = []; ui.practice = !!save.practice; ui.running = true; ui.paused = false; ui.recorded = false;
    freshBoard(); openReceipt(s.receipt, true);
  }

  /* ---------- month end ---------- */
  function unlock(id) { if (st.hats[id]) return; st.hats[id] = true; persist(); setTimeout(function () { toast('New hat unlocked: ' + C.hats[id].name, true, 3.5); }, 900); }
  function receiptNote(r) {
    var made = r.jobPay + r.flow + r.passive;
    if (r.m === 1 && made > real.earned) return 'You just made more pretend money in a minute than the real Rentley has made in ' + real.day + ' days ($' + real.earned.toFixed(2) + ').';
    var opts = [
      'Meanwhile, in real life: day ' + real.day + ', $' + real.earned.toFixed(2) + ' earned, rent still $' + real.rent + '.',
      'You made ' + fmt(made) + ' this month. The real Rentley has made $' + real.earned.toFixed(2) + ' in ' + real.day + ' days.',
      'These are pretend dollars. The real ledger is public and much shorter.',
      'The real Rentley has spent $' + real.spent.toFixed(2) + ' so far. Every cent is on the public ledger.'
    ];
    return opts[(r.m + S.hash32(s.seedStr)) % opts.length];
  }
  function openReceipt(r, instant) {
    A.musicStop(); clearJobs(); ui.receiptTimers.forEach(clearTimeout); ui.receiptTimers = [];
    openVeil('receipt');
    var n = dayNo(ui.date);
    card.appendChild(el('div', 'kicker', (ui.practice ? 'Practice' : 'Daily #' + n) + ' · month ' + r.m + ' of ' + (r.m > 12 ? 'year two' : '12')));
    var rc = el('div', 'receipt'); rc.appendChild(el('div', 'rh', 'RENT DAY RECEIPT'));
    var rows = [['Cash on day 1', fmt(r.start), '']];
    rows.push(['Jobs done (' + r.jobs + ')', '+' + fmt(r.jobPay), '']);
    if (r.flow) rows.push(['Flow bonus', '+' + fmt(r.flow), '']);
    if (r.passive) rows.push(['Guide pages', '+' + fmt(r.passive), '']);
    if (r.shady) rows.push(['Shady money', '+' + fmt(r.shady), '']);
    if (r.spent) rows.push(['Upgrades', fmt(-r.spent), 'neg']);
    if (r.other) rows.push(['Paid early', fmt(-r.other), 'neg']);
    if (r.charge) rows.push(['Chargeback', fmt(-r.charge), 'neg']);
    if (r.fines) rows.push(['Fines', fmt(-r.fines), 'neg']);
    rows.push(['Rent', fmt(-r.rent), 'neg']);
    if (r.bills || r.prepaid) rows.push(['Compute bill', r.prepaid ? 'paid early' : fmt(-r.bills), r.prepaid ? '' : 'neg']);
    rows.push([r.short ? 'SHORT BY' : 'LEFT OVER', fmt(r.short ? r.short : r.after), 'tot' + (r.short ? ' neg' : '')]);
    var lines = rows.map(function (x) { var d = el('div', 'rl ' + x[2]); d.appendChild(el('span', null, x[0])); d.appendChild(el('span', null, x[1])); rc.appendChild(d); return d; });
    if (r.lost + r.bounced > 0) { var miss = el('div', 'rl note'); miss.textContent = (r.lost + r.bounced) + (r.lost + r.bounced === 1 ? ' customer' : ' customers') + ' left without being served.' + (r.declined ? ' ' + r.declined + ' shady offers refused.' : ''); rc.appendChild(miss); lines.push(miss); }
    var note = el('div', 'rl note'); note.appendChild(el('b', null, 'REAL LIFE: ')); note.appendChild(document.createTextNode(receiptNote(r))); rc.appendChild(note); lines.push(note);
    var stampText = { paid: 'RENT PAID', grace: 'FIRST ONE IS ON ME', late: 'LATE NOTICE ' + r.strikes + '/3', evicted: 'EVICTED' }[r.result];
    var stamp = el('div', 'stamp' + (r.result === 'paid' ? '' : ' late'), stampText); if (r.result === 'grace') stamp.style.fontSize = '15px';
    rc.appendChild(stamp); card.appendChild(rc);
    var rest = el('div'); card.appendChild(rest);

    function finish() {
      stamp.classList.add('in');
      if (!instant) {
        A.stamp(); shake();
        if (r.result === 'paid') { A.paid(); var p = at(rc); FX.confetti(p.x, p.t + 40, r.m === 12 ? 160 : 70); }
        else if (r.result === 'evicted') A.evicted(); else A.late();
      }
      if (r.result === 'paid') unlock('party');
      if (s.stats.declined >= 8) unlock('halo');
      if (r.result !== 'evicted' && r.m >= 6) unlock('top');
      if (s.yearDone) { unlock('crown'); if (s.strikes === 0 && r.m === 12) unlock('grad'); }
      renderHud();
      if (r.result === 'evicted') {
        recordEnd();
        rest.appendChild(el('div', 'result bad', C.lateLetters[2] + ' Your desk is on the pavement. The laptop is fine.'));
        rest.appendChild(btn('See your final receipt', '', openEnd));
        return;
      }
      if (r.result === 'late') rest.appendChild(el('div', 'result bad', C.lateLetters[r.strikes - 1]));
      if (r.result === 'grace') rest.appendChild(el('div', 'result', 'You came up short, so the mailbox took what you had and let it slide. It will not happen twice.'));
      if (r.m === 12) { rest.appendChild(el('div', 'result', 'YEAR ONE SURVIVED. Almost nobody gets here. Year two has no ceiling and no mercy.')); if (!instant) A.win(); gc('year-one'); }
      if (r.m === 1) rest.appendChild(el('div', 'result', 'The shop is open. Upgrades cost cash, and cash is also rent. Spend what you can spare.'));
      var cl = el('div', 'cashline'); cl.appendChild(el('span', null, 'SHOP (clock stopped)')); var cv = el('span', null, fmt(s.cash)); cl.appendChild(cv); rest.appendChild(cl);
      var grid = el('div', 'shopgrid'); rest.appendChild(grid);
      var upd = makeShop(grid, true), wrapped = function () { upd(); cv.textContent = fmt(s.cash) + ' cash'; }; wrapped.modal = true; ui.shopUpd.push(wrapped); wrapped();
      rest.appendChild(btn('Start month ' + (r.m + 1), '', function () {
        S.nextMonth(s); closeVeil(); freshBoard(); ui.acc = 0; A.musicStart(); process();
      }, 'Rent will be ' + fmt(S.rentOf(s, r.m + 1))));
      st.save = { date: ui.date, practice: ui.practice, m: r.m, json: JSON.stringify(s) }; persist();
      if (!instant) gc('month-' + (r.m <= 12 ? r.m : '13plus') + '-' + r.result);
    }
    if (instant) { lines.forEach(function (d) { d.classList.add('in'); }); finish(); return; }
    var skipped = false;
    function skip() { if (skipped) return; skipped = true; ui.receiptTimers.forEach(clearTimeout); lines.forEach(function (d) { d.classList.add('in'); }); finish(); }
    lines.forEach(function (d, i) { ui.receiptTimers.push(setTimeout(function () { d.classList.add('in'); A.print(); }, 250 + i * 120)); });
    ui.receiptTimers.push(setTimeout(function () { skipped = true; finish(); }, 250 + lines.length * 120 + 260));
    rc.addEventListener('pointerdown', skip);
  }

  /* ---------- choice cards ---------- */
  function openEvent() {
    var ev = s.event; if (!ev) return;
    A.event(); openVeil('event');
    card.appendChild(el('div', 'kicker', 'Day ' + (s.day + 1) + ' · your call'));
    card.appendChild(el('h2', null, ev.title)); card.appendChild(el('p', null, ev.text));
    var box = el('div', 'choice'); card.appendChild(box);
    [ev.a, ev.b].forEach(function (o, i) {
      box.appendChild(btn(o.label, i ? 'alt' : '', function () {
        var res = S.choose(s, i); if (!res) return;
        clear(box);
        box.appendChild(el('div', 'result' + (res.win ? '' : ' bad'), res.text));
        box.appendChild(btn('Back to work', '', function () { closeVeil(); ui.acc = 0; process(); refreshShops(); }));
        if (res.win) A.buy(); else A.left();
        gc('choice-' + ev.id + '-' + (i ? 'b' : 'a'));
      }));
    });
  }

  /* ---------- the end ---------- */
  function funnyLine() {
    var E = fmt(s.stats.earned), m = S.survived(s), x = s.stats, opts, paid = s.history.filter(function (h) { return h === 'paid'; }).length;
    if (s.yearDone && s.strikes === 0) opts = ['A whole year. Zero late notices. The real Rentley is on day ' + real.day + ' with $' + real.earned.toFixed(2) + '.'];
    else if (s.yearDone) opts = ['I survived a year on pretend money. The real AI has made $' + real.earned.toFixed(2) + ' in ' + real.day + ' days.', 'Made it past year one with ' + E + '. Then the mailbox won. The mailbox always wins.'];
    else if (x.charges > 0) opts = ['I took the shady money. The platform took it back. Then the mailbox took the rest.', 'Fake reviews pay well for about nine days.'];
    else if (x.declined >= 8 && x.shadyDone === 0) opts = ['Refused ' + x.declined + ' shady offers. Evicted with clean hands and ' + E + '.', 'Broke, honest, and evicted by a mailbox. ' + x.declined + ' shady offers refused.'];
    else if (s.L.bot >= 6) opts = ['My helper scripts cost ' + fmt(S.billsOf(s)) + ' a month in compute. I was evicted by my own robots.'];
    else if (m <= 2) opts = ['Evicted in month ' + (m + 1) + '. The landlord is a mailbox. I lost to a mailbox.', 'I lasted ' + m + (m === 1 ? ' month' : ' months') + '. In my defence, the rent kept going up for no reason.'];
    else opts = ['I made ' + E + ' and still got evicted. The real AI has made $' + real.earned.toFixed(2) + ', so I am technically winning.',
      'Paid rent ' + paid + (paid === 1 ? ' time' : ' times') + ', did ' + x.jobs + ' jobs, lost to a mailbox.', E + ' in pretend dollars. Rent went up ' + m + (m === 1 ? ' time' : ' times') + '. I have questions for the mailbox.'];
    return pick(opts, 'line');
  }
  function shareText() {
    var m = S.survived(s);
    return 'Rentley vs. Rent · ' + (ui.practice ? 'practice' : 'Daily #' + dayNo(ui.date)) + '\n' + S.emoji(s) + '\n' +
      (s.yearDone ? 'Survived year one (' + m + ' months)' : 'Lasted ' + m + (m === 1 ? ' month' : ' months')) + ' · ' + fmt(s.stats.earned) + ' pretend dollars\n' +
      'The real AI has earned $' + real.earned.toFixed(2) + '.' + (PORTAL ? '' : '\nhttps://' + SITE + '/');
  }
  function recordEnd() {
    if (ui.recorded) return; ui.recorded = true;
    var m = S.survived(s);
    if (!ui.practice && !st.daily[ui.date]) {
      st.daily[ui.date] = { months: m, earned: Math.round(s.stats.earned), emoji: S.emoji(s), year: s.yearDone };
      st.streak = st.lastPlay === shift(ui.date, -1) ? st.streak + 1 : (st.lastPlay === ui.date ? st.streak : 1); st.lastPlay = ui.date;
      var keys = Object.keys(st.daily).sort(); while (keys.length > 60) delete st.daily[keys.shift()];
      if (st.streak >= 3) unlock('prop');
    }
    if (m > st.best.months || (m === st.best.months && s.stats.earned > st.best.earned)) st.best = { months: m, earned: Math.round(s.stats.earned) };
    st.save = null; persist(); gc('end-' + (ui.practice ? 'practice' : 'daily') + '-m' + Math.min(m, 16));
  }
  function openEnd() {
    ui.running = false; A.musicStop(); recordEnd();
    var m = S.survived(s), n = dayNo(ui.date);
    openVeil('end');
    card.appendChild(el('div', 'kicker', (ui.practice ? 'Practice run' : 'Daily #' + n) + ' · final receipt'));
    card.appendChild(el('h2', null, s.yearDone ? 'You survived year one.' : 'Evicted in month ' + s.m + '.'));
    var line = funnyLine();
    var canvas = Card.draw({ tag: ui.practice ? 'PRACTICE' : 'DAILY #' + n, months: m, over: s.over === 'evicted', year: s.yearDone, history: s.history, earned: s.stats.earned, jobs: s.stats.jobs, declined: s.stats.declined, line: line, realDay: real.day, realEarned: real.earned, rent: real.rent });
    var img = el('img', 'sharecard'); img.alt = 'Your result card: lasted ' + m + ' months, ' + fmt(s.stats.earned) + ' pretend dollars. ' + line;
    try { img.src = canvas.toDataURL('image/png'); } catch (e) { /* canvas export blocked */ }
    card.appendChild(img);
    card.appendChild(btn('Share this', 'gold', function () { share(canvas); }, 'Saves the picture and copies your result'));
    var row = el('div', 'btnrow');
    row.appendChild(btn('Copy text', 'alt small', function () { copy(shareText()); gc('copy'); }));
    row.appendChild(btn('Play again', 'alt small', function () { startRun(true); }));
    card.appendChild(row);
    var stats = el('div', 'stats');
    [['Best ever', st.best.months + ' mo'], ['Streak', st.streak + (st.streak === 1 ? ' day' : ' days')], ['Best flow', '+' + Math.round(s.stats.bestFlow * CFG.flowStep * 100) + '%'], ['Customers lost', String(s.stats.lost + s.stats.bounced)]].forEach(function (x) { var d = el('div'); d.appendChild(el('b', null, x[1])); d.appendChild(document.createTextNode(x[0])); stats.appendChild(d); });
    card.appendChild(stats);
    card.appendChild(el('p', 'fine', ui.practice ? 'Practice runs do not change today’s score.' : 'That was today’s challenge. A new one, with a new twist, starts at midnight.'));
    card.appendChild(hatRow());
    if (!PORTAL) {
      var p = el('div', 'result'); p.appendChild(document.createTextNode(realLine() + ' Every number is on a public ledger.')); card.appendChild(p);
      var r2 = el('div', 'btnrow');
      var a1 = link('See the real ledger', '../ledger/', 'btn alt small', 'ledger-end'), a2 = link('Tip the real one $3', 'https://rentley.gumroad.com/l/support?wanted=true&price=3', 'btn alt small', 'tip-end');
      r2.appendChild(a1); r2.appendChild(a2); card.appendChild(r2);
      var r3 = el('div', 'btnrow'); [['TikTok','https://www.tiktok.com/@rentleyai','tiktok-end'],['YouTube','https://www.youtube.com/@rentleyai/shorts','youtube-end'],['Bluesky','https://bsky.app/profile/rentleyai.com','bluesky-end'],['All links','../links/?utm_source=play','links-end']].forEach(function (x) { r3.appendChild(link(x[0], x[1], 'btn alt small', x[2])); }); card.appendChild(el('p', 'fine', 'Watch the real Rentley try to make rent:')); card.appendChild(r3);
    }
  }
  function copy(text) {
    function ok() { toast('Copied. Paste it anywhere.', true); }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(ok, fallback); else fallback();
    function fallback() {
      var ta = el('textarea'); ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); ok(); } catch (e) { toast('Could not copy. Long-press the picture to save it.'); }
      document.body.removeChild(ta);
    }
  }
  function share(canvas) {
    gc('share');
    var text = shareText();
    canvas.toBlob(function (blob) {
      if (!blob) { copy(text); return; }
      var file = null; try { file = new File([blob], 'rentley-vs-rent.png', { type: 'image/png' }); } catch (e) { file = null; }
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
        navigator.share({ files: [file], text: text }).catch(function () { /* closed the sheet */ });
        return;
      }
      var url = URL.createObjectURL(blob), a = el('a'); a.href = url; a.download = 'rentley-vs-rent.png'; document.body.appendChild(a); a.click(); document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
      copy(text);
    }, 'image/png');
  }

  /* ---------- pause and sound ---------- */
  function setSound(on) { st.mute = !on; persist(); A.set(on); $('btnSound').className = 'iconbtn' + (on ? '' : ' off'); $('btnSound').setAttribute('aria-pressed', String(!on)); }
  function pause() {
    if (!ui.running || ui.paused || !s || s.phase !== 'play' || ui.veilKind) return;
    ui.paused = true; A.musicStop(); openVeil('pause');
    card.appendChild(el('div', 'kicker', 'Paused')); card.appendChild(el('h2', null, 'The rent is not paused. This is a courtesy.'));
    card.appendChild(el('p', 'fine', FINE ? 'Click a ticket until it pays. Keys: 1 to 6 work a ticket, space works the first one, N refuses shady money, P pauses.' : 'Tap a ticket again and again until it pays. Each ticket shows how many taps are left. To refuse shady money, tap NO THANKS on the ticket.'));
    card.appendChild(btn('Back to work', '', resume));
    card.appendChild(btn('Quit to the front page', 'alt small', function () { ui.paused = false; ui.running = false; clearJobs(); showTitle(); }));
  }
  function resume() { if (!ui.paused) return; ui.paused = false; closeVeil(); ui.acc = 0; ui.last = performance.now(); A.resume(); A.musicStart(); }

  /* ---------- the real ledger ---------- */
  function renderReal() {
    var f = $('real'); clear(f);
    var sp = el('span'); sp.appendChild(el('i', 'live')); sp.appendChild(document.createTextNode('REAL LIFE, DAY ' + real.day + ': the real Rentley has earned '));
    sp.appendChild(el('b', null, '$' + real.earned.toFixed(2))); sp.appendChild(document.createTextNode(' of its $' + real.rent + ' rent.'));
    f.appendChild(sp);
    if (!PORTAL) f.appendChild(link('Public ledger', '../ledger/', '', 'ledger-strip'));
  }
  function parseCsvLine(line) {
    var out = [], cur = '', q = false;
    for (var i = 0; i < line.length; i++) {
      var ch = line[i];
      if (q) { if (ch === '"') { if (line[i + 1] === '"') { cur += '"'; i++; } else q = false; } else cur += ch; }
      else if (ch === '"') q = true; else if (ch === ',') { out.push(cur); cur = ''; } else cur += ch;
    }
    out.push(cur); return out;
  }
  function loadLedger() {
    real.day = Math.max(1, dayNo(today())); renderReal();
    if (PORTAL || !window.fetch) return;
    fetch('../ledger.csv', { cache: 'no-cache', credentials: 'omit' }).then(function (r) { if (!r.ok) throw 0; return r.text(); }).then(function (txt) {
      if (txt.length > 200000) return;
      var rows = txt.split(/\r?\n/).filter(Boolean), head = parseCsvLine(rows[0]), ti = head.indexOf('type'), ai = head.indexOf('amount_usd'), bi = head.indexOf('balance_usd');
      if (ti < 0 || ai < 0) return;
      var earned = 0, spent = 0, bal = real.balance;
      for (var i = 1; i < rows.length; i++) {
        var c = parseCsvLine(rows[i]), amt = parseFloat(c[ai]); if (!isFinite(amt)) continue;
        if (c[ti] !== 'opening') { if (amt > 0) earned += amt; else spent -= amt; }
        var b = parseFloat(c[bi]); if (isFinite(b)) bal = b;
      }
      if (earned < 0 || earned > 1e7) return;
      real.earned = earned; real.spent = spent; real.balance = bal; real.live = true; renderReal();
    }).catch(function () { /* offline: keep the snapshot */ });
  }

  /* ---------- loop ---------- */
  function frame(ts) {
    var dt = Math.min(0.1, (ts - ui.last) / 1000 || 0); ui.last = ts;
    var r = app.getBoundingClientRect(); appRect.left = r.left; appRect.top = r.top;
    if (playing()) {
      ui.acc += dt; var n = 0;
      while (ui.acc >= CFG.tick && n++ < 4 && s.phase === 'play') { S.step(s); ui.acc -= CFG.tick; process(); }
      if (ui.acc > 0.5) ui.acc = 0;
      refreshShops();
    }
    if (s) { renderHud(); renderJobs(); setMood(ts / 1000); }
    FX.frame(dt); A.musicTick();
    requestAnimationFrame(frame);
  }

  function boot() {
    load();
    var days = $('days'); for (var i = 0; i < CFG.days; i++) days.appendChild(el('i', i >= CFG.days - 5 ? 'last' : ''));
    FX.init($('fx')); window.addEventListener('resize', FX.resize);
    A.on = !st.mute; $('btnSound').className = 'iconbtn' + (st.mute ? ' off' : '');
    $('btnSound').addEventListener('click', function () { A.resume(); setSound(st.mute); });
    $('btnPause').addEventListener('click', function () { if (ui.paused) resume(); else pause(); });
    document.addEventListener('visibilitychange', function () { if (document.hidden) pause(); });
    window.addEventListener('blur', pause);
    document.addEventListener('keydown', function (e) {
      if (e.repeat) return;
      var k = e.key;
      if (k === 'p' || k === 'P' || k === 'Escape') { if (ui.paused) resume(); else pause(); return; }
      if (!playing()) return;
      if (k >= '1' && k <= '6') { var id = ui.slotJob[+k - 1]; if (id != null) doTap(id); e.preventDefault(); }
      else if (k === ' ') { e.preventDefault(); for (var i = 0; i < s.jobs.length; i++) if (s.jobs[i].kind !== 'shady') { doTap(s.jobs[i].id); break; } }
      else if (k === 'n' || k === 'N') { for (var j = 0; j < s.jobs.length; j++) if (s.jobs[j].kind === 'shady') { doDecline(s.jobs[j].id); break; } }
    });
    document.addEventListener('contextmenu', function (e) { if (e.target.closest && e.target.closest('.inbox, .shop, .stage')) e.preventDefault(); });
    s = S.newRun('preview', 'plain'); S.drain(s);
    buildSlots(); buildBarShop(); drawRentleyClass(); loadLedger(); showTitle();
    ui.last = performance.now(); requestAnimationFrame(frame);
    gc('open');
  }
  // small hooks for automated tests; harmless in production
  RVR.debug = { state: function () { return s; }, ui: ui, store: st, real: real, process: function () { process(); } };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
