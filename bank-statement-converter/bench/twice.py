"""The same entry on two statements would be booked twice: the page asks before anything is saved. It runs the page's own review.js in
Node. All rows are invented. Usage: python3 twice.py. Exit code 1 when one fails."""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
NODE = """
import { readFileSync } from 'node:fs';
const { twice, twiceAsk } = await import(process.argv[2]);
const out = JSON.parse(readFileSync(process.argv[3], 'utf8')).map(({ files, say }) => {
  const said = new Map();
  let r = twice(files, said), n = 0, asked = 0;
  while (r.open.length && n < 9) { asked++; const w = say[Math.min(n, say.length - 1)]; if (!w) break; said.set(r.open[0].id, w); r = twice(files, said); n++; }
  return { asked, open: r.open.length, gone: [...r.gone.keys()].sort(), html: r.asks.map((q, i) => twiceAsk(q, i)).join('') };
});
console.log(JSON.stringify(out));
"""
k = 0


def f(name, *rows, accounts=None, out=False, **sm):
    global k
    tx = []
    for d, w, a, *more in rows:
        k += 1
        tx.append({'k': k, 'date': d, 'description': w, 'amount': a, 'balance': None, **(more[0] if more else {})})
    return {'name': name, 'out': out, 'r': {'transactions': tx, 'summary': {**sm, **({'accounts': accounts, 'sectionKind': 'accounts'} if accounts else {})}}}


