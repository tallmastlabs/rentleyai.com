/* One-tap d20 at rentleyai.com/quest/#roll, the page the QR code in the printable pack opens.
   A real 20-sided die drawn with CSS 3D: it tumbles and lands on the rolled face. Nothing is stored or sent. */
(function (root) {
  'use strict';
  var doc = root.document, box = doc.getElementById('roll'), L = root.MDLogic;
  if (!box || !L) return;
  var die = doc.getElementById('rlDie'), scene = doc.getElementById('rlScene');
  var numEl = doc.getElementById('rlNum'), msgEl = doc.getElementById('rlMsg'), subEl = doc.getElementById('rlSub'), hintEl = doc.getElementById('rlHint');
  var reduce = root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---------- small vector and quaternion helpers ----------
  function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
  function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
  function unit(a) { var l = Math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
  function qmul(a, b) {
    return [a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3],
            a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
            a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1],
            a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0]];
  }
  function qconj(a) { return [a[0], -a[1], -a[2], -a[3]]; }
  function qaxis(ax, ang) { var s = Math.sin(ang / 2); return [Math.cos(ang / 2), ax[0] * s, ax[1] * s, ax[2] * s]; }
  function qnorm(a) { var l = Math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2] + a[3] * a[3]) || 1; return [a[0] / l, a[1] / l, a[2] / l, a[3] / l]; }
  function qmat(q) { // rotation matrix, row-major
    var w = q[0], x = q[1], y = q[2], z = q[3];
    return [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y),
            2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x),
            2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)];
  }
  function qbasis(ex, ey, ez) { // quaternion of the rotation whose columns are ex, ey, ez
    var m00 = ex[0], m01 = ey[0], m02 = ez[0], m10 = ex[1], m11 = ey[1], m12 = ez[1], m20 = ex[2], m21 = ey[2], m22 = ez[2];
    var t = m00 + m11 + m22, s, q;
    if (t > 0) { s = Math.sqrt(t + 1) * 2; q = [s / 4, (m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s]; }
    else if (m00 > m11 && m00 > m22) { s = Math.sqrt(1 + m00 - m11 - m22) * 2; q = [(m21 - m12) / s, s / 4, (m01 + m10) / s, (m02 + m20) / s]; }
    else if (m11 > m22) { s = Math.sqrt(1 + m11 - m00 - m22) * 2; q = [(m02 - m20) / s, (m01 + m10) / s, s / 4, (m12 + m21) / s]; }
    else { s = Math.sqrt(1 + m22 - m00 - m11) * 2; q = [(m10 - m01) / s, (m02 + m20) / s, (m12 + m21) / s, s / 4]; }
    return qnorm(q);
  }

  // ---------- the icosahedron ----------
  var PHI = (1 + Math.sqrt(5)) / 2, V = [], F = [];
  [-1, 1].forEach(function (a) { [-1, 1].forEach(function (b) { V.push([0, a, b * PHI], [a, b * PHI, 0], [a * PHI, 0, b]); }); });
  function near(a, b) { var d = sub(a, b); return Math.abs(d[0] * d[0] + d[1] * d[1] + d[2] * d[2] - 4) < 1e-6; }
  for (var i = 0; i < 12; i++) for (var j = i + 1; j < 12; j++) for (var k = j + 1; k < 12; k++) {
    if (!near(V[i], V[j]) || !near(V[j], V[k]) || !near(V[i], V[k])) continue;
    var c = [(V[i][0] + V[j][0] + V[k][0]) / 3, (V[i][1] + V[j][1] + V[k][1]) / 3, (V[i][2] + V[j][2] + V[k][2]) / 3];
    var ez = unit(c), ey = unit(sub(c, V[i])), ex = cross(ey, ez); // screen axes: x right, y down, z toward the viewer
    F.push({ c: c, n: ez, ex: ex, ey: ey, q: qbasis(ex, ey, ez), num: 0, el: null });
  }
  // opposite faces add up to 21, as on a real d20
  var next = 1;
  F.forEach(function (f) {
    if (f.num) return;
    f.num = next;
    F.forEach(function (g) { if (!g.num && Math.abs(g.n[0] + f.n[0]) + Math.abs(g.n[1] + f.n[1]) + Math.abs(g.n[2] + f.n[2]) < 1e-6) g.num = 21 - next; });
    next++;
  });
  var byNum = {};
  F.forEach(function (f) {
    byNum[f.num] = f;
    var s = doc.createElement('span'), b = doc.createElement('b');
    s.className = 'rl-face'; b.textContent = f.num + (f.num === 6 || f.num === 9 ? '.' : '');
    s.appendChild(b); die.appendChild(s); f.el = s;
  });

  var LIGHT = unit([-0.35, -0.6, 0.72]), edge = 120;
  function size() {
    var r = scene.getBoundingClientRect(), s = Math.min(r.width, r.height);
    if (!s) return false;
    edge = Math.round(s * 0.5); die.style.setProperty('--a', edge + 'px');
    var u = edge / 2;
    F.forEach(function (f) {
      f.el.style.transform = 'matrix3d(' + [f.ex[0], f.ex[1], f.ex[2], 0, f.ey[0], f.ey[1], f.ey[2], 0, f.n[0], f.n[1], f.n[2], 0,
        f.c[0] * u, f.c[1] * u, f.c[2] * u, 1].map(function (v) { return +v.toFixed(5); }).join(',') + ')';
    });
    return true;
  }
  function paint(q, lift, grow) {
    var m = qmat(q);
    die.style.transform = 'translateY(' + lift.toFixed(1) + 'px) scale(' + grow.toFixed(3) + ') matrix3d(' +
      [m[0], m[3], m[6], 0, m[1], m[4], m[7], 0, m[2], m[5], m[8], 0, 0, 0, 0, 1].map(function (v) { return +v.toFixed(5); }).join(',') + ')';
    F.forEach(function (f) {
      var n = f.n, d = (m[0] * n[0] + m[1] * n[1] + m[2] * n[2]) * LIGHT[0] + (m[3] * n[0] + m[4] * n[1] + m[5] * n[2]) * LIGHT[1] + (m[6] * n[0] + m[7] * n[1] + m[8] * n[2]) * LIGHT[2];
      f.el.style.setProperty('--sh', (0.66 * (1 - Math.max(0, d))).toFixed(3));
    });
  }

  // ---------- rolling ----------
  var q = qnorm([0.94, 0.26, 0.2, 0.06]), anim = null, idle = true, raf = 0, last = 0, counted = {};
  var IDLE = unit([0.35, 1, 0.15]);
  function count(name) {
    if (counted[name]) return; counted[name] = 1;
    try { if (root.goatcounter && root.goatcounter.count) root.goatcounter.count({ path: 'quest-' + name, title: 'Mop & Dagger: ' + name, event: true }); else counted[name] = 0; } catch (e) { /* analytics is optional */ }
  }
  function rand() { var a = new Uint8Array(1); (root.crypto || root.msCrypto).getRandomValues(a); return a[0]; }
  function active() { return root.location.hash === '#roll'; }

  function frame(t) {
    raf = 0;
    if (!active()) return;
    var lift = 0, grow = 1, dt = Math.min(64, t - (last || t)); last = t;
    if (anim) {
      var p = Math.min(1, (t - anim.t0) / anim.dur), e = 1 - Math.pow(1 - p, 4), hop = Math.sin(Math.PI * Math.min(1, p * 1.35));
      q = qmul(qmul(anim.to, qaxis(anim.axis, anim.angle * (1 - e))), qaxis(anim.axis2, Math.sin(Math.PI * p) * (1 - p) * 1.2));
      lift = -hop * edge * 0.22; grow = 1 + hop * 0.1;
      if (p >= 1) { q = anim.to; var n = anim.n; anim = null; paint(q, 0, 1); return land(n); }
    } else if (idle) {
      q = qnorm(qmul(qaxis(IDLE, dt * 0.00055), q));
    }
    paint(q, lift, grow);
    if (anim || idle) raf = root.requestAnimationFrame(frame);
  }
  function kick() { if (!raf) { last = 0; raf = root.requestAnimationFrame(frame); } }

  function land(n) {
    box.classList.remove('is-rolling');
    var side = root.MDDie ? root.MDDie.side(n) : null; // null: show the number only, for the printed tables
    var kind = side ? side.k : n === 20 ? 'crit' : n === 1 ? 'rest' : 'quest';
    box.classList.toggle('is-crit', kind === 'crit'); box.classList.toggle('is-rest', kind === 'rest');
    box.classList.toggle('has-quest', !!side);
    numEl.textContent = n;
    if (side) { msgEl.textContent = side.n; subEl.textContent = side.t; }
    else {
      msgEl.textContent = n === 20 ? 'Critical hit. Pick any quest for double XP.' : n === 1 ? 'Rest, then roll again.' : 'Find ' + n + ' on your quest table.';
      subEl.textContent = n === 20 ? 'On a room table, use the 19\u201320 row.' : n === 1 ? 'On a room table, use the 1\u20132 row.' : '';
    }
    hintEl.textContent = 'Tap anywhere to roll again';
    box.classList.remove('is-landed'); void box.offsetWidth; box.classList.add('is-landed');
    try { if (root.navigator.vibrate) root.navigator.vibrate(kind === 'crit' ? [18, 40, 18, 40, 30] : 18); } catch (e) { /* haptics are optional */ }
  }
  function roll() {
    if (anim || !active() || !size()) return;
    var n = L.d20(rand), to = qconj(byNum[n].q);
    idle = false; count('qr-roll');
    if (reduce) { q = to; paint(q, 0, 1); return land(n); }
    var d = qmul(qconj(to), q); if (d[0] < 0) d = [-d[0], -d[1], -d[2], -d[3]];
    var w = Math.min(1, d[0]), s = Math.sqrt(1 - w * w);
    var axis = s < 1e-4 ? unit([Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5]) : [d[1] / s, d[2] / s, d[3] / s];
    var side = cross(axis, Math.abs(axis[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0]);
    anim = { t0: root.performance.now(), dur: 1350, to: to, n: n, axis: axis, axis2: unit(side), angle: 2 * Math.acos(w) + 2 * Math.PI * (2 + (rand() & 1)) };
    box.classList.add('is-rolling'); box.classList.remove('is-landed');
    hintEl.textContent = 'Rolling';
    kick();
  }

  function wake() {
    if (!active()) return;
    count('qr-open');
    if (!size()) return;
    paint(q, 0, 1);
    if (idle && !reduce) kick();
  }
  box.addEventListener('click', function (ev) {
    if ((root.MDDie && root.MDDie.isOpen()) || (ev.target.closest && ev.target.closest('a,.rl-setup,.rl-setbtn'))) return;
    roll();
  });
  if (root.MDDie) box.classList.toggle('has-quest', !!root.MDDie.side(1));
  if (root.MDDie) root.MDDie.onClose = function () { // the sides may have changed, so clear the old result
    if (anim) return;
    box.classList.remove('is-landed', 'is-crit', 'is-rest');
    box.classList.toggle('has-quest', !!root.MDDie.side(1)); // keeps the layout steady between rolls
    numEl.textContent = ''; msgEl.textContent = 'Your die is ready.'; subEl.textContent = ''; hintEl.textContent = 'Tap anywhere to roll';
  };
  root.addEventListener('hashchange', wake);
  // The screen only gets a size once the browser applies :target, which can be after this script runs.
  if (root.ResizeObserver) new root.ResizeObserver(function () { if (active() && size()) { paint(q, 0, 1); if (idle && !reduce) kick(); } }).observe(scene);
  else root.addEventListener('resize', wake);
  root.addEventListener('load', function () { wake(); root.setTimeout(function () { if (active()) count('qr-open'); }, 600); });
  wake();
})(typeof window !== 'undefined' ? window : this);
