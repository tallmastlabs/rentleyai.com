// What the second look (py/proof.py) could not show on the page is asked here, and nothing can be saved before each point is
// answered or the row is corrected. An answer belongs to the rows as they stood: change a row and its question comes back.
// x: one file. x.r the reading in use, x.src its pages, x.doubts and x.facts from the second look, x.ok the answers.
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const cash = (v) => (v == null ? '' : v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
const btn = (n, act, id, label, alt) => `<button type="button" class="btn${alt ? ' alt' : ''}" data-rev="${n},${act},${esc(id)}">${label}</button>`;

let uid = 0;
/** A reading that may be corrected: its own copy, every row with a name of its own. */
export function start(x) {
  x.r = structuredClone(x.r);
  delete x.r.summary.readings;
  x.r.transactions.forEach((t) => { t.k = ++uid; });
  x.before = structuredClone(x.r.summary);
  x.ok = new Set(); x.said = new Map(); x.yes = new Set(); x.fixed = 0; x.edit = null; x.extra = []; x.doubts = null; x.facts = [];
  delete x.kind; delete x.turned; delete x.year; delete x.money; delete x.turnedAll; delete x.changed;
}

const rowsOf = (x, d) => d.rows.map((k) => x.r.transactions.find((t) => t.k === k)).filter(Boolean);
const sig = (t) => [t.k, t.date, t.description, t.amount, t.balance].join('~');
const onPage = (x, page) => x.r.transactions.filter((t) => t.page === page);
const keyOf = (x, d) => [d.kind === 'year' ? 'year:' + (d.reason || d.text) : d.kind, d.account ?? '', d.page ?? '', d.line ?? '', d.at ?? '', d.all ? 'all' : '', d.kind === 'compare' ? onPage(x, d.page).map(sig).join('|') : d.rows.length ? rowsOf(x, d).map(sig).join('|') : d.all ? x.r.transactions.map((t) => t.k + (t.amount > 0 ? '+' : '-')).join('') : d.text].join('#');
const byRow = (d) => d.rows.length && ['row', 'date', 'way', 'text', 'held'].includes(d.kind) || d.kind === 'account' && d.rows.length > 0;
// an answer about one row settles that row alone, also where one point names several
const yes = (d, t) => [d.kind, d.account ?? '', d.text, sig(t)].join('#');
const rest = (x, d) => rowsOf(x, d).filter((t) => (d.kind === 'way' ? x.said.get(t.k) !== Math.sign(t.amount) : !x.yes.has(yes(d, t))));
const unread = (t) => t.amount == null || !t.date;

// The two readings of a file hold the same rows in the same order; every account takes its rows and totals from the one that was chosen for it.
export function mix(base, picks) {
  const { card, bank } = base.summary.readings, two = { card, bank }, parts = base.summary.cardOrBankParts;
  if (picks.every((k) => k === picks[0])) return two[picks[0]];
  const of = (account) => two[picks[Math.max(0, parts.findIndex((p) => p.accounts.includes(account)))]];
  const accounts = card.summary.accounts.map((a, i) => of(a.account).summary.accounts[i]);
  const sum = (key) => Math.round(accounts.reduce((n, a) => n + (a[key] || 0), 0) * 100) / 100;
  const reconciled = accounts.some((a) => a.reconciled === false) ? false : accounts.every((a) => a.reconciled) ? true : null;
  const summary = { ...of(accounts[0].account).summary, accounts, reconciled, totalCredits: sum('totalCredits'), totalDebits: sum('totalDebits'), netChange: sum('netChange'), rowsFailingBalanceCheck: sum('rowsFailingBalanceCheck'),
    signUnsure: reconciled === null && !!(card.summary.signUnsure || bank.summary.signUnsure) };
  // the dates read the other way round: also from the reading each account was given, or its amounts would go the wrong way
  const turn = accounts.map((a) => { const w = of(a.account).summary.otherWay, own = w && (w.summary.accounts || []).find((q) => q.account === a.account); return own && { own, rows: w.transactions.filter((t) => t.account === a.account) }; });
  if (turn.every(Boolean)) summary.otherWay = { transactions: turn.flatMap((w) => w.rows), summary: { ...of(accounts[0].account).summary.otherWay.summary, accounts: turn.map((w) => w.own) } };
  else delete summary.otherWay;
  return { transactions: card.transactions.map((t, i) => of(t.account).transactions[i]), summary };
}

/** The points still open. A page the visitor compared with its picture settles the points about its rows. */
export function open(x) {
  if (!x.doubts) return [];
  const pages = x.doubts.filter((d) => d.kind === 'compare'), left = pages.filter((d) => !x.ok.has(keyOf(x, d)));
  const seen = new Set(pages.map((d) => d.page));
  const list = [...x.doubts, ...x.extra].filter((d) => {
    if (d.kind === 'compare') return left.includes(d);
    if (d.kind === 'sum') return !pages.length && !x.ok.has(keyOf(x, d));
    const rows = rowsOf(x, d);
    if (rows.some(unread)) return true;
    if (byRow(d) ? !rest(x, d).length : x.ok.has(keyOf(x, d))) return false;
    return !((byRow(d) && !['way', 'account'].includes(d.kind) && !d.ask || d.kind === 'missed') && seen.has(d.page));       // asked with the page's picture, which can't show which way money went, or whether a row was booked
  });
  // first which way the whole statement goes: that answer often settles its single rows
  const whole = list.filter((d) => d.kind === 'way' && d.all);
  return whole.length ? list.filter((d) => d.kind !== 'way' || d.all) : list;
}

const nice = (iso) => { const d = new Date(`${iso}T12:00:00Z`); return Number.isNaN(+d) ? '?' : d.toLocaleDateString('en-US', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }); };
const turned = (iso) => `${iso.slice(0, 4)}-${iso.slice(8)}-${iso.slice(5, 7)}`;
// the date a row has when the other order of day and month is right: py/bankparse.py read the statement both ways, because the year can change too
const other = (t) => (t.dateOther !== undefined ? t.dateOther : +t.date.slice(8) <= 12 ? turned(t.date) : t.date);
const inYear = (iso, by) => { if (!iso) return iso; const s = `${+iso.slice(0, 4) + by}${iso.slice(4)}`, d = new Date(`${s}T12:00:00Z`); return !Number.isNaN(+d) && d.toISOString().slice(0, 10) === s ? s : null; }; // 29 February isn't in every year
// rows without a printed year: the first one gets the year that was answered. A row after it stays in the year of the row before it, unless
// the one before or after brings the two within FAR days: a New Year between them. Over a longer gap nothing shows a New Year, so proof.py asks.
const FAR = 100;
const day = (iso) => +new Date(`${iso}T12:00:00Z`) / 864e5;
function roll(own, y) {
  for (const f of ['date', 'dateOther']) {
    let last = null;
    for (const r of own) {
      if (!r[f]) continue;
      // A printed month fixes the year in this reading, even across a long gap.
      if (!r.dayByHand && r.yearAnchor === r[f].slice(0, 7)) { last = r[f]; continue; }
      const at = last ? +last.slice(0, 4) : y, to = (v) => inYear(r[f], v - +r[f].slice(0, 4)), gap = (d) => Math.abs(day(d) - day(last));
      const near = last ? [at, at - 1, at + 1].map(to).filter((d) => d && gap(d) <= FAR).sort((a, b) => gap(a) - gap(b))[0] : null;
      const got = near || to(at);
      // a date somebody typed stays, but the rows after it follow the year that was answered
      if (!r.dayByHand) r[f] = got;
      if (got) last = got;
    }
  }
}
const label = (t) => `<b>${esc(t.date || 'no date')}</b> ${esc(t.description || 'no description')} <b>${t.amount != null ? `${cash(Math.abs(t.amount))} ${t.amount > 0 ? 'money in' : 'money out'}` : 'no amount'}</b>`;

