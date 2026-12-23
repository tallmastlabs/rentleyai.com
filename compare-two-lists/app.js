// Compare two lists. MIT licence. Runs entirely in the browser.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let sent = false;
// é can be stored as one character or as e plus an accent (files from a Mac): both count as the same letter.
const nfc = (s) => s.normalize('NFC');

function items(text, o) {
  const map = new Map(); let lines = 0;
  for (const raw of text.split(/\r\n|\r|\n/)) {
    const shown = o.trim ? raw.trim() : raw;
    if (shown.trim() === '') continue;
    lines++;
    const key = nfc(o.icase ? shown.toLowerCase() : shown);
    if (!map.has(key)) map.set(key, shown);
  }
  return { map, lines };
}
function compare(a, b, o) {
  const A = items(a, o), B = items(b, o);
  const onlyA = [], onlyB = [], both = [];
  for (const [k, v] of A.map) (B.map.has(k) ? both : onlyA).push(v);
  for (const [k, v] of B.map) if (!A.map.has(k)) onlyB.push(v);
  if (o.sort) for (const l of [onlyA, onlyB, both]) l.sort((x, y) => x.localeCompare(y, undefined, { numeric: true, sensitivity: 'base' }));
  return { onlyA, onlyB, both, a: A, b: B };
}
function run() {
  const t0 = performance.now();
  const o = { trim: $('#trim').checked, icase: $('#icase').checked, sort: $('#sort').checked };
  const r = compare($('#a').value, $('#b').value, o);
  $('#onlyA').value = r.onlyA.join('\n'); $('#onlyB').value = r.onlyB.join('\n'); $('#both').value = r.both.join('\n');
  const c = (x) => (x.lines ? `${x.lines.toLocaleString()} lines, ${x.map.size.toLocaleString()} unique` : '');
  $('#ca').textContent = c(r.a); $('#cb').textContent = c(r.b);
  $('#cA').textContent = r.onlyA.length.toLocaleString(); $('#cB').textContent = r.onlyB.length.toLocaleString(); $('#cAB').textContent = r.both.length.toLocaleString();
  $('#status').textContent = r.a.lines || r.b.lines ? `Compared in ${Math.round(performance.now() - t0)} ms.` : '';
  if (!sent && r.a.lines && r.b.lines) { sent = true; ev('cmplists-compare'); }
}
for (const id of ['#trim', '#icase', '#sort']) $(id).onchange = run;
let timer; for (const id of ['#a', '#b']) $(id).oninput = () => { clearTimeout(timer); timer = setTimeout(run, 150); };
for (const btn of document.querySelectorAll('[data-copy]')) btn.onclick = async () => { const t = $('#' + btn.dataset.copy).value; try { await navigator.clipboard.writeText(t); btn.textContent = 'Copied'; setTimeout(() => { btn.textContent = 'Copy'; }, 1200); } catch { $('#' + btn.dataset.copy).select(); } ev('cmplists-copy'); };
$('#swap').onclick = () => { const t = $('#a').value; $('#a').value = $('#b').value; $('#b').value = t; run(); };
$('#ex').onclick = () => { $('#a').value = 'ada@northwind.example\nben@contoso.example\ncleo@fabrikam.example\ndev@tailspin.example\nela@woodgrove.example\n'; $('#b').value = 'Ada@Northwind.example\nben@contoso.example \ndev@tailspin.example\nivy@fourthcoffee.example\njon@relecloud.example\n'; run(); ev('cmplists-example'); };
if (typeof window !== 'undefined') window.__cmp = { compare };
