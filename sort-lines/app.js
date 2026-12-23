// Sort lines. MIT licence. Runs entirely in the browser.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let sent = false;
const NUMBER = /-?(?:\d[\d,]*\.?\d*|(?<![\w.])\.\d+)/;
function sortLines(text, o) {
  let lines = text.split(/\r\n|\r|\n/);
  if (lines.length && lines[lines.length - 1] === '') lines.pop();
  if (o.trim) lines = lines.map((l) => l.trim());
  if (o.blanks) lines = lines.filter((l) => l.trim() !== '');
  const key = (l) => {
    let k = l;
    if (o.ignoreThe) k = k.replace(/^(the|a|an)\s+/i, '');
    return k;
  };
  const coll = new Intl.Collator(o.locale || undefined, { numeric: o.mode === 'natural', sensitivity: o.icase ? 'base' : 'variant' });
  const by = {
    az: (a, b) => coll.compare(key(a), key(b)),
    natural: (a, b) => coll.compare(key(a), key(b)),
    length: (a, b) => a.length - b.length || coll.compare(a, b),
    number: (a, b) => { const na = parseFloat((a.match(NUMBER) || [''])[0].replace(/,/g, '')); const nb = parseFloat((b.match(NUMBER) || [''])[0].replace(/,/g, '')); return (isNaN(na) ? Infinity : na) - (isNaN(nb) ? Infinity : nb) || coll.compare(a, b); },
  };
  if (o.mode === 'shuffle') { for (let i = lines.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [lines[i], lines[j]] = [lines[j], lines[i]]; } }
  else if (o.mode === 'reverse') lines.reverse();
  else lines.sort(by[o.mode] || by.az);
  if (o.desc && o.mode !== 'shuffle' && o.mode !== 'reverse') lines.reverse();
  let removed = 0;
  if (o.dedupe) { const seen = new Set(); const out = []; for (const l of lines) { const k = o.icase ? l.toLowerCase() : l; if (seen.has(k)) { removed++; continue; } seen.add(k); out.push(l); } lines = out; }
  return { lines, removed };
}
function run() {
  const t0 = performance.now(); const text = $('#in').value;
  if (!text) { $('#out').value = ''; $('#status').textContent = ''; return; }
  const o = { mode: $('#mode').value, desc: $('#desc').checked, icase: $('#icase').checked, trim: $('#trim').checked, blanks: $('#blanks').checked, dedupe: $('#dedupe').checked, ignoreThe: $('#ignorethe').checked };
  const r = sortLines(text, o);
  $('#out').value = r.lines.join('\n');
  $('#status').textContent = `${r.lines.length.toLocaleString()} lines${r.removed ? `, ${r.removed.toLocaleString()} duplicate${r.removed === 1 ? "" : "s"} removed` : ''}. Took ${Math.round(performance.now() - t0)} ms.`;
  if (!sent) { sent = true; ev('sort-sort'); }
}
for (const id of ['#mode', '#desc', '#icase', '#trim', '#blanks', '#dedupe', '#ignorethe']) $(id).onchange = run;
let timer; $('#in').oninput = () => { clearTimeout(timer); timer = setTimeout(run, 200); };
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText($('#out').value); $('#status').textContent = 'Copied.'; } catch { $('#out').select(); } ev('sort-copy'); };
$('#ex').onclick = () => { $('#in').value = 'file10.txt\nfile2.txt\nThe Beatles\nabba\nÉmile\nZed\nfile1.txt\nabba\n\n  Banana\nApple'; run(); ev('sort-example'); };
window.__sort = { sortLines };
