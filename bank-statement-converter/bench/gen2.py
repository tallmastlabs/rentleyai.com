"""More fictional layouts copying common real-world patterns:
wf_daily   - Date | Check Number | Description | Deposits/Additions | Withdrawals/Subtractions | Ending daily balance
             (two-line header, balance only on the last row of each day)
india      - Date | Narration | Chq./Ref.No. | Value Dt | Withdrawal Amt. | Deposit Amt. | Closing Balance (1,23,456.78)
checks2up  - sections; the Checks section prints two checks per line (Date Check# Amount  Date Check# Amount)
card_neg   - card: Payments and Credits section with -$ amounts, then Purchases section
cad        - Date | Description | Withdrawals ($) | Deposits ($) | Balance ($)
au_crdr    - Date | Transaction | Debit | Credit | Balance, balance printed '1,234.56 CR' (separate word)
"""
import json, os, random, datetime as dt
from reportlab.lib.pagesizes import letter, A4
from reportlab.pdfgen import canvas
from gen import make_txns, money, fdate, make_scan, OUT, MON


def inr(v):
    s = f'{abs(v):.2f}'; i, d = s.split('.')
    if len(i) > 3:
        head, tail = i[:-3], i[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head:
            parts.insert(0, head)
        i = ','.join(parts + [tail])
    return ('-' if v < 0 else '') + i + '.' + d


class Pager:
    def __init__(self, path, size, header_fn):
        self.c = canvas.Canvas(path, pagesize=size); self.w, self.h = size; self.y = self.h - 50
        self.header_fn = header_fn; self.page = 1
        self.c.setTitle('Example statement')

    def need(self, dy, on_break=None):
        if self.y - dy < 60:
            if on_break:
                on_break(self, 'carried')
            self.c.setFont('Helvetica', 8); self.c.drawCentredString(self.w / 2, 25, f'Page {self.page}'); self.page += 1
            self.c.showPage(); self.y = self.h - 50; self.header_fn(self)
            if on_break:
                on_break(self, 'brought')

    def text(self, x, s, right=False, bold=False, size=9):
        self.c.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
        (self.c.drawRightString if right else self.c.drawString)(x, self.y, s)

    def finish(self):
        self.c.setFont('Helvetica', 8); self.c.drawCentredString(self.w / 2, 25, f'Page {self.page}'); self.c.save()


def period_lines(p, start, end, opening, closing, fmt='MM/DD/YYYY', m=lambda v: money(v, 'us')):
    p.text(40, 'Example Regional Bank', bold=True, size=14); p.y -= 18
    p.text(40, f'Statement period {fdate(start, fmt)} - {fdate(end, fmt)}'); p.text(p.w - 40, 'Account XXXXXX0000', right=True); p.y -= 14
    p.text(40, 'Opening balance'); p.text(330, m(opening), right=True); p.y -= 12
    p.text(40, 'Closing balance'); p.text(330, m(closing), right=True); p.y -= 22


def build(sid, layout, seed, n=None, year_cross=False, scanned=False):
    rng = random.Random(seed)
    if year_cross:
        start = dt.date(2025, 12, rng.randint(10, 20)); end = start + dt.timedelta(days=30)
    else:
        mo = rng.randint(1, 11); start = dt.date(2026, mo, rng.randint(1, 5)); end = start + dt.timedelta(days=29)
    opening = round(rng.uniform(300, 9000), 2)
    if layout == 'india':
        opening = round(rng.uniform(50000, 900000), 2)
    txs = make_txns(rng, start, end, n or rng.randint(15, 60), opening)
    if layout == 'india':
        for t in txs:
            t['amount'] = round(t['amount'] * 83, 2)
        b = opening
        for t in txs:
            b = round(b + t['amount'], 2); t['balance'] = b
    closing = txs[-1]['balance']
    path = os.path.join(OUT, sid + '.pdf')
    truth_bal = True
    card = False
    W = letter[0]
    R = W - 40

    if layout == 'wf_daily':
        def hdr(p):
            p.text(40, 'Transaction history', bold=True, size=11); p.y -= 16
            for x, a, b_, r in ((40, '', 'Date', 0), (78, 'Check', 'Number', 0), (130, '', 'Description', 0),
                                (420, 'Deposits/', 'Additions', 1), (495, 'Withdrawals/', 'Subtractions', 1), (R, 'Ending daily', 'balance', 1)):
                if a:
                    p.text(x, a, right=r, bold=True)
            p.y -= 10
            for x, a, b_, r in ((40, '', 'Date', 0), (78, 'Check', 'Number', 0), (130, '', 'Description', 0),
                                (420, 'Deposits/', 'Additions', 1), (495, 'Withdrawals/', 'Subtractions', 1), (R, 'Ending daily', 'balance', 1)):
                p.text(x, b_, right=r, bold=True)
            p.y -= 14
        p = Pager(path, letter, hdr)
        period_lines(p, start, end, opening, closing)
        hdr(p)
        for i, t in enumerate(txs):
            p.need(14)
            last_of_day = i == len(txs) - 1 or txs[i + 1]['date'] != t['date']
            p.text(40, fdate(t['date'], 'MM/DD').lstrip('0'))
            d = t['description']
            if d.startswith('CHECK '):
                p.text(78, d.split()[1]); d = 'Check'
            p.text(130, d)
            p.text(420 if t['amount'] > 0 else 495, money(abs(t['amount']), 'us'), right=True)
            if last_of_day:
                p.text(R, money(t['balance'], 'us'), right=True)
            p.y -= 13
        p.y -= 6; p.text(130, 'Ending balance on ' + fdate(end, 'MM/DD').lstrip('0')); p.text(R, money(closing, 'us'), right=True)
        p.finish()
        truth = [{'date': t['date'].isoformat(), 'description': 'Check' if t['description'].startswith('CHECK ') else t['description'],
                  'amount': t['amount'], 'balance': t['balance'] if (i == len(txs) - 1 or txs[i + 1]['date'] != t['date']) else None}
                 for i, t in enumerate(txs)]

    elif layout == 'india':
        A4W = A4[0]; R = A4W - 30
        X = dict(date=30, narr=82, ref=250, vdt=330, wd=440, dep=500, bal=R)

        def hdr(p):
            for k, s, r in (('date', 'Date', 0), ('narr', 'Narration', 0), ('ref', 'Chq./Ref.No.', 0), ('vdt', 'Value Dt', 0),
                            ('wd', 'Withdrawal Amt.', 1), ('dep', 'Deposit Amt.', 1), ('bal', 'Closing Balance', 1)):
                p.text(X[k], s, right=r, bold=True, size=8)
            p.y -= 14
        p = Pager(path, A4, hdr)
        p.text(30, 'Example Bank Ltd', bold=True, size=14); p.y -= 18
        p.text(30, f'Statement From : {fdate(start, "DD/MM/YYYY")} To : {fdate(end, "DD/MM/YYYY")}'); p.y -= 22
        hdr(p)
        for t in txs:
            p.need(13)
            d = fdate(t['date'], 'DD/MM/YYYY'); d = d[:6] + d[8:]
            p.text(X['date'], d, size=8); p.text(X['narr'], t['description'][:30], size=8)
            p.text(X['ref'], f'{rng.randint(10**11, 10**12 - 1)}', size=8); p.text(X['vdt'], d, size=8)
            p.text(X['wd'] if t['amount'] < 0 else X['dep'], inr(abs(t['amount'])), right=True, size=8)
            p.text(X['bal'], inr(t['balance']), right=True, size=8)
            p.y -= 12
        p.y -= 10
        p.text(30, 'STATEMENT SUMMARY :-', bold=True, size=8); p.y -= 12
        p.text(30, 'Opening Balance', size=8); p.text(150, inr(opening), right=True, size=8)
        p.text(170, 'Closing Bal', size=8); p.text(300, inr(closing), right=True, size=8)
        p.finish()
        truth = [{'date': t['date'].isoformat(), 'description': t['description'][:30], 'amount': t['amount'], 'balance': t['balance']} for t in txs]

    elif layout == 'checks2up':
        for t in txs:   # make ~30% of debits checks
            if t['amount'] < 0 and rng.random() < 0.35:
                t['description'] = 'CHECK'; t['check'] = str(rng.randint(1001, 1999))
        def hdr(p):
            pass
        p = Pager(path, letter, hdr)
        period_lines(p, start, end, opening, closing)
        groups = [('Deposits and other additions', [t for t in txs if t['amount'] > 0]),
                  ('Withdrawals and other subtractions', [t for t in txs if t['amount'] < 0 and 'check' not in t])]
        for title, g in groups:
            p.need(40); p.text(40, title, bold=True, size=10); p.y -= 14
            p.text(40, 'Date', bold=True); p.text(100, 'Description', bold=True); p.text(R, 'Amount', right=True, bold=True); p.y -= 13
            for t in g:
                p.need(13)
                p.text(40, fdate(t['date'], 'MM/DD/YY')); p.text(100, t['description']); p.text(R, money(t['amount'], 'us'), right=True); p.y -= 12
            p.text(40, f'Total {title.split()[0].lower()} and other {title.split()[-1]}', bold=True); p.text(R, money(sum(t['amount'] for t in g), 'us'), right=True, bold=True); p.y -= 20
        chk = [t for t in txs if 'check' in t]
        p.need(40); p.text(40, 'Checks', bold=True, size=10); p.y -= 14
        for x in (40, 320):
            p.text(x, 'Date', bold=True); p.text(x + 60, 'Check #', bold=True); p.text(x + 230, 'Amount', right=True, bold=True)
        p.y -= 13
        for i in range(0, len(chk), 2):
            p.need(13)
            for x, t in zip((40, 320), chk[i:i + 2]):
                p.text(x, fdate(t['date'], 'MM/DD/YY')); p.text(x + 60, t['check']); p.text(x + 230, money(t['amount'], 'us'), right=True)
            p.y -= 12
        p.text(40, 'Total checks', bold=True); p.text(R, money(sum(t['amount'] for t in chk), 'us'), right=True, bold=True)
        p.finish()
        order = groups[0][1] + groups[1][1] + chk
        truth = [{'date': t['date'].isoformat(), 'description': ('CHECK ' + t['check']) if 'check' in t else t['description'],
                  'amount': t['amount'], 'balance': None} for t in order]
        truth_bal = False

    elif layout == 'card_neg':
        card = True

        def hdr(p):
            p.text(40, 'Trans Date', bold=True); p.text(100, 'Post Date', bold=True); p.text(160, 'Description', bold=True); p.text(R, 'Amount', right=True, bold=True); p.y -= 14
        p = Pager(path, letter, hdr)
        p.text(40, 'Example Rewards Card', bold=True, size=14); p.y -= 18
        p.text(40, f'Billing period: {fdate(start, "MM/DD/YYYY")} - {fdate(end, "MM/DD/YYYY")}'); p.y -= 12
        p.text(40, 'Payment Due Date: ' + fdate(end + dt.timedelta(days=25), 'MM/DD/YYYY') + '   Minimum Payment Due: $40.00'); p.y -= 22
        pays = [t for t in txs if t['amount'] > 0]; buys = [t for t in txs if t['amount'] < 0]
        prevb = round(rng.uniform(100, 3000), 2); newb = round(prevb - sum(t['amount'] for t in txs), 2)
        p.text(40, 'Previous Balance'); p.text(300, f'${prevb:,.2f}', right=True); p.y -= 12
        p.text(40, 'New Balance'); p.text(300, ('-' if newb < 0 else '') + f'${abs(newb):,.2f}', right=True); p.y -= 20
        for title, g in (('Payments, Credits and Adjustments', pays), ('Transactions', buys)):
            p.need(40); p.text(40, title, bold=True, size=10); p.y -= 14; hdr(p)
            for t in g:
                p.need(13)
                p.text(40, fdate(t['date'], 'MM/DD')); p.text(100, fdate(t['date'] + dt.timedelta(days=1), 'MM/DD')); p.text(160, t['description'])
                p.text(R, ('-$' if t['amount'] > 0 else '$') + f'{abs(t["amount"]):,.2f}', right=True); p.y -= 12
            p.text(160, f'Total {title.split(",")[0].lower()} for this period', bold=True); p.text(R, ('-$' if title.startswith('Pay') else '$') + f'{abs(sum(t["amount"] for t in g)):,.2f}', right=True, bold=True); p.y -= 20
        p.finish()
        truth = [{'date': t['date'].isoformat(), 'description': t['description'], 'amount': t['amount'], 'balance': None} for t in pays + buys]
        truth_bal = False

    elif layout in ('cad', 'au_crdr'):
        hd = ('Date', 'Description', 'Withdrawals ($)', 'Deposits ($)', 'Balance ($)') if layout == 'cad' else ('Date', 'Transaction', 'Debit', 'Credit', 'Balance')
        xs = (40, 100, 400, 480, R)
        bal_s = (lambda v: money(v, 'us')) if layout == 'cad' else (lambda v: f'{abs(v):,.2f} ' + ('CR' if v >= 0 else 'DR'))

        def hdr(p):
            for i, s in enumerate(hd):
                p.text(xs[i], s, right=i >= 2, bold=True)
            p.y -= 14
        p = Pager(path, letter, hdr)
        period_lines(p, start, end, opening, closing, fmt='DD Mon YYYY' if layout == 'au_crdr' else 'MM/DD/YYYY',
                     m=bal_s)
        hdr(p)
        p.text(100, 'Opening Balance'); p.text(R, bal_s(opening), right=True); p.y -= 13
        for t in txs:
            p.need(13)
            p.text(40, fdate(t['date'], 'Mon DD' if layout == 'cad' else 'DD Mon')); p.text(100, t['description'])
            p.text(xs[2] if t['amount'] < 0 else xs[3], f'{abs(t["amount"]):,.2f}', right=True); p.text(R, bal_s(t['balance']), right=True); p.y -= 12
        p.text(100, 'Closing Balance'); p.text(R, bal_s(closing), right=True)
        p.finish()
        truth = [{'date': t['date'].isoformat(), 'description': t['description'], 'amount': t['amount'], 'balance': t['balance']} for t in txs]

    if card:
        opening, closing = prevb, newb
    T = {'id': sid, 'layout': layout, 'scanned': False, 'opening': opening, 'closing': closing,
         'hasBalance': truth_bal, 'creditCard': card, 'transactions': truth}
    if layout == 'checks2up':
        T['unordered'] = True
    json.dump(T, open(os.path.join(OUT, sid + '.json'), 'w'), indent=1)
    if scanned:
        make_scan(path, os.path.join(OUT, sid + '-scan.pdf'), rng)
        T['id'] = sid + '-scan'; T['scanned'] = True
        json.dump(T, open(os.path.join(OUT, sid + '-scan.json'), 'w'), indent=1)


if __name__ == '__main__':
    k = 0
    for layout in ('wf_daily', 'india', 'checks2up', 'card_neg', 'cad', 'au_crdr'):
        for rep in range(3):
            k += 1
            build(f'{layout}-{rep}', layout, seed=77000 + 100 * k + rep, year_cross=(rep == 1), n=(110 if rep == 2 else None), scanned=(rep == 0))
    print('ok')
