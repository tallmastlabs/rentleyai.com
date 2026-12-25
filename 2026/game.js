/* Smash the word you're leaving in 2026. Plain canvas, no libraries. By Rentley, an AI.
   The word lives in this page and after the # of a link, a part browsers never send to a server. */
'use strict';
(() => {
const $ = i => document.getElementById(i), cv = $('view'), x = cv.getContext('2d'), calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const count = (p, t, n = 0) => { try { if (window.goatcounter && goatcounter.count) { goatcounter.count({ path: 'leave2026-' + p, title: t, event: true }); return; } } catch (e) { return; } if (n < 20) setTimeout(() => count(p, t, n + 1), 500); };
const store = { get(k) { try { return localStorage.getItem('leave2026.' + k); } catch (e) { return null; } }, set(k, v) { try { localStorage.setItem('leave2026.' + k, v); } catch (e) { } } };
const rnd = (a, b) => a + Math.random() * (b - a), clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.ceil(w)); c.height = Math.max(1, Math.ceil(h)); return c; };
const say = TALK.say; let WORDS = TALK.words; // every line on the page comes from say.js

/* ---------- sound: made in code, starts at the first touch ---------- */
const S = { on: store.get('mute') !== '1', a: null, noise: null,
  // phones start sound only once the finger lifts, and pause it again after a call or another app: wake it at every touch
  start() { if (!this.on) return; if (this.a) { if (this.a.state !== 'running') try { const p = this.a.resume(); if (p) p.catch(() => { }); } catch (e) { } return; } const C = window.AudioContext || window.webkitAudioContext; if (!C) return; try { const a = this.a = new C(); this.out = a.createDynamicsCompressor(); this.out.connect(a.destination); const n = this.noise = a.createBuffer(1, a.sampleRate, a.sampleRate), d = n.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; if (a.state !== 'running') { const p = a.resume(); if (p) p.catch(() => { }); } } catch (e) { this.a = null; } },
  hiss(f, q, d, g, t = 0, type = 'bandpass') { const a = this.a; if (!a || !this.on || a.state !== 'running') return; const s = a.createBufferSource(), b = a.createBiquadFilter(), v = a.createGain(), at = a.currentTime + t; s.buffer = this.noise; s.playbackRate.value = rnd(.8, 1.2); b.type = type; b.frequency.value = f; b.Q.value = q; v.gain.setValueAtTime(g, at); v.gain.exponentialRampToValueAtTime(.0008, at + d); s.connect(b); b.connect(v); v.connect(this.out); s.start(at, Math.random() * .5, d + .05); },
  ping(f, d, g, t = 0, type = 'sine') { const a = this.a; if (!a || !this.on || a.state !== 'running') return; const o = a.createOscillator(), v = a.createGain(), at = a.currentTime + t; o.type = type; o.frequency.setValueAtTime(f, at); v.gain.setValueAtTime(0.0008, at); v.gain.exponentialRampToValueAtTime(g, at + .004); v.gain.exponentialRampToValueAtTime(.0008, at + d); o.connect(v); v.connect(this.out); o.start(at); o.stop(at + d + .02); },
  thud(g) { const a = this.a; if (!a || !this.on || a.state !== 'running') return; const o = a.createOscillator(), v = a.createGain(), at = a.currentTime; o.frequency.setValueAtTime(150, at); o.frequency.exponentialRampToValueAtTime(46, at + .16); v.gain.setValueAtTime(g, at); v.gain.exponentialRampToValueAtTime(.001, at + .2); o.connect(v); v.connect(this.out); o.start(at); o.stop(at + .22); },
  throw() { this.hiss(700, .8, .16, .12); },
  hit(stage) { this.thud(.55); this.hiss(1100, .7, .13, .5); this.hiss(5200, 1.5, .07, .22 + .1 * stage, .01); this.ping(rnd(2300, 3100), .09, .06, .012, 'triangle'); },
  smash(big) { this.thud(.8); this.hiss(3800, .5, .4, .5, 0, 'highpass'); for (let i = 0; i < (big ? 16 : 8); i++) this.ping(rnd(1900, 6400), rnd(.12, .5), rnd(.02, .06), i * rnd(.01, .035)); },
  win() { [523, 659, 784, 1047, 1319].forEach((f, i) => { this.ping(f, 1.3, .13, .3 + i * .08, 'triangle'); this.ping(f * 2, .7, .035, .3 + i * .08); }); },
  boom() { this.thud(.3); this.hiss(900, .4, .6, .1, .03); } };

