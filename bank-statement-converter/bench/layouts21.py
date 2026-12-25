"""Statements put together from parts drawn one by one: how days, amounts, headings, balances and extra columns are printed. No layout is chosen by hand, so a stop says which part isn't read.
make(seed, 'bank' or 'card') -> {'layout', 'pages', 'rows', 'parts'}. A line is a list of (x, text); a negative x is a right edge."""
import datetime as dt, random
import layouts20 as g
us, eu = g.us, g.eu
DAYS = {'Mar 04': '%b %d', '4 Mar': '%-d %b', '04 Mar 25': '%d %b %y', '03/04': '%m/%d', '03/04/2025': '%m/%d/%Y', '2025-03-04': '%Y-%m-%d', '04 MAR 2025': '%d %b %Y|up', 'Mar 4, 2025': '%b %-d, %Y', '04-Mar-2025': '%d-%b-%Y', 'Tue 4 Mar': '%a %-d %b', '04.03.2025': '%d.%m.%Y', '04Mar': '%d%b'}
FROM = ['Opening balance', 'Beginning balance', 'Previous balance', 'Balance brought forward', 'Balance at start of period', 'Starting balance', 'Balance last statement', 'Opening ledger balance', 'Balance on {a}', 'Your balance on {a}']
TO = ['Closing balance', 'Ending balance', 'New balance', 'Balance carried forward', 'Balance at end of period', 'Balance this statement', 'Closing ledger balance', 'Current balance', 'Balance on {z}', 'Your balance on {z}']
OWED1 = ['Previous balance', 'Opening balance', 'Last statement balance', 'Balance from last statement', 'Balance last month', 'Previous statement balance', 'Amount owing last statement', 'What you owed last time']
OWED2 = ['New balance', 'Closing balance', 'Statement balance', 'Total balance', 'Balance this month', 'New statement balance', 'Amount owing now', 'What you owe now']
WHAT = ['Description', 'Details', 'Transaction', 'Transaction details', 'Particulars', 'Narrative', 'Activity', 'Transaction description', 'Payee', 'Merchant']
OUT, IN = ['Withdrawals', 'Debits', 'Money out', 'Paid out', 'Debit', 'Payments out', 'Withdrawn', 'Subtractions'], ['Deposits', 'Credits', 'Money in', 'Paid in', 'Credit', 'Payments in', 'Deposited', 'Additions']
AMT = ['Amount', 'Amount ($)', 'Amount (USD)', 'Transaction amount', 'Value', 'Amount in USD']
BANKS = ['Juniper Bank', 'First Harbor Credit Union', 'Kestrel Savings', 'Northgate Building Society', 'Two Rivers Bank & Trust']


def day(f, d):
    f, _, up = f.partition('|'); x = d.strftime(f)
    return x.upper() if up else x


