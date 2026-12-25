/* Who tied the dog to the wedding cake? Rules and physics. No drawing in here, so it runs in Node for tests.
   Units: metres, seconds. +x is screen right, -z is toward the guests, y is up. */
if (typeof document !== 'undefined' && +new URLSearchParams(location.search).get('take') > 1) document.getElementById('stage').style.background = 'none'; // a friend's photo opens on another wedding than first.webp shows
(function (root) {
'use strict';
const DT = 1 / 120;
const F = { xMin: -2.05, xMax: 2.05, zMin: -1.25, zMax: 2.75 };          // the lawn the dog may use
const C = {
  shot: 7.0,                 // seconds from the first touch to the shutter
  dogMax: 6.4, dogAcc: 34, dogBrake: 30, arrive: .13,
  rest: .82, max: 1.35, k: 330, c: 30, pull: 300, drag: .22,
  mass: 9.5, roll: .55, bounce: .32, dogR: .24, carR: .40,
  cone: .30, help: .85, peel: .068, sp0: .5, ram: 1.8, ramPeel: .24, ram2: 1.7, fan: .35, back: .8,   // back: how much harder the cake holds on when it isn't heading for the guests
  vmin: 2.2, g0: 12, g1: 1.6,
  up: 2.35, g: 9.8, deck: .52
};
// top tier first. r radius, h height, f wobble speed, lim how far it leans before it goes, splash reach, w weight
const TIERS = [
  { r: .125, h: .15, f: 9.5,  z: .20, lim: .085, splash: 0,   w: 1 },
  { r: .175, h: .17, f: 11.0, z: .20, lim: .100, splash: 0,   w: 1 },
  { r: .225, h: .18, f: 12.2, z: .20, lim: .108, splash: .55, w: 1 },
  { r: .280, h: .19, f: 13.4, z: .20, lim: .112, splash: .80, w: 2 },
  { r: .335, h: .20, f: 14.4, z: .20, lim: .116, splash: .95, w: 2 },
  { r: .390, h: .21, f: 15.4, z: .20, lim: .120, splash: 1.15, w: 3 }
];
const WHO = ['groom', 'bride', 'grandma', 'bestman', 'uncle', 'girl'];
const BODY = {               // r half-width, h height, face height (above own feet)
  groom: { r: .27, h: 1.62 }, bride: { r: .30, h: 1.55 }, grandma: { r: .30, h: 1.22 },
  bestman: { r: .23, h: 1.86 }, uncle: { r: .40, h: 1.60 }, girl: { r: .23, h: 1.02 }
};
const SPOTS = {              // back row stands on a step
  back: [{ x: -1.52, z: -3.05, y: .34 }, { x: -.47, z: -3.12, y: .34 }, { x: .47, z: -3.12, y: .34 }, { x: 1.52, z: -3.05, y: .34 }],
  front: [{ x: -.98, z: -2.22, y: 0 }, { x: .98, z: -2.22, y: 0 }]
};
const TOP = TIERS.reduce((a, t) => a + t.h, 0);

function rng(seed) {
  let h = 2166136261; for (const ch of String(seed)) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); }
  let a = h >>> 0;
  return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;

/* What each take asks for. Guests learn: each defence is introduced alone, then they mix. */
const INTRO = [null, null, 'tray', 'duck', 'umbrella', null, 'dodge', 'poncho'];
const NEED = [2, 3, 3, 3, 4, 4, 4, 4, 5, 4, 5, 5];
const DEFOWN = { tray: ['bestman', 'groom'], duck: ['uncle', 'girl'], umbrella: ['grandma', 'bride'], dodge: ['bestman', 'groom'], poncho: ['girl', 'grandma', 'uncle'] };
function plan(seed, n) {     // n starts at 1
  const R = rng(seed + ':' + n), def = {};
  const need = n <= NEED.length ? NEED[n - 1] : 5;
  const pick = a => a[Math.floor(R() * a.length)];
  const intro = INTRO[n - 1];
  if (intro) def[pick(DEFOWN[intro])] = intro;
  let want = n <= 3 ? (intro ? 1 : 0) : n <= 5 ? 1 : n <= 8 ? 2 : n <= 12 ? 3 : Math.min(5, 3 + Math.floor((n - 9) / 4));
  const kinds = ['tray', 'duck', 'umbrella', 'dodge', 'poncho'].slice(0, n <= 5 ? 3 : n <= 6 ? 4 : 5);
  let guard = 0;
  while (Object.keys(def).length < want && guard++ < 60) { const k = pick(kinds), w = pick(DEFOWN[k]); if (!def[w]) def[w] = k; }
  const ends = ['bestman', 'uncle'], low = ['grandma', 'girl'];
  if (R() < .5) ends.reverse(); if (R() < .5) low.reverse();
  const cpl = R() < .5 ? ['groom', 'bride'] : ['bride', 'groom'];
  const at = { [ends[0]]: SPOTS.back[0], [cpl[0]]: SPOTS.back[1], [cpl[1]]: SPOTS.back[2], [ends[1]]: SPOTS.back[3], [low[0]]: SPOTS.front[0], [low[1]]: SPOTS.front[1] };
  if (n === 1) { at.bestman = SPOTS.back[0]; at.groom = SPOTS.back[1]; at.bride = SPOTS.back[2]; at.uncle = SPOTS.back[3]; at.grandma = SPOTS.front[0]; at.girl = SPOTS.front[1]; }
  const lane = n === 1 ? 0 : pick([-1, 0, 1]), flip = n === 1 ? 1 : pick([-1, 1]), start = { dx: lane * 1.05 + flip * .22, dz: n === 1 ? 1.15 : .5 + R() * 1.0, cx: lane * 1.05 - flip * .20, cz: 0 }; start.cz = start.dz + .70;
  if (n > 2) { const k = (R() < .5 ? -1 : 1) * (.15 + R() * .2); for (const id in at) at[id] = { ...at[id], x: at[id].x + k }; }
  return { n, need, def, at, start, venue: Math.floor((n - 1) / 3) % 4 };
}

function create(p) {
  const S = {
    plan: p, t: 0, clock: 0, live: false, over: false, ev: [], left: C.shot, emptyAt: 0,
    dog: { x: p.start.dx, z: p.start.dz, vx: 0, vz: 0, h: Math.PI, run: 0 },
    car: { x: p.start.cx, z: p.start.cz, vx: 0, vz: 0, h: 0, ax: 0, az: 0, hit: 0 },
    aim: null, trail: [], taut: 0, at0: 0, pulled: false, g: { x: 0, z: 0 }, mem: { x: 0, z: 0 }, next: 0, strain: 0, ram: 0, ramAt: 0, ramV: null,
    tiers: TIERS.map((t, i) => ({ i, on: true, sx: 0, sz: 0, ux: 0, uz: 0 })),
    fly: [], swing: 0, swings: [], hits: 0,
    guests: WHO.map(id => ({ id, x: p.at[id].x, z: p.at[id].z, y: p.at[id].y, x0: p.at[id].x, z0: p.at[id].z, r: BODY[id].r, h: BODY[id].h, def: p.def[id] || null, up: 1, ruined: false, by: null, sx: 0, vx: 0, duck: 0, hitsTaken: 0, fall: 0, warn: 0 }))
  };
  return S;
}
const say = (S, k, o) => S.ev.push(Object.assign({ k, t: S.clock }, o));

function ruin(S, g, how, sw, o) {
  g.hitsTaken++;
  if (g.def === 'poncho' && g.up > 0 && !(o && o.w >= 3)) { g.up = 0; say(S, 'poncho', { id: g.id, ...o }); return false; }
  const first = !g.ruined;
  if (first) { g.ruined = true; g.by = how; g.sw = sw; g.at = S.clock; S.hits++; const s = S.swings[sw]; if (s) s.n++; }
  say(S, 'hit', { id: g.id, how, first, sw, count: S.hits, ...o });
  return first;
}
function land(S, f, g) {     // a tier arrives on somebody
  const T = TIERS[f.i], dirx = Math.sign(f.vx || .01);
  const o = { x: f.x, y: f.y, z: f.z, tier: f.i, w: T.w, vx: f.vx, vz: f.vz };
  const open = g.up > 0 && T.w < 3;
  if (open && g.def === 'tray') { g.up = 0; say(S, 'block', { id: g.id, def: 'tray', ...o }); f.vz = Math.abs(f.vz) * .55; f.vx = f.vx * .4 + (f.x - g.x) * 3; f.vy = 2.6; f.spent = true; f.z = g.z + g.r + T.r + .06; return; }
  if (open && g.def === 'umbrella') {            // cake slides off the side it landed on, onto whoever is there
    const side = Math.abs(f.x - g.x) < .03 ? (f.vx >= 0 ? 1 : -1) : Math.sign(f.x - g.x);
    g.up = T.w >= 2 ? 0 : g.up - .5; if (g.up < .3) g.up = 0;
    let best = null, bd = 9;
    for (const q of S.guests) if (q !== g && !q.ruined && Math.sign(q.x - g.x) === side) { const d = Math.hypot(q.x - g.x, q.z - g.z); if (d < 1.75 && d < bd) { bd = d; best = q; } }
    say(S, 'block', { id: g.id, def: 'umbrella', to: best && best.id, broke: g.up === 0, ...o });
    f.bank = (f.bank || 0) + 1; f.skip = g.id;
    if (best && f.bank < 3) { const T2 = .42; f.vx = (best.x - f.x) / T2; f.vz = (best.z - f.z) / T2; f.vy = (best.y + best.h * .78 - f.y) / T2 + .5 * C.g * T2; }
    else { f.vx = side * 2.4; f.vz = 1.0; f.vy = 2.4; f.spent = true; }
    return;
  }
  f.dead = true;
  ruin(S, g, f.bank ? 'bank' : 'direct', f.sw, o);
  g.vx += dirx * (.25 + T.w * .22) * (Math.abs(f.vx) > .8 ? 1 : .3);
  if (T.w >= 2) g.fall = Math.max(g.fall, T.w === 3 ? 1 : .6);
  if (T.splash) for (const q of S.guests) if (q !== g) {
    const d = Math.hypot(q.x - f.x, (q.z - f.z) * .85);
    if (d < T.splash * f.wide) { if (q.up > 0 && q.def && q.def !== 'duck' && q.def !== 'dodge' && T.w < 3) { say(S, 'block', { id: q.id, def: q.def, splash: 1, ...o }); if (q.def !== 'umbrella') q.up = 0; } else ruin(S, q, 'splash', f.sw, { ...o, x: q.x, y: q.y + q.h * .7, z: q.z + q.r, from: g.id }); }
  }
  say(S, 'burst', o);
}

// a wide sideways swing makes a wide splat, a straight up and down one doesn't
function wide(S) { let a = 9, b = -9; for (const q of S.trail) { a = Math.min(a, q); b = Math.max(b, q); } return clamp(C.sp0 + (1 - C.sp0) * (b - a - .3) / .6, C.sp0, 1); }
function release(S, j) {     // the top tier that is left lets go
  const car = S.car, s = S.tiers[j], T = TIERS[j], now = S.clock; let last = S.swings[S.swings.length - 1];
  if (!last || now - last.t1 > .30) { last = { t0: now, t1: now, n: 0, tiers: 0 }; S.swings.push(last); }
  last.t1 = now; last.tiers++; const sw = S.swings.length - 1; S.next = now + C.peel; s.on = false;
  let yy = C.deck + T.h / 2; for (let k = 5; k > j; k--) yy += TIERS[k].h;
  {
    // the cake keeps the speed the trolley had a moment ago
    let vx = S.mem.x, vz = S.mem.z; const v0 = Math.hypot(vx, vz) || .01;
    const v = clamp(v0 * 1.12, 2.4, 6.4); vx *= v / v0; vz *= v / v0;
    const f = { i: j, wide: wide(S), x: car.x + s.sx, z: car.z + s.sz, y: yy, vx, vz, vy: C.up + (5 - j) * .06, sw, age: 0, spin: (j % 2 ? 1 : -1) * (2 + j * .3), a: 0, x0: car.x, z0: car.z };
    // a little help: bend toward a clean face if the throw was already going there
    let best = null, bs = C.cone; const a0 = Math.atan2(vx, -vz);
    if (vz < -1) for (const g of S.guests) { if (g.ruined || S.fly.some(q => !q.dead && q.want === g.id)) continue; const a = Math.atan2(g.x - f.x, -(g.z - f.z)), d = Math.abs(a - a0) + (g.up > 0 && g.def ? .04 : 0) + (j === 0 && g.z > -2.6 ? .06 : 0); if (d < bs) { bs = d; best = g; } }
    if (best) {
      const dx = best.x - f.x, dz = best.z + best.r * .6 - f.z, ty = best.y + best.h * .80, d = Math.hypot(dx, dz);
      const T1 = clamp(d / v, .30, .95), need = d / T1, a = Math.atan2(dx, -dz), k = C.help, an = a0 + (a - a0) * k;
      const v1 = v + clamp(need - v, -v * .25, v * .30); f.vx = Math.sin(an) * v1; f.vz = -Math.cos(an) * v1;
      const tt = d / v1; f.vy = clamp((ty - yy) / tt + .5 * C.g * tt, .8, 5.0); f.want = best.id;
    }
    S.fly.push(f); last.fan = (last.fan || 0) + 1; say(S, 'throw', { tier: j, sw, x: f.x, y: f.y, z: f.z, speed: v });
  }
}

// first take only: still nothing thrown? Grandma was hoping for a slice, and gets one
function treat(S) { const g = S.guests.find(q => q.id === 'grandma'), keep = S.mem; S.mem = { x: 0, z: -3 }; release(S, 0); S.mem = keep; const f = S.fly[S.fly.length - 1], t = .85; f.want = g.id; f.wide = 0; f.vx = (g.x - f.x) / t; f.vz = (g.z + .05 - f.z) / t; f.vy = (g.y + g.h * .95 - f.y) / t + .5 * C.g * t; say(S, 'treat', {}); }

function step(S) {
  const d = S.dog, c = S.car; S.clock += DT; S.t += DT;
  // the seven seconds start with the first real pull, so a timid first touch costs nothing
  if (S.live && !S.pulled && (S.swings.length || Math.hypot(S.car.vx, S.car.vz) > 1.6 || (S.plan.n > 1 && S.clock - S.at0 > 1.5))) S.pulled = true;
  if (S.plan.n === 1 && S.live && !S.over && !S.swings.length && S.clock - S.at0 > 2.4) treat(S);
  if (S.live && S.pulled && !S.over) { S.left -= DT; if (S.left <= 0) { S.left = 0; S.over = true; say(S, 'shutter', {}); } }
  if (S.aim) { S.trail.push(clamp(S.aim.x, F.xMin, F.xMax)); if (S.trail.length > 120) S.trail.shift(); }
  // dog: run at the finger
  let tx = d.x, tz = d.z; if (S.aim) { tx = clamp(S.aim.x, F.xMin, F.xMax); tz = clamp(S.aim.z, F.zMin, F.zMax); }
  const ex = tx - d.x, ez = tz - d.z, dist = Math.hypot(ex, ez), want = S.aim ? Math.min(C.dogMax, dist / C.arrive) : 0;
  let wx = dist > .001 ? ex / dist * want : 0, wz = dist > .001 ? ez / dist * want : 0;
  const lim = (want < Math.hypot(d.vx, d.vz) ? C.dogBrake : C.dogAcc) * DT; let qx = wx - d.vx, qz = wz - d.vz; const q = Math.hypot(qx, qz); if (q > lim) { qx *= lim / q; qz *= lim / q; }
  d.vx += qx; d.vz += qz;
  // leash
  const lx = d.x - c.x, lz = d.z - c.z, L = Math.hypot(lx, lz) || .001, nx = lx / L, nz = lz / L; let ax = 0, az = 0; const px = c.vx, pz = c.vz;
  const was = S.taut; S.taut = 0;
  if (L > C.rest) { const rel = (d.vx - c.vx) * nx + (d.vz - c.vz) * nz; const f = clamp((L - C.rest) * C.k + rel * C.c, 0, C.pull); ax += nx * f / C.mass; az += nz * f / C.mass; d.vx -= nx * f / C.mass * C.drag * DT; d.vz -= nz * f / C.mass * C.drag * DT; S.taut = clamp(f / C.pull, 0, 1); if (S.taut > .55 && was <= .55) say(S, 'snap', { f: S.taut }); }
  c.vx += ax * DT; c.vz += az * DT; const fr = Math.exp(-C.roll * DT); c.vx *= fr; c.vz *= fr;
  d.x += d.vx * DT; d.z += d.vz * DT; c.x += c.vx * DT; c.z += c.vz * DT;
  // dog and trolley push past each other
  { const ox = d.x - c.x, oz = d.z - c.z, o = Math.hypot(ox, oz) || .001, m = C.dogR + C.carR; if (o < m) { const p = (m - o), ux = ox / o, uz = oz / o; d.x += ux * p * .8; d.z += uz * p * .8; c.x -= ux * p * .2; c.z -= uz * p * .2; } }
  { const e = Math.hypot(d.x - c.x, d.z - c.z); if (e > C.max) { const p = e - C.max, ux = (d.x - c.x) / e, uz = (d.z - c.z) / e; c.x += ux * p * .7; c.z += uz * p * .7; d.x -= ux * p * .3; d.z -= uz * p * .3; const out = (c.vx - d.vx) * ux + (c.vz - d.vz) * uz; if (out < 0) { c.vx -= ux * out * .7; c.vz -= uz * out * .7; d.vx += ux * out * .12; d.vz += uz * out * .12; } } }
  // flower border and lawn edges
  const wall = (o, r, isCar) => { let h = 0; if (o.x < F.xMin - .1 + r) { o.x = F.xMin - .1 + r; if (o.vx < 0) { h = -o.vx; o.vx *= -C.bounce; } } if (o.x > F.xMax + .1 - r) { o.x = F.xMax + .1 - r; if (o.vx > 0) { h = o.vx; o.vx *= -C.bounce; } } if (o.z < F.zMin - .15 + r) { o.z = F.zMin - .15 + r; if (o.vz < 0) { h = -o.vz; if (isCar && h > C.ram && S.live && !S.over && S.clock > S.ramAt) { S.ram = Math.min(3, 1 + Math.floor(h / C.ram2)); S.ramV = { x: o.vx, z: -h, n: S.ram }; S.ramAt = S.clock + .5; S.next = S.clock; say(S, 'ram', { v: h, x: o.x, z: o.z, n: S.ram }); } o.vz *= -C.bounce; } } if (o.z > F.zMax + .1 - r) { o.z = F.zMax + .1 - r; if (o.vz > 0) { h = o.vz; o.vz *= -C.bounce; } } if (isCar && h > 1.5) say(S, 'bump', { v: h, x: o.x, z: o.z }); };
  wall(d, C.dogR, false); wall(c, C.carR, true);
  c.ax = (c.vx - px) / DT; c.az = (c.vz - pz) / DT;
  { const k = 1 - Math.exp(-DT / .10); S.mem.x += (c.vx - S.mem.x) * k; S.mem.z += (c.vz - S.mem.z) * k; if (Math.hypot(c.vx, c.vz) > Math.hypot(S.mem.x, S.mem.z)) { S.mem.x += (c.vx - S.mem.x) * k; S.mem.z += (c.vz - S.mem.z) * k; } }
  const cs = Math.hypot(c.vx, c.vz); if (cs > .25) { const h = Math.atan2(c.vx, c.vz); let e = h - c.h; e = Math.atan2(Math.sin(2 * e), Math.cos(2 * e)) / 2; c.h += e * (1 - Math.exp(-DT * cs * 1.6)); }
  const ds = Math.hypot(d.vx, d.vz); d.run += ds * DT; if (ds > .3) { const h = Math.atan2(d.vx, d.vz); let e = Math.atan2(Math.sin(h - d.h), Math.cos(h - d.h)); d.h += clamp(e * 16, -13, 13) * DT; } else if (ds < .1) { const h = Math.atan2(nx, nz); let e = Math.atan2(Math.sin(h - d.h), Math.cos(h - d.h)); d.h += e * 2 * DT; }
  // cake tiers lean, late and in turn. The top one lets go when the trolley is moving and gets yanked off its line
  const kx = clamp(c.ax, -70, 70), kz = clamp(c.az, -70, 70);
  { const k = 1 - Math.exp(-DT / .025); S.g.x += (kx - S.g.x) * k; S.g.z += (kz - S.g.z) * k; }
  for (let i = 5; i >= 0; i--) { const t = S.tiers[i], T = TIERS[i]; if (!t.on) continue; const w2 = T.f * T.f, m = .30 + (5 - i) * .035; t.ux += (-w2 * t.sx - 2 * T.z * T.f * t.ux - kx * m) * DT; t.uz += (-w2 * t.sz - 2 * T.z * T.f * t.uz - kz * m) * DT; t.sx += t.ux * DT; t.sz += t.uz * DT; const m2 = Math.hypot(t.sx, t.sz), cap = T.lim * 1.15; if (m2 > cap) { t.sx *= cap / m2; t.sz *= cap / m2; t.ux *= .8; t.uz *= .8; } }
  { const top = S.tiers.findIndex(t => t.on), ms = Math.hypot(S.mem.x, S.mem.z), G = Math.hypot(S.g.x, S.g.z), al = ms > .1 ? (S.g.x * S.mem.x + S.g.z * S.mem.z) / ms : 0; const thr = (C.g0 + C.g1 * top) * (1 + C.back * clamp((S.mem.z / (ms || 1) + .45) / .3, 0, 1)); S.strain = top < 0 ? 0 : clamp(G / thr, 0, 1.3) * (ms > C.vmin && al < G * .35 ? 1 : .4);
    // running the trolley into the flowers tips the cake at whoever is in front
    if (S.ram > 0) { if (top < 0 || !S.live || S.over) S.ram = 0; else if (S.clock >= S.next) { const k = S.ramV.n - S.ram, keep = S.mem, v = clamp(Math.hypot(S.ramV.x, S.ramV.z), 3.2, 6), an = Math.atan2(S.ramV.x, -S.ramV.z) + (k ? (k % 2 ? 1 : -1) * C.fan : 0); S.mem = { x: Math.sin(an) * v, z: -Math.cos(an) * v }; release(S, top); S.mem = keep; S.ram--; S.next = S.clock + (k ? C.peel * 1.6 : C.ramPeel); } }
    else if (top >= 0 && S.live && !S.over && S.clock >= S.next && ms > C.vmin && al < G * .35 && G > thr) release(S, top); }
  // guests notice
  for (const g of S.guests) {
    let danger = 0, side = 0; for (const f of S.fly) if (!f.dead && !f.spent && f.vz < 0) { const tt = (g.z - f.z) / f.vz; if (tt > 0 && tt < .8) { const x = f.x + f.vx * tt; if (Math.abs(x - g.x) < .55) { danger = Math.max(danger, 1 - tt); side = Math.sign(g.x - x) || 1; if (g.def === 'dodge' && g.up > 0 && !g.ruined && f.age > .30 && tt < .34 && !g.dodging) { g.dodging = side; g.dodgeT = 0; say(S, 'dodge', { id: g.id }); } } } }
    g.warn += (danger - g.warn) * .2;
    if (g.def === 'duck' && !g.ruined && g.up > 0) { const w = danger > .25 ? 1 : 0; if (w && g.duck < .05) say(S, 'duck', { id: g.id }); g.duck += clamp(w - g.duck, -DT * 2.2, DT * 6); }
    else g.duck *= .96;
    let off = 0; if (g.dodging) { g.dodgeT += DT; off = g.dodging * .5 * Math.sin(Math.min(1, g.dodgeT / .9) * Math.PI); if (g.dodgeT > .9) { g.dodging = 0; } }
    g.sx += g.vx * DT; g.vx += (-g.sx * 30 - g.vx * 6) * DT; g.x = g.x0 + g.sx * .6 + off;
  }
  // flying cake
  for (const f of S.fly) {
    if (f.dead) continue; f.age += DT; f.vy -= C.g * DT; f.x += f.vx * DT; f.y += f.vy * DT; f.z += f.vz * DT; f.a += f.spin * DT; const T = TIERS[f.i];
    if (!f.spent) for (const g of S.guests) { if (f.skip === g.id && f.vy > -1.5 && f.age < 9) { if (Math.hypot(f.x - g.x, f.z - g.z) < g.r + T.r) continue; f.skip = null; } const top = g.y + g.h * (1 - .52 * g.duck); if (f.y - T.h / 2 < top && f.y + T.h / 2 > g.y && Math.hypot(f.x - g.x, f.z - g.z) < g.r + T.r * .8) { land(S, f, g); if (f.dead) break; } }
    if (!f.dead && f.y < T.r * .5 + (f.z < -2.6 ? .3 : 0)) { f.dead = true; say(S, 'ground', { x: f.x, y: 0, z: f.z, tier: f.i, w: T.w }); }
    if (f.z < -6) { f.dead = true; say(S, 'ground', { x: f.x, y: 0, z: f.z, tier: f.i, w: T.w }); }
  }
  if (S.live && !S.over && !S.emptyAt && S.tiers.every(t => !t.on) && S.fly.every(f => f.dead)) S.emptyAt = S.clock;
  if (S.emptyAt && !S.over && S.clock - S.emptyAt > .35 && S.left > .45) { S.left = .45; }
}
const touch = (S, x, z) => { S.aim = { x, z }; if (!S.live) { S.live = true; S.at0 = S.clock; say(S, 'go', {}); } };
const result = S => { const n = S.guests.filter(g => g.ruined).length, best = S.swings.reduce((a, s) => Math.max(a, s.n), 0); return { n, need: S.plan.need, ok: n >= S.plan.need, best, one: best === 6, clean: S.guests.filter(g => !g.ruined).map(g => g.id), by: Object.fromEntries(S.guests.map(g => [g.id, g.by])), tiersLeft: S.tiers.filter(t => t.on).length, swings: S.swings.length }; };
const api = { DT, F, C, TIERS, WHO, BODY, TOP, rng, plan, create, step, touch, result };
if (typeof module !== 'undefined') module.exports = api; else root.SIM = api;
})(this);
