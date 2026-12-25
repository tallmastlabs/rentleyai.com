"""What the fourth buyer's test found, and its relatives: a row gone while its neighbour is printed the other way round, words behind the last column, a balance carried forward as a table row, sums in a row.
Usage: python3 twentysecond.py [how many of each] [first seed]. Exit code 1 when a row or a description is wrong without a question, or more than 5 in 100 whole ones stop."""
import datetime as dt, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'py'))
import bankparse as m, proof, layouts20 as g
from eighteenth import page, judge
us = g.us
KINDS = ['signed', 'minus behind', 'two columns', 'dr cr', 'words last', 'words last, two columns', 'forward', 'card box', 'card box dr']


def make(seed, kind, pair=False):
    """The balances stay as they were. pair: the row before one other is gone, and that one is printed so that the balances still fit."""
    R = random.Random(seed); gaps = seed % 2; card = kind.startswith('card')
    st = g.make(seed, 'card_words' if card else 'bank_daily')
    rows = sorted(((dt.date.fromisoformat(d), round(v * 100), w + R.choice(['', '', ' %d' % R.randint(1000, 999999), ' # %d' % R.randint(100000, 999999), ' ID %d' % R.randint(1000, 99999)])) for d, v, w in st['rows']), key=lambda r: r[0])
    op = R.randint(300000, 700000) + max(0, -sum(v for _, v, _ in rows if v < 0)) * (not card); bal, out, show = op, [], []
    for d, v, w in rows:
        bal += -v if card else v; show.append((d, v, w, bal))
    if pair:
        k = R.randrange(1, len(show) - 1); d, v, w, b = show[k + 1]
        show[k:k + 2] = [(d, -v, w, b)]; before = show[k - 1][3]; two = b - before
        if not two: return None
        # the page's own figure goes the other way by exactly what the balances moved
        show[k] = (d, -two, w, b); truth = [(x[0].isoformat(), x[1] / 100, x[2]) for x in show]
    else: truth = [(d.isoformat(), v / 100, w + (' CARD %d' % (b % 9000 + 1000) if gaps and b % 3 == 0 and kind.startswith('words last') else '')) for d, v, w, b in show]
    f = R.choice(['%m/%d/%Y', '%d %b %Y', '%Y-%m-%d', '%b %d, %Y'])
    a = rows[0][0].replace(day=1); z = (a + dt.timedelta(40)).replace(day=1) - dt.timedelta(1)
    head = [[(40, 'Juniper Bank' if not card else 'Juniper Platinum Credit Card')], [(40, 'Account ending in %d' % (seed % 9000 + 1000))], [(40, 'Statement period %s to %s' % (a.strftime(f), z.strftime(f)))]]
    gap = lambda b: [(500, 'CARD %d' % (b % 9000 + 1000))] if gaps and b % 3 == 0 else []        # more words behind a wide gap
    A = lambda v: {'signed': ('-' if v < 0 else '') + us(v), 'minus behind': us(v) + ('-' if v < 0 else ''), 'dr cr': us(v) + (' DR' if v < 0 else ' CR'), 'card box dr': us(v) + (' Dr' if v < 0 else ' Cr')}.get(kind) or ('-' if v < 0 else '') + us(v)
    if card:
        dr = ' Dr' if kind == 'card box dr' else ''; ins = sum(v for _, v, *_ in show if v > 0); outs = -sum(v for _, v, *_ in show if v < 0)
        lab = R.choice([('Balance at last billing', 'Payments and credits', 'Purchases', 'Balance now due'), ('Previous Balance', '- Payments and credits', '+ Purchases', '= Total Payment Due'), ('Last balance', '- Credits', '+ Charges', '= New amount due')])
        xs = [-150, -285, -420, -560]
        head += [[(x, t) for x, t in zip(xs, lab)], [(x, t) for x, t in zip(xs, (us(op) + dr, us(ins), us(outs), us(bal) + dr))]]
        if kind == 'card box dr': cols = [(40, 'Date'), (130, 'Transaction details'), (-560, R.choice(['Amount', 'Amount (Rs.)']))]; line = lambda d, v, w, b: [(40, d), (130, w), (-560, A(v))]
        else: cols = [(40, 'Tran Date'), (130, 'Description'), (-480, 'Charges'), (-560, 'Credits')]; line = lambda d, v, w, b: [(40, d), (130, w), (-480 if v < 0 else -560, us(v))]
        body = [line(d.strftime(f), v, w, b) for d, v, w, b in show]
    else:
        if kind != 'forward': head += [[(40, 'Starting balance %s' % us(op))], [(40, 'Ending balance %s' % us(bal))]]
        out_, in_ = R.choice([('Payments - out', 'Payments - in'), ('Money out', 'Money in'), ('Withdrawals', 'Deposits')])
        if kind == 'words last': cols = [(40, 'Date'), (-215, 'Amount'), (-300, 'Balance'), (310, R.choice(['Description', 'Details', 'Memo']))]; line = lambda d, v, w, b: [(40, d), (-215, A(v)), (-300, us(b)), (310, w)] + gap(b)
        elif kind == 'words last, two columns': cols = [(40, 'Date'), (-190, 'Debit'), (-260, 'Credit'), (-340, 'Balance'), (350, 'Description')]; line = lambda d, v, w, b: [(40, d), (-190 if v < 0 else -260, us(v)), (-340, us(b)), (350, w)] + gap(b)
        elif kind in ('two columns', 'forward'): cols = [(40, 'Date'), (125, 'Transaction details'), (-420, out_), (-500, in_), (-570, 'Balance')]; line = lambda d, v, w, b: ([(40, d)] if d else []) + [(125, w), (-420 if v < 0 else -500, us(v))] + ([(-570, us(b))] if b is not None else [])
        else: cols = [(40, 'Date'), (125, 'Description'), (-470, 'Amount'), (-560, 'Balance')]; line = lambda d, v, w, b: [(40, d), (125, w), (-470, A(v)), (-560, us(b))]
        body = [line(d.strftime(f), v, w, b) for d, v, w, b in show]
        if kind == 'forward':       # a day and its balance are printed once
            last = a; body = [[(40, a.strftime(f)), (125, R.choice(['BALANCE FORWARD', 'Balance forward', 'BALANCE BROUGHT FORWARD'])), (-570, us(op))]]
            for k, (d, v, w, b) in enumerate(show):
                body.append(line(d.strftime(f) if d != last else '', v, w, b if k + 1 == len(show) or show[k + 1][0] != d else None)); last = d
            body.append([(40, z.strftime(f)), (125, 'CLOSING BALANCE'), (-570, us(bal))])
    pages = [(head if not i else head[:1]) + [cols] + body[i:i + 28] for i in range(0, len(body), 28)]
    return dict(pages=pages, rows=truth)


