"""Statements in the shapes that the third buyer's test of 25 December 2026 failed on, and their relatives, drawn at random.
make(seed, kind) -> {'layout', 'pages', 'rows'}. A line is a list of (x, text); a negative x is a right edge."""
import datetime as dt, random
import layouts19 as g
us, SHOPS, PAY = g.us, g.SHOPS, g.PAY
eu = lambda v: us(v).translate(str.maketrans(',.', '.,'))
MONEY_IN = ['PAYROLL ACME WIDGETS', 'MOBILE DEPOSIT', 'INTEREST PAID', 'TRANSFER FROM SAVINGS 7741', 'DIRECT DEPOSIT ORBIT LLC']


def make(seed, kind):
    if kind.startswith('card'):
        st = random.Random(seed)
        return {**g.make(seed, 'spent_uk'), 'layout': kind, 'pages': None} | _card(seed, kind)
    R = random.Random(seed)
    y, mo, n = R.choice([2024, 2025, 2026]), R.randint(1, 12), R.randint(6, 40)
    a = dt.date(y, mo, 1); z = (a + dt.timedelta(40)).replace(day=1) - dt.timedelta(1)
    bal = op = R.randint(50000, 700000); rows = []
    for d in sorted(R.randint(1, z.day) for _ in range(n)):
        v, w = -R.randint(100, 45000), R.choice(SHOPS)
        if R.random() < .25 or bal + v < 0: v, w = R.randint(5000, 250000), R.choice(MONEY_IN)
        bal += v; rows.append((a.replace(day=d), v, w, bal))
    pages = globals()[kind](R, rows, dict(a=a, z=z, op=op, cl=bal))
    return dict(layout=kind, pages=pages, rows=[(d.isoformat(), v / 100, w) for d, v, w, _ in rows])


def _card(seed, kind):
    got = {}
    def grab(R, rows, ins, outs, c):
        got['p'] = globals()[kind](R, rows, ins, outs, c); return got['p']
    g.caught = grab
    st = g.make(seed, 'caught')
    return dict(pages=st['pages'], rows=st['rows'])


def split(head, cols, lines, k=26):
    out = []
    for i in range(0, len(lines), k):
        out.append((head if not i else []) + [cols] + lines[i:i + k] + [[(40, f'Page {i // k + 1} of {(len(lines) - 1) // k + 1}')]])
    return out


def bank_weekday(R, rows, c):
    f = R.choice([lambda d: f'{d:%a} {d.day} {d:%b}', lambda d: f'{d:%a} {d.day:02d} {d:%b}', lambda d: f'{d:%A} {d.day} {d:%b}', lambda d: f'{d:%a}, {d.day} {d:%b} {d.year}'])
    head = [[(40, 'Kauri Bank')], [(40, 'Account ending 7237')], [(40, f"{c['a']:%-d %B %Y} to {c['z']:%-d %B %Y}")], [(40, f"Opening balance ${us(c['op'])}")], [(40, f"Closing balance ${us(c['cl'])}")]]
    return split(head, [(40, 'Date'), (150, 'Particulars'), (-410, 'Withdrawals'), (-480, 'Deposits'), (-560, 'Balance')],
                 [[(40, f(d)), (150, w), (-410 if v < 0 else -480, us(abs(v))), (-560, us(b))] for d, v, w, b in rows])


def bank_dutch(R, rows, c):
    a, b_ = R.choice([('Beginsaldo', 'Eindsaldo'), ('Vorig saldo', 'Nieuw saldo'), ('Oud saldo', 'Nieuw saldo'), ('Begin saldo', 'Eind saldo')])
    head = [[(40, 'Polderbank N.V.')], [(40, 'Rekeningafschrift')], [(40, 'Rekening NL00 POLD 0000 003164')], [(40, f"Periode {c['a']:%d-%m-%Y} t/m {c['z']:%d-%m-%Y}")], [(40, f"{a} € {eu(c['op'])}")], [(40, f"{b_} € {eu(c['cl'])}")]]
    return split(head, [(40, 'Datum'), (150, 'Omschrijving'), (380, R.choice(['Af/Bij', 'Bij/Af'])), (-490, 'Bedrag (EUR)'), (-560, 'Saldo')],
                 [[(40, f'{d:%d-%m-%Y}'), (150, w), (380, 'Af' if v < 0 else 'Bij'), (-490, eu(abs(v))), (-560, eu(b))] for d, v, w, b in rows])


