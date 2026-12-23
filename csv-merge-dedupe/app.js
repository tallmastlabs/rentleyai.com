// Rentley CSV merge and dedupe. Runs entirely in the browser: files are read with
// the File API and never sent anywhere. MIT licensed (see LICENSE in this folder).
'use strict';

const $ = (s) => document.querySelector(s);
const ev = (path) => { try { window.goatcounter && window.goatcounter.count({ path, title: path, event: true }); } catch (e) {} };
const BIG_ROWS = 500000;

// ---------- parsing ----------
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
  // What each column is, for matching it with other files: a heading, the nth repeat of one, or a column without a heading.
  const times = new Map();
  const ids = head.map((h, i) => {
    const base = (rows[0][i] ?? '').trim(); if (!base) return { kind: 'none', base: `column${i + 1}`, n: 1 };
    const n = (times.get(base) || 0) + 1; times.set(base, n); return { kind: n === 1 ? 'name' : 'repeat', base, n };
  });
  return { head, rows: rows.slice(1).map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? '']))), delimiter: d, openLine: q ? openLine : 0, wide, ids };
}

function flatten(obj, prefix = '', out = {}, depth = 0) {
  for (const [k, v] of Object.entries(obj ?? {})) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v) && depth < 5 && Object.keys(v).length) flatten(v, key, out, depth + 1);
    else if (Array.isArray(v)) out[key] = v.every((x) => x == null || typeof x !== 'object') ? v.join(', ') : JSON.stringify(v);
    else out[key] = v == null ? '' : v;
  }
  return out;
}

/** A long id such as 9007199254740993 is rounded when read as a number: keep its own digits, as text. */
const exact = (k, v, ctx) => (typeof v === 'number' && !Number.isSafeInteger(v) && /^-?\d+$/.test(ctx?.source || '') ? ctx.source : v);
function parseFile(name, text) {
  const t = text.replace(/^﻿/, '').trimStart();
  if (/\.jsonl?$/i.test(name) || t.startsWith('[') || t.startsWith('{')) {
    let items;
    if (t.startsWith('[')) items = JSON.parse(t, exact);
    else {
      try { const j = JSON.parse(t, exact); const lists = j && typeof j === 'object' ? Object.values(j).filter((v) => Array.isArray(v) && v.length && v.every((x) => x && typeof x === 'object')) : [];
        items = Array.isArray(j?.items) ? j.items : Array.isArray(j?.data) ? j.data : lists.length === 1 ? lists[0] : [j]; }
      catch { items = t.split(/\r?\n/).filter((l) => l.trim()).map((l) => JSON.parse(l, exact)); }
    }
    const rows = items.map((x) => (x && typeof x === 'object' ? flatten(x) : { value: x }));
    const head = []; const hs = new Set();
    for (const r of rows) for (const k of Object.keys(r)) if (!hs.has(k)) { hs.add(k); head.push(k); }
    return { head, rows, kind: 'JSON' };
  }
  const p = parseCsv(text, /\.tsv$/i.test(name) ? '\t' : '');
  return { head: p.head, rows: p.rows, openLine: p.openLine, wide: p.wide, ids: p.ids, kind: p.delimiter === '\t' ? 'TSV' : p.delimiter === ',' ? 'CSV' : `CSV (${p.delimiter})` };
}

// ---------- normalising ----------
function normalizeUrl(u) {
  try {
    const x = new URL(u.trim());
    x.hash = '';
    x.hostname = x.hostname.toLowerCase().replace(/^www\./, '');
    for (const k of [...x.searchParams.keys()]) if (/^(utm_|fbclid$|gclid$|mc_|ref$)/i.test(k)) x.searchParams.delete(k);
    x.searchParams.sort();
    return x.toString().replace(/^http:/, 'https:').replace(/\/$/, '');
  } catch { return u; }
}
const headerKey = (h) => h.trim().toLowerCase().replace(/[\s_\-.]+/g, '');

