"""The thirteenth outside review: every statement it saw go wrong, relatives of each, and ordinary ones beside them that must be saved without a question.
Everything here is invented. Usage: python3 thirteenth.py. Exit code 1 when one is wrong and silent, or stopped for nothing."""
import ninth, twelfth
from ninth import ask, either, judge, plain, row
from eleventh import TWO, part, two_right
from twelfth import cu, rep, share, st4
ninth.C.clear(); TWO.clear()
US = '\nCurrency: USD'
CH = 'Checking Account 33445566' + US
CLOSE = {'ZAR': 'ZAR', 'EUR': 'EUR', 'SEK': 'SEK', 'USD': 'USD'}


def right(x, w):
    return f'{x:>{w}}'
def dc(d, t, a='', b='', bal=None):       # description from 13, money out ends at 63, money in at 74, balance at 90
    return (f'{d:<13}{t:<36}' + right(a, 14) + right(b, 12) + (right(bal, 16) if bal is not None else '')).rstrip()


# 01, 05 thousands set apart with a space
def sp(v, s=' ', dec='.'):
    x = f'{abs(v):,.2f}'
    return x.replace('.', '#').replace(',', s).replace('#', dec)
MIX = {'pair': (500, (-40, -1235, 1235, 125)), 'one': (2500, (-1235,)), 'large': (9500, (-40, -1235, 1099.5, 125)), 'zero': (9500, (-40, -1000, 1000, 125)), 'ten': (19500, (-40, -12635, 12565, 125)), 'flex': (9500, (-40, -1045.66, 1075.66, 125)),
       'hundred': (900500, (-40, -123456.78, 100000, 125)), 'million': (5000500, (-40, -1234567.89, 1000000, 125)), 'cents': (9500, (-1000.05, 1000.05)), 'only in': (500, (1000, 2500.5)), 'low': (9500, (-1002, 1003.5, -40))}
NAMES = ('RED BOOKS', 'BAY HOTEL', 'BAY HOTEL REFUND', 'CASH DEPOSIT')
for tag, (o, vs) in MIX.items():
    c = o + sum(vs)
    for heads in (('Debited', 'Credited'), ('Debit', 'Credit'), ('Money out', 'Money in'), ('Taken', 'Given'), ('Withdrawals', 'Deposits')):
        for cur in ('ZAR', 'EUR', 'SEK'):
            for grouped in (True, False):         # the balances printed the same way, or without any space
                for dec in ('.', ','):
                    f = lambda v: sp(v, ' ', dec)
                    g = f if grouped else lambda v: sp(v, '', dec)
                    lines = [dc(f'{16 + k}/03/2026', NAMES[k], f(v) if v < 0 else '', f(v) if v > 0 else '') for k, v in enumerate(vs)]
                    t = f'Current Account 33445566\nCurrency: {cur}\nOpening Balance {g(o)}\n' + dc('Date', 'Description', *heads) + '\n' + '\n'.join(lines) + f'\nClosing Balance {g(c)}\n'
                    either(f'spaces {tag} {heads[0]} {cur} {grouped} {dec}', t, [float(v) for v in vs], '5566', cur)
    for form in ('-{}', '- {}', '{}-', '({})'):
        for bal in (False, True):
            run, lines = o, []
            for k, v in enumerate(vs):
                run += v
                lines.append(f"{16 + k}/03/2026   {NAMES[k]:<36}{(form.format(sp(v)) if v < 0 else sp(v)):>16}" + (f'{sp(run):>18}' if bal else ''))
            t = f"Current Account 33445566\nCurrency: ZAR\nOpening Balance {sp(o)}\n{'Date':<13}{'Description':<36}{'Amount':>16}" + (f"{'Balance':>18}" if bal else '') + '\n' + '\n'.join(lines) + f'\nClosing Balance {sp(c)}\n'
            either(f'spaces, one column {tag} {form} {bal}', t, [float(v) for v in vs], '5566', 'ZAR')
    run, lines = o, []
    for k, v in enumerate(vs):
        run += v
        lines.append(dc(f'{16 + k}/03/2026', NAMES[k] + (' 12' if k == 1 else ''), sp(v) if v < 0 else '', sp(v) if v > 0 else '', sp(run)))
    either(f'spaces, balances too {tag}', f'Current Account 33445566\nCurrency: ZAR\nOpening Balance {sp(o)}\n' + dc('Date', 'Description', 'Debited', 'Credited', 'Balance') + '\n' + '\n'.join(lines) + f'\nClosing Balance {sp(c)}\n', [float(v) for v in vs], '5566', 'ZAR')