def make(seed, kind, fixed=None, seen=None):
    """fixed: {part: its place in the list}, or None to draw. seen: gets how many choices each part has."""
    R = random.Random(seed); P = {}
    def pick(name, of):
        P[name] = R.choice(of)
        if fixed is not None: P[name] = of[fixed.get(name, 0) % len(of)]
        if seen is not None: seen[name] = len(of)
        return P[name]
    st = g.make(seed, 'bank_daily') if kind == 'bank' else g.make(seed, 'card_words')
    days = [dt.date.fromisoformat(d) for d, *_ in st['rows']]
    a = min(days).replace(day=1); z = (a + dt.timedelta(40)).replace(day=1) - dt.timedelta(1)
    rows = sorted(((d, round(v * 100), w) for d, (_, v, w) in zip(days, st['rows'])), key=lambda r: r[0])
    f = DAYS[pick('day', list(DAYS))]
    long = pick('period', ['%B %-d, %Y', '%d %b %Y', '%-d %B %Y', '%m/%d/%Y' if f in ('%m/%d', '%m/%d/%Y') else '%d %B %Y'])
    money = pick('money', ['$', '', '', 'USD '])
    m = (lambda v: money + us(v))
    head = [[(40, pick('bank', BANKS if kind == 'bank' else [b for b in BANKS if 'Savings' not in b]))]]
    if kind == 'card': head.append([(40, pick('card', ['Everyday Visa Card', 'Platinum Mastercard', 'Rewards Credit Card', 'Credit card statement', 'Business Card Statement of Account']))])
    else: head.append([(40, pick('account', ['Checking account statement', 'Statement of account', 'Everyday Account', 'Business Current Account', 'Savings account summary']))])
    n = seed % 9000 + 1000
    head.append([(40, pick('number', ['Account number: XXXX%d', 'Account ending in %d', 'Card number XXXX XXXX XXXX %d' if kind == 'card' else 'Account No. 0044 %d', 'Acct # ****%d']) % n)])
    head.append([(40, pick('span', ['Statement period: %s to %s', '%s - %s', 'From %s to %s', 'Statement dates %s through %s', 'For the period %s to %s']) % (a.strftime(long), z.strftime(long)))])
    due = 0
    if kind == 'bank':
        op = R.randint(50000, 700000); low = bal = op
        for _, v, _ in rows: bal += v; low = min(low, bal)
        op += max(0, 100 - low)
        said = [pick('from', FROM), pick('to', TO)]
    else:
        op = R.randint(300000, 900000); said = [pick('from', OWED1), pick('to', OWED2)]
    k = 1 if kind == 'bank' else -1
    ins, outs = sum(v for _, v, _ in rows if v > 0), -sum(v for _, v, _ in rows if v < 0)
    cl = op + k * (ins - outs)
    fill = lambda x: x.format(a=a.strftime(long), z=z.strftime(long))
    if '{' in said[0]: said[1] = P['to'] = TO[FROM.index(said[0])]
    elif '{' in said[1]: said[1] = P['to'] = 'Closing balance'
    say_in = pick('said in', ['Total credits', 'Total deposits', 'Money in', 'Deposits and credits'] if kind == 'bank' else ['Payments and credits', 'Payments received', 'Payments', 'Total credits']); say_out = pick('said out', ['Total debits', 'Total withdrawals', 'Money out', 'Withdrawals and debits'] if kind == 'bank' else ['Purchases', 'New purchases', 'Purchases and fees', 'New charges'])
    lines = [(fill(said[0]), op), (say_in, ins), (say_out, outs), (fill(said[1]), cl)]
    style = pick('summary', ['lines', 'far', 'table', 'pairs', 'ends', 'none in between'])
    if style == 'table' and max(len(t) for t, _ in lines) > 24: style = P['summary'] = 'lines'      # wouldn't fit side by side
    if style == 'lines': box = [[(40, f'{t} {m(v)}')] for t, v in lines]
    elif style == 'far': box = [[(40, t), (-330, m(v))] for t, v in lines]
    elif style == 'none in between': box = [[(40, t), (-330, m(v))] for t, v in (lines[0], lines[3])]
    elif style == 'pairs': box = [[(40, lines[i][0]), (-280, m(lines[i][1])), (310, lines[i + 1][0]), (-560, m(lines[i + 1][1]))] for i in (0, 2)]
    elif style == 'table': box = [[(-160 - 133 * i, t) for i, (t, _) in enumerate(lines)], [(-160 - 133 * i, m(v)) for i, (_, v) in enumerate(lines)]]
    else: box = [[(40, lines[0][0]), (-560, m(op))]]
    extra = pick('extra', ['', '', '', 'type', 'ref', 'two days', 'branch'])
    ways = pick('way', (['two columns', 'two columns', 'minus', 'minus behind', 'brackets', 'dr cr'] if kind == 'bank' else ['cr behind', 'minus', 'minus behind', 'brackets', 'two columns']))
    run = kind == 'bank' and pick('running', [True, True, False])
    x0 = 40; cols = [(x0, pick('date', ['Date', 'Date', 'Trans date', 'Posted']) if extra != 'two days' else 'Trans date')]; at = 135
    if extra == 'two days': cols.append((125, 'Post date')); at = 215
    if extra in ('type', 'ref', 'branch'): cols.append((at, {'type': 'Type', 'ref': 'Ref no.', 'branch': 'Branch'}[extra])); at += 55
    cols.append((at, pick('what', WHAT)))
    if ways == 'two columns':
        i = OUT.index(pick('two', OUT))
        first, second = (OUT[i], IN[i])
        if kind == 'card': first, second = pick('two on a card', [('Charges', 'Payments'), ('Debits', 'Credits'), ('Purchases', 'Payments and credits')])
        cols += [(-400 if kind == 'bank' else -345, first), (-480, second)]
    else: cols.append((-470, pick('amount', AMT)))
    if run: cols.append((-560, pick('bal', ['Balance', 'Running balance', 'Balance ($)', 'Ledger balance'])))
    def amount(v):
        c = v if kind == 'bank' else v      # money in > 0
        neg = c < 0 if kind == 'bank' else c > 0
        t = us(c)
        if ways == 'two columns': return [((-400 if kind == 'bank' else -345) if c < 0 else -480, t)]
        if ways == 'cr behind': return [(-470, t + (' CR' if neg else ''))]
        if ways == 'dr cr': return [(-470, t + (' DR' if neg else ' CR'))]
        return [(-470, {'minus': '-' + t, 'minus behind': t + '-', 'brackets': f'({t})'}[ways] if neg else t)]
    table, bal = [], op
    for d, v, w in rows:
        bal += v
        l = [(x0, day(f, d))]
        if extra == 'two days': l.append((125, day(f, min(z, d + dt.timedelta(1)))))
        if extra == 'type': l.append((135, R.choice(['DEP', 'CR', 'BGC']) if v > 0 else R.choice(['POS', 'DD', 'VIS'])))
        if extra == 'ref': l.append((135, str(R.randint(100000, 999999))))
        if extra == 'branch': l.append((135, str(R.randint(100, 999))))
        l.append((at, w)); l += amount(v)
        if run: l.append((-560, us(bal)))
        table.append(l)
    if style == 'ends':
        table.append([(at, lines[3][0]), (-560 if run or kind == 'card' else -470, us(cl) if run else m(cl))])
    pages, per = [], R.choice([22, 26, 30])
    parts = [table[i:i + per] for i in range(0, len(table), per)]
    foot = pick('foot', ['Page %d of %d', 'Page %d', '%d/%d', 'Member FDIC   Page %d of %d'])
    for i, part in enumerate(parts):
        pages.append((head + box if not i else [head[0]]) + ([[(40, pick('title', ['Transactions', 'Account activity', 'Transaction history', 'Your transactions', 'Activity details']))]] if not i and pick('titled', [False, True, True]) else []) + [cols] + part + [[(40, foot % ((i + 1, len(parts)) if foot.count('%d') == 2 else i + 1))]])
    return dict(layout=kind, pages=pages, parts=P, rows=[(d.isoformat(), v / 100, w) for d, v, w in rows])


LAYOUTS = ['bank', 'card']