function editor(n, t) {
  const f = (name, type, v, extra = '') => `<label>${name[1]} <input name="${name[0]}" type="${type}" value="${esc(v ?? '')}" ${extra}></label>`;
  return `<form class="fix" data-fix="${n},${t.k}">${f(['date', 'Date'], 'date', t.date, 'required')}${f(['description', 'Description'], 'text', t.description, 'required')}
${f(['out', 'Money out'], 'text', t.amount != null && t.amount <= 0 ? (-t.amount || 0).toFixed(2) : '', 'inputmode="decimal"')}${f(['in', 'Money in'], 'text', t.amount > 0 ? t.amount.toFixed(2) : '', 'inputmode="decimal"')}${f(['balance', 'Balance, if printed'], 'text', t.balance == null ? '' : t.balance.toFixed(2), 'inputmode="decimal"')}
${t.guess ? `<p class="mut">The line reads "${esc(t.description)}". Leave only the description, and put the amount (${cash(t.guess)}) under money out or money in.</p>` : ''}<p class="bad" hidden></p><p><button class="btn">Save this row</button>${btn(n, 'cancel', t.k, 'Cancel', true)}${t.fresh ? '' : btn(n, 'add', t.k, 'Add a row under it', true) + btn(n, 'delete', t.k, 'Delete this row', true)}</p></form>`;
}

const view = (x, n, page) => (x.src && x.src.doc && page ? `<details class="page" data-page="${n},${page}"><summary>See page ${page}</summary><div class="pic"></div></details>` : '');

/** One row of the table, or its editor. */
export function row(x, n, t, notes = '', plain = false) {
  if (x.edit === t.k && !x.boxed) return `<tr><td colspan="6">${editor(n, t)}</td></tr>`;
  if (x.gone && x.gone.has(t.k)) notes += `<br><span class="mut">Not saved from here: it is the same entry as in ${esc(x.gone.get(t.k).file)}.</span>`;
  return `<tr class="${t.balanceCheck === 'mismatch' ? 'mis' : ''}"><td>${esc(t.date)}</td><td>${esc(t.description)}${t.reference ? ` <span class="mut">#${esc(t.reference)}</span>` : ''}${t.note ? `<br><span class="mut">${esc(t.note)}</span>` : ''}${notes}</td><td class="n">${cash(t.debit)}</td><td class="n">${cash(t.credit)}</td><td class="n">${cash(t.balance)}</td><td>${plain ? '' : btn(n, 'edit', t.k, 'Edit', true)}</td></tr>`;
}
export const HEAD = '<tr><th>Date</th><th>Description</th><th class="n">Money out</th><th class="n">Money in</th><th class="n">Balance</th><th></th></tr>';

const COMMON = ['USD', 'CAD', 'EUR', 'GBP', 'AUD', 'NZD', 'INR', 'CHF', 'SGD', 'HKD', 'ZAR'];
const RARE = 'AED ARS BDT BGN BHD BRL CLP CNY COP CRC CZK DKK DOP EGP FJD GEL GHS HUF IDR ILS ISK JMD JOD JPY KES KRW KWD KZT LBP LKR MAD MOP MUR MXN MYR NGN NOK NPR OMR PEN PGK PHP PKR PLN PYG QAR RON RSD RUB RWF SAR SEK THB TND TRY TTD TWD TZS UAH UGX UYU VND XAF XCD XOF XPF ZMW'.split(' ');

/** An OFX file has to name a currency. Asks for each account whose currency the statement doesn't show. Returns true when it asked. */
export function askMoney(x) {
  const s = x.r.summary, some = (s.accounts || []).some((a) => a.currency), several = s.sectionKind === 'accounts' && (s.accounts || []).length > 1;
  const need = several ? s.accounts.filter((a) => !a.currency && (some || !s.currency) && x.r.transactions.some((t) => t.account === a.account)).map((a) => a.account) : s.currency ? [] : [undefined];
  for (const account of need) if (!x.extra.some((d) => d.kind === 'money' && d.account === account)) x.extra.push({ kind: 'money', account, rows: [], page: null, read: null, named: [], text: "The statement doesn't say it." });
  return need.length > 0;
}

