"""Synthetic bank statement generator with ground truth.
Every statement is fictional ("Example ... Bank", made-up merchants and people). Each layout copies a
common real-world pattern (column set, date/number style, sections, multi-line text) without any real
bank's name, logo or design. Output: bench/data/<id>.pdf + <id>.json (truth)."""
import json, os, random, sys, datetime as dt
from reportlab.lib.pagesizes import letter, A4
from reportlab.pdfgen import canvas

OUT = os.path.join(os.path.dirname(__file__), 'data')
MERCH = ['GROCERY MART #{n}', 'CORNER CAFE', 'CITY WATER UTILITY', 'FUEL STOP {n}', 'ONLINE BOOKSTORE', 'HARDWARE DEPOT',
         'PHARMACY PLUS #{n}', 'STREAMING SVC MONTHLY', 'PARKING GARAGE {n}', 'OFFICE SUPPLY CO', 'PIZZA PLACE',
         'METRO TRANSIT', 'CLOUD HOSTING INC', 'PET SUPPLIES {n}', 'GYM MEMBERSHIP', 'ELECTRIC CO-OP']
PEOPLE = ['J DOE', 'A SAMPLE', 'R EXAMPLE', 'M TESTER', 'K PLACEHOLDER']
CREDIT_DESC = ['PAYROLL ACME WIDGETS DIRECT DEP', 'MOBILE DEPOSIT', 'TRANSFER FROM SAVINGS', 'REFUND ONLINE BOOKSTORE',
               'INTEREST PAYMENT', 'CLIENT PAYMENT INV {n}', 'ZELLE FROM {p}']
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def money(v, style, sign_style='minus', cur=''):
    a = abs(v)
    s = f'{a:,.2f}'
    if style == 'eu':
        s = s.replace(',', '_').replace('.', ',').replace('_', '.')
    s = cur + s
    if v < 0:
        if sign_style == 'minus':
            s = '-' + s
        elif sign_style == 'trailing':
            s = s + '-'
        elif sign_style == 'paren':
            s = '(' + s + ')'
    return s


def fdate(d, f):
    return {'MM/DD': f'{d.month:02d}/{d.day:02d}', 'MM/DD/YYYY': f'{d.month:02d}/{d.day:02d}/{d.year}',
            'MM/DD/YY': f'{d.month:02d}/{d.day:02d}/{d.year % 100:02d}',
            'DD Mon': f'{d.day:02d} {MON[d.month-1]}', 'DD Mon YYYY': f'{d.day:02d} {MON[d.month-1]} {d.year}',
            'DD/MM/YYYY': f'{d.day:02d}/{d.month:02d}/{d.year}', 'YYYY-MM-DD': d.isoformat(),
            'Mon DD': f'{MON[d.month-1]} {d.day}', 'DD.MM.YYYY': f'{d.day:02d}.{d.month:02d}.{d.year}',
            'DD.MM.': f'{d.day:02d}.{d.month:02d}.'}[f]


def make_txns(rng, start, end, n, opening):
    days = (end - start).days
    txs = []
    for _ in range(n):
        d = start + dt.timedelta(days=rng.randint(0, days))
        if rng.random() < 0.28:
            desc = rng.choice(CREDIT_DESC).format(n=rng.randint(100, 9999), p=rng.choice(PEOPLE))
            amt = round(rng.choice([rng.uniform(5, 300), rng.uniform(800, 4200)]), 2)
        else:
            r = rng.random()
            if r < 0.1:
                desc = f'CHECK {rng.randint(1001, 1999)}'
            elif r < 0.2:
                desc = f'ATM WITHDRAWAL {rng.randint(1000, 9999)} MAIN ST'
            elif r < 0.27:
                desc = f'ZELLE TO {rng.choice(PEOPLE)}'
            elif r < 0.3:
                desc = 'MONTHLY SERVICE FEE'
            else:
                desc = 'POS PURCHASE ' + rng.choice(MERCH).format(n=rng.randint(10, 999))
            amt = -round(rng.choice([rng.uniform(1, 80), rng.uniform(20, 400), rng.uniform(300, 2500)]), 2)
        txs.append({'date': d, 'description': desc, 'amount': amt})
    txs.sort(key=lambda t: t['date'])
    bal = opening
    for t in txs:
        bal = round(bal + t['amount'], 2)
        t['balance'] = bal
    return txs