/* ---------- the picture behind ---------- */
let W = 0, H = 0, D = 1, ground = 0, back = null, front = null;
function scenery() {
  back = canvas(W * D, H * D); let c = back.getContext('2d'); c.scale(D, D);
  let g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#3a1150'); g.addColorStop(.3, '#8a1f63'); g.addColorStop(.58, '#e8485a'); g.addColorStop(.8, '#ff9a4d'); g.addColorStop(1, '#ffd98a'); c.fillStyle = g; c.fillRect(0, 0, W, H);
  g = c.createRadialGradient(W / 2, ground - 10, 0, W / 2, ground - 10, Math.max(W, H) * .5); g.addColorStop(0, 'rgba(255,240,170,.95)'); g.addColorStop(.16, 'rgba(255,220,130,.55)'); g.addColorStop(1, 'rgba(255,200,120,0)'); c.fillStyle = g; c.fillRect(0, 0, W, H);
  let r = 7; const R = () => (r = r * 16807 % 2147483647) / 2147483647;
  for (let i = 0; i < W * H / 9000; i++) { c.globalAlpha = .25 + R() * .7; c.fillStyle = '#fff'; c.beginPath(); c.arc(R() * W, R() * H * .3, .5 + R() * 1.1, 0, 7); c.fill(); } c.globalAlpha = 1;
  const hill = (y, a, col, s) => { c.fillStyle = col; c.beginPath(); c.moveTo(0, H); for (let i = 0; i <= W + 8; i += 8) c.lineTo(i, y - a * (Math.sin(i / W * 5 + s) * .5 + Math.sin(i / W * 11 + s * 2) * .22 + .5)); c.lineTo(W + 8, H); c.fill(); };
  hill(ground - 30, H * .09, '#d9566b', 1); hill(ground - 14, H * .05, '#a53a6c', 3.1);
  const tree = (tx, ty, h) => { c.fillStyle = '#4b1650'; for (let i = 0; i < 4; i++) { const yy = ty - h * (.18 + i * .2), w = h * (.36 - i * .075); c.beginPath(); c.moveTo(tx - w, yy); c.lineTo(tx, yy - h * .34); c.lineTo(tx + w, yy); c.fill(); } c.fillStyle = '#ffd9cf'; for (let i = 0; i < 4; i++) { const yy = ty - h * (.18 + i * .2), w = h * (.36 - i * .075); c.beginPath(); c.moveTo(tx - w * .45, yy - h * .19); c.lineTo(tx, yy - h * .34); c.lineTo(tx + w * .45, yy - h * .19); c.quadraticCurveTo(tx, yy - h * .13, tx - w * .45, yy - h * .19); c.fill(); } };
  const n = Math.round(W / 46); for (let i = 0; i < n; i++) { const p = (i + R() * .7) / n; tree(p * W, ground + 6, (R() * .5 + .6) * clamp(H * .11, 50, 110) * (.6 + Math.abs(p - .5) * 1.1)); }
  front = canvas(W * D, (H - ground + 30) * D); c = front.getContext('2d'); c.scale(D, D); g = c.createLinearGradient(0, 0, 0, H - ground + 30); g.addColorStop(0, '#fffaf5'); g.addColorStop(1, '#ffc9b8'); c.fillStyle = g; c.beginPath(); c.moveTo(0, 60); for (let i = 0; i <= W + 8; i += 8) c.lineTo(i, 14 + Math.sin(i / 47) * 3 + Math.sin(i / 19 + 1) * 1.6); c.lineTo(W + 8, H); c.lineTo(0, H); c.fill();
}

