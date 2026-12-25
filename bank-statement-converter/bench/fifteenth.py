"""The fifteenth outside review: every statement it saw go wrong, relatives of each, and ordinary ones beside them that must be saved without a question.
Everything here is invented. Usage: python3 fifteenth.py. Exit code 1 when one is wrong and silent, or stopped for nothing."""
import re
import ninth, thirteenth
from ninth import ask, either, judge, plain
from eleventh import TWO
from thirteenth import CH, US, kinds, one, rep
from seventh import export
import typed
ninth.C.clear(); TWO.clear(); thirteenth.KIND.clear()
KIND, TEXT = thirteenth.KIND, {}
days = lambda name, texts, want: ninth.C.__setitem__(name, (texts if isinstance(texts, list) else [texts], want))
L = lambda *cells: ''.join(f'{t:>{w}}' if w > 0 else f'{t:<{-w}}' for t, w in cells).rstrip()

# 01 thousands under a heading of two words
sp = lambda v: re.sub(r'(?<=\d)(?=(\d{3})+\.)', ' ', v)
for h in ('Transaction Amount', 'Trans Amount', 'Transaction Value', 'Amount', 'Item Amount', 'Payment Amount', 'Txn Amt', 'Branch Amount', 'Transactions', 'Doc Amount'):
    for cur, dt in (('ZAR', '{}/03/2026'), ('EUR', '{}.03.2026')):
        for bal in ('in', 'out'):
            for m in (('DR', 'CR'), ('-', '+'), (' DR', ' CR')):
                for rows, o, c in (([('BAY HOTEL', '1235.00', 0)], '2500.00', '1265.00'), ([('BUS STATION', '40.00', 0), ('FERN HOTEL', '1235.00', 0), ('EFT DEPOSIT', '1180.00', 1), ('PAYROLL', '125.00', 1)], '2500.00', '2530.00'), ([('BUS STATION', '40.00', 0), ('FERN HOTEL', '12235.00', 0), ('EFT DEPOSIT', '1180.00', 1)], '42500.00', '31405.00')):
                    b = (lambda n, v: L(('', -14), (n, -31), (sp(v), 20))) if bal == 'in' else (lambda n, v: f'{n} {sp(v)}')
                    head = L(('Date', -14), ('Description', -31), (h, 20))
                    body = '\n'.join(L((dt.format(16 + i), -14), (n, -31), (sp(v) + m[k], 20)) for i, (n, v, k) in enumerate(rows))
                    t = f'Current Account 12345678\nCurrency: {cur}\n' + ('\n'.join((head, b('Opening Balance', o), body)) if bal == 'in' else '\n'.join((b('Opening Balance', o), head, body))) + '\n' + b('Closing Balance', c) + '\n'
                    either(f'thousands {h} {cur} {bal} {m} {len(rows)} {o}', t, [float(v) * (1 if k else -1) for n, v, k in rows], '5678', cur)

# 02 a number in a column of its own is no whole part of '.19'
for h in ('Terminal', 'Reference', 'Ref', 'Branch', 'Store', 'Till', 'Batch', 'Code', 'Slip', 'Location', 'Teller', 'Unit'):
    for n in ('4128', '7', '88', '412'):
        for glue in ('', '\f', 'again'):
            for sfx in (('DR', 'CR'), ('-', '+')):
                f = lambda d, t, r, x: L((d, -14), (t, -28), (r, 9), (x, 9))
                hd = f('Date', 'Description', h, 'Amount')
                t = f'Checking Account 12345678{US}\nOpening Balance 500.00\n' + '\n'.join((hd, f('03/15/2026', 'CITY CAFE', '55', '40.00' + sfx[0]))) + '\n' + ('\f' + hd + '\n' if glue == 'again' else glue) \
                    + '\n'.join((f('03/16/2026', 'SERVICE FEE', n, '.19' + sfx[0]), f('03/17/2026', 'FEE REBATE', n, '.19' + sfx[1]), f('03/18/2026', 'CASH DEPOSIT', '45', '60.00' + sfx[1]))) + '\nClosing Balance 520.00\n'
                either(f'number before cents {h} {n} {glue!r} {sfx}', t, [-40.0, -.19, .19, 60.0], '5678', 'USD')

