// XML to JSON in the browser. MIT licence. No libraries: the browser's DOMParser.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let sent = false;
const kids = (el) => [...el.children];
const ownText = (el) => [...el.childNodes].filter((n) => n.nodeType === 3 || n.nodeType === 4).map((n) => n.nodeValue).join('');
function parseXml(text) {
  const doc = new DOMParser().parseFromString(text.replace(/^﻿/, ''), 'application/xml');
  const err = doc.getElementsByTagName('parsererror')[0];
  if (err) throw new Error(err.textContent.replace(/\s+/g, ' ').replace(/^.*?error[^:]*:\s*/i, '').replace(/Below is a rendering.*$/i, '').trim().slice(0, 300));
  return doc;
}
// Value typing: only when asked, and only for values that round-trip exactly (02139 and long IDs stay strings).
function typed(v, o) {
  if (!o.types) return v;
  if (/^-?(0|[1-9]\d{0,14})(\.\d+)?$/.test(v) && String(Number(v)) === v) return Number(v);
  if (v === 'true') return true; if (v === 'false') return false;
  return v;
}
// o: {attrPrefix, textKey, arrays: 'auto'|'always', trim, types, ns}
function toJson(el, o, path = '') {
  const name = (n) => (o.ns ? n : n.replace(/^[^:]+:/, ''));
  const obj = {};
  for (const a of el.attributes) { if (!o.ns && /^xmlns(:|$)/.test(a.name)) continue; obj[o.attrPrefix + name(a.name)] = typed(a.value, o); }
  const ch = kids(el);
  let t = ownText(el); if (o.trim) t = t.trim();
  if (!ch.length) {
    if (!Object.keys(obj).length) return t === '' ? (o.empty === 'null' ? null : '') : typed(t, o);
    if (t !== '') obj[o.textKey] = typed(t, o);
    return obj;
  }
  if (t.trim() !== '') obj[o.textKey] = typed(t, o);
  for (const c of ch) {
    const k = name(c.tagName); const p = `${path}/${k}`; const v = toJson(c, o, p);
    if (k in obj) { if (!Array.isArray(obj[k]) || !obj.__arr?.has(k)) { obj[k] = [obj[k]]; (obj.__arr ||= new Set()).add(k); } obj[k].push(v); }
    else if (o.arrays === 'always' || (o.arrays === 'auto' && o.multi?.has(p))) { obj[k] = [v]; (obj.__arr ||= new Set()).add(k); }
    else obj[k] = v;
  }
  delete obj.__arr;
  return obj;
}
function convert(text, o) {
  const doc = parseXml(text);
  const root = doc.documentElement;
  if (o.arrays === 'auto') {
    // A tag that repeats under any parent becomes an array everywhere at that path, so every record has the same shape.
    o = { ...o, multi: new Set() };
    const scan = (el, path) => { const c = new Map(); for (const k of kids(el)) { const n = o.ns ? k.tagName : k.tagName.replace(/^[^:]+:/, ''); c.set(n, (c.get(n) || 0) + 1); scan(k, `${path}/${n}`); } for (const [n, x] of c) if (x > 1) o.multi.add(`${path}/${n}`); };
    scan(root, '');
  }
  const rootName = o.ns ? root.tagName : root.tagName.replace(/^[^:]+:/, '');
  const data = o.keepRoot ? { [rootName]: toJson(root, o) } : toJson(root, o);
  return JSON.stringify(data, null, o.pretty ? 2 : 0);
}
const opts = () => ({ attrPrefix: $('#attr').value, textKey: '#text', arrays: $('#arrays').value, trim: true, types: $('#types').checked, ns: $('#ns').checked, keepRoot: $('#root').checked, pretty: $('#pretty').checked, empty: $('#empty').value });
let last = '', base = 'data';
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
function run() {
  const text = $('#in').value;
  if (!text.trim()) { $('#out').value = ''; $('#status').textContent = ''; return; }
  const t0 = performance.now();
  try { last = convert(text, opts()); } catch (e) { last = ''; $('#out').value = ''; $('#status').innerHTML = `<span class="warn">This isn't valid XML: ${esc(e.message)}</span>`; $('#dl').disabled = $('#copy').disabled = true; return; }
  $('#out').value = last.length > 2e6 ? last.slice(0, 2e6) + '\n… (preview cut at 2 MB; Download has everything)' : last;
  $('#status').textContent = `Converted ${(text.length / 1024).toFixed(1)} KB of XML in ${Math.round(performance.now() - t0)} ms.`;
  $('#dl').disabled = $('#copy').disabled = false;
  if (!sent) { sent = true; ev('xml2json-convert'); }
}
for (const id of ['#attr', '#arrays', '#types', '#ns', '#root', '#pretty', '#empty']) $(id).onchange = run;
let timer; $('#in').oninput = () => { clearTimeout(timer); timer = setTimeout(run, 300); };
$('#file').onchange = async (e) => { const f = e.target.files[0]; if (!f) return; base = f.name.replace(/\.[^.]+$/, '') || 'data'; $('#in').value = await f.text(); run(); ev('xml2json-file'); };
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText(last); $('#status').textContent = 'Copied.'; } catch { $('#out').select(); } ev('xml2json-copy'); };
$('#dl').onclick = () => { const u = URL.createObjectURL(new Blob([last], { type: 'application/json' })); const a = document.createElement('a'); a.href = u; a.download = `${base}.json`; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); ev('xml2json-download'); };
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
    <gift/>
  </order>
</orders>`;
  base = 'orders'; run(); ev('xml2json-example');
};
window.__xml2json = { convert, parseXml };