for t, v in (('STORE 1', '235.00'), ('STORE 12', '635.00'), ('SHOP NO 1', '100.00'), ('CHECK 101', '250.00'), ('GATE 7', '45.66')):           # a number that ends a name is no thousand
    plain(f'no thousand {t}', f'{CH}\nOpening Balance 9,500.00\n' + dc('Date', 'Description', 'Debit', 'Credit') + '\n' + dc('03/16/2026', t, v) + '\n' + dc('03/18/2026', 'CASH DEPOSIT', '', '1,125.00') + f'\nClosing Balance {9500 - float(v) + 1125:,.2f}\n', [-float(v), 1125.0], '5566', 'USD')

# 02 the sort code beside the account number, whichever comes first
def one(head, d='16/03/2026', cur='GBP', o='1000.00', c='980.00'):
    return f"{head}\nCurrency: {cur}\nOpening Balance {o}\n{'Date':<14}{'Description':<40}Amount\n{d:<14}{'FERN BOOKS':<40}-20.00\nClosing Balance {c}\n"
for code in ('40-12-34', '20-00-07', '09-01-28', '40 12 34', '401234'):
    for gap in range(1, 14, 2):
        s = ' ' * gap
        for h in (f'Current Account            Sort Code\nAccount Number: 55662211{s}{code}', f'Account Number: 55662211{s}Sort Code: {code}', f'Sort Code: {code}{s}Account Number: 55662211', f"Sort Code    Account Number\n{code}{s}55662211", f'Account Number   Sort Code\n55662211{s}{code}', f'Account 55662211{s}{code}', f'Account Number: 5566 2211{s}{code}', f'Current Account\nA/C No 55662211{s}S/C {code}', f'Account No. 55662211{s}({code})'):
            either(f'sort code beside {h!r}', one(h), [-20.0], '2211', 'GBP')

# 03 the days of rows, beside numbers of any length
for ref in ('12345678', '1234567', '123456', '123456789', '55662211', '12345678 A'):
    for d1, d2, want in (('14-03-26', '16-03-26', ('2026-03-14', '2026-03-16')), ('14/03/26', '16/03/26', ('2026-03-14', '2026-03-16')), ('02-03-26', '05-03-26', ('2026-03-02', '2026-03-05')), ('14-03-26', '26-03-26', ('2026-03-14', '2026-03-26'))):
        for hd in ('Reference', 'Ref', 'Cheque No', 'Transaction No'):
            for below in (True, False):
                r = lambda d, n, s, a: (f"{d:<14}{n}\n{'':<29}{s:<23}{a}" if below else f'{d:<14}{n:<15}{s:<23}{a}')
                for sc in ('', 'Sort Code 40-12-34\n'):
                    ninth.C[f'reference {ref} {d1} {hd} {below} {bool(sc)}'] = ([f"Current Account (GBP)\n{sc}March 2026 Statement\nOpening Balance 1000.00\n{'Date':<14}{hd:<15}{'Description':<23}Amount\n" + r(d1, '12345', 'LAKE FARM', '-20.00') + '\n' + r(d2, ref, 'FERN GATE', '-30.00') + '\nClosing Balance 950.00\n'], want)

# 04 banks whose names share words
NO = 'Account Number 44872211\n'
for a, b in (('NORTH VALLEY CREDIT UNION', 'SOUTH VALLEY CREDIT UNION'), ('First Valley Bank', 'Valley National Bank'), ('BANK OF NORTH FEN', 'BANK OF SOUTH FEN'), ('Green River Bank', 'Green Lake Bank'), ('PEOPLES TRUST BANK', 'PEOPLES SAVINGS BANK OF FEN'), ('Harbor Credit Union', 'Harbor Community Credit Union'), ('FIRST FEN BANK', 'FEN BANK'), ('Community First Credit Union', 'First Community Credit Union'), ('NORTH VALLEY CREDIT UNION', 'NORTH VALLEY BANK'), ('Fen County FCU', 'Fen City FCU')):
    for n1, n2 in ((NO, ''), ('', NO), (NO.replace('4487', 'XXXX'), ''), (NO, NO.replace('4487', 'XXXX'))):
        ninth.C[f'like names {a}|{b}|{n1!r}{n2!r}'] = ([cu(a + '\n', '', n1, '25.00', '03/16/2026', 'TRANSFER TO CHECKING', '-20.00', '5.00'), cu(b + '\n', '', n2, '5.00', '03/18/2026', 'CASH DEPOSIT', '120.00', '125.00')], 'apart')
