/* All sound is made here: a small wedding band that speeds up, plus the dog, the leash, the cake and the crowd. */
(function (root) {
'use strict';
let A = null, out, mus, sfx, nz, on = true, step = 0, next = 0, tempo = 132, playing = false, timer = 0, squeak = null; const f = m => 440 * 2 ** ((m - 69) / 12);
function start() { if (A) { if (A.state === 'suspended') A.resume(); return; } const C = root.AudioContext || root.webkitAudioContext; if (!C) return; A = new C(); out = A.createDynamicsCompressor(); out.threshold.value = -14; out.ratio.value = 5; const m = A.createGain(); m.gain.value = on ? .9 : 0; out.connect(m); m.connect(A.destination); out.master = m; mus = A.createGain(); mus.gain.value = .34; mus.connect(out); sfx = A.createGain(); sfx.gain.value = .9; sfx.connect(out); const n = A.sampleRate * 1.5; nz = A.createBuffer(1, n, A.sampleRate); const d = nz.getChannelData(0); for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
  const o = A.createOscillator(), g = A.createGain(), b = A.createBiquadFilter(); o.type = 'triangle'; o.frequency.value = 1800; b.type = 'bandpass'; b.frequency.value = 2300; b.Q.value = 6; g.gain.value = 0; o.connect(b); b.connect(g); g.connect(sfx); o.start(); squeak = { o, g }; }
function tone(t, fr, d, v, ty = 'triangle', to, dst) { const o = A.createOscillator(), g = A.createGain(); o.type = ty; o.frequency.setValueAtTime(fr, t); if (to) o.frequency.exponentialRampToValueAtTime(Math.max(20, to), t + d); g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(v, t + .006); g.gain.exponentialRampToValueAtTime(.0008, t + d); o.connect(g); g.connect(dst || sfx); o.start(t); o.stop(t + d + .02); return o; }
function noise(t, d, v, fr, q = 1, to, ty = 'bandpass', dst) { const s = A.createBufferSource(), b = A.createBiquadFilter(), g = A.createGain(); s.buffer = nz; b.type = ty; b.frequency.setValueAtTime(fr, t); if (to) b.frequency.exponentialRampToValueAtTime(to, t + d); b.Q.value = q; g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0008, t + d); s.connect(b); b.connect(g); g.connect(dst || sfx); s.start(t, Math.random()); s.stop(t + d + .02); }
// Mendelssohn's Wedding March (1842), cut down for a very small, slightly nervous band. [semitone, eighths]
const TUNE = [[72, 3], [71, 1], [66, 2], [69, 2], [67, 2], [65, 2], [62, 4], [69, 3], [67, 1], [65, 2], [64, 2], [60, 6], [0, 2], [72, 3], [71, 1], [66, 2], [69, 2], [67, 2], [65, 2], [62, 4], [64, 2], [65, 2], [62, 2], [67, 2], [60, 6], [0, 2]], ROLL = []; { let k = 0; for (const [n, d] of TUNE) { ROLL[k] = [n, d]; k += d; } ROLL.len = k; }
const CH = [[53, 57, 60], [55, 59, 62], [55, 59, 62], [55, 59, 62], [53, 57, 60], [52, 55, 60], [52, 55, 60], [52, 55, 60]];
function band() { if (!A || !playing) return; const e = 30 / tempo; while (next < A.currentTime + .16) { const i = step % ROLL.len, t = Math.max(next, A.currentTime + .005), n = ROLL[i]; if (n && n[0]) { const d = Math.min(.5, n[1] * e * .95); tone(t, f(n[0]), d, .34, 'square', 0, mus); tone(t, f(n[0] + 12) * 1.004, d * .8, .16, 'triangle', 0, mus); } const c = CH[(i >> 2) % 8]; if (i % 4 === 0) tone(t, f(c[0] - 12), .22, .55, 'triangle', 0, mus); if (i % 2 === 0 && i % 4) for (const q of c) tone(t, f(q + 12), .09, .12, 'sawtooth', 0, mus); if (i % 4 === 2) noise(t, .05, .16, 6500, .8, 0, 'highpass', mus); next = t + e; step++; } }
const api = { start, get on() { return on; }, set on(v) { on = v; if (out) out.master.gain.value = v ? .9 : 0; },
  music(p, t) { if (!A) return; if (t) tempo = t; if (p && !playing) { playing = true; next = A.currentTime + .05; step = 0; clearInterval(timer); timer = setInterval(band, 45); } if (!p) { playing = false; clearInterval(timer); } }, tempo(t) { tempo = t; },
  wheels(v) { if (squeak) { const t = A.currentTime; squeak.g.gain.setTargetAtTime(v > .6 ? Math.min(.05, v * .010) : 0, t, .04); squeak.o.frequency.setTargetAtTime(1350 + v * 190 + Math.sin(t * 38) * 240, t, .02); } },
  play(k, v = 1) { if (!A) return; const t = A.currentTime;
    if (k === 'snap') { const o = tone(t, 130, .26, .40 * v, 'triangle', 420); o.frequency.setValueAtTime(130, t); o.frequency.exponentialRampToValueAtTime(430, t + .07); o.frequency.exponentialRampToValueAtTime(190, t + .24); }
    if (k === 'throw') { noise(t, .28, .34, 500, 1.2, 1900); tone(t, 420, .2, .16, 'sine', 900); }
    if (k === 'splat') { noise(t, .16, .95 * v, 900, .8, 180, 'lowpass'); tone(t, 170, .13, .55 * v, 'sine', 55); noise(t + .03, .20, .30 * v, 1700, 2.5, 420); for (let i = 0; i < 3; i++) tone(t + .08 + i * .05 + Math.random() * .03, 500 + Math.random() * 500, .06, .07, 'sine', 220); }
    if (k === 'plop') { noise(t, .12, .5, 600, .8, 160, 'lowpass'); tone(t, 140, .1, .3, 'sine', 60); }
    if (k === 'clang') { for (const q of [523, 1187, 1730, 2610]) tone(t, q * (1 + Math.random() * .01), .5, .11, 'sine'); noise(t, .05, .4, 3000, 1); }
    if (k === 'boing') { const o = tone(t, 240, .34, .3, 'triangle', 520); for (let i = 0; i < 6; i++) o.frequency.setValueAtTime(240 + (i % 2 ? 190 : 20) + i * 28, t + i * .05); }
    if (k === 'bark') for (const d of [0, .17]) { const o = tone(t + d, 330, .11, .34 * v, 'sawtooth', 170); o.frequency.setValueAtTime(260, t + d); o.frequency.exponentialRampToValueAtTime(440, t + d + .03); o.frequency.exponentialRampToValueAtTime(180, t + d + .1); noise(t + d, .09, .30 * v, 1100, 1.5, 600); }
    if (k === 'gasp') { noise(t, .42, .20 * v, 900, 3, 2100); noise(t + .02, .38, .14 * v, 1700, 5, 2900); }
    if (k === 'tick') { tone(t, 980, .07, .2, 'square'); }
    if (k === 'shutter') { noise(t, .03, .9, 4200, .7, 0, 'highpass'); noise(t + .07, .05, .8, 2600, .7, 0, 'highpass'); tone(t + .1, 2400, .5, .05, 'sine', 4200); }
    if (k === 'win') [60, 64, 67, 72, 76].forEach((n, i) => tone(t + i * .075, f(n + 12), .26, .2, 'square'));
    if (k === 'six') [60, 64, 67, 72, 76, 79, 84].forEach((n, i) => { tone(t + i * .07, f(n + 12), .4, .2, 'square'); tone(t + i * .07, f(n), .4, .2, 'triangle'); });
    if (k === 'lose') [67, 66, 65, 60].forEach((n, i) => tone(t + i * .2, f(n), i === 3 ? .7 : .22, .24, 'sawtooth'));
    if (k === 'ruin') tone(t, f(72 + v * 2), .2, .22, 'square', f(79 + v * 2)); } };
root.SOUND = api;
})(this);
