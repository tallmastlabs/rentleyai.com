// JSON to XML in the browser. MIT licence. No libraries.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let sent = false;
// XML is text, so every JSON number is kept exactly as written (19.90 stays 19.90, 20-digit IDs stay whole).
function quoteNumbers(t) {
  let out = ''; let i = 0; let last = 0; const n = t.length;
  while (i < n) {
    const c = t[i];
    if (c === '"') { i++; while (i < n && t[i] !== '"') i += t[i] === '\\' ? 2 : 1; i++; continue; }
    if (c === '-' || (c >= '0' && c <= '9')) {
      let j = i + 1; while (j < n && /[0-9.eE+-]/.test(t[j])) j++;
      out += t.slice(last, i) + '"' + t.slice(i, j) + '"'; last = j; i = j; continue;
    }
    i++;
  }
  return out + t.slice(last);
}
/** A long id such as 9007199254740993 is rounded when read as a number: keep its own digits, as text. */
const exact = (k, v, ctx) => (typeof v === 'number' && !Number.isSafeInteger(v) && /^-?\d+$/.test(ctx?.source || '') ? ctx.source : v);
function parse(text) {
  const t = quoteNumbers(text.replace(/^﻿/, '').trim());
  if (!t) return undefined;
  try { return JSON.parse(t, exact); } catch (e) {
    const lines = t.split(/\r?\n/).filter((l) => l.trim());
    if (lines.length > 1) { try { return lines.map((l) => JSON.parse(l, exact)); } catch { /* fall through */ } }
    throw new Error(e.message);
  }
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
    if (Array.isArray(v) && !v.length) { if (o.nulls !== 'omit') out.push(`${pad(d)}<${name}/>${nl}`); return; }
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
const opts = () => ({ root: $('#root').value.trim() || 'root', item: xmlName($('#item').value.trim() || 'item', new Map()), attrPrefix: $('#attrs').checked ? '@' : '', textKey: '#text', indent: Number($('#indent').value), nulls: $('#nulls').value, decl: $('#decl').checked, useSingleKey: true });
let last = '', base = 'data';
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
function run() {
  const text = $('#in').value;
  if (!text.trim()) { $('#out').value = ''; $('#status').textContent = ''; return; }
  const t0 = performance.now();
  let r;
  try { r = toXml(parse(text), opts()); } catch (e) { last = ''; $('#out').value = ''; $('#status').innerHTML = `<span class="warn">This isn't valid JSON: ${esc(e.message)}. The <a href="/json-formatter/">JSON validator</a> shows the exact line.</span>`; $('#dl').disabled = $('#copy').disabled = true; return; }
  last = r.xml;
  $('#out').value = last.length > 2e6 ? last.slice(0, 2e6) + '\n… (preview cut at 2 MB; Download has everything)' : last;
  const ren = [...r.renamed].slice(0, 5).map(([a, b]) => `"${a}" → <${b}>`).join(', ');
  $('#status').textContent = `Done in ${Math.round(performance.now() - t0)} ms.` + (r.renamed.size ? ` Keys that aren't legal XML names were renamed: ${ren}${r.renamed.size > 5 ? ' …' : ''}.` : '');
  $('#dl').disabled = $('#copy').disabled = false;
  if (!sent) { sent = true; ev('json2xml-convert'); }
}
for (const id of ['#root', '#item', '#attrs', '#indent', '#nulls', '#decl']) { $(id).onchange = run; }
let timer; $('#in').oninput = () => { clearTimeout(timer); timer = setTimeout(run, 300); };
$('#file').onchange = async (e) => { const f = e.target.files[0]; if (!f) return; base = f.name.replace(/\.[^.]+$/, '') || 'data'; $('#in').value = await f.text(); run(); ev('json2xml-file'); };
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText(last); $('#status').textContent = 'Copied.'; } catch { $('#out').select(); } ev('json2xml-copy'); };
$('#dl').onclick = () => { const u = URL.createObjectURL(new Blob([last], { type: 'application/xml' })); const a = document.createElement('a'); a.href = u; a.download = `${base}.xml`; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); ev('json2xml-download'); };
$('#ex').onclick = () => {
  $('#in').value = JSON.stringify({ orders: { '@exported': '2026-12-09', order: [
    { '@id': 1001, customer: { name: 'Ana López', email: 'ana@example.com' }, zip: '02139', items: [{ sku: 'A-1', qty: 2, name: 'Notebook' }, { sku: 'B-7', qty: 1, name: 'Pen & ink set' }], total: { '@currency': 'USD', '#text': '19.90' }, 'gift note': null },
    { '@id': 1002, customer: { name: 'Ben Ode', email: 'ben@example.com' }, zip: '10001', items: [{ sku: 'C-3', qty: 5, name: 'Sticky notes' }], total: { '@currency': 'USD', '#text': '5' }, '2nd address': 'n/a' },
  ] } }, null, 2).replace('"orderId"', '"orderId"');
  base = 'orders'; run(); ev('json2xml-example');
};
window.__json2xml = { parse, toXml, xmlName };
