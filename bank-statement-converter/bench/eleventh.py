"""The eleventh outside review: every statement it saw go wrong, and relatives of each. A form feed in a text starts the next page.
Everything here is invented. Usage: python3 eleventh.py. Exit code 1 when one is wrong and silent, or stopped for nothing."""
import ninth
from ninth import ask, either, judge, plain, row, st
ninth.C.clear()
US = '\nCurrency: USD'
CH = 'Checking Account 11122233' + US

# 02 the word of one account says nothing about another
def lines(*rows, h=('Amount', 'Balance'), w=(32, 11, 20)):
    return row('Date', 'Description', *h, w=w) + '\n' + '\n'.join(row(*r, w=w) for r in rows)
SAVE = [('03/16/2026', 'CASH DEPOSIT', '45.00', '3045.00'), ('03/17/2026', 'WITHDRAWAL', '-30.00', '3015.00')]
for note in ('Card reservations are excluded from your ledger balance.', 'Card reservations have not yet posted.', 'Reservations are shown for information.', ''):
    chk = 'Checking Account 44335566' + US + '\nOpening Balance 300.00\n' + lines(('03/16/2026', 'ATM WITHDRAWAL', '-40.00', '260.00'), ('03/17/2026', 'CARD RESERVATION RED MOTEL', '-70.00', '190.00'), h=('Amount', 'Available Balance')) + '\n' + note
    for k, sav in enumerate(('Savings Account 11122233' + US + '\nOpening Balance 3000.00\n' + lines(*SAVE) + '\nClosing Balance 3015.00', 'Savings Account 11122233' + US + '\nOpening Balance 3000.00\nPOSTED TRANSACTIONS ONLY\n' + lines(*SAVE), 'Savings Account 11122233' + US + '\nOpening Balance 3000.00\n' + lines(*SAVE) + '\nPending transactions are not included')):
        ask(f'two accounts, {k}, {note}', chk + '\n\f' + sav)
        ask(f'two accounts turned, {k}, {note}', sav + '\n\f' + chk)

# 03 the amount in the account's own money goes before the foreign one, whatever stands between them
def fx(h, a, b, x=''):
    return f'{CH}\nOpening Balance 300.00\n' + row('Date', 'Description', *h, w=(24, 15, 15, 20)) + '\n' + row('03/16/2026', 'RED HOTEL', *a, w=(24, 15, 15, 20)) + '\n' + row('03/17/2026', 'RED HOTEL REFUND', *b, w=(24, 15, 15, 20)) + '\nClosing Balance 300.00\n' + x
for own in ('Amount $', 'Amount ($)', 'Amount USD', 'Amount', 'Amount US$', 'Your Amount', 'Billed Amount', 'Net Amount'):
    for mid in ('Country', 'City', 'Rate', 'Type'):
        for other in ('Amount EUR', 'Amount €', 'EUR Amount', 'Original Amount', 'Foreign Amount', 'Amount (EUR)', 'Local Amount', 'EUR'):
            m = '1.1200' if mid == 'Rate' else 'France'
            either(f'fx {own} / {mid} / {other}', fx((own, mid, other), ('-56.00', m, '-50.00'), ('56.00', m, '50.00')), [-56.0, 56.0], None, 'USD')
            either(f'fx {other} / {mid} / {own}', fx((other, mid, own), ('-50.00', m, '-56.00'), ('50.00', m, '56.00')), [-56.0, 56.0], None, 'USD')

