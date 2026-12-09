// JSON to CSV. MIT licence. Runs entirely in the browser.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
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
/** Parse JSON, or JSON Lines when the whole text isn't one value. */
function parse(text) {
  const t = protectBigNumbers(text.replace(/^﻿/, '').trim());
  if (!t) return undefined;
  try { return JSON.parse(t); } catch (e) {
    const lines = t.split(/\r?\n/).filter((l) => l.trim());
    if (lines.length > 1) { try { return lines.map((l) => JSON.parse(l)); } catch { /* fall through */ } }
    throw new Error('Not valid JSON: ' + e.message);
  }
}
/** Every array of objects in the document, with its path, largest first. */
function findLists(j) {
  const out = [];
  const walk = (v, path, depth) => {
    if (depth > 6 || v === null || typeof v !== 'object') return;
    if (Array.isArray(v)) {
      if (v.length && v.some((x) => x && typeof x === 'object' && !Array.isArray(x))) out.push({ path, n: v.length });
      if (v[0] && typeof v[0] === 'object') walk(v[0], path + '[]', depth + 1);
      return;
    }
    for (const [k, x] of Object.entries(v)) walk(x, path ? `${path}.${k}` : k, depth + 1);
  };
  walk(j, '', 0);
  return out.filter((l) => !l.path.includes('[]')).sort((a, b) => b.n - a.n);
}
const at = (j, path) => (path ? path.split('.').reduce((o, k) => (o == null ? o : o[k]), j) : j);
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
let doc; let last = '';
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
      const lists = findLists(doc);
      $('#path').innerHTML = (Array.isArray(doc) ? '' : '<option value="">(whole document, one row)</option>') + lists.map((l) => `<option value="${l.path}">${l.path || '(top level)'}: ${l.n.toLocaleString()} items</option>`).join('');
      if (lists.length) $('#path').value = lists[0].path;
      $('#pathrow').hidden = !lists.length || (lists.length === 1 && lists[0].path === '');
    }
    const path = $('#path').value;
    const af = arrayFields(doc, path); const cur = $('#unwind').value;
    $('#unwind').innerHTML = '<option value="">(no, keep one row per item)</option>' + af.map((k) => `<option>${k}</option>`).join('');
    $('#unwind').value = af.includes(cur) ? cur : ''; $('#unwindrow').hidden = !af.length;
    const o = { path, unwind: $('#unwind').value, arrays: $('#arrays').value, sep: '.', join: '; ' };
    const r = toRows(doc, o);
    const d = $('#delim').value === 'tab' ? '\t' : $('#delim').value;
    last = csv(r.head, r.rows, d);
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
$('#ex').onclick = async () => { const r = await fetch('/samples/json/orders-api.json'); $('#in').value = await r.text(); run(true); ev('json2csv-example'); };
window.__json2csv = { protectBigNumbers, parse, findLists, toRows, csv };
