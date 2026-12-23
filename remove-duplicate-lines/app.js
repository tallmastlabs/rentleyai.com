// Remove duplicate lines. MIT licence. Runs entirely in the browser.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let onlyDupes = false; let sent = false;
// é can be stored as one character or as e plus an accent (files from a Mac): both count as the same letter.
const nfc = (s) => s.normalize('NFC');

function dedupe(text, o) {
  const lines = text.split(/\r\n|\r|\n/);
  if (lines.length && lines[lines.length - 1] === '') lines.pop();
  const seen = new Map(); const order = [];
  for (const raw of lines) {
    const shown = o.trim ? raw.trim() : raw;
    if (o.empty && shown.trim() === '') continue;
    const key = nfc(o.icase ? shown.toLowerCase() : shown);
    const hit = seen.get(key);
    if (hit) hit.n++; else { const e = { line: shown, n: 1 }; seen.set(key, e); order.push(e); }
  }
  let out = o.dupes ? order.filter((e) => e.n > 1) : order.slice();
  if (o.sort) out.sort((a, b) => a.line.localeCompare(b.line, undefined, { numeric: true, sensitivity: 'base' }));
  return { total: lines.length, unique: order.length, removed: lines.length - order.length, out: out.map((e) => (o.count ? `${e.n}\t${e.line}` : e.line)) };
}

function run() {
  const t0 = performance.now();
  const o = { trim: $('#trim').checked, icase: $('#icase').checked, empty: $('#empty').checked, sort: $('#sort').checked, count: $('#count').checked, dupes: onlyDupes };
  const text = $('#in').value;
  if (!text) { $('#out').value = ''; $('#incount').textContent = ''; $('#outcount').textContent = ''; $('#status').textContent = ''; return; }
  const r = dedupe(text, o);
  $('#out').value = r.out.join('\n');
  $('#incount').textContent = `${r.total.toLocaleString()} lines`;
  $('#outcount').textContent = `${r.out.length.toLocaleString()} lines`;
  $('#status').textContent = `${r.removed.toLocaleString()} line${r.removed === 1 ? '' : 's'} removed (duplicates${o.empty ? ' and empty lines' : ''})${onlyDupes ? '; showing only lines that appeared more than once' : ''}. Took ${Math.round(performance.now() - t0)} ms.`;
  if (!sent && r.total > 1) { sent = true; ev('lines-dedupe'); }
}
for (const id of ['#trim', '#icase', '#empty', '#sort', '#count']) $(id).onchange = run;
let timer; $('#in').oninput = () => { clearTimeout(timer); timer = setTimeout(run, 150); };
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText($('#out').value); $('#status').textContent = 'Copied.'; } catch { $('#out').select(); } ev('lines-copy'); };
$('#dl').onclick = () => { const u = URL.createObjectURL(new Blob([$('#out').value + '\n'], { type: 'text/plain' })); const a = document.createElement('a'); a.href = u; a.download = 'without-duplicates.txt'; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); ev('lines-download'); };
$('#dupes').onclick = () => { onlyDupes = !onlyDupes; $('#dupes').textContent = onlyDupes ? 'Show the full list' : 'Show only the duplicates'; run(); ev('lines-only-dupes'); };
$('#ex').onclick = () => { $('#in').value = 'ada@northwind.example\nben@contoso.example\nAda@Northwind.example\ncleo@fabrikam.example\n\nben@contoso.example \ndev@tailspin.example\nben@contoso.example\n'; $('#icase').checked = true; run(); ev('lines-example'); };
if (typeof window !== 'undefined') window.__lines = { dedupe };