function norm(v, o) {
  let s = v == null ? '' : String(v);
  if (o.trim) s = s.trim().replace(/\s+/g, ' ');
  if (o.ignoreCase) s = s.toLowerCase();
  if (o.urls && /^https?:\/\//i.test(s)) s = normalizeUrl(s);
  if (o.digits && /\d/.test(s) && /^[\d\s()+\-.]+$/.test(s)) s = s.replace(/\D/g, '');
  return s;
}


// ---------- fuzzy matching ----------
function lev(a, b, max) {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i]; let rowMin = i;
    for (let j = 1; j <= b.length; j++) {
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (cur[j] < rowMin) rowMin = cur[j];
    }
    if (rowMin > max) return max + 1;
    prev = cur;
  }
  return prev[b.length];
}
const digitsOf = (s) => s.replace(/[^\d\u0001]/g, '');
const numbersOf = (s) => s.split('\u0001').map((c) => (c.match(/\d+/g) || []).join(' ')).join('\u0001');
/** Near match: numbers must be identical (so ID 10041 never matches 10042), the rest within the edit budget. */
const similar = (a, b, t, sorted = false) => {
  // With the words sorted, 234-10001 and 1000-1234 have the same digits in a row: compare number by number there.
  if (sorted ? numbersOf(a) !== numbersOf(b) : digitsOf(a) !== digitsOf(b)) return false;
  const size = (s) => s.replace(/\u0001+/g, ' ').trim().length; // empty columns don't add to the budget
  const m = Math.max(size(a), size(b)); if (!m) return true; if (Math.min(size(a), size(b)) < 4) return false;
  const max = Math.floor(m * (1 - t)); return lev(a, b, max) <= max;
};
// Word order inside a column doesn't matter; which column a word is in does.
const tokenSort = (s) => s.split('\u0001').map((c) => c.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim().split(' ').sort().join(' ')).join('\u0001');
/**
 * Groups near-identical keys without chaining: a key joins a group only if it is similar to that
 * group's first key. Candidates come from neighbours in three sorted orders (as-is, word-sorted, reversed).
 * Returns Map key -> representative key.
 */
function fuzzyGroups(keys, threshold, window = 8) {
  const n = keys.length;
  const ts = keys.map(tokenSort);
  const cand = Array.from({ length: n }, () => new Set());
  const views = [(i) => keys[i], (i) => ts[i], (i) => [...keys[i]].reverse().join('')];
  for (const view of views) {
    const sorted = Array.from({ length: n }, (_, i) => [view(i).slice(0, 200), i]).sort((x, y) => (x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : 0));
    for (let i = 0; i < n; i++) for (let j = Math.max(0, i - window); j <= Math.min(n - 1, i + window); j++) if (j !== i) cand[sorted[i][1]].add(sorted[j][1]);
  }
  const rep = new Array(n);
  for (let i = 0; i < n; i++) { // keys are in first-seen order
    rep[i] = i;
    for (const j of cand[i]) {
      if (j >= i || rep[j] !== j) continue; // only earlier group leaders
      if (similar(keys[i], keys[j], threshold) || similar(ts[i], ts[j], threshold, true)) { rep[i] = j; break; }
    }
  }
  return new Map(keys.map((k, i) => [k, keys[rep[i]]]));
}

// ---------- state ----------
const files = []; // {name, head, rows, kind}
let result = null; // {columns, kept, dupes}

/**
 * Which column each heading goes to, decided once for all files, so a heading means the same column everywhere.
 * Loose: headings that differ only in case, spaces, _ - or . share a column, except those that stand side by side
 * in some file ("First Name" and "first_name"): each of those keeps its own, and so do its repeats.
 * A second "code" is called code_2. A file with a real "code_2" shares that column, unless some file has both.
 * Returns the column names, a heading-to-column map for each file, and what each column is made of (for keeping ticks).
 */
