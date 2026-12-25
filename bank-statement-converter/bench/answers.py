"""Answers given on the page: a true answer must lead to the right dates, and to no further question. It runs the page's own review.js in
Node. All statements are invented. Usage: python3 answers.py. Exit code 1 when one fails."""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'py')]
import bankparse as b, proof
from second_look import read, row, two, short, head, C, D, A as A_

NODE = """
import { readFileSync } from 'node:fs';
const review = await import(process.argv[2]);
const { r, doubts, facts, how } = JSON.parse(readFileSync(process.argv[3], 'utf8'));
const x = { r, src: {}, doubts: null };
review.start ? review.start(x) : 0;
review.take(x, { doubts, facts });
const html = review.questions(x, 0), said = [...html.matchAll(/data-rev="0,(\\w+),([^"]*)">([^<]*)</g)].map((m) => ({ what: m[1], id: m[2].replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&#39;/g, "'"), label: m[3] }));
const b = said.find((q) => q.label === how);
if (!b) { console.log(JSON.stringify({ r, labels: said.map((q) => q.label), html })); process.exit(0); }
review.act(x, b.what, b.id);
const look = JSON.parse(process.argv[4] || 'null');
console.log(JSON.stringify({ r: x.r, labels: said.map((q) => q.label), html, turned: x.turned || null }));
"""


def answer(pages, r, how):
    d = proof.check(pages, r)
    with tempfile.TemporaryDirectory() as t:
        js, data = os.path.join(t, 'a.mjs'), os.path.join(t, 'd.json')
        open(js, 'w').write(NODE); json.dump({'r': r, 'doubts': d['doubts'], 'facts': d['facts'], 'how': how}, open(data, 'w'))
        got = subprocess.run(['node', js, 'file://' + os.path.abspath(os.path.join(HERE, '..', 'review.js')), data], capture_output=True, text=True)
    if got.returncode:
        print(got.stderr); sys.exit(1)
    return json.loads(got.stdout)


PLAY = """
import { readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
const review = await import(process.argv[2]);
const { r, pages, truth, order, only, typed } = JSON.parse(readFileSync(process.argv[3], 'utf8'));
const x = { r, src: {}, doubts: null }, log = [], asked = [];
const look = () => JSON.parse(spawnSync('python3', [process.argv[4], '--look'], { input: JSON.stringify({ pages, r: x.r, before: x.changed ? x.before : null }), encoding: 'utf8', maxBuffer: 1e9 }).stdout.trim().split('\\n').pop());
const got = () => { const l = look(); if (l.r) x.r = l.r; review.take(x, l); };
const plain = (s) => s.replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&#39;/g, "'");
review.start(x); got();
for (const [w, date] of typed || []) { const t = x.r.transactions.find((q) => q.description === w), v = (value) => ({ value }); review.fix(x, String(t.k), { elements: { date: v(date), description: v(w), out: v(t.amount < 0 ? String(-t.amount) : ''), in: v(t.amount > 0 ? String(t.amount) : ''), balance: v('') } }); got(); }
for (let i = 0; i < 12; i++) {
  const html = review.questions(x, 0), asks = html.split('<div class="ask">').slice(1).map((h) => ({ h: plain(h), b: [...h.matchAll(/data-rev="0,(\\w+),([^"]*)">([^<]*)</g)].map((m) => ({ what: m[1], id: plain(m[2]), label: m[3] })) }));
  asked.push(asks.length);
  if (only) { if (i === only) break; const a = asks.find((q) => q.b.some((b) => ['right', 'in', 'out'].includes(b.what))); if (!a) break; const b = a.b.find((q) => ['right', 'in', 'out'].includes(q.what)); review.act(x, b.what, b.id); continue; }
  if (!asks.length) break;
  const pick = [...order, ...Object.keys(truth)].flatMap((w) => asks.filter((a) => a.h.includes(`"${w}"`)))[0];
  const b = pick && pick.b.find((q) => Object.entries(truth).some(([w, d]) => pick.h.includes(`"${w}"`) && (q.label === d || q.label === d.slice(-4))));
  log.push([pick && pick.h.slice(0, 160), b && b.label]);
  if (!b) break;
  review.act(x, b.what, b.id); got();
}
console.log(JSON.stringify({ r: x.r, open: review.questions(x, 0).length > 0, log, asked }));
"""
nice_ = lambda d: __import__('datetime').date.fromisoformat(d).strftime('%B %-d, %Y')


