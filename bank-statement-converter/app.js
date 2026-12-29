// Bank statement converter. Free mode runs entirely in the browser.
// pdf.js reads the PDF, tesseract.js OCRs scanned pages, and the same Python parser the API uses
// (bankparse.py, export.py) runs in Pyodide. Paid server conversion is opt-in.
import { pageWords, pagePictures, isScan } from './words.js?v=20261225j';
import * as review from './review.js?v=20261225j';

// Every library comes from this site (libs/README.md says where each one is from), so a conversion asks no other site for anything.
const PDFJS = new URL('../libs/pdfjs-4.10.38/pdf.min.mjs', import.meta.url).href;
const PDFJS_WORKER = new URL('../libs/pdfjs-4.10.38/pdf.worker.min.mjs', import.meta.url).href;
const PYODIDE = new URL('../libs/pyodide-0.27.7/', import.meta.url).href;
const TESS = new URL('../libs/tesseract-5.1.1/', import.meta.url).href;

const $ = (s) => document.querySelector(s);
const status = (m) => { $('#status').textContent = m; };
let pdfjs, pdfWorker, py, tess, results = [];

async function loadPdfjs() {
  if (!pdfjs) { const m = await import(PDFJS); m.GlobalWorkerOptions.workerSrc = PDFJS_WORKER; pdfWorker = new m.PDFWorker(); pdfjs = m; } // one worker for every file, so the next one opens offline too
  return pdfjs;
}

function loadScript(src) {
  return new Promise((ok, bad) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => bad(new Error('part of the converter did not download; check your connection')); document.head.appendChild(s); });
}

let pyLoading = null;
function loadPy(say = status) {
  if (py) return Promise.resolve(py);
  // one load at a time; a failed load is forgotten so the next try starts clean
  if (!pyLoading) pyLoading = loadPyOnce(say).then((p) => { py = p; return p; }, (e) => { pyLoading = null; throw e; });
  return pyLoading;
}
async function loadPyOnce(say) {
  say('Loading the converter (first time only, about 10 MB, then cached)...');
  if (!window.loadPyodide) await loadScript(PYODIDE + 'pyodide.js');
  const py = await loadPyodide({ indexURL: PYODIDE });
  const [a, b, c] = await Promise.all(['py/bankparse.py?v=20261225j', 'py/export.py?v=20261225j', 'py/proof.py?v=20261225j'].map((f) => fetch(f).then((r) => { if (!r.ok) throw new Error(`could not load ${f} (${r.status})`); return r.text(); })));
  py.FS.mkdirTree('/rentley');
  py.FS.writeFile('/rentley/bankparse.py', a);
  py.FS.writeFile('/rentley/export.py', b.replace('from . import', 'import'));
  py.FS.writeFile('/rentley/proof.py', c);
  await py.runPythonAsync(`
import sys, json; sys.path.insert(0, '/rentley')
import bankparse, export, proof
def run(js):
    d = json.loads(js)
    pages = [[bankparse.Word(w['x0'], w['y0'], w['x1'], w['y1'], w['t']) for w in p] for p in d['pages']]
    def parse(kinds, day_first=None):
        r = bankparse.parse_pages(pages, d['width'], set(d['ocr']), kinds, day_first)
        r['summary']['pages'] = len(pages); r['summary']['ocrPages'] = len(d['ocr'])
        return r
    r = bankparse.other_dates(bankparse.with_readings(parse), parse)
    return json.dumps(r)
_src = {}
def source(name, js):
    d = json.loads(js)
    _src[name] = ([[bankparse.Word(w['x0'], w['y0'], w['x1'], w['y1'], w['t']) for w in p] for p in d['pages']], d['ocr'], d['pictures'])
def look(name, js, before):
    r = json.loads(js)
    if before:
        proof.recount(r, json.loads(before))
    return json.dumps({'r': r, **proof.check(_src[name][0], r, _src[name][1], _src[name][2])})
`);
  return py;
}

// The Excel writer (openpyxl and et_xmlfile, about 270 KB) comes from this site. It is fetched after the first result,
// so saving as Excel still works if the visitor then goes offline.
let xlLoading = null, xlReady = false;
function loadXl() {
  if (!xlLoading) xlLoading = (async () => {
    const p = await loadPy();
    const wheels = await Promise.all(['whl/et_xmlfile-2.0.0-py3-none-any.whl', 'whl/openpyxl-3.1.5-py2.py3-none-any.whl'].map((f) => fetch(f).then((r) => { if (!r.ok) throw new Error(`could not load ${f} (${r.status})`); return r.arrayBuffer(); })));
    for (const w of wheels) p.unpackArchive(w, 'whl');
    p.runPython('import importlib; importlib.invalidate_caches(); import openpyxl');
    xlReady = true;
  })().catch((e) => { xlLoading = null; throw e; }); // a failed load is forgotten so the next click starts clean
  return xlLoading;
}

// tesseract.js reports a failed model download only through errorHandler; without it the wait would never end
const ocrWorker = (options) => new Promise((ok, bad) => {
  Tesseract.createWorker('eng', 1, { workerPath: TESS + 'worker.min.js', corePath: TESS.slice(0, -1), langPath: new URL('../libs/tessdata', import.meta.url).href, ...options, errorHandler: (e) => bad(new Error(`could not load the scan reader: ${(e && e.message) || e}`)) }).then(ok, bad);
});
let tessFast = null;
async function loadTess(kind = 'best', say = status) {
  if (kind === 'fast') {
    if (tessFast) return tessFast;
    await loadTess('best', say);
    say('Loading a second OCR model (about 4 MB, first time only)...');
    // a second English model (tessdata_fast, the one the API uses), served from this site: its misreads differ
    const w = await ocrWorker({ langPath: new URL('./ocr/', import.meta.url).href, gzip: false, cachePath: 'tess-fast' });
    await w.setParameters({ tessedit_pageseg_mode: '6' });
    tessFast = w;
    return tessFast;
  }
  if (tess) return tess;
  say('Loading OCR for scanned pages (about 15 MB, first time only)...');
  await loadScript(TESS + 'tesseract.min.js');
  const w = await ocrWorker({});
  await w.setParameters({ tessedit_pageseg_mode: '6' });
  tess = w;
  return tess;
}

// Photographed or tilted scans: find the rotation (within 6 degrees) that makes
// text rows sharpest in the row profile, and straighten the page before OCR.
function deskew(canvas) {
  const k = Math.min(1, 900 / Math.max(canvas.width, canvas.height));
  const sw = Math.max(1, Math.round(canvas.width * k)), sh = Math.max(1, Math.round(canvas.height * k));
  const sc = document.createElement('canvas'); sc.width = sw; sc.height = sh;
  const sx = sc.getContext('2d'); sx.drawImage(canvas, 0, 0, sw, sh);
  const px = sx.getImageData(0, 0, sw, sh).data;
  const xs = [], ys = [];
  for (let y = 0; y < sh; y++) for (let x = 0; x < sw; x++) {
    const i = (y * sw + x) * 4;
    if (px[i] * 0.3 + px[i + 1] * 0.59 + px[i + 2] * 0.11 < 165) { xs.push(x); ys.push(y); }
  }
  if (xs.length < 200) return canvas;
  const off = sw + sh, hist = new Float64Array(2 * off + 2);
  const score = (deg) => {
    const a = deg * Math.PI / 180, s = Math.sin(a), c = Math.cos(a);
    hist.fill(0);
    for (let j = 0; j < xs.length; j++) hist[Math.round(xs[j] * s + ys[j] * c) + off]++;
    let m = 0; for (const v of hist) m += v; m /= hist.length;
    let v2 = 0; for (const v of hist) v2 += (v - m) * (v - m);
    return v2;
  };
  let best = 0, bs = -1;
  for (let d = -6; d <= 6; d += 0.5) { const v = score(d); if (v > bs) { bs = v; best = d; } }
  const c0 = best;
  for (let d = c0 - 0.5; d <= c0 + 0.5; d += 0.1) { const v = score(d); if (v > bs) { bs = v; best = d; } }
  if (Math.abs(best) < 1) return canvas; // small tilts: OCR copes, resampling costs more
  const a = best * Math.PI / 180;
  const W = Math.ceil(Math.abs(canvas.width * Math.cos(a)) + Math.abs(canvas.height * Math.sin(a)));
  const H = Math.ceil(Math.abs(canvas.width * Math.sin(a)) + Math.abs(canvas.height * Math.cos(a)));
  const out = document.createElement('canvas'); out.width = W; out.height = H;
  const o = out.getContext('2d');
  o.fillStyle = '#fff'; o.fillRect(0, 0, W, H);
  o.translate(W / 2, H / 2); o.rotate(a); o.drawImage(canvas, -canvas.width / 2, -canvas.height / 2);
  return out;
}

