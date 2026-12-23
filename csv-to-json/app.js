// CSV to JSON. MIT licence. Runs entirely in the browser.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
function sniffDelimiter(text) {
  // Blank out quoted cells first so commas, semicolons and line breaks inside quotes don't count.
  const lines = text.slice(0, 65536).replace(/"(?:[^"]|"")*"/g, '""').split(/\r?\n/, 6).slice(0, 5).filter((l) => l.length);
  let best = ',', bestScore = 0;
  for (const d of [',', ';', '\t', '|']) {
    const counts = lines.map((l) => l.split(d).length - 1);
    const min = Math.min(...counts);
    const score = min > 0 ? min * 10 + (counts.every((c) => c === counts[0]) ? 5 : 0) : 0;
    if (score > bestScore) { best = d; bestScore = score; }
  }
  return best;
}

/** a, a, a_2 becomes a, a_3, a_2: a repeated heading never takes a name another column already has. */
function uniqueNames(names) {
  const taken = new Set(names); const seen = new Set();
  return names.map((name) => {
    if (!seen.has(name)) { seen.add(name); return name; }
    let n = 2; while (taken.has(`${name}_${n}`)) n++;
    const s = `${name}_${n}`; taken.add(s); seen.add(s); return s;
  });
}

/** RFC 4180 CSV: quotes, doubled quotes, CRLF, newlines inside quotes. Returns {head, rows}. */
function parseCsv(text, delimiter) {
  text = text.replace(/^﻿/, '');
  const d = delimiter || sniffDelimiter(text);
  const rows = []; let row = []; let cell = ''; let q = false; let line = 1; let openLine = 0;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '\r' || (c === '\n' && text[i - 1] !== '\r')) line++;
    if (q) {
      if (c === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; }
      else cell += c;
    } else if (c === '"' && cell === '') { q = true; openLine = line; }
    else if (c === d) { row.push(cell); cell = ''; }
    else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++;
      row.push(cell); cell = '';
      if (row.length > 1 || row[0] !== '') rows.push(row);
      row = [];
    } else cell += c;
  }
  if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
  if (!rows.length) return { head: [], rows: [], delimiter: d, openLine: q ? openLine : 0 };
  // Cells past the last heading get a column of their own (column5, ...), so nothing is dropped.
  let width = rows[0].length; let wide = 0;
  for (const r of rows.slice(1)) { let w = r.length; while (w > rows[0].length && r[w - 1].trim() === '') w--; if (w > rows[0].length) wide++; if (w > width) width = w; }
  const head = uniqueNames(Array.from({ length: width }, (_, i) => (rows[0][i] ?? '').trim() || `column${i + 1}`));
  return { head, rows: rows.slice(1).map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? '']))), delimiter: d, openLine: q ? openLine : 0, wide };
}