def play(pages, r, truth, order, only=0, typed=()):
    """The whole conversation, with a new second look after every answer, as on the page."""
    with tempfile.TemporaryDirectory() as t:
        js, data = os.path.join(t, 'a.mjs'), os.path.join(t, 'd.json')
        open(js, 'w').write(PLAY); json.dump({'r': r, 'pages': [[(w.x0, w.y0, w.x1, w.y1, w.t) for w in p] for p in pages], 'truth': truth, 'order': order, 'only': only, 'typed': typed}, open(data, 'w'))
        got = subprocess.run(['node', js, 'file://' + os.path.abspath(os.path.join(HERE, '..', 'review.js')), data, os.path.abspath(__file__)], capture_output=True, text=True)
    if got.returncode:
        print(got.stderr[-1500:]); sys.exit(1)
    return json.loads(got.stdout)


if '--look' in sys.argv:       # the page's own look(), for play()
    q = json.load(sys.stdin)
    if q['before']:
        proof.recount(q['r'], q['before'])
    d = proof.check([[b.Word(*w) for w in p] for p in q['pages']], q['r'])
    print(json.dumps({'r': q['r'], 'doubts': d['doubts'], 'facts': d['facts']}, default=str)); sys.exit(0)

fails, n = [], 0


def case(name, rows, answers, days):
    global n
    n += 1
    pages, r = read(rows)
    for how in answers:
        got = answer(pages, r, how); r = got['r']
        if how not in got['labels']:
            print('no such answer:', how, got['labels'])
    left = [d['kind'] for d in proof.check(pages, r)['doubts'] if d['kind'] not in ('order', 'year')]
    if days is None:       # the rows may be listed either way round: each has its own date
        days = [{'MAYBANKER': '2025-01-04', 'HILLFOG': '2024-12-05'}.get(t['description']) for t in r['transactions']]
    if [t['date'] for t in r['transactions']] != days or left:
        fails.append(name); print('WRONG:', name, [t['date'] for t in r['transactions']], left)


ny = lambda a, z: short() + [row(a, 'HILLFOG', (C, '-20.00')), row(z, 'MAYBANKER', (C, '-30.00')), 'Closing balance 950.00']
case('December and January, 2023', ny('12/28', '01/05'), ['2023'], ['2023-12-28', '2024-01-05'])
case('the same with the day first', ny('05/12', '04/01'), ['December 5, 2025'], ['2025-12-05', '2026-01-04'])
case('29 February', ny('Feb 27', 'Feb 29'), ['2020'], ['2020-02-27', '2020-02-29'])
newest = ['Closing balance 950.00', 'Everyday Checking', head((A_, 'Amount'), (C, 'Balance')), row('04/01', 'MAYBANKER', (A_, '-30.00'), (C, '950.00')), row('05/12', 'HILLFOG', (A_, '-20.00'), (C, '980.00')), 'Opening balance 1000.00']
case('newest first, the day first, no year', newest, ['January 4, 2026', '2024'], None)
case('the same, the year answered first', newest, ['2024', 'January 4, 2024', '2024'], None)
A = lambda d1, d2: two('1111', '1000.00', 'Date', d1, d2, 'HILLFOG', 'MAYBANKER', '950.00')
B = lambda d1, d2: two('2222', '250.00', 'Date', d1, d2, 'SHOPSHOP', 'RED ROSES', '200.00')
case('one account day first, the other month first', [A('05/03/2026', '06/03/2026'), B('03/05/2026', '03/06/2026')], ['March 5, 2026'], ['2026-03-05', '2026-03-06', '2026-03-05', '2026-03-06'])
case('a new year in the period', ['Everyday Checking', 'Statement period 05/12/2025 - 04/01/2026', *short()[1:], row('05/12', 'HILLFOG', (C, '-20.00')), row('04/01', 'MAYBANKER', (C, '-30.00')), 'Closing balance 950.00'], [], ['2025-12-05', '2026-01-04'])
for how in ('CAD', 'USD'):
    n += 1
    pages, r = read(['Statement currency: USD', *short(), row('03/02/2026', 'HILLFOG', (C, '-20.00')), 'Settlement account: CAD', row('03/05/2026', 'MAYBANKER', (C, '-30.00')), 'Closing balance 950.00'])
    got = answer(pages, r, how); again = [d for d in proof.check(pages, got['r'])['doubts'] if d['kind'] == 'account']
    if got['r']['summary'].get('currency') != how or again:
        fails.append('currency ' + how); print('WRONG: currency', how, got['labels'], got['r']['summary'].get('currency'), again)