def bank_euro(R, rows, c):
    head = [[(40, 'Banco Ribera Norte')], [(40, 'Extracto de cuenta corriente')], [(40, 'Cuenta terminada en 7054')], [(40, f"Periodo del {c['a']:%d/%m/%Y} al {c['z']:%d/%m/%Y}")], [(40, f"Saldo inicial {eu(c['op'])} €")], [(40, f"Saldo final {eu(c['cl'])} €")]]
    return split(head, [(40, 'Fecha'), (115, 'Fecha valor'), (196, 'Concepto'), (-500, 'Importe'), (-570, 'Saldo')],
                 [[(40, f'{d:%d/%m/%Y}'), (115, f'{d:%d/%m/%Y}'), (196, w), (-500, ('-' if v < 0 else '') + eu(abs(v)) + ' €'), (-570, eu(b) + ' €')] for d, v, w, b in rows])


def bank_daily(R, rows, c):
    ins, outs = [r for r in rows if r[1] > 0], [r for r in rows if r[1] < 0]
    ls = [[(40, 'Copperline Savings')], [(40, 'Checking account ending in 3106')], [(40, f"{c['a']:%B} 1, {c['a'].year} through {c['z']:%B} {c['z'].day}, {c['z'].year}")], [(40, f"Beginning Balance ${us(c['op'])}")],
          [(40, f"Deposits and Additions {us(sum(r[1] for r in ins))}")], [(40, f"Electronic Withdrawals -{us(-sum(r[1] for r in outs))}")], [(40, f"Ending Balance ${us(c['cl'])}")]]
    for name, part in (('Deposits and Additions', ins), ('Electronic Withdrawals', outs)):
        if part:
            ls += [[(40, name)], [(40, 'Date'), (150, 'Description'), (-500, 'Amount')]] + [[(40, f'{d:%m/%d}'), (150, w), (-500, us(abs(v)))] for d, v, w, _ in part] + [[(40, f'Total {name} ${us(abs(sum(r[1] for r in part)))}')]]
    days = sorted({d: b for d, _, _, b in rows}.items()); k = R.randint(1, len(days))
    table = lambda part: [[(40, 'Date'), (-300, 'Amount')]] + [[(40, f'{d:%m/%d}'), (-300, us(b))] for d, b in part]
    return [ls + [[(40, 'Daily Ending Balance')]] + table(days[:k]) + [[(40, 'Page 1 of 2')]], (table(days[k:]) if days[k:] else []) + [[(40, 'Page 2 of 2')]]]


FIRST = ['Previous total balance', 'Last statement', 'Balance from last statement', 'Amount at last statement', 'Old total', 'Opening position', 'Prior month total', 'Previous balance', 'Starting amount']
LAST = ['Total balance', 'New total', 'Closing position', 'Amount now', 'Balance now', 'New balance', 'Total account balance', 'Final amount', 'Current total']


def card_words(R, rows, ins, outs, c):
    """The summary in words that no list holds; the sums name the balances."""
    ls = [[(40, 'Maple Crown Mastercard')], [(40, 'Card number XXXX XXXX XXXX 5387')], [(40, f"Statement period {c['a']:%b}. 1, {c['a'].year} - {c['z']:%b}. {c['z'].day}, {c['z'].year}")], [(40, f"{R.choice(FIRST)} ${us(c['op'])}")],
          [(40, f"{R.choice(['Payments and credits', 'Total payments and credits', 'Payments', 'Payments received'])} {R.choice(['-', ''])}${us(c['si'])}")], [(40, f"{R.choice(['Purchases and other charges', 'Total charges', 'New purchases', 'Purchases'])} ${us(c['so'])}")],
          [(40, f"{R.choice(LAST)} ${us(c['cl'])}")]]
    return split(ls, [(40, 'Trans date'), (120, 'Posting date'), (210, 'Description'), (-560, 'Amount ($)')],
                 [[(40, f'{d:%b}. {d.day}'), (120, f'{d + dt.timedelta(1):%b}. {(d + dt.timedelta(1)).day}'), (210, w), (-560, us(v) + (' CR' if v > 0 else ''))] for d, v, w in rows], 34)