/** The questions of a file, above its table. */
export function questions(x, n) {
  const todo = open(x), out = [];
  x.boxed = false; // the row being corrected has its form in its question, or else in the table
  if (!todo.length) return '';
  const box = (d, text, ...b) => out.push(`<div class="ask"><p>${text}</p><p>${b.join('')}</p>${view(x, n, d.page || (rowsOf(x, d)[0] || {}).page || 1)}</div>`);
  for (const d of todo) if (d.kind === 'gap') box(d, `<b>${esc(d.text)}</b>`, btn(n, 'ok', keyOf(x, d), 'Go on without it'));      // first: a missing page explains sums that don't come out
  const sum = x.doubts.find((d) => d.kind === 'sum');
  if (sum) out.push(`<div class="ask"><p><b>${esc(sum.text)}</b> Correct the row that is wrong, add the one that is missing, or delete one that doesn't belong: the check runs again after every change.${sum.rows.length ? ' It goes wrong at the red row.' : ''}</p>${todo.some((d) => d.kind === 'sum') ? `<p>${btn(n, 'ok', keyOf(x, sum), 'I have compared every row, save it as it is', true)}</p>` : ''}</div>`);
  for (const d of todo.filter((q) => !byRow(q) && q.kind !== 'gap')) {
    const k = keyOf(x, d), t = rowsOf(x, d)[0];
    if (d.kind === 'order') {
      const a = d.read && !(x.r.summary.otherWay && x.fixed > (x.year ? x.year.length : 0)) ? ((of) => of.find((r) => other(r).slice(5) !== r.date.slice(5)) || of[0])(rowsOf(x, d).filter((r) => r.date && !r.dayByHand && other(r) && other(r) !== r.date)) : null;      // not '08/08', whose two readings only differ in the year: its answer would say nothing about the day of the others
      if (a) box(d, `<b>Which date is right for "${esc(a.description)}"?</b> ${esc(d.text)} Your answer sets all ${d.rows.length} dates.`, btn(n, 'ok', k, nice(a.date)), btn(n, 'turn', k, nice(other(a))));
      else box(d, `<b>${esc(d.text)}</b> Correct the rows in the table below, or say that they are right.`, btn(n, 'ok', k, 'The dates are right'));
    } else if (d.kind === 'year') {
      // the year of the first row; the rows after a New Year follow from it
      const r = rowsOf(x, d).find((q) => q.date) || t, now = Math.max(d.year, new Date().getFullYear());
      box(d, `<b>Which year is "${esc(r.description)}" on ${esc(nice(r.date).replace(/,? \d{4}$/, ''))} from?</b> ${esc(d.text)} Your answer dates the rows without a year. Printed month and year headings and dates you typed stay in place.`,
        ...Array.from({ length: 12 }, (_, i) => now - i).map((y) => btn(n, y === d.year ? 'ok' : 'year', y === d.year ? k : `${k}^${y}`, `${y}`)));
    }
    else if (d.kind === 'type') {
      const card = kindOf(x, d) === 'credit card';
      box(d, `<b>Is this a credit card or a bank account?</b> ${esc(d.text)}`, btn(n, card ? 'ok' : 'kind', k, 'Credit card'), btn(n, card ? 'kind' : 'ok', k, 'Bank account'));
    } else if (d.kind === 'way') {
      const own = x.r.transactions.filter((r) => r.amount && (d.account == null || r.account === d.account)), r = own[0];
      box(d, `<b>Is "${esc(r && r.description)}" for ${cash(Math.abs(r ? r.amount : 0))} money in or money out?</b> ${esc(d.text)} Your answer sets all ${own.length} rows.`, btn(n, r && r.amount > 0 ? 'ok' : 'swap', k, 'Money in'), btn(n, r && r.amount > 0 ? 'swap' : 'ok', k, 'Money out'));
    } else if (d.kind === 'missed') box(d, `<b>Is this line of page ${d.page} a transaction?</b> "${esc(d.line)}"`, btn(n, 'missing', k, 'Yes, add it'), btn(n, 'ok', k, "No, it isn't one"));
    else if (d.kind === 'money') {
      const first = [d.read, ...d.named].filter(Boolean), all = [...first, ...COMMON.filter((c) => !first.includes(c))], rest = RARE.filter((c) => !all.includes(c));
      box(d, `<b>Which currency is ${d.account ? `account ${esc(d.account)}` : 'this account'} in?</b> ${esc(d.text)} It is written into the OFX file.`, ...all.map((c, i) => btn(n, 'money', `${k}^${c}`, c, i >= first.length)), `<details><summary>Another currency</summary><p>${rest.map((c) => btn(n, 'money', `${k}^${c}`, c, true)).join('')}</p></details>`);
    } else if (d.kind === 'account') box(d, `<b>Do all these rows belong to one account?</b> ${esc(d.text)} If they don't, split the PDF and convert each account on its own.`, btn(n, 'ok', k, 'Yes, one account'));
    else if (d.kind !== 'compare' && d.kind !== 'sum') box(d, `<b>${esc(d.text)}</b>`, btn(n, 'ok', k, 'It is right'));
  }
  // rows one by one, with everything that speaks against each
  const per = new Map();
  for (const d of todo.filter(byRow)) for (const t of rowsOf(x, d).filter((r) => unread(r) || rest(x, d).includes(r))) per.set(t, [...(per.get(t) || []), d]);
  let k = 0;
  for (const [t, ds] of per) {
    if (++k > 25) break;
    if (x.edit === t.k) x.boxed = true;
    const kept = ds.some((d) => d.kind === 'held'), way = ds.some((d) => d.kind === 'way'), other = ds.some((d) => d.kind !== 'way');
    out.push(`<div class="ask"><p>${label(t)}</p><p>${[...new Set(ds.map((d) => d.text))].map(esc).join(' ')}</p>${x.edit === t.k ? editor(n, t) : `<p>${unread(t) ? '' : way && !other ? btn(n, 'in', t.k, 'Money in') + btn(n, 'out', t.k, 'Money out') : kept ? btn(n, 'posted', t.k, 'It was posted: save it') + btn(n, 'right', t.k, 'Still pending: mark it as pending') : btn(n, 'right', t.k, 'It is right as shown')}${btn(n, 'edit', t.k, 'Correct it', true)}</p>`}${view(x, n, t.page)}</div>`);
  }
  if (per.size > 25) out.push(`<p class="mut">${per.size - 25} more rows to look at after these.</p>`);
  return out.join('');
}

const kindOf = (x, d) => ((x.r.summary.accounts || []).find((a) => a.account === d.account) || x.r.summary).statementType || x.r.summary.statementType;

