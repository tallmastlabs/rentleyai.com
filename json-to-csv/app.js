// JSON to CSV. MIT licence. Runs entirely in the browser.
const $ = (s) => document.querySelector(s);
const PFX = document.body.dataset.ev || 'json2csv';
const ev = (n) => { n = n.replace(/^json2csv-/, PFX + '-'); try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let sent = false;
/** Quote integers longer than 15 digits (outside strings) so IDs like 1234567890123456789 aren't rounded by JSON.parse. */
function protectBigNumbers(t) {
  let out = ''; let i = 0; let last = 0; const n = t.length;
  while (i < n) {
    const c = t[i];
    if (c === '"') { i++; while (i < n && t[i] !== '"') i += t[i] === '\\' ? 2 : 1; i++; continue; }
    if (c === '-' || (c >= '0' && c <= '9')) {
      let j = i + 1; while (j < n && /[0-9.eE+-]/.test(t[j])) j++;
      const num = t.slice(i, j);
      if (/^-?\d+$/.test(num) && num.replace(/^-?0*/, '').length > 15) { out += t.slice(last, i) + '"' + num + '"'; last = j; }
      i = j; continue;
    }
    i++;
  }
  return out + t.slice(last);
}
/** A long id such as 9007199254740993 is rounded when read as a number: keep its own digits, as text. */
const exact = (k, v, ctx) => (typeof v === 'number' && !Number.isSafeInteger(v) && /^-?\d+$/.test(ctx?.source || '') ? ctx.source : v);
/** Parse JSON, or JSON Lines when the whole text isn't one value. */
function parse(text) {
  const t = protectBigNumbers(text.replace(/^﻿/, '').trim());
  if (!t) return undefined;
  try { return JSON.parse(t, exact); } catch (e) {
    const lines = t.split(/\r?\n/).filter((l) => l.trim());
    if (lines.length > 1) { try { return lines.map((l) => JSON.parse(l, exact)); } catch { /* fall through */ } }
    throw new Error('Not valid JSON: ' + e.message);
  }
}
/** Every array of objects in the document, with its path, largest first. */
function findLists(j) {
  const out = [];
  const walk = (v, path, depth, keys) => {
    if (depth > 40 || v === null || typeof v !== 'object') return;
    if (Array.isArray(v)) {
      if (v.length && v.some((x) => x && typeof x === 'object' && !Array.isArray(x))) out.push({ path, keys, n: v.length });
      if (v[0] && typeof v[0] === 'object') walk(v[0], path + '[]', depth + 1, [...keys, 0]);
      return;
    }
    for (const [k, x] of Object.entries(v)) walk(x, path ? `${path}.${k}` : k, depth + 1, [...keys, k]);
  };
  walk(j, '', 0, []);
  return out.filter((l) => !l.keys.includes(0)).sort((a, b) => b.n - a.n);
}
/** The value at a list of keys, or at "a.b.c". A key may itself hold a dot, so every way to split such a text is tried. */
function at(j, path) {
  if (Array.isArray(path)) return path.reduce((o, k) => (o == null ? o : o[k]), j);
  if (!path) return j;
  if (j == null || typeof j !== 'object') return undefined;
  if (Object.prototype.hasOwnProperty.call(j, path)) return j[path];
  for (let i = path.indexOf('.'); i > 0; i = path.indexOf('.', i + 1)) {
    const k = path.slice(0, i); if (!Object.prototype.hasOwnProperty.call(j, k)) continue;
    const v = at(j[k], path.slice(i + 1)); if (v !== undefined) return v;
  }
  return undefined;
}
function flatten(obj, o, prefix = '', out = {}) {
  for (const [k, v] of Object.entries(obj ?? {})) {
    const key = prefix ? `${prefix}${o.sep}${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length) flatten(v, o, key, out);
    else if (Array.isArray(v)) {
      if (v.every((x) => x == null || typeof x !== 'object')) out[key] = v.join(o.join);
      else if (o.arrays === 'columns') v.forEach((x, i) => { if (x && typeof x === 'object') flatten(x, o, `${key}${o.sep}${i + 1}`, out); else out[`${key}${o.sep}${i + 1}`] = x ?? ''; });
      else out[key] = JSON.stringify(v);
    } else out[key] = v == null ? '' : (typeof v === 'object' ? '' : v);
  }
  return out;
}
/** Rows from the chosen list; o.unwind = name of an array field to give one row per element. */
function toRows(j, o) {
  let items = at(j, o.path);
  if (!Array.isArray(items)) items = [items];
  const rows = [];
  for (const it of items) {
    if (!it || typeof it !== 'object') { rows.push({ value: it ?? '' }); continue; }
    const arr = o.unwind ? it[o.unwind] : null;
    if (Array.isArray(arr) && arr.length) {
      const rest = { ...it }; delete rest[o.unwind];
      const base = flatten(rest, o);
      for (const x of arr) rows.push({ ...base, ...(x && typeof x === 'object' ? flatten(x, o, o.unwind) : { [o.unwind]: x }) });
    } else { const rest = { ...it }; if (o.unwind) delete rest[o.unwind]; rows.push(flatten(rest, o)); }
  }
  const head = []; const hs = new Set();
  for (const r of rows) for (const k of Object.keys(r)) if (!hs.has(k)) { hs.add(k); head.push(k); }
  return { head, rows };
}
function csv(head, rows, d) {
  const q = (v) => { v = String(v ?? ''); return v.includes(d) || /["\r\n]/.test(v) || /^\s|\s$/.test(v) ? `"${v.replace(/"/g, '""')}"` : v; };
  return [head.map(q).join(d), ...rows.map((r) => head.map((h) => q(r[h])).join(d))].join('\r\n') + '\r\n';
}
const CRC_T = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(b) { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC_T[(c ^ b[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
function zipStore(entries) {
  const enc = new TextEncoder(); const parts = []; const central = []; let off = 0;
  for (const e of entries) {
    const name = enc.encode(e.name); const data = e.data; const crc = crc32(data);
    const h = new DataView(new ArrayBuffer(30));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, 0, true);
    h.setUint16(10, 0, true); h.setUint16(12, 0x21, true); h.setUint32(14, crc, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true);
    h.setUint16(26, name.length, true); h.setUint16(28, 0, true);
    parts.push(new Uint8Array(h.buffer), name, data);
    const c = new DataView(new ArrayBuffer(46));
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(10, 0, true);
    c.setUint16(12, 0, true); c.setUint16(14, 0x21, true); c.setUint32(16, crc, true); c.setUint32(20, data.length, true); c.setUint32(24, data.length, true);
    c.setUint16(28, name.length, true); c.setUint32(42, off, true);
    central.push(new Uint8Array(c.buffer), name);
    off += 30 + name.length + data.length;
  }
  const size = central.reduce((n, x) => n + x.length, 0);
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, entries.length, true); end.setUint16(10, entries.length, true); end.setUint32(12, size, true); end.setUint32(16, off, true);
  return new Blob([...parts, ...central, new Uint8Array(end.buffer)], { type: 'application/zip' });
}
// Minimal .xlsx writer: numbers stay numbers only when Excel would not change them
// (no leading zero, at most 15 digits); everything else is written as text.
function xlsxBlob(columns, rows) {
  const enc = new TextEncoder();
  const esc = (v) => String(v).slice(0, 32767).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const col = (i) => { let s = ''; i++; while (i) { const m = (i - 1) % 26; s = String.fromCharCode(65 + m) + s; i = Math.floor((i - 1) / 26); } return s; };
  // From JSON, a string stays text ("10001" was quoted on purpose); only real JSON numbers become numbers.
  const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
  const cell = (v, r, c) => {
    const ref = col(c) + r; if (v == null || v === '') return '';
    if (typeof v === 'boolean') return `<c r="${ref}" t="b"><v>${v ? 1 : 0}</v></c>`;
    if (isNum(v)) return `<c r="${ref}"><v>${v}</v></c>`;
    return `<c r="${ref}" t="inlineStr"><is><t xml:space="preserve">${esc(v)}</t></is></c>`;
  };
  const out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><sheetData>'];
  out.push(`<row r="1">${columns.map((h, c) => `<c r="${col(c)}1" t="inlineStr" s="1"><is><t xml:space="preserve">${esc(h)}</t></is></c>`).join('')}</row>`);
  rows.forEach((r, i) => out.push(`<row r="${i + 2}">${columns.map((h, c) => cell(r[h], i + 2, c)).join('')}</row>`));
  out.push('</sheetData></worksheet>');
  const files = {
    '[Content_Types].xml': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>',
    '_rels/.rels': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
    'xl/workbook.xml': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>',
    'xl/_rels/workbook.xml.rels': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
    'xl/styles.xml': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>',
    'xl/worksheets/sheet1.xml': out.join(''),
  };
  const b = zipStore(Object.entries(files).map(([name, t]) => ({ name, data: enc.encode(t) })));
  return new Blob([b], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
}
let doc; let lists = []; let last = ''; let lastRows = null;
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
function arrayFields(j, path) {
  const items = at(j, path); const s = new Set();
  if (Array.isArray(items)) for (const it of items.slice(0, 200)) if (it && typeof it === 'object') for (const [k, v] of Object.entries(it)) if (Array.isArray(v) && v.some((x) => x && typeof x === 'object')) s.add(k);
  return [...s];
}
function run(reparse) {
  const t0 = performance.now();
  try {
    if (reparse) {
      doc = parse($('#in').value);
      if (doc === undefined) { $('#out').value = ''; $('#status').textContent = ''; $('#pathrow').hidden = true; return; }
      lists = findLists(doc);
      $('#path').innerHTML = (Array.isArray(doc) ? '' : '<option value="">(whole document, one row)</option>') + lists.map((l, i) => `<option value="${i}">${l.path ? esc(l.path) : '(top level)'}: ${l.n.toLocaleString()} items</option>`).join('');
      if (lists.length) $('#path').value = '0';
      $('#pathrow').hidden = !lists.length || (lists.length === 1 && !lists[0].keys.length);
    }
    const path = lists[$('#path').value]?.keys || [];
    const af = arrayFields(doc, path); const cur = $('#unwind').value;
    $('#unwind').innerHTML = '<option value="">(no, keep one row per item)</option>' + af.map((k) => `<option value="${esc(k)}">${esc(k)}</option>`).join('');
    $('#unwind').value = af.includes(cur) ? cur : ''; $('#unwindrow').hidden = !af.length;
    const o = { path, unwind: $('#unwind').value, arrays: $('#arrays').value, sep: '.', join: '; ' };
    const r = toRows(doc, o);
    const d = $('#delim').value === 'tab' ? '\t' : $('#delim').value;
    last = csv(r.head, r.rows, d); lastRows = r;
    $('#out').value = last.length > 2e6 ? last.slice(0, 2e6) + '\n… (preview cut at 2 MB; Download has everything)' : last;
    $('#status').textContent = `${r.rows.length.toLocaleString()} rows, ${r.head.length} columns. Took ${Math.round(performance.now() - t0)} ms.`;
    if (!sent && r.rows.length) { sent = true; ev('json2csv-convert'); }
  } catch (err) { $('#out').value = ''; $('#status').textContent = err.message; }
}
let timer; $('#in').oninput = () => { clearTimeout(timer); timer = setTimeout(() => run(true), 250); };
for (const id of ['#path', '#unwind', '#arrays', '#delim']) $(id).onchange = () => run(false);
$('#file').onchange = async (e) => { const f = e.target.files[0]; if (!f) return; $('#in').value = await f.text(); run(true); ev('json2csv-file'); };
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText(last); $('#status').textContent = 'Copied.'; } catch { $('#out').select(); } ev('json2csv-copy'); };
$('#dl').onclick = () => {
  const u = URL.createObjectURL(new Blob(['﻿' + last], { type: 'text/csv' }));
  const a = document.createElement('a'); a.href = u; a.download = 'data.csv'; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); ev('json2csv-download');
};
if ($('#xlsx')) $('#xlsx').onclick = () => {
  if (!lastRows) return;
  const u = URL.createObjectURL(xlsxBlob(lastRows.head, lastRows.rows));
  const a = document.createElement('a'); a.href = u; a.download = 'data.xlsx'; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); ev('json2csv-xlsx');
};
$('#ex').onclick = async () => { const r = await fetch('/samples/json/orders-api.json'); $('#in').value = await r.text(); run(true); ev('json2csv-example'); };
window.__json2csv = { xlsxBlob, protectBigNumbers, parse, findLists, toRows, csv };
