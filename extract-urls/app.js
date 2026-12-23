// Extract URLs. MIT licence. Runs entirely in the browser.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let sent = false;
const TRACK = /^(utm_[a-z_]+|fbclid|gclid|gbraid|wbraid|dclid|msclkid|mc_eid|mc_cid|_hsenc|_hsmi|mkt_tok|igshid|yclid|ref_src|si)$/i;
const TEXT_RE = /\b(?:https?:\/\/|www\.)[^\s<>"'`{}|\\^]+/gi;
const ATTR_RE = /\b(?:href|src)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/gi;

// One match can hold several links: "https://a.com,https://b.com" or a Markdown [link](link).
// A list of addresses inside a query value (?sites=a.com,www.b.com) or a path belongs to that one link.
const FILE = /\.(?:html?|php|aspx?|jsp|pdf|png|jpe?g|gif|webp|svg|zip|csv|txt|xml|json|js|css|docx?|xlsx?|mp[34])$/i;
const isHost = (v) => /^[\w-]+(?:\.[\w-]+)*\.[a-z]{2,24}(?:[/:].*)?$/i.test(v);
const inside = (link, next) => {
  const rest = link.replace(/^(?:https?:\/\/)?[^/?#]*/i, ''); const q = rest.search(/[?#]/); const www = /^www\./i.test(next);
  if (q < 0) return /\/(?:https?:|www\.)[^/]*$/i.test(rest) || (www && rest.split(/[/,;]/).slice(1).some((v) => isHost(v) && !FILE.test(v)));
  // An address in the query that has a query of its own: everything after it can belong to either, so nothing is cut.
  if (/[=,;](?:https?(?::|%3a)|www\.)[^&?]*\?/i.test(rest.slice(q + 1))) return true;
  return www || rest.slice(q + 1).split(/[&=]/).pop().split(/[,;]/).some((v) => /^(?:https?(?::|%3a)|www\.)/i.test(v) || isHost(v));
};
// before: the two characters in front. <link> and the (link) of [text](link) hold exactly one, ending where the bracket does.
function splitLinks(u, before, after) {
  if (before.endsWith('<') && after === '>') return [[u, true]];
  if (before === '](') {
    let open = 0;
    for (let i = 0; i < u.length; i++) {
      if (u[i] === '(') open++;
      else if (u[i] === ')' && --open < 0) {
        const rest = u.slice(i + 1); const at = rest.search(/https?:\/\/|www\./i);
        return [[u.slice(0, i), true], ...(at < 0 ? [] : splitLinks(rest.slice(at), rest.slice(Math.max(0, at - 2), at), after))];
      }
    }
    if (/\s/.test(after || '')) return [[u, true]]; // [text](link "title")
  }
  const out = []; let from = 0;
  for (const m of u.matchAll(/\]\(|[,;)\]]+(?=(?:https?:\/\/|www\.))/gi)) {
    if (m.index < from) continue;
    const link = u.slice(from, m.index); const next = m.index + m[0].length;
    if (m[0] === '](') { out.push([link], ...splitLinks(u.slice(next), '](', after)); return out; }
    if (inside(link, u.slice(next))) continue;
    out.push([link + m[0].match(/^[)\]]*/)[0]]); from = next; // trimEnd drops a bracket that was never opened
  }
  out.push([u.slice(from)]); return out;
}
// starred: the link stands in **bold**, so a * at its end isn't part of it.
function trimEnd(u, starred) {
  for (;;) {
    const last = u.slice(-1);
    if (/[.,;:!?'"]/.test(last) || (starred && last === '*')) { u = u.slice(0, -1); continue; }
    // These can end a title too (wiki/君の名は。 or ?q=“word”), so only after a plain character and without their opening half.
    if (/[\x21-\x7e][”’»…。，、]$/.test(u) && !(last === '”' && u.includes('“')) && !(last === '’' && u.includes('‘')) && !(last === '»' && u.includes('«'))) { u = u.slice(0, -1); continue; }
    if (last === ')' && (u.match(/\(/g) || []).length < (u.match(/\)/g) || []).length) { u = u.slice(0, -1); continue; }
    if (last === ']' && (u.match(/\[/g) || []).length < (u.match(/\]/g) || []).length) { u = u.slice(0, -1); continue; }
    return u;
  }
}
function normalize(raw, base, o) {
  let s = raw.trim().replace(/&amp;/g, '&');
  if (!s || /^(mailto|tel|javascript|data|sms):/i.test(s) || s.startsWith('#')) return null;
  if (/^www\./i.test(s)) s = 'https://' + s;
  let u;
  try { u = base ? new URL(s, base) : new URL(s); } catch { return null; }
  if (!/^https?:$/.test(u.protocol) || !u.hostname.includes('.')) return null;
  if (o.strip) for (const k of [...u.searchParams.keys()]) if (TRACK.test(k)) u.searchParams.delete(k);
  return { href: u.href.replace(/\?$/, ''), key: (o.nofrag ? u.href.replace(/#.*$/, '') : u.href).replace(/\?$/, ''), host: u.hostname.replace(/^www\./, '') };
}
function extract(text, o) {
  let base = null; try { base = o.base ? new URL(/^https?:/i.test(o.base) ? o.base : 'https://' + o.base).href : null; } catch { base = null; }
  const raws = [];
  for (const m of text.matchAll(ATTR_RE)) raws.push(m[1] ?? m[2] ?? m[3]);
  const plain = text.replace(ATTR_RE, ' ');
  for (const m of plain.matchAll(TEXT_RE)) for (const [u, whole] of splitLinks(m[0], plain.slice(Math.max(0, m.index - 2), m.index), plain[m.index + m[0].length])) raws.push(whole ? u : trimEnd(u, plain[m.index - 1] === '*'));
  const seen = new Map(); let total = 0;
  for (const r of raws) { const n = normalize(r, base, o); if (!n) continue; total++; if (!seen.has(n.key)) seen.set(n.key, n); }
  const words = (s) => s.split(/[\s,;]+/).map((x) => x.trim().toLowerCase()).filter(Boolean);
  const only = words(o.only || ''); const skip = words(o.skip || '');
  let list = [...seen.values()].filter((n) => (!only.length || only.some((d) => n.host === d || n.host.endsWith('.' + d))) && !skip.some((x) => n.href.toLowerCase().includes(x)));
  let out = o.domains ? [...new Set(list.map((n) => n.host))] : list.map((n) => (o.nofrag ? n.key : n.href));
  if (o.sort) out.sort((a, b) => a.localeCompare(b));
  return { total, unique: seen.size, out };
}
function run() {
  const t0 = performance.now();
  const o = { strip: $('#strip').checked, nofrag: $('#nofrag').checked, domains: $('#domains').checked, sort: $('#sort').checked, base: $('#base').value.trim(), only: $('#only').value, skip: $('#skip').value };
  const text = $('#in').value; const r = extract(text, o);
  $('#out').value = r.out.join('\n');
  $('#incount').textContent = text ? `${text.length.toLocaleString()} characters` : '';
  $('#outcount').textContent = text ? r.out.length.toLocaleString() : '';
  $('#status').textContent = text ? `${r.total.toLocaleString()} links found, ${r.unique.toLocaleString()} different. Took ${Math.round(performance.now() - t0)} ms.` : '';
  if (!sent && r.out.length) { sent = true; ev('urls-extract'); }
}
for (const id of ['#strip', '#nofrag', '#domains', '#sort']) $(id).onchange = run;
let timer; for (const id of ['#in', '#base', '#only', '#skip']) $(id).oninput = () => { clearTimeout(timer); timer = setTimeout(run, 200); };
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText($('#out').value); $('#status').textContent = 'Copied.'; } catch { $('#out').select(); } ev('urls-copy'); };
$('#csv').onclick = () => {
  const esc = (v) => (/[",\r\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
  const head = $('#domains').checked ? 'domain' : 'url';
  const u = URL.createObjectURL(new Blob(['﻿' + head + '\r\n' + $('#out').value.split('\n').filter(Boolean).map(esc).join('\r\n') + '\r\n'], { type: 'text/csv' }));
  const a = document.createElement('a'); a.href = u; a.download = 'links.csv'; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); ev('urls-csv');
};
$('#ex').onclick = () => {
  $('#base').value = 'https://shop.example.com/blog/post';
  $('#in').value = '<p>Read <a href="/pricing">our pricing</a> and <a href=\'../docs/start.html#install\'>the docs</a>.</p>\n<img src="https://cdn.example.com/img/hero.png?v=2"> <a href="mailto:hi@example.com">mail</a>\nAlso see https://en.wikipedia.org/wiki/Mercury_(planet). Or www.example.org/tools, and https://news.example.net/a?utm_source=newsletter&id=7&amp;utm_medium=email.\nAgain: https://shop.example.com/docs/start.html#faq (same page)';
  run(); ev('urls-example');
};
if (typeof window !== 'undefined') window.__urls = { extract };