function columnsUnion(matchLoose) {
  const key = (s) => (matchLoose && headerKey(s)) || s;
  const all = files.map((f) => f.head.map((h, i) => f.ids?.[i] || { kind: 'name', base: h, n: 1 }));
  const apart = new Set();
  for (const heads of all) {
    const seen = new Map();
    for (const { kind, base } of heads) {
      if (kind !== 'name') continue;
      if (seen.has(key(base))) apart.add(base).add(seen.get(key(base))); else seen.set(key(base), base);
    }
  }
  const first = new Map(); const same = new Map(); // key -> first spelling; heading -> the heading it shares a column with
  for (const { kind, base } of all.flat()) {
    if (kind !== 'name' || same.has(base)) continue;
    if (!first.has(key(base))) first.set(key(base), base);
    same.set(base, apart.has(base) ? base : first.get(key(base)));
  }
  const groups = new Map(); // one per column, in the order they first appear
  const where = all.map((heads, fi) => heads.map((h) => {
    const base = h.kind === 'none' ? h.base : same.get(h.base); const id = JSON.stringify([h.kind === 'none', base, h.n]);
    if (!groups.has(id)) groups.set(id, { id, base, n: h.n, none: h.kind === 'none', files: new Set(), parts: new Set() });
    const g = groups.get(id); g.files.add(fi); g.parts.add(JSON.stringify([h.kind === 'none', h.base, h.n])); return id;
  }));
  const joined = new Map();
  for (const g of groups.values()) {
    if (g.n < 2) continue;
    const name = `${g.base}_${g.n}`; const real = same.get(name) ?? first.get(key(name)); if (real === undefined) continue;
    const to = groups.get(JSON.stringify([false, real, 1]));
    // Two headings kept apart ("a" and "A") must not meet again through their repeats.
    if ([...g.files].some((x) => to.files.has(x)) || (to.from !== undefined && to.from !== g.base)) continue;
    to.from = g.base;
    for (const x of g.files) to.files.add(x); for (const x of g.parts) to.parts.add(x);
    joined.set(g.id, to);
  }
  const taken = new Set([...groups.values()].filter((g) => !g.none && g.n === 1).map((g) => g.base));
  const cols = []; const parts = [];
  for (const id of new Set(where.flat())) {
    const g = joined.get(id) || groups.get(id); if (g.name !== undefined) continue;
    g.name = g.base;
    if (g.n > 1 || g.none) { let n = g.n; while (taken.has(g.name = n > 1 ? `${g.base}_${n}` : g.base)) n++; taken.add(g.name); }
    cols.push(g.name); parts.push(g.parts);
  }
  const maps = files.map((f, fi) => new Map(f.head.map((h, i) => [h, (joined.get(where[fi][i]) || groups.get(where[fi][i])).name])));
  return { cols, maps, parts };
}
/** A name of our own for an added column that no column in the files has. */
const freeName = (name, cols) => { let s = name; for (let n = 2; cols.includes(s); n++) s = `${name}_${n}`; return s; };

function renderFiles() {
  const ul = $('#filelist');
  ul.innerHTML = '';
  for (const [i, f] of files.entries()) {
    const li = document.createElement('li');
    li.textContent = `${f.name}: ${f.rows.length.toLocaleString()} rows, ${f.head.length} columns (${f.kind})${f.wide ? `. ${f.wide.toLocaleString()} row${f.wide === 1 ? ' has' : 's have'} more cells than there are headings: the extra cells are in added columns` : ''} `;
    const x = document.createElement('button'); x.className = 'link'; x.textContent = 'remove';
    x.onclick = () => { files.splice(i, 1); renderFiles(); };
    li.appendChild(x); ul.appendChild(li);
  }
  $('#setup').hidden = !files.length;
  $('#out').hidden = true;
  const total = files.reduce((a, f) => a + f.rows.length, 0);
  $('#bigwarn').hidden = total < BIG_ROWS;
  renderKeyPicker();
}