# 03, 04 the number under the word account, and another beside it
for a in ('Checking Account Number', 'Account Number', 'Account No.', 'Account', 'Checking Account', 'Acct #'):
    for o in ('Branch', 'Branch No.', 'Officer', 'Centre', 'Portfolio', 'Relationship', 'Client', 'Unit', 'Region', 'Page', 'Enclosures', 'Package'):
        for no in ('55662211', '5566 2211', '0055662211'):
            for v in ('3421', '34', '7788990', '342'):
                for w in (24, 28, 34):
                    either(f'beside the account {a} {o} {no} {v} {w}', one(f'{a:<{w}}{o}\n{no:<{w}}{v}', '03/18/2026', 'USD'), [-20.0], '2211', 'USD')
                either(f'before the account {a} {o} {no} {v}', one(f'{o:<20}{a}\n{v:<20}{no}', '03/18/2026', 'USD'), [-20.0], '2211', 'USD')
for no, end in (('11223344   5566', '5566'), ('112233   445566', '5566'), ('11223344    5566', '5566'), ('112233    5566', '5566'), ('1122334455   66', '5566'), ('11223344  5566', '5566'), ('001122   3344   66', '4466'), ('112233445   566', '5566')):
    for h in ('Checking Account\nAccount Number {}', 'Account Number: {}', 'Checking Account {}', 'Checking Account\nAccount No.\n{}'):
        either(f'uneven groups {no} {h!r}', one(h.format(no), '03/18/2026', 'USD'), [-20.0], end, 'USD')

# 05 a feature of an account is not its kind
for a, k in (('Checking Account', 'CHECKING'), ('Everyday Checking', 'CHECKING'), ('Savings Account', 'SAVINGS'), ('Current Account', 'CHECKING'), ('Money Market Account', 'MONEYMRKT')):
    for f in ('Round-Up Savings Plan', 'Savings Builder', 'with Savings Sweep', 'Linked Savings', 'Checking Overdraft', 'incl. Money Market Sweep', 'Overdraft from Savings', 'Savings Goals'):
        for j in (' - ', ' | ', ' with ', ': ', ' / ', ' (', '\n'):
            for n in ('Account Number 55662211', 'Account Number: 55662211'):
                KIND[f'feature {a}{j}{f}|{n}'] = one(f'{a}{j}{f}' + (')' if '(' in j else '') + f'\n{n}', '03/18/2026', 'USD'), {'2211': k}

# 06, 13 the money of the balances, of a value beside them, and of the amounts
eq = lambda head, o, c, h='Amount', dh='Date': f"{head}\nOpening Balance {o}\n{dh:<20}{'Description':<38}{h}\n{'18/03/2026':<20}{'BRICK CAFE':<38}-20.00\nClosing Balance {c}\n"
for title, s, cur in (('Sterling Current Account', '£', 'GBP'), ('Euro Current Account', '€', 'EUR'), ('Current Account', '£', 'GBP'), ('Current Account', '€', 'EUR')):
    for x in ('Equivalent Value (USD)\n1240.00', 'Equivalent in USD 1240.00', 'USD Equivalent: 1240.00', 'Indicative value in US Dollars 1240.00', 'Approximate value (USD)\n1240.00', 'Total relationship balance (USD) 1240.00', 'Value in US Dollars: 1240.00', 'Balance in USD (for reference) 1240.00', 'Account value USD 1240.00', 'Reporting currency: USD', 'Converted value (USD) 1240.00'):
        for at in ('{t}\n{x}', '{x}\n{t}'):
            either(f'equivalent {title} {s} {x!r} {at!r}', eq(at.format(t=title + ' 55662211', x=x), s + '1000.00', s + '980.00'), [-20.0], '2211', cur)
