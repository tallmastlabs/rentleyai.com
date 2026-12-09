// JSON formatter and validator. MIT licence. Runs entirely in the browser.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let sent = false;
/** Small strict JSON scanner used to find the error position when the browser's message has none. */
function locate(t) {
  let i = 0; const n = t.length;
  const fail = (msg) => { throw { pos: i, msg: t[i] === '/' && (t[i + 1] === '/' || t[i + 1] === '*') ? 'comments are not allowed in JSON' : msg }; };
  const ws = () => { while (i < n && ' \t\n\r'.includes(t[i])) i++; };
  const str = () => { i++; while (i < n && t[i] !== '"') { if (t[i] === '\\') { i++; if (t[i] === 'u') { if (!/^[0-9a-fA-F]{4}$/.test(t.slice(i + 1, i + 5))) fail('a \\u escape needs 4 hex digits'); i += 4; } else if (!'"\\/bfnrt'.includes(t[i]) || i >= n) fail('a backslash starts an escape that JSON does not allow'); } else if (t.charCodeAt(i) < 32) fail('a line break or control character inside a string'); i++; } if (i >= n) fail('a string is never closed'); i++; };
  const val = (d) => {
    ws(); const c = t[i];
    if (c === '"') return str();
    if (c === '{') { i++; ws(); if (t[i] === '}') { i++; return; } for (;;) { ws(); if (t[i] !== '"') fail(t[i] === "'" ? 'single quotes are used where JSON needs double quotes' : t[i] === '}' ? 'a trailing comma before }' : 'a key is not in double quotes'); str(); ws(); if (t[i] !== ':') fail('a colon is missing after a key'); i++; val(d + 1); ws(); if (t[i] === ',') { i++; continue; } if (t[i] === '}') { i++; return; } fail(i >= n ? 'the text ends before the object is closed' : 'a comma or } is missing'); } }
    if (c === '[') { i++; ws(); if (t[i] === ']') { i++; return; } for (;;) { ws(); if (t[i] === ']') fail('a trailing comma before ]'); val(d + 1); ws(); if (t[i] === ',') { i++; continue; } if (t[i] === ']') { i++; return; } fail(i >= n ? 'the text ends before the array is closed' : 'a comma or ] is missing'); } }
    if (c === "'") fail('single quotes are used where JSON needs double quotes');
    const m = /^-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?|^true|^false|^null/.exec(t.slice(i, i + 400));
    if (!m) fail(i >= n ? 'the text ends where a value was expected' : c === '/' ? 'comments are not allowed in JSON' : 'this is not a valid value (strings need double quotes; use true, false or null)');
    i += m[0].length;
  };
  try { val(0); ws(); if (i < n) fail(t[i] === '/' ? 'comments are not allowed in JSON' : 'extra text after the end of the JSON'); return null; } catch (e) { if (e && e.pos !== undefined) return e; throw e; }
}
/** Where the JSON is invalid, as {line, col, pos, msg}, or null when valid. */
function validate(t) {
  try { JSON.parse(t); return null; } catch (e) {
    const l = locate(t) || { pos: 0, msg: e.message };
    const before = t.slice(0, l.pos).split('\n');
    return { line: before.length, col: before[before.length - 1].length + 1, pos: l.pos, msg: l.msg };
  }
}
/** Re-indent valid JSON text token by token, so numbers and strings stay exactly as written. indent '' = minify. */
function reformat(t, indent) {
  let out = ''; let depth = 0; let i = 0; const n = t.length; const nl = (d) => (indent ? '\n' + indent.repeat(d) : '');
  let emptyCheck = (j) => { while (j < n && /\s/.test(t[j])) j++; return t[j]; };
  while (i < n) {
    const c = t[i];
    if (c === '"') { let j = i + 1; while (j < n && t[j] !== '"') j += t[j] === '\\' ? 2 : 1; out += t.slice(i, j + 1); i = j + 1; continue; }
    if (/\s/.test(c)) { i++; continue; }
    if (c === '{' || c === '[') {
      const close = c === '{' ? '}' : ']';
      if (emptyCheck(i + 1) === close) { out += c + close; i = t.indexOf(close, i + 1) + 1; continue; }
      depth++; out += c + nl(depth); i++; continue;
    }
    if (c === '}' || c === ']') { depth--; out += nl(depth) + c; i++; continue; }
    if (c === ',') { out += ',' + nl(depth); i++; continue; }
    if (c === ':') { out += indent ? ': ' : ':'; i++; continue; }
    let j = i; while (j < n && !/[\s,:\]}]/.test(t[j])) j++; out += t.slice(i, j); i = j;
  }
  return out;
}
function sortKeys(v) { if (Array.isArray(v)) return v.map(sortKeys); if (v && typeof v === 'object') return Object.fromEntries(Object.keys(v).sort().map((k) => [k, sortKeys(v[k])])); return v; }
function stats(t) { let o = 0, a = 0, d = 0, md = 0; for (let i = 0; i < t.length; i++) { const c = t[i]; if (c === '"') { i++; while (i < t.length && t[i] !== '"') i += t[i] === '\\' ? 2 : 1; continue; } if (c === '{') { o++; md = Math.max(md, ++d); } else if (c === '[') { a++; md = Math.max(md, ++d); } else if (c === '}' || c === ']') d--; } return { o, a, md }; }
function run(kind) {
  const t0 = performance.now(); const raw = $('#in').value.replace(/^﻿/, ''); const t = raw.trim();
  $('#err').hidden = true;
  if (!t) { $('#out').value = ''; $('#status').textContent = ''; return; }
  const bad = validate(t);
  if (bad) {
    $('#out').value = '';
    const lines = t.split('\n'); const L = lines[(bad.line || 1) - 1] ?? '';
    $('#err').hidden = false;
    $('#err').textContent = `Not valid JSON at line ${bad.line}, column ${bad.col}. Problem: ${bad.msg}.\n\n${L.slice(Math.max(0, (bad.col || 1) - 60), (bad.col || 1) + 40)}\n${' '.repeat(Math.min(59, (bad.col || 1) - 1))}^` ;
    $('#status').textContent = '';
    if (bad.pos !== null) { const ta = $('#in'); const off = raw.length - raw.trimStart().length; ta.focus(); ta.setSelectionRange(off + bad.pos, off + bad.pos + 1); }
    ev('jsonfmt-invalid'); return;
  }
  const ind = $('#indent').value === 'tab' ? '\t' : ' '.repeat(+$('#indent').value);
  let out;
  if (kind === 'min') out = reformat(t, '');
  else if ($('#sort').checked) out = JSON.stringify(sortKeys(JSON.parse(t)), null, ind);
  else out = reformat(t, ind);
  $('#out').value = out;
  const s = stats(t);
  $('#status').textContent = `Valid JSON. ${s.o.toLocaleString()} objects, ${s.a.toLocaleString()} arrays, nested ${s.md} deep. ${t.length.toLocaleString()} → ${out.length.toLocaleString()} characters. Took ${Math.round(performance.now() - t0)} ms.`;
  if (!sent) { sent = true; ev('jsonfmt-format'); }
}
$('#fmt').onclick = () => run('fmt');
$('#min').onclick = () => { run('min'); ev('jsonfmt-minify'); };
$('#indent').onchange = () => $('#out').value && run('fmt');
$('#sort').onchange = () => $('#out').value && run('fmt');
$('#file').onchange = async (e) => { const f = e.target.files[0]; if (f) { $('#in').value = await f.text(); run('fmt'); ev('jsonfmt-file'); } };
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText($('#out').value); $('#status').textContent = 'Copied.'; } catch { $('#out').select(); } ev('jsonfmt-copy'); };
$('#dl').onclick = () => { const u = URL.createObjectURL(new Blob([$('#out').value], { type: 'application/json' })); const a = document.createElement('a'); a.href = u; a.download = 'formatted.json'; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); ev('jsonfmt-download'); };
$('#ex').onclick = () => { $('#in').value = '{"order":{"id":1234567890123456789,"total":120.00,"items":[{"sku":"A-100","qty":2},{"sku":"B-220","qty":1}],"note":"Leave at the door","tags":[]}}'; run('fmt'); ev('jsonfmt-example'); };
$('#exbad').onclick = () => { $('#in').value = "{\n  \"name\": \"Ada\",\n  \"city\": 'Boston',\n  \"zip\": \"02139\",\n}"; run('fmt'); };
window.__jsonfmt = { validate, reformat, locate };
