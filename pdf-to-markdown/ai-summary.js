// Optional on-device summary for PDF to Markdown, using Chrome's built-in
// Summarizer API (Chrome 138+ on desktop, Gemini Nano). The text never leaves
// the browser. Browsers without the API never see the button.
// Docs: https://developer.chrome.com/docs/ai/summarizer-api
(function () {
  'use strict';
  if (!('Summarizer' in self)) return;
  const $ = (id) => document.getElementById(id);
  const ev = (n) => { try { window.goatcounter && window.goatcounter.count && window.goatcounter.count({ path: n, event: true }); } catch (e) { /* ignore */ } };
  const CHUNK = 9000;     // characters per pass; long files are summarized in parts
  const MAX_PARTS = 8;    // ~70k characters, about 25 pages of text
  let state = 'unknown';
  let busy = false;

  async function check() {
    try { state = await Summarizer.availability({ expectedInputLanguages: ['en'], outputLanguage: 'en' }); }
    catch (e) { state = 'unavailable'; }
    return state;
  }

  function chunks(text) {
    const out = []; let rest = text;
    while (rest.length && out.length < MAX_PARTS) {
      if (rest.length <= CHUNK) { out.push(rest); break; }
      let cut = rest.lastIndexOf('\n\n', CHUNK);
      if (cut < CHUNK / 2) cut = rest.lastIndexOf('\n', CHUNK);
      if (cut < CHUNK / 2) cut = CHUNK;
      out.push(rest.slice(0, cut)); rest = rest.slice(cut).trimStart();
    }
    return { parts: out, truncated: rest.length > 0 && out.length === MAX_PARTS };
  }

  async function make(type, length) {
    return Summarizer.create({
      type, format: 'plain-text', length,
      sharedContext: 'A document converted from PDF to Markdown. Summarize what it says for a busy reader.',
      expectedInputLanguages: ['en'], outputLanguage: 'en',
      monitor(m) { m.addEventListener('downloadprogress', (e) => { $('ai-note').textContent = `Downloading Chrome's AI model (one time): ${Math.round(e.loaded * 100)}%`; }); },
    });
  }

  async function run() {
    if (busy) return;
    const text = ($('md').value || '').replace(/<!--.*?-->/g, '').trim();
    if (text.length < 200) { $('ai-note').textContent = 'There is too little text to summarize.'; return; }
    busy = true; $('ai-btn').disabled = true; ev('pdfmd-ai-summary');
    const out = $('ai-out'); out.hidden = false; out.textContent = '';
    const t0 = performance.now();
    try {
      const { parts, truncated } = chunks(text);
      let final;
      if (parts.length === 1) {
        const s = await make('key-points', 'long');
        $('ai-note').textContent = 'Summarizing on this device...';
        for await (const piece of s.summarizeStreaming(parts[0])) out.textContent += piece;
        s.destroy && s.destroy();
      } else {
        const s = await make('key-points', 'medium');
        const notes = [];
        for (let i = 0; i < parts.length; i++) {
          $('ai-note').textContent = `Reading part ${i + 1} of ${parts.length} on this device...`;
          notes.push(await s.summarize(parts[i]));
        }
        s.destroy && s.destroy();
        const s2 = await make('key-points', 'long');
        $('ai-note').textContent = 'Combining the parts...';
        for await (const piece of s2.summarizeStreaming(notes.join('\n'), { context: 'These are notes on consecutive parts of one document.' })) out.textContent += piece;
        s2.destroy && s2.destroy();
        if (truncated) out.textContent += '\n\n(Only the first ~25 pages were summarized.)';
      }
      final = ((performance.now() - t0) / 1000).toFixed(1);
      $('ai-note').textContent = `Done in ${final} s, on this computer. AI summaries can miss or misstate details: check anything important against the text.`;
    } catch (e) {
      out.hidden = !out.textContent;
      $('ai-note').textContent = 'Chrome could not run its on-device AI here (' + ((e && e.message) || e) + ').';
      ev('pdfmd-ai-error');
    }
    busy = false; $('ai-btn').disabled = false;
  }

  window.rentleyAfterConvert = async function () {
    $('ai-out').hidden = true; $('ai-out').textContent = '';
    const s = state === 'unknown' ? await check() : state;
    if (s === 'unavailable') return;
    $('ai').hidden = false;
    $('ai-note').textContent = s === 'available'
      ? 'Uses the AI model built into Chrome. Your text stays on this computer.'
      : 'Uses the AI model built into Chrome, a one-time download. Your text stays on this computer.';
  };

  window.addEventListener('DOMContentLoaded', () => {
    const b = $('ai-btn'); if (b) b.addEventListener('click', run);
    check();
  });
})();