// pdf.js waits for a screen update between drawing steps, and browsers stop those for a tab that isn't shown. While pages
// are drawn for OCR, a step goes on without one when the tab is hidden or none comes within half a second; at all other
// times this passes straight through. (pdf.js's 'print' mode doesn't wait either, but it leaves out marks meant for the
// screen only, such as a black box over a name.)
let drawing = 0;
{
  const ask = window.requestAnimationFrame.bind(window), drop = window.cancelAnimationFrame.bind(window), waiting = new Map();
  window.requestAnimationFrame = (step) => {
    if (!drawing) return ask(step);
    const go = () => { if (waiting.has(id)) { end(); step(performance.now()); } };
    const hidden = () => { if (document.hidden) { const c = new MessageChannel(); c.port1.onmessage = () => { c.port1.close(); go(); }; c.port2.postMessage(0); } };
    const id = ask(go), timer = setTimeout(go, 500);
    // forget every way to go on, the browser's own included: a queued one would keep the page's picture in memory
    const end = () => { waiting.delete(id); drop(id); clearTimeout(timer); document.removeEventListener('visibilitychange', hidden); };
    waiting.set(id, end);
    document.addEventListener('visibilitychange', hidden);
    hidden();
    return id;
  };
  window.cancelAnimationFrame = (id) => (waiting.has(id) ? waiting.get(id)() : drop(id));
}
async function draw(render) {
  drawing++;
  try { return await render(); } finally { drawing--; }
}

async function ocrPage(page, dpi = 300, kind = 'best', say = status) {
  const scale = dpi / 72;
  const vp = page.getViewport({ scale });
  const canvas = document.createElement('canvas');
  canvas.width = Math.ceil(vp.width); canvas.height = Math.ceil(vp.height);
  await draw(() => page.render({ canvasContext: canvas.getContext('2d'), viewport: vp }).promise);
  const w = await loadTess(kind, say);
  const { data } = await w.recognize(deskew(canvas), {}, { tsv: true });
  const words = [];
  for (const row of (data.tsv || '').split('\n').slice(1)) {
    const f = row.split('\t');
    if (f.length < 12 || !f[11].trim() || f[10] === '-1') continue;
    const [x, y, ww, hh] = f.slice(6, 10).map(Number);
    words.push({ x0: x / scale, y0: y / scale, x1: (x + ww) / scale, y1: (y + hh) / scale, t: f[11].trim() });
  }
  return words;
}

// Photos (JPG, PNG, WebP): each image becomes one page, 612 points (US Letter) wide, read with OCR.
const isImage = (f) => /^image\//i.test(f.type) || /\.(jpe?g|png|webp|heic|heif)$/i.test(f.name);
// A problem with the file itself: loading the converter again won't help, so say what is wrong and stop.
class FileProblem extends Error {}
const NOT_OURS = (name) => `${name} isn't a PDF or a photo. Save or print the statement as a PDF, then choose that.`;
async function imageDoc(files) {
  const bmps = [];
  for (const f of files) {
    try { bmps.push(await createImageBitmap(f)); } catch (e) { throw new FileProblem(`${f.name}: this browser can't open that image. Save it as JPG or PNG, or as a PDF from your phone's document scanner.`); }
  }
  return {
    numPages: bmps.length,
    destroy: async () => bmps.forEach((b) => b.close()),
    async getPage(i) {
      const b = bmps[i - 1], W = 612, H = 612 * b.height / b.width;
      return {
        getViewport: ({ scale }) => ({ width: W * scale, height: H * scale, convertToViewportPoint: (x, y) => [x * scale, y * scale] }),
        getTextContent: async () => ({ items: [] }),
        render: ({ canvasContext, viewport }) => ({ promise: (async () => { canvasContext.fillStyle = '#fff'; canvasContext.fillRect(0, 0, viewport.width, viewport.height); canvasContext.drawImage(b, 0, 0, viewport.width, viewport.height); })() }),
      };
    },
  };
}

const parse = (p, input) => JSON.parse(p.globals.get('run')(JSON.stringify(input)));
// Other ways to read a scan that doesn't add up, tried in this order after the first reading.
const REREADS = [[300, 'fast'], [350, 'best'], [350, 'fast'], [200, 'best'], [200, 'fast'], [250, 'best'], [250, 'fast']];
const unsure = (sm) => sm.reconciled === false || (!sm.signUnsure && sm.reconciled == null && (sm.openingBalance == null) !== (sm.closingBalance == null));

// The bytes of a chosen file, or a FileProblem when it is unreadable, empty or plainly not a PDF.
async function pdfBytes(file) {
  let data;
  try { data = new Uint8Array(await file.arrayBuffer()); }
  catch (e) { throw new FileProblem(`${file.name} can't be read. If it is a folder, choose the PDFs inside it. If not, choose the file again.`); }
  if (!data.length) throw new FileProblem(`${file.name} is empty (0 bytes). Download or save it again, then choose the new copy.`);
  if (!/\.pdf$/i.test(file.name) && !new TextDecoder('latin1').decode(data.subarray(0, 1024)).includes('%PDF-')) throw new FileProblem(NOT_OURS(file.name));
  return data;
}

// Opens a PDF with pdf.js. Only a file that really opens is ever uploaded, so this runs before an upload too (`upload`).
async function openPdf(file, live, upload) {
  const lib = await loadPdfjs();
  const data = await pdfBytes(file);
  let noPassword = false;
  const task = lib.getDocument({ data, verbosity: 0, worker: pdfWorker });
  task.onPassword = (cb, reason) => {
    // the server takes no password, and a file that was replaced by a newer one must not ask for one
    const p = upload || !live() ? null : prompt(reason === 2 ? 'Wrong password, try again:' : `"${file.name}" is password-protected. Password (used only in this tab):`);
    if (p === null) { noPassword = true; task.destroy(); } else cb(p);
  };
  try { return await task.promise; }
  catch (e) {
    if (!noPassword) Promise.resolve(task.destroy()).catch(() => {}); // frees the shared worker from this file
    if (noPassword && upload) throw new FileProblem(`${file.name} is locked, so it was not sent to the server. Untick the page pack and choose it again: it is then converted in this browser, which asks for the password.`);
    if (noPassword) throw new FileProblem(`${file.name} is locked, and it can't be read without its password. Choose it again to enter the password.`);
    if (e.name === 'InvalidPDFException') throw new FileProblem(`${file.name} can't be opened: it is damaged, or it isn't really a PDF. Download it from your bank again, or open it in a PDF reader and save a new copy.`);
    throw e;
  }
}