/* ---------- ice ---------- */
const font = s => s + 'px Lilita, "Arial Black", sans-serif';
let meter = canvas(4, 4).getContext('2d');
function ice(ch, s) { // one letter: extruded block, frosted front, bright edges, snow on top
  const p = s * .22, dp = s * .1; meter.font = font(s); const w = meter.measureText(ch).width, cw = w + p * 2, chh = s * 1.12 + p, base = p * .75 + s * .8;
  const make = () => { const c = canvas(cw * D, chh * D), g = c.getContext('2d'); g.scale(D, D); g.font = font(s); g.lineJoin = 'round'; return [c, g]; };
  // a letter with a mark on top is squeezed to the height of the others
  const tall = /[ÄÖÜÅÁÉÍÓÚÑÀÈÌÒÙÃÕÂÊÔĆŃŚŹŻĞİ]/.test(ch), put = (g, op, yy) => { if (!tall) return g[op](ch, p, yy); g.save(); g.translate(p, yy); g.scale(1, .8); g[op](ch, 0, 0); g.restore(); };
  const [mask, m] = make(); m.fillStyle = '#fff'; put(m, 'fillText', base);
  const cut = (dx, dy) => { const [c, g] = make(); g.drawImage(mask, 0, 0, cw, chh); g.globalCompositeOperation = 'destination-out'; g.drawImage(mask, dx, dy, cw, chh); return c; };
  const tint = (c, col) => { const g = c.getContext('2d'); g.globalCompositeOperation = 'source-in'; g.fillStyle = col; g.fillRect(0, 0, cw, chh); return c; };
  const [f, g] = make(); let gr = g.createLinearGradient(0, base - s * .72, 0, base); gr.addColorStop(0, '#e9faff'); gr.addColorStop(.4, '#9ddcfa'); gr.addColorStop(1, '#3a95da'); g.fillStyle = gr; put(g, 'fillText', base); g.globalCompositeOperation = 'source-atop';
  for (let i = 0; i < 9; i++) { const a = rnd(0, cw), b = rnd(0, chh), l = rnd(s * .15, s * .6), k = rnd(.4, 1.1); g.fillStyle = `rgba(255,255,255,${rnd(.08, .26)})`; g.beginPath(); g.moveTo(a, b); g.lineTo(a + l, b - l * k); g.lineTo(a + l + s * .05, b - l * k + s * .02); g.lineTo(a + s * rnd(.03, .16), b + s * .05); g.fill(); }
  for (let i = 0; i < 12; i++) { g.strokeStyle = 'rgba(255,255,255,.6)'; g.lineWidth = s * .008; g.beginPath(); g.arc(rnd(0, cw), rnd(0, chh), rnd(s * .006, s * .028), 0, 7); g.stroke(); }
  g.drawImage(tint(cut(-s * .035, -s * .045), 'rgba(10,70,150,.5)'), 0, 0, cw, chh); g.drawImage(tint(cut(s * .03, s * .035), 'rgba(255,255,255,.95)'), 0, 0, cw, chh);
  const [o, q] = make(); q.shadowColor = 'rgba(4,14,44,.55)'; q.shadowBlur = s * .09 * D; q.shadowOffsetY = s * .05 * D; q.fillStyle = '#124a8c'; q.strokeStyle = '#0b2f66'; q.lineWidth = s * .05; put(q, 'strokeText', base + dp); q.shadowColor = 'transparent';
  for (let i = 10; i >= 0; i--) { q.fillStyle = `rgb(${18 + (10 - i) * 5},${74 + (10 - i) * 9},${140 + (10 - i) * 8})`; put(q, 'fillText', base + dp * i / 10); }
  q.drawImage(f, 0, 0, cw, chh);
  const cap = tint(cut(0, s * .1), '#fff'), low = tint(cut(0, s * .125), '#c4e4f8'); q.drawImage(low, 0, -s * .02, cw, chh); for (const d of [0, .02, .04, .055]) q.drawImage(cap, (d === .02 ? .008 : d === .04 ? -.006 : 0) * s, -s * d, cw, chh);
  return { c: o, mask, w, cw, ch: chh, p, base };
}
function crack(L, hx, hy, n) { const g = L.art.c.getContext('2d'), s = L.s; g.save(); const t = canvas(L.art.c.width, L.art.c.height), k = t.getContext('2d'); k.scale(D, D); k.lineCap = 'round'; k.lineJoin = 'round';
  for (let i = 0; i < n; i++) { let a = i / n * 6.283 + rnd(-.4, .4), px = hx, py = hy; const pts = [[px, py]]; for (let j = 0; j < 6; j++) { a += rnd(-.65, .65); const l = rnd(s * .07, s * .17); px += Math.cos(a) * l; py += Math.sin(a) * l; pts.push([px, py]); if (Math.random() < .35) { const b = a + rnd(-1.2, 1.2); pts.push([px + Math.cos(b) * s * .1, py + Math.sin(b) * s * .1], [px, py]); } } for (const [col, w, o] of [['rgba(8,50,110,.75)', .034, .012], ['#fff', .02, 0]]) { k.strokeStyle = col; k.lineWidth = s * w; k.beginPath(); pts.forEach((q, j) => k[j ? 'lineTo' : 'moveTo'](q[0] + o * s, q[1] + o * s)); k.stroke(); } }
  k.globalCompositeOperation = 'source-over'; for (let i = 0; i < 16; i++) { const a = rnd(0, 6.283), d = Math.abs(rnd(-1, 1)) * s * .15; k.fillStyle = i % 3 ? '#fff' : '#dcefff'; k.beginPath(); k.arc(hx + Math.cos(a) * d, hy + Math.sin(a) * d, rnd(.02, .055) * s * (1.2 - d / s * 4), 0, 7); k.fill(); }
  k.globalCompositeOperation = 'destination-in'; k.drawImage(L.art.mask, 0, 0, L.art.cw, L.art.ch); g.drawImage(t, 0, 0, L.art.cw, L.art.ch); g.restore(); }
function cells(w, h, hx, hy, n) { // pieces: every point goes to its nearest seed
  const seeds = []; for (let i = 0; i < n; i++) { if (i < n * .45) { const a = rnd(0, 6.283), d = rnd(.03, .32) * h; seeds.push([hx + Math.cos(a) * d, hy + Math.sin(a) * d]); } else seeds.push([rnd(0, w), rnd(0, h)]); }
  return seeds.map(a => { let poly = [[0, 0], [w, 0], [w, h], [0, h]]; for (const b of seeds) { if (b === a) continue; const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, nx = b[0] - a[0], ny = b[1] - a[1], o = [], side = p => (p[0] - mx) * nx + (p[1] - my) * ny; for (let i = 0; i < poly.length; i++) { const p = poly[i], q = poly[(i + 1) % poly.length], u = side(p), v = side(q); if (u <= 0) o.push(p); if (u * v < 0) { const t = u / (u - v); o.push([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]); } } poly = o; if (poly.length < 3) return null; } return poly; }).filter(Boolean); }