import typed
def typed_case(name, how, rows, currency=None):
    global n
    n += 1
    pages, r, _ = typed.show(name)
    for h in how:
        got = answer(pages, r, h); r = got['r']
        if h not in got['labels']:
            print('no such answer:', h, got['labels'])
    out = [(t['date'], t['description'], t['amount']) for t in r['transactions']]
    if out != rows or currency and r['summary'].get('currency') != currency:
        fails.append(name); print('WRONG:', name, out, r['summary'].get('currency'))


typed_case('newest', ['January 11, 2026', '2026'], [('2026-01-11', 'ALDER CAFE', -20.0), ('2025-12-12', 'OWL INN', -30.0)])
typed_case('march', ['March 5, 2026'], [('2026-03-14', 'ALDER CAFE', -20.0), ('2026-03-16', 'OWL INN', -30.0), ('2026-03-05', 'FIR BOOKS', -20.0), ('2026-03-06', 'CHERRY BOOKS', -30.0)])
typed_case('money: Currency: Bitcoin', ['MXN'], [('2026-03-16', 'RIVER CAFE', -20.0), ('2026-03-17', 'BARN GROCER', -36.0)], 'MXN')
# two accounts, one written month first and one day first: an answer about one leaves the other alone
account = lambda no, a, b: f'''
Everyday Checking Account {no}
Opening Balance 1000.00
Date                            Description                 Amount
{a[0]}                      {a[1]:<22}     -20.00
{b[0]}                      {b[1]:<22}     -30.00
Closing Balance 950.00
'''
for years in ('/2026', ''):
    two_ = [account('1111', ('03/08' + years, 'ALDER CAFE'), ('04/02' + years, 'OWL INN')), account('2222', ('05/03' + years, 'FIR BOOKS'), ('06/03' + years, 'PLUM HOTEL'))]
    good = {'ALDER CAFE': '2026-03-08', 'OWL INN': '2026-04-02', 'FIR BOOKS': '2026-03-05', 'PLUM HOTEL': '2026-03-06'}
    sure = lambda w: nice_(good[w])
    for order in (('ALDER CAFE', 'FIR BOOKS'), ('FIR BOOKS', 'ALDER CAFE')):
        n += 1
        pages, r = typed.read(two_)
        got = play(pages, r, {w: sure(w) for w in good}, order)
        out = {t['description']: t['date'] for t in got['r']['transactions']}
        if out != good or got['open'] or [t['account'] for t in got['r']['transactions']] != [t['account'] for t in r['transactions']]:
            fails.append('two orders'); print('WRONG: two accounts, two orders', years, order, out, got['open'], got['log'])