for a, b in (('FOX RIVER BANK', 'Fox River Bank'), ('FOX RIVER BANK', 'Fox River Bank, N.A.'), ('Fox River Bank', 'Fox River Bank')):
    ninth.C[f'one bank {a}|{b}'] = ([cu(a + '\n', '', NO, '25.00', '03/16/2026', 'TRANSFER TO CHECKING', '-20.00', '5.00'), cu(b + '\n', '', NO, '5.00', '03/18/2026', 'CASH DEPOSIT', '120.00', '125.00')], 'joined')

# 06 rows named like a heading or a total, or not named at all
def four(a, b, d='', v='20.00', bals=True, no=('40.00', '460.00', '440.00', '460.00', '585.00')):
    w = 440 if v == '20.00' else 460 - float(v)
    B = lambda x: x if bals else None
    return f'{CH}\nOpening Balance 500.00\n' + '\n'.join((dc('Date', 'Description', 'Debited', 'Credited', B('Balance')), dc('03/16/2026', 'ATM CASH REF 551', '40.00', '', B('460.00')), dc(d, a, v, '', B(f'{w:.2f}')), dc(d, b, '', v, B('460.00')), dc('03/18/2026', 'CASH DEPOSIT', '', '125.00', B('585.00')))) + '\nClosing Balance 585.00\n'
for a, b in (('NEW BALANCE', 'NEW BALANCE REFUND'), ('NEW BALANCE', 'NEW BALANCE'), ('TOTAL 6023', 'TOTAL 6023 REVERSAL'), ('TOTAL WINE', 'TOTAL WINE REFUND'), ('---', '---'), ('--', '--'), ('...', '...'), ('*', '*'), ('', ''), ('N/A', 'N/A'), ('BALANCE GYM', 'BALANCE GYM REFUND'), ('TOTAL', 'TOTAL'), ('SUBTOTAL', 'SUBTOTAL'), ('OPENING BALANCE', 'OPENING BALANCE'), ('BALANCE FORWARD', 'BALANCE FORWARD'), ('PAGE 2', 'PAGE 2'), ('DATE NIGHT', 'DATE NIGHT REFUND'), ('TOTAL FITNESS', 'TOTAL FITNESS'), ('NEW BALANCE 0231', 'NEW BALANCE 0231 RETURN'), ('123', '123'), ('______', '______'), ('BROUGHT FORWARD', 'CARRIED FORWARD'), ('ENDING BALANCE', 'ENDING BALANCE'), ('Total fees', 'Total fees')):
    for d in ('', '03/16/2026'):
        for v in ('20.00', '61.35'):
            for bals in (True, False):
                either(f'named like a total {a} {d} {v} {bals}', four(a, b, d, v, bals), [-40.0, -float(v), float(v), 125.0], '5566', 'USD')

# 07 other signs for the point and the thousand
for s in ('·', '•', '‧', '∙', '˙', '⋅', "'", '’', '٫', ':', '_', '‚', '․', '。'):
    for x in (f'1,234{s}56', f'34{s}56', f'1234{s}56', f'1{s}234.56', f'12{s}345.67'):
        for cur, sym in (('GBP', ''), ('GBP', '£')):
            L = lambda d, t, a: f'{d:<13}{t:<44}{a:>16}'
            t = f"Current Account 33445566\nCurrency: {cur}\nOpening Balance {sym}500.00\n" + '\n'.join((L('Date', 'Description', 'Amount'), L('16/03/2026', 'RED BOOKS', '-40.00'), L('16/03/2026', 'BAY HOTEL', '-' + sym + x), L('16/03/2026', 'BAY HOTEL REFUND', sym + x), L('18/03/2026', 'CASH DEPOSIT', '125.00'))) + f'\nClosing Balance {sym}585.00\n'
            v = float(''.join(ch for ch in x if ch.isdigit())) / 100
            either(f'odd point {x!r} {sym}', t, [-40.0, -v, v, 125.0], '5566', cur)

# 08, 09 what stands, or doesn't, in the column that says a row is posted: also when the headings come again, or on another page
def two_parts(col, a, b, end='', glue='\f', again=True, bal='Balance', top=True, w=(24, 12, 12, 21)):
    h = row('Date', 'Description', col, 'Amount', bal, w=w)
    H = CH + '\n' if top else ''
    return f'{CH}\nOpening Balance 500.00\n{h}\n' + row('03/16/2026', 'ATM WITHDRAWAL', a, '-40.00', '460.00', w=w) + '\n' + (glue + H if glue else '') + (h + '\n' if again else '') + row('03/17/2026', 'RED HOTEL', b, '-70.00', '390.00', w=w) + f'\n{end}\n'