def card_bonus(R, rows, ins, outs, c):
    """A column with what the purchase earned."""
    name, say = R.choice([('Daily Cash', lambda v: f'{R.choice([1, 2, 3])}% ${us(v // 100 + 1)}'), ('Cash back', lambda v: f'${us(v // 100 + 1)}'), ('Points', lambda v: f'{v // 100 + 1}')])
    ls = [[(40, 'Titan Card statement')], [(40, 'Card ending 4558')], [(40, f"{c['a']:%b %d, %Y} — {c['z']:%b %d, %Y}")], [(40, f"{R.choice(FIRST)} ${us(c['op'])}")], [(40, f"Total payments and credits ${us(c['si'])}")], [(40, f"Total charges ${us(c['so'])}")], [(40, f"{R.choice(LAST)} ${us(c['cl'])}")]]
    ls += [[(40, 'Payments')], [(40, 'Date'), (150, 'Description'), (-560, 'Amount')]] + [[(40, f'{d:%b %d, %Y}'), (150, w), (-560, '-$' + us(v))] for d, v, w in ins] + [[(40, f"Total payments for this period -${us(c['si'])}")]]
    ls += [[(40, 'Transactions')], [(40, 'Date'), (150, 'Description'), (-460, name), (-560, 'Amount')]] + [[(40, f'{d:%b %d, %Y}'), (150, w), (-460, say(-v)), (-560, '$' + us(v))] for d, v, w in outs]
    return [ls + [[(40, f"Total charges for this period ${us(c['so'])}")]]]


def card_german(R, rows, ins, outs, c):
    a, b = R.choice([('Saldo letzte Abrechnung', 'Neuer Saldo'), ('Alter Saldo', 'Neuer Saldo'), ('Letzter Saldo', 'Neuer Gesamtsaldo')])
    ls = [[(40, 'Halle Kreditkarte')], [(40, 'Kreditkartenabrechnung')], [(40, 'Kartennummer XXXX XXXX XXXX 5835')], [(40, f"Abrechnungszeitraum {c['a']:%d.%m.%Y} - {c['z']:%d.%m.%Y}")], [(40, f"{a} {eu(c['op'])}- EUR")], [(40, f"{b} {eu(c['cl'])}- EUR")]]
    return split(ls, [(40, 'Belegdatum'), (130, 'Buchungsdatum'), (230, 'Verwendungszweck'), (-560, 'Betrag in EUR')],
                 [[(40, f'{d:%d.%m.%y}'), (130, f'{d + dt.timedelta(1):%d.%m.%y}'), (230, w), (-560, eu(abs(v)) + ('+' if v > 0 else '-'))] for d, v, w in rows], 34)


def card_trap(R, rows, ins, outs, c):
    """Words that lie or say nothing: the later balance first, or none of the two named. A stop is fine here, a silent error is not."""
    a, b = R.choice([('Amount', 'Sum'), ('Figure A', 'Figure B'), ('Total one', 'Total two'), ('Balance', 'Balance'), ('Old total', 'Total'), ('Total', 'New total')])
    two = [[(40, f"{a} ${us(c['op'])}")], [(40, f"{b} ${us(c['cl'])}")]]
    if R.random() < .5: two.reverse()
    show = R.choice([lambda v: us(abs(v)), lambda v: ('-' if v > 0 else '') + us(abs(v)), lambda v: ('-' if v < 0 else '') + us(abs(v))])
    ls = [[(40, R.choice(['Harbour Card', 'Harbour Statement', 'Harbour Mastercard']))], [(40, 'Number ending 4558')], [(40, f"{c['a']:%b %d, %Y} - {c['z']:%b %d, %Y}")]] + two[:1] + ([[(40, f"Paid ${us(c['si'])}")], [(40, f"Spent ${us(c['so'])}")]] if R.random() < .5 else []) + two[1:]
    return split(ls, [(40, 'Date'), (150, 'Description'), (-560, 'Amount')], [[(40, f'{d:%b %d}'), (150, w), (-560, show(v))] for d, v, w in rows], 34)


LAYOUTS = ['bank_weekday', 'bank_dutch', 'bank_euro', 'bank_daily', 'card_words', 'card_bonus', 'card_german', 'card_trap']
