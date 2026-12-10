/* Rentley vs. Rent: sound, particles and the share card. Everything is synthesised or drawn here; no asset files. */
(function (root) {
  'use strict';
  var RVR = root.RVR = root.RVR || {};
  var INK = '#1c1c1a', PAPER = '#fffdf8', BG = '#fbfaf7', GREEN = '#2f6f4f', DEEP = '#173d2b', GOLD = '#e8b84a', RED = '#a2412f', MUT = '#6b6a64', BLUE = '#2a5d8f';
  var MONO = 'ui-monospace, "SF Mono", "JetBrains Mono", "Cascadia Mono", Menlo, Consolas, "DejaVu Sans Mono", monospace';
  var SANS = 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", Inter, Roboto, sans-serif';

  /* ================= sound ================= */
  var A = { ctx: null, on: true, master: null, noiseBuf: null, music: { playing: false, step: 0, next: 0, tense: false } };
  A.init = function () {
    if (A.ctx) return;
    var AC = root.AudioContext || root.webkitAudioContext; if (!AC) return;
    try {
      A.ctx = new AC();
      A.master = A.ctx.createGain(); A.master.gain.value = A.on ? 0.7 : 0; A.master.connect(A.ctx.destination);
      var len = A.ctx.sampleRate, buf = A.ctx.createBuffer(1, len, len), d = buf.getChannelData(0);
      for (var i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
      A.noiseBuf = buf;
    } catch (e) { A.ctx = null; }
  };
  A.resume = function () { A.init(); if (A.ctx && A.ctx.state === 'suspended') A.ctx.resume(); };
  A.set = function (on) { A.on = on; if (A.master) A.master.gain.value = on ? 0.7 : 0; };
  function tone(f, dur, type, vol, at, slide) {
    if (!A.ctx || !A.on) return;
    var t = A.ctx.currentTime + (at || 0), o = A.ctx.createOscillator(), g = A.ctx.createGain();
    o.type = type || 'triangle'; o.frequency.setValueAtTime(f, t);
    if (slide) o.frequency.exponentialRampToValueAtTime(slide, t + dur);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g); g.connect(A.master); o.start(t); o.stop(t + dur + 0.02);
  }
  function noise(dur, vol, at, freq, ftype) {
    if (!A.ctx || !A.on) return;
    var t = A.ctx.currentTime + (at || 0), s = A.ctx.createBufferSource(), g = A.ctx.createGain(), f = A.ctx.createBiquadFilter();
    s.buffer = A.noiseBuf; f.type = ftype || 'bandpass'; f.frequency.value = freq || 2000;
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.connect(f); f.connect(g); g.connect(A.master); s.start(t, Math.random() * 0.5, dur + 0.02);
  }
  function semi(f, n) { return f * Math.pow(2, n / 12); }
  A.tap = function (p) { tone(380 + 420 * p, 0.05, 'square', 0.05); };
  A.done = function (flow, kind) {
    var f = semi(659, Math.min(10, flow));
    if (kind === 'whale') { [0, 4, 7, 12, 16].forEach(function (n, i) { tone(semi(523, n), 0.16, 'triangle', 0.16, i * 0.07); }); return; }
    tone(f, 0.08, 'triangle', 0.14); tone(semi(f, 5), 0.17, 'triangle', 0.14, 0.065);
  };
  A.left = function () { tone(230, 0.2, 'sawtooth', 0.05, 0, 110); };
  A.decline = function () { noise(0.12, 0.07, 0, 2600, 'highpass'); tone(1318, 0.25, 'sine', 0.09, 0.05); tone(1760, 0.3, 'sine', 0.06, 0.12); };
  A.buy = function () { tone(330, 0.07, 'square', 0.07); tone(494, 0.07, 'square', 0.07, 0.06); tone(659, 0.14, 'square', 0.07, 0.12); };
  A.nope = function () { tone(160, 0.12, 'square', 0.05); };
  A.tick = function () { noise(0.03, 0.06, 0, 6500, 'highpass'); };
  A.print = function () { noise(0.03, 0.05, 0, 3200, 'bandpass'); };
  A.stamp = function () { tone(95, 0.28, 'sine', 0.6, 0, 42); noise(0.14, 0.3, 0, 700, 'lowpass'); };
  A.paid = function () { [0, 4, 7, 12].forEach(function (n, i) { tone(semi(523, n), 0.3, 'triangle', 0.15, 0.12 + i * 0.09); }); };
  A.late = function () { tone(392, 0.22, 'sawtooth', 0.07, 0.1); tone(370, 0.22, 'sawtooth', 0.07, 0.34); tone(311, 0.5, 'sawtooth', 0.07, 0.58, 290); };
  A.evicted = function () { [0, -1, -2, -3].forEach(function (n, i) { tone(semi(311, n), i === 3 ? 0.9 : 0.34, 'sawtooth', 0.08, 0.15 + i * 0.36, i === 3 ? semi(311, -6) : 0); }); };
  A.letter = function () { noise(0.2, 0.07, 0, 1700, 'bandpass'); noise(0.12, 0.05, 0.14, 2400, 'bandpass'); };
  A.charge = function () { tone(170, 0.45, 'sawtooth', 0.18, 0, 55); noise(0.3, 0.22, 0, 380, 'lowpass'); };
  A.event = function () { tone(784, 0.25, 'sine', 0.12); tone(622, 0.4, 'sine', 0.12, 0.2); };
  A.win = function () { [0, 4, 7, 12, 7, 12, 16].forEach(function (n, i) { tone(semi(523, n), 0.28, 'triangle', 0.16, i * 0.11); }); };
  A.first = function () { [0, 7, 12].forEach(function (n, i) { tone(semi(659, n), 0.2, 'triangle', 0.14, i * 0.08); }); };

  var CHORDS = [
    { b: 130.81, n: [261.63, 329.63, 392.0] }, { b: 110.0, n: [220.0, 261.63, 329.63] },
    { b: 87.31, n: [174.61, 220.0, 261.63] }, { b: 98.0, n: [196.0, 246.94, 293.66] }
  ];
  A.musicStart = function () { if (!A.ctx) return; A.music.playing = true; A.music.next = A.ctx.currentTime + 0.05; };
  A.musicStop = function () { A.music.playing = false; };
  A.musicTick = function () {
    var m = A.music; if (!m.playing || !A.ctx || !A.on) return;
    var bpm = m.tense ? 128 : 102, stepDur = 60 / bpm / 4, guard = 0;
    if (m.next < A.ctx.currentTime - 0.3) m.next = A.ctx.currentTime + 0.02;
    while (m.next < A.ctx.currentTime + 0.14 && guard++ < 8) {
      var st = m.step % 16, ch = CHORDS[Math.floor(m.step / 16) % 4], at = m.next - A.ctx.currentTime;
      if (st === 0 || st === 6 || st === 8 || st === 11) tone(ch.b, 0.22, 'triangle', 0.085, at);
      if (st === 2 || st === 4 || st === 7 || st === 10 || st === 12 || st === 14) tone(ch.n[(st + (st > 8 ? 1 : 0)) % 3] * 2, 0.16, 'sine', 0.03, at);
      if (m.tense && st % 2 === 1) noise(0.025, 0.02, at, 7000, 'highpass');
      if (m.tense && st % 4 === 0) tone(ch.n[0] * 4, 0.06, 'square', 0.012, at);
      m.next += stepDur; m.step = (m.step + 1) % 64;
    }
  };
  RVR.Audio = A;

  /* ================= particles ================= */
  var FX = { c: null, g: null, w: 0, h: 0, dpr: 1, parts: [], reduce: false };
  FX.init = function (canvas) {
    FX.c = canvas; FX.g = canvas.getContext('2d');
    FX.reduce = !!(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches);
    FX.resize();
  };
  FX.resize = function () {
    if (!FX.c) return;
    var r = FX.c.getBoundingClientRect(); FX.dpr = Math.min(2, root.devicePixelRatio || 1);
    FX.w = r.width; FX.h = r.height; FX.c.width = Math.round(r.width * FX.dpr); FX.c.height = Math.round(r.height * FX.dpr);
  };
  FX.coins = function (x0, y0, x1, y1, n, onLand) {
    n = FX.reduce ? 1 : n;
    for (var i = 0; i < n; i++) {
      FX.parts.push({ k: 'coin', x0: x0 + (Math.random() - 0.5) * 30, y0: y0 + (Math.random() - 0.5) * 16, x1: x1, y1: y1,
        cx: (x0 + x1) / 2 + (Math.random() - 0.5) * 120, cy: Math.min(y0, y1) - 40 - Math.random() * 70,
        t: -i * 0.045, d: 0.45 + Math.random() * 0.2, cb: i === 0 ? onLand : null });
    }
  };
  FX.text = function (x, y, str, color, size) {
    FX.parts.push({ k: 'text', x: x, y: y, s: str, c: color || GREEN, z: size || 17, t: 0, d: 1.0 });
  };
  FX.confetti = function (x, y, n) {
    if (FX.reduce) return;
    var cols = [GREEN, GOLD, RED, BLUE, INK];
    for (var i = 0; i < n; i++) {
      var a = -Math.PI / 2 + (Math.random() - 0.5) * 2.2, v = 220 + Math.random() * 380;
      FX.parts.push({ k: 'conf', x: x, y: y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, r: Math.random() * 6, vr: (Math.random() - 0.5) * 14, c: cols[i % cols.length], w: 6 + Math.random() * 7, t: 0, d: 1.5 + Math.random() * 0.8 });
    }
  };
  FX.frame = function (dt) {
    var g = FX.g; if (!g) return;
    g.setTransform(FX.dpr, 0, 0, FX.dpr, 0, 0); g.clearRect(0, 0, FX.w, FX.h);
    for (var i = FX.parts.length - 1; i >= 0; i--) {
      var p = FX.parts[i]; p.t += dt;
      if (p.t < 0) continue;
      var u = p.t / p.d;
      if (u >= 1) { FX.parts.splice(i, 1); if (p.cb) p.cb(); continue; }
      if (p.k === 'coin') {
        var e = u * u * (3 - 2 * u), a = (1 - e) * (1 - e), b = 2 * (1 - e) * e, c = e * e;
        var x = a * p.x0 + b * p.cx + c * p.x1, y = a * p.y0 + b * p.cy + c * p.y1, sx = Math.abs(Math.cos(p.t * 14)) * 0.7 + 0.3;
        g.save(); g.translate(x, y); g.scale(sx, 1);
        g.beginPath(); g.arc(0, 0, 7, 0, 6.3); g.fillStyle = GOLD; g.fill(); g.lineWidth = 2.5; g.strokeStyle = INK; g.stroke();
        g.restore();
      } else if (p.k === 'text') {
        g.globalAlpha = u < 0.7 ? 1 : (1 - u) / 0.3;
        g.font = '800 ' + p.z + 'px ' + MONO; g.textAlign = 'center'; g.lineWidth = 4; g.lineJoin = 'round';
        g.strokeStyle = PAPER; g.strokeText(p.s, p.x, p.y - 46 * (1 - Math.pow(1 - u, 2)));
        g.fillStyle = p.c; g.fillText(p.s, p.x, p.y - 46 * (1 - Math.pow(1 - u, 2)));
        g.globalAlpha = 1;
      } else {
        p.vy += 900 * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.r += p.vr * dt; p.vx *= 0.99;
        g.globalAlpha = u < 0.8 ? 1 : (1 - u) / 0.2;
        g.save(); g.translate(p.x, p.y); g.rotate(p.r); g.fillStyle = p.c; g.fillRect(-p.w / 2, -p.w / 3, p.w, p.w * 0.66); g.restore();
        g.globalAlpha = 1;
      }
    }
  };
  RVR.FX = FX;

  /* ================= share card ================= */
  function money(n) { return '$' + Math.round(n).toLocaleString('en-US'); }
  function rrect(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
  function wrap(g, text, maxW) {
    var words = String(text).split(' '), lines = [], cur = '';
    for (var i = 0; i < words.length; i++) {
      var t = cur ? cur + ' ' + words[i] : words[i];
      if (g.measureText(t).width > maxW && cur) { lines.push(cur); cur = words[i]; } else cur = t;
    }
    if (cur) lines.push(cur);
    return lines;
  }
  function drawRentley(g, x, y, size, mood) {
    var k = size / 800;
    g.save(); g.translate(x, y); g.scale(k, k); g.lineJoin = 'round'; g.lineCap = 'round';
    g.strokeStyle = INK; g.lineWidth = 20; g.beginPath(); g.moveTo(400, 150); g.lineTo(400, 72); g.stroke();
    g.beginPath(); g.arc(400, 60, 28, 0, 6.3); g.fillStyle = GOLD; g.fill(); g.lineWidth = 12; g.stroke();
    g.beginPath(); g.moveTo(400, 150); g.lineTo(640, 350); g.lineTo(640, 650); g.lineTo(160, 650); g.lineTo(160, 350); g.closePath();
    g.fillStyle = PAPER; g.fill(); g.lineWidth = 20; g.stroke();
    g.beginPath(); g.moveTo(130, 370); g.lineTo(400, 145); g.lineTo(670, 370); g.lineWidth = 36; g.stroke();
    g.beginPath(); g.moveTo(150, 372); g.lineTo(400, 163); g.lineTo(650, 372); g.lineWidth = 12; g.strokeStyle = GREEN; g.stroke();
    g.strokeStyle = INK; g.fillStyle = INK;
    if (mood === 'dead') {
      g.lineWidth = 24; g.beginPath();
      [[288, 405, 352, 485], [352, 405, 288, 485], [448, 405, 512, 485], [512, 405, 448, 485]].forEach(function (l) { g.moveTo(l[0], l[1]); g.lineTo(l[2], l[3]); });
      g.stroke();
      g.lineWidth = 28; g.beginPath(); g.moveTo(310, 595); g.quadraticCurveTo(400, 530, 490, 595); g.stroke();
    } else if (mood === 'happy') {
      g.lineWidth = 28; g.beginPath(); g.moveTo(282, 470); g.quadraticCurveTo(320, 395, 358, 470); g.moveTo(442, 470); g.quadraticCurveTo(480, 395, 518, 470); g.stroke();
      g.beginPath(); g.moveTo(300, 545); g.quadraticCurveTo(400, 610, 500, 545); g.stroke();
    } else {
      rrect(g, 285, 400, 70, 90, 22); g.fill(); rrect(g, 445, 400, 70, 90, 22); g.fill();
      g.lineWidth = 28; g.beginPath(); g.moveTo(300, 545); g.quadraticCurveTo(400, 610, 500, 545); g.stroke();
    }
    g.restore();
  }
  var Card = {};
  /* d: { tag, months, over, year, history[], earned, jobs, declined, line, realDay, realEarned, rent } */
  Card.draw = function (d) {
    var W = 1080, H = 1350, c = document.createElement('canvas'); c.width = W; c.height = H;
    var g = c.getContext('2d'), i;
    g.fillStyle = BG; g.fillRect(0, 0, W, H);
    g.fillStyle = 'rgba(47,111,79,.09)'; for (i = 190; i < H - 150; i += 46) g.fillRect(0, i, W, 2);
    g.fillStyle = DEEP; g.fillRect(0, 0, W, 150);
    g.fillStyle = '#fff'; g.font = '900 62px ' + SANS; g.textBaseline = 'middle'; g.textAlign = 'left'; g.fillText('Rentley', 56, 78);
    var w1 = g.measureText('Rentley ').width; g.fillStyle = '#e9907d'; g.font = 'italic 800 62px ' + SANS; g.fillText('vs.', 56 + w1, 78);
    var w2 = g.measureText('vs. ').width; g.fillStyle = '#fff'; g.font = '900 62px ' + SANS; g.fillText('Rent', 56 + w1 + w2, 78);
    g.textAlign = 'right'; g.fillStyle = GOLD; g.font = '800 34px ' + MONO; g.fillText(d.tag, W - 56, 78);

    drawRentley(g, 30, 170, 400, d.over ? 'dead' : 'happy');
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    g.fillStyle = MUT; g.font = '800 34px ' + MONO; g.fillText(d.over ? 'KEPT THE LIGHTS ON FOR' : 'STILL STANDING AFTER', 440, 262);
    g.fillStyle = INK; g.font = '900 150px ' + SANS; g.fillText(String(d.months), 432, 410);
    var nw = g.measureText(String(d.months)).width; g.font = '900 64px ' + SANS; g.fillText(d.months === 1 ? 'MONTH' : 'MONTHS', 452 + nw, 410);
    g.save(); g.translate(735, 488); g.rotate(-0.1);
    var st = d.year ? 'SURVIVED YEAR ONE' : d.over ? 'THEN EVICTED' : 'RENT PAID';
    g.font = '900 44px ' + MONO; var sw = g.measureText(st).width + 44; g.lineWidth = 7; g.strokeStyle = d.over && !d.year ? RED : GREEN; g.fillStyle = 'rgba(255,255,255,.8)';
    rrect(g, -sw / 2, -40, sw, 80, 12); g.fill(); g.stroke(); g.fillStyle = g.strokeStyle; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(st, 0, 2);
    g.restore();

    // one box per month
    var n = d.history.length, per = Math.min(n, 12), bw = Math.min(70, Math.floor((W - 112 - (per - 1) * 10) / Math.max(per, 1))), rows = Math.ceil(n / 12), y0 = 566;
    for (i = 0; i < n; i++) {
      var col = i % 12, row = Math.floor(i / 12), x = 56 + col * (bw + 10), y = y0 + row * (bw + 10), h = d.history[i];
      rrect(g, x, y, bw, bw, 12); g.fillStyle = h === 'paid' ? GREEN : h === 'grace' ? GOLD : h === 'late' ? RED : INK; g.fill();
      g.strokeStyle = '#fff'; g.lineWidth = 7; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath();
      var cx = x + bw / 2, cy = y + bw / 2, u = bw / 70;
      if (h === 'paid') { g.moveTo(cx - 16 * u, cy + 1 * u); g.lineTo(cx - 4 * u, cy + 13 * u); g.lineTo(cx + 18 * u, cy - 13 * u); }
      else if (h === 'grace') { g.strokeStyle = INK; g.moveTo(cx - 14 * u, cy); g.lineTo(cx + 14 * u, cy); }
      else if (h === 'late') { g.rect(cx - 17 * u, cy - 11 * u, 34 * u, 22 * u); g.moveTo(cx - 17 * u, cy - 11 * u); g.lineTo(cx, cy + 3 * u); g.lineTo(cx + 17 * u, cy - 11 * u); }
      else { g.moveTo(cx - 13 * u, cy - 13 * u); g.lineTo(cx + 13 * u, cy + 13 * u); g.moveTo(cx + 13 * u, cy - 13 * u); g.lineTo(cx - 13 * u, cy + 13 * u); }
      g.stroke();
    }
    var y1 = y0 + rows * (bw + 10) + 14;

    // three numbers
    var cols = [['PRETEND DOLLARS', money(d.earned)], ['JOBS DONE', String(d.jobs)], ['SHADY OFFERS REFUSED', String(d.declined)]], cw = (W - 112 - 40) / 3;
    for (i = 0; i < 3; i++) {
      var x2 = 56 + i * (cw + 20);
      rrect(g, x2, y1, cw, 132, 16); g.fillStyle = PAPER; g.fill(); g.lineWidth = 4; g.strokeStyle = INK; g.stroke();
      g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.fillStyle = MUT; g.font = '800 21px ' + MONO; g.fillText(cols[i][0], x2 + cw / 2, y1 + 40);
      g.fillStyle = INK; var fs = 58; g.font = '900 ' + fs + 'px ' + MONO;
      while (g.measureText(cols[i][1]).width > cw - 30 && fs > 28) { fs -= 4; g.font = '900 ' + fs + 'px ' + MONO; }
      g.fillText(cols[i][1], x2 + cw / 2, y1 + 104);
    }
    var y2 = y1 + 150, y3 = H - 150 - 124 - 22;

    // the line: shrink the type until it fits between the numbers and the real-life band
    var qs = 46, lines, lh, avail = y3 - y2 - 16;
    do { g.font = '800 ' + qs + 'px ' + SANS; lines = wrap(g, '\u201c' + d.line + '\u201d', W - 150); lh = Math.round(qs * 1.26); qs -= 3; } while (lines.length * lh > avail && qs > 24);
    g.textAlign = 'left'; g.textBaseline = 'alphabetic'; g.fillStyle = INK;
    var qy = y2 + Math.max(0, (avail - lines.length * lh) / 2) + lh * 0.82;
    for (i = 0; i < lines.length; i++) g.fillText(lines[i], 70, qy + i * lh);

    // real life band
    rrect(g, 56, y3, W - 112, 124, 16); g.fillStyle = '#fff8e6'; g.fill(); g.setLineDash([14, 10]); g.lineWidth = 4; g.strokeStyle = INK; g.stroke(); g.setLineDash([]);
    g.beginPath(); g.arc(96, y3 + 44, 11, 0, 6.3); g.fillStyle = '#e2574c'; g.fill();
    g.fillStyle = RED; g.font = '800 26px ' + MONO; g.textAlign = 'left'; g.fillText('REAL LIFE, DAY ' + d.realDay, 120, y3 + 54);
    g.fillStyle = INK; g.font = '700 30px ' + SANS;
    g.fillText('The real Rentley has earned ' + '$' + d.realEarned.toFixed(2) + ' of its $' + d.rent + ' rent.', 80, y3 + 98);

    // footer
    g.fillStyle = DEEP; g.fillRect(0, H - 150, W, 150);
    g.fillStyle = '#fff'; g.font = '900 54px ' + MONO; g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillText('rentleyai.com/play', 56, H - 92);
    g.fillStyle = '#b9d2c2'; g.font = '600 26px ' + SANS; g.fillText('A real AI agent trying to pay its own rent. Can you do better?', 56, H - 44);
    g.lineWidth = 14; g.strokeStyle = INK; g.strokeRect(7, 7, W - 14, H - 14);
    return c;
  };
  Card.drawRentley = drawRentley;
  RVR.Card = Card;
})(typeof window !== 'undefined' ? window : globalThis);
