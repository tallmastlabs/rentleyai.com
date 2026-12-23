// Diff checker. MIT licence. Runs entirely in the browser.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let sent = false;
/** Myers O(ND) diff on two arrays of keys. Returns ops [{t:'=', a, b} | {t:'-', a} | {t:'+', b}], or null when they differ in more than maxD places. */
function diff(A, B, maxD = 4000) {
  let pre = 0; while (pre < A.length && pre < B.length && A[pre] === B[pre]) pre++;
  let suf = 0; while (suf < A.length - pre && suf < B.length - pre && A[A.length - 1 - suf] === B[B.length - 1 - suf]) suf++;
  const a0 = pre, N = A.length - pre - suf, M = B.length - pre - suf;
  const MAX = Math.min(N + M, maxD); const off = MAX + 1;
  const V = new Int32Array(2 * MAX + 3); const trace = [];
  let found = -1;
  for (let d = 0; d <= MAX; d++) {
    trace.push(V.slice(Math.max(0, off - d - 1), off + d + 2));
    for (let k = -d; k <= d; k += 2) {
      let x = (k === -d || (k !== d && V[off + k - 1] < V[off + k + 1])) ? V[off + k + 1] : V[off + k - 1] + 1;
      let y = x - k;
      while (x < N && y < M && A[a0 + x] === B[a0 + y]) { x++; y++; }
      V[off + k] = x;
      if (x >= N && y >= M) { found = d; break; }
    }
    if (found >= 0) break;
  }
  if (found < 0) return null;
  const mid = []; let x = N, y = M;
  for (let d = found; d > 0; d--) {
    const v = trace[d]; const base = Math.max(0, off - d - 1); const g = (kk) => v[off + kk - base];
    const k = x - y;
    const pk = (k === -d || (k !== d && g(k - 1) < g(k + 1))) ? k + 1 : k - 1;
    const px = g(pk), py = px - pk;
    while (x > px && y > py) { x--; y--; mid.push({ t: '=', a: a0 + x, b: a0 + y }); }
    if (x === px) { y--; mid.push({ t: '+', b: a0 + y }); } else { x--; mid.push({ t: '-', a: a0 + x }); }
  }
  while (x > 0 && y > 0) { x--; y--; mid.push({ t: '=', a: a0 + x, b: a0 + y }); }
  const ops = [];
  for (let i = 0; i < pre; i++) ops.push({ t: '=', a: i, b: i });
  for (let i = mid.length - 1; i >= 0; i--) ops.push(mid[i]);
  for (let i = 0; i < suf; i++) ops.push({ t: '=', a: A.length - suf + i, b: B.length - suf + i });
  return ops;
}
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
/** Word-level highlight between two changed lines. */
function inline(a, b) {
  const ta = a.match(/\s+|[\p{L}\p{N}_]+|[^\s\p{L}\p{N}_]/gu) || []; const tb = b.match(/\s+|[\p{L}\p{N}_]+|[^\s\p{L}\p{N}_]/gu) || [];
  const ops = ta.length * tb.length < 4e6 ? diff(ta, tb, 2000) : null;
  if (!ops) return [`<del>${esc(a)}</del>`, `<ins>${esc(b)}</ins>`];
  let L = '', R = '';
  for (const o of ops) { if (o.t === '=') { L += esc(ta[o.a]); R += esc(tb[o.b]); } else if (o.t === '-') L += `<del>${esc(ta[o.a])}</del>`; else R += `<ins>${esc(tb[o.b])}</ins>`; }
  return [L, R];
}
function compare(left, right, o) {
  const la = left.split(/\r?\n/), lb = right.split(/\r?\n/);
  const key = (s) => { let t = s; if (o.trim) t = t.replace(/\s+/g, ' ').trim(); if (o.icase) t = t.toLowerCase(); return t.normalize('NFC'); /* é as one character or as e plus an accent */ };
  const ka = la.map(key), kb = lb.map(key);
  let ops = diff(ka, kb);
  if (!ops) ops = [...la.map((_, a) => ({ t: '-', a })), ...lb.map((_, b) => ({ t: '+', b }))];
  // Pair runs of deletions followed by insertions as changed lines.
  const rows = []; let i = 0; let add = 0, del = 0, chg = 0;
  while (i < ops.length) {
    if (ops[i].t === '=') { rows.push({ t: '=', a: ops[i].a, b: ops[i].b }); i++; continue; }
    const ds = [], is = [];
    while (i < ops.length && ops[i].t !== '=') { (ops[i].t === '-' ? ds : is).push(ops[i]); i++; }
    const n = Math.max(ds.length, is.length);
    for (let k = 0; k < n; k++) {
      if (ds[k] && is[k]) { rows.push({ t: '~', a: ds[k].a, b: is[k].b }); chg++; }
      else if (ds[k]) { rows.push({ t: '-', a: ds[k].a }); del++; }
      else { rows.push({ t: '+', b: is[k].b }); add++; }
    }
  }
  return { rows, la, lb, add, del, chg };
}
function render(r, o) {
  const ctx = o.context; const show = new Array(r.rows.length).fill(!o.onlyChanges);
  if (o.onlyChanges) r.rows.forEach((x, i) => { if (x.t !== '=') for (let j = Math.max(0, i - ctx); j <= Math.min(r.rows.length - 1, i + ctx); j++) show[j] = true; });
  let html = ''; let gap = false;
  r.rows.forEach((x, i) => {
    if (!show[i]) { if (!gap) { html += '<tr class="gap"><td colspan="4">⋯</td></tr>'; gap = true; } return; }
    gap = false;
    const na = x.a !== undefined ? x.a + 1 : '', nb = x.b !== undefined ? x.b + 1 : '';
    let L = x.a !== undefined ? esc(r.la[x.a]) : '', R = x.b !== undefined ? esc(r.lb[x.b]) : '';
    if (x.t === '~') [L, R] = inline(r.la[x.a], r.lb[x.b]);
    const cls = { '=': '', '-': 'del', '+': 'ins', '~': 'chg' }[x.t];
    html += `<tr class="${cls}"><td class="n">${na}</td><td class="l">${L || '&nbsp;'}</td><td class="n">${nb}</td><td class="r">${R || '&nbsp;'}</td></tr>`;
  });
  return html;
}
function unified(r) {
  return r.rows.map((x) => x.t === '=' ? '  ' + r.la[x.a] : x.t === '-' ? '- ' + r.la[x.a] : x.t === '+' ? '+ ' + r.lb[x.b] : '- ' + r.la[x.a] + '\n+ ' + r.lb[x.b]).join('\n');
}
let lastR;
function run() {
  const t0 = performance.now();
  const A = $('#a').value, B = $('#b').value;
  if (!A && !B) { $('#res').innerHTML = ''; $('#status').textContent = ''; return; }
  const o = { trim: $('#ws').checked, icase: $('#icase').checked, onlyChanges: $('#only').checked, context: 3 };
  const r = compare(A, B, o); lastR = r;
  $('#res').innerHTML = render(r, o);
  const same = !r.add && !r.del && !r.chg;
  $('#status').textContent = same ? `No differences${o.trim || o.icase ? ' (with the options ticked)' : ''}. Took ${Math.round(performance.now() - t0)} ms.` : `${r.chg} changed, ${r.del} removed, ${r.add} added line${r.add === 1 ? '' : 's'}. Took ${Math.round(performance.now() - t0)} ms.`;
  if (!sent) { sent = true; ev('diff-compare'); }
}
$('#go').onclick = run;
for (const id of ['#ws', '#icase', '#only']) $(id).onchange = () => lastR && run();
$('#swap').onclick = () => { const t = $('#a').value; $('#a').value = $('#b').value; $('#b').value = t; run(); };
$('#copy').onclick = async () => { if (!lastR) return; try { await navigator.clipboard.writeText(unified(lastR)); $('#status').textContent = 'Copied the differences as text.'; } catch { /* ignore */ } ev('diff-copy'); };
for (const s of ['a', 'b']) $('#f' + s).onchange = async (e) => { const f = e.target.files[0]; if (f) { $('#' + s).value = await f.text(); ev('diff-file'); } };
$('#ex').onclick = () => {
  $('#a').value = 'Rentley pricing\nStarter: $9 a month\nIncludes 500 pages\nEmail support\nCancel any time';
  $('#b').value = 'Rentley pricing\nStarter: $12 a month\nIncludes 500 pages\nIncludes the API\nEmail support\nCancel any time.';
  run(); ev('diff-example');
};
window.__diff = { diff, compare, unified };