function renderKeyPicker() {
  const { cols, parts } = columnsUnion($('#loose').checked);
  // A column can get another name, or split in two, when a file is added or removed: keep the tick on what it holds.
  const box = $('#keys'); const prev = new Set([...box.querySelectorAll('input:checked')].flatMap((i) => [...i.parts]));
  box.innerHTML = '';
  for (const [at, c] of cols.entries()) {
    const l = document.createElement('label'); l.className = 'chip';
    const i = document.createElement('input'); i.type = 'checkbox'; i.value = c; i.parts = parts[at]; i.checked = [...parts[at]].some((x) => prev.has(x));
    l.appendChild(i); l.append(' ' + c); box.appendChild(l);
  }
}

async function addFiles(list) {
  let open = '';
  for (const file of list) {
    $('#status').textContent = `Reading ${file.name}...`;
    try {
      if (/\.xls[xm]?$/i.test(file.name)) {
        const sheets = await window.readXlsx(await file.arrayBuffer());
        if (!sheets.length) { $('#status').textContent = `${file.name}: no rows found.`; continue; }
        for (const s of sheets) files.push({ name: sheets.length > 1 ? `${file.name} [${s.sheet}]` : file.name, head: s.head, ids: s.ids, rows: s.rows, kind: 'Excel' });
        ev('csvmd-add-xlsx');
      } else {
        const text = await file.text();
        const p = parseFile(file.name, text);
        if (!p.rows.length) { $('#status').textContent = `${file.name}: no rows found.`; continue; }
        if (p.openLine) open += ` Check ${file.name}: the quote mark opened on line ${p.openLine.toLocaleString()} is never closed, so every line after it went into that one cell. Fix that line and try again.`;
        files.push({ name: file.name, ...p });
      }
    } catch (e) {
      $('#status').textContent = `${file.name}: could not read it (${e.message}).`;
      continue;
    }
    $('#status').textContent = `${files.length} file${files.length > 1 ? 's' : ''} ready. Pick options and press Merge.${open}`;
  }
  if (list.length) ev('csvmd-add-files');
  renderFiles();
}