LAYOUTS = {
    # name: column style, date format, number style, sign style, extras
    'signed_us': dict(cols='signed', df='MM/DD', ns='us', sign='minus'),
    'debitcredit_us': dict(cols='debitcredit', df='MM/DD/YYYY', ns='us'),
    'sections_us': dict(cols='sections', df='MM/DD', ns='us'),
    'uk_daygroup': dict(cols='debitcredit', df='DD Mon', ns='us', cur='', daygroup=True, page=A4,
                        hdr=('Date', 'Payment type and details', 'Paid out', 'Paid in', 'Balance')),
    'eu_dots': dict(cols='signed', df='DD.MM.YYYY', ns='eu', sign='minus', page=A4,
                    hdr=('Date', 'Description', 'Amount', 'Balance')),
    'trailing_minus': dict(cols='signed', df='MM/DD/YY', ns='us', sign='trailing'),
    'paren_iso': dict(cols='signed', df='YYYY-MM-DD', ns='us', sign='paren', cur='$'),
    'creditcard': dict(cols='cc', df='Mon DD', ns='us'),
    'multiline_dc': dict(cols='debitcredit', df='MM/DD', ns='us', multiline=0.5,
                         hdr=('Date', 'Transaction details', 'Withdrawals', 'Deposits', 'Balance')),
    'drcr_suffix': dict(cols='drcr', df='DD/MM/YYYY', ns='us', page=A4),
}