for dh in ('Purchase Date', 'Transaction Date', 'Date', 'Date of Transaction', 'Original Date', 'Foreign Date'):
    for h, cur in (('Amount (U.S. Dollars)', 'USD'), ('Amount (SG $)', 'SGD'), ('Amount (US$)', 'USD'), ('Amount in Euro', 'EUR'), ('Amount (EUR)', 'EUR'), ('Transaction Amount (USD)', 'USD'), ('Amount CHF', 'CHF')):
        for ib in ('\nIBAN GB18DEMO60061655662211', ''):
            either(f'money of the amounts {dh} {h} {ib!r}', eq(f'Current Account 55662211{ib}', '1000.00', '980.00', h, dh), [-20.0], '2211', cur)

# 07, 14 sort codes at the top of a second page, and at its foot
for top in ('Sort Code           Account Number\n{c}            99887766', 'Account Number      Sort Code\n99887766            {c}', 'Sort Code\n{c}', 'Sort Code: {c}   Account Number: 99887766', 'S/C          A/C No.\n{c}     99887766', 'Branch Sort Code\n{c}'):
    for c in ('12-34-56', '11-30-22', '04-00-04'):
        for r in ('Reference', ''):
            for g in ('\n', '\n\n'):
                f = lambda d, a, t, x: L((d, -13), (a if r else '', -14 if r else -1), (t, -22), (x, 7))
                h = f('Date', r, 'Description', 'Amount')
                days(f'sort code over the next table {top!r} {c} {r} {g!r}', f"Current Account 99887766 (GBP)\nMarch 2026 Statement\nOpening Balance 1000.00\n{h}\n{f('14-03-26', '58123176', 'BLUE HOTEL', '-23.00')}\n\f{top.format(c=c)}{g}{h}\n{f('16-03-26', '12345678', 'PINE HOTEL', '-50.00')}\n{f('02-03-26', '12345679', 'ELM HOTEL', '-1.00')}\nClosing Balance 926.00\n", ('2026-03-14', '2026-03-16', '2026-03-02'))
for lab in ('S/C', 'Sort Code', 'SC', 'Sort-Code', 'Bank Sort Code', 'Branch'):
    for ac in ('A/C No.', 'Account Number', 'Account', 'A/C'):
        for no in ('****7766', 'XXXX7766', '99887766', '7766'):
            for c in ('11-30-22', '12-34-56'):
                for sw in (0, 1):
                    foot = f'{ac:<16}{lab}\n{no:<16}{c}' if sw else f'{lab:<13}{ac}\n{c:<13}{no}'
                    days(f'at the foot {lab} {ac} {no} {c} {sw}', f"Current Account ****7766 (GBP)\nStatement period: 1 March to 31 March 2026\nOpening Balance 1000.00\n{'Date':<13}{'Description':<29}Amount\n{'02/03/2026':<13}{'BLUE HOTEL':<29}-23.00\nClosing Balance 977.00\n{foot}\n", ('2026-03-02',))

# 08, 15 no day lies outside the time the statement covers
per = lambda p, rows: f"Current Account 55662211\n{p}\nCurrency: GBP\nOpening Balance 1000.00\n{'Date':<19}{'Description':<42}Amount\n" + '\n'.join(f'{d:<19}{t:<42}{a}' for d, t, a in rows) + '\nClosing Balance 920.00\n'
for no in ('2024', '2023', '2026', '1999', '2025'):
    for w in ('CHEQUE NO.', 'CHQ', 'STORE', 'TRANSFER REF'):
        for ind in (19, 0, 24):
            days(f'a number alone under a row {no} {w} {ind}', per('Statement period: 01 April 2024 to 31 March 2025', (('03 Jun', w, '-50.00'), ('31 Mar', 'SHOP', '-30.00'))).replace('\n31 Mar', f"\n{'':{ind}}{no}\n31 Mar" if ind else f'\n{no}\n31 Mar'), ('2024-06-03', '2025-03-31'))
