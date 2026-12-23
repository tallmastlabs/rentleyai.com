// Free PDF to Markdown, in the browser. Text-layer PDFs only; nothing is uploaded.
// MIT licensed. Rentley (rentleyai) / Tallmast Labs.
'use strict';
const PDFJS = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/legacy/build/pdf.min.mjs';
const PDFJS_WORKER = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/legacy/build/pdf.worker.min.mjs';
const $ = (id) => document.getElementById(id);
const ev = (path) => { try { window.goatcounter && window.goatcounter.count({ path, title: path, event: true }); } catch (e) {} };
let pdfjs, result = null;

async function lib() {
  if (!pdfjs) { pdfjs = await import(window.PDFJS_URL || PDFJS); pdfjs.GlobalWorkerOptions.workerSrc = window.PDFJS_WORKER_URL || PDFJS_WORKER; }
  return pdfjs;
}

// One page's text items -> lines {text, size, y, x, top, h}, kept in the PDF's own order so columns stay apart.
function pageLines(items, pageH) {
  const lines = []; let cur = null;
  for (const it of items) {
    if (!it.str && !it.hasEOL) continue;
    const t = it.transform, size = Math.hypot(t[2], t[3]) || it.height || 10, x = t[4], y = t[5];
    const newLine = !cur || Math.abs(y - cur.y) > size * 0.5 || x < cur.xEnd - size * 2;
    if (newLine && it.str.trim()) {
      cur = { parts: [], spans: [[x, x]], y, x, xEnd: x, sizes: [], top: pageH - y };
      lines.push(cur);
    }
    if (!cur) continue;
    if (it.str && !it.str.trim()) {
      // pdf.js fills gaps with space items: a wide one separates table cells.
      if ((it.width || 0) >= size * 1.1 || (cur.parts.length === 1 && /^([•◦▪●○■\-–*]|\d{1,2}[.)]?)$/.test(cur.parts[0].trim()))) cur.tab = true;
      else if (cur.parts.length && !/\s$/.test(cur.parts[cur.parts.length - 1])) cur.parts.push(' ');
      cur.xEnd = Math.max(cur.xEnd, x + (it.width || 0));
    } else if (it.str) {
      const gap = x - cur.xEnd;
      if (cur.parts.length && (cur.tab || gap > size * 1.5)) { cur.parts.push('\t'); cur.spans.push([x, x]); }
      else if (cur.parts.length && gap > size * 0.25 && !/\s$/.test(cur.parts[cur.parts.length - 1]) && !/^\s/.test(it.str)) cur.parts.push(' ');
      cur.parts.push(it.str);
      for (let i = 0; i < it.str.replace(/\s/g, '').length; i++) cur.sizes.push(size);
      cur.xEnd = Math.max(cur.xEnd, x + (it.width || 0));
      cur.spans[cur.spans.length - 1][1] = cur.xEnd;
      cur.tab = false;
    }
    if (it.hasEOL) cur = null;
  }
  return lines.map((l) => {
    const s = l.sizes.slice().sort((a, b) => a - b);
    const all = l.parts.join('').split('\t').map((c, i) => ({ c: c.replace(/\s+/g, ' ').trim(), span: l.spans[i] || [l.x, l.x] })).filter((x) => x.c);
    const cells = all.map((x) => x.c);
    return { text: cells.join(' '), cells, spans: all.map((x) => x.span), size: s.length ? s[s.length >> 1] : 10, y: l.y, x: l.x, top: l.top };
  }).filter((l) => l.text);
}

const norm = (s) => s.toLowerCase().replace(/\d+/g, '#').replace(/\s+/g, ' ').trim();
const isPageNum = (s) => /^(page\s*)?\d{1,4}(\s*(of|\/)\s*\d{1,4})?$/i.test(s.trim()) || /^[-–]\s*\d{1,4}\s*[-–]$/.test(s.trim());

// Drop running headers/footers: the first/last 2 lines of a page that repeat on most pages, and bare page numbers.
function dropFurniture(pages) {
  const n = pages.length, seen = new Map();
  const edge = (p) => [...p.lines.slice(0, 2), ...p.lines.slice(-2)];
  if (n >= 2) for (const p of pages) for (const k of new Set(edge(p).map((l) => norm(l.text)))) seen.set(k, (seen.get(k) || 0) + 1);
  let dropped = 0;
  for (const p of pages) {
    const ends = new Set(edge(p));
    p.lines = p.lines.filter((l) => {
      const out = ends.has(l) && (isPageNum(l.text) || (n >= 2 && seen.get(norm(l.text)) >= (n < 4 ? n : Math.max(3, n * 0.5))));
      if (out) dropped++;
      return !out;
    });
  }
  return dropped;
}