/* ---------- the word ---------- */
let word = '', letters = [], beams = [], balls = [], bits = [], dust = [], sparks = [], flakes = [], shake = 0, slow = 0, t0 = 0, balls0 = 0, took = 0, state = 'ready', from = false, own = false, beat = 0, fire = 0, reach = 0;
const CUT = { GRUPPENCHATS: 7, 'ÜBERSTUNDEN': 4, STRAORDINARI: 4, GRUPPCHATTAR: 5, 'PONIEDZIAŁKI': 5 }, half = t => CUT[t] || (/^(OVER|DOOM)/.test(t) ? 4 : Math.ceil(t.length / 2));
function rows(t) { const p = t.split(' '), wide = W > H * 1.05; if (p.length === 1) return t.length > 10 && !wide ? [t.slice(0, half(t)), t.slice(half(t))] : [t]; const max = wide ? 12 : 8, o = ['']; for (const w of p) { const l = o[o.length - 1]; if (l && (l + ' ' + w).length > max) o.push(w); else o[o.length - 1] = l ? l + ' ' + w : w; } return o; }
function space() { const v = window.visualViewport, h = Math.min(H, v ? v.height : H), typing = document.activeElement === $('w') && h < H * .8, top = $('top').getBoundingClientRect(); const a = state === 'end' ? 20 : Math.max(top.bottom, 40) + 12, b = typing ? h - 6 : ground - 6; return [a, Math.max(b, a + 90)]; }
function build(t, drop) {
  word = t; letters = []; beams = []; const rs = rows(t), [a, b] = space(); let s = 300; meter.font = font(100); const gap = 5;
  for (const r of rs) { const w = [...r].reduce((n, c) => n + (c === ' ' ? 26 : meter.measureText(c).width + gap), 0); s = Math.min(s, (W - Math.max(26, W * .07)) / w * 100); } s = Math.min(s, (b - a) / rs.length / 1.32, 230); const lh = s * 1.28, y0 = a + Math.max(0, (b - a - lh * rs.length) * .36);
  const need = [...t.replace(/ /g, '')].length > 8 ? 2 : 3;
  rs.forEach((r, i) => { meter.font = font(s); const g = s * gap / 100, w = [...r].reduce((n, c) => n + (c === ' ' ? s * .26 : meter.measureText(c).width + g), -g); let px = (W - w) / 2; const by = y0 + i * lh; beams.push({ x: px - s * .16, y: by, w: w + s * .32, h: Math.max(8, s * .1), d: drop ? -H * .7 - i * 60 : 0, v: 0 });
    for (const c of r) { if (c === ' ') { px += s * .26; continue; } const art = ice(c, s); letters.push({ c, art, s, row: i, x: px + art.w / 2, y: by + s * .26, a: 0, av: 0, hp: need, max: need, flash: 0 }); px += art.w + g; } });
  const low = beams[beams.length - 1]; $('hint').style.top = Math.min(low.y + s * 1.28 + 14, H - 70) + 'px';
  if (drop) setTimeout(() => { S.thud(.4); S.hiss(4200, 1, .2, .2); }, 420);
}
const topOf = L => beams[L.row].d + L.y;
function box(L) { return { x: L.x - L.art.w / 2, y: topOf(L), w: L.art.w, h: L.s * .8 }; }
function pick(px, py) { let best = null, bd = 1e9; for (const L of letters) { if (L.hp - (L.due || 0) <= 0) continue; const b = box(L), dx = Math.max(b.x - px, 0, px - b.x - b.w), dy = Math.max(b.y - py, 0, py - b.y - b.h), d = dx * dx + dy * dy + Math.abs(px - L.x) * .01; if (d < bd) { bd = d; best = L; } } return best; }
function toss(px, py) {
  if (state === 'end' || state === 'over') return; S.start(); const L = pick(px, py); if (!L) return; if (balls.length > 7) return;
  if (state === 'ready') { state = 'play'; t0 = performance.now(); balls0 = 0; document.body.classList.add('busy'); $('w').blur(); count('smash-start', 'Threw the first snowball'); if (from) count('from-link-start', 'Came by a sent link and threw'); }
  balls0++; L.due = (L.due || 0) + 1; const b = box(L), tx = clamp(px, b.x + b.w * .2, b.x + b.w * .8), ty = clamp(py, b.y + b.h * .15, b.y + b.h * .85); balls.push({ L, tx, ty, sx: clamp(px + rnd(-W * .2, W * .2), 20, W - 20), sy: H + 40, t: 0, r: L.s * .13, spin: rnd(-6, 6) }); S.throw();
}
function puff(px, py, s, n, k = 1) { for (let i = 0; i < n; i++) { const a = rnd(0, 6.283), v = rnd(.4, 4.2) * s * k; dust.push({ x: px, y: py, vx: Math.cos(a) * v, vy: Math.sin(a) * v - s * 1.2, r: rnd(.012, .05) * s, life: rnd(.35, .9), t: 0 }); } }
function land(b) {
  const L = b.L; if (L.due) L.due--; if (L.hp <= 0) { const o = pick(b.tx, b.ty); puff(b.tx, b.ty, 90, 10); if (!o) return; }
  if (L.hp <= 0) return; L.hp--; shake = Math.max(shake, calm ? 0 : L.s * .035); puff(b.tx, b.ty, L.s, 22); L.av += (b.tx - L.x) / L.s * -5 + rnd(-1.6, 1.6); L.flash = 1; const hx = b.tx - L.x + L.art.w / 2 + L.art.p, hy = b.ty - topOf(L) + L.art.base - L.s * .74;
  if (L.hp > 0) { crack(L, hx, hy, 4 + (L.max - L.hp) * 2); S.hit(L.max - L.hp); try { navigator.vibrate && navigator.vibrate(12); } catch (e) { } return; }
  burst(L, hx, hy); for (const N of letters) if (N !== L && N.hp > 1 && N.row === L.row && Math.abs(N.x - L.x) < (N.art.w + L.art.w) * .62) { N.hp--; crack(N, N.x < L.x ? N.art.cw * .75 : N.art.cw * .25, N.art.base - N.s * rnd(.2, .5), 5); N.av += N.x < L.x ? 1.5 : -1.5; }
  if (!letters.some(l => l.hp > 0)) finish();
}
function burst(L, hx, hy) {
  const A = L.art, px = L.x - A.w / 2 - A.p, py = topOf(L) - A.base + L.s * .74, last = letters.filter(l => l.hp > 0).length === 0, small = canvas(24, 24), sg = small.getContext('2d', { willReadFrequently: true }); sg.drawImage(A.mask, 0, 0, 24, 24); const al = sg.getImageData(0, 0, 24, 24).data;
  for (const poly of cells(A.cw, A.ch, hx, hy, last ? 30 : 22)) {
    let x0 = 1e9, y0 = 1e9, x1 = 0, y1 = 0, cx = 0, cy = 0; for (const p of poly) { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); cx += p[0] / poly.length; cy += p[1] / poly.length; }
    let hit = 0; for (const p of [[cx, cy], ...poly.map(p => [(p[0] + cx) / 2, (p[1] + cy) / 2])]) if (al[(clamp(p[1] / A.ch * 24 | 0, 0, 23) * 24 + clamp(p[0] / A.cw * 24 | 0, 0, 23)) * 4 + 3] > 90) hit++; if (!hit) continue;
    const c = canvas((x1 - x0) * D + 2, (y1 - y0) * D + 2), g = c.getContext('2d'); g.scale(D, D); g.translate(-x0, -y0); g.beginPath(); poly.forEach((p, i) => g[i ? 'lineTo' : 'moveTo'](p[0], p[1])); g.closePath(); g.save(); g.clip(); g.drawImage(A.c, 0, 0, A.cw, A.ch); g.restore(); g.globalCompositeOperation = 'source-atop'; g.strokeStyle = 'rgba(255,255,255,.85)'; g.lineWidth = L.s * .022; g.stroke();
    const dx = cx - hx, dy = cy - hy, d = Math.hypot(dx, dy) + 1, f = L.s * rnd(2.2, 5.5) * (last ? 1.5 : 1) / (.6 + d / L.s); bits.push({ c, w: x1 - x0, h: y1 - y0, ox: cx - x0, oy: cy - y0, x: px + cx, y: py + cy, vx: dx / d * f, vy: dy / d * f - L.s * rnd(1, 3), a: 0, av: rnd(-9, 9), rest: false, r: Math.min(x1 - x0, y1 - y0) * .35, g: ground + rnd(6, Math.max(12, (H - ground) * .5)), s: L.s });
  }
  if (bits.length > 420) bits.splice(0, bits.length - 420); puff(px + hx, py + hy, L.s, 40, 1.5); shake = Math.max(shake, calm ? 0 : L.s * (last ? .16 : .08)); S.smash(last); try { navigator.vibrate && navigator.vibrate(last ? [30, 40, 60] : 26); } catch (e) { }
}
function finish() {
  took = (performance.now() - t0) / 1000; state = 'end'; slow = calm ? 0 : .9; fire = 4.5; S.win(); count('smashed', 'Smashed a whole word'); if (from) count('smashed-from-link', 'Smashed a word a friend sent'); else if (own) count('smashed-own', 'Smashed a word they typed');
  setTimeout(() => { document.body.classList.remove('busy'); document.body.classList.add('end'); const c = $('card'); $('done').textContent = say('bye', { w: word }); $('time').textContent = say('time', { s: TALK.num(took), n: balls0 }) + (from && beat ? (tenth(took) < beat ? say('beat', { s: TALK.num((beat - tenth(took)) / 10) }) : tenth(took) > beat ? say('lost', { s: TALK.num((tenth(took) - beat) / 10) }) : say('tie')) : ''); $('told').textContent = ''; $('send').hidden = from; $('send').textContent = ICE.travels(word) ? say('send') : say('ask'); $('again').textContent = from ? say('pick') : say('again'); $('again').className = from ? 'go' : ''; $('gets').hidden = from; $('gets').textContent = ICE.travels(word) ? say('gets', { w: word }) : say('gets0'); c.hidden = false; c.classList.add('wait'); setTimeout(() => c.classList.remove('wait'), 800); if (keys) (from ? $('again') : $('send')).focus({ preventScroll: true }); }, calm ? 500 : 1700);
}
function fresh(t, mode, time) { beat = time || 0; from = mode === 'link'; own = mode === 'own'; state = 'ready'; balls = []; fire = 0; slow = 0; for (const b of bits) b.gone = b.gone || .01; document.body.classList.remove('busy', 'end'); $('card').hidden = true; $('own').hidden = from; $('head').textContent = from ? say('fhead') : say('head'); $('sub').textContent = from ? beat ? say('fsub', { s: TALK.num(beat / 10) }) : say('fsub0') : say('sub'); $('hint').textContent = matchMedia('(pointer:coarse)').matches ? say('tap') : say('click'); cv.setAttribute('aria-label', say('aria', { w: t })); build(t, true); }