let sent = false;
/** What a cell would be as JSON: 'num', 'bool', 'empty' or 'text'. Leading zeros, + signs and >15 digits are text. */
function kind(v) {
  const t = v.trim();
  if (t === '' || t === 'null' || t === 'NULL') return 'empty';
  if (/^(true|false)$/i.test(t)) return 'bool';
  if (/^-?(0|[1-9]\d*)(\.\d+)?$/.test(t) && t.replace(/[-.]/g, '').length <= 15) return 'num';
  return 'text';
}
/** A column becomes numbers (or true/false) only when every filled cell in it does, so types stay consistent. */
function columnKinds(head, rows) {
  const k = {};
  for (const h of head) {
    let seen = null;
    for (const r of rows) { const x = kind(r[h] ?? ''); if (x === 'empty') continue; if (seen === null) seen = x; else if (seen !== x) { seen = 'text'; break; } }
    k[h] = seen || 'empty';
  }
  return k;
}
function typed(v, k) {
  if (k === 'text') return v;
  if (kind(v) === 'empty') return null;
  if (k === 'num') return Number(v.trim());
  if (k === 'bool') return /^true$/i.test(v.trim());
  return v;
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
function convert(text, o) {
  const p = parseCsv(text, o.delim || undefined);
  let rows = p.rows;
  if (o.skipEmpty) rows = rows.filter((r) => Object.values(r).some((v) => v.trim() !== ''));
  const kinds = o.types ? columnKinds(p.head, rows) : null;
  const val = (v, h) => (kinds ? typed(v ?? '', kinds[h]) : (v ?? ''));
  let data; let replaced = 0;
  if (o.shape === 'arrays') data = [p.head, ...rows.map((r) => p.head.map((h) => val(r[h], h)))];
  else if (o.shape === 'keyed' && p.head.length) {
    data = {}; const k = p.head[0];
    for (const r of rows) { const obj = {}; for (const h of p.head) if (h !== k) obj[h] = val(r[h], h); if (Object.prototype.hasOwnProperty.call(data, r[k])) replaced++; data[r[k]] = o.nest ? nest(obj) : obj; }
  } else data = rows.map((r) => { const obj = {}; for (const h of p.head) obj[h] = val(r[h], h); return o.nest ? nest(obj) : obj; });
  let out;
  if (o.shape === 'lines') out = data.map((x) => JSON.stringify(x)).join('\n');
  else out = JSON.stringify(data, null, o.pretty ? 2 : 0);
  return { out, rows: rows.length, cols: p.head.length, delimiter: p.delimiter, openLine: p.openLine, wide: p.wide || 0, replaced };
}
const NAMES = { ',': 'comma', ';': 'semicolon', '\t': 'tab', '|': 'pipe' };
function run() {
  const t0 = performance.now();
  const text = $('#in').value;
  if (!text.trim()) { $('#out').value = ''; $('#status').textContent = ''; return; }
  const o = { shape: $('#shape').value, types: $('#types').checked, nest: $('#nest').checked, pretty: $('#pretty').checked, skipEmpty: $('#skipempty').checked, delim: $('#delim').value === 'tab' ? '\t' : $('#delim').value };
  const r = convert(text, o);
  const big = r.out.length > 2e6;
  $('#out').value = big ? r.out.slice(0, 2e6) + '\n… (preview cut at 2 MB; Download has everything)' : r.out;
  window.__last = r.out;
  const open = r.openLine ? `Check your file: the quote mark opened on line ${r.openLine.toLocaleString()} is never closed, so every line after it went into that one cell. Fix that line and try again. ` : '';
  $('#status').textContent = open + `${r.rows.toLocaleString()} rows, ${r.cols} columns, ${NAMES[r.delimiter] || 'custom'} separated. Took ${Math.round(performance.now() - t0)} ms.` + (r.wide ? ` ${r.wide.toLocaleString()} row${r.wide === 1 ? ' has' : 's have'} more cells than there are headings; the extra cells are in columns of their own at the end.` : '') + (r.replaced ? ` ${r.replaced.toLocaleString()} row${r.replaced === 1 ? '' : 's'} had the same first column as an earlier row and replaced it. To keep every row, choose another shape.` : '');
  if (!sent && r.rows) { sent = true; ev('csvjson-convert'); }
}
for (const id of ['#shape', '#types', '#nest', '#pretty', '#skipempty', '#delim']) $(id).onchange = run;
let timer; $('#in').oninput = () => { clearTimeout(timer); timer = setTimeout(run, 250); };
$('#file').onchange = async (e) => { const f = e.target.files[0]; if (!f) return; $('#in').value = await f.text(); run(); ev('csvjson-file'); };
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText(window.__last || ''); $('#status').textContent = 'Copied.'; } catch { $('#out').select(); } ev('csvjson-copy'); };
$('#dl').onclick = () => {
  const lines = $('#shape').value === 'lines';
  const u = URL.createObjectURL(new Blob([window.__last || ''], { type: lines ? 'application/x-ndjson' : 'application/json' }));
  const a = document.createElement('a'); a.href = u; a.download = lines ? 'data.jsonl' : 'data.json'; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); ev('csvjson-download');
};
$('#ex').onclick = () => {
  $('#in').value = 'id;name;zip;phone;price;in_stock;address.city;address.country;notes\n1;Ana López;02139;+1 617 555 0100;19.90;true;Boston;US;"Likes ""quiet"" tables; window seat"\n2;Ben Ode;10001;;5;false;New York;US;\n3;Chen Wei;94105;0044 20 7946 0000;12345678901234567890;TRUE;San Francisco;US;"Two\nlines"';
  run(); ev('csvjson-example');
};
if (typeof window !== 'undefined') window.__csvjson = { convert, kind };