const isMark = (l) => l.cells.length >= 2 && /^([•◦▪●○■\-–*]|\d{1,2}[.)]?)$/.test(l.cells[0]);
/**
 * Table rows from line `at` on. Lines with the same number of cells are rows as they stand.
 * After them, a line with another number of cells joins only as a row with empty cells: it follows at the table's own
 * row spacing, each of its cells sits under exactly one column of the full rows, and its numbers stand under numbers. Otherwise it is likely another table, a heading or a list.
 */
function tableRows(L, at) {
  // A first cell that is a bare number can be a quantity, not a list number.
  const ok = (l) => l.cells.length >= 2 && (!isMark(l) || l.cells.length > 2 || /^\d+$/.test(l.cells[0]));
  const down = (k) => L[k - 1].y - L[k].y;
  const number = (c) => /^\P{L}*\d\P{L}*$/u.test(c);
  let same = at + 1, step = Infinity;
  for (; same < L.length && L[same].cells.length === L[at].cells.length; same++) {
    if (down(same) > step * 2.2 && L[same].text === L[at].text) break; // the same heading again below a gap: the next table
    if (down(same) > 0) step = Math.min(step, down(same));
  }
  let end = same; while (end < L.length && ok(L[end]) && down(end) > 0 && down(end) <= L[at].size * 4) {
    // Words only, with a number in the line below: the heading of another table.
    if (!/\d/.test(L[end].text) && L[end + 1]?.cells.length === L[end].cells.length && /\d/.test(L[end + 1].text)) break;
    if (L[end].cells.length === 2 && /^1[.)]?$/.test(L[end].cells[0])) break; // a numbered list starts here
    end++;
  }
  for (let to = end; to > Math.max(same, at + 1); to--) {
    const part = L.slice(at, to); const w = Math.max(...part.map((l) => l.cells.length)); const full = part.filter((l) => l.cells.length === w);
    const gaps = part.slice(1).map((_, i) => down(at + 1 + i)); const step = Math.min(...gaps.filter((g) => g > 0));
    if (gaps.some((g, i) => at + 1 + i >= same && g > step * 1.05 + 0.3)) continue;
    if (full.length < 2 && full[0] !== part[0]) continue;
    const cols = Array.from({ length: w }, (_, i) => [Math.min(...full.map((l) => l.spans[i][0])), Math.max(...full.map((l) => l.spans[i][1]))]);
    if (cols.some((c, i) => i && c[0] < cols[i - 1][1])) continue;
    const rows = part.map((l) => {
      if (l.cells.length === w) return l.cells;
      const row = Array(w).fill('');
      for (const [i, [a, b]] of l.spans.entries()) {
        const under = cols.map((c, k) => (a < c[1] && b > c[0] ? k : -1)).filter((k) => k >= 0);
        if (under.length !== 1 || row[under[0]]) return null;
        row[under[0]] = l.cells[i];
      }
      return row;
    });
    if (!rows.every(Boolean)) continue;
    // Only numbers show that a shorter line belongs here: it needs one in a column of numbers, and no word in such a column.
    const body = rows.slice(1); const nums = cols.map((_, i) => { const v = (full.length > 1 ? full.slice(1).map((l) => l.cells[i]) : body.map((r) => r[i])).filter(Boolean); return v.length > 0 && v.every(number); });
    if (part.some((l, k) => k && l.cells.length < w && (!rows[k].some((c, i) => nums[i] && number(c)) ||
      rows[k].some((c, i) => nums[i] && /\p{L}/u.test(c) && !/\d|^n\/?a$/i.test(c)) || (isMark(l) && !nums[0])))) continue;
    if ((part[0].cells.length < w && rows[0][0])) continue;
    // One full line on top and a column nothing stands under: more likely a line of text above another table.
    if (full.length < 2 && cols.some((_, i) => rows.slice(1).every((r) => !r[i]))) continue;
    return rows;
  }
  return L.slice(at, same).map((l) => l.cells);
}