/** The rows, page by page beside a picture of the page where nothing printed proves them; one table otherwise. */
export function table(x, n) {
  const pages = (x.doubts || []).filter((d) => d.kind === 'compare');
  if (!pages.length) return `<div class="wrap"><table>${HEAD}${x.r.transactions.map((t) => row(x, n, t)).join('')}</table></div>`;
  const left = open(x), say = (t) => (x.doubts || []).filter((d) => byRow(d) && rowsOf(x, d).includes(t)).map((d) => `<br><span class="bad">${esc(d.text)}</span>`).join('');
  const all = [...new Set([...pages.map((d) => d.page), ...x.r.transactions.map((t) => t.page)])].sort((a, b) => a - b);
  return all.map((page) => {
    const d = pages.find((q) => q.page === page), rows = onPage(x, page), wait = d && left.includes(d);
    const lines = (x.doubts || []).filter((q) => q.kind === 'missed' && q.page === page);
    const last = rows[rows.length - 1];
    return `<section class="side${d ? '' : ' plain'}"><h4>Page ${page}</h4>${d ? `<p${d.picture ? ' class="bad"' : ''}>${esc(d.text)}</p><p class="mut slide">The picture is wider than the screen: slide it sideways to see the amounts.</p><div class="two"><div class="pic" data-page="${n},${page}" tabindex="0" aria-label="Picture of page ${page}">${x.src && x.src.doc ? 'Drawing the page...' : 'Open your statement at this page and compare.'}</div><div>` : ''}
<div class="wrap"><table>${HEAD}${rows.map((t) => row(x, n, t, d ? say(t) : '')).join('')}</table></div>
${d ? `${lines.length ? `<p class="bad">Lines of this page that are in no row:</p>${lines.map((q) => `<p>"${esc(q.line)}" ${btn(n, 'missing', keyOf(x, q), 'Add it', true)}</p>`).join('')}` : ''}${last ? '' : `<p>We found no rows on this page.</p>`}<p>${last ? '' : btn(n, 'first', page, 'Add a row', true)}${wait ? (rows.some(unread) ? '<span class="bad">Fill in the missing date or amount first.</span>' : btn(n, 'ok', keyOf(x, d), rows.length ? `All ${rows.length} rows match page ${page}, money in and money out too, and none is missing` : `Page ${page} has no transactions`)) : '<span class="ok">Compared by you.</span>'}</p></div></div>` : ''}</section>`;
  }).join('');
}

/** What is known about the rows, in words that claim no more than that. */
export function facts(x) {
  if (!x.ok) return [];
  const say = [...(x.facts || [])], own = [...x.ok].filter((k) => !k.startsWith('compare#')).length + new Set([...x.said.keys(), ...x.r.transactions.filter((t) => [...x.yes].some((k) => k.endsWith(`#${sig(t)}`))).map((t) => t.k)]).size;
  const seen = (x.doubts || []).filter((d) => d.kind === 'compare' && x.ok.has(keyOf(x, d))).length;
  if (seen) say.push(`${seen} page${seen > 1 ? 's' : ''} compared by you`);
  if (own) say.push(`${own} point${own > 1 ? 's' : ''} confirmed by you`);
  if (x.fixed) say.push(`${x.fixed} change${x.fixed > 1 ? 's' : ''} made by you`);
  return say;
}

const amount = (s) => { const v = String(s).replace(/[\s$€£,]/g, ''); return v === '' ? null : /^-?\d+(\.\d{1,2})?$/.test(v) ? Math.round(parseFloat(v) * 100) / 100 : NaN; };