# 04 an @ is no exchange rate; 01 and after a page break
T4 = (('UPI/DR/681233148811/RED CAFE/redcafe@upi', 'UPI/REV/681233148811/RED CAFE/redcafe@upi'), ('ATM CASH @ RED MALL', 'ATM REVERSAL @ RED MALL'), ('FEE 1.5% CHARGE', 'FEE 1.5% REFUND'), ('SHOP @ 5TH AVE', 'SHOP @ 5TH AVE REFUND'), ('PAY alex@example.com', 'PAY alex@example.com REVERSED'), ('RATE CARD PRINTING', 'RATE CARD PRINTING REFUND'), ('EUR WIRE FEE', 'EUR WIRE FEE WAIVED'), ('FX FEE', 'FX FEE REFUND'), ('EXCHANGE CAFE', 'EXCHANGE CAFE REFUND'), ('CONVERTED SHOP', 'CONVERTED SHOP REFUND'), ('INTL FEE USD', 'INTL FEE USD REFUND'), ('1 @ 20.00 LUNCH', '1 @ 20.00 LUNCH REFUND'))
H4 = row('Date', 'Description', 'Debited', 'Credited', w=(43, 10, 12))
for a, b in T4:
    body = row('', a, '20.00', w=(43, 10, 12)) + '\n' + row('', b, '', '20.00', w=(43, 10, 12)) + '\n' + row('03/19/2026', 'Deposit', '', '125.00', w=(43, 10, 12)) + '\nClosing Balance 385.00\n'
    first = f'{CH}\nOpening Balance 300.00\n{H4}\n' + row('03/16/2026', 'ATM Withdrawal', '40.00', w=(43, 10, 12)) + '\n'
    either('undated ' + a, first + body, [-40.0, -20.0, 20.0, 125.0])
    for top in ('Checking Account 11122233\n', '', 'Page 2 of 2\n', 'Checking Account 11122233\nTransactions continued\n', 'Metro Bank   Statement of Account\nAccount 11122233\n'):
        for cont in ('', '03/16/2026 continued\n', '03/16/2026 (cont.)\n', 'Continued from previous page\n'):
            for h in (H4 + '\n', ''):
                either(f'undated on page two {a} | {top}|{cont}|{bool(h)}', first + '\f' + top + h + cont + body, [-40.0, -20.0, 20.0, 125.0])

# 05 a conversion under a purchase says nothing about the account
IB = '\nIBAN GB18DEMO60061622334455'
for head, col in (('Current Account', 'Net (£)'), ('Current Account £', 'Amount'), ('Current Account', 'Amount £'), ('Current Account (£)', 'Amount'), ('Sterling Current Account', 'Amount'), ('Current Account', '£'), ('Current Account\nAll amounts in £', 'Amount'), ('Current Account\nCurrency: £', 'Amount'), ('Current Account', 'Value in £'), ('Current Account', 'Amount')):
    for note in ('USD 25.00 converted at 1.25', '25.00 USD', 'USD 25.00', 'USD 25.00 @ 1.25', 'Original amount USD 25.00', '25.00 USD at 1.25', 'US$25.00 rate 1.25', '$25.00 converted at 1.25', 'Visa rate USD 25.00'):
        ls = [f"{'14/03/2025':<18}{'LINDEN BOOKS':<33}-20.00", ' ' * 18 + note, f"{'15/03/2025':<18}{'PARK HOTEL':<33}-40.00", ' ' * 18 + note.replace('25.00', '50.00')]
        either(f'conversion {head} | {col} | {note}', f"{head}{IB}\nOpening Balance 1000.00\n{'Date':<18}{'Description':<33}{col}\n" + '\n'.join(ls) + '\nClosing Balance 940.00\n', [-20.0, -40.0], None, 'GBP')

# 06 the day of the purchase in the text under the row
for h in ('Date Posted', 'Posting Date', 'Date', 'Post Date', 'Booked', 'Value Date'):
    for t in ('Transaction date: 14/03/2025', 'Transaction Date: 14 Mar 2025', 'Purchased on 14/03/2025', 'Purchase date 14 March 2025', 'Date of purchase: 14/03/2025', 'Tran date 14/03/2025', 'Made on 14/03/2025', 'Trans. date 14/03', 'Transaction made 14/03/2025', 'Card used on 14/03/2025', 'Txn 14/03/2025', 'Authorised 14/03/2025', 'Original date 14/03/2025'):
        if h == 'Date' and t.startswith('Authorised'):
            continue        # the page says that it goes by the date column there
        a = f"Credit Card Account (GBP)\nPrevious Balance 500.00\nPayment Due Date 12 April 2025\n{h:<18}{'Description':<39}Amount\n"
        either(f'under {h}: {t}', a + f"{'18/03/2025':<18}{'BAY HOTEL':<39}20.00\n{'':<18}{t}\nNew Balance 520.00\n", [-20.0], None, 'GBP', '2025-03-14')
        either(f'two lines {h}: {t}', a + f"{'18/03/2025':<18}BAY HOTEL\n{'':<18}{t:<39}20.00\nNew Balance 520.00\n", [-20.0], None, 'GBP', '2025-03-14')
        either(f'in the text {h}: {t}', a + f"{'18/03/2025':<18}{'BAY HOTEL ' + t:<49}20.00\nNew Balance 520.00\n", [-20.0], None, 'GBP', '2025-03-14')