for end in ('Statement ending 31 March 2025', 'Statement date: 31 March 2025', 'Period ending 31/03/2025', 'Year ended 31 March 2025', 'As at 31 March 2025', 'Annual statement 31 March 2025', 'Statement to 31 March 2025'):
    for d1, y1 in (('14 Apr', '2024-04-14'), ('02 May', '2024-05-02'), ('30 Dec', '2024-12-30'), ('14 Nov', '2024-11-14')):
        days(f'only an end {end} {d1}', per(end, ((d1, 'TRANSFER OUT', '-50.00'), ('31 Mar', 'FEE', '-30.00'))), (y1, '2025-03-31'))

# 09 a charge and its refund in two reports
def two(id1, id2, k1, k2, d1, d2, w='BAY INN'):
    a = rep(k1, '1000.00', [('03/12/2026', 'BLUE CAFE', '-14.00'), ('03/14/2026', f'{w} {id1}', '-100.00'), ('03/15/2026', f'{w} REFUND {id2}', '100.00')], '986.00')
    return a, rep(k2, '986.00', [(d1, f'{w} {id1}', '-100.00'), (d2, f'{w} REFUND {id2}', '100.00'), ('04/25/2026', 'CAFETERIA', '-30.00')], '956.00')
for i in ('PAYMENT ID {}', 'REF {}', 'AUTH CODE {}', 'TXN ID {}', 'AUTH {}', '#{}', 'REFERENCE {}', 'NO {}', 'ORDER {}', 'INV {}', 'RESERVATION {}'):
    for n1, n2 in (('8452', '2498'), ('K8452', 'K2498'), ('845219', '249817'), ('842', '249')):
        for k1, k2 in (('Transaction Date', 'Posting Date'), ('Date', 'Date')):
            for d1, d2 in (('03/22/2026', '03/23/2026'), ('03/16/2026', '03/16/2026'), ('04/02/2026', '04/03/2026')):
                ask(f'charge and refund {i} {n1} {k1} {d1}', *two(i.format(n1), i.format(n2), k1, k2, d1, d2))
# N a rent that comes back is no copy
for w in ('RENT REF 8452', 'GYM REF 4417', 'INSURANCE POLICY 88123', 'LOAN PAYMENT ID 8812', 'SCHOOL LUNCH REF CHILD'):
    days(f'every month {w}', [rep('Date', '1000.00', [('02/27/2026', 'PAYROLL', '100.00'), ('03/16/2026', w, '-10.00')], '1090.00'), rep('Date', '1090.00', [('04/16/2026', w, '-10.00'), ('04/18/2026', 'FERN HOTEL', '-30.00')], '1050.00')], 'joined')

# 10 the same again on the next page, under another date
P = lambda d, t, a, b: L((d, -15), (t, -44), (a, 12), (b, 11))
for i in ('TXN ID 5622980', 'CHECK NO 817', 'REF 5622980', 'TRANSACTION ID BQ981', 'CONF 88121', 'AUTH 443321', 'CHK 817', 'TRACE 009912'):
    for r in ('R', '', 'A'):
        for d in ('03/17/2026', '03/18/2026', '03/25/2026'):
            for h2 in ('Posting Date', 'Tran Date', 'Date Posted'):
                for glue in ('\f', ''):
                    rows = lambda dd: '\n'.join((P(dd, f'HOTEL FERN {i}', '-70.00', '890.00'), P(dd, f'HOTEL FERN REFUND {i}{r}', '70.00', '960.00')))
                    ask(f'printed again {i} {r} {d} {h2} {glue!r}', f"Checking Account 99554433{US}\nOpening Balance 1000.00\n{P('Tran Date', 'Description', 'Amount', 'Balance')}\n{P('03/14/2026', 'WILLOW MARKET', '-40.00', '960.00')}\n{rows('03/16/2026')}\n{glue}{P(h2, 'Description', 'Amount', 'Balance')}\n{rows(d)}\n{P('03/27/2026', 'PAYROLL DEPOSIT', '120.00', '1080.00')}\nClosing Balance 1080.00\n")