function merge() {
  const t0 = performance.now();
  const loose = $('#loose').checked;
  const { cols, maps } = columnsUnion(loose);
  const keys = [...$('#keys').querySelectorAll('input:checked')].map((i) => i.value);
  const o = { trim: $('#trim').checked, ignoreCase: $('#icase').checked, urls: $('#urls').checked, digits: $('#digits').checked };
  const keepLast = $('#keep').value === 'last';
  const addSource = $('#source').checked;
  const skipBlankKeys = $('#blankkeys').checked;
  const sourceCol = freeName('source_file', cols);
  const columns = addSource ? [...cols, sourceCol] : cols;
  const dupCol = freeName('duplicate_of', columns);

  const all = []; const fileOf = [];
  files.forEach((f, fi) => { for (const r of f.rows) {
    const out = {};
    for (const [k, v] of Object.entries(r)) out[maps[fi].get(k)] = v;
    if (addSource) out[sourceCol] = f.name;
    all.push(out); fileOf.push(fi);
  } });
  const keyOf = (r) => {
    const parts = keys.length ? keys.map((k) => norm(r[k], o)) : cols.map((k) => norm(r[k], o));
    if (keys.length && parts.every((p) => p === '')) return null;
    return parts.join('\u0001');
  };
  const fuzzy = $('#fuzzy').checked; const threshold = Number($('#fuzzyt').value) / 100;
  const rawKeys = all.map(keyOf);
  let canonKey = null;
  if (fuzzy) {
    const distinct = [...new Set(rawKeys.filter((k) => k != null))];
    if (distinct.length > 200000) { alert('Fuzzy matching is limited to 200,000 different values in the browser. Untick it or use the API.'); return; }
    canonKey = fuzzyGroups(distinct, threshold);
  }
  const idx = new Map(); const kept = []; const dupes = []; let blank = 0; let fuzzyHits = 0;
  const show = (r) => (keys.length ? keys.map((k) => r[k] ?? '').join(' | ') : '(whole row)');
  all.forEach((r, n) => {
    const raw = rawKeys[n];
    if (raw == null) { blank++; if (!skipBlankKeys) kept.push(r); return; }
    const k = canonKey ? canonKey.get(raw) : raw;
    if (!idx.has(k)) { idx.set(k, { at: kept.length, raw }); kept.push(r); return; }
    const hit = idx.get(k); if (hit.raw !== raw) fuzzyHits++;
    if (keepLast) { dupes.push({ ...kept[hit.at], [dupCol]: show(r) }); kept[hit.at] = r; hit.raw = raw; }
    else dupes.push({ ...r, [dupCol]: show(kept[hit.at]) });
  });
  // Compare: the last file against all earlier files, on the same keys.
  let added = [], gone = [];
  if (files.length > 1) {
    const last = files.length - 1; const kOf = (n) => { const raw = rawKeys[n]; return raw == null ? null : (canonKey ? canonKey.get(raw) : raw); };
    const inLast = new Set(), inEarlier = new Set();
    all.forEach((r, n) => { const k = kOf(n); if (k != null) (fileOf[n] === last ? inLast : inEarlier).add(k); });
    const seenA = new Map(), seenG = new Map();
    all.forEach((r, n) => {
      const k = kOf(n); if (k == null) return;
      if (fileOf[n] === last) { if (!inEarlier.has(k) && (keepLast || !seenA.has(k))) seenA.set(k, r); }
      else if (!inLast.has(k) && (keepLast || !seenG.has(k))) seenG.set(k, r);
    });
    added = [...seenA.values()]; gone = [...seenG.values()];
  }
  result = { columns, dupCol, kept, dupes, fuzzyHits, added, gone };
  const ms = Math.round(performance.now() - t0);
  $('#out').hidden = false;
  $('#summary').innerHTML = '';
  const s = $('#summary');
  s.append(`${all.length.toLocaleString()} rows in from ${files.length} file${files.length > 1 ? 's' : ''}. `);
  const b = document.createElement('b'); b.textContent = `${dupes.length.toLocaleString()} duplicates removed`; s.append(b);
  s.append(`, ${kept.length.toLocaleString()} rows kept, ${columns.length} columns. `);
  if (blank) s.append(`${blank.toLocaleString()} rows had empty match columns and were ${skipBlankKeys ? 'dropped' : 'kept as they are'}. `);
  if (fuzzy) s.append(`${fuzzyHits.toLocaleString()} of the removed rows were near matches (${Math.round(threshold * 100)}% similar or more): check them in the removed-rows file. `);
  s.append(`Took ${ms} ms on this device. Matched on ${keys.length ? keys.join(' + ') : 'whole row'}.`);
  const cmp = $('#compare');
  if (files.length > 1) {
    const lastName = files[files.length - 1].name;
    cmp.hidden = false;
    $('#cmptext').textContent = `Compared with the earlier file${files.length > 2 ? 's' : ''}, ${lastName} has ${added.length.toLocaleString()} new row${added.length === 1 ? '' : 's'}, and ${gone.length.toLocaleString()} row${gone.length === 1 ? ' is' : 's are'} missing from it (same match columns).`;
    $('#dl-new').disabled = !added.length; $('#dl-gone').disabled = !gone.length;
  } else cmp.hidden = true;
  renderPreview();
  $('#dl-dupes').disabled = !dupes.length;
  ev(fuzzy ? 'csvmd-merge-fuzzy' : 'csvmd-merge');
}

function renderPreview() {
  const { columns, kept } = result;
  const t = $('#preview'); t.innerHTML = '';
  const tr = document.createElement('tr');
  for (const c of columns) { const th = document.createElement('th'); th.textContent = c; tr.appendChild(th); }
  const thead = document.createElement('thead'); thead.appendChild(tr); t.appendChild(thead);
  const tb = document.createElement('tbody');
  for (const r of kept.slice(0, 50)) {
    const row = document.createElement('tr');
    for (const c of columns) { const td = document.createElement('td'); td.textContent = r[c] ?? ''; row.appendChild(td); }
    tb.appendChild(row);
  }
  t.appendChild(tb);
  $('#previewnote').textContent = kept.length > 50 ? `First 50 of ${kept.length.toLocaleString()} rows.` : '';
}