// First reading of one file: { r, again }. `again` is set when a scan doesn't add up: it reads the scanned pages
// in the other ways and returns a reading that does add up, or null. `live()` turns false when newer files were chosen.
// The opened document goes on the `open` list; whoever called closes it.
async function convert(file, live, open) {
  const say = (m) => { if (live()) status(m); };
  const doc = file.images ? await imageDoc(file.images) : await openPdf(file, live);
  open.push(doc);
  const pages = [], ocr = [], pictures = [];
  for (let i = 1; i <= doc.numPages; i++) {
    say(`${file.name}: reading page ${i} of ${doc.numPages}...`);
    if (!live()) return null;
    const page = await doc.getPage(i);
    let ws = await pageWords(page);
    if (await isScan(page, ws)) { say(`${file.name}: page ${i} is scanned, running OCR in your browser...`); ws = await ocrPage(page, 300, 'best', say); ocr.push(i - 1); }
    else pictures.push(...(await pagePictures(page)).map((b) => [i - 1, ...b]));
    pages.push(ws);
  }
  const width = (await doc.getPage(1)).getViewport({ scale: 1 }).width;
  const p = await loadPy(say);
  say(`${file.name}: finding transactions...`);
  const r = parse(p, { pages, width, ocr });
  // a text statement with picture pages (check images): if the text pages reconcile alone, the OCR rows were noise
  if (ocr.length && ocr.length < pages.length && unsure(r.summary)) {
    const r2 = parse(p, { pages: pages.map((w, i) => (ocr.includes(i) ? [] : w)), width, ocr: [] });
    if (r2.summary.reconciled === true && r2.transactions.length) { r2.summary.imagePagesIgnored = ocr.length; return { r: r2, src: { doc, pages: pages.map((w, i) => (ocr.includes(i) ? [] : w)), ocr: [], pictures: [...pictures, ...ocr.map((i) => [i, 0, 0, 9999, 9999])] } }; }
  }
  const src = { doc, pages, ocr, pictures };
  if (!ocr.length || !unsure(r.summary)) return { r, src };
  const again = async (going, tell) => {
    let noFast = false; // the second model could not be loaded: skip its checks, still do the others
    for (const [k, [dpi, kind]] of REREADS.entries()) {
      const check = `check ${k + 2} of ${REREADS.length + 1}`;
      if (kind === 'fast') {
        if (noFast) continue;
        try { await loadTess('fast', () => tell(`${check}, loading a second OCR model (about 4 MB, first time only)`)); }
        catch (e) { console.warn(e); noFast = true; }
        if (!going()) return null;
        if (noFast) continue;
      }
      const alt = pages.slice();
      for (const [j, i] of ocr.entries()) {
        tell(`${check}${ocr.length > 1 ? `, page ${j + 1} of ${ocr.length}` : ''}`);
        alt[i] = await ocrPage(await doc.getPage(i + 1), dpi, kind);
        if (!going()) return null;
      }
      const r2 = parse(p, { pages: alt, width, ocr });
      if (r2.summary.reconciled === true && r2.transactions.length) { r2.summary.ocrRetried = dpi; src.pages = alt; return r2; }
    }
    return null;
  };
  return { r, again, src };
}

// The second look: py/proof.py compares the rows with the words of the page, and review.js asks about whatever it can't show.
let named = 0;
function look(x) {
  if (!x.src.name) { x.src.name = `f${++named}`; py.globals.get('source')(x.src.name, JSON.stringify({ pages: x.src.pages, ocr: x.src.ocr, pictures: x.src.pictures })); }
  const got = JSON.parse(py.globals.get('look')(x.src.name, JSON.stringify(x.r), x.changed ? JSON.stringify(x.before) : ''));
  x.r = got.r;
  review.take(x, got);
}
// Files read by the page pack's server are opened here too: the second look and the pictures of the pages need the pages themselves.
async function sourceOf(doc) {
  const pages = [], ocr = [], pictures = [];
  for (let i = 1; i <= doc.numPages; i++) {
    const page = await doc.getPage(i), ws = await pageWords(page);
    if (await isScan(page, ws)) { ocr.push(i - 1); pages.push([]); } else { pages.push(ws); pictures.push(...(await pagePictures(page)).map((b) => [i - 1, ...b])); }
  }
  return { doc, pages, ocr, pictures };
}
// Entries that stand in two files, and what the visitor said about them. Asked once nothing else is open.
const entriesTwice = () => (results.some(held) ? { asks: [], open: [], gone: new Map() } : review.twice(results, results.said || (results.said = new Map())));
$('#results').addEventListener('click', (e) => {
  const b = e.target.closest('[data-twice]');
  if (!b) return;
  const [n, what] = b.dataset.twice.split(','), q = entriesTwice().asks[n];
  if (!q || q.what === what) return;
  results.said.set(q.id, what);
  if (results.some((x) => x.saved)) results.again = 'You changed something after you saved: download again below.';
  changed(results[0], '#results .ask button, #downloads button');
});
// Nothing can be saved before every question is answered and every page that had to be compared was
const held = (x) => !x.error && (asking(x) || x.checking || (x.r.transactions.length > 0 && review.waiting(x)));

