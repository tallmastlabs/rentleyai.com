"""Multi-account credit union statement (7 Dec), modelled on the layout of a credit union's published
"how to read your statement" guide (fictional names and numbers):
cu_multi - one statement, several accounts: CHECKING, MEMBERSHIP SHARE (savings) and sometimes a loan with no
           transactions. Each account has its own 'Beginning Balance' / 'Ending Balance' printed at the right above
           its table, columns Date | Description | Deposit | Withdrawal | Balance, withdrawals printed '-492.85',
           MM/DD dates, a 'Fees Paid' box (Total Overdraft Fees $0.00 $20.00) and loan lines
           (Credit Limit $5,800.00  Credit Available $5,577.45, 'A payment of $20.00 is due on ...').
"""
import json, os, random, datetime as dt
from reportlab.lib.pagesizes import letter
from gen import make_txns, make_scan, OUT
from gen2 import Pager


def us(v):
    return f'{abs(v):,.2f}'


def build(sid, seed, n=None, scanned=False):
    rng = random.Random(seed)
    mo = rng.randint(1, 11); start = dt.date(2026, mo, 1); end = start + dt.timedelta(days=29)
    accts = [('0075 - CHECKING', round(rng.uniform(200, 4000), 2), n or rng.randint(12, 40)),
             ('0001 - MEMBERSHIP SHARE', round(rng.uniform(20, 3000), 2), rng.randint(3, 10))]
    path = os.path.join(OUT, sid + '.pdf')
    W = letter; R = W[0] - 40
    xs = (40, 80, 400, 470, R)

    def hdr(p):
        for i, s in enumerate(('Date', 'Description', 'Deposit', 'Withdrawal', 'Balance')):
            p.text(xs[i], s, right=i >= 2, bold=True)
        p.y -= 13
    p = Pager(path, W, hdr)
    p.text(40, 'Example Community Credit Union', bold=True, size=14); p.text(R, 'Account Statement', right=True, bold=True); p.y -= 14
    p.text(R, f'Statement For: {start.month:02d}/{start.day:02d}/{start.year} - {end.month:02d}/{end.day:02d}/{end.year}', right=True); p.y -= 22
    truth = []
    for k, (name, opening, cnt) in enumerate(accts):
        txs = make_txns(rng, start, end, cnt, opening)
        closing = txs[-1]['balance'] if txs else opening
        p.need(60)
        p.text(40, f'ID {name}', bold=True); p.text(R - 70, 'Beginning Balance', right=True); p.text(R, f'${us(opening)}', right=True); p.y -= 12
        if k == 1:
            p.text(40, f'Dividends Year-To-Date ${us(rng.uniform(0.1, 30))}    Dividend Rate is 0.150%')
        p.text(R - 70, 'Ending Balance', right=True); p.text(R, ('-$' if closing < 0 else '$') + us(closing), right=True); p.y -= 16
        hdr(p)
        for t in txs:
            p.need(13)
            p.text(xs[0], f"{t['date'].month:02d}/{t['date'].day:02d}"); p.text(xs[1], ('Deposit ' if t['amount'] > 0 else 'Withdrawal ') + t['description'])
            p.text(xs[2] if t['amount'] > 0 else xs[3], us(t['amount']) if t['amount'] > 0 else '-' + us(t['amount']), right=True)
            p.text(xs[4], ('-' if t['balance'] < 0 else '') + us(t['balance']), right=True); p.y -= 12
            truth.append({'date': t['date'].isoformat(), 'description': ('Deposit ' if t['amount'] > 0 else 'Withdrawal ') + t['description'],
                          'amount': t['amount'], 'balance': t['balance']})
        p.y -= 8
        if k == 0:
            p.need(40)
            p.text(xs[1], 'Fees Paid', bold=True); p.text(400, 'Current', right=True, bold=True); p.text(R, 'YTD', right=True, bold=True); p.y -= 12
            p.text(xs[1], 'Acct-0075 Total Return Item Fees'); p.text(400, '$0.00', right=True); p.text(R, '$0.00', right=True); p.y -= 12
            p.text(xs[1], 'Acct-0075 Total Overdraft Fees'); p.text(400, '$0.00', right=True); p.text(R, '$20.00', right=True); p.y -= 16
    if rng.random() < 0.7:
        p.need(50)
        p.text(40, 'ID 0075 - INSTANT CREDIT', bold=True); p.y -= 12
        p.text(40, 'Credit Limit $5,800.00'); p.text(300, 'Credit Available $5,577.45'); p.y -= 12
        p.text(40, f'A payment of $20.00 is due on {(end + dt.timedelta(days=30)).month:02d}/{(end + dt.timedelta(days=30)).day:02d}/{end.year}.'); p.y -= 12
    p.finish()
    T = {'id': sid, 'layout': 'cu_multi', 'scanned': False, 'opening': None, 'closing': None,
         'hasBalance': True, 'creditCard': False, 'transactions': truth}
    json.dump(T, open(os.path.join(OUT, sid + '.json'), 'w'), indent=1)
    if scanned:
        make_scan(path, os.path.join(OUT, sid + '-scan.pdf'), rng)
        T['id'] = sid + '-scan'; T['scanned'] = True
        json.dump(T, open(os.path.join(OUT, sid + '-scan.json'), 'w'), indent=1)


if __name__ == '__main__':
    for rep in range(3):
        build(f'cu_multi-{rep}', seed=131000 + rep, n=(100 if rep == 2 else None), scanned=(rep == 0))
    print('ok')
