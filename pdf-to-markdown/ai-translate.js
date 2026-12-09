// Optional on-device translation for PDF to Markdown, using Chrome's built-in
// Language Detector and Translator APIs (Chrome 138+ on desktop). When the PDF's
// language differs from the browser's, a button translates the Markdown on this
// computer, keeping headings, lists and tables. Nothing is uploaded.
// Docs: https://developer.chrome.com/docs/ai/translator-api
(function () {
  'use strict';

  // Split Markdown into blocks; translate prose, keep code fences, table rules and markup prefixes.
  function blocks(md) {
    const out = []; let fence = false;
    for (const line of String(md).split('\n')) {
      if (/^```/.test(line)) { fence = !fence; out.push({ keep: line }); continue; }
      if (fence || !line.trim() || /^\s*\|?\s*:?-{3,}/.test(line) || /^<!--.*-->$/.test(line.trim())) { out.push({ keep: line }); continue; }
      if (/^\s*\|/.test(line)) { out.push({ cells: line.split('|') }); continue; }
      const m = line.match(/^(\s*(?:#{1,6} |[-*+] |\d+[.)] |> )?)(.*)$/);
      out.push({ prefix: m[1], text: m[2] });
    }
    return out;
  }

  if (typeof module !== 'undefined') { module.exports = { blocks }; return; }
  if (!('Translator' in self) || !('LanguageDetector' in self)) return;

  const $ = (id) => document.getElementById(id);
  const ev = (n) => { try { window.goatcounter && window.goatcounter.count && window.goatcounter.count({ path: n, event: true }); } catch (e) { /* ignore */ } };
  const name = (c) => { try { return new Intl.DisplayNames([navigator.language || 'en'], { type: 'language' }).of(c); } catch (e) { return c; } };
  const target = (navigator.language || 'en').split('-')[0];
  let src = null, busy = false, original = null;

  async function detect(text) {
    try {
      if ((await LanguageDetector.availability()) === 'unavailable') return null;
      const d = await LanguageDetector.create();
      const r = (await d.detect(text.slice(0, 4000)))[0];
      d.destroy && d.destroy();
      return r && r.confidence > 0.7 ? r.detectedLanguage : null;
    } catch (e) { return null; }
  }

  async function run() {
    if (busy || !src) return;
    busy = true; $('tr-btn').disabled = true; ev('pdfmd-ai-translate');
    const note = $('tr-note'); const t0 = performance.now();
    try {
      const tr = await Translator.create({ sourceLanguage: src, targetLanguage: target,
        monitor(m) { m.addEventListener('downloadprogress', (e) => { note.textContent = `Downloading the ${name(src)} to ${name(target)} language pack (one time): ${Math.round(e.loaded * 100)}%`; }); } });
      original = $('md').value;
      const bs = blocks(original); const out = [];
      for (let i = 0; i < bs.length; i++) {
        const b = bs[i];
        if (i % 20 === 0) note.textContent = `Translating on this device... ${Math.round((i / bs.length) * 100)}%`;
        if (b.keep != null) out.push(b.keep);
        else if (b.cells) out.push((await Promise.all(b.cells.map((c) => (c.trim() && !/^[\d\s.,%$€£:-]+$/.test(c) ? tr.translate(c.trim()).then((t) => ' ' + t + ' ') : c)))).join('|'));
        else out.push(b.prefix + (b.text.trim() ? await tr.translate(b.text) : b.text));
      }
      tr.destroy && tr.destroy();
      $('md').value = out.join('\n');
      note.textContent = `Translated to ${name(target)} in ${((performance.now() - t0) / 1000).toFixed(1)} s, on this computer. Copy and Download now give the translation.`;
      $('tr-undo').hidden = false;
    } catch (e) {
      note.textContent = 'Chrome could not translate here (' + ((e && e.message) || e) + ').';
      ev('pdfmd-ai-translate-error');
    }
    busy = false; $('tr-btn').disabled = false;
  }

  const prev = window.rentleyAfterConvert;
  window.rentleyAfterConvert = async function (r) {
    if (prev) await prev(r);
    $('tr').hidden = true; $('tr-undo').hidden = true; original = null;
    src = await detect($('md').value || '');
    if (!src || src === target) return;
    let a = 'unavailable';
    try { a = await Translator.availability({ sourceLanguage: src, targetLanguage: target }); } catch (e) { /* ignore */ }
    if (a === 'unavailable') return;
    $('tr-btn').textContent = `Translate ${name(src)} to ${name(target)} on this device`;
    $('tr-note').textContent = a === 'available' ? 'Uses the translation built into Chrome. Your text stays on this computer.' : 'Uses the translation built into Chrome, a one-time language download. Your text stays on this computer.';
    $('tr').hidden = false;
  };

  window.addEventListener('DOMContentLoaded', () => {
    $('tr-btn').addEventListener('click', run);
    $('tr-undo').addEventListener('click', () => { if (original != null) { $('md').value = original; original = null; $('tr-undo').hidden = true; $('tr-note').textContent = 'Back to the original text.'; } });
  });
})();