const money = (v) => (v === null || v === undefined ? '' : v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
// rows we changed or flagged while reading a scan; QuickBooks, Xero and OFX files have no column for that note
const noted = (r) => r.transactions.filter((t) => t.note && !t.byHand).length;
// the balances agree, but the statement also prints totals for money in or out and those differ
const offTotals = (s) => s.reconciled === true && s.printedTotalsCheck === 'mismatch';
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// Some statements don't say whether they are a credit card's or a bank account's, and their rows add up either way round. The
// parser then returns both readings, and nothing can be saved until the visitor has said which it is. x.base holds the
// readings, x.picks the answers (one for each account asked about) and x.r the reading in use.
const KEEP = ['ocrRetried', 'imagePagesIgnored', 'textLayerReplaced', 'convertedAt', 'sourceBytes', 'sourceSha256'];
const parts = (x) => (x.base ? x.base.summary.cardOrBankParts : []);
const asking = (x) => parts(x).some((p, i) => !x.picks[i]);
function settle(x, reading) {
  if (reading) { x.r = reading; x.base = reading.summary.readings ? reading : null; }
  if (x.base) answer(x);
  // from here on x.r is a copy of its own that the visitor may correct
  if (!asking(x) && !x.checking && x.r.transactions.length) { review.start(x); look(x); }
}
function answer(x) {
  if (!x.picks || x.picks.length !== parts(x).length) x.picks = parts(x).map(() => null);
  if (asking(x)) { x.r = x.base; return; }
  const from = x.base.summary, pick = review.mix(x.base, x.picks);
  x.r = { ...pick, summary: { ...pick.summary, ...Object.fromEntries(KEEP.filter((k) => k in from).map((k) => [k, from[k]])) } };
}
const KIND = { card: 'credit card', bank: 'bank account' };
// On a card whose minus signs are unclear the same two readings answer another question: 'card' takes a minus as a payment or a refund, 'bank' as a purchase
const MINUS = { card: 'payments or refunds', bank: 'purchases' };
// one row that shows what the answer changes: money out on a card, money in on an account, or the other way round
function example(x, i) {
  const { card, bank } = x.base.summary.readings, own = parts(x)[i].accounts;
  const k = card.transactions.findIndex((c, n) => (!own.length || own.includes(c.account)) && c.amount && bank.transactions[n] && bank.transactions[n].amount === -c.amount);
  if (k < 0) return '';
  if (parts(x)[i].signs) return { row: card.transactions[k], minus: card.transactions[k].amount > 0 };
  const t = card.transactions[k], say = (v) => (v < 0 ? 'money out' : 'money in');
  return ` For example, "${esc(t.description)}" for ${money(Math.abs(t.amount))} is ${say(t.amount)} on a credit card and ${say(-t.amount)} on a bank account.`;
}
// "Is BOOK SHOP for 60.00 a purchase or a refund?": it is a card's statement, but nothing on it shows what its minus signs mean
function minusQuestion(x, n, p, i, btn, whose, fits) {
  if (x.picks[i]) { const other = x.picks[i] === 'card' ? 'bank' : 'card'; return `<p class="told">${whose}mounts with a minus read as ${MINUS[x.picks[i]]}, as you said. ${btn(other, `Change to ${MINUS[other]}`, true)}</p>`; }
  const { row, minus } = example(x, i) || {};
  const what = row ? `Is "${esc(row.description)}" for ${money(Math.abs(row.amount))} a purchase, or a payment or refund?` : 'Are the amounts with a minus purchases, or payments and refunds?';
  // a row without a minus is the other way round
  const [buy, back] = minus === false ? ['card', 'bank'] : ['bank', 'card'];
  return `<div class="ask" role="group" aria-label="Purchase, or payment or refund?"><p><b>${what}</b> ${p.accounts.length && parts(x).length > 1 ? `Account ${p.accounts[0]} is a credit card, but it` : 'This credit card statement'} doesn't show what a minus means${fits ? ', and its rows add up either way' : ''}. Your answer sets money in and money out for all its rows.</p>
<p>${btn(buy, 'Purchase')}${btn(back, 'Payment or refund')}</p></div>`;
}
function question(x, n) {
  return parts(x).map((p, i) => {
    const many = parts(x).length > 1, ending = p.accountEnding ? ` ending ${esc(p.accountEnding)}` : '';
    const which = many ? `account ${p.accounts[0]}${ending && `,${ending},`}` : ending ? `the account${ending}` : 'this statement';
    const fits = Object.values(x.base.summary.readings).every((r) => (p.accounts.length ? r.summary.accounts.filter((a) => p.accounts.includes(a.account)) : [r.summary]).every((a) => a.reconciled));
    const btn = (kind, label, alt) => `<button class="btn${alt ? ' alt' : ''}" data-ask="${n},${i},${kind}">${label}</button>`;
    if (p.signs) return minusQuestion(x, n, p, i, btn, many ? `Account ${p.accounts[0]}${ending && ` (${ending.trim()})`}: a` : 'A', fits);
    if (x.picks[i]) return `<p class="told">${many ? `Account ${p.accounts[0]}${ending && ` (${ending.trim()})`}: read` : 'Read'} as a ${KIND[x.picks[i]]}, as you said. ${btn(x.picks[i] === 'card' ? 'bank' : 'card', `Change to ${KIND[x.picks[i] === 'card' ? 'bank' : 'card']}`, true)}</p>`;
    const open = results.reduce((k, y) => k + parts(y).filter((q, j) => !q.signs && !y.picks[j]).length, 0);
    const first = results.findIndex((y) => parts(y).some((q, j) => !q.signs && !y.picks[j])) === n && parts(x).findIndex((q, j) => !q.signs && !x.picks[j]) === i;
    return `<div class="ask" role="group" aria-label="Credit card or bank account?"><p><b>Is ${which} a credit card or a bank account?</b> It doesn't say${fits ? ', and its rows add up either way' : ''}.${example(x, i)}</p>
<p>${btn('card', 'Credit card')}${btn('bank', 'Bank account')}</p>${first && open > 1 ? `<p>${open === 2 ? 'Both' : `All ${open}`} the same? ${btn('allcard', `${open === 2 ? 'Both' : `All ${open}`} are credit cards`, true)}${btn('allbank', `${open === 2 ? 'Both' : `All ${open}`} are bank accounts`, true)}</p>` : ''}</div>`;
  }).join('');
}
$('#results').addEventListener('click', (e) => {
  const b = e.target.closest('[data-ask]');
  if (!b) return;
  const [n, i, kind] = b.dataset.ask.split(','), x = results[n], saved = x.saved;
  if (kind.startsWith('all')) results.forEach((y) => { if (y.base && asking(y)) { y.picks = y.picks.map((v, j) => v || (parts(y)[j].signs ? null : kind.slice(3))); settle(y); } });
  else if (x.picks[i] === kind) return;       // the same answer again changes nothing
  else { x.picks[i] = kind; settle(x); }
  results.rev = (results.rev || 0) + 1;
  if (saved) results.again = 'You changed an answer after you saved: download again below.';
  try { window.goatcounter && window.goatcounter.count({ path: 'bsc-card-or-bank', title: 'answered card or bank', event: true }); } catch (e1) {}
  render();
  if (results.report) results.report();
  // the next open question, or this file's line with the answer, keeps the keyboard's place
  const next = $('#results .ask button') || $(`#results [data-ask^="${n},${i},"]`);
  if (next) next.focus();
});

// Answers and corrections of the second look
function changed(x, focus) {
  if (x.saved && !results.again) results.again = 'You changed something after you saved: download again below.';
  results.rev = (results.rev || 0) + 1;
  render();
  if (results.report) results.report();
  const el = focus && $(focus);
  if (el) { el.focus({ preventScroll: true }); el.scrollIntoView({ block: 'nearest' }); }
}
$('#results').addEventListener('click', (e) => {
  const b = e.target.closest('[data-rev]');
  if (!b) return;
  const [, n, what, id] = b.dataset.rev.match(/^(\d+),(\w+),(.*)$/s), x = results[n];
  if (what === 'leave') { x.out = !x.out; changed(x); return; }
  const open = what === 'cancel' || what === 'delete' ? null : unsaved(`#results form[data-fix^="${n},"]`)[0];
  if (open) { const p = open.querySelector('.bad'); p.textContent = 'This row is not saved yet: save it, or cancel, before you do something else.'; p.hidden = false; p.scrollIntoView({ block: 'nearest' }); return; }
  if (what === 'cancel' || what === 'delete') document.querySelectorAll(`#results form[data-fix^="${n},"]`).forEach((f) => { f.dataset.done = 1; });
  if (!review.act(x, what, id)) return;
  const editing = x.edit != null;
  if (!['edit', 'cancel', 'add', 'first', 'missing'].includes(what)) look(x);
  changed(x, editing ? `form[data-fix^="${n},"] input` : `#file${n} .ask button, #file${n}`);
});
$('#results').addEventListener('submit', (e) => {
  const f = e.target.closest('form[data-fix]');
  if (!f) return;
  e.preventDefault();
  const [n, k] = f.dataset.fix.split(','), x = results[n], wrong = review.fix(x, k, f), p = f.querySelector('.bad');
  if (wrong) { p.textContent = wrong; p.hidden = false; return; }
  f.dataset.done = 1;
  look(x);
  changed(x, `#file${n} .ask button, #file${n}`);
});
// The pictures of the pages, drawn when they come into view and kept for the next time the list is drawn
async function picture(x, page) {
  const all = x.pics = x.pics || {};
  if (!all[page]) all[page] = (async () => {
    const p = await x.src.doc.getPage(page), one = p.getViewport({ scale: 1 }), vp = p.getViewport({ scale: Math.min(2.5, 1500 / one.width) });
    const c = document.createElement('canvas'); c.width = Math.ceil(vp.width); c.height = Math.ceil(vp.height);
    await draw(() => p.render({ canvasContext: c.getContext('2d'), viewport: vp }).promise);
    const blob = await new Promise((ok) => c.toBlob(ok, 'image/png'));
    return { url: URL.createObjectURL(blob), w: c.width, h: c.height };
  })().then((got) => { all[page].got = got; return got; }, (e) => { delete all[page]; throw e; });
  return all[page];
}
const showPicture = (el, x, page) => {
  const put = (g) => { const i = new Image(g.w, g.h); i.src = g.url; i.alt = `Page ${page} of ${x.name}`; el.replaceChildren(i); };
  const kept = x.pics && x.pics[page] && x.pics[page].got;
  if (kept) put(kept);
  else picture(x, page).then(put, (e) => { console.warn(e); el.textContent = 'This page could not be drawn. Open your statement and compare it there.'; });
};
const near = 'IntersectionObserver' in window ? new IntersectionObserver((list) => list.forEach((i) => { if (i.isIntersecting) { near.unobserve(i.target); i.target.go(); } }), { rootMargin: '600px' }) : { observe: (el) => el.go(), disconnect() {} };
function pictures() {
  near.disconnect();
  for (const el of document.querySelectorAll('#results [data-page]')) {
    const [n, page] = el.dataset.page.split(',').map(Number), x = results[n];
    if (!x.src || !x.src.doc) continue;
    if (el.tagName === 'DETAILS') { const d = el, box = d.querySelector('.pic'); d.addEventListener('toggle', () => { if (d.open) { (x.seen = x.seen || new Set()).add(page); showPicture(box, x, page); } else if (x.seen) x.seen.delete(page); }); if (x.seen && x.seen.has(page)) d.open = true; } else if (x.pics && x.pics[page] && x.pics[page].got) showPicture(el, x, page); else { el.go = () => showPicture(el, x, page); near.observe(el); }
  }
}
// closes the documents and pictures of files that are no longer on the page
function letGo(list) {
  for (const x of list) {
    if (x.src && x.src.doc) Promise.resolve(x.src.doc.destroy()).catch(() => {});
    if (x.src && x.src.name && py) py.runPython(`_src.pop('${x.src.name}', None)`);
    for (const p of Object.values(x.pics || {})) p.then((g) => URL.revokeObjectURL(g.url), () => {});
  }
}

// What was typed into a form and not saved yet. It stays when the list is drawn again, and nothing is agreed to over it.
const formOf = (f) => f.dataset.of || f.dataset.fix;
const unsaved = (forms) => [...document.querySelectorAll(forms)].filter((f) => !f.dataset.done && [...f.elements].some((i) => i.name && i.value !== i.defaultValue));
function render() {
  const typed = new Map(unsaved('#results form[data-whose], #results form[data-fix]').map((f) => [formOf(f), new Map([...f.elements].filter((i) => i.name).map((i) => [i.name, i.value]))]));
  // a correction to an account outlives the panel, which is away while a row is being edited or a question is open
  const drafts = results.drafts || (results.drafts = new Map());
  for (const f of document.querySelectorAll('#results form[data-whose]')) drafts.delete(formOf(f));
  for (const [k, v] of typed) if (k[0] === '[') { drafts.set(k, v); typed.delete(k); }
  const box = $('#results'), down = window.scrollY;
  const at = [...box.querySelectorAll('.wrap, .pic')].map((w) => [w.scrollLeft, w.scrollTop]);
  box.innerHTML = '';
  // the same entries in two files are asked about last, once every row stands as it will be saved
  const same = entriesTwice();
  results.forEach((x) => { x.gone = same.gone; });
  same.asks.forEach((q, n) => box.insertAdjacentHTML('beforeend', `<section class="res" id="twice${n}" tabindex="-1">${review.twiceAsk(q, n)}</section>`));
  for (const [n, x] of results.entries()) {
    const { name, r, checking, error } = x, ask = asking(x);
    if (error) { box.insertAdjacentHTML('beforeend', `<section class="res"><h3>${esc(name)}</h3><p class="bad">Not converted. ${esc(error)}</p></section>`); continue; }
    const s = r.summary;
    const todo = ask || checking ? 0 : review.open(x).length, bare = !(x.facts || []).some((f) => /^Printed/.test(f));
    const badge = checking ? `<span class="bad">First reading, not checked yet: ${s.reconciled === false ? "the rows don't add up to the printed balances or totals" : 'one of the printed balances could not be read'}. We are reading the scan again and will show the questions when that is done.</span>`
      : (s.reconciled === false ? `<span class="bad">The rows don't add up to the printed balances or totals${s.difference ? ` (off by ${money(s.difference)})` : ''}.</span> ` : bare ? '<span class="bad">Nothing printed on it proves the sum of its rows.</span> ' : '')
        + (todo ? `<span class="bad">${todo} thing${todo > 1 ? 's' : ''} to look at before you can save.</span>` : `<span class="ok">${esc(review.facts(x).join('. '))}${review.facts(x).length ? '.' : ''}</span>`);
    if (ask) {
      // no money in or out yet: that is what the answer decides
      const plain = r.transactions.map((t) => `<tr><td>${esc(t.date)}</td><td>${esc(t.description)}</td><td class="n">${money(t.amount == null ? null : Math.abs(t.amount))}</td></tr>`).join('');
      box.insertAdjacentHTML('beforeend', `<section class="res" id="file${n}" tabindex="-1"><h3>${esc(name)}</h3>
<p>${s.transactions} transactions, ${esc(s.firstDate || '?')} to ${esc(s.lastDate || '?')}, ${s.pages} page(s)${s.ocrPages ? `, ${s.ocrPages} scanned` : ''}. Answer below to fill in money in and money out.</p>
${question(x, n)}
<div class="wrap"><table><tr><th>Date</th><th>Description</th><th class="n">Amount</th></tr>${plain}</table></div></section>`);
      continue;
    }
    if (x.out) { box.insertAdjacentHTML('beforeend', `<section class="res" id="file${n}" tabindex="-1"><h3>${esc(name)}</h3><p>Left out: it won't be in what you save. <button class="btn alt" data-rev="${n},leave,">Take it back in</button></p></section>`); continue; }
    const k = noted(r);
    const care = (offTotals(s) ? `<br><span class="bad">The printed totals for money in or out differ from the rows below. Compare them with your statement.</span>` : '')
      + (k ? `<br><span class="bad">We changed or flagged ${k} row${k > 1 ? 's' : ''} while reading this file. Compare ${k > 1 ? 'them' : 'it'} with your statement: look for the grey notes below.</span>` : '')
      + (checking || !r.transactions.length ? '' : '<br><span class="mut">Matching balances prove the amounts together, not every date and description. If a row is wrong, press Edit beside it.</span>');
    const plain = checking || !r.transactions.length, both = s.openingBalance == null && s.closingBalance == null;
    box.insertAdjacentHTML('beforeend', `<section class="res" id="file${n}" tabindex="-1"><h3>${esc(name)}</h3>
<p>${s.transactions} transactions, ${esc(s.firstDate || '?')} to ${esc(s.lastDate || '?')}, ${s.pages} page(s)${s.ocrPages ? `, ${s.ocrPages} scanned` : ''}. ${both ? '' : `Opening ${money(s.openingBalance)} · `}in ${money(s.totalCredits)} · out ${money(s.totalDebits)}${both ? '' : ` · closing ${money(s.closingBalance)}`}. ${r.transactions.length ? badge : ''}${care}</p>
${question(x, n)}${plain ? '' : review.questions(x, n)}${results.length > 1 && todo ? `<p><button class="btn alt" data-rev="${n},leave,">Leave this file out</button></p>` : ''}${plain ? `<div class="wrap"><table>${review.HEAD}${r.transactions.map((t) => review.row(x, n, t, '', true)).join('')}</table></div>` : review.table(x, n)}</section>`);
  }
  pictures();
  box.querySelectorAll('.wrap, .pic').forEach((w, i) => { if (at[i]) [w.scrollLeft, w.scrollTop] = at[i]; });
  if (down) window.scrollTo(0, down);
  const wait = results.some(held) || same.open.length > 0 || !results.some((x) => !x.out && x.r.transactions.length), last = wait ? null : whose(same);
  if (last && drafts.size) { results.fixing = true; if (last.agreed) { results.agreed = null; last.agreed = false; } }
  if (last && !last.agreed) box.insertAdjacentHTML('afterbegin', review.overview(results, last.list, results.fixing));
  if (last) for (const [k, v] of drafts) {
    // the line it was typed on, or the one that now holds the same rows
    const forms = [...box.querySelectorAll('form[data-whose]')], has = JSON.parse(k).map((p) => JSON.stringify(p)), f = forms.find((x) => formOf(x) === k) || forms.find((x) => JSON.parse(formOf(x)).some((p) => has.includes(JSON.stringify(p))));
    drafts.delete(k);
    if (f) for (const [name, t] of v) if (f.elements[name]) f.elements[name].value = t;
  }
  for (const f of box.querySelectorAll('form[data-whose], form[data-fix]')) for (const [name, v] of typed.get(formOf(f)) || []) if (f.elements[name]) f.elements[name].value = v;
  $('#downloads').hidden = wait || !last.agreed;
  toCategories(wait || !last.agreed ? [] : ready(same));
  offerHelp(false);
}

// Paid help, shown only when a file was read but came out wrong or unchecked. Never on a clean result or a load error.
function offerHelp(done) {
  const read = results.filter((x) => !x.error);
  // the server can only help a scan whose balances are printed: a failed check, or one balance read and the other missed
  const scan = read.some(({ r: { summary: s } }) => s.ocrPages && (s.reconciled === false || (s.reconciled !== true && !s.signUnsure && (s.openingBalance == null) !== (s.closingBalance == null))));
  const wrong = read.some((x) => x.r.summary.reconciled === false || !x.r.transactions.length);
  const show = done && (scan || wrong);
  $('#help').hidden = !show;
  if (!show) return false;
  const pack = !!(scan && PACK.buy && !usedServer);
  $('#helpPack').hidden = !pack;
  $('#helpBuy').href = PACK.buy || '#';
  $('#helpTitle').textContent = pack ? "This scan didn't check out. Two ways to try again:" : "This statement didn't check out. We can take it on for you:";
  return true;
}

// the rows of every file as they will be saved: without the entries another file already has
const ready = (same) => results.filter((x) => !x.out && x.r.transactions.length).map((x) => {
  const rows = x.r.transactions.filter((t) => !same.gone.has(t.k)), cut = x.r.transactions.length - rows.length;
  return cut ? { ...x, was: x, r: { ...x.r, transactions: rows }, cut, from: [...new Set(x.r.transactions.filter((t) => same.gone.has(t.k)).map((t) => same.gone.get(t.k).file))] } : x;
});
// The categories (ai-categories.js) get the same rows as the import files, and only after the last look. The list stays the same one until a row changes: categories made from an older list can't be saved.
function toCategories(list) {
  // like export.py: months of one account have the file's currency, accounts their own, or the file's where none has one
  const money = (s, account) => { if (s.sectionKind === 'periods') return s.currency || ''; const own = (s.accounts || []).find((a) => a.account === account); return (own && own.currency) || (own && s.accounts.some((a) => a.currency) ? '' : s.currency) || ''; };
  const rows = list.map((x) => ({ name: x.name, pending: x.r.transactions.filter((t) => t.pending).length, r: { transactions: x.r.transactions.filter((t) => !t.pending).map((t) => ({ ...t, currency: money(x.r.summary, t.account) })) } })), key = JSON.stringify(rows);
  if (key === toCategories.key) return;
  toCategories.key = key; window.rentleyBankResults = rows;
  if (!rows.some((x) => x.r.transactions.length)) $('#ai').hidden = true;
  if (window.rentleyAfterBank) window.rentleyAfterBank(rows);
}
// The accounts as they will be saved, and whether the visitor has said that they are the statement's. Any change asks again.
function whose(same) {
  py.globals.set('_last', JSON.stringify(ready(same).map((x) => [String(results.indexOf(x.was || x)), x.r])));
  const said = py.runPython('json.dumps(export.overview(json.loads(_last)))');
  return { list: JSON.parse(said), said, agreed: results.agreed === said };
}
$('#results').addEventListener('click', (e) => {
  const b = e.target.closest('[data-agree],[data-apart]');
  if (!b) return;
  const last = whose(entriesTwice());
  if (b.dataset.apart) last.list[+b.dataset.apart].parts.forEach(([n, part]) => { review.partOf(results, n, part).keepApart = true; });
  else if (b.dataset.agree === 'yes' && unsaved('#results form[data-whose]').length) { $('#unsaved').hidden = false; return; }
  else if (b.dataset.agree === 'yes') { results.agreed = last.said; results.fixing = false; }
  else results.fixing = true;
  render();
  if (results.report) results.report();
  const el = $(results.agreed === last.said ? '#downloads button' : '#whose input, #whose');
  if (el) el.focus();
});
$('#results').addEventListener('submit', (e) => {
  const f = e.target.closest('form[data-whose]');
  if (!f) return;
  e.preventDefault();
  const line = whose(entriesTwice()).list[+f.dataset.whose], wrong = review.whose(results, line, f.elements.ending.value.trim(), f.elements.currency.value.trim().toUpperCase()), p = f.querySelector('.bad');
  if (wrong) { p.textContent = wrong; p.hidden = false; return; }
  if (results.saved) results.again = 'You changed something after you saved: download again below.';
  results.rev = (results.rev || 0) + 1; f.dataset.done = 1;
  line.names.forEach((n) => look(results[+n]));
  render();
  if (results.report) results.report();
});

function save(bytes, name, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([bytes], { type }));
  a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}

