// Unzip files in the browser. MIT licence. Nothing is uploaded.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
const CRC_T = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(b) { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC_T[(c ^ b[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
const fmt = (n) => (n < 1024 ? n + ' B' : n < 1048576 ? (n / 1024).toFixed(1) + ' KB' : n < 1073741824 ? (n / 1048576).toFixed(1) + ' MB' : (n / 1073741824).toFixed(2) + ' GB');
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
const utf8 = new TextDecoder('utf-8', { fatal: true });
const legacy = new TextDecoder('windows-1252');
function decodeName(bytes, flagUtf8) { if (flagUtf8) return new TextDecoder().decode(bytes); try { return utf8.decode(bytes); } catch { return legacy.decode(bytes); } }

/** Read the central directory. Returns [{name, dir, size, csize, method, crc, date, encrypted, offset}]. */
function listZip(u8) {
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  let eocd = -1;
  for (let i = u8.length - 22; i >= Math.max(0, u8.length - 65557); i--) if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  if (eocd < 0) throw new Error("This doesn't look like a ZIP file (no ZIP directory found at its end). It may be cut off or another format.");
  let n = dv.getUint16(eocd + 10, true); let p = dv.getUint32(eocd + 16, true);
  if (n === 0xffff || p === 0xffffffff) {
    const loc = eocd - 20;
    if (loc >= 0 && dv.getUint32(loc, true) === 0x07064b50) {
      const z = Number(dv.getBigUint64(loc + 8, true));
      if (dv.getUint32(z, true) === 0x06064b50) { n = Number(dv.getBigUint64(z + 32, true)); p = Number(dv.getBigUint64(z + 48, true)); }
    }
  }
  const out = [];
  for (let k = 0; k < n; k++) {
    if (p + 46 > u8.length || dv.getUint32(p, true) !== 0x02014b50) break;
    const flags = dv.getUint16(p + 8, true), method = dv.getUint16(p + 10, true);
    const time = dv.getUint16(p + 12, true), date = dv.getUint16(p + 14, true), crc = dv.getUint32(p + 16, true);
    let csize = dv.getUint32(p + 20, true), size = dv.getUint32(p + 24, true);
    const nlen = dv.getUint16(p + 28, true), xlen = dv.getUint16(p + 30, true), clen = dv.getUint16(p + 32, true);
    let offset = dv.getUint32(p + 42, true);
    const name = decodeName(u8.subarray(p + 46, p + 46 + nlen), flags & 0x800);
    // ZIP64 extra field holds the real sizes/offset when the 32-bit ones are 0xffffffff.
    let x = p + 46 + nlen; const xend = x + xlen;
    while (x + 4 <= xend) {
      const id = dv.getUint16(x, true), len = dv.getUint16(x + 2, true); let q = x + 4;
      if (id === 0x0001) {
        if (size === 0xffffffff) { size = Number(dv.getBigUint64(q, true)); q += 8; }
        if (csize === 0xffffffff) { csize = Number(dv.getBigUint64(q, true)); q += 8; }
        if (offset === 0xffffffff) { offset = Number(dv.getBigUint64(q, true)); }
      }
      x += 4 + len;
    }
    const d = new Date((date >> 9) + 1980, ((date >> 5) & 15) - 1, date & 31, time >> 11, (time >> 5) & 63, (time & 31) * 2);
    out.push({ name, dir: name.endsWith('/'), size, csize, method, crc, date: d, encrypted: !!(flags & 1), offset });
    p += 46 + nlen + xlen + clen;
  }
  return out;
}
async function extract(u8, e) {
  if (e.encrypted) throw new Error(`${e.name} is password-protected, which this tool can't open.`);
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  if (dv.getUint32(e.offset, true) !== 0x04034b50) throw new Error(`${e.name}: damaged entry.`);
  const start = e.offset + 30 + dv.getUint16(e.offset + 26, true) + dv.getUint16(e.offset + 28, true);
  const data = u8.subarray(start, start + e.csize);
  let out;
  if (e.method === 0) out = data;
  else if (e.method === 8) out = new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
  else throw new Error(`${e.name} uses compression method ${e.method} (${e.method === 14 ? 'LZMA' : e.method === 12 ? 'bzip2' : e.method === 93 ? 'Zstandard' : 'unsupported'}), which browsers can't unpack. Use 7-Zip or your system's unzip.`);
  if (crc32(out) !== e.crc) throw new Error(`${e.name}: checksum doesn't match, the file is damaged.`);
  return out;
}
const safePath = (name) => name.split(/[\\/]+/).filter((s) => s && s !== '.' && s !== '..').map((s) => s.replace(/[<>:"|?*\x00-\x1f]/g, '_'));
let zip = null; let entries = []; let zipName = '';
function save(name, bytes) {
  const u = URL.createObjectURL(new Blob([bytes])); const a = document.createElement('a'); a.href = u; a.download = name.split('/').pop(); document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 2000);
}
function render() {
  const files = entries.filter((e) => !e.dir);
  const total = files.reduce((n, e) => n + e.size, 0);
  $('#summary').textContent = `${zipName}: ${files.length.toLocaleString()} file${files.length === 1 ? '' : 's'}, ${fmt(total)} unpacked`;
  $('#rows').innerHTML = files.slice(0, 1000).map((e, i) => `<tr><td><input type="checkbox" class="sel" data-i="${entries.indexOf(e)}" checked></td><td>${esc(e.name)}${e.encrypted ? ' <span class="mut">(password)</span>' : ''}</td><td class="mut">${fmt(e.size)}</td><td class="mut">${e.date.toLocaleDateString()}</td><td><button class="link dl" data-i="${entries.indexOf(e)}">Save</button></td></tr>`).join('') + (files.length > 1000 ? `<tr><td></td><td class="mut" colspan="4">… and ${files.length - 1000} more (included in Save all)</td></tr>` : '');
  $('#out').hidden = false;
  $('#savedir').hidden = !window.showDirectoryPicker;
}
async function open(file) {
  $('#status').textContent = 'Reading…';
  try {
    zip = new Uint8Array(await file.arrayBuffer()); zipName = file.name;
    entries = listZip(zip); render();
    $('#status').textContent = ''; ev('unzip-open');
  } catch (err) { $('#out').hidden = true; $('#status').textContent = err.message; }
}
$('#pick').onchange = (e) => { if (e.target.files[0]) open(e.target.files[0]); };
const drop = $('#drop');
drop.ondragover = (e) => { e.preventDefault(); drop.classList.add('over'); };
drop.ondragleave = () => drop.classList.remove('over');
drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove('over'); if (e.dataTransfer.files[0]) open(e.dataTransfer.files[0]); };
$('#rows').onclick = async (e) => {
  const b = e.target.closest('.dl'); if (!b) return;
  const en = entries[+b.dataset.i];
  try { save(en.name, await extract(zip, en)); ev('unzip-save-one'); } catch (err) { $('#status').textContent = err.message; }
};
$('#all').onchange = (e) => { for (const c of document.querySelectorAll('.sel')) c.checked = e.target.checked; };
const chosen = () => { const off = new Set([...document.querySelectorAll('.sel')].filter((c) => !c.checked).map((c) => +c.dataset.i)); return entries.filter((e, i) => !e.dir && !off.has(i)); };
$('#savedir').onclick = async () => {
  let root; try { root = await window.showDirectoryPicker({ mode: 'readwrite' }); } catch { return; }
  const list = chosen(); let ok = 0; const bad = [];
  for (const e of list) {
    try {
      const parts = safePath(e.name); if (!parts.length) continue;
      let d = root; for (const s of parts.slice(0, -1)) d = await d.getDirectoryHandle(s, { create: true });
      const w = await (await d.getFileHandle(parts[parts.length - 1], { create: true })).createWritable();
      await w.write(await extract(zip, e)); await w.close(); ok++;
      $('#status').textContent = `Saved ${ok} of ${list.length}…`;
    } catch (err) { bad.push(err.message); }
  }
  $('#status').textContent = `Saved ${ok} of ${list.length} files with their folders.` + (bad.length ? ` Skipped ${bad.length}: ${bad.slice(0, 3).join(' ')}` : '');
  ev('unzip-save-folder');
};
$('#saveeach').onclick = async () => {
  const list = chosen();
  if (list.length > 20 && !confirm(`Your browser will save ${list.length} separate downloads and may ask to allow multiple downloads. Continue?`)) return;
  let ok = 0; const bad = [];
  for (const e of list) { try { save(e.name, await extract(zip, e)); ok++; await new Promise((r) => setTimeout(r, 150)); } catch (err) { bad.push(err.message); } }
  $('#status').textContent = `Saved ${ok} of ${list.length} files to your downloads.` + (bad.length ? ` Skipped ${bad.length}: ${bad.slice(0, 3).join(' ')}` : '');
  ev('unzip-save-each');
};
if (typeof window !== 'undefined') window.__unzip = { listZip, extract, safePath };
