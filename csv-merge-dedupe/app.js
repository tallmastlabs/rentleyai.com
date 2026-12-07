// Rentley CSV merge and dedupe. Runs entirely in the browser: files are read with
// the File API and never sent anywhere. MIT licensed (see LICENSE in this folder).
'use strict';

const $ = (s) => document.querySelector(s);
const ev = (path) => { try { window.goatcounter && window.goatcounter.count({ path, title: path, event: true }); } catch (e) {} };
const BIG_ROWS = 500000;

// ---------- parsing ----------
function sniffDelimiter(text) {
  const lines = text.split(/\r?\n/, 5).filter((l) => l.length);
  let best = ',', bestScore = 0;
  for (const d of [',', ';', '\t', '|']) {
    const counts = lines.map((l) => l.split(d).length - 1);
    const min = Math.min(...counts);
    const score = min > 0 ? min * 10 + (counts.every((c) => c === counts[0]) ? 5 : 0) : 0;
    if (score > bestScore) { best = d; bestScore = score; }
  }
  return best;
}

/** RFC 4180 CSV: quotes, doubled quotes, CRLF, newlines inside quotes. Returns {head, rows}. */
function parseCsv(text, delimiter) {
  text = text.replace(/^﻿/, '');
  const d = delimiter || sniffDelimiter(text);
  const rows = []; let row = []; let cell = ''; let q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) {
      if (c === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; }
      else cell += c;
    } else if (c === '"' && cell === '') q = true;
    else if (c === d) { row.push(cell); cell = ''; }
    else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++;
      row.push(cell); cell = '';
      if (row.length > 1 || row[0] !== '') rows.push(row);
      row = [];
    } else cell += c;
  }
  if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
  if (!rows.length) return { head: [], rows: [], delimiter: d };
  const seen = new Map();
  const head = rows[0].map((h, i) => {
    let name = h.trim() || `column${i + 1}`;
    const n = seen.get(name) || 0; seen.set(name, n + 1);
    return n ? `${name}_${n + 1}` : name;
  });
  return { head, rows: rows.slice(1).map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? '']))), delimiter: d };
}

function flatten(obj, prefix = '', out = {}, depth = 0) {
  for (const [k, v] of Object.entries(obj ?? {})) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v) && depth < 5 && Object.keys(v).length) flatten(v, key, out, depth + 1);
    else if (Array.isArray(v)) out[key] = v.every((x) => x == null || typeof x !== 'object') ? v.join(', ') : JSON.stringify(v);
    else out[key] = v == null ? '' : v;
  }
  return out;
}

function parseFile(name, text) {
  const t = text.replace(/^﻿/, '').trimStart();
  if (/\.jsonl?$/i.test(name) || t.startsWith('[') || t.startsWith('{')) {
    let items;
    if (t.startsWith('[')) items = JSON.parse(t);
    else {
      try { const j = JSON.parse(t); items = Array.isArray(j?.items) ? j.items : Array.isArray(j?.data) ? j.data : [j]; }
      catch { items = t.split(/\r?\n/).filter((l) => l.trim()).map((l) => JSON.parse(l)); }
    }
    const rows = items.map((x) => (x && typeof x === 'object' ? flatten(x) : { value: x }));
    const head = []; const hs = new Set();
    for (const r of rows) for (const k of Object.keys(r)) if (!hs.has(k)) { hs.add(k); head.push(k); }
    return { head, rows, kind: 'JSON' };
  }
  const p = parseCsv(text, /\.tsv$/i.test(name) ? '\t' : '');
  return { head: p.head, rows: p.rows, kind: p.delimiter === '\t' ? 'TSV' : p.delimiter === ',' ? 'CSV' : `CSV (${p.delimiter})` };
}

// ---------- normalising ----------
function normalizeUrl(u) {
  try {
    const x = new URL(u.trim());
    x.hash = '';
    x.hostname = x.hostname.toLowerCase().replace(/^www\./, '');
    for (const k of [...x.searchParams.keys()]) if (/^(utm_|fbclid$|gclid$|mc_|ref$)/i.test(k)) x.searchParams.delete(k);
    x.searchParams.sort();
    return x.toString().replace(/^http:/, 'https:').replace(/\/$/, '');
  } catch { return u; }
}
const headerKey = (h) => h.trim().toLowerCase().replace(/[\s_\-.]+/g, '');

