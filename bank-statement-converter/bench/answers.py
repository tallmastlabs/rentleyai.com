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
print(f'{n - len(fails)} of {n} answers right')
if __name__ == '__main__':
    sys.exit(bool(fails))