def words_lost(st):
    P = [page(p) for p in st['pages']]; read = lambda k, way=None: m.parse_pages(P, 612, (), k, way)
    got = sorted((t['date'], round((t['amount'] or 0) * 100), ' '.join(t['description'].lower().split())) for t in m.other_dates(m.with_readings(read), read)['transactions'])
    want = sorted((d, round(v * 100), ' '.join(w.lower().split())) for d, v, w in st['rows'])
    return [(a, b) for a, b in zip(got, want) if b[2] not in a[2] and not all(x in a[2].split() for x in b[2].split())]


def main(n=40, first=0):
    bad = 0
    for kind in KINDS:
        stops = 0
        for s in range(first, first + n):
            st = make(s, kind); v, asked = judge(st['pages'], st['rows'])
            apart = [len(l[-2][1]) < 18 for p in st['pages'] for l in p if kind.startswith('words last') and l[-1][0] == 500]
            if apart:       # a note, or more of the description? Only the page's reader can say
                if any(apart) and not asked: bad += 1; print('WORDS APART AND SILENT', kind, s)
                asked = False
            if v == 'wrong' or asked:
                stops += 1
                P = [page(p) for p in st['pages']]
                if stops < 4: print(kind, s, v, [d['text'][:120] for d in proof.check(P, m.parse_pages(P, 612, ()))['doubts']][:2])
            if v == 'wrong' and not asked: bad += 1; print('WRONG AND SILENT', kind, s)
            if v == 'right' and (lost := words_lost(st)): bad += 1; print('WORDS LOST', kind, s, lost[:1])
            if not kind.startswith('card') and kind != 'forward' and (st := make(s, kind, True)):
                v, asked = judge(st['pages'], st['rows'])
                if not asked: bad += 1; print('TURNED ROUND AND SILENT', kind, s, v)
        print(kind, 'stops', stops, 'of', n)
        bad += stops > max(1, n * .05)
    return bad


if __name__ == '__main__':
    bad = main(*map(int, sys.argv[1:]))
    print('twentysecond: the fourth buyer\'s test:', 'all right' if not bad else f'{bad} WRONG')
    raise SystemExit(bool(bad))