for col, a, b, end in (('Posted', 'X', '', 'Only items marked X have posted.'), ('Posted', 'X', '', ''), ('Status', 'Settled', '', 'Only items marked Settled have posted.'), ('Status', 'Settled', '', ''), ('Posted', '03/16/2026', '', 'A blank posting date indicates a pending authorization.'), ('Posted', '03/16/2026', '', ''), ('Posting Date', '03/16/2026', '', 'A blank posting date means pending.'), ('Post Date', '03/16/2026', '', ''), ('Date Posted', '03/16/2026', '', ''), ('Posting Date', '03/16', '', ''), ('Settled On', '03/16/2026', '', ''), ('Cleared', '03/16', '', ''), ('Value Date', '03/16/2026', '', 'No value date: not yet booked.'), ('Posting Date', '03/16/2026', '--', ''), ('Posting Date', '03/16/2026', 'TBD', ''), ('Posting Date', '03/16/2026', 'n/a', ''), ('Posting Date', '03/16/2026', 'Pending', ''),
                        ('Posted', 'Final', 'Waiting', ''), ('Posted', 'Yes', 'Waiting', ''), ('Posted', 'Final', 'Soon', ''), ('Status', 'Final', 'Waiting', ''), ('Status', 'Posted', 'Waiting', ''), ('Status', 'Posted', 'Outstanding', ''), ('Status', 'Posted', 'Scheduled', ''), ('Status', 'Posted', 'Queued', ''), ('Status', 'Booked', 'Reserved', ''), ('State', 'Booked', 'Open', ''), ('Posted', 'Posted', 'Hold', ''), ('Status', 'Cleared', 'Uncleared', ''), ('Status', 'Posted', 'In process', ''), ('Status', 'Posted', 'In transit', ''), ('Status', 'Posted', 'Temp', ''), ('Status', 'Posted', 'Memo', ''), ('Status', 'Posted', 'Declined', ''), ('Status', 'Posted', 'Cancelled', ''), ('Status', 'Posted', 'Void', ''), ('Status', 'Posted', 'Expected', ''), ('Status', 'Posted', 'Auth', '')):
    for glue in ('', '\f'):
        for again in (True, False):
            for bal in ('Balance', 'Available Balance'):
                ask(f'posted? {col} {a}|{b}|{end[:20]}|{glue!r}{again} {bal}', two_parts(col, a, b, end, glue, again, bal))
for col, a, b in (('Status', 'Posted', 'Posted'), ('Posting Date', '03/16/2026', '03/17/2026'), ('Posted', 'X', 'X')):
    for glue in ('', '\f'):
        t = two_parts(col, a, b, 'Closing Balance 390.00', glue)
        plain(f'all posted {col} {a} {glue!r}', t, [-40.0, -70.0], '5566', 'USD') if col != 'Posting Date' else either(f'all posted {col} {a} {glue!r}', t, [-40.0, -70.0], '5566', 'USD')

# 10 legends, wrapped, side by side, turned round
for a, b, end in (('Settled', 'Approved', 'Approved transactions are\npending until settlement.'), ('Settled', 'Approved', 'Approved transactions\nare pending until settlement.'), ('Settled', 'Approved', 'Approved\ntransactions are pending.'), ('Settled', 'Approved', 'Settled = Posted   Approved = Pending'), ('Settled', 'Approved', 'Approved = Pending   Settled = Posted'), ('Settled', 'Approved', 'Settled: posted, Approved: pending'), ('Settled', 'Approved', 'Settled = Posted; Approved = Pending'), ('Settled', 'Approved', 'Only settled transactions have posted to your account.'), ('Settled', 'Approved', 'Only settled items are included in your ledger balance.'), ('Settled', 'Approved', 'Transactions yet to post are shown as Approved.'), ('Settled', 'Approved', 'Pending items appear as Approved.'), ('Settled', 'Approved', 'We mark a payment Approved until the merchant collects it.'), ('Settled', 'Approved', 'Payments that have not posted carry the status Approved.'), ('Settled', 'Approved', 'Status key\nSettled   Posted\nApproved  Pending'), ('Settled', 'Approved', 'Amounts may change until a transaction is settled.'), ('Settled', 'Approved', 'Final once Settled.'),
                  ('P', 'A', 'P = Posted  A = Approved, not yet settled'), ('P', 'A', 'P = Posted  A = Approved'), ('P', 'A', 'P Posted   A Authorized'), ('P', 'H', 'P = Posted  H = Hold'), ('P', 'A', 'A = awaiting settlement\nP = posted'), ('P', 'A', ''), ('1', '2', '1 = posted 2 = pending'), ('S', 'U', 'S: settled U: unsettled'), ('P', 'N', 'P - posted, N - not posted'), ('C', 'P', 'C = Completed   P = Processing'), ('C', 'P', ''), ('Complete', 'Processed', 'Processed payments are still\non their way to the merchant.'), ('Posted', 'Complete', 'Complete: we sent your payment.\nIt will post in 1 to 2 days.')):
    for bal in ('Available Balance', 'Balance'):
        for c in ('', 'Closing Balance 390.00\n'):
            ask(f'legend {a}|{b}|{end!r}|{bal}|{bool(c)}', st4('Status', a, b, end, bal, c=c))
            ask(f'legend, two pages {a}|{b}|{end!r}|{bal}|{bool(c)}', two_parts('Status', a, b, c + end, '\f', True, bal))