# 07 every page prints its own month
GB = 'Current Account (GBP)\nOpening Balance 1000.00\n'
def months(style, ms, sep='\f'):
    out = GB
    for k, (m, d, a) in enumerate(ms):
        out += (sep if k else '') + style % m + f"\n{'Date':<18}{'Description':<33}Amount\n{d:<18}{'SHOP ' + 'ABCDE'[k]:<34}{a}\n"
    return out + 'Closing Balance 940.00\n'
for style in ('%s transactions', '%s', 'Transactions for %s', 'Statement for %s', '%s statement', 'Activity in %s'):
    for sep in ('\f', '\n'):
        for a, b, c, w in (('January 2024', 'December 2024', 'January 2025', ('14 Jan', '14 Dec', '14 Jan')), ('March 2023', 'March 2024', 'March 2025', ('14 Mar',) * 3), ('December 2023', 'December 2024', 'January 2025', ('14 Dec', '14 Dec', '14 Jan')), ('June 2024', 'July 2025', 'August 2025', ('14 Jun', '14 Jul', '14 Aug'))):
            t = months(style, ((a, w[0], '-10.00'), (b, w[1], '-20.00'), (c, w[2], '-30.00')), sep)
            y = lambda m: f"{m[-4:]}-{ {'Ja': '01', 'De': '12', 'Ma': '03', 'Ju': '06'}[m[:2]]}-14"
            either(f'months {style} {a} {b} {sep!r}', t, [-10.0, -20.0, -30.0], None, 'GBP', y(a))

# 08 a date over two lines
for a, b in (('04', 'June'), ('04', 'Jun'), ('June', '04'), ('Jun', '04'), ('04/', '06'), ('04 Jun', '2025'), ('04-', 'Jun'), ('04/06/', '2025'), ('4th', 'June'), ('04.', '06.')):
    for x in (f"{a}\n{b:<18}{'PINE HOTEL':<33}-30.00\n", f"{a:<18}{'PINE HOTEL':<33}-30.00\n{b}\n", f"{a:<18}PINE\n{b:<18}{'HOTEL':<33}-30.00\n"):
        t = f"Current Account (GBP)\nStatement period 20 May 2025 to 19 June 2025\nOpening Balance 1000.00\n{'Date':<18}{'Description':<33}Amount\n{'28 May':<18}{'HAY MARKET':<33}-20.00\n{x}Closing Balance 950.00\n"
        ninth.C[f'wrapped {a}|{b}|{x[:30]!r}'] = ([t], ('2025-05-28', '2025-06-04'))

# 09 a list of accounts at the top, in any order
def part(title, op, d, w, a, cl, no=''):
    return f'{title}{no}{US}\nOpening Balance {op}\n' + st('', [(d, w, a)]).split('\n', 2)[2].split('\n', 0)[0] if 0 else f"{title}{no}{US}\nOpening Balance {op}\n{'Date':<14}{'Description':<37}Amount\n{d:<14}{w:<37}{a}\nClosing Balance {cl}\n"
CK, SV = ('1000.00', '03/16/2026', 'FERN BOOKS', '-20.00', '980.00'), ('500.00', '03/18/2026', 'CLOUD BOOKS', '-30.00', '470.00')
LISTS = ('Combined Account Statement\nSavings Account 11223344       470.00\nChecking Account 55662211      980.00\n', 'Combined Statement\nSavings Account 11223344\nChecking Account 55662211\nAccount Activity\n', 'Your accounts\nChecking Account 55662211      980.00\nSavings Account 11223344       470.00\n', 'Accounts in this statement: Savings 11223344, Checking 55662211\n', '')
TWO = {}
for l_ in LISTS:
    for ct in (('Checking Account Activity', ''), ('Checking Account Activity', '\nAccount Number 55662211'), ('Checking Account 55662211', ''), ('CHECKING', ''), ('Checking Account Activity', '\nAccount 55662211'), ('Everyday Checking', '\nAccount ending in 2211')):
        for sep in ('', '\f'):
            c, s = part(ct[0], *CK, no=ct[1]), part('Savings Account 11223344', *SV)
            TWO[f'list {l_[:24]!r} {ct} {sep!r}'] = l_ + c + sep + s, 'cs'
            TWO[f'list turned {l_[:24]!r} {ct} {sep!r}'] = l_ + s + sep + c, 'sc'