// ---------- output ----------
function toCsv(columns, rows, delim = ',') {
  const esc = (v) => { const s = v == null ? '' : String(v); return /[",\r\n]/.test(s) || s.includes(delim) ? `"${s.replace(/"/g, '""')}"` : s; };
  const lines = [columns.map(esc).join(delim)];
  for (const r of rows) lines.push(columns.map((c) => esc(r[c])).join(delim));
  return lines.join('\r\n') + '\r\n';
}
// Minimal ZIP writer (stored, no compression): enough for split CSV parts.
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
  const esc = (v) => String(v).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const col = (i) => { let s = ''; i++; while (i) { const m = (i - 1) % 26; s = String.fromCharCode(65 + m) + s; i = Math.floor((i - 1) / 26); } return s; };
  const isNum = (v) => typeof v === 'number' ? Number.isFinite(v) : /^-?(0|[1-9]\d{0,14})(\.\d{1,15})?$/.test(v) && String(v).replace(/[-.]/g, '').length <= 15;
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
function splitZip(columns, rows, per) {
  const enc = new TextEncoder(); const n = Math.ceil(rows.length / per); const w = String(n).length; const entries = [];
  for (let i = 0; i < n; i++) entries.push({ name: `part-${String(i + 1).padStart(w, '0')}.csv`, data: enc.encode('﻿' + toCsv(columns, rows.slice(i * per, (i + 1) * per))) });
  return { blob: zipStore(entries), n };
}
function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement('a'); a.href = url; a.download = name; document.body.appendChild(a); a.click();
  setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 1000);
}

$('#dl-csv').onclick = () => { download('merged-deduped.csv', '﻿' + toCsv(result.columns, result.kept), 'text/csv'); ev('csvmd-download-csv'); };
$('#dl-tsv').onclick = () => { download('merged-deduped.tsv', toCsv(result.columns, result.kept, '\t'), 'text/tab-separated-values'); ev('csvmd-download-tsv'); };
$('#dl-json').onclick = () => { download('merged-deduped.json', JSON.stringify(result.kept.map((r) => Object.fromEntries(result.columns.map((c) => [c, r[c] ?? '']))), null, 1), 'application/json'); ev('csvmd-download-json'); };
$('#dl-dupes').onclick = () => { download('duplicates-removed.csv', '﻿' + toCsv([...result.columns, result.dupCol], result.dupes), 'text/csv'); ev('csvmd-download-dupes'); };
$('#dl-new').onclick = () => { download('new-rows.csv', '\ufeff' + toCsv(result.columns, result.added), 'text/csv'); ev('csvmd-download-new'); };
$('#dl-gone').onclick = () => { download('missing-rows.csv', '\ufeff' + toCsv(result.columns, result.gone), 'text/csv'); ev('csvmd-download-gone'); };
$('#merge').onclick = merge;
$('#dl-xlsx').onclick = () => {
  const url = URL.createObjectURL(xlsxBlob(result.columns, result.kept)); const el = document.createElement('a'); el.href = url; el.download = 'merged-deduped.xlsx'; document.body.appendChild(el); el.click();
  setTimeout(() => { URL.revokeObjectURL(url); el.remove(); }, 1000); ev('csvmd-download-xlsx');
};
$('#dl-split').onclick = () => {
  const per = Math.max(1, Math.floor(Number($('#splitn').value) || 0));
  const { blob, n } = splitZip(result.columns, result.kept, per);
  const url = URL.createObjectURL(blob); const el = document.createElement('a'); el.href = url; el.download = `split-${per}-rows.zip`; document.body.appendChild(el); el.click();
  setTimeout(() => { URL.revokeObjectURL(url); el.remove(); }, 1000);
  $('#splitnote').textContent = `${n} file${n === 1 ? '' : 's'}, each with the header row.`; ev('csvmd-split');
};
$('#addpaste').onclick = () => {
  const t = $('#paste').value; if (!t.trim()) return;
  const n = files.filter((f) => f.name.startsWith('pasted')).length + 1;
  const isJson = /^\s*[[{]/.test(t);
  addFiles([new File([t], `pasted-${n}.${isJson ? 'json' : 'csv'}`)]);
  $('#paste').value = ''; ev('csvmd-paste');
};
$('#loose').onchange = renderKeyPicker;
$('#clear').onclick = () => { files.length = 0; result = null; $('#status').textContent = 'Cleared.'; renderFiles(); };

const drop = $('#drop'); const input = $('#file');
input.onchange = () => { addFiles([...input.files]); input.value = ''; };
drop.ondragover = (e) => { e.preventDefault(); drop.classList.add('over'); };
drop.ondragleave = () => drop.classList.remove('over');
drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove('over'); addFiles([...e.dataTransfer.files]); };

$('#sample').onclick = (e) => {
  e.preventDefault();
  const a = 'Name,Email,Company,Website\nAda Park,ada@example.com,Northwind,https://www.northwind.example/\nBen Ruiz,ben@example.com,Contoso,https://contoso.example\nCleo Diaz,cleo@example.com,Fabrikam,https://fabrikam.example/?utm_source=x\n';
  const b = 'email,name,company,website,phone\nADA@example.com ,Ada Park,Northwind,https://northwind.example,(555) 010-0001\ndan@example.com,Dan Ito,Litware,https://litware.example,555-010-0002\ncleo@example.com,Cleo Diaz,Fabrikam,http://fabrikam.example,555 010 0003\n';
  addFiles([new File([a], 'leads-march.csv'), new File([b], 'leads-april.csv')]).then(() => {
    const box = $('#keys'); for (const i of box.querySelectorAll('input')) i.checked = i.value === 'Email';
  });
  ev('csvmd-sample');
};

// Links from the guides open the tool with that guide's own files: ?sample=leads or ?sample=gmaps
const SAMPLES = {
  leads: { key: 'Email', files: ['/samples/dedupe/leads-march.csv', '/samples/dedupe/leads-april.csv'] },
  combine: { key: '', files: ['/samples/combine/orders-jan.csv', '/samples/combine/orders-feb.csv', '/samples/combine/orders-mar.csv'] },
  compare: { key: 'Email', files: ['/samples/compare/customers-old.csv', '/samples/compare/customers-new.csv'] },
  excel: { key: 'Order ID', files: ['/samples/excel/sales-north.xlsx', '/samples/excel/sales-south.xlsx', '/samples/excel/sales-west.xlsx'] },
  json: { key: '', files: ['/samples/json/orders-api.json'] },
  split: { key: '', files: ['/samples/split/customers-2500.csv'] },
  excelsafe: { key: '', files: ['/samples/excel-safe/products.csv'] },
  gmaps: { key: 'placeId', files: ['/samples/recipes/google-maps-coffee-shop.json', '/samples/recipes/google-maps-cafe.json'] },
};
(async () => {
  const s = SAMPLES[new URLSearchParams(location.search).get('sample')];
  if (!s) return;
  try {
    $('#status').textContent = 'Loading the sample files...';
    const list = await Promise.all(s.files.map(async (u) => new File([await (await fetch(u)).blob()], u.split('/').pop())));
    await addFiles(list);
    for (const i of $('#keys').querySelectorAll('input')) i.checked = i.value === s.key;
    $('#merge').click();
    ev('csvmd-sample-link');
  } catch (e) { $('#status').textContent = `Could not load the sample (${e.message}). Drop your own files instead.`; }
})();

// Pure functions, exposed for checks in the browser console.
if (typeof window !== 'undefined') window.__csvmd = { xlsxBlob, splitZip, crc32, parseCsv, parseFile, normalizeUrl, norm, toCsv, headerKey, fuzzyGroups, similar };