for end in ('', 'Thank you for banking with us.', 'All transactions shown have posted.'):
    plain(f'one state {end}', st4('Status', 'Posted', 'Posted', end, 'Balance', c='Closing Balance 390.00\n'), [-40.0, -70.0], '5566', 'USD')

# 11 the day of the purchase, however far below and however labelled
CARD = 'Credit Card Account (GBP)\nPrevious Balance 500.00\nPayment Due Date 12 April 2025\n'
def under(lines, d='18/03/2025', h='Date Posted', card=CARD, ind=18):
    return card + f"{h:<18}{'Description':<41}Amount\n{d:<18}{'BAY HOTEL':<41}20.00\n" + ''.join(f"{'':<{ind}}{x}\n" for x in lines) + 'New Balance 520.00\n'
MORE = ['Card ending 3322', 'Terminal ID R854731', 'Original amount USD 25.00', 'Exchange rate 1.25', 'Merchant category 7011', 'LONDON GB', 'Contactless payment', 'Ref 99120']
for lab in ('Transaction Date (DD/MM/YYYY): 14/03/2025', 'Transaction Date [dd/mm/yyyy] 14/03/2025', 'Transaction Date (UK time): 14/03/2025', 'Date of transaction (local): 14/03/2025', 'Transaction Date - 14/03/2025', 'Transaction Date\n14/03/2025', 'Transaction Date (DD MMM YYYY): 14 Mar 2025', 'Purchase Date (DD/MM/YYYY): 14/03/2025', 'Transaction Date: 14/03/2025', 'Purchased 14/03/2025', 'Date of purchase: 14 March 2025', 'Trans. date (day/month/year) 14/03/2025', 'Transaction Date: Friday, 14 March 2025', 'Transaction Date ...... 14/03/2025', 'Transaction Date (DD/MM): 14/03'):
    for n in range(0, 9, 2):
        for h in ('Date Posted', 'Posting Date'):
            either(f'purchase day {lab!r} {n} {h}', under(MORE[:n] + lab.split('\n'), h=h), [-20.0], None, 'GBP', '2025-03-14')
            either(f'purchase day, more under it {lab!r} {n} {h}', under(MORE[:n] + lab.split('\n') + MORE[n:n + 2], h=h), [-20.0], None, 'GBP', '2025-03-14')
for say in ('Dates are in DD/MM/YYYY format.\n', 'Date format: DD/MM/YYYY\n', ''):
    for h1, h2 in (('Posting Date', 'Transaction Date'), ('Date Posted', 'Transaction Date'), ('Posting Date', 'Purchase Date'), ('Post Date', 'Trans Date'), ('Posting Date', 'Date of Transaction')):
        for p, t0, want in (('03/04/2025', '04/03/2025', '2025-03-04'), ('05/04/2025', '02/04/2025', '2025-04-02'), ('03/04/2025', '02/04/2025', '2025-04-02'), ('10/04/2025', '04/10/2025', None), ('18/03/2025', '14/03/2025', '2025-03-14')):
            t = f"Credit Card Account (GBP)\n{say}Previous Balance 500.00\nPayment Due Date 19 April 2025\n{h1:<18}{'Description':<24}{h2:<21}Amount\n{p:<18}{'BAY HOTEL':<24}{t0:<21}20.00\nNew Balance 520.00\n"
            either(f'two columns {say!r} {h1}|{h2} {p} {t0}', t, [-20.0], None, 'GBP', want) if want else ask(f'two columns {say!r} {h1}|{h2} {p} {t0}', t)
            t = f"Credit Card Account (GBP)\n{say}Previous Balance 500.00\nPayment Due Date 19 April 2025\n{h2:<20}{h1:<16}{'Description':<24}Amount\n{t0:<20}{p:<16}{'BAY HOTEL':<24}20.00\nNew Balance 520.00\n"
            either(f'two columns, turned {say!r} {h1}|{h2} {p} {t0}', t, [-20.0], None, 'GBP', want) if want else ask(f'two columns, turned {say!r} {h1}|{h2} {p} {t0}', t)

