"""More fictional layouts (7 Dec):
de_sh      - German: Buchungstag | Valuta | Verwendungszweck | Betrag, with S/H (Soll/Haben) after each amount,
             DD.MM.YYYY dates, 1.234,56 numbers, Alter/Neuer Kontostand. No running balance.
uk_od      - UK: Date | Payment type and details | Paid out | Paid in | Balance, '03 Jan 26' dates,
             overdrawn balances printed with a separate 'OD'.
umin       - Date | Description | Amount (USD) | Balance (USD), negatives with the Unicode minus sign (U+2212).
fr_space   - French: Date | Libellé | Débit | Crédit, DD/MM dates, '1 234,56' numbers (space thousands),
             Ancien solde / Nouveau solde. No running balance.
monthname  - Posting Date | Description | Amount | Balance, 'Dec 16' dates over a Dec-Jan period,
             '-$12.34' amounts, period line 'December 15, 2025 to January 14, 2026'.
"""
import json, os, random, datetime as dt
from reportlab.lib.pagesizes import letter, A4
from gen import make_txns, make_scan, OUT, MON
from gen2 import Pager

FULL = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def us(v):
    return f'{abs(v):,.2f}'


def eu(v):
    return f'{abs(v):,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def fr(v):
    return ('-' if v < 0 else '') + f'{abs(v):,.2f}'.replace(',', ' ').replace('.', ',')


