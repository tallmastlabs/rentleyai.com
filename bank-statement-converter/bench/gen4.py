"""More fictional layouts (7 Dec, evening):
card_box     - Credit card with an account summary box (Previous Balance, Payment/Credits, Purchases, Fees Charged,
               Interest Charged, New Balance), sections PAYMENTS AND OTHER CREDITS / PURCHASE / INTEREST CHARGED,
               MM/DD dates, payments printed '-500.00'. No running balance; checked against the summary box.
totals_only  - Transaction history: Date | Description | Withdrawals | Deposits, no balances anywhere, but printed
               'Total withdrawals' and 'Total deposits' lines at the end.
"""
import json, os, random, datetime as dt
from reportlab.lib.pagesizes import letter
from gen import make_txns, make_scan, OUT, MON
from gen2 import Pager

MERCH = ['GROCERY MART #{n}', 'FUEL STOP {n}', 'ONLINE BOOKSTORE', 'COFFEE HOUSE {n}', 'HARDWARE DEPOT', 'STREAMING SVC',
         'AIRLINE TICKET {n}', 'HOTEL STAY {n}', 'PHARMACY {n}', 'RESTAURANT {n}', 'SOFTWARE SUBSCRIPTION', 'RIDE SHARE {n}']


def us(v):
    return f'{abs(v):,.2f}'


def card_txns(rng, start, end, n):
    days = (end - start).days
    txs = []
    for _ in range(n):
        d = start + dt.timedelta(days=rng.randint(0, days - 2))
        if rng.random() < 0.06:
            txs.append({'date': d, 'description': 'REFUND ' + rng.choice(MERCH).format(n=rng.randint(10, 999)), 'amount': round(rng.uniform(5, 150), 2), 'kind': 'credit'})
        else:
            txs.append({'date': d, 'description': rng.choice(MERCH).format(n=rng.randint(10, 999)), 'amount': -round(rng.choice([rng.uniform(2, 60), rng.uniform(20, 400)]), 2), 'kind': 'purchase'})
    for _ in range(rng.randint(1, 2)):
        txs.append({'date': start + dt.timedelta(days=rng.randint(2, days - 2)), 'description': 'PAYMENT THANK YOU', 'amount': round(rng.uniform(200, 2500), 2), 'kind': 'credit'})
    txs.sort(key=lambda t: t['date'])
    return txs


