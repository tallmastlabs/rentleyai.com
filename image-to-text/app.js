// Free image to text (OCR), in the browser with tesseract.js. Nothing is uploaded.
// MIT licensed. Rentley (rentleyai) / Tallmast Labs.
'use strict';
const LIBS = new URL('/libs/', location.href).href, TESS = LIBS + 'tesseract-7.0.0/'; // our own copies: no other site is asked for anything
const $ = (id) => document.getElementById(id);
const ev = (path) => { try { window.goatcounter && window.goatcounter.count({ path, title: path, event: true }); } catch (e) {} };
const IMG = /\.(png|jpe?g|webp|gif|bmp|tiff?)$/i;
let results = [], workerP = null, workerLang = null;

function loadScript(src) {
  return new Promise((ok, bad) => {
    if (window.Tesseract) return ok();
    const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => bad(new Error('Could not load the OCR engine. Check your connection and try again.'));
    document.head.appendChild(s);
  });
}

async function worker(lang, onProgress) {
  if (workerP && workerLang === lang) return workerP;
  if (workerP) { try { (await workerP).terminate(); } catch (e) {} }
  workerLang = lang;
  workerP = (async () => {
    await loadScript(window.TESS_URL || TESS + 'tesseract.min.js');
    return window.Tesseract.createWorker(lang.split(','), 1, { workerPath: TESS + 'worker.min.js', corePath: TESS.slice(0, -1), langPath: LIBS + 'tessdata', logger: (m) => onProgress && onProgress(m) });
  })();
  return workerP;
}

// Mean word confidence (0-100) from tesseract.js blocks; null if unknown.
function meanConfidence(data) {
  const words = [];
  for (const b of data.blocks || []) for (const p of b.paragraphs || []) for (const l of p.lines || []) for (const w of l.words || []) words.push(w);
  if (!words.length) return typeof data.confidence === 'number' ? data.confidence : null;
  let n = 0, s = 0;
  for (const w of words) { const k = (w.text || '').length || 1; n += k; s += k * w.confidence; }
  return s / n;
}

// Trim trailing spaces and collapse 3+ blank lines.
function tidy(text) {
  return String(text || '').replace(/[ \t]+$/gm, '').replace(/\n{3,}/g, '\n\n').trim();
}

function joinResults(rs) {
  if (rs.length === 1) return rs[0].text;
  return rs.map((r) => `===== ${r.name} =====\n${r.text}`).join('\n\n');
}

function status(s) { $('status').textContent = s; }

async function handle(files) {
  const given = Array.from(files || []);
  files = given.filter((f) => IMG.test(f.name) || /^image\//.test(f.type));
  const skipped = given.filter((f) => !files.includes(f)).map((f) => f.name);
  if (!files.length) { status('Please choose an image: PNG, JPG, WebP, GIF, BMP or TIFF. For PDFs use the PDF to Markdown tool.'); return; }
  $('out').hidden = true; results = [];
  const lang = $('lang').value, t0 = performance.now();
  let current = 0;
  try {
    const w = await worker(lang, (m) => {
      if (m.status === 'recognizing text') status(`Reading image ${current + 1} of ${files.length}: ${Math.round(m.progress * 100)}%`);
      else if (m.status) status(`Loading OCR engine: ${m.status}${m.progress ? ' ' + Math.round(m.progress * 100) + '%' : ''}`);
    });
    for (; current < files.length; current++) {
      const f = files[current];
      const { data } = await w.recognize(f, {}, { blocks: true });
      results.push({ name: f.name || 'pasted-image.png', text: tidy(data.text), conf: meanConfidence(data) });
    }
  } catch (e) { status(e.message || String(e)); ev('ocr-error'); return; }
  ev('ocr-convert'); if (files.length > 1) ev('ocr-convert-multi');
  const ms = performance.now() - t0;
  $('txt').value = joinResults(results);
  const words = ($('txt').value.match(/\S+/g) || []).length;
  const confs = results.map((r) => r.conf).filter((c) => c != null);
  const conf = confs.length ? confs.reduce((a, b) => a + b, 0) / confs.length : null;
  const empty = results.filter((r) => !r.text).length;
  $('summary').textContent = `${results.length} image${results.length === 1 ? '' : 's'}, ${words.toLocaleString()} words, in ${(ms / 1000).toFixed(1)} s.` +
    (conf != null ? ` Average confidence ${Math.round(conf)}%.` : '');
  const why = [];
  if (empty) why.push(`<b>${empty} image${empty === 1 ? '' : 's'} gave no text</b>. The API doesn't charge for blank images`);
  if (conf != null && conf < 70) why.push(`confidence was <b>low (${Math.round(conf)}%)</b>. The API reads each image twice, as a page and as one block, and keeps the better result; that helps receipts and price lists`);
  why.push('it reads <b>hundreds of images from links</b> or straight from a scraper\'s results, and returns text, Markdown and per-line confidence as JSON, CSV or Excel');
  $('cta-why').innerHTML = why.map((x) => '<li>' + x + '</li>').join('');
  $('cta').classList.toggle('strong', !!(empty || (conf != null && conf < 70) || files.length > 3));
  $('out').hidden = false;
  status((empty === results.length ? 'No text found. See the box below.' : 'Done. Copy or download the text below.') + (skipped.length ? ` Skipped, not an image: ${skipped.join(', ')}.` : ''));
  if (empty) ev('ocr-empty');
}

function download() {
  if (!results.length) return;
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([$('txt').value], { type: 'text/plain;charset=utf-8' }));
  a.download = (results.length === 1 ? results[0].name.replace(/\.[^.]+$/, '') : 'images') + '.txt'; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000); ev('ocr-download');
}

if (typeof window !== 'undefined') window.addEventListener('DOMContentLoaded', () => {
  const drop = $('drop');
  $('file').addEventListener('change', (e) => handle(e.target.files));
  drop.addEventListener('dragover', (e) => { e.preventDefault(); drop.classList.add('over'); });
  drop.addEventListener('dragleave', () => drop.classList.remove('over'));
  drop.addEventListener('drop', (e) => { e.preventDefault(); drop.classList.remove('over'); handle(e.dataTransfer.files); });
  document.addEventListener('paste', (e) => {
    const fs = Array.from((e.clipboardData && e.clipboardData.files) || []);
    if (fs.length) { e.preventDefault(); ev('ocr-paste'); handle(fs); }
  });
  $('dl').addEventListener('click', download);
  $('copy').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText($('txt').value); $('copy').textContent = 'Copied'; } catch (e) { $('txt').select(); document.execCommand('copy'); }
    setTimeout(() => { $('copy').textContent = 'Copy'; }, 1500); ev('ocr-copy');
  });
  $('sample').addEventListener('click', async (e) => {
    e.preventDefault(); ev('ocr-sample');
    const b = await (await fetch('/samples/ocr/sample-receipt.png')).blob();
    handle([new File([b], 'sample-receipt.png', { type: 'image/png' })]);
  });
});

if (typeof module !== 'undefined') module.exports = { meanConfidence, tidy, joinResults };
