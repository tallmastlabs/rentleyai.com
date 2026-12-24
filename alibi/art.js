// Everything on screen is drawn here with canvas paths. World is 1000 x 760. No picture files.
'use strict';
const ART = (() => {
  const INK = '#12152e', TAU = Math.PI * 2;
  let c;
  const cl = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), ez = v => { v = cl(v); return v * v * (3 - 2 * v); };
  const pop = v => { v = cl(v); return v === 1 ? 1 : 1 - Math.pow(2, -9 * v) * Math.cos(v * 13); };
  const mix = (a, b, t) => a + (b - a) * t;
  function P(fill, stroke, w, f) { c.beginPath(); f(); if (fill) { c.fillStyle = fill; c.fill(); } if (stroke) { c.strokeStyle = stroke; c.lineWidth = w; c.stroke(); } }
  const ell = (x, y, rx, ry, r = 0) => c.ellipse(x, y, rx, ry, r, 0, TAU);
  const rr = (x, y, w, h, r) => c.roundRect(x, y, w, h, r);
  const at = (x, y, s, r, f) => { c.save(); c.translate(x, y); if (r) c.rotate(r); if (Array.isArray(s)) c.scale(s[0], s[1]); else if (s !== 1) c.scale(s, s); f(); c.restore(); };

  /* ---- set ---- */
  const stars = Array.from({ length: 60 }, (_, i) => [(i * 379) % 1000, (i * 211) % 300, 1 + (i % 3) * .7, i]);
  function sky(t) {
    const g = c.createLinearGradient(0, 0, 0, 560); g.addColorStop(0, '#11143a'); g.addColorStop(.6, '#2b2a68'); g.addColorStop(1, '#6a3f86');
    c.fillStyle = g; c.fillRect(-200, -200, 1400, 800);
    for (const [x, y, r, i] of stars) { c.globalAlpha = .45 + .4 * Math.sin(t * 1.5 + i); P('#fff', 0, 0, () => ell(x, y, r, r)); } c.globalAlpha = 1;
    P('#ffe9b8', 0, 0, () => ell(150, 120, 42, 42)); P('#1b1c4c', 0, 0, () => ell(168, 110, 38, 38));
    c.fillStyle = '#231f56'; for (let i = 0; i < 14; i++) { const h = 60 + (i * 73) % 120, x = -120 + i * 95; c.fillRect(x, 470 - h, 82, h + 40); }
    c.fillStyle = '#ffd27a'; for (let i = 0; i < 40; i++) if (i % 3) { const b = i % 14, h = 60 + (b * 73) % 120, y = 482 - h + (i % 4) * 26; if (y < 450) c.fillRect(-106 + b * 95 + (i % 3) * 22, y, 9, 12); }
  }
  function road(off) {
    const g = c.createLinearGradient(0, 480, 0, 760); g.addColorStop(0, '#2c3264'); g.addColorStop(1, '#191c42');
    c.fillStyle = '#434a86'; c.fillRect(-200, 480, 1400, 26); c.fillStyle = '#6d74b4'; c.fillRect(-200, 480, 1400, 6);
    c.fillStyle = g; c.fillRect(-200, 506, 1400, 400);
    c.fillStyle = '#ffd98a'; for (let i = -3; i < 9; i++) c.fillRect(i * 170 - (off % 170), 716, 92, 11);
  }
  function neon(txt, x, y, size, col, on = 1) {
    c.font = `700 ${size}px BarlowC, sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.save(); c.shadowColor = col; c.shadowBlur = 34 * on; c.fillStyle = on > .5 ? '#fff4f1' : '#76587f'; c.fillText(txt, x, y); c.shadowBlur = 14 * on; c.fillText(txt, x, y); c.restore();
  }
  function clerk(x, y, t, look, face) { // a possum who has seen worse
    at(x, y, 1, 0, () => {
      P('#e2575f', INK, 6, () => rr(-52, 44, 104, 90, 26)); P('#fff', 0, 0, () => rr(-12, 62, 40, 16, 5));
      for (const s of [-1, 1]) { P('#4a4560', INK, 6, () => ell(s * 42, -44, 20, 22)); P('#e9a9b4', 0, 0, () => ell(s * 42, -42, 10, 12)); }
      P('#eceaf2', INK, 6, () => { c.moveTo(-54, -14); c.bezierCurveTo(-54, -66, 54, -66, 54, -14); c.bezierCurveTo(50, 22, 18, 56, 0, 58); c.bezierCurveTo(-18, 56, -50, 22, -54, -14); });
      P('#f3a0ad', INK, 5, () => ell(0, 50, 11, 8));
      const bl = Math.sin(t * 1.9 + 2) > .97 ? .1 : 1;
      for (const s of [-1, 1]) { P('#4a4560', 0, 0, () => ell(s * 22, -8, 17, 20 * Math.max(bl, .4), s * .3)); P('#fff', 0, 0, () => ell(s * 22, -8, 9, 11 * bl)); if (bl > .5) P(INK, 0, 0, () => ell(s * 22 + look * 4, -6, 5, 6)); P(0, INK, 5, () => { c.moveTo(s * 34, -36); c.lineTo(s * 10, -33); }); }
      P(0, INK, 5, () => { if (face) ell(0, 30, 6, 7); else { c.moveTo(-12, 30); c.lineTo(12, 30); } });
      P('#e2575f', INK, 6, () => { c.moveTo(-46, -44); c.quadraticCurveTo(0, -96, 46, -44); c.quadraticCurveTo(0, -58, -46, -44); }); P('#e2575f', INK, 6, () => rr(-58, -52, 60, 13, 6));
    });
  }
  function shop(x, t, o = {}) {
    at(x, 0, 1, 0, () => {
      P('#c9466b', INK, 7, () => rr(0, 150, 620, 334, 16)); P('#a83560', 0, 0, () => c.rect(4, 400, 612, 80));
      c.fillStyle = '#f2f0ff'; for (let i = 0; i < 10; i++) if (i % 2) { c.beginPath(); c.moveTo(20 + i * 58, 206); c.lineTo(78 + i * 58, 206); c.lineTo(78 + i * 58, 236); c.arc(49 + i * 58, 236, 29, 0, Math.PI); c.fill(); }
      c.fillStyle = '#ffc53d'; for (let i = 0; i < 10; i++) if (!(i % 2)) { c.beginPath(); c.moveTo(20 + i * 58, 206); c.lineTo(78 + i * 58, 206); c.lineTo(78 + i * 58, 236); c.arc(49 + i * 58, 236, 29, 0, Math.PI); c.fill(); }
      P(0, INK, 6, () => { c.moveTo(16, 206); c.lineTo(604, 206); });
      c.save(); c.shadowColor = '#ffe28a'; c.shadowBlur = 50; P('#ffe7a3', INK, 7, () => rr(330, 282, 224, 150, 10)); c.restore();
      c.save(); c.beginPath(); c.rect(334, 286, 216, 142); c.clip(); P('#f6c86c', 0, 0, () => c.rect(334, 300, 216, 10)); clerk(442, 366, t, o.look ?? -1, o.face); c.restore();
      P('#8f2c55', INK, 6, () => rr(316, 424, 252, 20, 8));
      P('#ffe7a3', INK, 6, () => rr(60, 290, 190, 116, 8)); c.fillStyle = '#7a2b52'; c.font = '700 30px BarlowC, sans-serif'; c.textAlign = 'left'; c.textBaseline = 'middle';
      c.fillText('FRIES', 80, 318); c.fillText('MORE FRIES', 80, 350); c.fillText('SAD SALAD', 80, 382);
      P('#2a2358', INK, 7, () => rr(150, 46, 320, 96, 18)); const fl = Math.sin(t * 31) > .985 ? .3 : 1; neon('ALL NIGHT FRIES', 310, 96, 48, '#ff4f78', fl);
      P(INK, 0, 0, () => { c.rect(190, 140, 10, 14); c.rect(420, 140, 10, 14); });
    });
  }

  /* ---- raccoon: x,y is the neck ---- */
  const COL = { you: '#ffc53d', them: '#5cc4ff' };
  function rac(x, y, s, who, o = {}) {
    const { look = 0, eyes = 'open', mouth = 'flat', cheek = 0, t = 0, tilt = 0, tail = 0, legs = 0, ph = who === 'you' ? 0 : 1.7 } = o, col = COL[who] || '#aab';
    const FUR = '#9aa1bd', FD = '#737a9c', LT = '#eceff8', MASK = '#2a2c4d', br = Math.sin(t * 2.4 + ph) * 2;
    at(x, y, s, tilt, () => {
      c.lineJoin = c.lineCap = 'round';
      if (tail) at(-46, 150, 1, -.5 + Math.sin(t * 3 + ph) * .16, () => {
        const T = () => { c.moveTo(0, 0); c.bezierCurveTo(-60, 10, -128, -30, -112, -104); c.bezierCurveTo(-102, -140, -58, -130, -56, -96); c.bezierCurveTo(-54, -62, -26, -50, 8, -44); c.closePath(); };
        P(FUR, INK, 7, T); c.save(); c.beginPath(); T(); c.clip(); c.lineWidth = 17; c.strokeStyle = MASK; for (const [a, b, d, e] of [[-130, -92, -40, -100], [-124, -46, -62, -78], [-72, 0, -40, -60]]) { c.beginPath(); c.moveTo(a, b); c.lineTo(d, e); c.stroke(); } c.restore();
      });
      if (legs) for (const k of [-1, 1]) P(FD, INK, 7, () => rr(k * 30 - 19, 160, 38, 56, 16));
      if (o.body !== 0) { P(FUR, INK, 7, () => { c.moveTo(-40, 6); c.bezierCurveTo(-86, 50, -82, 190, -46, 196); c.lineTo(46, 196); c.bezierCurveTo(82, 190, 86, 50, 40, 6); c.closePath(); }); P(LT, 0, 0, () => ell(0, 116, 38, 62)); }
      const arm = (k, a) => { if (!a) return; const [hx, hy] = a, ex = mix(k * 62, hx, .5) + k * 20, ey = mix(62, hy, .5) + 16; c.beginPath(); c.moveTo(k * 54, 56); c.quadraticCurveTo(ex, ey, hx, hy); c.strokeStyle = INK; c.lineWidth = 38; c.stroke(); c.strokeStyle = FD; c.lineWidth = 25; c.stroke(); P(MASK, INK, 5, () => ell(hx, hy, 19, 18)); };
      if (!o.front) { arm(-1, o.L); arm(1, o.R); }
      // head
      at(0, -52 + br, 1, 0, () => {
        const puff = cheek * 24;
        for (const k of [-1, 1]) { P(FUR, INK, 7, () => ell(k * 62, -62, 29, 32, k * .35)); P('#54597c', 0, 0, () => ell(k * 62, -58, 16, 19, k * .35)); }
        P(FUR, INK, 7, () => { c.moveTo(0, -84); c.bezierCurveTo(66, -86, 96, -42, 98 + puff, -4); c.lineTo(114 + puff, 16); c.lineTo(92 + puff, 26); c.lineTo(92 + puff * .6, 44); c.bezierCurveTo(60, 68 + puff * .3, 30, 72, 0, 72); c.bezierCurveTo(-30, 72, -60, 68 + puff * .3, -92 - puff * .6, 44); c.lineTo(-92 - puff, 26); c.lineTo(-114 - puff, 16); c.lineTo(-98 - puff, -4); c.bezierCurveTo(-96, -42, -66, -86, 0, -84); });
        P(LT, 0, 0, () => { c.moveTo(-8, -30); c.quadraticCurveTo(-60, -52, -90, -12); c.quadraticCurveTo(-60, -34, -8, -8); c.closePath(); c.moveTo(8, -30); c.quadraticCurveTo(60, -52, 90, -12); c.quadraticCurveTo(60, -34, 8, -8); c.closePath(); });
        const lx = look * 9;
        for (const k of [-1, 1]) P(MASK, 0, 0, () => { c.moveTo(k * 8, -14); c.bezierCurveTo(k * 36, -34, k * 78, -24, k * (100 + puff), 12); c.bezierCurveTo(k * 82, 28, k * 40, 34, k * 14, 16); c.closePath(); });
        P(LT, 0, 0, () => ell(lx * .8, 36, 34 + puff * .7, 27)); if (cheek) for (const k of [-1, 1]) P(LT, 0, 0, () => ell(k * (44 + puff), 44, 22 + puff * .5, 20 + puff * .4));
        P(INK, 0, 0, () => ell(lx * 1.3, 18, 15, 10)); P('#8b90b4', 0, 0, () => ell(lx * 1.3 - 4, 15, 4, 2.5));
        const blink = eyes === 'open' && Math.sin(t * 1.3 + ph * 3) > .985;
        for (const k of [-1, 1]) {
          const ex = k * 40 + lx * .6, ey = -1;
          if (eyes === 'shut' || blink) { P(0, LT, 6, () => { c.moveTo(ex - 14, ey); c.quadraticCurveTo(ex, ey + 10, ex + 14, ey); }); continue; }
          if (eyes === 'happy') { P(0, LT, 7, () => { c.moveTo(ex - 14, ey + 5); c.quadraticCurveTo(ex, ey - 14, ex + 14, ey + 5); }); continue; }
          const R = eyes === 'wide' ? 21 : 17; P('#fff', 0, 0, () => ell(ex, ey, R, R)); const pr = eyes === 'wide' ? 7 : 10;
          P(INK, 0, 0, () => ell(ex + look * 6, ey + (o.down || 0) * 5, pr, pr)); P('#fff', 0, 0, () => ell(ex + look * 6 + 3, ey - 4, 3, 3));
          if (eyes === 'shifty') { P(MASK, 0, 0, () => c.rect(ex - 24, ey - 24, 48, 17)); P(0, LT, 5, () => { c.moveTo(ex - 17, ey - 7); c.lineTo(ex + 17, ey - 7); }); }
        }
        const mx = lx, my = 44;
        if (mouth === 'smile') P(0, INK, 5, () => { c.moveTo(mx - 20, my - 4); c.quadraticCurveTo(mx, my + 16, mx + 20, my - 4); });
        else if (mouth === 'o') P('#5b2342', INK, 5, () => ell(mx, my + 6, 11, 13));
        else if (mouth === 'grin') { P('#fff', INK, 5, () => { c.moveTo(mx - 27, my - 6); c.quadraticCurveTo(mx, my + 32, mx + 27, my - 6); c.closePath(); }); P(0, INK, 3, () => { for (const d of [-13, 0, 13]) { c.moveTo(mx + d, my - 5); c.lineTo(mx + d * .85, my + 9); } }); }
        else if (mouth === 'wavy') P(0, INK, 5, () => { c.moveTo(mx - 20, my + 4); c.quadraticCurveTo(mx - 10, my - 6, mx, my + 4); c.quadraticCurveTo(mx + 10, my + 14, mx + 20, my + 2); });
        else if (mouth === 'chew') { const k = Math.sin(t * 16) * 3; P(0, INK, 5, () => { c.moveTo(mx - 14, my + k); c.quadraticCurveTo(mx, my + 6 - k, mx + 14, my + k); }); }
        else P(0, INK, 5, () => { c.moveTo(mx - 13, my + 3); c.lineTo(mx + 13, my + 3); });
        if (o.fryMouth) for (const d of [-14, -4, 6, 15]) at(mx + d, my + 2, 1, d * .03, () => P('#ffc53d', INK, 3, () => rr(-4, 0, 8, 26 - Math.abs(d) * .5, 2)));
        if (who === 'you') { P(col, INK, 7, () => { c.moveTo(-70, -50); c.bezierCurveTo(-66, -128, 66, -128, 70, -50); c.closePath(); }); P('#e59f1c', INK, 6, () => rr(-78, -66, 156, 26, 12)); P('#fff', INK, 6, () => ell(0, -116, 17, 17)); }
        else { P(col, INK, 7, () => { c.moveTo(-66, -54); c.bezierCurveTo(-60, -114, 60, -114, 66, -54); c.closePath(); }); P('#2a8fd1', INK, 6, () => { c.moveTo(-68, -52); c.lineTo(66, -52); c.quadraticCurveTo(128, -50, 132, -34); c.quadraticCurveTo(80, -42, -66, -40); c.closePath(); }); P('#fff', 0, 0, () => ell(4, -80, 11, 11)); }
      });
      if (o.front) { arm(-1, o.L); arm(1, o.R); }
    });
  }

  /* ---- swan: x,y is where the neck meets the body ---- */
  function swan(x, y, s, o = {}) {
    const { t = 0, look = 1, fries = 0, shades = 0 } = o, W = '#fbfbff', bob = Math.sin(t * 2.1) * 5;
    at(x, y, [s * look, s], o.tilt || 0, () => {
      c.lineCap = c.lineJoin = 'round';
      if (o.body !== 0) { P(W, INK, 7, () => { c.moveTo(34, -10); c.bezierCurveTo(50, 70, -10, 96, -80, 84); c.bezierCurveTo(-130, 74, -150, 30, -168, 4); c.bezierCurveTo(-110, 16, -70, -40, 34, -10); }); P(0, '#c9cee6', 6, () => { c.moveTo(-20, 22); c.quadraticCurveTo(-70, 62, -120, 38); c.moveTo(-14, 42); c.quadraticCurveTo(-50, 76, -92, 66); }); }
      const N = () => { c.moveTo(6, 30); c.bezierCurveTo(66, -30, -34, -92, 14, -158 + bob); };
      c.beginPath(); N(); c.strokeStyle = INK; c.lineWidth = 48; c.stroke(); c.strokeStyle = W; c.lineWidth = 34; c.stroke();
      P('#d8344f', INK, 5, () => { c.moveTo(-6, -22); c.lineTo(46, -30); c.lineTo(48, -10); c.lineTo(-2, 0); c.closePath(); }); P('#ffc53d', INK, 5, () => ell(24, 4, 15, 15)); 
      at(20, -168 + bob, 1, 0, () => {
        P('#ff8a2b', INK, 6, () => { c.moveTo(20, -10); c.quadraticCurveTo(76, -4, 82, 10); c.quadraticCurveTo(50, 20, 18, 16); c.closePath(); }); P(0, INK, 4, () => { c.moveTo(26, 5); c.lineTo(72, 9); });
        P(W, INK, 7, () => ell(0, 0, 33, 29)); P(INK, 0, 0, () => { c.moveTo(20, -14); c.lineTo(38, -4); c.lineTo(24, 12); c.closePath(); });
        if (shades) { P(INK, 0, 0, () => { rr(-14, -14, 40, 18, 5); c.rect(-34, -12, 24, 5); }); P('#6d74b4', 0, 0, () => c.rect(-6, -11, 12, 5)); }
        else { P(INK, 0, 0, () => ell(6, -4, 6, 7)); P('#fff', 0, 0, () => ell(8, -7, 2.4, 2.4)); P(0, INK, 5, () => { c.moveTo(-8, -18); c.lineTo(17, -11); }); }
        if (fries) for (const d of [-1.05, -.6, -.2, .3, .7]) at(66, 9, 1, d, () => P('#ffc53d', INK, 3, () => rr(-4, 0, 9, 36, 2)));
      });
    });
  }
  function box(x, y, s, fill = 1, r = 0) { // the fries
    at(x, y, s, r, () => { const n = Math.round(11 * fill); for (let i = 0; i < n; i++) at(-34 + i * 7, -20, 1, (i - 5) * .055, () => P(i % 2 ? '#ffc53d' : '#ffdb7a', INK, 4, () => rr(-6, -52 - (i * 37) % 26, 12, 90, 2))); P('#e2424f', INK, 6, () => { c.moveTo(-46, -26); c.quadraticCurveTo(0, 2, 46, -26); c.lineTo(36, 58); c.lineTo(-36, 58); c.closePath(); }); P('#fff', 0, 0, () => ell(0, 24, 15, 15)); });
  }
  function bubble(x, y, txt, k, tx) {
    if (k <= 0) return; c.font = '700 46px BarlowC, sans-serif'; const w = c.measureText(txt).width + 56;
    at(x, y, pop(k), 0, () => { P('#fff', INK, 7, () => rr(-w / 2, -44, w, 82, 26)); P('#fff', INK, 7, () => { c.moveTo(tx - 16, 34); c.lineTo(tx + 6, 74); c.lineTo(tx + 24, 34); }); P('#fff', 0, 0, () => c.rect(tx - 14, 22, 36, 14)); c.fillStyle = INK; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(txt, 0, -1); });
  }

  /* ---- the tiny car, facing right. cx is its middle, wheels stand at y 690 ---- */
  function carBack(cx, dy, o) { at(cx, 690 + dy, 1, 0, () => { c.globalAlpha = .35; P('#0b0d24', 0, 0, () => ell(0, 4 - dy, 300, 20)); c.globalAlpha = 1; P('#7d2036', INK, 7, () => rr(-238, -214, 420, 120, 34)); for (const x of [-120, 62]) P('#a7334c', INK, 7, () => rr(x - 78, -262, 34, 150, 15)); if (o && o.wheel) P(0, INK, 11, () => ell(146, -206, 12, 38, -.35)); }); }
  function carFront(cx, dy, spin, o = {}) {
    at(cx, 690 + dy, 1, 0, () => {
      if (o.lights !== 0) { const g = c.createLinearGradient(290, 0, 640, 0); g.addColorStop(0, 'rgba(255,236,170,.55)'); g.addColorStop(1, 'rgba(255,236,170,0)'); c.fillStyle = g; c.beginPath(); c.moveTo(288, -126); c.lineTo(660, -190); c.lineTo(660, 10); c.lineTo(288, -92); c.fill(); }
      c.globalAlpha = .45; P('#bfe6ff', INK, 6, () => { c.moveTo(168, -168); c.lineTo(212, -262); c.lineTo(226, -258); c.lineTo(206, -166); c.closePath(); }); c.globalAlpha = 1;
      P('#e8405a', INK, 8, () => { c.moveTo(-292, -84); c.bezierCurveTo(-304, -168, -262, -186, -226, -186); c.lineTo(-206, -170); c.lineTo(170, -170); c.bezierCurveTo(250, -168, 290, -150, 296, -88); c.quadraticCurveTo(300, -40, 270, -36); c.lineTo(-268, -36); c.quadraticCurveTo(-292, -40, -292, -84); });
      P('#ff7185', 0, 0, () => { c.moveTo(-262, -156); c.quadraticCurveTo(-240, -172, -214, -160); c.lineTo(166, -158); c.quadraticCurveTo(230, -154, 262, -130); c.quadraticCurveTo(200, -144, -262, -140); });
      P(0, INK, 5, () => { rr(-60, -146, 186, 96, 18); }); P('#ffe9d6', INK, 5, () => rr(-44, -124, 46, 11, 5)); P('#fff1b8', INK, 6, () => ell(280, -112, 15, 24)); P('#ffb03a', INK, 5, () => rr(-300, -126, 18, 34, 6)); P('#cfd4ec', INK, 6, () => rr(250, -56, 62, 20, 9)); P('#cfd4ec', INK, 6, () => rr(-312, -56, 62, 20, 9));
      c.fillStyle = '#fff'; c.font = '700 30px BarlowC, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('NOT STOLEN', 34, -84);
      for (const x of [-178, 192]) { P(INK, 0, 0, () => ell(x, -40, 58, 56)); P('#cfd4ec', INK, 6, () => ell(x, -36, 27, 27)); at(x, -36, 1, spin, () => { P(0, INK, 5, () => { for (let i = 0; i < 5; i++) { c.moveTo(0, 0); c.lineTo(Math.cos(i * TAU / 5) * 22, Math.sin(i * TAU / 5) * 22); } }); }); }
    });
  }
  function bag(x, y, s, t) { at(x, y - 52 * s, s, Math.sin(t * 9 + x) * .03, () => { P('#c99a62', INK, 7, () => { c.moveTo(-84, -112); for (let i = 0; i < 8; i++) c.lineTo(-84 + i * 24, -112 + (i % 2 ? 11 : -4)); c.lineTo(94, 84); c.lineTo(-92, 84); c.closePath(); }); P('#b1824c', 0, 0, () => { c.moveTo(50, -108); c.lineTo(84, -112); c.lineTo(94, 84); c.lineTo(62, 84); c.closePath(); }); for (const k of [-1, 1]) { P(INK, 0, 0, () => ell(k * 32, -8, 19, 21)); P('#fff', 0, 0, () => ell(k * 32 + 5, -8, 8, 9)); } }); }
  const seat = f => { c.save(); c.beginPath(); c.rect(-300, -400, 1700, 1010); c.clip(); f(); c.restore(); };
  function trunk(cx, dy, k, inside) { // lid swings up at the back, something looks out
    at(cx - 246, 690 + dy - 180, 1, 0, () => { c.save(); c.beginPath(); c.rect(-130, -340, 260, 348); c.clip(); inside && inside(); c.restore(); at(-44, 4, 1, -1.35 * k, () => P('#e8405a', INK, 7, () => rr(-6, -12, 92, 20, 9))); });
  }
  /* ---- camera look over the finished picture ---- */
  let noise;
  function cam(t, label, live = 1) {
    const g = c.createRadialGradient(500, 380, 260, 500, 380, 700); g.addColorStop(0, 'rgba(10,8,40,0)'); g.addColorStop(1, 'rgba(10,8,40,.62)'); c.fillStyle = g; c.fillRect(0, 0, 1000, 760);
    c.fillStyle = 'rgba(8,8,40,.13)'; for (let y = 0; y < 760; y += 6) c.fillRect(0, y, 1000, 2);
    c.fillStyle = '#fff'; c.font = '600 27px BarlowC, sans-serif'; c.textBaseline = 'middle'; c.textAlign = 'right'; c.fillText(label, 968, 38);
    if (live && t % 1.2 < .75) P('#ff4055', 0, 0, () => ell(38, 38, 10, 10)); if (live) { c.textAlign = 'left'; c.fillText('REC', 58, 38); }
  }
  function stamp(txt, x, y, col, k, rot = -.12, size = 120) {
    if (k <= 0) return; k = Math.min(k, 1); const s = k < .5 ? mix(2.6, .92, ez(k * 2)) : mix(.92, 1, (k - .5) * 2);
    at(x, y, s, rot, () => { c.globalAlpha = cl(k * 4); c.font = `700 ${size}px BarlowC, sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle'; const w = c.measureText(txt).width + size * .5, h = size * 1.08; P('rgba(255,255,255,.93)', col, size * .085, () => rr(-w / 2, -h / 2, w, h, size * .14)); c.fillStyle = col; c.fillText(txt, 0, size * .05); c.globalAlpha = 1; });
  }
  return { set: x => c = x, get c() { return c; }, cl, ez, pop, mix, P, ell, rr, at, sky, road, shop, rac, swan, box, bubble, carBack, carFront, trunk, bag, seat, cam, stamp, INK, COL };
})();