# 11 one check in two reports, its number in a column
C = lambda d, t, n, a, b: L((d, -18), (t, -26), (n, 16), (a, 13), (b, 13))
for h in ('Check Number', 'Serial Number', 'Check No.', 'Item Number', 'Serial No', 'Check/Serial #', 'Document No.', 'Number', 'Instrument No'):
    for n in ('0001', '1001', '01', '000817', '7', '55'):
        for w in ('CHECK PAID', 'CHECK', 'CHEQUE'):
            for d in ('03/21/2026', '03/15/2026', '04/15/2026'):
                a = f"Checking Account 44992266{US}\nOpening Balance 1000.00\n{C('Transaction Date', 'Description', h, 'Amount', 'Balance')}\n{C('03/12/2026', 'STORE', '', '-14.00', '986.00')}\n{C('03/14/2026', w, n, '-100.00', '886.00')}\nClosing Balance 886.00\n"
                b = f"Checking Account 44992266{US}\nOpening Balance 986.00\n{C('Posting Date', 'Description', h, 'Amount', 'Balance')}\n{C(d, w, n, '-100.00', '886.00')}\n{C('04/21/2026', 'DEPOSIT', '', '70.00', '956.00')}\nClosing Balance 956.00\n"
                ask(f'one check {h} {n} {w} {d}', a, b)

# 12 two branches, one ending
B = lambda head, cur, d, t, o, c: f"Current Account\n{head}\nCurrency: {cur}\nOpening Balance {o}\n{'Date':<19}{'Description':<42}Amount\n{d:<19}{t:<42}-20.00\nClosing Balance {c}\n"
for lab, a, b, cur in (('Sort Code', '12-34-56', '40-12-34', 'GBP'), ('Transit Number', '02111', '01178', 'CAD'), ('Branch Transit', '02111', '01178', 'CAD'), ('BSB', '062-123', '033-088', 'AUD'), ('Routing Number', '053000219', '021000021', 'USD'), ('Transit No.', '02111', '01178', 'CAD'), ('Branch Code', '250655', '051001', 'ZAR'), ('IFSC', 'FERN0001234', 'FERN0005678', 'INR'), ('Branch No', '02111', '01178', 'CAD'), ('ABA', '053000219', '021000021', 'USD')):
    for n1, n2 in (('55662211', 'XXXX2211'), ('XXXX2211', 'XXXX2211'), ('****2211', '55662211')):
        for form in ('{l}: {v}   Account No. {n}', '{l}    Account Number\n{v:<14}{n}', '{l}: {v}\nAccount Number: {n}', 'Account Number: {n}\n{l}: {v}', 'Account Number      {l}\n{n:<20}{v}'):
            g = lambda v, n: form.format(l=f'{lab:<10}' if '\n{v' in form else lab, v=v, n=n)
            days(f'two branches {lab} {n1} {n2} {form!r}', [B(g(a, n1), cur, '18/03/2026' if cur != 'USD' else '03/18/2026', 'TULSE BAKERY', '120.00', '100.00'), B(g(b, n2), cur, '15/04/2026' if cur != 'USD' else '04/15/2026', 'DOVE SUPPLIES', '100.00', '80.00')], 'apart')
        g = lambda v, n: f'{lab}: {v}\nAccount Number: {n}'
        days(f'one branch {lab} {n1} {n2}', [B(g(a, n1), cur, '18/03/2026' if cur != 'USD' else '03/18/2026', 'TULSE BAKERY', '120.00', '100.00'), B(g(a, n2), cur, '15/04/2026' if cur != 'USD' else '04/15/2026', 'DOVE SUPPLIES', '100.00', '80.00')], 'joined')

