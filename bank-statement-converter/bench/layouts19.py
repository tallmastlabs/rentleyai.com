"""Card statements in the shapes that the second buyer's test of 25 December 2026 failed on, and their relatives, drawn at random.
make(seed, kind) -> {'layout', 'pages', 'rows'}. A line is a list of (x, text); a negative x is a right edge."""
import datetime as dt, random
import layouts18 as g
SHOPS = ["TOTAL FITNESS CLUB", "Otter Creek Cafe REF 690367", "MAY'S FLOWER SHOP", "CITY OF MARLOW WATER", "A&B Dry Cleaners", "MARCH HARE TOYS", "PAYMENT PLAZA KIOSK", "ZED'S PIZZA #114", "1ST AVENUE DELI # 101980",
         "Credit Lane Shoes", "THE BALANCE YOGA STUDIO", "Opening Night Theater", "Purchase Point Outlet", "Quick Lube 24", "Interest Books", "Pine Valley Market ID 263420", "New Charges Gym"]
PAY = ['PAYMENT THANK YOU', 'AUTOPAY PAYMENT - THANK YOU', 'ONLINE PAYMENT, THANK YOU']
us = g.us


def make(seed, kind):
    R = random.Random(seed)
    y, mo, n = R.choice([2024, 2025, 2026]), R.randint(1, 12), R.randint(5, 26)
    a = dt.date(y, mo, 1); z = (a + dt.timedelta(40)).replace(day=1) - dt.timedelta(1)
    op, rows = R.randint(50000, 700000), []
    for d in sorted(R.randint(1, z.day - 1) for _ in range(n)):
        rows.append([a.replace(day=d), -R.choice([R.randint(100, 9999), R.randint(1000, 45000), 5000 * R.randint(1, 5)]), R.choice(SHOPS)])
    for k in range(R.randint(1, 3)):
        w = R.choice(PAY) if not k or R.random() < .3 else 'RETURN ' + R.choice(SHOPS)
        rows[R.randrange(n)][1:] = [R.randint(500, op // 3), w]
    if all(r[1] > 0 for r in rows): rows.append([rows[-1][0], -4321, 'A&B Dry Cleaners'])
    if all(r[1] < 0 for r in rows): rows[0][1:] = [12345, PAY[0]]
    ins, outs = [r for r in rows if r[1] > 0], [r for r in rows if r[1] < 0]
    c = dict(a=a, z=z, op=op, cl=op - sum(r[1] for r in rows), si=sum(r[1] for r in ins), so=-sum(r[1] for r in outs))
    return dict(layout=kind, pages=globals()[kind](R, rows, ins, outs, c), rows=[(d.isoformat(), v / 100, w) for d, v, w in rows])


def spent_uk(R, rows, ins, outs, c):
    """Purchases plain, payments 'CR', the total for purchases under another name."""
    spent = R.choice(['New spending', 'Spending', 'New transactions', 'New charges', 'Total spending', 'New purchases', 'Your spending', 'Card spending'])
    two = R.random() < .6
    ls = [[(40, 'Kestrel Bank Credit Card')], [(40, 'Card number 5434 00XX XXXX 2713')], [(40, f"Statement date {c['z']:%d %b %Y}")], [(40, f"Previous Balance £{us(c['op'])}")], [(40, f"{R.choice(['Payments and credits', 'Payments', 'Payments received'])} £{us(c['si'])}")],
          [(40, f"{spent} £{us(c['so'])}")], [(40, f"New Balance £{us(c['cl'])}")], [(40, 'Credit limit £9,000.00')]]
    ls += [[(40, 'Received By Us'), (140, 'Transaction Date'), (260, 'Details'), (-560, 'Amount')] if two else [(40, 'Date'), (260, 'Details'), (-560, 'Amount')]]
    for d, v, w in rows:
        ls.append([(40, f'{d + dt.timedelta(1):%d %b %y}'), (140, f'{d:%d %b %y}'), (260, w), (-560, us(v) + ('CR' if v > 0 else ''))] if two else [(40, f'{d:%d %b %y}'), (260, w), (-560, us(v) + (' CR' if v > 0 else ''))])
    return [ls + [[(40, 'Page 1 of 1')]]]


def starred(R, rows, ins, outs, c):
    """A mark behind the date, with or without a note that says what it means."""
    m = R.choice(['*', '†', '*', '‡'])
    ls = [[(40, 'Blue Ledger Card')], [(40, f"Closing Date {c['z']:%m/%d/%y}")], [(40, f"Previous Balance ${us(c['op'])}")], [(40, f"Payments/Credits -${us(c['si'])}")], [(40, f"New Charges +${us(c['so'])}")], [(40, 'Fees +$0.00')], [(40, f"New Balance ${us(c['cl'])}")]]
    ls += [[(40, 'Payments and Credits')], [(45, 'Date'), (180, 'Description'), (-560, 'Amount')]] + [[(45, f'{d:%m/%d/%y}{m}'), (180, w), (-560, '-$' + us(v))] for d, v, w in ins]
    ls += [[(40, 'New Charges')], [(40, f"Total New Charges ${us(c['so'])}")], [(45, 'Date'), (180, 'Description'), (-560, 'Amount')]] + [[(45, f'{d:%m/%d/%y}' + (m if R.random() < .15 else '')), (180, w), (-560, '$' + us(v))] for d, v, w in outs]
    return [ls + R.choice([[], [[(40, f'{m} Indicates posting date')]]])]


def two_days(R, rows, ins, outs, c):
    """'Trans Date  Post Date', in tables whose columns stand in different places."""
    post = R.choice(['Post Date', 'Posting Date', 'Date Posted', 'Posted Date', 'Process Date'])
    f = R.choice([lambda d: f'{d:%b} {d.day}', lambda d: f'{d:%m/%d}', lambda d: f'{d.day} {d:%b}'])
    ls = [[(40, 'Venture Rewards Card')], [(40, 'Credit card ending in 9644')], [(40, f"{c['a']:%b} {c['a'].day}, {c['a'].year} - {c['z']:%b} {c['z'].day}, {c['z'].year}")], [(40, f"Previous Balance ${us(c['op'])}")], [(40, f"Payments - ${us(c['si'])}")], [(40, f"Transactions + ${us(c['so'])}")], [(40, f"New Balance = ${us(c['cl'])}")]]
    for name, part, x in (('Payments, Credits and Adjustments', ins, 141), ('Transactions', outs, R.choice([141, 154, 170]))):
        ls += [[(40, name)], [(40, 'Trans Date'), (x, post), (x + 95, 'Description'), (-570, 'Amount')]] + [[(40, f(d)), (x, f(d + dt.timedelta(1))), (x + 95, w), (-570, ('- $' if v > 0 else '$') + us(v))] for d, v, w in part]
    return [ls + [[(40, f"Total Transactions for This Period ${us(c['so'])}")]]]


def parted(R, rows, ins, outs, c):
    """Headings of the parts stand over the descriptions, inside one table."""
    x = 180
    ls = [[(40, 'Freedom card')], [(40, 'Account number: XXXX XXXX XXXX 6002')], [(40, 'ACCOUNT SUMMARY')], [(40, f"Previous Balance ${us(c['op'])}")], [(40, f"Payment, Credits -${us(c['si'])}")], [(40, f"Purchases +${us(c['so'])}")], [(40, 'Fees Charged $0.00')], [(40, f"New Balance ${us(c['cl'])}")], [(40, f"Opening/Closing Date {c['a']:%m/%d/%y} - {c['z']:%m/%d/%y}")]]
    ls += [[(40, 'Date of Transaction'), (x, 'Merchant Name or Transaction Description'), (-560, '$ Amount')], [(x, 'PAYMENTS AND OTHER CREDITS')]]
    ls += [[(40, f'{d:%m/%d}'), (x, w), (-560, '-' + us(v))] for d, v, w in ins] + [[(x, R.choice(['PURCHASE', 'PURCHASES', 'PURCHASES AND ADJUSTMENTS']))]] + [[(40, f'{d:%m/%d}'), (x, w), (-560, us(v))] for d, v, w in outs]
    return [ls + [[(40, f"{c['z'].year} Totals Year-to-Date")], [(40, f"Total fees charged in {c['z'].year} $0.00")], [(40, 'Page 1 of 1')]]]


def stroke(R, rows, ins, outs, c):
    """'Oct 05 / Oct 06 SHOP': two dates with a stroke between them."""
    ls = [[(60, 'Maple Card Services')], [(60, 'Card Statement')], [(60, 'Card ****9099')], [(60, f"Period {c['a']:%b %d %Y} – {c['z']:%b %d %Y}")], [(60, f"Previous amount owed ${us(c['op'])}")], [(60, f"New amount owed ${us(c['cl'])}")]]
    half = len(outs) // 2
    for name, part in (('Payments', ins), ('Travel', outs[:half]), ('Dining', outs[half:])):
        if not part: continue
        ls += [[(60, name)]]
        for d, v, w in part:
            ls += [[(65, f'{d:%b %d} / {d + dt.timedelta(R.randint(0, 1)):%b %d} {w}')], [(65, f'Ref. {R.randint(100000, 999999)} ' + us(v) + (' CR' if v > 0 else ''))]]
        ls += [[(60, f'Total {name} ' + us(sum(r[1] for r in part)) + (' CR' if part is ins else ''))]]
    return [ls]


LAYOUTS = ['spent_uk', 'starred', 'two_days', 'parted', 'stroke']