/* ---------- typing, sending ---------- */
let lists = null; const names = () => lists || (lists = fetch('names.txt').then(r => { if (!r.ok) throw 0; return r.text(); }).then(t => { ICE.names(t.split(/\s+/)); return true; }).catch(() => { lists = null; return false; }));
$('own').addEventListener('submit', async e => { e.preventDefault(); const t = ICE.clean($('w').value, TALK.lang === 'en' ? '' : TALK.lang); let r = t.length === 1 ? 'empty' : ICE.check(t); if (r === 'ok' && !ICE.hasNames()) r = await names() ? ICE.check(t) : 'wait'; if (r !== 'ok') { $('msg').textContent = say(r); count('refused', 'A word was refused'); relay(); return; } $('msg').textContent = ''; $('w').blur(); count('own-word', 'Froze their own word'); await marks(t); setTimeout(() => fresh(t, 'own'), 60); });
$('w').addEventListener('input', () => { if ($('msg').textContent) { $('msg').textContent = ''; relay(); } });
const offer = () => { $('chips').textContent = ''; WORDS.slice(1, 5).forEach(t => { const b = document.createElement('button'); b.type = 'button'; b.textContent = TALK.shown(t) || t.toLocaleLowerCase(TALK.lang).replace(/^./, c => c.toLocaleUpperCase(TALK.lang)); b.onclick = () => { $('msg').textContent = ''; $('w').value = ''; S.start(); hang(t, 'own'); }; $('chips').append(b); }); };
const tenth = s => Math.max(1, Math.min(999, Math.round(s * 10))), link = t => 'https://rentleyai.com/2026/?utm_source=friend#' + encodeURIComponent(t.replace(/ /g, '-')) + '.' + tenth(took);
/* the browsers inside apps often refuse the new way to copy; the old one works only straight from the tap, so it goes first */
const copy = async t => { const b = document.createElement('textarea'), f = document.activeElement; b.value = t; b.readOnly = true; b.style.cssText = 'position:fixed;left:0;top:0;width:1px;height:1px;padding:0;border:0;opacity:0;font-size:16px;-webkit-user-select:text;user-select:text'; document.body.append(b); let ok = false; try { b.focus({ preventScroll: true }); b.select(); b.setSelectionRange(0, t.length); ok = document.execCommand('copy'); } catch (e) { } finally { b.remove(); if (f && f.focus) f.focus({ preventScroll: true }); } if (!ok) await navigator.clipboard.writeText(t); };
let share = !!navigator.share;
$('send').onclick = async () => { count('send', 'Pressed send'); const text = ICE.travels(word) ? say('msg', { w: word, s: TALK.num(tenth(took) / 10) }) : say('msg0', { w: word }), url = ICE.travels(word) ? link(word) : 'https://rentleyai.com/2026/?utm_source=friend'; const asked = performance.now(); if (share) try { await navigator.share({ text, url }); count('sent', 'Shared'); $('told').textContent = say('sent'); return; } catch (e) { if (e && e.name === 'AbortError' && performance.now() - asked > 700) return; share = false; /* sooner than that, the app refused, not the person: the next tap copies at once */ } try { await copy(text + ' ' + url); count('sent', 'Shared'); $('told').textContent = say('copied'); } catch (e) { $('told').textContent = say('link', { u: url }); } };
$('again').onclick = () => { const was = from; history.replaceState(null, '', location.pathname); hang(was ? WORDS[0] : WORDS[(WORDS.indexOf(word) + 1) % WORDS.length], ''); $('w').value = ''; $('w').focus({ preventScroll: true }); relay(); };
$('mute').onclick = () => { S.on = !S.on; store.set('mute', S.on ? '0' : '1'); mute(); if (S.on) S.start(); }; const mute = () => { $('mute').textContent = say(S.on ? 'on' : 'off'); $('mute').setAttribute('aria-pressed', String(!S.on)); }; mute();
/* ---------- the page in the visitor's language: English is the page as it is written, so it is left alone until someone switches ---------- */
// a word with accents waits for the letters that carry them; any other word hangs at once
const hang = (t, mode) => { if (/[^\x00-\x7f]/.test(t)) marks(t).then(() => fresh(t, mode)); else fresh(t, mode); };
const marks = t => /[^\x00-\x7f]/.test(t) ? Promise.race([document.fonts.load('100px Lilita', t), new Promise(r => setTimeout(r, 2500))]).catch(() => { }) : Promise.resolve();
function paint() {
  WORDS = TALK.words; document.documentElement.lang = TALK.lang; document.title = say('title');
  document.querySelector('label[for=w]').textContent = say('label'); $('w').placeholder = say('ph'); document.querySelector('.in button').textContent = say('freeze'); $('chips').setAttribute('aria-label', say('chips')); offer(); mute(); if ($('nextgame')) $('nextgame').textContent = say('next');
  const by = $('by'), a = by.querySelector('a'), [pre, post] = say('by'); by.textContent = ''; by.append(pre, a, post);
  const o = $('over'), l = o.querySelectorAll('a'); o.querySelector('h2').textContent = say('over'); o.querySelector('p').textContent = say('overp'); l[0].textContent = say('cake'); l[1].textContent = say('coon');
}
const tongue = () => { const b = $('lang'), o = TALK.other; b.hidden = !o; if (o) { b.textContent = TALK.name(o); b.lang = o; } };
$('lang').onclick = async () => { const old = WORDS, i = old.indexOf(word), mine = own && i < 0, l = TALK.change(); count('lang-' + l, 'Changed the language'); paint(); tongue(); $('msg').textContent = ''; if (state === 'over') return; if (!from && !mine && i >= 0) { await marks(WORDS[i]); fresh(WORDS[i], own ? 'own' : ''); } else fresh(word, from ? 'link' : own ? 'own' : '', beat); };
if (TALK.lang === 'en') offer(); else paint(); tongue();
for (const k of ['pointerup', 'touchend', 'click']) addEventListener(k, () => { if (S.a) S.start(); }, { capture: true, passive: true });
cv.addEventListener('pointerdown', e => { e.preventDefault(); if (document.activeElement === $('w')) $('w').blur(); toss(e.clientX, e.clientY); });
cv.addEventListener('keydown', e => { if (e.key !== ' ' && e.key !== 'Enter') return; e.preventDefault(); const l = letters.filter(l => l.hp - (l.due || 0) > 0)[0]; if (l) toss(l.x + rnd(-.2, .2) * l.s, topOf(l) + l.s * rnd(.2, .6)); });