# '08/08' is the same day read either way: the question must be about a row whose answer tells the two readings apart
n += 1
pages, r = typed.read([account('1111', ('08/08', 'ALDER CAFE'), ('09/08', 'OWL INN')), account('2222', ('09/05/2025', 'FIR BOOKS'), ('10/05/2025', 'PLUM HOTEL'))])
asked = [q for q in answer(pages, r, '')['labels'] if q.startswith('August 8')]
if asked:
    fails.append('08/08'); print('WRONG: asked about 08/08', asked)
# a date typed by hand first, and then the year answered: the other rows follow from both
for by_hand in ([('HILLFOG', '2024-12-28')], [('MAYBANKER', '2025-01-05')], [('HILLFOG', '2024-12-28'), ('MAYBANKER', '2025-01-05')], [('MAYBANKER', '2025-01-05'), ('HILLFOG', '2024-12-28')]):
    n += 1
    pages, r = read(ny('12/28', '01/05'))
    got = play(pages, r, {'HILLFOG': '2024'}, (), typed=by_hand)
    if [t['date'] for t in got['r']['transactions']] != ['2024-12-28', '2025-01-05'] or got['open']:
        fails.append('typed'); print('WRONG: typed, then the year', by_hand, [t['date'] for t in got['r']['transactions']], got['open'], got['log'])
# one point about several rows: saying that one is right says nothing about the others
for name in ('pending-inline', 'doublefees', 'three waiting', 'upcoming', 'CR and DR under Credit / Debit', 'dollars beside euros', 'recap, no totals'):
    if name not in typed.CASES:
        continue
    pages, r, doubts = typed.show(name)
    shared = [d for d in doubts if d['kind'] in ('row', 'way', 'date', 'text', 'twice') and len(d['rows']) > 1]
    for d in shared[:1]:
        n += 1
        got = play(pages, r, {}, (), only=1)
        if len(got['asked']) < 2 or got['asked'][1] != got['asked'][0] - 1:
            fails.append(name); print('WRONG: one answer, several rows', name, got['asked'], d)
# A1. Confirming January cannot move the next two printed months a year back.
months = """Current Account 12345678 (GBP)
Statement date: 31 January 2025
Opening Balance 1000.00
01/2024
Date              Description                      Amount
14 Jan            GAS STATION                      -10.00
2024-12
Date              Description                      Amount
14 Dec            SUGAR PINE                       -20.00
2025-01
Date              Description                      Amount
14 Jan            BAY HOTEL                        -30.00
Closing Balance 940.00"""
n += 1
pages, r = typed.read(months)
got = play(pages, r, {'GAS STATION': '2024'}, ())
days = [t['date'] for t in got['r']['transactions']]
if days != ['2024-01-14', '2024-12-14', '2025-01-14'] or got['open']:
    fails.append('printed months'); print('WRONG: printed months', days, got['open'], got['log'])

# One year choice answers that reason for those rows only. The next look may
# find contrary evidence even for exactly the same rows and account.
n += 1
scope = """
const review = await import(process.argv[1]);
const x = {r: {transactions: [{date:'2026-01-02', description:'SHOP', amount:-3}], summary:{}}};
review.start(x);
const ask = (reason, year) => ({kind:'year', account:1, rows:[0], year, reason, text:reason});
const take = (...doubts) => review.take(x, {doubts, facts:[]});
take(ask('No year', 2026));
const id = review.questions(x, 0).match(/data-rev="0,year,([^"]+)">2024</)[1];
review.act(x, 'year', id);
take(ask('No year', 2024), ask('Period conflict', 2024));
console.log(JSON.stringify(review.open(x).map((d) => d.reason)));
"""
got = subprocess.run(['node', '--input-type=module', '-e', scope, 'file://' + os.path.abspath(os.path.join(HERE, '..', 'review.js'))], capture_output=True, text=True, check=True)
if json.loads(got.stdout) != ['Period conflict']:
    fails.append('year scope'); print('WRONG: another year doubt', got.stdout)

print(f'{n - len(fails)} of {n} answers right')
if __name__ == '__main__':
    sys.exit(bool(fails))
