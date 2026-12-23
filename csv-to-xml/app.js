// CSV to XML in the browser. MIT licence. No libraries.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let sent = false;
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
// A JSON key is not always a legal XML name: fix it the same way every time, and say so.
const NAME_START = /^[A-Za-z_\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\u{10000}-\u{EFFFF}]/u;
const NOT_NAME = /[^A-Za-z0-9_.\-\u00B7\u0300-\u036F\u203F\u2040\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\u{10000}-\u{EFFFF}]/gu;
function xmlName(k, renamed) {
  let s = String(k).replace(NOT_NAME, '_');
  if (!NAME_START.test(s)) s = '_' + s;
  if (/^xml/i.test(s)) s = '_' + s;
  if (s !== k) renamed.set(k, s);
  return s;
}
const escT = (v) => String(v).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\r/g, '&#13;');
/**
 * Attribute names, decided once for the whole document so an attribute is called the same everywhere. An element can't
 * have one twice, so where two names in one element become the same ("a b" and "a_b"), the changed one gets _2.
 * lists: the attribute names of each element.
 */
function attrNames(lists, renamed) {
  const legal = new Map(); const clash = new Set();
  for (const keys of lists) {
    const here = new Map();
    for (const k of keys) {
      if (!legal.has(k)) legal.set(k, xmlName(k, renamed));
      const s = legal.get(k); if (here.has(s)) clash.add(k).add(here.get(s)); else here.set(s, k);
    }
  }
  const all = new Set(legal.values()); const used = new Set([...legal].filter(([k, s]) => k === s || !clash.has(k)).map(([, s]) => s));
  for (const [k, s] of legal) {
    if (s === k || !clash.has(k)) continue;
    let u = s; for (let n = 2; used.has(u) || (n > 2 && all.has(u)); n++) u = `${s}_${n}`;
    used.add(u); legal.set(k, u); renamed.set(k, u);
  }
  return legal;
}
const escA = (v) => escT(v).replace(/"/g, '&quot;').replace(/\t/g, '&#9;').replace(/\n/g, '&#10;');
// o: {root, item, attrPrefix, textKey, indent, nulls: 'empty'|'omit'|'nil', decl}
function toXml(data, o) {
  const renamed = new Map(); const out = [];
  const nl = o.indent ? '\n' : ''; const pad = (d) => (o.indent ? ' '.repeat(o.indent * d) : '');
  const isAttr = (k, x) => o.attrPrefix && k.startsWith(o.attrPrefix) && k.length > o.attrPrefix.length && (x === null || typeof x !== 'object');
  const lists = [];
  const look = (v) => {
    if (v === null || typeof v !== 'object') return;
    if (!Array.isArray(v)) { const a = Object.entries(v).filter(([k, x]) => isAttr(k, x)).map(([k]) => k.slice(o.attrPrefix.length)); if (a.length) lists.push(a); }
    for (const x of Object.values(v)) look(x);
  };
  if (o.attrPrefix && !o.attrNames) look(data);
  const names = o.attrNames || attrNames(lists, renamed);
  const el = (name, v, d) => {
    if (v === null || v === undefined) {
      if (o.nulls === 'omit') return;
      out.push(`${pad(d)}<${name}${o.nulls === 'nil' ? ' xsi:nil="true"' : ''}/>${nl}`); return;
    }
    if (Array.isArray(v)) { for (const x of v) el(Array.isArray(x) ? name : name, x, d); return; }
    if (typeof v !== 'object') { const t = escT(v); out.push(t === '' ? `${pad(d)}<${name}/>${nl}` : `${pad(d)}<${name}>${t}</${name}>${nl}`); return; }
    let attrs = ''; const kids = []; let text = null;
    for (const [k, x] of Object.entries(v)) {
      if (isAttr(k, x)) { if (x != null) attrs += ` ${names.get(k.slice(o.attrPrefix.length))}="${escA(x)}"`; }
      else if (k === o.textKey && (x === null || typeof x !== 'object')) text = x;
      else kids.push([k, x]);
    }
    if (!kids.length) { out.push(text == null || text === '' ? `${pad(d)}<${name}${attrs}/>${nl}` : `${pad(d)}<${name}${attrs}>${escT(text)}</${name}>${nl}`); return; }
    out.push(`${pad(d)}<${name}${attrs}>${nl}`);
    if (text != null && text !== '') out.push(`${pad(d + 1)}${escT(text)}${nl}`);
    for (const [k, x] of kids) {
      // An array of arrays has no tag for the inner level: wrap each inner list in <item>.
      if (Array.isArray(x) && x.some(Array.isArray)) { const n = xmlName(k, renamed); for (const y of x) { if (Array.isArray(y)) { out.push(`${pad(d + 1)}<${n}>${nl}`); for (const z of y) el(o.item, z, d + 2); out.push(`${pad(d + 1)}</${n}>${nl}`); } else el(n, y, d + 1); } }
      else el(xmlName(k, renamed), x, d + 1);
    }
    out.push(`${pad(d)}</${name}>${nl}`);
  };
  const root = xmlName(o.root || 'root', renamed);
  const needNil = o.nulls === 'nil';
  if (o.decl) out.push(`<?xml version="1.0" encoding="UTF-8"?>${nl}`);
  if (Array.isArray(data)) {
    out.push(`<${root}${needNil ? ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"' : ''}>${nl}`);
    for (const x of data) el(Array.isArray(x) ? o.item : o.item, x, 1);
    out.push(`</${root}>${nl}`);
  } else if (data !== null && typeof data === 'object' && Object.keys(data).length === 1 && !Array.isArray(Object.values(data)[0]) && o.useSingleKey && !(Object.values(data)[0] !== null && isAttr(...Object.entries(data)[0]))) {
    const [k, v] = Object.entries(data)[0];
    const before = out.length; el(xmlName(k, renamed), v, 0);
    if (needNil && out[before]) out[before] = out[before].replace(/^(<[^\s/>]+)/, '$1 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"');
  } else {
    const before = out.length; el(root, data, 0);
    if (needNil && out[before]) out[before] = out[before].replace(/^(<[^\s/>]+)/, '$1 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"');
  }
  return { xml: out.join(''), renamed };
}

// o: {delim, root, row, mode: 'elements'|'attributes', empty: 'empty'|'omit', nest, indent, decl}
function convert(text, o) {
  const p = parseCsv(text, o.delim || undefined);
  const rows = p.rows.map((r) => {
    let x = {};
    for (const [k, v] of Object.entries(r)) {
      if (v === '' && o.empty === 'omit') continue;
      x[o.mode === 'attributes' ? '@' + k : k] = v;
    }
    return o.nest && o.mode !== 'attributes' ? nest(x) : x;
  });
  const early = new Map(); const names = o.mode === 'attributes' ? attrNames([p.head], early) : null; // one name per column, the same in every row
  const r = toXml(rows, { attrNames: names, root: o.root, item: xmlName(o.row || 'row', new Map()), attrPrefix: '@', textKey: '\u0000none', indent: o.indent, nulls: 'empty', decl: o.decl });
  for (const [k, v] of early) r.renamed.set(k, v);
  return { ...r, count: rows.length, cols: p.head.length, delimiter: p.delimiter, openLine: p.openLine, wide: p.wide || 0 };
}
const opts = () => ({ delim: $('#delim').value, root: $('#root').value.trim() || 'rows', row: $('#row').value.trim() || 'row', mode: $('#mode').value, empty: $('#empty').value, nest: $('#nest').checked, indent: Number($('#indent').value), decl: $('#decl').checked });
let last = '', base = 'data';
const DN = { ',': 'comma', ';': 'semicolon', '\t': 'tab', '|': 'pipe' };
function run() {
  const text = $('#in').value;
  if (!text.trim()) { $('#out').value = ''; $('#status').textContent = ''; $('#dl').disabled = $('#copy').disabled = true; return; }
  const t0 = performance.now();
  const r = convert(text, opts());
  last = r.xml;
  $('#out').value = last.length > 2e6 ? last.slice(0, 2e6) + '\n… (preview cut at 2 MB; Download has everything)' : last;
  const ren = [...r.renamed].slice(0, 5).map(([a, b]) => `"${a}" → ${b}`).join(', ');
  const open = r.openLine ? `Check your file: the quote mark opened on line ${r.openLine.toLocaleString()} is never closed, so every line after it went into that one cell. Fix that line and try again. ` : '';
  $('#status').textContent = open + `${r.count.toLocaleString()} rows, ${r.cols} columns (${DN[r.delimiter] || 'custom'}-separated), done in ${Math.round(performance.now() - t0)} ms.` + (r.wide ? ` ${r.wide.toLocaleString()} row${r.wide === 1 ? ' has' : 's have'} more cells than there are headings; the extra cells are in columns of their own at the end.` : '') + (r.renamed.size ? ` Column names that aren't legal XML names were renamed: ${ren}${r.renamed.size > 5 ? ' …' : ''}.` : '');
  $('#dl').disabled = $('#copy').disabled = false;
  if (!sent) { sent = true; ev('csv2xml-convert'); }
}
for (const id of ['#delim', '#root', '#row', '#mode', '#empty', '#nest', '#indent', '#decl']) { $(id).onchange = run; }
let timer; $('#in').oninput = () => { clearTimeout(timer); timer = setTimeout(run, 300); };
$('#file').onchange = async (e) => { const f = e.target.files[0]; if (!f) return; base = f.name.replace(/\.[^.]+$/, '') || 'data'; $('#in').value = await f.text(); run(); ev('csv2xml-file'); };
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText(last); $('#status').textContent = 'Copied.'; } catch { $('#out').select(); } ev('csv2xml-copy'); };
$('#dl').onclick = () => { const u = URL.createObjectURL(new Blob([last], { type: 'application/xml' })); const a = document.createElement('a'); a.href = u; a.download = `${base}.xml`; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); ev('csv2xml-download'); };
$('#ex').onclick = () => {
  $('#in').value = 'order id,customer.name,customer.email,zip,total,gift note\n1001,Ana López,ana@example.com,02139,19.90,"Happy birthday, & thanks!"\n1002,Ben Ode,ben@example.com,10001,5,\n1003,"O\'Neil <Co>",sales@example.com,94105,120.00,"Line one\nLine two"\n';
  $('#nest').checked = true; base = 'orders'; run(); ev('csv2xml-example');
};
window.__csv2xml = { parseCsv, convert, xmlName };