# 10 a page counter on the line of the number
for no in ('Account Number: 55662211', 'Account Number: XXXX2211', 'Account: 5566 2211', 'Account Number 5566-2211', 'Acct No. 55662211', 'Checking Account 55662211'):
    for pg in ('1 of 1', '1/1', 'Page 1', '1', 'Page 1 of 1', '01', '1 of 12', '2026', '03/31/2026', '001'):
        either(f'counter {no} {pg}', st(f'Checking Account\n{no:<66}{pg}{US}', [('03/16/2026', 'FERN BOOKS', '-20.00')]), [-20.0], '2211', 'USD', None, 'CHECKING')

# 11 two banks
def cu(name, rt, no, o, d, w, a, c):
    return f"{name}\nMembership Savings\n{rt}{no}Currency: USD\nOpening Balance {o}\n{'Date':<14}{'Description':<37}Amount\n{d:<14}{w:<37}{a}\nClosing Balance {c}\n"
for n1, n2, r1, r2 in (('NORTH FEN CREDIT UNION', 'GARDEN BAY CREDIT UNION', 'Routing Number 111110332\n', 'Routing Number 222227598\n'), ('NORTH FEN CREDIT UNION', 'GARDEN BAY CREDIT UNION', '', ''), ('FEN CREDIT UNION', 'FEN CREDIT UNION', 'Routing Number 111110332\n', 'Routing Number 222227598\n'), ('First Bank', 'Second Bank', '', '')):
    for no1, no2 in (('Account Number 84172211\n', ''), ('', 'Account Number 84172211\n'), ('', '')):
        ninth.C[f'two banks {n1} {n2} {bool(r1)} {no1}{no2}'] = ([cu(n1, r1, no1, '25.00', '03/16/2026', 'TRANSFER TO CHECKING', '-20.00', '5.00'), cu(n2, r2, no2, '5.00', '03/20/2026', 'PAYROLL DEPOSIT', '120.00', '125.00')], 'apart')

# D1, D2 a summary of all accounts before or after them
SUMS = ('Combined Account Summary\nOpening Balance 1500.00\nTotal Withdrawals 50.00\nClosing Balance 1450.00\n', 'Combined Account Summary\nChecking Account 55662211\nOpening Balance 1000.00\nTotal Withdrawals 20.00\nClosing Balance 980.00\nSavings Account 11223344\nOpening Balance 500.00\nTotal Withdrawals 30.00\nClosing Balance 470.00\n',
        'Summary\nBeginning Balance 1500.00\nDeposits 0.00\nWithdrawals 50.00\nEnding Balance 1450.00\n')
for s_ in SUMS:
    c, s = part('Checking Account 55662211', *CK), part('Savings Account 11223344', *SV)
    TWO['QUIET sum first ' + s_[:50]] = s_ + c + s, 'cs'; TWO['QUIET sum last ' + s_[:50]] = c + s + s_, 'cs'
    TWO['QUIET sum on its own page ' + s_[:50]] = s_ + '\f' + c + '\f' + s, 'cs'


def two_right():
    """Each account with its own number, kind and row. -> how many are wrong"""
    import re
    from seventh import export, outcome
    bad = 0
    for name, (t, order) in TWO.items():
        files, doubts, asked = outcome([t]); r = files[0]['r']
        got = [(re.search(r'<ACCTID>(\S*?)\s', x)[1][-4:], re.search(r'<ACCTTYPE>(\w+)', x)[1], re.findall(r'<TRNAMT>(\S+)', x)) for _, x in ((n, x.decode()) for n, x in export.import_files([('a', r)], 'ofx'))]
        want = {'c': ('2211', 'CHECKING', ['-20.00']), 's': ('3344', 'SAVINGS', ['-30.00'])}
        ok = asked and not name.startswith('QUIET') or not asked and [g[1:] for g in got] == [want[k][1:] for k in order] and all(g[0] == want[k][0] or g[0] == '0000' or not re.search('2211', t) or 'CHECKING' in name and g[0] != '3344' for g, k in zip(got, order))
        if not ok:
            bad += 1; print('WRONG |', name, '|', 'asked' if asked else 'silent', got, [d['text'][:100] for d in doubts][:2])
    return bad


if __name__ == '__main__':
    import sys
    n = two_right(); print(f'{len(TWO) - n} of {len(TWO)} files with two accounts right')
    try:
        judge('eleventh review')
    except SystemExit as e:
        sys.exit(e.code or bool(n))