def build(sid, layout, seed, n=None, year_cross=False, scanned=False):
    rng = random.Random(seed)
    L = LAYOUTS[layout]
    if year_cross:
        start = dt.date(2025, 12, rng.randint(10, 20)); end = start + dt.timedelta(days=30)
    else:
        m = rng.randint(1, 11); start = dt.date(2026, m, rng.randint(1, 5)); end = start + dt.timedelta(days=rng.randint(27, 30))
    opening = round(rng.uniform(200, 9000), 2)
    n = n or rng.randint(12, 70)
    txs = make_txns(rng, start, end, n, opening)
    if L['cols'] == 'cc':      # credit card: balance owed; purchases positive on statement, payments CR
        pass
    closing = txs[-1]['balance'] if txs else opening
    pw, ph = L.get('page', letter)
    path = os.path.join(OUT, sid + '.pdf')
    c = canvas.Canvas(path, pagesize=(pw, ph))
    c.setTitle('Example statement')
    ns, cur = L['ns'], L.get('cur', '')
    df = L['df']
    M = lambda v, s=L.get('sign', 'minus'): money(v, ns, s, cur)
    left, right = 40, pw - 40
    cols = L['cols']
    # x positions (right edges for numbers)
    if cols == 'signed':
        hdr = L.get('hdr', ('Date', 'Description', 'Amount', 'Balance')); xs = [left, left + 70, right - 110, right]
    elif cols in ('debitcredit',):
        hdr = L.get('hdr', ('Date', 'Description', 'Debits', 'Credits', 'Balance')); xs = [left, left + 62, right - 190, right - 100, right]
    elif cols == 'drcr':
        hdr = ('Date', 'Particulars', 'Amount', 'Balance'); xs = [left, left + 75, right - 120, right]
    elif cols == 'sections':
        hdr = ('Date', 'Description', 'Amount'); xs = [left, left + 60, right]
    else:
        hdr = ('Trans Date', 'Post Date', 'Description', 'Amount'); xs = [left, left + 60, left + 120, right]
    font = 'Helvetica'
    y = ph - 50

    def header_block(first):
        nonlocal y
        if first:
            c.setFont('Helvetica-Bold', 14); c.drawString(left, y, rng.choice(['Example Community Bank', 'Sample Savings & Loan', 'Demo Federal Credit Union', 'Placeholder Bank N.A.']))
            y -= 18; c.setFont(font, 9)
            c.drawString(left, y, f'Statement period: {fdate(start, "MM/DD/YYYY") if ns == "us" else fdate(start, "DD/MM/YYYY")} to {fdate(end, "MM/DD/YYYY") if ns == "us" else fdate(end, "DD/MM/YYYY")}')
            c.drawRightString(right, y, 'Account number: XXXX-XXXX-0000')
            y -= 14
            if cols != 'cc':
                c.drawString(left, y, f'Beginning balance on {fdate(start, "MM/DD/YYYY") if ns=="us" else fdate(start, "DD/MM/YYYY")}'); c.drawRightString(left + 330, y, M(opening, 'minus'))
                y -= 12
                c.drawString(left, y, f'Ending balance on {fdate(end, "MM/DD/YYYY") if ns=="us" else fdate(end, "DD/MM/YYYY")}'); c.drawRightString(left + 330, y, M(closing, 'minus'))
                y -= 22
            else:
                c.drawString(left, y, 'Credit card statement. Payment due date: ' + fdate(end + dt.timedelta(days=21), 'MM/DD/YYYY')); y -= 12
                c.drawString(left, y, 'Credit limit: $5,000.00   Minimum payment due: $35.00'); y -= 22
        c.setFont('Helvetica-Bold', 9)
        for i, h in enumerate(hdr):
            if i <= 1 or (cols == 'cc' and i == 2):
                c.drawString(xs[i], y, h)
            else:
                c.drawRightString(xs[i], y, h)
        y -= 4; c.line(left, y, right, y); y -= 12; c.setFont(font, 9)

    page_no = [1]

    def newpage():
        nonlocal y
        c.setFont(font, 8); c.drawCentredString(pw / 2, 25, f'Page {page_no[0]}'); page_no[0] += 1
        c.showPage(); y = ph - 50; header_block(False)

    header_block(True)
    rows = []
    if cols == 'sections':
        groups = [('Deposits and additions', [t for t in txs if t['amount'] > 0]),
                  ('Withdrawals and subtractions', [t for t in txs if t['amount'] < 0])]
    else:
        groups = [(None, txs)]
    if cols not in ('cc', 'sections') and rng.random() < 0.7:
        c.drawString(xs[1], y, 'Opening balance' if ns == 'eu' else 'Beginning Balance'); c.drawRightString(xs[-1], y, M(opening, 'minus')); y -= 13
    last_date = None
    for title, g in groups:
        if title:
            if y < 90: newpage()
            c.setFont('Helvetica-Bold', 10); c.drawString(left, y, title); y -= 14; c.setFont(font, 9)
        for t in g:
            ml = L.get('multiline', 0.12)
            desc = t['description']
            extra = []
            if rng.random() < ml:
                extra = [rng.choice(['REF #' + str(rng.randint(10**8, 10**9)), 'CARD 0000', 'ON ' + fdate(t['date'], 'MM/DD'), 'WEB ID 99' + str(rng.randint(1000, 9999))])]
            if y < 70 + 12 * len(extra):
                if cols not in ('cc', 'sections'):
                    c.drawString(xs[1], y, 'Balance carried forward'); c.drawRightString(xs[-1], y, M(prev_bal, 'minus'))
                newpage()
                if cols not in ('cc', 'sections'):
                    c.drawString(xs[1], y, 'Balance brought forward'); c.drawRightString(xs[-1], y, M(prev_bal, 'minus')); y -= 13
            ds = fdate(t['date'], df)
            if L.get('daygroup') and last_date == t['date']:
                ds = ''
            last_date = t['date']
            a = t['amount']
            if cols == 'cc':
                post = t['date'] + dt.timedelta(days=rng.choice([0, 1, 1, 2]))
                c.drawString(xs[0], y, fdate(t['date'], df)); c.drawString(xs[1], y, fdate(post, df)); c.drawString(xs[2], y, desc)
                c.drawRightString(xs[3], y, money(-a, ns, 'minus', cur) if a < 0 else money(a, ns, 'minus', cur) + ' CR')
            else:
                c.drawString(xs[0], y, ds); c.drawString(xs[1], y, desc)
                if cols == 'signed':
                    c.drawRightString(xs[2], y, M(a)); c.drawRightString(xs[3], y, M(t['balance'], 'minus'))
                elif cols == 'debitcredit':
                    c.drawRightString(xs[2] if a < 0 else xs[3], y, money(abs(a), ns, 'minus', cur)); c.drawRightString(xs[4], y, M(t['balance'], 'minus'))
                elif cols == 'drcr':
                    c.drawRightString(xs[2], y, money(abs(a), ns, 'minus', cur) + (' DR' if a < 0 else ' CR')); c.drawRightString(xs[3], y, money(abs(t['balance']), ns, 'minus', cur) + (' DR' if t['balance'] < 0 else ' CR'))
                elif cols == 'sections':
                    c.drawRightString(xs[2], y, money(abs(a), ns, 'minus', cur))
            y -= 12
            for e in extra:
                c.drawString(xs[2] if cols == 'cc' else xs[1], y, e); y -= 12
            y -= 1
            prev_bal = t['balance']
            rows.append(t)
        if title:
            tot = sum(abs(t['amount']) for t in g)
            c.setFont('Helvetica-Bold', 9); c.drawString(xs[1], y, f'Total {title.split()[0].lower()}'); c.drawRightString(xs[-1], y, money(tot, ns, 'minus', cur)); y -= 18; c.setFont(font, 9)
    if cols not in ('cc', 'sections'):
        c.drawString(xs[1], y, 'Closing balance' if ns == 'eu' else 'Ending Balance'); c.drawRightString(xs[-1], y, M(closing, 'minus'))
    c.setFont(font, 8); c.drawCentredString(pw / 2, 25, f'Page {page_no[0]}')
    c.save()
    truth = {'id': sid, 'layout': layout, 'scanned': False,
             'opening': None if cols == 'cc' else opening, 'closing': None if cols == 'cc' else closing,
             'hasBalance': cols in ('signed', 'debitcredit', 'drcr'),
             'creditCard': cols == 'cc',
             'transactions': [{'date': t['date'].isoformat(), 'description': t['description'],
                               'amount': t['amount'],
                               'balance': t['balance'] if cols in ('signed', 'debitcredit', 'drcr') else None} for t in txs]}
    json.dump(truth, open(os.path.join(OUT, sid + '.json'), 'w'), indent=1)
    if scanned:
        make_scan(path, os.path.join(OUT, sid + '-scan.pdf'), rng)
        truth['id'] = sid + '-scan'; truth['scanned'] = True
        json.dump(truth, open(os.path.join(OUT, sid + '-scan.json'), 'w'), indent=1)
    return truth