def build(sid, layout, seed, n=None, scanned=False):
    rng = random.Random(seed)
    mo = rng.randint(1, 11); start = dt.date(2026, mo, rng.randint(1, 5)); end = start + dt.timedelta(days=29)
    path = os.path.join(OUT, sid + '.pdf')
    W = letter; R = W[0] - 40
    md = lambda d: f'{d.month:02d}/{d.day:02d}'

    if layout == 'card_box':
        txs = card_txns(rng, start, end, n or rng.randint(15, 60))
        prev = round(rng.uniform(100, 4000), 2)
        rate = rng.choice([0, 0, 1])
        if rate:
            txs.append({'date': end, 'description': 'PURCHASE INTEREST CHARGE', 'amount': -round(prev * 0.021, 2), 'kind': 'interest'})
        pay = round(sum(t['amount'] for t in txs if t['kind'] == 'credit'), 2)
        pur = round(-sum(t['amount'] for t in txs if t['kind'] == 'purchase'), 2)
        intr = round(-sum(t['amount'] for t in txs if t['kind'] == 'interest'), 2)
        new = round(prev - pay + pur + intr, 2)

        def hdr(p):
            for x, s, r in ((40, 'Date of Transaction', 0), (150, 'Merchant Name or Transaction Description', 0), (R, '$ Amount', 1)):
                p.text(x, s, right=r, bold=True)
            p.y -= 14
        p = Pager(path, W, hdr)
        p.text(40, 'Example Card Services', bold=True, size=14); p.y -= 18
        p.text(40, f'Opening/Closing Date {start.month:02d}/{start.day:02d}/{start.year % 100:02d} - {end.month:02d}/{end.day:02d}/{end.year % 100:02d}'); p.y -= 14
        p.text(40, 'Credit card account ending in 0000. Payment due date: ' + (end + dt.timedelta(days=25)).strftime('%m/%d/%y')); p.y -= 20
        p.text(40, 'ACCOUNT SUMMARY', bold=True); p.y -= 14
        for lab, v in (('Previous Balance', f'${us(prev)}'), ('Payment, Credits', f'-${us(pay)}'), ('Purchases', f'+${us(pur)}'),
                       ('Cash Advances', '$0.00'), ('Fees Charged', '$0.00'), ('Interest Charged', f'+${us(intr)}'), ('New Balance', f'${us(new)}')):
            p.text(40, lab); p.text(300, v, right=True); p.y -= 12
        p.y -= 10
        p.text(40, 'ACCOUNT ACTIVITY', bold=True); p.y -= 16
        hdr(p)
        for title, kind in (('PAYMENTS AND OTHER CREDITS', 'credit'), ('PURCHASE', 'purchase'), ('INTEREST CHARGED', 'interest')):
            rows = [t for t in txs if t['kind'] == kind]
            if not rows:
                continue
            p.need(26); p.text(40, title, bold=True); p.y -= 13
            for t in rows:
                p.need(13)
                p.text(40, md(t['date'])); p.text(150, t['description'])
                p.text(R, ('-' if t['amount'] > 0 else '') + us(t['amount']), right=True); p.y -= 12
            p.y -= 4
        p.finish()
        opening, closing, card = prev, new, True
        truth = [{'date': t['date'].isoformat(), 'description': t['description'], 'amount': t['amount'], 'balance': None}
                 for t in sorted(txs, key=lambda t: ({'credit': 0, 'purchase': 1, 'interest': 2}[t['kind']], t['date']))]

    elif layout == 'totals_only':
        txs = make_txns(rng, start, end, n or rng.randint(15, 60), 0)
        xs = (40, 110, 460, R)

        def hdr(p):
            for i, s in enumerate(('Date', 'Description', 'Withdrawals', 'Deposits')):
                p.text(xs[i], s, right=i >= 2, bold=True)
            p.y -= 14
        p = Pager(path, W, hdr)
        p.text(40, 'Example Savings Bank', bold=True, size=14); p.y -= 18
        p.text(40, f'Transaction history {start.month:02d}/{start.day:02d}/{start.year} - {end.month:02d}/{end.day:02d}/{end.year}'); p.y -= 20
        hdr(p)
        for t in txs:
            p.need(13)
            p.text(xs[0], f"{t['date'].month:02d}/{t['date'].day:02d}/{t['date'].year}"); p.text(xs[1], t['description'])
            p.text(xs[2] if t['amount'] < 0 else xs[3], us(t['amount']), right=True); p.y -= 12
        p.need(30); p.y -= 6
        wd = -sum(t['amount'] for t in txs if t['amount'] < 0); dep = sum(t['amount'] for t in txs if t['amount'] > 0)
        p.text(xs[1], 'Total withdrawals', bold=True); p.text(xs[2], us(wd), right=True, bold=True); p.y -= 12
        p.text(xs[1], 'Total deposits', bold=True); p.text(xs[3], us(dep), right=True, bold=True)
        p.finish()
        opening = closing = None; card = False
        truth = [{'date': t['date'].isoformat(), 'description': t['description'], 'amount': t['amount'], 'balance': None} for t in txs]

    T = {'id': sid, 'layout': layout, 'scanned': False, 'opening': opening, 'closing': closing,
         'hasBalance': False, 'creditCard': card, 'transactions': truth}
    json.dump(T, open(os.path.join(OUT, sid + '.json'), 'w'), indent=1)
    if scanned:
        make_scan(path, os.path.join(OUT, sid + '-scan.pdf'), rng)
        T['id'] = sid + '-scan'; T['scanned'] = True
        json.dump(T, open(os.path.join(OUT, sid + '-scan.json'), 'w'), indent=1)


if __name__ == '__main__':
    k = 0
    for layout in ('card_box', 'totals_only'):
        for rep in range(3):
            k += 1
            build(f'{layout}-{rep}', layout, seed=123000 + 100 * k + rep, n=(110 if rep == 2 else None), scanned=(rep == 0))
    print('ok')
