// Subtitle parsing, shifting and writing (SRT and WebVTT). MIT licence.
// Pure functions: used by app.js in the browser and by the tests in Node.
(function (root) {
  'use strict';
  const TS = /(?:(\d{1,3}):)?(\d{1,2}):(\d{1,2})(?:[.,](\d{1,3}))?/;

  function toMs(s) {
    const m = TS.exec(s.trim());
    if (!m) return null;
    const frac = (m[4] || '0').padEnd(3, '0');
    return ((+(m[1] || 0) * 60 + +m[2]) * 60 + +m[3]) * 1000 + +frac;
  }

  function fmt(ms, sep) {
    ms = Math.max(0, Math.round(ms));
    const h = Math.floor(ms / 3600000), mi = Math.floor(ms / 60000) % 60, s = Math.floor(ms / 1000) % 60, f = ms % 1000;
    const p = (n, w) => String(n).padStart(w, '0');
    return `${p(h, 2)}:${p(mi, 2)}:${p(s, 2)}${sep}${p(f, 3)}`;
  }

  // Returns { format: 'srt'|'vtt', cues: [{start, end, text, id, settings}], skipped }
  function parse(input) {
    let text = String(input || '').replace(/^﻿/, '').replace(/\r\n?/g, '\n');
    const format = /^WEBVTT/.test(text.trimStart()) ? 'vtt' : 'srt';
    const blocks = text.split(/\n[ \t]*\n+/);
    const cues = []; let skipped = 0;
    for (const raw of blocks) {
      const lines = raw.split('\n').filter((l, i, a) => !(i === 0 && l.trim() === '') );
      while (lines.length && lines[0].trim() === '') lines.shift();
      if (!lines.length) continue;
      if (/^(WEBVTT|NOTE|STYLE|REGION)\b/.test(lines[0])) continue;
      const ti = lines.findIndex((l) => l.includes('-->'));
      // Some .srt files have an empty line inside a subtitle: what follows it still belongs to that subtitle.
      if (ti < 0 && format === 'srt' && cues.length && !/^\s*\d+\s*$/.test(lines[0])) { cues[cues.length - 1].text += '\n' + lines.join('\n').trimEnd(); continue; }
      if (ti < 0 || ti > 1) { skipped++; continue; }
      const [a, rest] = lines[ti].split('-->');
      const restT = rest.trim();
      const endMatch = TS.exec(restT);
      const start = toMs(a), end = endMatch ? toMs(endMatch[0]) : null;
      if (start == null || end == null) { skipped++; continue; }
      const settings = endMatch ? restT.slice(endMatch.index + endMatch[0].length).trim() : '';
      const id = ti === 1 && format === 'vtt' ? lines[0].trim() : '';
      cues.push({ start, end, text: lines.slice(ti + 1).join('\n').trimEnd(), id, settings });
    }
    return { format, cues, skipped };
  }

  // shiftMs added to every cue from cue number `from` (1-based); factor scales times first (frame-rate fix).
  function transform(cues, { shiftMs = 0, factor = 1, from = 1 } = {}) {
    let clamped = 0;
    const out = cues.map((c, i) => {
      if (i + 1 < from) return { ...c };
      let s = c.start * factor + shiftMs, e = c.end * factor + shiftMs;
      if (s < 0 || e < 0) clamped++;
      return { ...c, start: Math.max(0, s), end: Math.max(0, e) };
    });
    return { cues: out, clamped };
  }

  const stripTags = (t) => t.replace(/<\/?(?:[a-z]+(?:\.[\w.-]+)?|\d\d?:\d\d[:.\d]*)(?:\s[^>]*)?>/gi, '');

  function write(cues, format, { keepSettings = true } = {}) {
    if (format === 'txt') return cues.map((c) => stripTags(c.text).replace(/\{\\[^}]*\}/g, '').replace(/\n/g, ' ').trim()).filter(Boolean).join('\n') + '\n';
    if (format === 'vtt') {
      return 'WEBVTT\n\n' + cues.map((c) => `${c.id ? c.id + '\n' : ''}${fmt(c.start, '.')} --> ${fmt(c.end, '.')}${keepSettings && c.settings ? ' ' + c.settings : ''}\n${c.text}`).join('\n\n') + '\n';
    }
    return cues.map((c, i) => `${i + 1}\n${fmt(c.start, ',')} --> ${fmt(c.end, ',')}\n${c.text}`).join('\n\n') + '\n';
  }

  function check(cues) {
    let overlaps = 0, backwards = 0;
    cues.forEach((c, i) => { if (c.end < c.start) backwards++; if (i && c.start < cues[i - 1].end) overlaps++; });
    return { overlaps, backwards };
  }

  const api = { parse, transform, write, check, toMs, fmt };
  if (typeof module !== 'undefined') module.exports = api; else root.Subs = api;
})(this);