def make_scan(src, dst, rng):
    """Render to 200 dpi grayscale, rotate slightly, add noise, save as image-only PDF."""
    import pymupdf, io
    from PIL import Image, ImageFilter
    import random as _r
    doc = pymupdf.open(src); out = pymupdf.open()
    for p in doc:
        pix = p.get_pixmap(dpi=200, colorspace=pymupdf.csGRAY)
        im = Image.frombytes('L', (pix.width, pix.height), pix.samples)
        im = im.rotate(rng.uniform(-0.8, 0.8), expand=False, fillcolor=255, resample=Image.BICUBIC)
        px = im.load()
        for _ in range(im.width * im.height // 400):
            x, y = rng.randrange(im.width), rng.randrange(im.height); px[x, y] = rng.choice([0, 120, 200])
        im = im.filter(ImageFilter.GaussianBlur(0.5))
        b = io.BytesIO(); im.save(b, 'JPEG', quality=70)
        np_ = out.new_page(width=p.rect.width, height=p.rect.height)
        np_.insert_image(np_.rect, stream=b.getvalue())
    out.save(dst)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    k = 0
    for layout in LAYOUTS:
        for rep in range(3):
            k += 1
            build(f'{layout}-{rep}', layout, seed=1000 * k + rep, year_cross=(rep == 1), n=(120 if rep == 2 else None),
                  scanned=(rep == 0))
    print('generated', len(os.listdir(OUT)))
