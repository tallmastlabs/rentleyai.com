// Excel (.xlsx) to JSON in the browser. Uses /csv-merge-dedupe/xlsx.js (readXlsx with raw + typed). MIT licence.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let book = null, base = 'data', sent = false;
const ne = (c) => c !== '' && c != null;
/** a, a, a_2 becomes a, a_3, a_2: a repeated heading never takes a name another column already has. */
function uniqueNames(names) {
  const taken = new Set(names); const seen = new Set();
  return names.map((name) => {
    if (!seen.has(name)) { seen.add(name); return name; }
    let n = 2; while (taken.has(`${name}_${n}`)) n++;
    const s = `${name}_${n}`; taken.add(s); seen.add(s); return s;
  });
}
function nest(obj) {
  const out = {};
  for (const [k, v] of Object.entries(obj)) {
    const parts = k.split('.');
    // With both "address" and "address.city", the dotted one keeps its full name, whichever comes first.
    if (parts.length < 2 || parts.includes('') || parts.some((_, i) => i && Object.prototype.hasOwnProperty.call(obj, parts.slice(0, i).join('.')))) { out[k] = v; continue; }
    let o = out; let ok = true;
    for (let i = 0; i < parts.length - 1; i++) {
      if (o[parts[i]] === undefined) o[parts[i]] = {};
      else if (typeof o[parts[i]] !== 'object' || o[parts[i]] === null) { ok = false; break; }
      o = o[parts[i]];
    }
    if (ok) o[parts[parts.length - 1]] = v; else out[k] = v;
  }
  return out;
}
// One sheet grid -> JSON value. o: {header, shape, empty: 'null'|'omit'|'blank', nest, skipEmpty}
function sheetToJson(grid, o) {
  let rows = grid.map((r) => r.map((c) => (typeof c === 'string' ? c : c)));
  if (o.skipEmpty) rows = rows.filter((r) => r.some(ne));
  if (!rows.length) return { data: [], rows: 0, cols: 0 };
  const width = Math.max(...rows.map((r) => { let w = 0; r.forEach((c, i) => { if (ne(c)) w = i + 1; }); return w; }));
  rows = rows.map((r) => r.slice(0, width));
  const cell = (v) => (ne(v) ? v : o.empty === 'blank' ? '' : null);
  if (!o.header || o.shape === 'arrays') {
    const data = rows.map((r) => Array.from({ length: width }, (_, i) => cell(r[i])));
    return { data, rows: o.header ? rows.length - 1 : rows.length, cols: width };
  }
  // Skip title rows: single filled cell above a wider table.
  let k = 0; if (width > 2) while (k < rows.length - 1 && rows[k].filter(ne).length === 1) k++;
  const head = uniqueNames(Array.from({ length: width }, (_, i) => String(rows[k][i] ?? '').trim() || `column${i + 1}`));
  const body = rows.slice(k + 1);
  const data = body.map((r) => {
    let obj = {};
    head.forEach((h, i) => { const v = r[i]; if (!ne(v) && o.empty === 'omit') return; obj[h] = cell(v); });
    return o.nest ? nest(obj) : obj;
  });
  return { data, rows: body.length, cols: width, head };
}
function convert(bk, o) {
  const pick = o.sheet === 'all' ? bk : [bk[Number(o.sheet) || 0]].filter(Boolean);
  const parts = pick.map((s) => ({ sheet: s.sheet, ...sheetToJson(s.grid, o) }));
  let out;
  if (o.shape === 'lines') out = parts.flatMap((p) => p.data.map((x) => JSON.stringify(o.sheet === 'all' && !Array.isArray(x) ? { _sheet: p.sheet, ...x } : x))).join('\n');
  else {
    const val = o.sheet === 'all' ? Object.fromEntries(parts.map((p) => [p.sheet, p.data])) : (parts[0]?.data ?? []);
    out = JSON.stringify(val, null, o.pretty ? 2 : 0);
  }
  return { out, parts };
}
const opts = () => ({ sheet: $('#sheet').value, header: $('#header').checked, shape: $('#shape').value, empty: $('#empty').value, nest: $('#nest').checked, pretty: $('#pretty').checked, skipEmpty: $('#skipempty').checked });
function run() {
  if (!book) return;
  const t0 = performance.now();
  const r = convert(book, opts());
  const big = r.out.length > 2e6;
  $('#out').value = big ? r.out.slice(0, 2e6) + '\n… (preview cut at 2 MB; Download has everything)' : r.out;
  window.__last = r.out;
  const n = r.parts.reduce((a, p) => a + p.rows, 0);
  $('#status').textContent = `${r.parts.length} sheet${r.parts.length === 1 ? '' : 's'}, ${n.toLocaleString()} rows. Took ${Math.round(performance.now() - t0)} ms.`;
  $('#copy').disabled = $('#dl').disabled = false;
  if (!sent && n) { sent = true; ev('xl2json-convert'); }
}
async function open(file) {
  $('#status').textContent = 'Reading…';
  try {
    book = await window.readXlsx(await file.arrayBuffer(), { raw: true, typed: true });
  } catch (e) { book = null; $('#status').textContent = `Could not read this file: ${e.message}`; return; }
  base = file.name.replace(/\.[^.]+$/, '') || 'data';
  if (!book.length) { $('#status').textContent = 'No visible sheets found.'; return; }
  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  $('#sheet').innerHTML = book.map((s, i) => `<option value="${i}">${esc(s.sheet)} (${s.grid.length} rows)</option>`).join('') + (book.length > 1 ? '<option value="all">All sheets</option>' : '');
  run();
}
for (const id of ['#sheet', '#header', '#shape', '#empty', '#nest', '#pretty', '#skipempty']) $(id).onchange = () => { run(); };
$('#file').onchange = (e) => { const f = e.target.files[0]; if (f) { open(f); ev('xl2json-file'); } };
const drop = $('#drop');
drop.ondragover = (e) => { e.preventDefault(); drop.classList.add('over'); };
drop.ondragleave = () => drop.classList.remove('over');
drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove('over'); const f = e.dataTransfer.files[0]; if (f) { open(f); ev('xl2json-file'); } };
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText(window.__last || ''); $('#status').textContent = 'Copied.'; } catch { $('#out').select(); } ev('xl2json-copy'); };
$('#dl').onclick = () => {
  const lines = $('#shape').value === 'lines';
  const u = URL.createObjectURL(new Blob([window.__last || ''], { type: lines ? 'application/x-ndjson' : 'application/json' }));
  const a = document.createElement('a'); a.href = u; a.download = `${base}.${lines ? 'jsonl' : 'json'}`; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); ev('xl2json-download');
};
$('#ex').onclick = async () => {
  const r = await fetch('/samples/excel-safe/excel-to-json-example.xlsx').catch(() => null);
  if (!r || !r.ok) { $('#status').textContent = 'Example file not found.'; return; }
  await open(new File([await r.blob()], 'example.xlsx')); ev('xl2json-example');
};
window.__xl2json = { convert, sheetToJson };