# 12 a month's heading that holds more than the month
for style in ('{m} - Total: £{v}', '{m}   Total £{v}', '{m} (£{v})', '{m}  {v}', '{m}: 1 transaction, {v}', 'Total for {m}: £{v}', '{m} | Spent £{v} | Received £0.00', '{m}   1 item   £{v}', 'Month: {m} Total: {v}', '{m} - {v}', 'Money out in {m}: £{v}', '{m} opening balance £1000.00', '{m} page 1 of 3', '{m} - 1 transaction', '{m} (continued)', '{m} Balance £{b}'):
    for ms in (('January 2024', 'December 2024', 'January 2025'), ('Jan 2024', 'Dec 2024', 'Jan 2025'), ('JANUARY 2024', 'DECEMBER 2024', 'JANUARY 2025'), ('01/2024', '12/2024', '01/2025')):
        if ms[0] == '01/2024' and '{m} ' not in style + ' ': continue
        t = 'Current Account (GBP)\nStatement date: 31 January 2025\nOpening Balance 1000.00\n' + ''.join(style.format(m=m, v=v, b=b) + f"\n{'Date':<18}{'Description':<33}Amount\n{d:<18}{s:<33}-{v}\n" for m, d, s, v, b in ((ms[0], '14 Jan', 'GAS STATION', '10.00', '990.00'), (ms[1], '14 Dec', 'SUGAR PINE', '20.00', '970.00'), (ms[2], '14 Jan', 'BAY HOTEL', '30.00', '940.00'))) + 'Closing Balance 940.00\n'
        ninth.C[f'month with more {style} {ms[0]}'] = ([t], ('2024-01-14', '2024-12-14', '2025-01-14'))

# 13 a sort code with something beside it
for code in ('01-29-34', '12-34-56', '20-00-00', '09-01-28', '04-00-04'):
    for beside in ('Interest rate 3.50%', 'Overdraft limit £500.00', 'Balance £980.00', 'Rate: 3.5% AER', 'IBAN GB18 DEMO 6006 1622 3344 55', '£1,250.00', 'Page 1 of 2', 'Phone 0800 111 222'):
        for lay in ('Sort Code {c}         {b}', '{b}         Sort Code {c}', 'Sort Code         Details\n{c}          {b}', 'Sort Code {c} {b}', '{b}\n{c}  12345678'):
            t = f"Current Account (GBP)\n{lay.format(c=code, b=beside)}\nStatement period: 1 March to 31 March 2026\nOpening Balance 1000.00\n{'Date':<18}{'Description':<33}Amount\n{'02/03/2026':<18}{'BAY HOTEL':<33}-20.00\nClosing Balance 980.00\n"
            ninth.C[f'sort code beside {code} {lay!r} {beside}'] = ([t], ('2026-03-02',))

# 14 numbers in unequal groups
for no, end in (('1234   5678   901', '8901'), ('1234 5678 901', '8901'), ('1234  5678  901', '8901'), ('1234    5678    901', '8901'), ('123456   789   01', '8901'), ('1234   5678   9   01', '8901'), ('12345   67890   1', '8901'), ('1234-5678-901', '8901'), ('1234 - 5678 - 901', '8901'), ('1234.5678.901', '8901'), ('00   1234   5678   901', '8901'), ('XXXX   XXXX   901', None), ('1234 5678 90 1', '8901'), ('1234   5678   901   2', '9012'), ('123 456 789 01', '8901'), ('1234/5678/901', '8901')):
    for tail in ('', '          Page 1 of 2', '\nBranch 0442'):
        either(f'unequal groups {no}{tail!r}', one(f'Checking Account\nAccount Number: {no}{tail}', '03/16/2026', 'USD'), [-20.0], end, 'USD')