/** Returns true when the reading changed or a question was answered. */
export function act(x, what, id) {
  const tx = x.r.transactions, at = tx.findIndex((t) => String(t.k) === id), t = tx[at], hit = [...x.doubts, ...x.extra].find((d) => keyOf(x, d) === (what === 'year' || what === 'money' ? id.replace(/\^\w+$/, '') : id));
  const done = (why) => { x.fixed++; x.changed = why; return true; };
  // once somebody has said which date is right, the guess about odd dates no longer stands
  const settled = () => rowsOf(x, hit).forEach((r) => { if (r.note) r.note = r.note.replace(/Date is far from the rows around it; check it against the statement\.\s*/, '').trim() || null; });
  if (hit && hit.kind === 'year' && (what === 'ok' || what === 'year')) {
    const own = rowsOf(x, hit), was = own.map((r) => r.date).join();
    roll(own, what === 'ok' ? hit.year : +id.slice(id.lastIndexOf('^') + 1));
    // Remember this reason and these rows AFTER the change. A new conflict must still surface.
    x.ok.add(keyOf(x, hit));
    if (was === own.map((r) => r.date).join()) return true;
    x.year = [...(x.year || []), hit.account ?? 0];
    return done('year');
  }
  if (what === 'ok') { x.ok.add(id); if (hit && hit.kind === 'order') settled(); return true; }
  if (what === 'right') {
    for (const d of x.doubts) if (byRow(d) && rowsOf(x, d).includes(t)) { if (d.kind === 'way') x.said.set(t.k, Math.sign(t.amount)); else x.yes.add(yes(d, t)); }
    return true;
  }
  if (what === 'in' || what === 'out') {
    const s = what === 'in' ? 1 : -1;
    x.said.set(t.k, s);
    if (Math.sign(t.amount) !== s) { t.amount = -t.amount; return done('way'); }
    return true;
  }
  if (what === 'posted') { delete t.pending; t.note = 'Taken as posted: you said so.'; return done('held'); }
  if (what === 'edit') { x.edit = t.k; return true; }
  if (what === 'cancel') { if (t && t.fresh) tx.splice(at, 1); x.edit = null; return true; }
  if (what === 'delete') { tx.splice(at, 1); x.edit = null; return done('delete'); }
  const blank = (page, near) => { const c = { date: near ? near.date : null, description: '', reference: null, amount: null, debit: null, credit: null, balance: null, balanceCheck: null, page, k: ++uid, fresh: true, ...(near && near.account ? { account: near.account } : {}) }; x.edit = c.k; return c; };
  if (what === 'add') { tx.splice(at + 1, 0, blank(t.page, t)); return true; }
  if (what === 'first') { const p = +id, j = tx.findIndex((r) => r.page > p); tx.splice(j < 0 ? tx.length : j, 0, blank(p, tx[Math.max(0, (j < 0 ? tx.length : j) - 1)])); return true; }
  if (!hit) return false;
  if (what === 'missing') {
    const j = tx.findIndex((r) => r.k === hit.after) + 1, c = blank(hit.page, tx[Math.max(0, j - 1)]);
    c.description = hit.line; c.guess = hit.amount;
    tx.splice(j, 0, c);
    return true;
  }
  if (what === 'turn') {
    const w = x.r.summary.otherWay, acc = hit.account;
    if (acc != null) {
      // one account of several: its rows as they are when read the other way, and no other account changes
      const mine = (r) => r.account === acc, now = tx.filter(mine), then = w ? w.transactions.filter(mine) : [], of = (sm) => (sm.accounts || []).find((a) => a.account === acc);
      const same = (a) => a.map((r) => `${r.description}~${r.amount}~${r.page}`).sort().join('|');
      const own = w && of(w.summary), here = of(x.r.summary);
      if (own && here && same(now) === same(then) && !(x.year || []).some((a) => a === acc || a === 0) && !(x.kind || []).includes(acc) && !(x.turnedAll || []).includes(acc) && !now.some((r) => r.byHand || r.fresh || x.said.has(r.k))) {
        const rows = structuredClone(then); rows.forEach((r) => { r.k = ++uid; });
        const from = tx.findIndex(mine); x.r.transactions = [...tx.filter((r, i) => !mine(r) && i < from), ...rows, ...tx.filter((r, i) => !mine(r) && i > from)];
        const a = structuredClone(own); x.r.summary.accounts = x.r.summary.accounts.map((q) => (q === here ? a : q));
        if (x.before.accounts) x.before.accounts = x.before.accounts.map((q) => (q.account === acc ? structuredClone(own) : q));
        x.turned = [...(x.turned || []), acc]; return done('order');
      }
    } else if (w && x.fixed === (x.year ? x.year.length : 0)) { // read the other way its rows or their order differ, so that whole reading is taken
      const was = x.r.summary; x.r = structuredClone(w); for (const k of ['pages', 'ocrPages', 'convertedAt', 'sourceBytes', 'sourceSha256']) if (k in was) x.r.summary[k] = was[k];
      x.r.transactions.forEach((r) => { r.k = ++uid; }); x.before = structuredClone(x.r.summary);
      x.turned = [...new Set([0, ...x.r.transactions.map((r) => r.account ?? 0)])]; x.ok = new Set(); x.yes = new Set(); x.said = new Map([['order', 1]]); x.extra = []; x.fixed = 0; delete x.year; delete x.changed;
      return true;
    } rowsOf(x, hit).forEach((r) => { if (r.date && !r.dayByHand) { const o = other(r); r.dateOther = r.date; r.date = o; } }); settled(); x.turned = [...(x.turned || []), hit.account ?? 0]; if (x.year) x.year = x.year.filter((a) => a !== (hit.account ?? 0)); x.said.set('order', 1); return done('order'); }
  if (what === 'money') {
    const code = id.slice(id.lastIndexOf('^') + 1), a = hit.account != null && (x.r.summary.accounts || []).find((q) => q.account === hit.account);
    // accounts without a currency of their own took the file's: they keep it, written out
    if (a) { x.r.summary.accounts.forEach((q) => { if (!q.currency && !x.r.summary.accounts.some((o) => o.currency) && x.r.summary.currency) q.currency = x.r.summary.currency; }); a.currency = code; } else x.r.summary.currency = code;
    x.money = [...(x.money || []), hit.account ?? 0]; x.extra = x.extra.filter((d) => d !== hit);
    return done('money');
  }
  if (what === 'swap' || what === 'kind') {
    if (what === 'kind') {
      const a = (x.r.summary.accounts || []).find((q) => q.account === hit.account) || x.r.summary;
      a.statementType = kindOf(x, hit) === 'credit card' ? 'bank' : 'credit card'; if (!x.r.summary.accounts) x.r.summary.statementType = a.statementType;
      x.kind = [...(x.kind || []), hit.account ?? 0];
      // its signs were read for the other kind: ask about them once more
      x.extra = [{ kind: 'way', all: true, account: hit.account, rows: [], page: null, text: 'It was read as the other kind before.' }];
      return done('kind');
    }
    tx.forEach((r) => { if (r.amount && (hit.account == null || r.account === hit.account)) r.amount = -r.amount; });
    x.turnedAll = [...(x.turnedAll || []), hit.account ?? 0];
    return done('swap');
  }
  return false;
}

/** The form of a corrected row. Returns a message when something is missing. */
export function fix(x, k, form) {
  const t = x.r.transactions.find((r) => String(r.k) === k), g = (name) => form.elements[name].value.trim();
  const o = amount(g('out')), i = amount(g('in')), b = amount(g('balance'));
  if ([o, i, b].some(Number.isNaN)) return 'Write amounts like 1234.56.';
  if ((o == null) === (i == null)) return 'Fill in either money out or money in.';
  if (o < 0 || i < 0) return 'Write the amount without a minus: the column says which way it goes.';
  if (!g('date') || !g('description')) return 'A row needs a date and a description.';
  if (t.fresh || t.date !== g('date')) { t.dayByHand = true; delete t.dateOther; } // typed by hand: there is no other way to read it
  Object.assign(t, { date: g('date'), description: g('description'), amount: o == null ? i : -o || 0, balance: b, byHand: true });
  if (!/by hand/.test(t.note || '')) t.note = `${t.note ? `${t.note} ` : ''}${t.fresh ? 'Added' : 'Corrected'} by hand.`;
  delete t.fresh; delete t.guess;
  x.said.set(t.k, Math.sign(t.amount)); x.edit = null; x.fixed++; x.changed = 'row';
  return '';
}

/** Takes over a new second look. Its points name rows by their place; here they get the rows' own names, which outlive an added row. */
export function take(x, look) {
  const tx = x.r.transactions, name = (i) => (tx[i] ? tx[i].k : null);
  x.facts = look.facts;
  // answers that hold for the whole file must not be asked again in other words
  x.doubts = look.doubts.filter((d) => !(d.kind === 'order' && d.read && (x.turned || []).includes(d.account ?? 0)) && !(d.kind === 'money' && (x.money || []).includes(d.account ?? 0)) && !(d.kind === 'type' && (x.kind || []).includes(d.account ?? 0))
    && !(d.kind === 'way' && d.all && (x.turnedAll || []).includes(d.account ?? 0)))
    .map((d) => ({ ...d, rows: d.rows.map(name), ...('after' in d ? { after: name(d.after) } : {}) }));
}

/** Nothing of this file may be saved while this is true. */
export const waiting = (x) => !x.out && (!x.doubts || x.edit != null || open(x).length > 0 || x.r.transactions.some((t) => t.fresh || unread(t)));