# 16, 17 the day of the purchase, whatever its column is called, and in the words of a row
CC = 'Credit Card Account 12345678 (GBP)\nPrevious Balance 500.00\nPayment Due Date 12 April 2025\n'
for bk in ('Date of Debit', 'Debit Date', 'Date Debited', 'Date Charged', 'Billing Date', 'Date of Entry', 'Statement Date', 'Date Received', 'Date Applied', 'Date'):
    for bu in ('Date of Purchase', 'Purchase Date', 'Transaction Date', 'Date of Transaction', 'Date Purchased', 'Date of Sale', 'Tran Date'):
        for sw in (0, 1):
            if bk == 'Date' and sw: continue
            a, b = (bk, '18/03/2025'), (bu, '14/03/2025')
            a, b = (b, a) if sw else (a, b)
            days(f'two days {a[0]} {b[0]}', f"{CC}{a[0]:<20}{b[0]:<26}{'Merchant':<27}Amount\n{a[1]:<20}{b[1]:<26}{'FERN CAFE':<27}20.00\nNew Balance 520.00\n", ('2025-03-14',))
D = '{h:<20}{t:<58}Amount\n18/03/2025          {{:<58}}20.00\n'.format(h='Date Posted', t='Description')
for s in ('Transaction date in local time 14/03/2025', 'Transaction date 14/03/2025', 'Trans date: 14/03/2025', 'purchased on 14/03/2025', 'Date of purchase 14 Mar 2025', 'transaction made 14/03/2025', 'purchase date (local) 14/03/25', 'on 14/03/2025', 'Tran dt 14/03', 'transacted 14 March 2025'):
    days(f'in the words {s}', CC + D.format('FERN CAFE ' + s) + 'New Balance 520.00\n', ('2025-03-14',))
    for top in ('Transactions continued\n', '', 'Page 2 of 2\n', 'Credit Card Account 12345678\n', 'Transactions continued\nDate Posted         Description                                               Amount\n'):
        for pre in ('Reference 8532495  ', ''):
            for lead in (18, 0):
                days(f'over the page {s} {top!r} {pre} {lead}', CC + D.format('FERN CAFE') + f"\f{top}{'':{lead}}{pre}{s}\nNew Balance 520.00\n", ('2025-03-14',))
for lab in ('Transaction Date:', 'Date of Purchase', 'Purchase date:'):
    for v in ('14 March 2025', '14/03/2025', '14 Mar'):
        for glue in ('\fTransactions continued\n', '\f', ''):
            days(f'label and day on two lines {lab} {v} {glue!r}', CC + D.format('FERN CAFE') + f"{glue}{'':18}{lab}\n{'':18}{v}\nNew Balance 520.00\n", ('2025-03-14',))

# 18 nothing waits in a cell of nothing
S = lambda d, t, s, a, b: L((d, -14), (t, -24), (s, -18), (a, -20), (b, 0 or -8))
def st(col, s1, s2, note='', bal='Balance', close=False):
    return f"{CH}\nOpening Balance 500.00\n{S('Date', 'Description', col, 'Amount', bal)}\n{S('03/16/2026', 'ATM WITHDRAWAL', s1, '-40.00', '460.00')}\n{S('03/17/2026', 'RED HOTEL', s2, '-70.00', '390.00')}\n" + ('Closing Balance 390.00\n' if close else '') + (note + '\n' if note else '')
for col in ('Pending Amount', 'Pending Debit', 'Auth Amount', 'Hold Amount', 'On Hold', 'Pending', 'Authorized', 'Uncleared', 'Held'):
    for zero in ('0.00', '-', '0', '$0.00', '0.0', '.00', '--', 'nil'):
        for note in ('', 'Only the amount in the pending column remains unposted.', 'A nonzero pending debit has not yet posted.', 'Authorization amounts are held until posting.'):
            for close in (False, True):
                ask(f'one waits {col} {zero} {note!r} {close}', st(col, zero, '70.00', note, close=close)); ask(f'the other waits {col} {zero} {note!r} {close}', st(col, '40.00', zero, note, close=close))
    for zero in ('0.00', '-', ''):
        plain(f'none waits {col} {zero}', st(col, zero, zero, close=True), [-40.0, -70.0], '5566', 'USD')

