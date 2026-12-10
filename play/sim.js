/* Rentley vs. Rent: the rules. Pure and deterministic: same seed plus same inputs gives the same run.
   No DOM, no timers, no network. The screen (game.js) and the balance tests both drive this file. */
(function (root) {
  'use strict';
  var RVR = root.RVR = root.RVR || {};
  var C = RVR.Content;

  var CFG = {
    tick: 0.1, days: 30,
    dayTicks: [14, 20, 25],          // month 1 is quick (42 s), month 2 is 60 s, the rest 75 s
    seedCash: 250,                   // the real seed
    rent0: 700, rentG1: 1.26, rentG: 1.36, rentTurn: 5,         // the real rent target; everything else stays flat, so only your upgrades beat it
    pay0: 44, payG: 1,
    work0: 4, workG: 1, priceWork: 1.08,  // pricier jobs are bigger jobs
    spawn: [2.0, 1.9, 1.9], spawnG: 1, spawnMin: 1.3,
    eventDay: 12, adsStep: 0.18, priceStep: 1.12,
    kinds: {
      small:  { pay: 0.5,  work: 0.5,  wait: 8 },
      normal: { pay: 1.0,  work: 1.0,  wait: 10 },
      rush:   { pay: 1.6,  work: 0.75, wait: 4.5 },
      whale:  { pay: 5.0,  work: 4.0,  wait: 18 },
      shady:  { pay: 3.5,  work: 0.5,  wait: 8 }
    },
    up: {
      type:  { base: 60,  g: 1.55, max: 10 },
      bot:   { base: 150, g: 1.6,  max: 10 },
      ads:   { base: 120, g: 1.6,  max: 10 },
      seo:   { base: 110, g: 1.6,  max: 10 },
      price: { base: 240, g: 1.75, max: 10 },
      inbox: { base: 400, g: 3,    max: 1 }
    },
    botRate: 1.0,                    // work per second per level
    botBill: 25, botBillPow: 1.6,    // monthly compute = 25 * level^1.6
    seoDay: 0.16, seoWarm: 18,       // income per page per day in base-pay units; days to warm up
    flowMax: 10, flowStep: 0.03, flowTicks: 30,
    trustStep: 0.02, trustMax: 10
  };

  /* ---------- seeded random numbers ---------- */
  function hash32(str) {
    var h = 2166136261 >>> 0;
    for (var i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  function mix(a, b) {
    var h = (a ^ Math.imul((b + 0x9e3779b9) | 0, 0x85ebca6b)) >>> 0;
    h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d); h ^= h >>> 12; h = Math.imul(h, 0x297a2d39); h ^= h >>> 15;
    return h >>> 0;
  }
  function rnd(seed, a, b) { return mix(mix(seed, a | 0), b | 0) / 4294967296; }

  /* ---------- curves ---------- */
  function modIs(s, id) { return s.mod === id; }
  function rentOf(s, m) {
    var r = CFG.rent0 * Math.pow(CFG.rentG1, Math.min(m, CFG.rentTurn) - 1) * Math.pow(CFG.rentG, Math.max(0, m - CFG.rentTurn)) * (modIs(s, 'mood') ? 1.08 : 1);
    var step = r < 2000 ? 50 : r < 20000 ? 100 : 500;
    return Math.round(r / step) * step;
  }
  function basePay(m) { return CFG.pay0 * Math.pow(CFG.payG, m - 1); }
  function baseWork(m) { return CFG.work0 * Math.pow(CFG.workG, m - 1); }
  function dayTicks(m) { return CFG.dayTicks[Math.min(m, 3) - 1]; }
  function upCost(s, k) { var u = CFG.up[k]; return Math.round(u.base * Math.pow(u.g, s.L[k]) / 10) * 10; }
  function tapPower(s) { return 1 + s.L.type; }
  function botRate(s) { return CFG.botRate * s.L.bot; }
  function slots(s) { return 4 + 2 * s.L.inbox; }
  function buff(s, k) { var x = 1; for (var i = 0; i < s.buffs.length; i++) if (s.buffs[i].k === k) x *= s.buffs[i].x; return x; }
  function custMult(s) {
    var x = (1 + CFG.adsStep * s.L.ads) * buff(s, 'cust');
    if (modIs(s, 'viral') && s.m <= 2) x *= 1.3;
    return x;
  }
  function spawnEvery(s) {
    var base = s.m <= 2 ? CFG.spawn[s.m - 1] : Math.max(CFG.spawnMin, CFG.spawn[2] * Math.pow(CFG.spawnG, s.m - 3));
    return base / custMult(s);
  }
  function payMult(s) {
    return Math.pow(CFG.priceStep, s.L.price) * (1 + CFG.trustStep * Math.min(s.trust, CFG.trustMax)) * buff(s, 'pay');
  }
  function billsOf(s) {
    if (s.prepaid) return 0;
    if (modIs(s, 'credit') && s.m <= 3) return 0;
    return Math.round(CFG.botBill * Math.pow(s.L.bot, CFG.botBillPow) / 5) * 5;
  }
  function seoPerDay(s) { return Math.round(s.seoRamp * CFG.seoDay * basePay(s.m)); }
  function dueOf(s) { return rentOf(s, s.m) + billsOf(s); }

  /* ---------- a run ---------- */
  function newRun(seedStr, modId) {
    var seed = hash32(String(seedStr));
    var s = {
      v: 1, seedStr: String(seedStr), seed: seed, mod: modId || 'plain',
      phase: 'play', over: null, yearDone: false,
      m: 1, day: 0, t: 0, gday: 0,
      cash: CFG.seedCash, strikes: 0, trust: 0, heat: 0, shadyTotal: 0,
      flow: 0, lastDone: -999, frozen: 0, prepaid: false,
      L: { type: 0, bot: 0, ads: 0, seo: 0, price: 0, inbox: 0 },
      seoRamp: 0, buffs: [], jobs: [], jobN: 0, nextId: 1, spawnAcc: 0, forceKind: null,
      event: null, eventDone: false, eventOrder: [], receipt: null, history: [],
      stats: { earned: 0, jobs: 0, taps: 0, declined: 0, shadyDone: 0, lost: 0, bounced: 0, bestFlow: 0, charges: 0, whales: 0, paid: 0, spent: 0 },
      ms: null, out: []
    };
    // shuffle the choice cards for this seed
    var n = C.events.length, order = [];
    for (var i = 0; i < n; i++) order.push(i);
    for (i = n - 1; i > 0; i--) { var j = Math.floor(rnd(seed, 9001, i) * (i + 1)); var tmp = order[i]; order[i] = order[j]; order[j] = tmp; }
    s.eventOrder = order;
    startMonth(s);
    return s;
  }
  function newMs(s) {
    return { start: s.cash, jobs: 0, jobPay: 0, flow: 0, passive: 0, shady: 0, tips: 0, other: 0, spent: 0, lost: 0, bounced: 0, declined: 0, charge: 0, fines: 0 };
  }
  function startMonth(s) {
    s.day = 0; s.jobs = []; s.spawnAcc = spawnEvery(s) * 0.6; s.eventDone = false; s.event = null; s.prepaid = false;
    s.ms = newMs(s);
    var letter = s.m <= 12 ? C.letters[s.m - 1] : C.lettersEndless[(s.m - 13) % C.lettersEndless.length];
    s.out.push({ t: 'letter', text: letter, rent: rentOf(s, s.m), m: s.m });
  }

  function makeJob(s) {
    var n = s.jobN++, seed = s.seed, m = s.m;
    var w = { small: 36, normal: 40, rush: 0, whale: 0, shady: 0 };
    if (m >= 2) { w.rush = 12 * (modIs(s, 'rush') ? 2 : 1); w.whale = (4 + 0.5 * Math.min(s.trust, 10)) * (modIs(s, 'whale') ? 2 : 1); w.shady = 9 * (modIs(s, 'spam') ? 2 : 1); }
    if (m === 1 && n === 9) w = { whale: 1 };           // the first big client, on schedule, so everyone meets one
    var kind = 'normal';
    if (s.forceKind) { kind = s.forceKind; s.forceKind = null; }
    else {
      var tot = 0, k; for (k in w) tot += w[k];
      var r = rnd(seed, n, 1) * tot;
      for (k in w) { if (r < w[k]) { kind = k; break; } r -= w[k]; }
    }
    var K = CFG.kinds[kind], titles = C.jobs[kind];
    var title = titles[Math.floor(rnd(seed, n, 2) * titles.length)];
    var variance = 0.85 + 0.3 * rnd(seed, n, 3);
    var pay = basePay(m) * K.pay * variance * (kind === 'shady' ? 1 : payMult(s));
    var tip = false;
    if (kind !== 'shady' && modIs(s, 'tips') && rnd(seed, n, 4) < 0.125) { pay *= 2; tip = true; }
    pay = Math.max(1, Math.round(pay));
    var work = Math.max(1, Math.round(baseWork(m) * K.work * Math.pow(CFG.priceWork, s.L.price)));
    if (m === 1 && kind === 'whale') work = 10;
    return { id: s.nextId++, n: n, kind: kind, title: title, pay: pay, work: work, done: 0, wait: Math.round(K.wait / CFG.tick), left: Math.round(K.wait / CFG.tick), tip: tip };
  }

  function complete(s, j, byBot) {
    var bonus = Math.round(j.pay * CFG.flowStep * s.flow);
    var total = j.pay + bonus;
    s.flow = Math.min(CFG.flowMax, s.flow + 1); s.lastDone = s.t;
    if (s.flow > s.stats.bestFlow) s.stats.bestFlow = s.flow;
    s.cash += total; s.stats.earned += total; s.stats.jobs++;
    s.ms.jobs++; s.ms.flow += bonus;
    if (j.kind === 'shady') { s.heat++; s.shadyTotal += total; s.ms.shady += j.pay; s.stats.shadyDone++; }
    else { s.ms.jobPay += j.pay; }
    if (j.tip) s.ms.tips += Math.round(j.pay / 2);
    if (j.kind === 'whale') s.stats.whales++;
    remove(s, j);
    s.out.push({ t: 'done', id: j.id, kind: j.kind, pay: total, bonus: bonus, flow: s.flow, byBot: !!byBot, first: s.stats.jobs === 1, title: j.title });
  }
  function remove(s, j) { var i = s.jobs.indexOf(j); if (i >= 0) s.jobs.splice(i, 1); }
  function find(s, id) { for (var i = 0; i < s.jobs.length; i++) if (s.jobs[i].id === id) return s.jobs[i]; return null; }

  /* ---------- player inputs ---------- */
  function tap(s, id) {
    if (s.phase !== 'play') return false;
    var j = find(s, id); if (!j) return false;
    s.stats.taps++;
    j.done += tapPower(s);
    if (j.done >= j.work) complete(s, j, false);
    return true;
  }
  function decline(s, id) {
    if (s.phase !== 'play') return false;
    var j = find(s, id); if (!j) return false;
    remove(s, j);
    if (j.kind === 'shady') { s.trust++; s.stats.declined++; s.ms.declined++; s.out.push({ t: 'declined', id: j.id, trust: s.trust }); }
    else { s.out.push({ t: 'left', id: j.id, kind: j.kind, dismissed: true }); }
    return true;
  }
  function buy(s, k) {
    if (s.phase === 'over' || s.phase === 'event') return false;
    if (s.m === 1 && s.phase === 'play') return false;   // the shop opens with the first receipt
    var u = CFG.up[k]; if (!u || s.L[k] >= u.max) return false;
    var cost = upCost(s, k); if (s.cash < cost) return false;
    s.cash -= cost; s.L[k]++; s.stats.spent += cost; if (s.ms) s.ms.spent += cost;
    s.out.push({ t: 'buy', k: k, level: s.L[k], cost: cost });
    return true;
  }
  function addBuff(s, k, x, days) { s.buffs.push({ k: k, x: x, d: days }); }
  function fine(s, frac) { var a = Math.round(s.cash * frac); s.cash -= a; s.ms.fines += a; return a; }

  function choose(s, opt) {
    if (s.phase !== 'event' || !s.event) return null;
    var ev = s.event, id = ev.id, a = opt === 0, win = true, roll = rnd(s.seed, 7000 + s.m, 5), P = basePay(s.m), amt = 0;
    if (id === 'cold') { if (a) { win = roll < 0.2; if (win) s.forceKind = 'whale'; } else addBuff(s, 'pay', 1.12, 10); }
    else if (id === 'viral') { if (a) addBuff(s, 'cust', 1.3, 6); else s.trust++; }
    else if (id === 'reviews') { if (a) s.trust += 2; else { amt = Math.round(3 * P); s.cash += amt; s.stats.earned += amt; s.ms.shady += amt; s.heat += 2; s.shadyTotal += amt; s.stats.shadyDone++; } }
    else if (id === 'call') { if (a) { win = roll < 0.5; if (win) s.forceKind = 'whale'; } else { s.trust++; amt = Math.round(0.5 * P); s.cash += amt; s.stats.earned += amt; s.ms.tips += amt; } }
    else if (id === 'prepay') { if (a) { amt = Math.round(0.6 * billsOf(s)); win = amt > 0 && s.cash >= amt; if (win) { s.cash -= amt; s.ms.other += amt; s.prepaid = true; } } }
    else if (id === 'rules') { if (a) s.frozen += 2; else { win = roll >= 0.35; if (!win) amt = fine(s, 0.15); } }
    else if (id === 'copycat') { if (a) { addBuff(s, 'pay', 0.9, 10); addBuff(s, 'cust', 1.35, 10); } else addBuff(s, 'pay', 1.15, 10); }
    else if (id === 'onestar') { if (a) { s.trust++; addBuff(s, 'cust', 1.2, 5); } }
    else if (id === 'human') { if (a) s.frozen += 2; else { if (s.L.seo === 0) s.L.seo = 1; s.seoRamp = Math.min(s.L.seo, s.seoRamp + 1); } }
    else if (id === 'newsletter') { if (a) { amt = Math.round(2 * P); win = s.cash >= amt; if (win) { s.cash -= amt; s.ms.other += amt; addBuff(s, 'cust', 1.45, 10); } } }
    else if (id === 'tip') { if (a) s.trust++; else { s.cash += 3; s.stats.earned += 3; s.ms.tips += 3; } }
    else if (id === 'tax') { if (a) s.frozen += 1; else { win = roll >= 0.5; if (!win) amt = fine(s, 0.12); } }
    var o = (a ? ev.a : ev.b).out, text = win ? o.win : (o.lose || o.win);
    s.event = null; s.eventDone = true; s.phase = 'play';
    var res = { t: 'chosen', id: id, opt: opt, win: win, text: text, amt: amt };
    s.out.push(res);
    return res;
  }

  /* ---------- time ---------- */
  function endDay(s) {
    s.day++; s.gday++;
    var p = seoPerDay(s);
    s.seoRamp += (s.L.seo - s.seoRamp) / CFG.seoWarm;
    if (p > 0) { s.cash += p; s.stats.earned += p; s.ms.passive += p; }
    for (var i = s.buffs.length - 1; i >= 0; i--) { if (--s.buffs[i].d <= 0) s.buffs.splice(i, 1); }
    if (s.frozen > 0) s.frozen--;
    s.out.push({ t: 'day', day: s.day, passive: p });
    if (s.heat > 0 && rnd(s.seed, 5000 + s.gday, 6) < 0.10 + 0.10 * s.heat) {
      var amt = Math.min(s.cash, Math.round(1.4 * s.shadyTotal));
      s.cash -= amt; s.ms.charge += amt; s.frozen += 3; s.trust = Math.max(0, s.trust - 2); s.heat = 0; s.shadyTotal = 0; s.stats.charges++;
      s.out.push({ t: 'charge', amt: amt });
    }
    if (s.day >= CFG.days) { endMonth(s); return; }
    if (s.day === CFG.eventDay && s.m >= 2 && !s.eventDone) {
      var idx = (s.m - 2) % s.eventOrder.length, ev = C.events[s.eventOrder[idx]];
      if (ev.id === 'prepay' && billsOf(s) === 0) ev = C.events[s.eventOrder[(idx + 1) % s.eventOrder.length]];
      s.event = ev; s.phase = 'event';
      s.out.push({ t: 'event', id: ev.id });
    }
  }

  function endMonth(s) {
    var rent = rentOf(s, s.m), bills = billsOf(s), due = rent + bills, ms = s.ms;
    var before = s.cash, paid = s.cash >= due, result;
    if (paid) { s.cash -= due; result = 'paid'; s.stats.paid++; }
    else if (s.m === 1) { s.cash = 0; result = 'grace'; }
    else { s.cash = 0; s.strikes++; result = s.strikes >= 3 ? 'evicted' : 'late'; }
    var rec = {
      m: s.m, rent: rent, bills: bills, due: due, before: before, after: s.cash, result: result, strikes: s.strikes,
      short: paid ? 0 : due - before, start: ms.start, jobs: ms.jobs, jobPay: ms.jobPay, flow: ms.flow, passive: ms.passive,
      shady: ms.shady, tips: ms.tips, spent: ms.spent, other: ms.other, charge: ms.charge, fines: ms.fines,
      lost: ms.lost, bounced: ms.bounced, declined: ms.declined, prepaid: s.prepaid
    };
    s.receipt = rec; s.history.push(result); s.jobs = [];
    if (s.m === 12 && result !== 'evicted') s.yearDone = true;
    if (result === 'evicted') { s.phase = 'over'; s.over = 'evicted'; } else s.phase = 'receipt';
    s.out.push({ t: 'month', receipt: rec });
  }

  function nextMonth(s) {
    if (s.phase !== 'receipt') return false;
    s.m++; s.phase = 'play'; s.receipt = null;
    startMonth(s);
    return true;
  }

  function step(s) {
    if (s.phase !== 'play') return;
    s.t++;
    if (s.flow > 0 && s.t - s.lastDone > CFG.flowTicks) { s.flow = 0; s.out.push({ t: 'flowlost' }); }
    var i, j;
    // the helper script works the oldest honest ticket
    var rate = botRate(s) * CFG.tick;
    while (rate > 1e-9) {
      j = null;
      for (i = 0; i < s.jobs.length; i++) if (s.jobs[i].kind !== 'shady') { j = s.jobs[i]; break; }
      if (!j) break;
      var need = j.work - j.done, used = Math.min(need, rate);
      j.done += used; rate -= used; j.bot = true;
      if (j.done >= j.work - 1e-9) complete(s, j, true);
    }
    for (i = s.jobs.length - 1; i >= 0; i--) {
      j = s.jobs[i];
      if (--j.left <= 0) { s.jobs.splice(i, 1); s.stats.lost++; s.ms.lost++; s.out.push({ t: 'left', id: j.id, kind: j.kind }); }
    }
    if (s.frozen <= 0) {
      s.spawnAcc += CFG.tick;
      var every = spawnEvery(s), guard = 0;
      while (s.spawnAcc >= every && guard++ < 4) {
        s.spawnAcc -= every;
        if (s.jobs.length >= slots(s)) { s.jobN++; s.stats.bounced++; s.ms.bounced++; s.out.push({ t: 'bounce' }); }
        else { j = makeJob(s); s.jobs.push(j); s.out.push({ t: 'spawn', job: j }); }
      }
    }
    if (s.t % dayTicks(s.m) === 0) endDay(s);
  }

  function drain(s) { var o = s.out; s.out = []; return o; }
  function emoji(s) {
    var map = { paid: '✅', grace: '🤝', late: '📬', evicted: '💀' }, out = '';
    for (var i = 0; i < s.history.length; i++) out += map[s.history[i]];
    return out;
  }
  function survived(s) { return s.over === 'evicted' ? s.m - 1 : s.history.length; }

  RVR.Sim = {
    CFG: CFG, hash32: hash32, rnd: rnd, newRun: newRun, step: step, tap: tap, decline: decline, buy: buy, choose: choose,
    nextMonth: nextMonth, drain: drain, rentOf: rentOf, billsOf: billsOf, dueOf: dueOf, upCost: upCost, tapPower: tapPower,
    botRate: botRate, slots: slots, seoPerDay: seoPerDay, payMult: payMult, custMult: custMult, spawnEvery: spawnEvery,
    dayTicks: dayTicks, basePay: basePay, baseWork: baseWork, emoji: emoji, survived: survived
  };
})(typeof window !== 'undefined' ? window : globalThis);