async function download(fmt) {
  const mine = results; // choosing new files replaces this list: then an export still waiting to start is dropped
  const p = await loadPy();
  if (fmt === 'xlsx' && !xlReady) { status('Loading the Excel writer (first time only)...'); await loadXl(); }
  if (mine !== results) return;
  // once more on the rows exactly as they are about to be saved
  results.forEach((x) => { if (!x.error && !x.out && !asking(x) && !x.checking && x.r.transactions.length && x.edit == null) look(x); });
  const again = () => { render(); if (results.report) results.report(); };
  if (results.some(held)) { again(); return; }
  const same = entriesTwice();
  if (same.open.length) { again(); return; }
  if (fmt === 'ofx' && results.filter((x) => !x.out && !x.error && x.r.transactions.length).map(review.askMoney).some(Boolean)) {
    render(); status('An OFX file has to say which currency it is in, and the statement does not show it. Answer the question above the rows, then save again.');
    return;
  }
  const ok = ready(same);
  if (!ok.length) return;
  if (!whose(same).agreed) { again(); return; }
  const base = ok.length === 1 ? ok[0].name.replace(/\.[^.]+$/, '') : 'statements';
  const unfinished = () => (mine.left ? ` ${mine.left === 1 ? 'One more file is' : `${mine.left} more files are`} still being read and not in it.` : '')
    + (mine.some((x) => x.checking) ? ' This is the first reading: the scan is still being checked.' : '');
  const early = unfinished(), rev = mine.rev;
  p.globals.set('_files', JSON.stringify(ok.map((x) => [x.name, { ...x.r, summary: { ...x.r.summary, checks: [...review.facts(x), ...(x.cut ? [`${x.cut} row${x.cut > 1 ? 's' : ''} left out here: also in ${x.from.join(' and ')}`] : [])] } }])));
  const call = {
    xlsx: 'export.to_xlsx([(n, r) for n, r in json.loads(_files)])',
    csv: 'export.to_csv(json.loads(_files))',
    quickbooks: "export.import_files(json.loads(_files), 'quickbooks')",
    xero: "export.import_files(json.loads(_files), 'xero')",
    ofx: "export.import_files(json.loads(_files), 'ofx')",
  }[fmt];
  const out = p.runPython(call).toJs();
  // remember what was saved, so that later rows ask for a new download; files without rows count too
  const saved = () => { mine.saved = true; mine.again = ''; mine.forEach((x) => { x.saved = true; }); };
  const ext = { xlsx: '.xlsx', csv: '.csv' }[fmt];
  const k = ['quickbooks', 'xero', 'ofx'].includes(fmt) ? ok.reduce((n, x) => n + noted(x.r), 0) : 0;
  const warn = k ? ` Check first: ${k} row${k > 1 ? 's have a note' : ' has a note'} above that this file format can't show.` : '';
  const tell = p.runPython(`export.notes(json.loads(_files), '${fmt}')`).toJs().map((x) => ' ' + x).join('');
  const type = { xlsx: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', ofx: 'application/x-ofx' }[fmt] || 'text/csv';
  const n = usedServer ? '' : ' Your statements stayed on this device.';
  const count = () => { try { window.goatcounter && window.goatcounter.count({ path: 'bsc-download-' + fmt, title: fmt, event: true }); } catch (e) {} };
  if (ext) { // one file for everything
    save(out, base + ext, type);
    saved(); count();
    status('Saved ' + base + ext + '.' + n + early + warn + tell);
    return;
  }
  // QuickBooks, Xero and OFX files hold one account each, and QuickBooks Online takes at most 1,000 lines per upload
  for (let k = 0; k < out.length; k++) {
    save(out[k][1], out[k][0], type);
    if (!k) saved();
    if (out.length > 1) await new Promise((ok) => setTimeout(ok, 400));
  }
  count();
  if (mine !== results || early !== unfinished() || rev !== mine.rev) return; // a newer message is up
  const parts = out.some((x) => /-part\d+\.csv$/.test(x[0]));
  const accts = new Set(out.map((x) => x[0].replace(/-part\d+\.csv$/, ''))).size;
  const label = { quickbooks: 'QuickBooks', xero: 'Xero', ofx: 'OFX' }[fmt];
  status((out.length === 1 ? `Saved ${out[0][0]}.` : `Saved ${out.length} ${label} files.`)
    + (accts > 1 ? ` Each holds one account, or one statement where we couldn't tell whether two belong together: import each into the right account.` : '')
    + (parts ? ' QuickBooks Online takes up to 1,000 lines per upload: upload the parts one after another.' : '')
    + (accts === 1 && ok.length > 1 ? ` All ${ok.length} statements look like one account.` : '') + n + early + warn + tell);
}


// ---- Paid page pack (server mode). Off unless the visitor pastes a key and ticks the box. ----
const PACK = { buy: 'https://buy.polar.sh/polar_cl_cE24NxhB9QI683cPubQpg1eJszJir8G4EqVA00936hR', api: 'https://rentley-bsc-pack.rentleyai.workers.dev' };
// The field is authoritative for this tab, including when browser storage is blocked.
const packKey = () => $('#packKey').value.trim();
let usedServer = false;
const packOn = () => !!(PACK.buy && $('#packUse').checked && packKey());
function showPackMode() {
  const on = packOn();
  $('#packWarning').hidden = !on;
  $('#freeMode').hidden = on;
}
// The balance is only ever shown from here, and only the newest question's answer is shown. Every conversion asks again
// when it finishes, so conversions and answers that arrive in another order can't leave an old number on the page.
let packSeq = 0;
async function packBalance(note = '') {
  const seq = ++packSeq, info = (t) => { if (seq === packSeq) $('#packInfo').textContent = t; };
  const k = packKey(); if (!k) { if (!/[?&]paid=/.test(location.search)) $('#packInfo').textContent = ''; return; }
  try {
    const d = await fetch(PACK.api + '/v1/balance', { headers: { 'X-License-Key': k } }).then((r) => r.json());
    info(d.error ? d.error : `${d.pagesLeft} of ${d.pages} pages left${note}`);
  } catch (e) { info('Could not reach the pack server.'); }
}
async function serverConvert(file, live) {
  status(`${file.name}: converting on the server (scans can take a minute)...`);
  const sent = (m) => Object.assign(new Error(m), { sent: true });
  const r = await fetch(PACK.api + '/v1/convert', { method: 'POST', redirect: 'error', headers: { 'X-License-Key': packKey() }, body: file })
    .catch(() => { throw sent('The connection to the server was lost. Check your pages left before you choose the file again'); });
  const d = await r.json().catch(() => null);
  // from here on the file has been sent: every problem must carry the 'sent' mark, or the caller would send it again
  if (!d || !Array.isArray(d.transactions)) throw sent(d && typeof d.error === 'string' && d.error ? d.error : `Server error ${r.status}. Check your pages left before you choose the file again`);
  packBalance(live() ? ` (this file: ${typeof d.pagesCharged === 'number' ? d.pagesCharged : 0})` : '');
  try { window.goatcounter && window.goatcounter.count({ path: 'bsc-pack-convert', title: 'pack convert', event: true }); } catch (e) {}
  const whole = (x) => ({ transactions: x.transactions, summary: { ocrPages: 0, ...x.summary } }), got = whole(d);
  if (got.summary.readings) for (const k of Object.keys(got.summary.readings)) got.summary.readings[k] = whole(got.summary.readings[k]);
  return got;
}
if (PACK.buy) {
  $('#pack').hidden = false; $('#packBuy').href = PACK.buy;
  try { $('#packKey').value = (localStorage.getItem('bsc-pack-key') || '').trim(); } catch (_) {}
  function resetPackMode() {
    $('#packUse').checked = false;
    showPackMode();
  }
  resetPackMode();
  window.addEventListener('pageshow', resetPackMode);
  $('#packUse').addEventListener('change', showPackMode);
  $('#packKey').addEventListener('input', resetPackMode);
  if (packKey() || /[?&]paid=/.test(location.search)) $('#pack').open = true;
  if (/[?&]paid=/.test(location.search) && !packKey()) $('#packInfo').textContent = 'Thanks! Copy your BANK- key from the Polar order page (or the "Access purchase" link in your receipt email) and paste it here.';
  $('#packKey').addEventListener('change', () => {
    try { localStorage.setItem('bsc-pack-key', packKey()); } catch (_) {}
    showPackMode();
    packBalance();
  });
  packBalance();
  $('#helpKey').addEventListener('click', () => { $('#pack').open = true; });
}

async function sha256Hex(file) {
  // fingerprint of the source file, computed locally, for the review log sheet
  try {
    if (!(window.crypto && crypto.subtle)) return null;
    const h = await crypto.subtle.digest('SHA-256', await file.arrayBuffer());
    return [...new Uint8Array(h)].map((x) => x.toString(16).padStart(2, '0')).join('');
  } catch (e) { return null; }
}

// The line under the status that shows the extra checks of a scan, with a way to stop them.
function showCheck(text, stopLabel, stop) {
  const line = $('#check');
  line.hidden = !text;
  if (!text) return;
  if (!line.firstChild) {
    const a = document.createElement('a'); a.href = '#';
    line.append(document.createElement('span'), ' ', a);
  }
  line.firstChild.textContent = text;
  line.lastChild.textContent = stopLabel;
  line.lastChild.onclick = (e) => { e.preventDefault(); stop(); };
}

let run = 0;
const MORE = 'More rows were ready after you saved: download again below.';
async function handle(files, localOnly = false) {
  const open = [], job = { checks: null, localOnly };
  try { await convertAll(files, open, job); }
  finally {
    await job.checks; // a reading that is being stopped may still need its page
    open.forEach((d) => Promise.resolve(d.destroy()).catch(() => {}));
  }
}
async function convertAll(files, open, job) {
  const given = files;
  const mine = ++run, live = () => mine === run; // newer files take over; this run then goes quiet
  // photos chosen together are pages of one statement, in file-name order
  const imgs = files.filter(isImage).sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
  files = files.filter((f) => !isImage(f));
  if (imgs.length) files.push({ name: imgs.length === 1 ? imgs[0].name : `${imgs.length} photos (${imgs[0].name} to ${imgs[imgs.length - 1].name})`, images: imgs });
  letGo(results);
  results = [];
  // decided once for all the files of a run: ticking the box halfway never uploads the rest, unticking it stops uploads
  const server = usedServer = !job.localOnly && packOn();
  toCategories([]);
  showCheck('');
  render();
  results.left = files.length; results.again = '';
  for (const f of files) {
    const read = async () => {
      if (!server || f.images || !packOn()) return convert(f, live, open);
      const doc = await openPdf(f, live, true);
      open.push(doc);
      if (!live()) return null;
      if (!packOn()) return convert(f, live, open);
      const r = await serverConvert(f, live);
      await loadPy();
      const src = await sourceOf(doc);
      if (r.summary.imagePagesIgnored) { src.pictures.push(...src.ocr.map((i) => [i, 0, 0, 9999, 9999])); src.ocr = []; }
      return { r, src };
    };
    const had = open.length;
    try {
      let got;
      try { got = await read(); }
      catch (e1) {
        if (!live()) return;
        if (e1 instanceof FileProblem || e1.sent) throw e1; // a file that went to the server is never sent a second time on its own
        // first runs sometimes fail while the converter downloads; try the file once more before giving up
        console.warn('retrying after', e1);
        status(`${f.name}: something went wrong loading the converter, trying again...`);
        await new Promise((ok) => setTimeout(ok, 1500));
        if (!live()) return;
        got = await read();
      }
      if (!live()) return;
      const { r, again, src } = got;
      // the page's pictures stay available: this document is closed when other files are chosen
      for (const d of open.splice(had)) if (d !== src.doc) Promise.resolve(d.destroy()).catch(() => {});
      const parts = f.images || [f], hashes = [];
      for (const p of parts) hashes.push(await sha256Hex(p));
      const source = { sourceBytes: parts.reduce((k, p) => k + p.size, 0), sourceSha256: hashes.every(Boolean) ? hashes.join(' ') : null };
      if (!live()) return;
      const stamp = (x) => { Object.assign(x.summary, { convertedAt: new Date().toISOString().slice(0, 19) + 'Z' }, source); return x; };
      results.left--;
      const x = { name: f.name, again, stamp, checking: !!again, src };
      settle(x, stamp(r)); results.push(x);
      if (results.saved && r.transactions.length) results.again = MORE;
      render();
      if (r.transactions.length && !server) loadXl().catch(() => {}); // ready before a visitor goes offline
    } catch (e) {
      if (!live()) return;
      results.left--;
      results.push({ name: f.name, r: { transactions: [], summary: { transactions: 0, pages: 0, ocrPages: 0 } }, error: String(e.message || e), file: e instanceof FileProblem });
      render();
      status(e instanceof FileProblem ? e.message : `${f.name}: ${e.message || e}`);
      console.error(e);
      continue;
    }
  }
  const count = () => results.reduce((k, x) => k + x.r.transactions.length, 0);
  const ev = (path) => { try { window.goatcounter && window.goatcounter.count({ path, title: path, event: true }); } catch (e) {} };
  let counted = false;
  const todo = results.filter((x) => x.again);
  if (todo.length) {
    // the first reading is on the page with its downloads; keep checking the scan behind it
    const n1 = count();
    if (n1) { ev('bsc-converted'); counted = true; }
    (results.report = () => status(n1 ? `First reading: ${n1} transactions. ${todo.length > 1 ? `${todo.length} scans don't` : "The scan doesn't"} add up yet, so we are reading ${todo.length > 1 ? 'them' : 'it'} again. You can save when that is done.` : 'The first reading found no transactions.'))();
    let stopped = false, stop;
    const halt = new Promise((ok) => { stop = () => { stopped = true; ok(); }; });
    const going = () => live() && !stopped;
    const label = n1 ? (todo.length > 1 ? 'Stop, use these readings' : 'Stop, use this reading') : 'Stop';
    const checks = job.checks = (async () => {
      for (const x of todo) {
        let better = null;
        try { better = await x.again(going, (at) => { if (going()) showCheck(`Reading ${todo.length > 1 ? x.name : 'the scan'} again: ${at}.`, label, stop); }); }
        catch (e) { console.warn('check failed, keeping the first reading', e); }
        if (!going()) return;
        if (better) {
          if (x.saved && x.r.transactions.length) results.again = 'A later reading of your scan adds up and replaced the one you saved: download it again below.';
          else if (results.saved) results.again = MORE;
        }
        x.checking = false; x.again = null;
        settle(x, better ? x.stamp(better) : x.r === x.base ? x.base : x.r);
        render();
      }
    })();
    await Promise.race([checks, halt]);
    if (!live()) return;
    showCheck('');
    todo.forEach((x) => { if (x.checking) { x.checking = false; x.again = null; settle(x); } });
    render();
  }
  const n = count();
  const failed = results.filter((x) => x.error);
  if (failed.some((x) => x.file)) ev('bsc-file-not-opened');
  if (n ? !counted : failed.length < results.length || !results.length) ev(n ? 'bsc-converted' : 'bsc-nothing-found');
  if (results.some((x) => x.r.summary.reconciled === false)) ev('bsc-not-reconciled');
  if (offerHelp(true)) ev('bsc-help-shown');
  if (results.some(asking)) ev('bsc-card-or-bank-asked');
  results.report = null;
  if (!n && failed.length && failed.every((x) => x.file)) {
    status(failed.length === 1 ? failed[0].error : `None of the ${failed.length} files could be opened. See the reasons below.`);
    return;
  }
  if (!n && failed.length) {
    // a load or read error, not an empty statement: say so and offer a retry with the same files
    $('#status').textContent = `The converter could not finish (${failed.find((x) => !x.file).error}). ${server ? '' : 'This is usually a slow or interrupted download. '}`;
    const a = document.createElement('a'); a.href = '#'; a.textContent = 'Try again';
    a.addEventListener('click', (e) => { e.preventDefault(); handle(given, !server); });
    $('#status').append(a, '.');
    ev('bsc-load-failed');
    return;
  }
  results.report = () => { offerHelp(true); report(n, failed); };
  report(n, failed);
}

// What the visitor is told when every file is read, and again after each answer about a card or a bank account
function report(n, failed) {
  const open = results.reduce((k, x) => k + parts(x).filter((_, i) => !x.picks[i]).length, 0);
  const see = () => { const a = document.createElement('a'); a.href = '#results'; a.textContent = open ? 'Go to the question' : 'See the rows'; $('#status').append(' ', a, '.'); };
  const lost = failed.length ? ` ${failed.length === 1 ? 'One file was' : `${failed.length} files were`} not converted: see the reason below.` : '';
  if (open) {
    status(`${n} transactions read. ${open === 1 ? 'One question' : `${open} questions`} before you can save${results.some((x) => parts(x).some((p, i) => p.signs && !x.picks[i])) ? '.' : ': credit card or bank account?'}${lost}`);
    see();
    return;
  }
  const wait = results.filter((x) => held(x)).reduce((k, x) => k + Math.max(1, review.open(x).length), 0) || entriesTwice().open.length;
  if (wait) {
    status(`${n} transactions read. ${wait === 1 ? 'One thing' : `${wait} things`} to look at before you can save.${lost}`);
    const a = document.createElement('a'); a.href = '#results'; a.textContent = 'Go to the first one';
    a.addEventListener('click', (e) => { const el = $('#results .ask, #results .side .btn'); if (el) { e.preventDefault(); el.scrollIntoView({ block: 'center' }); } });
    $('#status').append(' ', a, '.');
    return;
  }
  const got = results.filter((x) => !x.error && !x.out);
  n = got.reduce((k, x) => k + x.r.transactions.length, 0);
  // the verdict and the rows sit under the download notes, a long way down on a phone, so say it here too
  const sums = got.map((x) => x.r.summary.reconciled), proven = got.every((x) => (x.facts || []).some((f) => /^Printed/.test(f)));
  const verdict = sums.includes(false) ? (got.length > 1 ? " At least one file doesn't add up to its printed balances or totals." : " They don't add up to the printed balances or totals.")
    : proven ? ' They add up to the printed balances or totals.' : got.length > 1 ? " Some files print nothing that proves their sum: you compared their pages." : ' The statement prints nothing that proves their sum: you compared its pages.';
  status(n ? `Done: ${n} transactions.${verdict} ${results.again || ($('#downloads').hidden ? 'One last look before you save: compare the account, currency and dates below with your statement.' : 'Pick a format below.')}${lost}` : 'No transactions found. If this is a bank or card statement, tell us its layout (link below) and we will add it.');
  if (n) see();
}

const drop = $('#drop');
$('#file').addEventListener('change', (e) => { const f = [...e.target.files]; e.target.value = ''; if (f.length) handle(f); });
['dragover', 'dragenter'].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add('over'); }));
['dragleave', 'drop'].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.remove('over'); }));
drop.addEventListener('drop', (e) => { const f = [...e.dataTransfer.files]; if (f.length) handle(f); });
document.querySelectorAll('[data-fmt]').forEach((b) => b.addEventListener('click', () => { const mine = results; download(b.dataset.fmt).catch((e) => { if (mine === results) status('Export failed: ' + e.message); }); }));
$('#sample').addEventListener('click', async (e) => {
  e.preventDefault();
  let b;
  try { b = await fetch('/samples/sample-bank-statement.pdf').then((r) => { if (!r.ok) throw new Error(r.status); return r.blob(); }); }
  catch (e1) { status('The sample could not be downloaded. Check your connection and try again.'); return; }
  // The free sample must never use a customer's paid pages.
  handle([new File([b], 'sample-bank-statement.pdf', { type: 'application/pdf' })], true);
});