# 19, 20 the page explains its own words
for w in ('Booked', 'Settled', 'Complete', 'Cleared', 'Final', 'Processed', 'Confirmed', 'Accepted'):
    for note in ('{} entries are provisional until authorized by us.', '{} means the seller has approved the sum. It has not yet posted to your account.', '{}: not yet posted to your account.', '{} = awaiting posting', '{} items may still change.', 'Items marked {} are subject to final posting.', '{} - received from the merchant, posting to follow', '{} entries can be reversed until they post.'):
        ask(f'its own meaning {w} {note}', st('Status', 'Posted', w, note.format(w)))
        ask(f'its own meaning, first {w} {note}', st('Status', w, 'Posted', note.format(w)))
    plain(f'two good words {w}', st('Status', 'Posted', w, close=True), [-40.0, -70.0], '5566', 'USD') if w not in ('Confirmed', 'Accepted', 'Complete', 'Processed') else None
for col in ('Approval', 'Approved', 'Authorised', 'Released', 'Signed', 'Confirmed'):
    for y, n in (('YES', 'NO'), ('Y', 'N'), ('Yes', '-'), ('X', ''), ('OK', 'OPEN'), ('Done', 'Waiting')):
        for note in ('Approval is required before the entry is posted.', 'Entries post only after approval.', 'Items without approval are not posted.', 'We post an entry once it is approved.', ''):
            ask(f'approval {col} {y} {n} {note!r}', st(col, y, n, note)) if note or col in ('Approved', 'Authorised') else None
# N1 pending payments that are not on the paper
for note in ('This statement does not include pending payments.', 'Pending payments are not included in this statement.', 'Pending transactions are not shown.', 'This statement excludes pending items.', 'No pending payments are listed here.', 'Payments that are still pending will appear on your next statement.', 'Holds are not listed on this statement.'):
    for col, a, b in (('Type', 'ATM', 'POS'), ('Code', 'W', 'D'), ('Type', 'ATM', 'VISA'), ('Channel', 'ATM', 'Online'), ('Method', 'Cash', 'Card'), ('Location', 'NYC', 'LA'), ('Category', 'Cash', 'Travel')):
        plain(f'not on the paper {note} {col} {a} {b}', st(col, a, b, note, close=True), [-40.0, -70.0], '5566', 'USD')

# 21, 22 shops called like a balance or a total
Q = lambda d, t, a='', c='', b='': L((d, -13), (t, -32), (a, 10), (c, 12), (b, 12))
QH = Q('Date', 'Description', 'Debited', 'Credited', 'Balance')
for w in ('NEW BALANCE', 'TOTAL MOBILE', 'BALANCE FORWARD GYM', 'TOTAL WINE', 'NEW BALANCE STORE 41', 'BALANCE BEAUTY', 'TOTAL', 'OPENING BALANCE CAFE', 'SUBTOTAL', 'STATEMENT BAR'):
    for r in ('{} REFUND', '{}', 'REFUND {}', '{} RETURN'):
        for whole in (False, True):
            v = '40' if whole else '40.00'
            for d in ('', '03/16/2026'):
                rw = '\n'.join((Q('03/16/2026', 'RED BOOKS', '40.50', '', '459.50'), Q(d, w, v, '', '419.50'), Q(d, r.format(w), '', v, '459.50'), Q('03/18/2026', 'CASH DEPOSIT', '', '125.50', '585.00')))
                either(f'shop {w} {r} {whole} {d}', f'{CH}\nOpening Balance 500.00\n{QH}\n{rw}\nClosing Balance 585.00\n', [-40.5, -40.0, 40.0, 125.5], '5566', 'USD')
        for fwd in ('Balance carried forward', 'Balance c/f', ''):
            for hd in (True, False):
                f2 = 'Balance brought forward' if fwd else ''
                t = f"{CH}\nOpening Balance 500.00\n{QH}\n{Q('03/16/2026', 'ATM CASH REF 551', '40.00', '', '460.00')}\n" + (Q(fwd, '', '', '', '')[:0] + f'{fwd:<67}{"460.00":>12}\n' if fwd else '') + '\f' + (QH + '\n' if hd else '') + (f'{f2:<67}{"460.00":>12}\n' if fwd else '') + Q('', w, '20.00', '', '440.00') + '\n' + Q('', r.format(w), '', '20.00', '460.00') + '\nClosing Balance 460.00\n'
                either(f'after a page {w} {r} {fwd} {hd}', t, [-40.0, -20.0, 20.0], '5566', 'USD')