// ---- one last look at what no sum can prove: whose account it is, its currency and its dates
/** `list`: export.overview, with the places of the files as their names. */
export function overview(files, list, fixing) {
  const sum = (v) => v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const cell = (g) => `<td>${g.names.map((n) => esc(files[+n].name)).join('<br>')}</td><td>${g.ending ? `ends in <b>${esc(g.ending)}</b>` : '<b>no number found</b>'}${g.name && !(g.card && !/\d/.test(g.name)) ? `<br><span class="mut">${esc(g.name)}</span>` : ''}</td><td>${g.card ? 'Credit card' : { SAVINGS: 'Savings account', MONEYMRKT: 'Money market account', CHECKING: 'Checking or current account' }[g.kind] || 'Bank account'}</td><td>${g.currency ? esc(g.currency) : 'not shown'}</td><td>${esc(g.first || '?')}<br>to ${esc(g.last || '?')}</td><td class="n">${g.rows}${g.pending ? `<br><span class="mut">and ${g.pending} pending</span>` : ''}</td><td class="n">${sum(g.in)}</td><td class="n">${sum(g.out)}</td>`;
  const form = (g, i) => `<tr><td colspan="8"><form data-whose="${i}" data-of="${esc(JSON.stringify(g.parts))}"><p>${g.parts.length > 1 ? `<button type="button" class="btn alt" data-apart="${i}">${g.names.length > 1 ? 'These files' : 'These rows'} are not one account: keep them apart</button> ` : ''}<label>Last four digits <input name="ending" inputmode="numeric" maxlength="4" size="5" value="${esc(g.ending || '')}"></label> <label>Currency <input name="currency" maxlength="3" size="4" value="${esc(g.currency || '')}" placeholder="USD"></label> <button class="btn">Save this</button></p><p class="bad" hidden></p></form></td></tr>`;
  return `<section class="res" id="whose" tabindex="-1"><div class="ask" role="group" aria-label="One last look"><p><b>One last look: does this match the top of your statement${files.length > 1 ? 's' : ''}?</b> No sum can prove an account number, a currency or a year, so compare them before you save.</p>
<div class="wrap"><table><tr><th>File</th><th>Account</th><th>Kind</th><th>Currency</th><th>Dates</th><th class="n">Rows</th><th class="n">Money in</th><th class="n">Money out</th></tr>${list.map((g, i) => `<tr>${cell(g)}</tr>${fixing ? form(g, i) : ''}`).join('')}</table></div>
${list.some((g) => g.card) ? '<p>On a credit card, money in is what was paid or refunded to the card, and money out is purchases, fees and interest. Compare both with your statement: refunds printed exactly like purchases look like purchases to us.</p>' : ''}${fixing ? `<p>If the kind, the dates or the number of rows is wrong, or if the rows of one line belong to more than one account, don't save it: correct the rows below${files.length > 1 ? ' or leave that file out' : ''}.</p>` : ''}<p class="bad" id="unsaved" hidden>You typed something that isn't saved yet. Press "Save this" beside it, or put it back as it was.</p><p><button type="button" class="btn" data-agree="yes">Yes, it matches</button>${fixing ? '' : '<button type="button" class="btn alt" data-agree="no">Something is wrong</button>'}</p></div></section>`;
}
/** The summary that one account of one file has: its own, or the file's. */
export const partOf = (files, n, part) => { const s = files[+n].r.summary; return (part != null && (s.accounts || []).find((q) => q.account === part)) || s; };
/** What the reader typed about the account of one line. Returns a message when it can't be used. */
export function whose(files, g, ending, currency) {
  if (ending && !/^\d{4}$/.test(ending)) return 'Write the last four digits of the account number, or leave it empty.';
  if (currency && !/^[A-Z]{3}$/.test(currency)) return 'Write the currency as three letters, such as USD.';
  for (const [n, part] of g.parts) {
    const s = files[+n].r.summary, a = partOf(files, n, part);
    if (a !== s && !s.accounts.some((q) => q.currency)) s.accounts.forEach((q) => { q.currency = s.currency || null; });
    if ((a.accountEnding || '') !== ending) { a.accountEnding = ending || null; a.accountCheck = null; }
    if ((a.currency || '') !== currency) files[+n].money = (files[+n].money || []).filter((v) => v !== (part ?? 0));      // an earlier answer was about another currency
    a.currency = currency || null;
  }
  return '';
}

// ---- the same entry on two statements: saved twice it would be booked twice
const norm = (s) => String(s || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
const units = (x) => {
  const s = x.r.summary, one = !Array.isArray(s.accounts) || s.accounts.length < 2;
  return one ? [{ x, a: s, rows: x.r.transactions }] : s.accounts.map((a) => ({ x, a, file: s, rows: x.r.transactions.filter((t) => t.account === a.account) }));
};
// what is printed says that they are two accounts
const apart = (u, v) => ['accountEnding', 'accountCheck', 'currency'].some((k) => { const p = u.a[k] || (u.file || {})[k], q = v.a[k] || (v.file || {})[k]; return p && q && p !== q && !(k === 'accountCheck' && u.a.accountEnding && u.a.accountEnding === v.a.accountEnding); }); // (0055223344 and 55223344 can be one number)
// 'TIMBER INN REF 74812' and 'TIMBER INN ID 74812': the same number of four digits or more, or most of the same words
const words = (s) => norm(s).split(' ').filter((w) => /^\p{L}{3,}$/u.test(w)), numbers = (s) => (String(s || '').match(/\d{4,}/g) || []);
function akin(q, t) {
  if (norm(q.description) === norm(t.description) || q.balance != null && q.balance === t.balance) return true;
  const n = numbers(`${q.description} ${q.reference || ''}`), m = new Set(numbers(`${t.description} ${t.reference || ''}`));
  if (n.some((v) => m.has(v))) return true;
  const a = new Set(words(q.description)), b = new Set(words(t.description)), both = [...a].filter((w) => b.has(w)).length;
  return both > 0 && both >= 0.6 * Math.min(a.size, b.size);
}
// a payment can stand under the day it was made on one statement and the day it was posted on the other
const days = (t) => [t.date, t.dateAlso, t.dateAlso && turned(t.dateAlso)].filter(Boolean);
const sameDay = (q, t) => q.date === t.date || !!(q.dateAlso || t.dateAlso) && days(q).some((d) => days(t).some((e) => d.slice(5) === e.slice(5))) && Math.abs(day(q.date) - day(t.date)) < 46;
// one list goes by the day of the purchase and the other by the day of the booking, or a number names the same payment a few days apart
// 'TXN ID F2NX813K' or 'AUTH 813K22': one payment has one, whatever day each statement gives it
const ids = (t) => {
  const x = `${t.description || ''} ${t.reference || ''}`.toUpperCase(), out = [];
  // what a label announces is a number, also without a digit ('REF ZXCVBNMK') and in pieces ('REF QP/71/23', 'REF QP 71 23')
  for (const m of x.matchAll(/(?<![A-Z0-9])(?:TXN|TRN|TRANS(?:ACTION)?|TRACE|REF(?:ERENCE)?|ID|AUTH(?:ORI[SZ]ATION)?|CONF(?:IRMATION)?|SEQ|ARN|RRN)\b[.#: ]*(?:(?:ID|NO|NR|NUM|NUMBER|CODE)\b[.#: ]*)?([A-Z0-9][A-Z0-9/._-]*(?: (?=[A-Z0-9/._-]*\d)[A-Z0-9/._-]+){0,3})/g)) {
    const v = m[1].split(' '), all = v.join('').replace(/[^A-Z0-9]/g, ''), one = v[0].replace(/[^A-Z0-9]/g, '');
    for (const w of [all, one]) if (/\d/.test(w) ? w.length > 2 : w.length > 4) out.push(w);
  }
  for (const n of t.numberIs || []) if (n.startsWith('ref:')) out.push(n.slice(4));
  out.push(...(x.match(/\b[A-Z0-9-]{6,}\b/g) || []).filter((w) => /[A-Z]/.test(w) && (w.match(/\d/g) || []).length > 1).map((w) => w.replace(/-/g, '')));
  return [...new Set(out)];
};
// the same check, or one number that a heading or a label calls the payment's own ('Transaction ID', 'TXN ID', 'Trace'): no second payment has it, however far apart the days are
const CHECK = /(?<![A-Z0-9])(?:CHECK|CHEQUE|CHQ|CHK|CK)[^A-Z0-9]*(?:(?:NO|NR|NUM|NUMBER)\b[^A-Z0-9]*)?(\d{1,10})\b(?![.,/]\d)/g, OWN = /(?<![A-Z0-9])(?:(?:TXN|TRN)\b[^A-Z0-9]*(?:(?:ID|NO|NR|NUM|NUMBER|REF)\b[^A-Z0-9]*)?|(?:TRAN|TRANS|TRANSACTION|UNIQUE)\b[^A-Z0-9]*(?:ID|NO|NR|NUM|NUMBER)\b[^A-Z0-9]*|(?:TRACE|ARN|RRN|CONF|CONFIRMATION)\b[^A-Z0-9]*(?:(?:ID|NO|NR|NUM|NUMBER|CODE)\b[^A-Z0-9]*)?)([A-Z0-9][A-Z0-9/._-]*)/g;
const text = (t) => `${t.description || ''} ${t.reference || ''}`.toUpperCase(), bare = (s) => s.replace(/[^A-Z0-9]/g, '');
const named = (t, kind) => new Set([...(t.numberIs || []).filter((x) => x.startsWith(`${kind}:`)).map((x) => x.slice(kind.length + 1)), ...[...text(t).matchAll(kind === 'check' ? CHECK : OWN)].map((m) => (kind === 'check' ? m[1].replace(/^0+/, '') : bare(m[1])))].filter((x) => x.length > (kind !== 'check')));
const holds = (t, v) => named(t, 'id').has(v) || v.length > 3 && /\d/.test(v) && text(t).split(/\s+/).some((w) => bare(w) === v);
const ownNumber = (q, t) => [...named(q, 'check')].some((v) => named(t, 'check').has(v)) || [...named(q, 'id')].some((v) => holds(t, v)) || [...named(t, 'id')].some((v) => holds(q, v));
// what a person writes comes back: 'REF RENT', 'REF 4417'
const wordy = (v) => /^[A-Z]+$/.test(v) && (v.match(/[AEIOUY]/g) || []).length >= v.length / 6 || /^\d{1,5}$/.test(v);
const byId = (q, t) => { const own = new Set(ids(t)); return ids(q).some((x) => own.has(x)); };
// a standing payment can carry one reference every time ('RENT REF FLAT 12'): where a list has it more than once, the number names no single payment
const single = (q, t, u, v) => { const own = new Set(ids(t)), both = ids(q).filter((x) => own.has(x)); return both.some((x) => [u, v].every((w) => w.rows.filter((r) => r.amount === q.amount && ids(r).includes(x)).length < 2)); };
const shared = (q, t) => { const own = new Set(ids(t)); return ids(q).filter((x) => own.has(x)); };
const nearDay = (q, t, u, v) => { const k = (w) => (w.file || w.a).dateName || (w.file || w.a).dateKind || null, gap = Math.abs(day(q.date) - day(t.date)); if (ownNumber(q, t) && [u, v].every((w) => w.rows.filter((r) => r.amount === q.amount && ownNumber(r, q)).length < 2)) return true; if (gap > 21) return false; if (byId(q, t) && (single(q, t, u, v) && !(follows(u, v) && shared(q, t).every(wordy)) || !follows(u, v))) return true; if (gap > 12) return false; const n = numbers(`${q.description} ${q.reference || ''}`), m = new Set(numbers(`${t.description} ${t.reference || ''}`)); return n.some((x) => x.length > 4 && m.has(x)) && !follows(u, v) || gap < 6 && k(u) !== k(v) && akin(q, t); };
// two reports of one account that open and close on the same balances are the same payments, whatever day each goes by; where nothing moved in the end, the text has to be alike too
const onePaper = (u, v) => u.x !== v.x && ['openingBalance', 'closingBalance'].every((k) => u.a[k] != null && u.a[k] === v.a[k]), oneOf = (q, t, u, v) => onePaper(u, v) && Math.abs(day(q.date) - day(t.date)) < 20 && (u.a.openingBalance !== u.a.closingBalance || akin(q, t));
// one closes on the balance the other one opens with, and the days don't overlap (two reports of one period that come to nothing open and close on the same balance as well): each has its own payments, and 'PARK METERS 52367' was paid twice
const follows = (u, v) => { const [p, q] = [u, v].sort((a, b) => ((a.a.firstDate || '') < (b.a.firstDate || '') ? -1 : 1)).map((w) => w.a); return p.reconciled === true && q.reconciled === true && !!p.closingBalance && p.closingBalance === q.openingBalance && !(p.openingBalance === q.openingBalance && p.closingBalance === q.closingBalance) && !!p.lastDate && p.lastDate < q.firstDate; };
// a payment and what gave it back, both with their numbers, come again in the next report: the balances hold with and without them
const cameBack = (q, t, u, v) => { const like = (a, b) => a.amount === b.amount && /\d{3}/.test(a.description || '') && norm(a.description) === norm(b.description) && Math.abs(day(a.date) - day(b.date)) < 46;
  return u.x !== v.x && like(q, t) && u.rows.some((r) => r.amount === -q.amount && Math.abs(day(r.date) - day(q.date)) < 15 && v.rows.some((w) => like(r, w))); };
/** The files and accounts that share entries, each with the rows to leave out when they are the same ones. `said`: the answers so far. */
export function twice(files, said = new Map()) {
  const all = files.filter((x) => !x.out && !x.error && x.r.transactions.length).flatMap(units), gone = new Map(), asks = [];
  for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) {
    const u = all[i], v = all[j], known = u.a.accountEnding && u.a.accountEnding === v.a.accountEnding;
    const left = new Map(), pairs = [];
    for (const t of u.rows) if (t.amount && t.date && !gone.has(t.k)) { if (left.has(t.amount)) left.get(t.amount).push(t); else left.set(t.amount, [t]); }
    // the surest pairs first, over all rows: 'DAILY BREAD' must not take the place of the same 'TIMBER INN' further down
    const taken = new Set(), fit = [(r, t) => sameDay(r, t) && norm(r.description) === norm(t.description), (r, t) => sameDay(r, t) && akin(r, t), (r, t) => nearDay(r, t, u, v), (r, t) => cameBack(r, t, u, v), sameDay, (r, t) => oneOf(r, t, u, v) && akin(r, t), (r, t) => oneOf(r, t, u, v)];
    for (const ok of fit) for (const t of v.rows) {
      if (!t.amount || !t.date || gone.has(t.k) || taken.has(t)) continue;
      const q = (left.get(t.amount) || []).find((r) => ok(r, t));
      if (q) { left.get(t.amount).splice(left.get(t.amount).indexOf(q), 1); taken.add(t); pairs.push([q, t]); }
    }
    const place_ = new Map(v.rows.map((t, i) => [t, i])); pairs.sort((a, b) => place_.get(a[1]) - place_.get(b[1]));
    const same = pairs.filter(([q, t]) => norm(q.description) === norm(t.description)).length, alike = pairs.filter(([q, t]) => akin(q, t) || byId(q, t) || ownNumber(q, t)).length;
    // other numbers are printed: only a list that comes back row for row says that one of them was misread or isn't the account's
    if (apart(u, v) && same < 3) continue;
    // two accounts of one paper can carry the same fee on the same day; a whole list that comes back is a copy. Two months of one account share an entry when their dates overlap
    const months = u.x === v.x && (u.file.sectionKind === 'periods' || known);
    if (u.x === v.x && !months ? same < 2 || same < Math.min(u.rows.length, v.rows.length) : !(alike || known && pairs.length || pairs.length > 2)) continue;
    const id = pairs.flat().map(sig).join('|'), what = said.get(id);
    // of a pending row and the same one posted, the posted one stays
    const drop = (q, t) => { const [out, stays, f] = q.pending && !t.pending ? [q, t, v] : [t, q, u]; gone.set(out.k, { file: f.x.name, k: stays.k }); };
    if (what === 'once') pairs.forEach(([q, t]) => drop(q, t));
    if (what === 'each') {
      // some are the same and some are not: one question for each
      for (const [q, t] of pairs) {
        const one = `${id}/${q.k}~${t.k}`, w = said.get(one);
        if (w === 'once') drop(q, t);
        asks.push({ id: one, a: u, b: v, pairs: [[q, t]], what: w, alike: akin(q, t) ? 1 : 0 });
      }
      continue;
    }
    asks.push({ id, a: u, b: v, pairs, what, alike });
  }
  return { asks, gone, open: asks.filter((q) => !q.what) };
}
const place = (u, v) => `${esc(u.x.name)}${u.x === v.x ? `, account ${u.a.account}` : ''}`;
/** The question above the files. `n`: its place in the list. */
export function twiceAsk(q, n) {
  const k = q.pairs.length, b = (what, label, alt) => `<button type="button" class="btn${alt ? ' alt' : ''}" data-twice="${n},${what}">${label}</button>`;
  const where = q.a.x === q.b.x ? `twice in ${esc(q.a.x.name)}` : `both in ${place(q.a, q.b)} and in ${place(q.b, q.a)}`;
  if (q.what) return `<p class="told">${k} entr${k > 1 ? 'ies are' : 'y is'} ${where}. ${q.what === 'once' ? 'You said they are copies: they are saved once.' : 'You said they are different: all of them are saved.'} ${q.what === 'once' ? b('both', 'Save all of them', true) : b('once', 'Save them once', true)}</p>`;
  const list = q.pairs.map(([s, t]) => `<tr><td>${esc(s.date)}${s.date === t.date ? '' : `<br><span class="mut">and: ${esc(t.date)}</span>`}</td><td>${esc(s.description)}${norm(s.description) === norm(t.description) ? '' : `<br><span class="mut">and: ${esc(t.description)}</span>`}</td><td class="n">${s.amount < 0 ? cash(-s.amount) : ''}</td><td class="n">${s.amount > 0 ? cash(s.amount) : ''}</td></tr>`).join('');
  return `<div class="ask" role="group" aria-label="The same entries twice?"><p><b>${k === 1 ? 'Is this one entry, or two?' : `Are these ${k} entries the same ones?`}</b> ${k === 1 ? 'It is' : 'They are'} ${where}, with the same ${q.pairs.every(([s, t]) => s.date === t.date) ? 'date and amount' : q.pairs.every(([s, t]) => sameDay(s, t)) ? 'amount, and one of their dates is the same' : 'amount and dates a few days apart'}. If ${k === 1 ? 'it is one payment' : 'they are the same payments'}, saving both would book ${k === 1 ? 'it' : 'them'} twice.</p>
<div class="wrap"><table><tr><th>Date</th><th>Description</th><th class="n">Money out</th><th class="n">Money in</th></tr>${list}</table></div>
<p>${b('once', k === 1 ? 'The same one: save it once' : 'The same ones: save them once')}${b('both', k === 1 ? 'Two different ones: save both' : 'Different ones: save all of them')}${k === 1 ? '' : b('each', 'Some are, some are not: ask me one by one', true)}</p></div>`;
}
