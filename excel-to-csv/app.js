// Excel (.xlsx) to CSV. MIT licence. Runs entirely in the browser; uses ../csv-merge-dedupe/xlsx.js.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
const CRC_T = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(b) { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC_T[(c ^ b[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
function zipStore(entries) {
  const enc = new TextEncoder(); const parts = []; const central = []; let off = 0;
  for (const e of entries) {
    const name = enc.encode(e.name); const data = e.data; const crc = crc32(data);
    const h = new DataView(new ArrayBuffer(30));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(12, 0x21, true); h.setUint32(14, crc, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true); h.setUint16(26, name.length, true);
    parts.push(new Uint8Array(h.buffer), name, data);
    const c = new DataView(new ArrayBuffer(46));
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(14, 0x21, true); c.setUint32(16, crc, true); c.setUint32(20, data.length, true); c.setUint32(24, data.length, true); c.setUint16(28, name.length, true); c.setUint32(42, off, true);
    central.push(new Uint8Array(c.buffer), name); off += 30 + name.length + data.length;
  }
  const size = central.reduce((n, x) => n + x.length, 0); const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, entries.length, true); end.setUint16(10, entries.length, true); end.setUint32(12, size, true); end.setUint32(16, off, true);
  return new Blob([...parts, ...central, new Uint8Array(end.buffer)], { type: 'application/zip' });
}
function toCsv(grid, d, trimTop) {
  let g = grid;
  if (trimTop) { let k = 0; while (k < g.length && g[k].every((c) => c === '')) k++; g = g.slice(k); }
  const q = (v) => { v = String(v); return v.includes(d) || /["\r\n]/.test(v) || /^\s|\s$/.test(v) ? `"${v.replace(/"/g, '""')}"` : v; };
  return g.map((r) => r.map(q).join(d)).join('\r\n') + (g.length ? '\r\n' : '');
}
let book = null; let base = 'workbook';
const opts = () => ({ d: $('#delim').value === 'tab' ? '\t' : $('#delim').value, bom: $('#bom').checked, trim: $('#trim').checked });
const encode = (text, bom) => new TextEncoder().encode((bom ? '﻿' : '') + text);
const safe = (s) => s.replace(/[\\/:*?"<>|]/g, '-');
function save(name, blob) { const u = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = u; a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 2000); }
function render() {
  const o = opts(); const ext = o.d === '\t' ? 'tsv' : 'csv';
  $('#sheets').innerHTML = book.map((s, i) => `<li><b>${s.sheet.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</b> <span class="mut">${s.grid.length.toLocaleString()} rows × ${(s.grid[0] || []).length} columns</span> <button class="link one" data-i="${i}">Download .${ext}</button></li>`).join('');
  const first = book[0];
  $('#preview').value = first ? toCsv(first.grid.slice(0, 30), o.d, o.trim) : '';
  $('#all').hidden = book.length < 2; $('#out').hidden = false;
  $('#status').textContent = book.length ? '' : 'No sheets with data found.';
}
async function open(file) {
  $('#status').textContent = 'Reading…'; const t0 = performance.now();
  try {
    book = await window.readXlsx(await file.arrayBuffer(), { raw: true });
    base = file.name.replace(/\.[^.]+$/, '') || 'workbook';
    render(); $('#status').textContent = `${book.length} sheet${book.length === 1 ? '' : 's'} read in ${Math.round(performance.now() - t0)} ms.`; ev('xl2csv-open');
  } catch (err) { $('#out').hidden = true; $('#status').textContent = 'Could not read this file: ' + err.message; }
}
$('#pick').onchange = (e) => { if (e.target.files[0]) open(e.target.files[0]); };
const drop = $('#drop');
drop.ondragover = (e) => { e.preventDefault(); drop.classList.add('over'); };
drop.ondragleave = () => drop.classList.remove('over');
drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove('over'); if (e.dataTransfer.files[0]) open(e.dataTransfer.files[0]); };
for (const id of ['#delim', '#bom', '#trim']) $(id).onchange = () => book && render();
$('#sheets').onclick = (e) => {
  const b = e.target.closest('.one'); if (!b) return; const s = book[+b.dataset.i]; const o = opts(); const ext = o.d === '\t' ? 'tsv' : 'csv';
  save(book.length === 1 ? `${safe(base)}.${ext}` : `${safe(base)} - ${safe(s.sheet)}.${ext}`, new Blob([encode(toCsv(s.grid, o.d, o.trim), o.bom)], { type: 'text/csv' })); ev('xl2csv-download');
};
$('#all').onclick = () => {
  const o = opts(); const ext = o.d === '\t' ? 'tsv' : 'csv'; const used = new Set();
  const entries = book.map((s) => { let n = `${safe(s.sheet)}.${ext}`; let k = 2; while (used.has(n.toLowerCase())) n = `${safe(s.sheet)} (${k++}).${ext}`; used.add(n.toLowerCase()); return { name: n, data: encode(toCsv(s.grid, o.d, o.trim), o.bom) }; });
  save(`${safe(base)}.zip`, zipStore(entries)); ev('xl2csv-download-all');
};
$('#ex').onclick = async () => { const r = await fetch('/samples/excel/sales-north.xlsx'); open(new File([await r.blob()], 'sales-north.xlsx')); ev('xl2csv-example'); };
window.__xl2csv = { toCsv };
