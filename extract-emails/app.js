// Extract email addresses. MIT licence. Runs entirely in the browser.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let sent = false;
const IMG = /\.(png|jpe?g|gif|webp|svg|avif|bmp|ico)$/i;
// Latin letters with accents count as part of an address; other scripts don't, so 联系a@b.com still gives a@b.com.
// | / { } are allowed in an address on paper, but in real text they stand between or around addresses.
// * is allowed too, so a masked j***n@x.com isn't cut to n@x.com.
// The address is group 1. What stands before it is matched, not looked behind at: Safari before 16.4 can't load a lookbehind.
const RE = /(?:^|[^\p{Script=Latin}0-9.!#$%&'+=?^_`~-])([\p{Script=Latin}0-9!#$%&'*+=?^_`~-]+(?:\.[\p{Script=Latin}0-9!#$%&'*+=?^_`~-]+)*@(?:[\p{Script=Latin}0-9](?:[\p{Script=Latin}0-9-]{0,61}[\p{Script=Latin}0-9])?\.)+(?:xn--[A-Za-z0-9-]{1,57}[A-Za-z0-9]|[A-Za-z]{2,24})(?![\p{Script=Latin}0-9_]))/gu;
const WHOLE = /(?:mailto:(?:[^\s<>"?]*[,;])?|<)([\p{Script=Latin}0-9.!#$%&'*+/=?^_`{|}~-]*[/|{}])$/iu;

const QUOTED = /["'“‘([>]\s*([\p{Script=Latin}0-9.!#$%&'*+/=?^_`{|}~-]*[/|{}])$/iu;
const unescape = (v) => { try { return decodeURIComponent(v); } catch { return v; } };
function decode(t) {
  return t.replace(/%40/gi, '@').replace(/&#0*64;|&#x0*40;|&commat;/gi, '@').replace(/&#0*46;|&#x0*2e;|&period;/gi, '.')
    // A mailto link may write + as %2B and the comma between two addresses as %2C.
    .replace(/mailto:[^\s<>"?]*/gi, unescape)
    // "mailto:a@x.com?cc=b@x.com": the second address starts after the =. Without a ? it is a name, such as team&cc=ops@x.com.
    .replace(/([@:][^\s<>"?]*)(\?[^\s<>"]+)/g, (_, to, q) => to + q.replace(/(?:\?|&amp;|&)(?:to|cc|bcc)=([^&]*)/gi, (_, v) => ' mailto:' + unescape(v)));
}
function extract(text, o) {
  const found = new Map(); let total = 0;
  const clean = decode(text).normalize('NFC');
  for (const m of clean.matchAll(RE)) {
    // In mailto:team/ops@x.com or <team/ops@x.com> the whole name is the address: there / | { } don't separate two.
    const from = m.index + m[0].length - m[1].length; const whole = WHOLE.exec(clean.slice(Math.max(0, from - 1000), from));
    let e = ((whole ? whole[1] : '') + m[1]).replace(/^mailto:/i, '').replace(/^['`=]+|[.'`]+$/g, '');
    // "team/ops@x.com" or (team/ops@x.com), alone between quotes or brackets, is one address too.
    const quoted = !whole && /^\s*["'”’)\]<]/.test(clean.slice(from + m[1].length, from + m[1].length + 9)) && QUOTED.exec(clean.slice(Math.max(0, from - 100), from));
    if (quoted) e = quoted[1] + e;
    // **bold@x.com** has stars on both sides. Stars only in front are a masked name (***son@x.com) and stay.
    if (clean[from + m[1].length] === '*') e = e.replace(/^\*+/, '');
    const [local, domain] = [e.slice(0, e.lastIndexOf('@')), e.slice(e.lastIndexOf('@') + 1)];
    if (!local || IMG.test(e) || /^\d+x$/i.test(local)) continue;
    if (local.startsWith('.') || local.endsWith('.') || local.includes('..')) continue;
    total++;
    const shown = o.lower ? e.toLowerCase() : `${local}@${domain.toLowerCase()}`;
    const key = shown.toLowerCase();
    if (!found.has(key)) found.set(key, shown);
  }
  const words = (s) => s.split(/[\s,;]+/).map((x) => x.trim().toLowerCase().replace(/^@/, '')).filter(Boolean);
  const only = words(o.only || ''); const skip = words(o.skip || '');
  let list = [...found.values()].filter((e) => {
    const d = e.slice(e.lastIndexOf('@') + 1).toLowerCase(); const l = e.toLowerCase();
    if (only.length && !only.some((x) => d === x || d.endsWith('.' + x))) return false;
    return !skip.some((x) => l.includes(x));
  });
  const dom = (e) => e.slice(e.lastIndexOf('@') + 1).toLowerCase();
  if (o.bydomain) list.sort((a, b) => dom(a).localeCompare(dom(b)) || (o.sort ? a.localeCompare(b) : 0));
  else if (o.sort) list.sort((a, b) => a.localeCompare(b));
  return { total, unique: found.size, list };
}
function run() {
  const t0 = performance.now();
  const o = { lower: $('#lower').checked, sort: $('#sort').checked, bydomain: $('#bydomain').checked, only: $('#only').value, skip: $('#skip').value };
  const text = $('#in').value;
  const r = extract(text, o);
  $('#out').value = r.list.join('\n');
  $('#incount').textContent = text ? `${text.length.toLocaleString()} characters` : '';
  $('#outcount').textContent = text ? `${r.list.length.toLocaleString()}` : '';
  $('#status').textContent = text ? `${r.total.toLocaleString()} addresses found, ${r.unique.toLocaleString()} different${r.list.length !== r.unique ? `, ${r.list.length.toLocaleString()} after your filters` : ''}. Took ${Math.round(performance.now() - t0)} ms.` : '';
  if (!sent && r.list.length) { sent = true; ev('emails-extract'); }
}
for (const id of ['#lower', '#sort', '#bydomain']) $(id).onchange = run;
let timer; for (const id of ['#in', '#only', '#skip']) $(id).oninput = () => { clearTimeout(timer); timer = setTimeout(run, 200); };
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText($('#out').value); $('#status').textContent = 'Copied.'; } catch { $('#out').select(); } ev('emails-copy'); };
$('#csv').onclick = () => {
  const rows = $('#out').value.split('\n').filter(Boolean).map((e) => `${e},${e.slice(e.lastIndexOf('@') + 1)}`);
  const u = URL.createObjectURL(new Blob(['﻿email,domain\r\n' + rows.join('\r\n') + '\r\n'], { type: 'text/csv' }));
  const a = document.createElement('a'); a.href = u; a.download = 'emails.csv'; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 1000); ev('emails-csv');
};
$('#ex').onclick = () => {
  $('#in').value = 'From: Ada Park <Ada.Park@Northwind.example>\nCc: "Ben Ruiz" (ben+events@mail.contoso.example), sales@fabrikam.example.\n<a href="mailto:cleo@fabrikam.example?subject=Hi">Email Cleo</a> <img src="/img/logo@2x.png">\nForwarded: ada.park@northwind.example; dev%40tailspin.example; noreply@notify.example\nNot an email: @handle, name@localhost, user@site';
  run(); ev('emails-example');
};
if (typeof window !== 'undefined') window.__emails = { extract };