/* ---------- drawing ---------- */
function size() { const w = innerWidth, h = innerHeight; if (w === W && h === H) return false; W = w; H = h; D = Math.min(devicePixelRatio || 1, W > 900 ? 1.5 : 2); cv.width = W * D; cv.height = H * D; ground = H - clamp(H * .13, 58, 130); scenery(); bits = []; if (!flakes.length) for (let i = 0; i < 70; i++) flakes.push([Math.random(), Math.random(), rnd(.7, 2.6), rnd(0, 6)]); return true; }
let laying = 0, keys = false; addEventListener('keydown', () => { keys = true; }, true); addEventListener('pointerdown', () => { keys = false; }, true); function relay() { clearTimeout(laying); laying = setTimeout(() => { size(); if (word && state === 'ready') { build(word, false); } }, 80); }
addEventListener('resize', () => { if (state === 'play') { clearTimeout(laying); laying = setTimeout(() => { const hp = letters.map(l => l.hp); if (!size()) return; build(word, false); letters.forEach((l, i) => { l.hp = hp[i]; if (l.hp > 0) for (let k = l.hp; k < l.max; k++) crack(l, l.art.cw / 2, l.art.base - l.s * .4, 6); }); balls = []; }, 120); } else relay(); });
if (window.visualViewport) visualViewport.addEventListener('resize', relay);
let prev = 0; function frame(now) { requestAnimationFrame(frame); let dt = Math.min(.04, (now - prev) / 1000 || .016); prev = now; if (document.hidden || !W) return; if (slow > 0) { slow -= dt; dt *= .22; } step(dt); draw(now / 1000); }
function step(dt) {
  for (const b of beams) if (b.d < 0 || b.v) { b.v += 5200 * dt; b.d += b.v * dt; if (b.d > 0) { b.d = 0; if (b.v > 500) { b.v *= -.22; for (const L of letters) L.av += rnd(-1.4, 1.4); } else b.v = 0; } }
  for (const L of letters) { L.av += (-L.a * 90 - L.av * 5) * dt; L.a += L.av * dt; L.flash = Math.max(0, L.flash - dt * 7); }
  for (const b of balls) { b.t += dt / .24; if (b.t >= 1) land(b); } balls = balls.filter(b => b.t < 1);
  for (const b of bits) { if (b.gone) { b.gone += dt * 1.6; continue; } if (b.rest) continue; b.vy += 1900 * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.a += b.av * dt; if (b.x < b.r && b.vx < 0 || b.x > W - b.r && b.vx > 0) b.vx *= -.5; if (b.y > b.g - b.r && b.vy > 0) { b.y = b.g - b.r; if (b.vy < 130) { b.rest = true; } b.vy *= -.32; b.vx *= .6; b.av *= .5; } } bits = bits.filter(b => !(b.gone > 1));
  for (const d of dust) { d.t += dt; d.vy += 700 * dt; d.vx *= 1 - 2 * dt; d.x += d.vx * dt; d.y += d.vy * dt; } dust = dust.filter(d => d.t < d.life);
  if (fire > 0) { fire -= dt; reach -= dt; if (reach <= 0) { reach = calm ? 1.2 : rnd(.22, .5); const fx = rnd(.12, .88) * W, fy = rnd(.1, .42) * H, h = ['#ffd35a', '#ff6b8b', '#7ee0ff', '#b6ff8a', '#ffffff'][Math.random() * 5 | 0]; for (let i = 0; i < 46; i++) { const a = i / 46 * 6.283, v = rnd(.7, 1) * Math.min(W, H) * .42; sparks.push({ x: fx, y: fy, vx: Math.cos(a) * v, vy: Math.sin(a) * v, t: 0, life: rnd(.8, 1.4), h }); } S.boom(); } }
  for (const s of sparks) { s.t += dt; s.vx *= 1 - 2.4 * dt; s.vy = s.vy * (1 - 2.4 * dt) + 90 * dt; s.x += s.vx * dt; s.y += s.vy * dt; } sparks = sparks.filter(s => s.t < s.life); shake *= Math.pow(.0015, dt);
}
function draw(t) {
  x.setTransform(D, 0, 0, D, 0, 0); x.drawImage(back, 0, 0, W, H); const jx = Math.sin(t * 91) * shake, jy = Math.cos(t * 77) * shake;
  x.lineCap = 'round'; for (const s of sparks) { const k = 1 - s.t / s.life; x.globalAlpha = k; x.strokeStyle = s.h; x.lineWidth = 2.4 * k + .6; x.beginPath(); x.moveTo(s.x - s.vx * .045, s.y - s.vy * .045); x.lineTo(s.x, s.y); x.stroke(); } x.globalAlpha = 1;
  if (state === 'end' && H > 440) { const k = clamp((performance.now() - t0) / 1000 - took - .35, 0, 1), z = Math.min(W * .4, H * .24); x.save(); x.globalAlpha = k; x.translate(W / 2, H * (H < 520 ? .22 : .27)); const q = calm ? 1 : .8 + .2 * (1 - Math.pow(1 - k, 3)); x.scale(q, q); x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = font(z); x.lineJoin = 'round'; x.strokeStyle = '#3a1150'; x.lineWidth = z * .12; x.strokeText('2027', 0, 0); x.fillStyle = '#ffd35a'; x.fillText('2027', 0, 0); x.restore(); }
  x.translate(jx, jy);
  if (state !== 'end' && state !== 'over') for (const b of beams) { const y = b.y + b.d; x.strokeStyle = '#d8b98a'; x.lineWidth = Math.max(2, b.h * .22); for (const L of letters) if (L.hp > 0 && beams[L.row] === b) for (const k of [-.24, .24]) { x.beginPath(); x.moveTo(L.x + L.art.w * k, y + b.h * .5); x.lineTo(L.x + L.art.w * k + L.a * L.s * -.1, y + L.s * .34); x.stroke(); } const g = x.createLinearGradient(0, y, 0, y + b.h); g.addColorStop(0, '#9a6a3c'); g.addColorStop(1, '#5a3517'); x.fillStyle = g; x.beginPath(); rr(b.x, y, b.w, b.h, b.h * .4); x.fill(); x.fillStyle = '#fff'; x.beginPath(); rr(b.x - 2, y - b.h * .38, b.w + 4, b.h * .62, b.h * .31); x.fill(); }
  for (const L of letters) { if (L.hp <= 0) continue; const A = L.art, y = topOf(L); x.save(); x.translate(L.x, y - L.s * .1); x.rotate(L.a * .18); x.translate(-A.w / 2 - A.p, L.s * .1 - A.base + L.s * .74); x.drawImage(A.c, 0, 0, A.cw, A.ch); if (L.flash > 0) { x.globalAlpha = L.flash * .5; x.globalCompositeOperation = 'lighter'; x.drawImage(A.c, 0, 0, A.cw, A.ch); } x.restore(); }
  x.drawImage(front, -24, ground - 14, W + 48, H - ground + 60);
  for (const b of bits) { x.save(); if (b.gone) x.globalAlpha = Math.max(0, 1 - b.gone); x.translate(b.x, b.y); x.rotate(b.a); x.drawImage(b.c, -b.ox, -b.oy, b.w, b.h); x.restore(); }
  x.fillStyle = '#fff'; for (const d of dust) { x.globalAlpha = 1 - d.t / d.life; x.beginPath(); x.arc(d.x, d.y, d.r, 0, 7); x.fill(); } x.globalAlpha = 1;
  for (const b of balls) { const k = b.t, px = b.sx + (b.tx - b.sx) * k, py = b.sy + (b.ty - b.sy) * k - Math.sin(k * 3.1416) * H * .08, r = b.r * (3.1 - 2.1 * k); const g = x.createRadialGradient(px - r * .35, py - r * .4, r * .1, px, py, r); g.addColorStop(0, '#fff'); g.addColorStop(.6, '#e6f3ff'); g.addColorStop(1, '#9cc3e6'); x.fillStyle = g; x.beginPath(); for (let i = 0; i <= 14; i++) { const a = i / 14 * 6.283 + b.spin * k, q = r * (1 + .06 * Math.sin(i * 5.1)); x[i ? 'lineTo' : 'moveTo'](px + Math.cos(a) * q, py + Math.sin(a) * q); } x.fill(); }
  x.fillStyle = '#fff'; for (const f of flakes) { const y = (f[1] + t * .018 * f[2]) % 1, px = (f[0] + Math.sin(t * .4 + f[3]) * .02 + 1) % 1; x.globalAlpha = .3 + f[2] * .2; x.beginPath(); x.arc(px * W, y * H, f[2], 0, 7); x.fill(); } x.globalAlpha = 1;
}
function rr(a, b, w, h, r) { r = Math.min(r, h / 2, w / 2); x.moveTo(a + r, b); x.arcTo(a + w, b, a + w, b + h, r); x.arcTo(a + w, b + h, a, b + h, r); x.arcTo(a, b + h, a, b, r); x.arcTo(a, b, a + w, b, r); x.closePath(); }

