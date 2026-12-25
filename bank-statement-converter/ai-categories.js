// Optional on-device spending categories for the bank statement converter, using
// Chrome's built-in Prompt API (Gemini Nano, Chrome 148+ on desktop) with a JSON schema
// so every answer is one of a fixed list of categories. Transactions never leave the
// browser. Browsers without the API never see the button.
// Docs: https://developer.chrome.com/docs/ai/prompt-api
(function () {
  'use strict';
  const CATS = ['Income', 'Transfer', 'Groceries', 'Dining', 'Shopping', 'Transport and fuel', 'Travel', 'Rent and mortgage',
    'Utilities and phone', 'Subscriptions and software', 'Health', 'Insurance', 'Bank fees and interest', 'Cash and ATM',
    'Taxes and government', 'Business services', 'Other'];
  const BATCH = 15;
  const OPTS = { expectedInputs: [{ type: 'text', languages: ['en'] }], expectedOutputs: [{ type: 'text', languages: ['en'] }] };

  // Group key: the description without numbers, dates and card digits, so repeat merchants are asked about once.
  const key = (d) => String(d || '').toUpperCase().replace(/[0-9#*/\\.-]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 80);

  function schema(n) {
    return { type: 'object', properties: { items: { type: 'array', minItems: n, maxItems: n, items: { type: 'object',
      properties: { n: { type: 'integer' }, category: { type: 'string', enum: CATS } }, required: ['n', 'category'] } } }, required: ['items'] };
  }

  function csvCell(v) { const s = v == null ? '' : String(v); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }

  if (typeof module !== 'undefined') { module.exports = { CATS, key, schema, csvCell }; return; }
  if (!('LanguageModel' in self)) return;

  const $ = (id) => document.getElementById(id);
  const ev = (n) => { try { window.goatcounter && window.goatcounter.count && window.goatcounter.count({ path: n, event: true }); } catch (e) { /* ignore */ } };
  const money = (x) => (x < 0 ? '-' : '') + Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  let state = 'unknown', busy = false, last = null;

  async function check() {
    try { state = await LanguageModel.availability(OPTS); } catch (e) { state = 'unavailable'; }
    return state;
  }

  async function run() {
    if (busy) return;
    const from = window.rentleyBankResults, results = (from || []).filter((x) => x.r && x.r.transactions && x.r.transactions.length);
    if (!results.length) return;
    busy = true; $('ai-btn').disabled = true; ev('bsc-ai-categories');
    const note = $('ai-note'); const t0 = performance.now();
    try {
      const session = await LanguageModel.create({
        ...OPTS,
        initialPrompts: [{ role: 'system', content: 'You sort bank statement transactions into spending categories. Use only the categories you are given. Card payments, payroll and refunds are judged by the merchant or payer name. Moving money between the account holder\'s own accounts, card payments and Zelle/Venmo/PayPal transfers to people are Transfer. When unsure, answer Other.' }],
        monitor(m) { m.addEventListener('downloadprogress', (e) => { note.textContent = `Downloading Chrome's AI model (one time): ${Math.round(e.loaded * 100)}%`; }); },
      });
      const groups = new Map(); let idx = 0;
      for (const x of results) for (const t of x.r.transactions) {
        const k = key(t.description) || '(no description)';
        if (!groups.has(k)) groups.set(k, { desc: t.description, dir: t.credit ? 'money in' : 'money out', txs: [] });
        groups.get(k).txs.push({ file: x.name, t, i: idx++ });
      }
      const list = [...groups.values()];
      for (let i = 0; i < list.length; i += BATCH) {
        const part = list.slice(i, i + BATCH);
        note.textContent = `Sorting ${Math.min(i + BATCH, list.length)} of ${list.length} payees on this device...`;
        const prompt = 'Categories: ' + CATS.join(', ') + '.\nGive a category for each numbered transaction.\n' +
          part.map((g, j) => `${j + 1}. ${g.desc} (${g.dir})`).join('\n');
        let got = [];
        try { got = JSON.parse(await session.prompt(prompt, { responseConstraint: schema(part.length), omitResponseConstraintInput: true })).items || []; }
        catch (e) { got = []; }
        part.forEach((g, j) => {
          const hit = got.find((o) => o && o.n === j + 1);
          g.category = hit && CATS.includes(hit.category) ? hit.category : 'Other';
        });
      }
      session.destroy && session.destroy();
      if (from !== window.rentleyBankResults) { busy = false; $('ai-btn').disabled = false; note.textContent = 'The rows changed in the meantime: start again.'; return; }
      // Totals by category (out is negative, in is positive)
      const tot = new Map(), curs = new Set(list.flatMap((g) => g.txs.map((x) => x.t.currency || '')));
      const rows = [];
      for (const g of list) for (const { file, t, i } of g.txs) {
        const amt = (t.credit || 0) - (t.debit || 0);
        const name = curs.size > 1 ? `${g.category} (${t.currency || 'no currency'})` : g.category;      // dollars and euros are never added up
        const c = tot.get(name) || { out: 0, in: 0, n: 0 };
        if (amt < 0) c.out += -amt; else c.in += amt; c.n++;
        tot.set(name, c);
        rows.push([i, file, t.date, t.description, amt.toFixed(2), t.currency || '', g.category]);
      }
      last = rows.sort((a, b) => a[0] - b[0]).map((r) => r.slice(1)); last.from = from;
      const sorted = [...tot.entries()].sort((a, b) => (b[1].out - a[1].out) || (b[1].in - a[1].in));
      const out = $('ai-out');
      out.innerHTML = '<div class="wrap" style="margin-top:10px"><table><tr><th>Category</th><th class="n">Transactions</th><th class="n">Money out</th><th class="n">Money in</th></tr>' +
        sorted.map(([c, v]) => `<tr><td>${c}</td><td class="n">${v.n}</td><td class="n">${v.out ? money(v.out) : ''}</td><td class="n">${v.in ? money(v.in) : ''}</td></tr>`).join('') +
        '</table></div><p style="margin:8px 0 0"><button class="btn alt" id="ai-dl">Download CSV with categories</button></p>';
      out.hidden = false;
      $('ai-dl').addEventListener('click', download);
      const wait = results.reduce((k, x) => k + (x.pending || 0), 0);
      note.textContent = `${wait ? `${wait} pending row${wait > 1 ? 's are' : ' is'} left out. ` : ''}Done in ${((performance.now() - t0) / 1000).toFixed(1)} s, on this computer. These are suggestions from a small AI model: check them before you file taxes or books with them.`;
    } catch (e) {
      note.textContent = 'Chrome could not run its on-device AI here (' + ((e && e.message) || e) + ').';
      ev('bsc-ai-error');
    }
    busy = false; $('ai-btn').disabled = false;
  }

  function download() {
    if (!last || last.from !== window.rentleyBankResults) return;
    const csv = 'File,Date,Description,Amount,Currency,Category\n' + last.map((r) => r.map(csvCell).join(',')).join('\n') + '\n';
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
    a.download = 'statement-categories.csv'; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    ev('bsc-ai-categories-download');
  }

  window.rentleyAfterBank = async function () {
    $('ai-out').hidden = true; last = null;
    if (!(window.rentleyBankResults || []).some((x) => x.r.transactions.length)) { $('ai').hidden = true; return; }
    const s = state === 'unknown' ? await check() : state;
    if (s === 'unavailable' || !(window.rentleyBankResults || []).some((x) => x.r.transactions.length)) return;
    $('ai').hidden = false;
    $('ai-note').textContent = s === 'available'
      ? 'Uses the AI model built into Chrome. Your transactions stay on this computer.'
      : 'Uses the AI model built into Chrome, a one-time download. Your transactions stay on this computer.';
  };

  window.addEventListener('DOMContentLoaded', () => { const b = $('ai-btn'); if (b) b.addEventListener('click', run); check(); });
})();
