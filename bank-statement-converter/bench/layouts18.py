"""Statements in the layouts that a buyer's test of 25 December 2026 stopped on, drawn at random. make(seed) -> {'layout', 'pages', 'rows'}.
A line is a list of (x, text); a negative x is a right edge."""
import datetime as dt, random
SHOPS = ['Harbor Books', 'Daily Provisions', 'Closing Time Bar', 'Opening Night Cafe', 'Total Wine', 'The Balance Studio', 'Page Turner Books', 'Previous Vintage', 'Pine Street Bakery #83',
         'Fee Fi Fo Toys', 'ATM cash 8304', 'Rent payment', 'Online Lakeview Diner', 'POS 3117 Chapter One Books', 'New Leaf Market', 'Date Palm Grocer', 'Seite Eins Buch', 'Corner Pharmacy REF91937']
IN = ['Salary payment', 'Cheque deposit', 'Refund from Harbor Books', 'Transfer in REF 959774', 'Interest credit']
M = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def us(c): return f'{abs(c) // 100:,}.{abs(c) % 100:02d}'
def eu(c): return f'{abs(c) // 100:,}'.replace(',', '.') + f',{abs(c) % 100:02d}'


def make(seed, only=None):
    R = random.Random(seed)
    kind = only or R.choice(LAYOUTS)
    card = kind.endswith('card')
    y, mo, n = R.choice([2023, 2024, 2025]), R.randint(1, 12), R.randint(6, 34)
    first = dt.date(y, mo, 1); last = (first + dt.timedelta(40)).replace(day=1) - dt.timedelta(1)
    days = sorted(R.randint(1, last.day) for _ in range(n))
    rows, bal = [], R.randint(50000, 700000)
    op = bal
    for d in days:
        good = R.random() < .22
        a = R.randint(500, 250000) if good else -R.choice([R.randint(100, 9999), R.randint(1000, 45000)])
        rows.append([dt.date(y, mo, d), a, ('Payment received' if card else R.choice(IN)) if good else R.choice(SHOPS)])
    if all(a > 0 for _, a, _ in rows): rows[0][1:] = [-1234, 'Corner Pharmacy']
    if all(a < 0 for _, a, _ in rows): rows[-1][1:] = [54321, 'Payment received' if card else 'Salary payment']
    way = -1 if card else 1
    for r in rows:
        if card and r[1] > 0: r[1] = max(100, min(r[1], bal * R.randint(20, 100) // 100))
        bal += way * r[1]; r.append(bal)
    return dict(layout=kind, pages=globals()[kind](R, rows, op, bal, first, last), rows=[(d.isoformat(), a / 100, 'Paiement' if kind == 'fr_card' and a > 0 else 'Achat ' + w if kind == 'fr_card' else w) for d, a, w, _ in rows])


def cut(R, rows, per):
    return [rows[i:i + per] for i in range(0, len(rows), per)]


def head(bank, info, n, of, word='Page %d of %d'):
    return [[(60, bank)], [(60, 'Account Statement' if 'Card' not in bank else 'Card Statement')], [(60, 'Morgan Garcia')]] + [[(60, x)] for x in info] + [[(60, word % (n, of))]]


def signed(c, f=us): return ('-' if c < 0 else '') + f(c)


def us_bank(R, rows, op, cl, a, z):
    ps = cut(R, rows, R.randint(8, 18)); out = []
    info = ['Account summary', '****2326', f'Period {a:%m/%d/%Y} – {z:%m/%d/%Y}', 'Opening ' + '$' + signed(op) if op >= 0 else 'Opening $' + signed(op), 'Closing $' + signed(cl)]
    for k, p in enumerate(ps):
        out.append(head('Maple Valley Community Bank', info, k + 1, len(ps)) + [[(70, 'Date'), (190, 'Description'), (-420, 'Debits'), (-500, 'Credits'), (-590, 'Balance')]] +
                   [[(60, f'{d:%m/%d/%Y}'), (150, w), (-420, '-' + us(c)) if c < 0 else (-500, '+' + us(c)), (-590, signed(b))] for d, c, w, b in p] +
                   [[(60, 'Debits (–) are money out. Credits (+) are money in. Contact branch for queries.')]])
    return out


def uk_bank(R, rows, op, cl, a, z):
    by = {}
    for r in rows: by.setdefault(r[0], []).append(r)
    ps = cut(R, list(by.values()), R.randint(4, 7)); out = []
    info = ['Account ****4312', f'Period {a:%d %b %Y} to {z:%d %b %Y}', f'Opening £{signed(op)} Closing £{signed(cl)}']
    for k, p in enumerate(ps):
        ls = head('Thames Valley Building Society', info, k + 1, len(ps))
        for day in p:
            ls += [[(60, f'{day[0][0]:%d %b %Y}')]] + [[(64, w), (-560, ('+' if c > 0 else '') + us(c))] for _, c, w, _ in day] + [[(60, f'Daily closing: £{signed(day[-1][3])}')]]
        out.append(ls + [[(60, 'Money out plain. Money in with +. Small print: computer generated.')]])
    return out


def de_bank(R, rows, op, cl, a, z):
    info = ['Konto ****2148', f'Zeitraum {a:%d.%m.%Y} – {z:%d.%m.%Y}', f'Anfangssaldo €{signed(op, eu)} Endsaldo €{signed(cl, eu)}']
    ls = []
    for name, part in (('Eingänge', [r for r in rows if r[1] > 0]), ('Ausgänge', [r for r in rows if r[1] < 0])):
        ls += [[(60, name)], [(80, 'Datum'), (250, 'Verwendungszweck'), (-520, 'Betrag')]] + [[(60, f'{d:%d.%m.%Y}'), (190, w), (-520, ('+' if c > 0 else '-') + eu(c))] for d, c, w, _ in part]
        t = sum(r[1] for r in part)
        ls += [[(60, f'Summe {name}'), (-520, ('+' if t > 0 else '-') + eu(t))]]
    return [head('Nordrhein Gemeinschaftsbank', info, 1, 1, 'Seite %d von %d') + ls + [[(60, 'Ende des Auszugs.')]]]


def ca_bank(R, rows, op, cl, a, z):
    info = [f'Account ****7781', f'Period {a:%Y-%m-%d} to {z:%Y-%m-%d}', f'Opening ${signed(op)} Closing ${signed(cl)}']
    ls = [[(60, 'Date'), (150, 'Description'), (-400, 'Withdrawals'), (-480, 'Deposits'), (-560, 'Balance')]]
    for i, (d, c, w, b) in enumerate(rows):
        ls.append([(60, f'{d:%Y-%m-%d}'), (150, w), (-400 if c < 0 else -480, us(c)), (-560, signed(b))])
        if i % 9 == 8: ls.append([(60, f'Balance on {d:%Y-%m-%d}'), (-560, signed(b))])
    return [head('Prairie Community Bank', info, 1, 1) + ls]


def in_bank(R, rows, op, cl, a, z):
    ps = cut(R, rows[::-1], 2 * R.randint(4, 9)); out = []
    info = ['Account ****8378', f'Period {a:%d/%m/%Y} – {z:%d/%m/%Y}', f'Opening ₹{signed(op)} Closing ₹{signed(cl)}']
    for k, p in enumerate(ps):
        ls = head('Ganga Valley Cooperative Bank', info, k + 1, len(ps))
        for i in range(0, len(p), 2):
            two = [(x, r) for x, r in zip((40, 330), p[i:i + 2])]
            ls += [[(x, f'{d:%d/%m/%Y} {w}') for x, (d, c, w, b) in two], [(x, 'Amount ' + ('+' if c > 0 else '-') + us(c)) for x, (d, c, w, b) in two], [(x, 'Balance ' + signed(b)) for x, (d, c, w, b) in two]]
        out.append(ls + [[(40, 'Amounts with - are money out, amounts with + are money in.')]])
    return out


def us_card(R, rows, op, cl, a, z):
    ps = cut(R, rows, R.randint(8, 18)); out = []
    info = ['Card ****3012', f'Period {a:%m/%d/%Y} – {z:%m/%d/%Y}', 'Previous amount owed $' + signed(op), 'New amount owed $' + signed(cl)]
    post = lambda d: min(z, d + dt.timedelta(R.randint(0, 2)))
    for k, p in enumerate(ps):
        out.append(head('Horizon Card Services', info, k + 1, len(ps)) + [[(62, 'Trans Date'), (145, 'Post Date'), (276, 'Description'), (-447, 'Amount'), (-560, 'Amount owed')]] +
                   [[(45, f'{d:%m/%d}'), (130, f'{post(d):%m/%d}'), (207, w), (-460, ('-' if c < 0 else '+') + us(c)), (-567, signed(b))] for d, c, w, b in p] +
                   [[(50, 'Purchases, fees and interest are shown with -, payments and refunds with +.')]])
    return out


def uk_card(R, rows, op, cl, a, z):
    ins, outs = [r for r in rows if r[1] > 0], [r for r in rows if r[1] < 0]
    si, so = sum(r[1] for r in ins), sum(r[1] for r in outs)
    ls = head('Thames Card Services', ['Card ****5800', f'Period {a:%d %b %Y} to {z:%d %b %Y}'], 1, 1) + [[(60, f'Previous amount owed £{signed(op)}')], [(60, f'Payments £{us(si)}')], [(60, f'Purchases £-{us(so)}')], [(60, f'New amount owed £{signed(cl)}')]]
    for name, part, t in (('Payments received', ins, si), ('Purchases', outs, so)):
        ls += [[(60, name)], [(90, 'Date'), (260, 'Description'), (-520, 'Amount')]] + [[(60, f'{d:%d %b %Y}'), (190, w), (-530, us(c) + (' CR' if c > 0 else ''))] for d, c, w, _ in part] + [[(60, 'Total'), (-530, us(t))]]
    return [ls]


def ca_card(R, rows, op, cl, a, z):
    ins, outs = [r for r in rows if r[1] > 0], [r for r in rows if r[1] < 0]
    ls = head('Maple Card Services', ['Card ****9292', f'Period {a:%b %d %Y} – {z:%b %d %Y}'], 1, 1) + [[(60, f'Previous amount owed ${signed(op)}')], [(60, f'New amount owed ${signed(cl)}')]]
    half = max(1, len(outs) // 2)
    for name, part in (('Payments', ins), ('Travel', outs[:half]), ('Dining', outs[half:])):
        if not part: continue
        ls += [[(60, name)]]
        for d, c, w, _ in part:
            ls += [[(65, f'{d:%b %d} / {d:%b %d} {w}')], [(65, ('Ref. ' if c > 0 else f'Ref. {R.randint(100000, 999999)} ') + us(c) + (' CR' if c > 0 else ''))]]
        t = sum(r[1] for r in part)
        ls += [[(60, f'Total {name} ' + us(t) + (' CR' if t > 0 else ''))]]
    return [ls]


def fr_card(R, rows, op, cl, a, z):
    ps = cut(R, rows, R.randint(5, 8)); out = []
    info = ['Carte ****5706', f'Période {a:%d/%m/%Y} – {z:%d/%m/%Y}', f'Montant dû précédent €{signed(op, eu)}', f'Nouveau montant dû €{signed(cl, eu)}']
    for k, p in enumerate(ps):
        ls = head('Seine Card Services', info, k + 1, len(ps), 'Page %d de %d')
        for d, c, w, b in p:
            ls += [[(60, f'Date: {d:%d/%m/%Y}')], [(60, f"Libellé: {'Paiement' if c > 0 else 'Achat ' + w}")], [(60, f'Débit: {eu(c)} Crédit:' if c < 0 else f'Débit: Crédit: {eu(c)}')], [(60, f'Montant dû: €{signed(b, eu)}')]]
        out.append(ls)
    return out


def au_card(R, rows, op, cl, a, z):
    info = ['Card ****1177', f'Period {a:%d/%m/%Y} to {z:%d/%m/%Y}', f'Opening amount owing ${signed(op)}', f'Closing amount owing ${signed(cl)}']
    return [head('Coral Card Services', info, 1, 1) + [[(60, 'Date'), (150, 'Description'), (-400, 'Debit'), (-480, 'Credit'), (-570, 'Amount owing')]] +
            [[(60, f'{d:%d/%m/%Y}'), (150, w), (-400 if c < 0 else -480, us(c)), (-570, signed(b))] for d, c, w, b in rows]]


def two_line_bank(R, rows, op, cl, a, z):
    info = ['Account ****7923 Currency USD', f'Period {a:%Y-%m-%d} – {z:%Y-%m-%d}', f'Opening {signed(op)} Closing {signed(cl)}']
    ls = [[(42, 'Date'), (101, 'Description'), (301, 'Amount'), (361, 'Balance')]]
    for d, c, w, b in rows:
        ls += [[(42, f'{d:%m/%d/%Y}'), (101, w)], [(96, us(c).replace(',', '') + ('-' if c < 0 else '') + ' ' + us(b).replace(',', '') + (' CR' if b >= 0 else ' DR'))]]
    return [head('Valley Community Bank', info, 1, 1) + ls + [[(42, 'Key: trailing minus means money out. CR credit balance. DR debit balance.')]]]


def paid_bank(R, rows, op, cl, a, z):
    ls = [[(60, 'Date'), (150, 'Details'), (-390, '£ Paid out'), (-470, '£ Paid in'), (-560, '£ Balance')], [(150, 'BALANCE BROUGHT FORWARD'), (-560, signed(op))]]
    prev = None
    for i, (d, c, w, b) in enumerate(rows):
        lastday = i + 1 == len(rows) or rows[i + 1][0] != d
        ls.append(([(60, f'{d:%d %b %y}')] if d != prev else []) + [(150, w), (-390 if c < 0 else -470, us(c))] + ([(-560, signed(b))] if lastday else []))
        prev = d
    return [[[(60, 'Harbourside Bank')], [(60, 'Current account 12-34-56 87654321')], [(60, f'{a:%d %B %Y} to {z:%d %B %Y}')]] + ls + [[(150, 'BALANCE CARRIED FORWARD'), (-560, signed(cl))]]]


def sections_bank(R, rows, op, cl, a, z):
    ins, outs = [r for r in rows if r[1] > 0], [r for r in rows if r[1] < 0]
    si, so = sum(r[1] for r in ins), sum(r[1] for r in outs)
    ls = [[(60, 'Tidewater Community Bank')], [(60, f'Primary account: 5866 {a:%m/%d/%y} - {z:%m/%d/%y}')], [(60, 'Account summary')], [(60, f'Beginning balance on {a:%m/%d/%y}'), (-500, '$' + signed(op))], [(60, 'Deposits and other credits'), (-500, us(si))], [(60, 'Withdrawals and other debits'), (-500, '-' + us(so))], [(60, f'Ending balance on {z:%m/%d/%y}'), (-500, '$' + signed(cl))]]
    for name, part, t in (('Deposits and other credits', ins, si), ('Withdrawals and other debits', outs, so)):
        ls += [[(60, name)], [(60, 'Date'), (150, 'Description'), (-450, 'Amount')]] + [[(60, f'{d:%m/%d}'), (150, w), (-450, us(c))] for d, c, w, _ in part] + [[(60, f'Total {name.lower()}'), (-450, '$' + us(t))]]
    return [ls]


LAYOUTS = ['us_bank', 'uk_bank', 'de_bank', 'ca_bank', 'in_bank', 'us_card', 'uk_card', 'ca_card', 'fr_card', 'au_card', 'two_line_bank', 'paid_bank', 'sections_bank']