function norm(v, o) {
  let s = v == null ? '' : String(v);
  if (o.trim) s = s.trim().replace(/\s+/g, ' ');
  if (o.ignoreCase) s = s.toLowerCase();
  if (o.urls && /^https?:\/\//i.test(s)) s = normalizeUrl(s);
  if (o.digits && /\d/.test(s) && /^[\d\s()+\-.]+$/.test(s)) s = s.replace(/\D/g, '');
  return s;
}

// ---------- state ----------
const files = []; // {name, head, rows, kind}
let result = null; // {columns, kept, dupes}

function columnsUnion(matchLoose) {
  const cols = []; const map = new Map(); // key -> display name
  for (const f of files) for (const h of f.head) {
    const k = matchLoose ? headerKey(h) : h;
    if (!map.has(k)) { map.set(k, h); cols.push(h); }
  }
  return { cols, canon: (h) => map.get(matchLoose ? headerKey(h) : h) };
}

function renderFiles() {
  const ul = $('#filelist');
  ul.innerHTML = '';
  for (const [i, f] of files.entries()) {
    const li = document.createElement('li');
    li.textContent = `${f.name}: ${f.rows.length.toLocaleString()} rows, ${f.head.length} columns (${f.kind}) `;
    const x = document.createElement('button'); x.className = 'link'; x.textContent = 'remove';
    x.onclick = () => { files.splice(i, 1); renderFiles(); };
    li.appendChild(x); ul.appendChild(li);
  }
  $('#setup').hidden = !files.length;
  $('#out').hidden = true;
  const total = files.reduce((a, f) => a + f.rows.length, 0);
  $('#bigwarn').hidden = total < BIG_ROWS;
  renderKeyPicker();
}

function renderKeyPicker() {
  const { cols } = columnsUnion($('#loose').checked);
  const box = $('#keys'); const prev = new Set([...box.querySelectorAll('input:checked')].map((i) => i.value));
  box.innerHTML = '';
  for (const c of cols) {
    const l = document.createElement('label'); l.className = 'chip';
    const i = document.createElement('input'); i.type = 'checkbox'; i.value = c; i.checked = prev.has(c);
    l.appendChild(i); l.append(' ' + c); box.appendChild(l);
  }
}

async function addFiles(list) {
  for (const file of list) {
    $('#status').textContent = `Reading ${file.name}...`;
    try {
      const text = await file.text();
      const p = parseFile(file.name, text);
      if (!p.rows.length) { $('#status').textContent = `${file.name}: no rows found.`; continue; }
      files.push({ name: file.name, ...p });
    } catch (e) {
      $('#status').textContent = `${file.name}: could not read it (${e.message}).`;
      continue;
    }
    $('#status').textContent = `${files.length} file${files.length > 1 ? 's' : ''} ready. Pick options and press Merge.`;
  }
  if (list.length) ev('csvmd-add-files');
  renderFiles();
}

function merge() {
  const t0 = performance.now();
  const loose = $('#loose').checked;
  const { cols, canon } = columnsUnion(loose);
  const keys = [...$('#keys').querySelectorAll('input:checked')].map((i) => i.value);
  const o = { trim: $('#trim').checked, ignoreCase: $('#icase').checked, urls: $('#urls').checked, digits: $('#digits').checked };
  const keepLast = $('#keep').value === 'last';
  const addSource = $('#source').checked;
  const skipBlankKeys = $('#blankkeys').checked;
  const columns = addSource ? [...cols, 'source_file'] : cols;

  const all = [];
  for (const f of files) for (const r of f.rows) {
    const out = {};
    for (const [k, v] of Object.entries(r)) { const c = canon(k); if (out[c] == null || out[c] === '') out[c] = v; }
    if (addSource) out.source_file = f.name;
    all.push(out);
  }
  const keyOf = (r) => {
    const parts = keys.length ? keys.map((k) => norm(r[k], o)) : cols.map((k) => norm(r[k], o));
    if (keys.length && parts.every((p) => p === '')) return null;
    return parts.join('\u0001');
  };
  const idx = new Map(); const kept = []; const dupes = []; let blank = 0;
  for (const r of all) {
    const k = keyOf(r);
    if (k == null) { blank++; if (!skipBlankKeys) kept.push(r); continue; }
    if (!idx.has(k)) { idx.set(k, kept.length); kept.push(r); }
    else if (keepLast) { const at = idx.get(k); dupes.push(kept[at]); kept[at] = r; }
    else dupes.push(r);
  }
  result = { columns, kept, dupes };
  const ms = Math.round(performance.now() - t0);
  $('#out').hidden = false;
  $('#summary').innerHTML = '';
  const s = $('#summary');
  s.append(`${all.length.toLocaleString()} rows in from ${files.length} file${files.length > 1 ? 's' : ''}. `);
  const b = document.createElement('b'); b.textContent = `${dupes.length.toLocaleString()} duplicates removed`; s.append(b);
  s.append(`, ${kept.length.toLocaleString()} rows kept, ${columns.length} columns. `);
  if (blank) s.append(`${blank.toLocaleString()} rows had empty match columns and were ${skipBlankKeys ? 'dropped' : 'kept as they are'}. `);
  s.append(`Took ${ms} ms on this device. Matched on ${keys.length ? keys.join(' + ') : 'whole row'}.`);
  renderPreview();
  $('#dl-dupes').disabled = !dupes.length;
  ev('csvmd-merge');
}

function renderPreview() {
  const { columns, kept } = result;
  const t = $('#preview'); t.innerHTML = '';
  const tr = document.createElement('tr');
  for (const c of columns) { const th = document.createElement('th'); th.textContent = c; tr.appendChild(th); }
  const thead = document.createElement('thead'); thead.appendChild(tr); t.appendChild(thead);
  const tb = document.createElement('tbody');
  for (const r of kept.slice(0, 50)) {
    const row = document.createElement('tr');
    for (const c of columns) { const td = document.createElement('td'); td.textContent = r[c] ?? ''; row.appendChild(td); }
    tb.appendChild(row);
  }
  t.appendChild(tb);
  $('#previewnote').textContent = kept.length > 50 ? `First 50 of ${kept.length.toLocaleString()} rows.` : '';
}

// ---------- output ----------
function toCsv(columns, rows, delim = ',') {
  const esc = (v) => { const s = v == null ? '' : String(v); return /[",\r\n]/.test(s) || s.includes(delim) ? `"${s.replace(/"/g, '""')}"` : s; };
  const lines = [columns.map(esc).join(delim)];
  for (const r of rows) lines.push(columns.map((c) => esc(r[c])).join(delim));
  return lines.join('\r\n') + '\r\n';
}
function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement('a'); a.href = url; a.download = name; document.body.appendChild(a); a.click();
  setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 1000);
}

$('#dl-csv').onclick = () => { download('merged-deduped.csv', '﻿' + toCsv(result.columns, result.kept), 'text/csv'); ev('csvmd-download-csv'); };
$('#dl-tsv').onclick = () => { download('merged-deduped.tsv', toCsv(result.columns, result.kept, '\t'), 'text/tab-separated-values'); ev('csvmd-download-tsv'); };
$('#dl-json').onclick = () => { download('merged-deduped.json', JSON.stringify(result.kept.map((r) => Object.fromEntries(result.columns.map((c) => [c, r[c] ?? '']))), null, 1), 'application/json'); ev('csvmd-download-json'); };
$('#dl-dupes').onclick = () => { download('duplicates-removed.csv', '﻿' + toCsv(result.columns, result.dupes), 'text/csv'); ev('csvmd-download-dupes'); };
$('#merge').onclick = merge;
$('#loose').onchange = renderKeyPicker;
$('#clear').onclick = () => { files.length = 0; result = null; $('#status').textContent = 'Cleared.'; renderFiles(); };

const drop = $('#drop'); const input = $('#file');
input.onchange = () => { addFiles([...input.files]); input.value = ''; };
drop.ondragover = (e) => { e.preventDefault(); drop.classList.add('over'); };
drop.ondragleave = () => drop.classList.remove('over');
drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove('over'); addFiles([...e.dataTransfer.files]); };

$('#sample').onclick = (e) => {
  e.preventDefault();
  const a = 'Name,Email,Company,Website\nAda Park,ada@example.com,Northwind,https://www.northwind.example/\nBen Ruiz,ben@example.com,Contoso,https://contoso.example\nCleo Diaz,cleo@example.com,Fabrikam,https://fabrikam.example/?utm_source=x\n';
  const b = 'email,name,company,website,phone\nADA@example.com ,Ada Park,Northwind,https://northwind.example,(555) 010-0001\ndan@example.com,Dan Ito,Litware,https://litware.example,555-010-0002\ncleo@example.com,Cleo Diaz,Fabrikam,http://fabrikam.example,555 010 0003\n';
  addFiles([new File([a], 'leads-march.csv'), new File([b], 'leads-april.csv')]).then(() => {
    const box = $('#keys'); for (const i of box.querySelectorAll('input')) i.checked = i.value === 'Email';
  });
  ev('csvmd-sample');
};

// Pure functions, exposed for checks in the browser console.
if (typeof window !== 'undefined') window.__csvmd = { parseCsv, parseFile, normalizeUrl, norm, toCsv, headerKey };
