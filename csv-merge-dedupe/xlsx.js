// Minimal .xlsx reader for the browser: no libraries. Unzips with the built-in
// DecompressionStream('deflate-raw') and reads shared/inline strings, numbers,
// booleans and dates. MIT licence (see LICENSE). Exposes window.readXlsx.
(() => {
  const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };
  const decode = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|amp|lt|gt|quot|apos);/gi, (m, e) => (e[0] === '#' ? String.fromCodePoint(e[1].toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10)) : ENT[e.toLowerCase()] ?? m));
  const attr = (tag, name) => { const m = tag.match(new RegExp(`\\s${name}="([^"]*)"`)); return m ? decode(m[1]) : undefined; };
  const texts = (xml) => [...xml.matchAll(/<(?:\w+:)?t(?:\s[^>]*)?>([\s\S]*?)<\/(?:\w+:)?t>/g)].map((m) => decode(m[1])).join('');
  const utf8 = new TextDecoder();

  const isZip = (u8) => u8.length > 3 && u8[0] === 0x50 && u8[1] === 0x4b && u8[2] === 0x03 && u8[3] === 0x04;

  async function inflate(bytes) {
    const ds = new DecompressionStream('deflate-raw');
    const out = new Response(new Blob([bytes]).stream().pipeThrough(ds));
    return new Uint8Array(await out.arrayBuffer());
  }

  // Read the zip central directory; returns name -> async () => Uint8Array.
  function unzip(u8) {
    const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    let eocd = -1;
    for (let i = u8.length - 22; i >= Math.max(0, u8.length - 65557); i--) if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    if (eocd < 0) throw new Error('not a valid .xlsx (zip) file');
    const n = dv.getUint16(eocd + 10, true);
    let p = dv.getUint32(eocd + 16, true);
    const files = {};
    for (let k = 0; k < n; k++) {
      if (dv.getUint32(p, true) !== 0x02014b50) break;
      const method = dv.getUint16(p + 10, true), csize = dv.getUint32(p + 20, true);
      const nlen = dv.getUint16(p + 28, true), xlen = dv.getUint16(p + 30, true), clen = dv.getUint16(p + 32, true);
      const local = dv.getUint32(p + 42, true);
      const name = utf8.decode(u8.subarray(p + 46, p + 46 + nlen));
      const start = local + 30 + dv.getUint16(local + 26, true) + dv.getUint16(local + 28, true);
      const data = u8.subarray(start, start + csize);
      files[name] = async () => utf8.decode(method === 0 ? data : await inflate(data));
      p += 46 + nlen + xlen + clen;
    }
    return files;
  }

  const colIndex = (ref) => { let n = 0; for (const ch of (/^[A-Z]+/i.exec(ref)?.[0] ?? '').toUpperCase()) n = n * 26 + ch.charCodeAt(0) - 64; return n - 1; };
  const DATE_IDS = new Set([14, 15, 16, 17, 18, 19, 20, 21, 22, 27, 30, 36, 45, 46, 47, 50, 57]);
  function dateStyles(xml) {
    if (!xml) return [];
    const custom = new Map();
    for (const m of xml.matchAll(/<numFmt\b[^>]*>/g)) {
      const code = (attr(m[0], 'formatCode') ?? '').replace(/"[^"]*"|\[[^\]]*\]|\\./g, '').toLowerCase();
      custom.set(Number(attr(m[0], 'numFmtId')), /[dy]/.test(code) || /h.*m|m.*s/.test(code));
    }
    const xfs = /<cellXfs\b[^>]*>([\s\S]*?)<\/cellXfs>/.exec(xml)?.[1] ?? '';
    return [...xfs.matchAll(/<xf\b[^>]*>/g)].map((m) => { const id = Number(attr(m[0], 'numFmtId') ?? 0); return DATE_IDS.has(id) || custom.get(id) === true; });
  }
  function serialToIso(v, d1904) {
    const d = new Date(Date.UTC(1899, 11, 30) + Math.round((v + (d1904 ? 1462 : 0)) * 86400000));
    if (Number.isNaN(d.getTime())) return String(v);
    const iso = d.toISOString();
    if (v < 1) return iso.slice(11, 19);
    return Number.isInteger(v) || iso.slice(11, 19) === '00:00:00' ? iso.slice(0, 10) : iso.slice(0, 19).replace('T', ' ');
  }
  const numStr = (n) => (Number.isInteger(n) ? String(n) : String(Number(n.toPrecision(15))));

  // Returns [{ sheet, head, ids, rows }] for every visible sheet that has data.
  // opts.typed (with raw): number cells come back as JS numbers and TRUE/FALSE as booleans; text cells stay strings.
  // opts.raw: return every sheet as {sheet, grid} (rows of cells, empty rows kept between filled ones), no header guessing.
  async function readXlsx(buf, opts = {}) {
    const u8 = new Uint8Array(buf);
    if (!isZip(u8)) throw new Error('old .xls files are not supported: save as .xlsx or CSV');
    const files = unzip(u8);
    const get = async (n) => (files[n] ? files[n]() : '');
    const wb = await get('xl/workbook.xml');
    if (!wb) throw new Error('not an Excel workbook');
    const d1904 = /date1904="(1|true)"/.test(wb);
    const rels = await get('xl/_rels/workbook.xml.rels');
    const relMap = new Map([...rels.matchAll(/<Relationship\b[^>]*>/g)].map((m) => [attr(m[0], 'Id'), attr(m[0], 'Target')]));
    const sheets = [...wb.matchAll(/<sheet\b[^>]*>/g)].map((m, i) => {
      let t = relMap.get(attr(m[0], 'r:id')) ?? `worksheets/sheet${i + 1}.xml`;
      t = t.startsWith('/') ? t.slice(1) : `xl/${t}`.replace(/\/\.\//g, '/');
      return { name: attr(m[0], 'name'), path: t, hidden: /state="(hidden|veryHidden)"/.test(m[0]) };
    }).filter((s) => !s.hidden);
    const ss = await get('xl/sharedStrings.xml');
    const shared = [...ss.matchAll(/<si\b[^>]*>([\s\S]*?)<\/si>/g)].map((m) => texts(m[1].replace(/<rPh\b[\s\S]*?<\/rPh>/g, '')));
    const isDate = dateStyles(await get('xl/styles.xml'));
    const out = [];
    for (const s of sheets) {
      const xml = await get(s.path);
      const grid = [];
      for (const rm of xml.matchAll(/<row\b([^>]*?)(?:\/>|>([\s\S]*?)<\/row>)/g)) {
        const cells = []; let next = 0;
        for (const cm of (rm[2] ?? '').matchAll(/<c\b([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)) {
          const tag = `<c ${cm[1]}>`, body = cm[2] ?? '';
          const ref = attr(tag, 'r'), idx = ref ? colIndex(ref) : next; next = idx + 1;
          const t = attr(tag, 't'), si = Number(attr(tag, 's') ?? 0);
          const v = /<v>([\s\S]*?)<\/v>/.exec(body)?.[1];
          let val = '';
          if (t === 's') val = shared[Number(v)] ?? '';
          else if (t === 'inlineStr') val = texts(body);
          else if (t === 'b') val = opts.typed ? v === '1' : (v === '1' ? 'TRUE' : 'FALSE');
          else if (t === 'str' || t === 'e') val = v != null ? decode(v) : '';
          else if (v != null && v !== '') { const n = Number(v); val = Number.isFinite(n) ? (isDate[si] ? serialToIso(n, d1904) : opts.typed ? Number(numStr(n)) : numStr(n)) : decode(v); }
          cells[idx] = val;
        }
        grid[Number(attr(`<row ${rm[1]}>`, 'r') ?? grid.length + 1) - 1] = cells;
      }
      const ne = (c) => c !== '' && c != null;
      if (opts.raw) {
        let last = grid.length; while (last > 0 && !(grid[last - 1] && grid[last - 1].some(ne))) last--;
        const g = Array.from({ length: last }, (_, i) => grid[i] || []);
        const w = Math.max(0, ...g.map((r) => { let x = 0; r.forEach((c, i) => { if (ne(c)) x = i + 1; }); return x; }));
        out.push({ sheet: s.name, grid: g.map((r) => Array.from({ length: w }, (_, i) => r[i] ?? '')) });
        continue;
      }
      let filled = grid.filter((r) => r && r.some(ne));
      if (!filled.length) continue;
      const width = Math.max(...filled.map((r) => { let w = 0; r.forEach((c, i) => { if (ne(c)) w = i + 1; }); return w; }));
      if (width > 2) { let k = 0; while (k < filled.length - 1 && filled[k].filter(ne).length === 1) k++; filled = filled.slice(k); }
      const seen = new Map(); const ids = []; // ids: a heading, the nth repeat of one, or a column without a heading
      const names = Array.from({ length: width }, (_, i) => String(filled[0][i] ?? '').trim());
      const taken = new Set(names.map((h, i) => h || `column${i + 1}`)); const used = new Set();
      const head = names.map((h, i) => {
        const base = h || `column${i + 1}`; const n = h ? (seen.get(h) ?? 0) + 1 : 1; if (h) seen.set(h, n);
        ids.push({ kind: h ? (n === 1 ? 'name' : 'repeat') : 'none', base, n });
        if (!used.has(base)) { used.add(base); return base; }
        let x = 2; while (taken.has(`${base}_${x}`)) x++;
        taken.add(`${base}_${x}`); return `${base}_${x}`;
      });
      const rows = filled.slice(1).map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ''])));
      if (rows.length) out.push({ sheet: s.name, head, ids, rows });
    }
    return out;
  }
  window.readXlsx = readXlsx;
})();
