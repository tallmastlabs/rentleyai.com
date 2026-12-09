// WebMCP tools for Rentley's free text tools.
// When a browser agent (such as Gemini in Chrome) supports WebMCP, it can call
// these tools directly instead of clicking through the page. Everything runs in
// this tab; nothing is sent anywhere. Browsers without WebMCP ignore this file.
// Spec status: Chrome origin trial (https://developer.chrome.com/docs/ai/webmcp/imperative-api).
// Each page lists the tools it offers: <script src="/webmcp.js" data-tools="extract_emails"></script>
(function () {
  'use strict';

  function lines(text) { return String(text == null ? '' : text).split(/\r?\n/); }

  function removeDuplicateLines({ text, ignoreCase = false, trim = true, dropEmpty = false }) {
    const seen = new Set(); const out = []; let removed = 0;
    for (const raw of lines(text)) {
      const l = trim ? raw.trim() : raw;
      if (dropEmpty && !l) { removed++; continue; }
      const k = ignoreCase ? l.toLowerCase() : l;
      if (seen.has(k)) { removed++; continue; }
      seen.add(k); out.push(l);
    }
    return { text: out.join('\n'), kept: out.length, removed };
  }

  function sortLines({ text, order = 'asc', numeric = false, ignoreCase = true, unique = false }) {
    let ls = lines(text);
    if (unique) ls = [...new Set(ls)];
    const coll = new Intl.Collator(undefined, { numeric, sensitivity: ignoreCase ? 'base' : 'variant' });
    ls.sort(coll.compare);
    if (order === 'desc') ls.reverse();
    return { text: ls.join('\n'), lines: ls.length };
  }

  function extractEmails({ text, unique = true }) {
    const m = String(text || '').match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}/g) || [];
    const emails = unique ? [...new Set(m.map((e) => e.toLowerCase()))] : m;
    return { emails, count: emails.length };
  }

  function extractUrls({ text, unique = true }) {
    const m = (String(text || '').match(/\bhttps?:\/\/[^\s<>"'()]+/gi) || []).map((u) => u.replace(/[.,;:!?\]]+$/, ''));
    const urls = unique ? [...new Set(m)] : m;
    return { urls, count: urls.length };
  }

  function formatJson({ json, indent = 2, minify = false }) {
    let v;
    try { v = JSON.parse(json); } catch (e) { return { valid: false, error: e.message }; }
    return { valid: true, json: minify ? JSON.stringify(v) : JSON.stringify(v, null, Math.max(0, Math.min(8, indent | 0))) };
  }

  function parseCsv(text, delim) {
    const rows = []; let row = []; let f = ''; let q = false; const s = String(text || '');
    if (!delim) { const first = s.split(/\r?\n/, 1)[0]; delim = [',', ';', '\t', '|'].sort((a, b) => first.split(b).length - first.split(a).length)[0]; }
    for (let i = 0; i < s.length; i++) {
      const c = s[i];
      if (q) {
        if (c === '"') { if (s[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c;
      } else if (c === '"') q = true;
      else if (c === delim) { row.push(f); f = ''; }
      else if (c === '\n' || c === '\r') { if (c === '\r' && s[i + 1] === '\n') i++; row.push(f); rows.push(row); row = []; f = ''; }
      else f += c;
    }
    if (f !== '' || row.length) { row.push(f); rows.push(row); }
    return rows.filter((r) => r.length > 1 || r[0] !== '');
  }

  function csvToJson({ csv, delimiter }) {
    const rows = parseCsv(csv, delimiter);
    if (!rows.length) return { rows: [], count: 0 };
    const head = rows[0].map((h, i) => h.trim() || `column_${i + 1}`);
    const out = rows.slice(1).map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] == null ? '' : r[i]])));
    return { rows: out, count: out.length, columns: head };
  }

  function compareTwoLists({ listA, listB, ignoreCase = true, trim = true }) {
    const norm = (l) => { let v = trim ? l.trim() : l; return ignoreCase ? v.toLowerCase() : v; };
    const build = (t) => { const m = new Map(); for (const l of lines(t)) { const k = norm(l); if (k && !m.has(k)) m.set(k, trim ? l.trim() : l); } return m; };
    const a = build(listA), b = build(listB);
    const onlyA = [...a].filter(([k]) => !b.has(k)).map(([, v]) => v);
    const onlyB = [...b].filter(([k]) => !a.has(k)).map(([, v]) => v);
    const both = [...a].filter(([k]) => b.has(k)).map(([, v]) => v);
    return { onlyInA: onlyA, onlyInB: onlyB, inBoth: both, counts: { a: a.size, b: b.size, onlyInA: onlyA.length, onlyInB: onlyB.length, inBoth: both.length } };
  }

  function diffText({ left, right, ignoreWhitespace = false }) {
    const A = lines(left), B = lines(right);
    if (A.length * B.length > 4e6) return { error: 'Texts too long for this tool (limit about 2,000 x 2,000 lines). Use the page instead.' };
    const k = (l) => (ignoreWhitespace ? l.replace(/\s+/g, ' ').trim() : l);
    const n = A.length, m = B.length; const L = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1));
    for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i][j] = k(A[i]) === k(B[j]) ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
    const out = []; let i = 0, j = 0, add = 0, del = 0;
    while (i < n || j < m) {
      if (i < n && j < m && k(A[i]) === k(B[j])) { out.push('  ' + A[i]); i++; j++; }
      else if (i < n && (j >= m || L[i + 1][j] >= L[i][j + 1])) { out.push('- ' + A[i]); i++; del++; }
      else { out.push('+ ' + B[j]); j++; add++; }
    }
    return { identical: add === 0 && del === 0, added: add, removed: del, diff: out.join('\n') };
  }

  const str = (d) => ({ type: 'string', description: d });
  const bool = (d) => ({ type: 'boolean', description: d });
  const RO = { readOnlyHint: true };

  const TOOLS = {
    remove_duplicate_lines: {
      description: 'Remove duplicate lines from a block of text, keeping the first copy of each line in its original order. Runs locally in the page.',
      inputSchema: { type: 'object', properties: { text: str('The text, one item per line.'), ignoreCase: bool('Treat lines that differ only in letter case as duplicates.'), trim: bool('Ignore spaces at the start and end of lines (default true).'), dropEmpty: bool('Also remove empty lines.') }, required: ['text'] },
      run: removeDuplicateLines,
    },
    sort_lines: {
      description: 'Sort the lines of a block of text alphabetically or in natural number order. Runs locally in the page.',
      inputSchema: { type: 'object', properties: { text: str('The text, one item per line.'), order: { type: 'string', enum: ['asc', 'desc'], description: 'A to Z (asc) or Z to A (desc).' }, numeric: bool('Sort numbers by value, so 2 comes before 10.'), ignoreCase: bool('Ignore letter case (default true).'), unique: bool('Also remove exact duplicate lines.') }, required: ['text'] },
      run: sortLines,
    },
    extract_emails: {
      description: 'Find every email address in a block of text or HTML and return them as a list. Runs locally in the page.',
      inputSchema: { type: 'object', properties: { text: str('Text, HTML or CSV to search.'), unique: bool('Return each address once, lowercased (default true).') }, required: ['text'] },
      run: extractEmails,
    },
    extract_urls: {
      description: 'Find every http and https link in a block of text or HTML and return them as a list. Runs locally in the page.',
      inputSchema: { type: 'object', properties: { text: str('Text, HTML or Markdown to search.'), unique: bool('Return each link once (default true).') }, required: ['text'] },
      run: extractUrls,
    },
    format_json: {
      description: 'Validate JSON and return it pretty-printed or minified, or the parse error if it is invalid. Runs locally in the page.',
      inputSchema: { type: 'object', properties: { json: str('The JSON text.'), indent: { type: 'integer', description: 'Spaces per indent level (default 2).' }, minify: bool('Return it on one line instead.') }, required: ['json'] },
      run: formatJson,
    },
    csv_to_json: {
      description: 'Convert CSV text (comma, semicolon, tab or pipe separated, first row is the header) to a JSON array of objects. Runs locally in the page.',
      inputSchema: { type: 'object', properties: { csv: str('The CSV text including the header row.'), delimiter: str('Optional separator; detected from the header row if left out.') }, required: ['csv'] },
      run: csvToJson,
    },
    compare_two_lists: {
      description: 'Compare two lists (one item per line) and return the items only in list A, only in list B, and in both. Ignores case and surrounding spaces by default. Runs locally in the page.',
      inputSchema: { type: 'object', properties: { listA: str('First list, one item per line.'), listB: str('Second list, one item per line.'), ignoreCase: bool('Treat items that differ only in case as the same (default true).'), trim: bool('Ignore spaces around items (default true).') }, required: ['listA', 'listB'] },
      run: compareTwoLists,
    },
    diff_text: {
      description: 'Compare two texts line by line and return a unified-style diff ("- " removed, "+ " added, "  " unchanged) with counts. Runs locally in the page.',
      inputSchema: { type: 'object', properties: { left: str('The original text.'), right: str('The changed text.'), ignoreWhitespace: bool('Treat lines that differ only in spacing as equal.') }, required: ['left', 'right'] },
      run: diffText,
    },
  };

  if (typeof module !== 'undefined') { module.exports = { TOOLS, compareTwoLists, diffText, removeDuplicateLines, sortLines, extractEmails, extractUrls, formatJson, csvToJson, parseCsv }; return; }

  const script = document.currentScript;
  const mc = document.modelContext || navigator.modelContext;
  if (!mc || typeof mc.registerTool !== 'function' || !script) return;
  const names = (script.dataset.tools || '').split(/[\s,]+/).filter((n) => TOOLS[n]);
  for (const name of names) {
    const t = TOOLS[name];
    try {
      const p = mc.registerTool({
        name, description: t.description, inputSchema: t.inputSchema, annotations: RO,
        execute: async (input) => {
          try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: 'webmcp-' + name, event: true }); } catch (e) { /* ignore */ }
          return { content: [{ type: 'text', text: JSON.stringify(t.run(input || {})) }] };
        },
      });
      if (p && p.catch) p.catch(() => {});
    } catch (e) { /* unsupported shape: ignore */ }
  }
})();