A, B, C = ('2026-01-15', 'PHONE BILL', -20.0), ('2026-01-20', 'SHOP', -7.0), ('2026-01-03', 'CAFE', -5.0)
E1, E2 = {'accountEnding': '1111'}, {'accountEnding': '2222'}
def ks(x, *at): return [x['r']['transactions'][i]['k'] for i in at]
T = []
def case(name, files, say, asked, gone): T.append((name, files, say, asked, sorted(gone)))
a, b = f('a', C, A), f('b', A, B); case('a shared day at the edge', [a, b], ['once'], 1, ks(b, 0))
a, b = f('a', C, A), f('b', A, B); case('and two different payments', [a, b], ['both'], 1, [])
a, b = f('a', C, A), f('b', A, B); case('no answer: it stays open', [a, b], [None], 1, [])
a, b = f('a', C, A, **E1), f('b', A, B, **E2); case('two account numbers: two accounts', [a, b], ['once'], 0, [])
a, b = f('a', C, A, currency='USD'), f('b', A, B, currency='CAD'); case('two currencies', [a, b], ['once'], 0, [])
a, b = f('a', C, A, B, **E1), f('b', C, A, B, **E2); case('other numbers, but the same list', [a, b], ['once'], 1, ks(b, 0, 1, 2))
a, b = f('a', C, A, B), f('b', C, A, B); case('the same file chosen twice', [a, b], ['once'], 1, ks(b, 0, 1, 2))
a, b = f('a', A, A), f('b', A); case('two of them and one', [a, b], ['once'], 1, ks(b, 0))
a, b = f('a', A), f('b', A, A); case('one of them and two', [a, b], ['once'], 1, ks(b, 0))
a, b, c = f('a', C, A), f('b', A), f('c', A, B); case('three files', [a, b, c], ['once'], 2, [*ks(b, 0), *ks(c, 0)])
a, b = f('a', (*A, {'pending': True}), C), f('b', A, B); case('pending in one, posted in the other', [a, b], ['once'], 1, ks(a, 0))
a, b = f('a', C, A, **E1), f('b', ('2026-01-15', 'BILL PAYMENT PHONE CO', -20.0), B, **E1); case('one account, other words', [a, b], ['once'], 1, ks(b, 0))
a, b = f('a', C, A), f('b', ('2026-01-15', 'GROCER', -20.0), B); case('other words and no number: one amount alike is chance', [a, b], ['once'], 0, [])
a, b = f('a', C, A, B), f('b', *[(d, w + ' LTD', v) for d, w, v in (C, A, B)]); case('three amounts alike, other words', [a, b], ['once'], 1, ks(b, 0, 1, 2))
a, b = f('a', C, A), f('b', ('2026-01-15', 'Phone  bill.', -20.0), B); case('capitals and stops', [a, b], ['once'], 1, ks(b, 0))
a, b = f('a', C, A, out=True), f('b', A, B); case('a file that is left out', [a, b], ['once'], 0, [])
a, b = f('a', C, A), f('b', ('2026-01-15', 'PHONE BILL', 20.0)); case('the other way round', [a, b], ['once'], 0, [])
two = [{'account': 1, 'accountEnding': '1111'}, {'account': 2, 'accountEnding': '2222'}]
a = f('a', (*A, {'account': 1}), (*C, {'account': 1}), (*A, {'account': 2}), (*B, {'account': 2}), accounts=two); case('one fee in two accounts of one file', [a], ['once'], 0, [])
b = f('b', A, B, **E2); case('a file with two accounts and one of them again', [a, b], ['once'], 1, ks(b, 0, 1))
free = [{'account': 1}, {'account': 2}]
a = f('a', (*A, {'account': 1}), (*C, {'account': 1}), (*A, {'account': 2}), (*C, {'account': 2}), accounts=free); case('one list twice in a file', [a], ['once'], 1, ks(a, 2, 3))
DAY = ('2026-03-17', 'TIMBER INN REF 74812', -80.0)
a, b = f('a', ('2026-03-16', 'TIMBER INN', -80.0, {'dateAlso': '2026-03-17'}), **E1), f('b', DAY, **E1); case('the day it was made here, the day it was posted there', [a, b], ['once'], 1, ks(b, 0))
a, b = f('a', ('2026-03-16', 'TIMBER INN', -80.0, {'dateAlso': '2026-03-17'})), f('b', ('2026-03-18', 'TIMBER INN', -80.0)); case('another day', [a, b], ['once'], 0, [])
a, b = f('a', DAY, **E1), f('b', ('2026-03-17', 'TIMBER INN ID 74812', -80.0)); case('REF here, ID there', [a, b], ['once'], 1, ks(b, 0))
a, b = f('a', ('2026-03-17', 'SHOP', -80.0, {'balance': 900.0})), f('b', ('2026-03-17', 'CARD PURCHASE', -80.0, {'balance': 900.0})); case('the same balance beside it', [a, b], ['once'], 1, ks(b, 0))
month = [{'account': 1, 'accountEnding': '3344'}, {'account': 2, 'accountEnding': '3344'}]
a = f('a', (*C, {'account': 1}), (*DAY, {'account': 1}), (*DAY, {'account': 2}), ('2026-03-28', 'OWL INN', -9.0, {'account': 2}), accounts=month); case('two months of one account in a file', [a], ['once'], 1, ks(a, 2))
a, b = f('a', C, A, B), f('b', C, A, B); case('one the same, two not', [a, b], ['each', 'once', 'both', 'both'], 4, ks(b, 0))
for gap, day in ((31, '2026-04-03'), (28, '2026-02-28')):
    a, b = f('a', ('2026-03-03', 'RENT', -500.0), ('2026-03-20', 'PAYROLL', 500.0), openingBalance=900.0, closingBalance=900.0, reconciled=True), f('b', (day if gap == 31 else '2026-02-03', 'RENT', -500.0), ('2026-04-20' if gap == 31 else '2026-02-20', 'PAYROLL', 500.0), openingBalance=900.0, closingBalance=900.0, reconciled=True)
    case(f'rent and pay in two months, {gap} days apart', [a, b], ['once'], 0, [])
bad = 0
with tempfile.TemporaryDirectory() as t:
    js, data = os.path.join(t, 'a.mjs'), os.path.join(t, 'd.json')
    open(js, 'w').write(NODE); json.dump([{'files': x[1], 'say': x[2]} for x in T], open(data, 'w'))
    got = subprocess.run(['node', js, 'file://' + os.path.abspath(os.path.join(HERE, '..', 'review.js')), data], capture_output=True, text=True)
if got.returncode:
    print(got.stderr); sys.exit(1)
for (name, _, say, asked, gone), g in zip(T, json.loads(got.stdout)):
    if g['asked'] != asked or g['gone'] != gone or g['open'] != (asked if say == [None] else 0) or bool(asked) != bool(g['html']):
        bad += 1; print('WRONG', name, g['asked'], g['open'], g['gone'], 'wanted', asked, gone)
print(f"the same entry twice: {len(T) - bad} of {len(T)} right")
sys.exit(bool(bad))
