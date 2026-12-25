// Keeps the zeros of a CSV when it goes to Excel. MIT licence. Runs entirely in the browser; nothing is sent anywhere.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
function sniffDelimiter(text) {
  // Blank out quoted cells first so commas, semicolons and line breaks inside quotes don't count.
  const lines = text.slice(0, 65536).replace(/"(?:[^"]|"")*"/g, '""').split(/\r?\n/, 6).slice(0, 5).filter((l) => l.length);
  let best = ',', bestScore = 0;
  for (const d of [',', ';', '\t', '|']) {
    const counts = lines.map((l) => l.split(d).length - 1);
    const min = Math.min(...counts);
    // In a tie, a separator is rarely followed by a space, and a comma in a sentence nearly always is.
    const score = min > 0 ? min * 10 + (counts.every((c) => c === counts[0]) ? 5 : 0) + (lines.some((l) => l.includes(d + ' ')) ? 0 : 2) : 0;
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
// Minimal .xlsx writer. A column in asText is written as text from top to bottom; elsewhere plain numbers stay numbers.
function xlsxBlob(columns, rows, asText) {
  const enc = new TextEncoder();
  const esc = (v) => String(v).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const col = (i) => { let s = ''; i++; while (i) { const m = (i - 1) % 26; s = String.fromCharCode(65 + m) + s; i = Math.floor((i - 1) / 26); } return s; };
  const isNum = (v) => typeof v === 'number' ? Number.isFinite(v) : !/^-0(\.0+)?$/.test(v) && /^-?(0|[1-9]\d{0,14})(\.\d{1,15})?$/.test(v) && String(v).replace(/[-.]/g, '').length <= 15;
  const cell = (v, r, c) => {
    const ref = col(c) + r; if (v == null || v === '') return '';
    if (typeof v === 'boolean') return `<c r="${ref}" t="b"><v>${v ? 1 : 0}</v></c>`;
    if (!asText.has(c) && isNum(v)) return `<c r="${ref}"><v>${v}</v></c>`;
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

const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
const MONTH_NAMES = 'january february march april may june july august september october november december'.split(' ');
/** 3-4, 3/4, MAR1 or 4-MAR as the day Excel reads in it with US settings ("4-Mar"), or ''. 11-53 is a month ("Nov-53"). Full dates with a year are left alone, and so is 2-29, which is a day only in leap years. */
function asDay(t) {
  let m = /^(\d{1,2})[-/](\d{1,2})$/.exec(t); let mon; let day;
  if (m) {
    mon = Number(m[1]); day = Number(m[2]);
    // No such day, so it is read as month and year: 11-53 is Nov-53.
    if (mon >= 1 && mon <= 12 && day > 31) return `${MONTHS[mon - 1][0].toUpperCase()}${MONTHS[mon - 1].slice(1)}-${m[2]}`;
  }
  else {
    const w = /^([a-z]{3,9})[-/ ]?(\d{1,2})$/i.exec(t) || (m = /^(\d{1,2})[-/ ]?([a-z]{3,9})$/i.exec(t)) && [t, m[2], m[1]];
    if (!w) return '';
    const n = w[1].toLowerCase(); mon = (n === 'sept' ? 8 : Math.max(MONTHS.indexOf(n), MONTH_NAMES.indexOf(n))) + 1; day = Number(w[2]);
  }
  if (mon < 1 || mon > 12 || day < 1 || day > [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mon - 1]) return '';
  return `${day}-${MONTHS[mon - 1][0].toUpperCase()}${MONTHS[mon - 1].slice(1)}`;
}
/** Why Excel would change this value: 'zero' (leading zero), 'long' (16 digits or more), 'sci' (1E5), 'day' (3-4) or ''. */
function risk(v) {
  const t = String(v).trim();
  if (/^[+-]?0\d+([.,]\d+)?$/.test(t)) return 'zero';
  if (/^[+-]?\d+(\.\d+)?$/.test(t) && t.replace(/\D/g, '').replace(/^0+/, '').length > 15) return 'long';
  if (/^[+-]?\d+(\.\d+)?e[+-]?\d+$/i.test(t)) return 'sci';
  if (asDay(String(v))) return 'day'; // not trimmed: a space in front already stops Excel
  return '';
}
/** Excel keeps 15 digits of a number, not counting the zeros in front; the rest turn into zeros. */
const fifteen = (t) => { let n = 0; return t.replace(/\d/g, (d) => ((n || d !== '0') && ++n > 15 ? '0' : d)); };
/** What is left of a value once Excel has turned it into a number. */
function afterExcel(v) {
  const t = String(v).trim(); const k = risk(v);
  if (k === 'zero') return fifteen(t.replace(/^([+-]?)0+(?=\d)/, '$1').replace(/^\+/, ''));
  if (k === 'long') return fifteen(t.replace(/^\+/, ''));
  if (k === 'sci') return String(Number(t));
  if (k === 'day') return asDay(t);
  return t;
}
function check(p) {
  const asText = new Set(); const n = { zero: 0, long: 0, sci: 0, day: 0 };
  p.rows.forEach((r) => p.head.forEach((h, c) => { const k = risk(r[h]); if (k) { n[k]++; if (k !== 'day') asText.add(c); /* 3-4 is no plain number, so it is written as text anyway; real numbers beside it stay numbers */ } }));
  return { asText, n };
}
/** Excel saves many CSV files in the old Windows alphabet, not UTF-8: read those too. */
function decode(buf) {
  const u = new Uint8Array(buf);
  if (u[0] === 0xff && u[1] === 0xfe) return new TextDecoder('utf-16le').decode(buf);
  try { return new TextDecoder('utf-8', { fatal: true }).decode(buf); } catch { return new TextDecoder('windows-1252').decode(buf); }
}
const SAMPLE = 'Customer,ZIP,Order number,Paid\nMaya,02139,4400123412341239,19.90\nTheo,07030,4400123412341247,42.00\nInes,01890,4400123412341255,8.50\nSam,00501,4400123412341268,27.25\n';
const PARTS_SAMPLE = 'Part,Bin,Qty\n3-4,A7,12\n10-24,B2,40\nMAR1,C9,5\n';
let cur = null;
const some = (n, one, many) => `${n.toLocaleString('en-US')} ${n === 1 ? one : many}`;
function show(name, text, sample) {
  const out = $('#out'); const msg = $('#msg'); out.hidden = true; msg.textContent = '';
  const p = parseCsv(text);
  if (p.openLine) { msg.textContent = `A quote mark opened on line ${p.openLine} never closes, so the rest of the file can't be read safely. Fix that line and drop the file again.`; return; }
  if (!p.rows.length) { msg.textContent = 'I found no rows under a heading line in that file.'; return; }
  if (p.head.length > 16384) { msg.textContent = 'That file has more columns than one Excel sheet can hold (16,384).'; return; }
  if (p.rows.length > 1048575) { msg.textContent = 'That file has more rows than one Excel sheet can hold (1,048,576).'; return; }
  const k = check(p); cur = { name, p, k };
  const t = k.n.zero + k.n.long + k.n.sci + k.n.day;
  const parts = [k.n.zero && some(k.n.zero, 'value that starts with a zero', 'values that start with a zero'), k.n.long && some(k.n.long, 'number of 16 digits or more', 'numbers of 16 digits or more'), k.n.sci && some(k.n.sci, 'code that looks like 1E5', 'codes that look like 1E5'), k.n.day && some(k.n.day, 'code that Excel can read as a date, like 3-4', 'codes that Excel can read as dates, like 3-4')].filter(Boolean);
  $('#say').textContent = t ? `${sample ? 'In this example, ' : ''}${t === 1 ? '1 value' : `${t.toLocaleString('en-US')} values`} could have changed. All kept.` : 'No lost zeros, 16-digit numbers, 1E5 codes or codes like 3-4 (Excel can read that as 4-Mar) to rescue here. Full dates such as 12/24/2026 are saved as text, exactly as typed.';
  $('#why').textContent = parts.join(', ');
  const tb = $('#tab'); tb.textContent = '';
  const tr = document.createElement('tr'); p.head.forEach((h) => { const e = document.createElement('th'); e.textContent = h; tr.append(e); }); tb.append(tr);
  // Rows with something to show come first in the preview; the file keeps its own order.
  const hit = p.rows.filter((r) => p.head.some((h) => risk(r[h]))); const rows = (hit.length ? hit : p.rows).slice(0, 8);
  for (const r of rows) {
    const e = document.createElement('tr');
    p.head.forEach((h) => { const d = document.createElement('td'); const k1 = risk(r[h]); d.textContent = r[h]; if (k1) { d.className = 'kept'; const s = document.createElement('s'); s.textContent = afterExcel(r[h]); d.append(s); } e.append(d); });
    tb.append(e);
  }
  $('#more').textContent = `${some(p.rows.length, 'row', 'rows')} in the file${p.rows.length > rows.length ? `, ${rows.length} shown` : ''}. Crossed out: what Excel makes of it if it converts.`;
  $('#save').textContent = sample ? 'Save the example as Excel' : 'Save as Excel';
  out.hidden = false; ev(sample ? 'zeros-example' : 'zeros-file');
}
async function take(f) {
  if (!f) return;
  if (/\.xlsx?$/i.test(f.name)) { $('#out').hidden = true; $('#msg').textContent = 'That is already an Excel file. If the zeros are gone there, they are gone for good: go back to the CSV it came from and drop that here.'; return; }
  show(f.name, decode(await f.arrayBuffer()), false); $('#out').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}
if (typeof window !== 'undefined' && document.querySelector('#drop')) {
  const drop = $('#drop'); const inp = $('#file');
  inp.addEventListener('change', () => { take(inp.files[0]); inp.value = ''; });
  for (const n of ['dragenter', 'dragover']) addEventListener(n, (e) => { e.preventDefault(); drop.classList.add('over'); });
  addEventListener('dragleave', (e) => { if (!e.relatedTarget) drop.classList.remove('over'); });
  addEventListener('drop', (e) => { e.preventDefault(); drop.classList.remove('over'); take(e.dataTransfer.files[0]); });
  $('#eg').addEventListener('click', () => parts ? show('parts.csv', PARTS_SAMPLE, true) : show('customers.csv', SAMPLE, true));
  $('#save').addEventListener('click', () => {
    const b = xlsxBlob(cur.p.head, cur.p.rows, cur.k.asText); const a = document.createElement('a');
    a.href = URL.createObjectURL(b); a.download = cur.name.replace(/\.[a-z0-9]+$/i, '') + '.xlsx'; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); ev('zeros-save');
  });
  // Browsers built into apps such as TikTok and Instagram don't save files, and on an iPhone the file can replace this page.
  // So say it before a file is chosen, and hand over the address instead.
  const ua = navigator.userAgent;
  const inApp = /; wv\)|musical_ly|BytedanceWebview|Instagram|FBAN|FBAV|FB_IAB/i.test(ua) || (/iPhone|iPad|iPod/.test(ua) && !/Safari\//.test(ua) && !navigator.standalone);
  // rentleyai.com/parts opens this page with ?for=parts: the same tool, introduced for part numbers instead of ZIP codes.
  const parts = new URLSearchParams(location.search).get('for') === 'parts';
  const end = parts ? 'where 3-4 stays 3-4' : 'with every zero still in it';
  if (parts) {
    $('h1').textContent = 'Excel can turn part numbers into dates.'; document.title = 'Keep part numbers like 3-4 in a CSV';
    const i = $('.top img'); i.src = 'parts.jpg'; i.alt = 'A green press marked AUTO DATE about to stamp the part number 3-4';
    $('#lead').textContent = `Drop your CSV here and save it as an Excel file ${end}.`;
    $('#adr').value = 'https://rentleyai.com/zeros/?for=parts&ref=sent';
    $('#nosave b').textContent = 'To save your own file, open rentleyai.com/parts on your computer.';
  }
  const adr = $('#adr'); const url = adr.value;
  if (inApp) {
    $('#lead').textContent = 'On your computer, drop a CSV on this page and save it as an Excel file ' + end + '.';
    $('#gh').textContent = 'This page looks open inside an app';
    $('#gp').textContent = 'Apps like TikTok and Instagram often can’t save the Excel file. Open this address on your computer, or use the app’s menu to open the page in your phone’s own browser.';
    drop.hidden = $('#save').hidden = $('#tri').hidden = true; $('#get').hidden = $('#nosave').hidden = false;
  }
  const copied = async () => {
    try { adr.focus({ preventScroll: true }); adr.select(); adr.setSelectionRange(0, url.length); if (document.execCommand('copy')) return true; } catch (e) { /* try the newer way */ }
    try { await navigator.clipboard.writeText(url); return true; } catch (e) { return false; }
  };
  const copy = async () => {
    $('#get').hidden = false; $('#gm').textContent = '';
    $('#gm').textContent = (await copied()) ? 'Link copied. Paste it into a message to yourself.' : 'This browser won’t copy. Hold your finger on the address to copy it, or type rentleyai.com/' + (parts ? 'parts' : 'zeros') + ' on your computer.';
  };
  $('#copy').addEventListener('click', () => { ev('zeros-copy'); copy(); });
  $('#send').addEventListener('click', async () => {
    ev('zeros-send'); const t = performance.now();
    if (navigator.share) {
      // A share that fails at once was refused by the app, not cancelled by the person.
      try { await navigator.share({ title: parts ? 'Keep part numbers in a CSV' : 'Keep the zeros in a CSV', url }); return; } catch (e) { if (e && e.name === 'AbortError' && performance.now() - t > 700) return; }
    }
    copy();
  });
  window.__zeros = { parseCsv, check, risk, afterExcel, xlsxBlob, decode };
}