# 15 one title for two kinds
SV, MM, CK = ('Savings Account 55662211', '1000.00', '03/16/2026', 'FERN BOOKS', '-20.00', '980.00'), ('Money Market Account 55334455', '500.00', '03/18/2026', 'CLOUD BOOKS', '-30.00', '470.00'), ('Checking Account 55667788', '300.00', '03/19/2026', 'HILL BOOKS', '-10.00', '290.00')
TITLES = ('Savings & Money Market Account Statement', 'Savings and Money Market Statement', 'Money Market / Savings Summary', 'SAVINGS + MONEY MARKET', 'Your Savings and Money Market accounts', 'Checking, Savings & Money Market Statement', 'Checking & Money Market Account Statement', 'Money Market and Checking')
def sec(p): return part(p[0], *p[1:])
def kinds(text, want):
    from seventh import export, outcome
    import re
    files, doubts, asked = outcome([text])
    if asked: return True
    got = {}
    for name, data in export.import_files([(f['name'], f['r']) for f in files], 'ofx'):
        d = data.decode('utf-8', 'replace')
        got.update(zip(re.findall(r'<ACCTID>(\S+)', d), re.findall(r'<ACCTTYPE>(\w+)', d)))
    return got == want
KIND = {}
for title in TITLES:
    for x, y in ((SV, MM), (MM, SV), (CK, MM), (MM, CK), (SV, CK), (CK, SV)):
        for sep in ('', '\f'):
            k = {'S': 'SAVINGS', 'M': 'MONEYMRKT', 'C': 'CHECKING'}
            KIND[f'{title}|{x[0]}|{y[0]}|{sep!r}'] = title + '\n' + sec(x) + sep + sec(y), {x[0][-4:]: k[x[0][0]], y[0][-4:]: k[y[0][0]]}
    for x in (SV, MM, CK):
        KIND[f'{title}|{x[0]}'] = title + '\n' + sec(x), {x[0][-4:]: {'S': 'SAVINGS', 'M': 'MONEYMRKT', 'C': 'CHECKING'}[x[0][0]]}
for x in (SV, MM, CK):
    KIND[f'no title|{x[0]}'] = sec(x), {x[0][-4:]: {'S': 'SAVINGS', 'M': 'MONEYMRKT', 'C': 'CHECKING'}[x[0][0]]}

# 16 shares whose number has a longer first half
for a, b in (('100-01', '100-02'), ('1000-01', '1000-02'), ('0100-01', '0100-02'), ('100-1', '100-2'), ('100/01', '100/02'), ('100.01', '100.02'), ('100 01', '100 02'), ('10001', '10002'), ('87654321-01', '87654321-02'), ('87654321-S1', '87654321-S2'), ('100-01-1', '100-01-2'), ('100-A', '100-B'), ('S100-01', 'S100-02'), ('0001', '0002'), ('S0001-1', 'S0001-2'), ('100–01', '100–02')):
    for lab in ('Share ID {}', 'Share {}', 'Share ID: {}', 'Suffix {}', 'Sub-account {}', 'Share Number {}', 'Share No. {}', 'Account ID {}', 'Share Account {}', 'Savings {}'):
        for kind in ('Savings Account', 'Checking Account'):
            ninth.C[f'long shares {lab.format(a)} {kind}'] = ([share(lab.format(a), '25.00', '03/16/2026', 'FERN BOOKS', '-20.00', '5.00', kind), share(lab.format(b), '5.00', '03/18/2026', 'CASH DEPOSIT', '120.00', '125.00', kind)], 'apart')
        ninth.C[f'one long share {lab.format(a)}'] = ([share(lab.format(a), '25.00', '03/16/2026', 'FERN BOOKS', '-20.00', '5.00'), share(lab.format(a), '5.00', '04/18/2026', 'CASH DEPOSIT', '120.00', '125.00')], 'joined')

# 17 a currency named by its country beside its sign
for who in ('Current Account\nIBAN GB18DEMO60061622334455', 'Current Account\nIBAN DE18100616223344550000', 'Current Account\nSort Code 12-34-56', 'Checking Account\nRouting Number 111110332', 'Foreign Currency Account\nBSB 123-456'):
    for s, cur in (('Canadian $', 'CAD'), ('Australian $', 'AUD'), ('Canadian Dollars', 'CAD'), ('Canadian dollar', 'CAD'), ('$ Canadian', 'CAD'), ('Can$', 'CAD'), ('Cdn $', 'CAD'), ('CDN$', 'CAD'), ('US Dollars', 'USD'), ('NZ Dollars', 'NZD'), ('New Zealand $', 'NZD'), ('Hong Kong $', 'HKD'), ('Singapore $', 'SGD'), ('Swiss Francs', 'CHF'), ('Japanese Yen', 'JPY'), ('Aust. $', 'AUD'), ('American $', 'USD'), ('Pounds Sterling', 'GBP'), ('Euros', 'EUR'), ('$ (Canadian)', 'CAD'), ('dollars (Canadian)', 'CAD'), ('$CAD', 'CAD'), ('Danish Kroner', 'DKK'), ('Swedish Krona', 'SEK'), ('South African Rand', 'ZAR'), ('Indian Rupees', 'INR'), ('Mexican Pesos', 'MXN'), ('Polish Zloty', 'PLN')):
        for say in ('All figures shown in {}\n', 'Currency: {}\n', ''):
            for col in ('Amount ({})', 'Amount'):
                if say or col != 'Amount':
                    either(f'named money {who[-12:]!r} {say.format(s)!r} {col.format(s)}', f"{who}\n{say.format(s)}Opening Balance 1000.00\n{'Date':<14}{'Description':<35}{col.format(s)}\n{'16/03/2026':<14}{'FERN BOOKS':<40}-20.00\nClosing Balance 980.00\n", [-20.0], None, cur)

