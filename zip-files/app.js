// Zip files in the browser. MIT licence. Nothing is uploaded.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
const CRC_T = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(b) { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC_T[(c ^ b[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
async function deflate(data) {
  const s = new Blob([data]).stream().pipeThrough(new CompressionStream('deflate-raw'));
  return new Uint8Array(await new Response(s).arrayBuffer());
}
function dosTime(d) {
  const y = Math.max(1980, d.getFullYear());
  return { time: (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1), date: ((y - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate() };
}
// Already-compressed formats gain nothing from deflate; store them as they are.
const PACKED = /\.(zip|gz|tgz|bz2|xz|7z|rar|zst|jpe?g|png|gif|webp|avif|heic|mp3|mp4|m4a|mov|webm|mkv|ogg|opus|docx|xlsx|pptx|odt|ods|epub|pdf|woff2?)$/i;
/** entries: [{name, data: Uint8Array, mtime: Date}] -> Blob. level: 'deflate' | 'store'. */
async function makeZip(entries, level, onProgress) {
  const enc = new TextEncoder(); const parts = []; const central = []; let off = 0; let i = 0;
  for (const e of entries) {
    const name = enc.encode(e.name); const raw = e.data; const crc = crc32(raw);
    let body = raw; let method = 0;
    if (level === 'deflate' && raw.length > 64 && !PACKED.test(e.name)) { const d = await deflate(raw); if (d.length < raw.length) { body = d; method = 8; } }
    if (off + body.length > 0xfffffff0 || raw.length > 0xfffffff0) throw new Error('This ZIP would pass 4 GB, which this tool does not support. Zip fewer files at a time.');
    const t = dosTime(e.mtime || new Date());
    const h = new DataView(new ArrayBuffer(30));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, method, true);
    h.setUint16(10, t.time, true); h.setUint16(12, t.date, true); h.setUint32(14, crc, true); h.setUint32(18, body.length, true); h.setUint32(22, raw.length, true);
    h.setUint16(26, name.length, true);
    parts.push(new Uint8Array(h.buffer), name, body);
    const c = new DataView(new ArrayBuffer(46));
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(10, method, true);
    c.setUint16(12, t.time, true); c.setUint16(14, t.date, true); c.setUint32(16, crc, true); c.setUint32(20, body.length, true); c.setUint32(24, raw.length, true);
    c.setUint16(28, name.length, true); c.setUint32(42, off, true);
    central.push(new Uint8Array(c.buffer), name);
    off += 30 + name.length + body.length;
    if (onProgress) onProgress(++i, entries.length);
  }
  if (entries.length > 65535) throw new Error('More than 65,535 files: zip them in smaller batches.');
  const size = central.reduce((n, x) => n + x.length, 0);
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, entries.length, true); end.setUint16(10, entries.length, true); end.setUint32(12, size, true); end.setUint32(16, off, true);
  return new Blob([...parts, ...central, new Uint8Array(end.buffer)], { type: 'application/zip' });
}
const fmt = (n) => (n < 1024 ? n + ' B' : n < 1048576 ? (n / 1024).toFixed(1) + ' KB' : n < 1073741824 ? (n / 1048576).toFixed(1) + ' MB' : (n / 1073741824).toFixed(2) + ' GB');
let files = []; // {path, file}
function add(list) {
  const seen = new Set(files.map((f) => f.path));
  for (const f of list) {
    let p = (f.webkitRelativePath || f.name).replace(/^\/+/, '');
    if (seen.has(p)) { const m = p.match(/^(.*?)(\.[^./]*)?$/); let k = 2; while (seen.has(`${m[1]} (${k})${m[2] || ''}`)) k++; p = `${m[1]} (${k})${m[2] || ''}`; }
    seen.add(p); files.push({ path: p, file: f });
  }
  render();
}
function render() {
  const total = files.reduce((n, f) => n + f.file.size, 0);
  $('#list').innerHTML = files.slice(0, 200).map((f) => `<li>${f.path.replace(/&/g, '&amp;').replace(/</g, '&lt;')} <span class="mut">${fmt(f.file.size)}</span></li>`).join('') + (files.length > 200 ? `<li class="mut">… and ${files.length - 200} more</li>` : '');
  $('#summary').textContent = files.length ? `${files.length.toLocaleString()} file${files.length === 1 ? '' : 's'}, ${fmt(total)}` : '';
  $('#go').disabled = !files.length; $('#clear').hidden = !files.length;
}
$('#pick').onchange = (e) => { add([...e.target.files]); ev('zip-add'); };
$('#pickdir').onchange = (e) => { add([...e.target.files]); ev('zip-add-folder'); };
$('#clear').onclick = () => { files = []; render(); $('#status').textContent = ''; };
const drop = $('#drop');
drop.ondragover = (e) => { e.preventDefault(); drop.classList.add('over'); };
drop.ondragleave = () => drop.classList.remove('over');
async function walk(entry, prefix, out) {
  if (entry.isFile) { const f = await new Promise((r, j) => entry.file(r, j)); out.push(Object.defineProperty(f, 'webkitRelativePath', { value: prefix + f.name })); return; }
  const reader = entry.createReader(); let batch;
  do { batch = await new Promise((r, j) => reader.readEntries(r, j)); for (const x of batch) await walk(x, prefix + entry.name + '/', out); } while (batch.length);
}
drop.ondrop = async (e) => {
  e.preventDefault(); drop.classList.remove('over');
  const items = [...(e.dataTransfer.items || [])].map((i) => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);
  if (!items.length) { add(e.dataTransfer.files); return; }
  const out = []; for (const it of items) await walk(it, '', out); add(out); ev('zip-drop');
};
$('#go').onclick = async () => {
  const t0 = performance.now(); $('#go').disabled = true;
  try {
    const entries = [];
    for (const f of files) entries.push({ name: f.path, data: new Uint8Array(await f.file.arrayBuffer()), mtime: new Date(f.file.lastModified || Date.now()) });
    const blob = await makeZip(entries, $('#compress').checked ? 'deflate' : 'store', (i, n) => { $('#status').textContent = `Zipping ${i} of ${n}…`; });
    const raw = entries.reduce((n, e) => n + e.data.length, 0);
    let name = ($('#name').value.trim() || 'files').replace(/[\\/:*?"<>|]/g, '-'); if (!/\.zip$/i.test(name)) name += '.zip';
    const u = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = u; a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 2000);
    $('#status').textContent = `${name}: ${files.length} files, ${fmt(raw)} → ${fmt(blob.size)}. Took ${((performance.now() - t0) / 1000).toFixed(1)} s.`;
    ev('zip-create');
  } catch (err) { $('#status').textContent = 'Could not make the ZIP: ' + err.message; }
  $('#go').disabled = false;
};
render();
if (typeof window !== 'undefined') window.__zip = { makeZip, crc32 };