def build(sid, layout, seed, n=None, year_cross=False, scanned=False):
    rng = random.Random(seed)
    if year_cross or layout == 'monthname':
        start = dt.date(2025, 12, rng.randint(10, 20)); end = start + dt.timedelta(days=30)
    else:
        mo = rng.randint(1, 11); start = dt.date(2026, mo, rng.randint(1, 5)); end = start + dt.timedelta(days=29)
    opening = round(rng.uniform(300, 9000), 2)
    if layout == 'uk_od':
        opening = round(rng.uniform(-400, 600), 2)
    txs = make_txns(rng, start, end, n or rng.randint(15, 60), opening)
    closing = txs[-1]['balance']
    path = os.path.join(OUT, sid + '.pdf')
    has_bal = True
    W = (A4 if layout in ('de_sh', 'fr_space', 'uk_od') else letter)
    R = W[0] - 40

    if layout == 'de_sh':
        def hdr(p):
            for x, s, r in ((40, 'Buchungstag', 0), (110, 'Valuta', 0), (170, 'Verwendungszweck', 0), (R - 12, 'Betrag', 1)):
                p.text(x, s, right=r, bold=True)
            p.y -= 14
        p = Pager(path, W, hdr)
        p.text(40, 'Beispielbank eG', bold=True, size=14); p.y -= 18
        p.text(40, f'Kontoauszug {start.day:02d}.{start.month:02d}.{start.year} bis {end.day:02d}.{end.month:02d}.{end.year}'); p.y -= 14
        p.text(40, 'IBAN DE00 0000 0000 0000 0000 00'); p.y -= 20
        p.text(170, f'Alter Kontostand vom {start.day:02d}.{start.month:02d}.{start.year}'); p.text(R - 12, eu(opening), right=True); p.text(R, 'H' if opening >= 0 else 'S', right=True); p.y -= 18
        hdr(p)
        for t in txs:
            p.need(13)
            d = f"{t['date'].day:02d}.{t['date'].month:02d}.{t['date'].year}"
            p.text(40, d); p.text(110, d); p.text(170, t['description'])
            p.text(R - 12, eu(t['amount']), right=True); p.text(R, 'S' if t['amount'] < 0 else 'H', right=True); p.y -= 12
        p.y -= 6
        p.text(170, f'Neuer Kontostand vom {end.day:02d}.{end.month:02d}.{end.year}'); p.text(R - 12, eu(closing), right=True); p.text(R, 'H' if closing >= 0 else 'S', right=True)
        p.finish(); has_bal = False
        truth = [{'date': t['date'].isoformat(), 'description': t['description'], 'amount': t['amount'], 'balance': None} for t in txs]

    elif layout == 'uk_od':
        xs = (40, 100, 390, 460, R - 18)
        bal = lambda v: us(v)

        def hdr(p):
            for i, s in enumerate(('Date', 'Payment type and details', 'Paid out', 'Paid in', 'Balance')):
                p.text(xs[i], s, right=i >= 2, bold=True)
            p.y -= 14
        p = Pager(path, W, hdr)
        p.text(40, 'Example Building Society', bold=True, size=14); p.y -= 18
        p.text(40, f'Your statement {start.day:02d} {FULL[start.month-1]} {start.year} to {end.day:02d} {FULL[end.month-1]} {end.year}'); p.y -= 20
        hdr(p)
        p.text(xs[0], f'{start.day:02d} {MON[start.month-1]} {start.year % 100:02d}'); p.text(xs[1], 'BALANCE BROUGHT FORWARD')
        p.text(xs[4], bal(opening), right=True)
        if opening < 0:
            p.text(R, 'OD', right=True)
        p.y -= 13
        for t in txs:
            p.need(13)
            p.text(xs[0], f"{t['date'].day:02d} {MON[t['date'].month-1]} {t['date'].year % 100:02d}"); p.text(xs[1], t['description'])
            p.text(xs[2] if t['amount'] < 0 else xs[3], us(t['amount']), right=True)
            p.text(xs[4], bal(t['balance']), right=True)
            if t['balance'] < 0:
                p.text(R, 'OD', right=True)
            p.y -= 12
        p.text(xs[0], f'{end.day:02d} {MON[end.month-1]} {end.year % 100:02d}'); p.text(xs[1], 'BALANCE CARRIED FORWARD'); p.text(xs[4], bal(closing), right=True)
        if closing < 0:
            p.text(R, 'OD', right=True)
        p.finish()
        truth = [{'date': t['date'].isoformat(), 'description': t['description'], 'amount': t['amount'], 'balance': t['balance']} for t in txs]

    elif layout == 'umin':
        m = lambda v: ('−' if v < 0 else '') + us(v)

        def hdr(p):
            for x, s, r in ((40, 'Date', 0), (110, 'Description', 0), (450, 'Amount (USD)', 1), (R, 'Balance (USD)', 1)):
                p.text(x, s, right=r, bold=True)
            p.y -= 14
        p = Pager(path, W, hdr)
        p.text(40, 'Example Online Bank', bold=True, size=14); p.y -= 18
        p.text(40, f'Account activity {start.isoformat()} to {end.isoformat()}'); p.y -= 14
        p.text(40, 'Starting balance'); p.text(300, m(opening), right=True); p.y -= 12
        p.text(40, 'Ending balance'); p.text(300, m(closing), right=True); p.y -= 20
        hdr(p)
        for t in txs:
            p.need(13)
            p.text(40, f"{MON[t['date'].month-1]} {t['date'].day}, {t['date'].year}"); p.text(110, t['description'])
            p.text(450, m(t['amount']), right=True); p.text(R, m(t['balance']), right=True); p.y -= 12
        p.finish()
        truth = [{'date': t['date'].isoformat(), 'description': t['description'], 'amount': t['amount'], 'balance': t['balance']} for t in txs]

    elif layout == 'fr_space':
        def hdr(p):
            for x, s, r in ((40, 'Date', 0), (100, 'Libellé', 0), (440, 'Débit', 1), (R, 'Crédit', 1)):
                p.text(x, s, right=r, bold=True)
            p.y -= 14
        p = Pager(path, W, hdr)
        p.text(40, 'Banque Exemple', bold=True, size=14); p.y -= 18
        p.text(40, f'Relevé du {start.day:02d}/{start.month:02d}/{start.year} au {end.day:02d}/{end.month:02d}/{end.year}'); p.y -= 20
        hdr(p)
        p.text(100, f'Ancien solde au {start.day:02d}/{start.month:02d}/{start.year}', bold=True); p.text(R, fr(opening), right=True, bold=True); p.y -= 13
        for t in txs:
            p.need(13)
            p.text(40, f"{t['date'].day:02d}/{t['date'].month:02d}"); p.text(100, t['description'])
            p.text(440 if t['amount'] < 0 else R, fr(abs(t['amount'])), right=True); p.y -= 12
        p.y -= 4
        deb = sum(-t['amount'] for t in txs if t['amount'] < 0); cre = sum(t['amount'] for t in txs if t['amount'] > 0)
        p.text(100, 'Total des opérations', bold=True); p.text(440, fr(deb), right=True, bold=True); p.text(R, fr(cre), right=True, bold=True); p.y -= 13
        p.text(100, f'Nouveau solde au {end.day:02d}/{end.month:02d}/{end.year}', bold=True); p.text(R, fr(closing), right=True, bold=True)
        p.finish(); has_bal = False
        truth = [{'date': t['date'].isoformat(), 'description': t['description'], 'amount': t['amount'], 'balance': None} for t in txs]

    elif layout == 'monthname':
        m = lambda v: ('-$' if v < 0 else '$') + us(v)

        def hdr(p):
            for x, s, r in ((40, 'Posting Date', 0), (120, 'Description', 0), (460, 'Amount', 1), (R, 'Balance', 1)):
                p.text(x, s, right=r, bold=True)
            p.y -= 14
        p = Pager(path, W, hdr)
        p.text(40, 'Example Credit Union', bold=True, size=14); p.y -= 18
        p.text(40, f'{FULL[start.month-1]} {start.day}, {start.year} to {FULL[end.month-1]} {end.day}, {end.year}'); p.y -= 14
        p.text(40, 'Previous Balance'); p.text(300, m(opening), right=True); p.y -= 12
        p.text(40, 'New Balance'); p.text(300, m(closing), right=True); p.y -= 20
        hdr(p)
        for t in txs:
            p.need(13)
            p.text(40, f"{MON[t['date'].month-1]} {t['date'].day}"); p.text(120, t['description'])
            p.text(460, m(t['amount']), right=True); p.text(R, m(t['balance']), right=True); p.y -= 12
        p.finish()
        truth = [{'date': t['date'].isoformat(), 'description': t['description'], 'amount': t['amount'], 'balance': t['balance']} for t in txs]

    T = {'id': sid, 'layout': layout, 'scanned': False, 'opening': opening, 'closing': closing,
         'hasBalance': has_bal, 'creditCard': False, 'transactions': truth}
    json.dump(T, open(os.path.join(OUT, sid + '.json'), 'w'), indent=1)
    if scanned:
        make_scan(path, os.path.join(OUT, sid + '-scan.pdf'), rng)
        T['id'] = sid + '-scan'; T['scanned'] = True
        json.dump(T, open(os.path.join(OUT, sid + '-scan.json'), 'w'), indent=1)


if __name__ == '__main__':
    k = 0
    for layout in ('de_sh', 'uk_od', 'umin', 'fr_space', 'monthname'):
        for rep in range(3):
            k += 1
            build(f'{layout}-{rep}', layout, seed=99000 + 100 * k + rep, year_cross=(rep == 1), n=(110 if rep == 2 else None), scanned=(rep == 0))
    print('ok')