# 18, 19, 20 one payment in two reports: its number says so, whatever the balances, the names and the way the number is written
IDS = ('TXN ID F2NX813K', 'REF ZXCVBNMK', 'REF QP/71/23', 'REF QP.71.23', 'REF QP 71 23', 'REF QP_7123', 'TXN ID ZXCV-BNMK', 'REF: ZXCVBNMK', 'TXN ID: TF98ML', 'REFERENCE QWERTY', 'TRANSACTION ID abcdefgh', 'CONFIRMATION ABCDEF', 'ID ZXCVBNMK', 'REF 7123', 'TRN 20260314-77', 'ARN 74921', 'REF#ZXCVBNMK', '(REF ZXCVBNMK)', 'REF NO. 88/12', 'AUTH CODE ABCDEF')
OTHER = 'TXN ID KQX30287'
for idt in IDS:
    for d2, d3 in (('03/22/2026', '03/23/2026'), ('03/17/2026', '03/18/2026'), ('04/01/2026', '04/02/2026')):
        for k1, k2 in (('Transaction Date', 'Posting Date'), ('Date', 'Date')):
            ask(f'back and forth {idt} {d2} {k1}', rep(k1, '1000.00', [('03/12/2026', 'BOOK SHOP', '-14.00'), ('03/14/2026', 'TERRACE HOTEL ' + idt, '-100.00'), ('03/15/2026', 'REVERSAL ' + OTHER, '100.00')], '986.00'), rep(k2, '986.00', [(d2, 'TERRACE HOTEL ' + idt, '-100.00'), (d3, 'REVERSAL ' + OTHER, '100.00'), ('04/04/2026', 'SPRUCE SHOP', '-30.00')], '956.00'))
            for w1, w2 in (('TERRACE HOTEL', 'TERRACE HOTEL'), ('LAKESIDE INN', 'LSI LODGING CO')):
                for head in ('Checking Account 99432211', 'NORTH FEN BANK\nRouting Number 111110332\nChecking Account', 'NORTH FEN BANK\nChecking Account', 'Checking Account'):
                    p = rep(k1, '1000.00', [('03/12/2026', 'BOOK SHOP', '-14.00'), ('03/14/2026', f'{w1} {idt}', '-100.00')], '886.00').replace('Checking Account 99432211', head)
                    q = rep(k2, '986.00', [(d2, f'{w2} {idt}', '-100.00'), ('04/04/2026', 'SPRUCE SHOP', '-30.00')], '856.00').replace('Checking Account 99432211', head)
                    ask(f'one number {idt} {w2} {d2} {k1} {head[:20]!r}', p, q)
for w in ('GYM MEMBERSHIP REF MEMBER', 'GYM MEMBERSHIP REF 4417', 'RENT REF FLAT B', 'LOAN PAYMENT ID 8812', 'PHONE BILL REF ACCOUNT', 'STREAM CO'):            # what comes back every month keeps its number: two real payments
    ninth.C[f'every month {w}'] = ([rep('Date', '1000.00', [('03/12/2026', 'BOOK SHOP', '-14.00'), ('03/14/2026', w, '-100.00')], '886.00'), rep('Date', '886.00', [('04/14/2026', w, '-100.00'), ('04/16/2026', 'SPRUCE SHOP', '-30.00')], '756.00')], 'joined')


if __name__ == '__main__':
    import sys
    n = two_right(); m = 0
    for name, (text, want) in KIND.items():
        if not kinds(text, want):
            m += 1; print('WRONG | kind', name)
    print(f'{len(KIND) - m} of {len(KIND)} kinds of account right')
    try:
        judge('thirteenth review')
    except SystemExit as e:
        sys.exit(e.code or bool(n or m))