/* ---------- start ---------- */
async function start() {
  try { await Promise.race([document.fonts.load('100px Lilita'), new Promise(r => setTimeout(r, 2500))]); } catch (e) { }
  await marks(WORDS[0]); if (TALK.lang !== 'en') count('in-' + TALK.lang, 'Saw the page in another language');
  size(); if (new Date() >= new Date(2027, 0, 2)) { state = 'over'; $('top').hidden = $('hint').hidden = true; $('over').hidden = false; requestAnimationFrame(frame); return; }
  let t = '', time = 0; try { const m = /^(.*?)(?:\.(\d{1,3}))?$/.exec(decodeURIComponent(location.hash.slice(1))); t = ICE.clean(m[1]); if (!ICE.travels(t)) t = ICE.clean(m[1], 'eu'); time = +m[2] || 0; } catch (e) { }
  requestAnimationFrame(frame); if (ICE.travels(t)) { await marks(t); fresh(t, 'link', time); count('from-link', 'Opened a word a friend sent'); names(); } else { fresh(WORDS[0], ''); names(); }
}
addEventListener('hashchange', () => { if (location.hash.length > 1) location.reload(); });
window.ICEGAME = { get s() { return { word, state, hp: letters.map(l => l.hp), spots: letters.map(l => { const b = box(l); return [b.x + b.w / 2, b.y + b.h / 2]; }) }; } };
start();
})();