function toMarkdown(pages, opts) {
  const all = pages.flatMap((p) => p.lines);
  const tally = new Map();
  for (const l of all) { const k = Math.round(l.size * 2) / 2; tally.set(k, (tally.get(k) || 0) + l.text.length); }
  const body = [...tally.entries()].sort((a, b) => b[1] - a[1])[0]?.[0] || 10;
  const big = [...tally.keys()].filter((k) => k >= body * 1.18).sort((a, b) => b - a).slice(0, 3);
  const level = (l) => { const k = Math.round(l.size * 2) / 2; const i = big.indexOf(k); return l.text.length <= 120 && i >= 0 ? i + 1 : 0; };
  const out = []; let tables = 0;
  pages.forEach((p, pi) => {
    if (opts.pageMarks) out.push(`<!-- page ${pi + 1} -->`, '');
    if (!p.lines.length) { out.push(p.scanned ? `_[Page ${pi + 1} has no text layer. It's probably a scan; this free tool doesn't run OCR.]_` : '', ''); return; }
    let para = null, prev = null, head = null;
    const flush = () => { if (para) { out.push(para, ''); para = null; } };
    const L = p.lines;
    for (let li = 0; li < L.length; li++) {
      const l = L[li];
      // Table: 2+ consecutive lines split into cells by wide gaps.
      const mark = isMark(l);
      if (l.cells.length >= 2 && !mark) {
        const rows = tableRows(L, li);
        if (rows.length >= 2) {
          flush();
          const row = (c) => '| ' + c.map((x) => x.replace(/\|/g, '\\|')).join(' | ') + ' |';
          out.push(row(rows[0]), '|' + ' --- |'.repeat(rows[0].length));
          for (const x of rows.slice(1)) out.push(row(x));
          out.push('');
          li += rows.length - 1; tables++; prev = L[li]; continue;
        }
      }
      if (mark) { flush(); para = (/\d/.test(l.cells[0]) ? l.cells[0].replace(/[.)]?$/, '.') : '-') + ' ' + l.cells.slice(1).join(' '); prev = l; continue; }
      const h = level(l);
      const bullet = l.text.match(/^([•◦▪●○■\-–*]|\d{1,2}[.)]|[a-z][.)])\s+(.*)$/);
      const gap = prev ? Math.abs(prev.y - l.y) : 0;
      if (h) {
        flush();
        // A title that wraps onto a second line stays one heading: same level, the very next line, normal line spacing.
        if (head && head.line === prev && head.h === h && gap > 0.1 && gap <= l.size * 1.6) { out[head.at] += ' ' + l.text; head.line = l; prev = l; continue; }
        out.push('#'.repeat(h) + ' ' + l.text, ''); head = { h, at: out.length - 2, line: l }; prev = l; continue;
      }
      if (bullet && bullet[2]) {
        flush();
        const marker = /^\d|^[a-z][.)]/.test(bullet[1]) ? bullet[1].replace(')', '.') : '-';
        para = `${marker} ${bullet[2]}`; prev = l; continue;
      }
      const newPara = !para || gap > l.size * 1.9 || (prev && Math.abs(l.size - prev.size) > 1.5) || gap < 0.1;
      if (newPara && !(para && para.match(/^(-|\d+\.)\s/) && gap <= l.size * 1.6 && l.x > (prev ? prev.x : 0))) { flush(); para = l.text; }
      else if (/[A-Za-z]-$/.test(para) && /^[a-z]/.test(l.text)) para = para.slice(0, -1) + l.text;
      else para += ' ' + l.text;
      prev = l;
    }
    flush();
  });
  const md = out.join('\n').replace(/\n{3,}/g, '\n\n').trim() + '\n';
  // Keep list items together: no blank line between consecutive items.
  return { md: md.replace(/^((?:-|\d+\.) .*)\n\n(?=(?:-|\d+\.) )/gm, '$1\n').replace(/^((?:-|\d+\.) .*)\n\n(?=(?:-|\d+\.) )/gm, '$1\n'), tables };
}

