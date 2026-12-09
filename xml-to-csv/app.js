// XML to CSV / Excel in the browser. MIT licence. No libraries: DOMParser + own stored-ZIP .xlsx writer.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let sent = false;
const kids = (el) => [...el.children];
const ownText = (el) => [...el.childNodes].filter((n) => n.nodeType === 3 || n.nodeType === 4).map((n) => n.nodeValue).join('').trim();
function parseXml(text) {
  const doc = new DOMParser().parseFromString(text.replace(/^﻿/, ''), 'application/xml');
  const err = doc.getElementsByTagName('parsererror')[0];
  if (err) throw new Error(err.textContent.replace(/\s+/g, ' ').replace(/^.*?error[^:]*:\s*/i, '').replace(/Below is a rendering.*$/i, '').trim().slice(0, 300));
  return doc;
}
const pathOf = (el) => { const p = []; while (el && el.nodeType === 1) { p.unshift(el.tagName); el = el.parentElement; } return p.join('/'); };
// Candidate record lists: groups of 2+ same-named children under one parent, biggest first.
function findLists(doc) {
  const out = [];
  const walk = (el) => {
    const g = new Map();
    for (const c of kids(el)) { const k = c.tagName; if (!g.has(k)) g.set(k, []); g.get(k).push(c); }
    for (const [tag, els] of g) if (els.length >= 2) out.push({ key: `${pathOf(el)}/${tag}`, parent: el, tag, els });
    for (const c of kids(el)) walk(c);
  };
  walk(doc.documentElement);
  out.sort((a, b) => b.els.length - a.els.length);
  if (!out.length) out.push({ key: pathOf(doc.documentElement), parent: null, tag: doc.documentElement.tagName, els: [doc.documentElement] });
  return out;
}
function flatten(el, o, prefix = '', out = {}) {
  const put = (k, v) => { if (k in out && o.repeat === 'join') out[k] += o.sep + v; else if (k in out) { let i = 2; while (`${k}_${i}` in out) i++; out[`${k}_${i}`] = v; } else out[k] = v; };
  if (o.attrs) for (const a of el.attributes) if (!/^xmlns(:|$)/.test(a.name)) put(`${prefix}@${a.name}`, a.value);
  const ch = kids(el);
  const t = ownText(el);
  if (!ch.length) { if (t || !el.attributes.length || !o.attrs) put(prefix ? prefix.slice(0, -1) : el.tagName, t); return out; }
  if (t) put(`${prefix}#text`, t);
  const count = new Map(); for (const c of ch) count.set(c.tagName, (count.get(c.tagName) || 0) + 1);
  const seen = new Map();
  for (const c of ch) {
    let name = c.tagName;
    if ((count.get(name) > 1 || o.multi?.has(prefix + name)) && o.repeat === 'number') { const n = (seen.get(name) || 0) + 1; seen.set(name, n); name = `${name}.${n}`; }
    flatten(c, o, `${prefix}${name}.`, out);
  }
  return out;
}
function toRows(list, o) {
  if (o.repeat === 'number') {
    // Tags that repeat in any record get numbered in every record, so item.1 is one column everywhere.
    o = { ...o, multi: new Set() };
    const scan = (el, prefix) => { const c = new Map(); for (const k of kids(el)) c.set(k.tagName, (c.get(k.tagName) || 0) + 1); for (const [t, n] of c) if (n > 1) o.multi.add(prefix + t); for (const k of kids(el)) if (c.get(k.tagName) === 1) scan(k, `${prefix}${k.tagName}.`); };
    for (const el of list.els) scan(el, '');
  }
  const rows = list.els.map((el) => flatten(el, o));
  const head = []; const seen = new Set();
  for (const r of rows) for (const k of Object.keys(r)) if (!seen.has(k)) { seen.add(k); head.push(k); }
  return { head, rows };
}
function csv(head, rows, d) {
  const q = (v) => { v = String(v ?? ''); return v.includes(d) || /["\r\n]/.test(v) || /^\s|\s$/.test(v) ? `"${v.replace(/"/g, '""')}"` : v; };
  return [head.map(q).join(d), ...rows.map((r) => head.map((h) => q(r[h])).join(d))].join('\r\n') + '\r\n';
}
// For Excel: a column becomes numbers only if every filled value is a plain number Excel keeps as written.
const NUM = /^-?(0|[1-9]\d*)(\.\d+)?$/;
function typedRows(head, rows) {
  const numCols = new Set(head.filter((h) => { let any = false; for (const r of rows) { const v = r[h]; if (v == null || v === '') continue; if (!NUM.test(v) || v.replace(/[-.]/g, '').length > 15) return false; any = true; } return any; }));
  return rows.map((r) => { const o = {}; for (const h of head) o[h] = numCols.has(h) && r[h] !== '' && r[h] != null ? Number(r[h]) : r[h]; return o; });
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
let doc = null, lists = [], last = null;
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;');
const opts = () => ({ attrs: $('#attrs').checked, repeat: $('#repeat').value, sep: '; ', delim: $('#delim').value === 'tab' ? '\t' : $('#delim').value });
function run(reparse) {
  const text = $('#in').value;
  if (!text.trim()) { $('#status').textContent = ''; $('#preview').innerHTML = ''; last = null; return; }
  const t0 = performance.now();
  if (reparse) {
    try { doc = parseXml(text); } catch (e) { doc = null; last = null; $('#preview').innerHTML = ''; $('#status').innerHTML = `<span class="warn">This isn't valid XML: ${esc(e.message)}</span>`; return; }
    lists = findLists(doc);
    $('#list').innerHTML = lists.slice(0, 30).map((l, i) => `<option value="${i}">${esc(l.key)} (${l.els.length.toLocaleString()})</option>`).join('');
  }
  const l = lists[Number($('#list').value) || 0]; if (!l) return;
  const o = opts();
  const r = toRows(l, o);
  last = { ...r, text: csv(r.head, r.rows, o.delim) };
  const show = r.rows.slice(0, 50);
  $('#preview').innerHTML = `<div class="wrap"><table><tr>${r.head.map((h) => `<th>${esc(h)}</th>`).join('')}</tr>${show.map((x) => `<tr>${r.head.map((h) => `<td>${esc(x[h])}</td>`).join('')}</tr>`).join('')}</table></div>`;
  $('#status').textContent = `${r.rows.length.toLocaleString()} rows × ${r.head.length} columns from <${l.tag}> elements${r.rows.length > 50 ? ' (first 50 shown)' : ''}. Took ${Math.round(performance.now() - t0)} ms.`;
  for (const id of ['#dl', '#xlsx', '#copy']) $(id).disabled = false;
  if (!sent && r.rows.length) { sent = true; ev('xml2csv-convert'); }
}
const save = (name, blob) => { const u = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = u; a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); };
let base = 'data';
$('#dl').onclick = () => { if (!last) return; save(`${base}.csv`, new Blob([($('#bom').checked ? '﻿' : '') + last.text], { type: 'text/csv' })); ev('xml2csv-download'); };
$('#xlsx').onclick = () => { if (!last) return; save(`${base}.xlsx`, xlsxBlob(last.head, typedRows(last.head, last.rows))); ev('xml2csv-xlsx'); };
$('#copy').onclick = async () => { if (!last) return; try { await navigator.clipboard.writeText(last.text); $('#status').textContent = 'Copied.'; } catch { /* ignore */ } ev('xml2csv-copy'); };
for (const id of ['#list', '#attrs', '#repeat', '#delim']) $(id).onchange = () => run(false);
let timer; $('#in').oninput = () => { clearTimeout(timer); timer = setTimeout(() => run(true), 300); };
$('#file').onchange = async (e) => { const f = e.target.files[0]; if (!f) return; base = f.name.replace(/\.[^.]+$/, '') || 'data'; $('#in').value = await f.text(); run(true); ev('xml2csv-file'); };
$('#ex').onclick = () => {
  $('#in').value = `<?xml version="1.0" encoding="UTF-8"?>
<orders xmlns="urn:example:orders" exported="2026-12-09">
  <order id="1001" status="paid">
    <customer><name>Ana López</name><email>ana@example.com</email></customer>
    <zip>02139</zip>
    <item sku="A-1" qty="2">Notebook</item>
    <item sku="B-7" qty="1">Pen &amp; ink set</item>
    <total currency="USD">19.90</total>
    <note><![CDATA[Leave at the <front> desk]]></note>
  </order>
  <order id="1002" status="refunded">
    <customer><name>Ben Ode</name><email>ben@example.com</email></customer>
    <zip>10001</zip>
    <item sku="C-3" qty="5">Sticky notes</item>
    <total currency="USD">5</total>
  </order>
</orders>`;
  base = 'orders'; run(true); ev('xml2csv-example');
};
window.__xml2csv = { parseXml, findLists, toRows, csv, typedRows, xlsxBlob };