# 23 Indian thousands, and cents that stand apart
for a, v in (('1,23,235 .50', 123235.5), ('1,23,235.50', 123235.5), ('12,23,235 .50', 1223235.5), ('1,23,235. 50', 123235.5), ('1,23,235 . 50', 123235.5), ('23,235 .50', 23235.5), ('1, 23,235.50', 123235.5), ('235 .50', 235.5)):
    for w in ('NEFT', 'UPI', 'RTGS 8812'):
        f = lambda d, t, x='', y='': L((d, -14), (t, -30), (x, 14), (y, 18))
        either(f'Indian {a} {w}', f"Current Account 11223344\nCurrency: INR\nOpening Balance 2,00,200.55\n{f('Date', 'Description', 'Debits', 'Credits')}\n{f('13/03/2026', 'RIVER SHOP', '45.00')}\n{f('14/03/2026', w + ' SENT', a)}\n{f('15/03/2026', w + ' RETURN', '', a)}\n{f('18/03/2026', 'EFT TRANSFER', '', '45.00')}\nClosing Balance 2,00,200.55\n", [-45.0, -v, v, 45.0], '3344', 'INR')

# 24, 25 the words of a row, and the number of a check: (statement, [(words in the description, reference, check number in the OFX file)])
BK = 'Everyday Checking Account # 48882317\nCurrency: USD\nStatement Date: June 5, 2026\n'
for h1, h2 in (('Check Number', 'Reference Number'), ('Check No', 'Ref No'), ('Check #', 'Reference')):
    TEXT[f'check and reference {h1} {h2}'] = f"{BK}Beginning Balance 1700.00\nChecks Paid\n{'Date Paid':<17}{h1:<25}{'Amount':<18}{h2}\n{'05-12':<17}{'1001':<26}{'75.00':<18}00012348912\n{'05-26':<17}{'1002':<26}{'20.00':<18}00016722718\nTotal Checks Paid 95.00\nEnding Balance 1605.00\n", [((), '1001'), ((), '1002')]
for w in ('ATM Withdrawal', 'Debit Card Purchase', 'Cash Advance Fee'):
    for more in (('782 RED LEAF ROAD', 'BELLVILLE        MO         00125081'), ('782 RED LEAF ROAD',), ()):
        TEXT[f'words before the day {w} {len(more)}'] = f"{BK}Beginning Balance on May 3, 2026                 $1700.00\nATM Withdrawals & Debits\n{'Description':<30}{'Tran Date':<17}{'Date Paid':<21}Amount\n{w:<30}{'05-18':<17}{'05-19':<21}$20.00\n" + ''.join(f"{'':13}{m}\n" for m in more) + f"Total ATM Withdrawals & Debits                         $20.00\nEnding Balance on June 5, 2026                  $1680.00\n", [((w,) + tuple(x for m in more for x in m.split()), None)]


def words(text, want):
    pages, r = typed.read(text)
    import proof
    if proof.check(pages, r)['doubts']:
        return False
    ofx = export.import_files([('a.pdf', r)], 'ofx')[0][1].decode('utf-8', 'replace')
    nos = re.findall(r'<CHECKNUM>(.*)', ofx)
    return len(r['transactions']) == len(want) and all(w in t['description'] for t, (ws, _) in zip(r['transactions'], want) for w in ws) and nos == [n for _, n in want if n]


if __name__ == '__main__':
    import sys
    m = 0
    for name, (text, want) in KIND.items():
        if not kinds(text, want):
            m += 1; print('WRONG | kind', name)
    print(f'{len(KIND) - m} of {len(KIND)} kinds of account right')
    for name, (text, want) in TEXT.items():
        if not words(text, want):
            m += 1; print('WRONG | words', name)
    try:
        judge('fifteenth review')
    except SystemExit as e:
        sys.exit(e.code or bool(m))