async function convert(file) {
  const t0 = performance.now();
  status(`Reading ${file.name}...`);
  const lib_ = await lib();
  let doc;
  try { doc = await lib_.getDocument({ data: new Uint8Array(await file.arrayBuffer()), isEvalSupported: false }).promise; }
  catch (e) {
    if (e && e.name === 'PasswordException') throw new Error('This PDF is password-protected. The free tool can\'t open it; the API below can (pdfPassword).');
    throw new Error('This file could not be read as a PDF.');
  }
  const pages = [];
  for (let i = 1; i <= doc.numPages; i++) {
    status(`Reading page ${i} of ${doc.numPages}...`);
    const page = await doc.getPage(i);
    const vp = page.getViewport({ scale: 1 });
    const tc = await page.getTextContent();
    const lines = pageLines(tc.items, vp.height);
    const chars = lines.reduce((a, l) => a + l.text.length, 0);
    pages.push({ lines, scanned: chars < 20 });
    page.cleanup();
  }
  const dropped = $('furniture').checked ? dropFurniture(pages) : 0;
  const { md, tables } = toMarkdown(pages, { pageMarks: $('pagemarks').checked });
  const scanned = pages.filter((p) => p.scanned).length;
  return { name: file.name.replace(/\.pdf$/i, ''), md, pages: pages.length, scanned, dropped, ms: performance.now() - t0,
    tables, tablesLikely: tables > 0 || /(\d[\d,.%$]*\s+){4,}\d/.test(md) };
}

function status(s) { $('status').textContent = s; }

async function handle(file) {
  if (!file) return;
  $('out').hidden = true;
  if (!/\.pdf$/i.test(file.name) && file.type !== 'application/pdf') { status('Please choose a PDF file.'); return; }
  try {
    result = await convert(file);
  } catch (e) {
    status(e.message || String(e)); ev('pdfmd-error'); return;
  }
  ev('pdfmd-convert');
  const r = result;
  $('md').value = r.md;
  const words = (r.md.match(/\S+/g) || []).length;
  $('summary').textContent = `${r.pages} page${r.pages === 1 ? '' : 's'}, ${words.toLocaleString()} words, in ${(r.ms / 1000).toFixed(1)} s.` +
    (r.dropped ? ` Removed ${r.dropped} running header/footer line${r.dropped === 1 ? '' : 's'}.` : '');
  // The result-moment call to action: say what the API does better for THIS file.
  const why = [];
  if (r.scanned) why.push(`<b>${r.scanned} of ${r.pages} page${r.pages === 1 ? ' is' : 's are'} scanned</b> and came out empty here. The API reads scans with OCR, keeping columns apart`);
  if (r.tables) why.push(`this file has <b>tables</b>. This page turned ${r.tables} simple one${r.tables === 1 ? '' : 's'} into Markdown; the API also rebuilds ruled and merged-cell tables and can return them as rows and CSV`);
  else if (r.tablesLikely) why.push('this file seems to have <b>tables</b> that came out as runs of numbers here; the API keeps them as Markdown tables, or rows and CSV');
  why.push('it does <b>hundreds of PDFs from links</b>, Google Drive or Dropbox, or straight after a scraper, with page numbers on every chunk for RAG');
  $('cta-why').innerHTML = why.map((w) => '<li>' + w + '</li>').join('');
  $('cta').classList.toggle('strong', !!(r.scanned || r.tablesLikely));
  $('out').hidden = false;
  status(r.scanned === r.pages ? 'No text layer found: this PDF looks fully scanned. See the box below.' : 'Done. Copy or download the Markdown below.');
  if (r.scanned) ev('pdfmd-scanned');
  if (window.rentleyAfterConvert) window.rentleyAfterConvert(r);
}

function download() {
  if (!result) return;
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([$('md').value], { type: 'text/markdown;charset=utf-8' }));
  a.download = result.name + '.md'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  ev('pdfmd-download');
}

if (typeof window !== 'undefined') window.addEventListener('DOMContentLoaded', () => {
  const drop = $('drop');
  $('file').addEventListener('change', (e) => handle(e.target.files[0]));
  drop.addEventListener('dragover', (e) => { e.preventDefault(); drop.classList.add('over'); });
  drop.addEventListener('dragleave', () => drop.classList.remove('over'));
  drop.addEventListener('drop', (e) => { e.preventDefault(); drop.classList.remove('over'); handle(e.dataTransfer.files[0]); });
  $('dl').addEventListener('click', download);
  $('copy').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText($('md').value); $('copy').textContent = 'Copied'; } catch (e) { $('md').select(); document.execCommand('copy'); }
    setTimeout(() => { $('copy').textContent = 'Copy'; }, 1500); ev('pdfmd-copy');
  });
  $('sample').addEventListener('click', async (e) => {
    e.preventDefault(); ev('pdfmd-sample');
    const b = await (await fetch('/samples/pdf/sample-report.pdf')).blob();
    handle(new File([b], 'sample-report.pdf', { type: 'application/pdf' }));
  });
});

if (typeof module !== 'undefined') module.exports = { pageLines, dropFurniture, toMarkdown };
