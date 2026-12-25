"""The twelfth outside review: every statement it saw go wrong, relatives of each, and ordinary ones beside them that must be saved without a question.
Everything here is invented. Usage: python3 twelfth.py. Exit code 1 when one is wrong and silent, or stopped for nothing."""
import ninth
from ninth import ask, either, judge, plain, row
from eleventh import TWO, part, two_right
ninth.C.clear(); TWO.clear()
US = '\nCurrency: USD'
CH = 'Checking Account 33445566' + US
DC = lambda *r, w=(39, 10, 12): '\n'.join(row(*x, w=w) for x in r)
HD = ('Date', 'Description', 'Debited', 'Credited')
def book(mid, o, c, head=CH, first=('03/16/2026', 'ATM WITHDRAWAL REF 112', '40.00'), last=('03/18/2026', 'PAYROLL DEPOSIT', '', '125.00'), hd=HD):
    return f'{head}\nOpening Balance {o}\n' + DC(hd, first) + '\n' + mid + '\n' + DC(last) + f'\nClosing Balance {c}\n'

# 01 the account's own currency beside an amount is no foreign money
for a, b in (('WIRE TRANSFER', 'WIRE REVERSAL'), ('CARD PURCHASE LAGOON HOTEL', 'LAGOON HOTEL REFUND'), ('ATM', 'ATM'), ('SHOE SHOP', 'SHOE SHOP RETURN'), ('INTL FEE', 'INTL FEE BACK')):
    for f in ('USD {}', '{} USD', 'US$ {}', 'US${}', '${}', '$ {}', 'US $ {}', '{} US DOLLARS', 'US DOLLARS {}', '{}'):
        for v in ('2,400.00', '80.00'):
            x = f.format(v)
            for p, q in ((DC(('', a, x), w=(39, 10, 12)), DC(('', b, '', x), w=(39, 10, 12))), (f"{'':14}{a:<30}{x:>19}", f"{'':14}{b:<30}{x:>33}")):
                either(f'own money {a} {x}', book(p + '\n' + q, '5500.00', '5585.00'), [-40.0, -float(v.replace(',', '')), float(v.replace(',', '')), 125.0], '5566', 'USD')
for cur, sym in (('GBP', '£'), ('EUR', '€'), ('CAD', 'C$'), ('INR', '₹'), ('AUD', 'A$')):
    for f in ('{c} 80.00', '80.00 {c}', '{s}80.00', '{s} 80.00'):
        x = f.format(c=cur, s=sym)
        either(f'own money {x}', book(DC(('', 'LAGOON HOTEL', x), ('', 'LAGOON HOTEL REVERSAL', '', x)), '500.00', '585.00', head=f'Checking Account 33445566\nCurrency: {cur}'), [-40.0, -80.0, 80.0, 125.0], None, cur)
for d1, d2 in (('*03/02/2026', '*03/03/2026'), ('', ''), ('2', '3'), ('Mar 2nd', 'Mar 3rd')):
    for f in ('{} USD', 'USD {}', '${}'):
        for g in ('{}', f):
            t = 'Everyday Checking Account\nStatement period 03/01/2026 - 03/31/2026\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                                   Amount\n' + '\n'.join(f'{d:<14}{s:<34}{x:>16}' for d, s, x in ((d1, 'LAGOON HOTEL', f.format('-80.00')), (d2, 'LAGOON HOTEL REVERSAL', f.format('80.00')), ('03/04/2026', 'RIVER CAFE', g.format('-25.47')), ('03/12/2026', 'BARN GROCER', g.format('-36.10')), ('03/20/2026', 'ORIEL MARKET', g.format('-12.25')))) + '\nClosing Balance 926.18\n* Transactions conducted at a branch.\n'
            either(f'own money, days {d1} {f} {g}', t, [-80.0, 80.0, -25.47, -36.1, -12.25], None, 'USD')
for note in ('EUR 18.20', '18.20 EUR', 'EUR 18.20 @ 1.0989', 'FOREIGN AMOUNT EUR 18.20', 'EXCHANGE RATE 1.0989', '18.20 EUROS', '€18.20'):       # what it cost abroad, twice the same: nothing is missing
    plain('foreign money under rows ' + note, f'{CH}\nOpening Balance 500.00\n' + DC(HD, ('03/16/2026', 'PARIS CAFE', '20.00')) + f"\n{'':14}{note}\n" + DC(('03/17/2026', 'PARIS CAFE REFUND', '', '20.00')) + f"\n{'':14}{note}\n" + DC(('03/18/2026', 'ROME CAFE', '20.00')) + f"\n{'':14}{note}\nClosing Balance 480.00\n", [-20.0, 20.0, -20.0], '5566', 'USD')

# 02 a number in groups, set far apart; page counters are tested in eleventh.py
for no, end in (('1234   5678   2211', '2211'), ('1234    5678    2211', '2211'), ('1234     5678     2211', '2211'), ('12   3456   7890   2211', '2211'), ('0012   3456   2211', '2211'), ('XXXX   XXXX   2211', '2211'), ('****   ****   ****   2211', '2211'), ('123   4567   2211', '2211'), ('1234 5678 2211', '2211'), ('1234 5678   2211', '2211'), ('1234-5678   2211', '2211'), ('5678   2211', '2211'), ('XXXX    2211', '2211'), ('12-34-56   78992211', '2211')):
    for tail in ('', '          1 of 1', '              Page 1', '            2'):
        either(f'groups {no}{tail}', f'Checking Account\nAccount Number: {no}{tail}{US}\nOpening Balance 1000.00\nDate          Description                             Amount\n03/16/2026    FERN BOOKS                              -20.00\nClosing Balance 980.00\n', [-20.0], end, 'USD')

# 03 one cent is a difference
for o, mid, c, am in (('500.00', (('INTEREST CREDIT', '', '0.01'),), '585.01', (.01,)), ('500.00', (('CARD ROUND UP', '0.01'),), '584.99', (-.01,)), ('500.00', (('CARD PURCHASE RED HOTEL', '195.01'), ('REFUND RED HOTEL', '', '195.00')), '584.99', (-195.01, 195.0)), ('500.00', (('CARD PURCHASE RED HOTEL', '195.00'), ('REFUND RED HOTEL', '', '195.01')), '585.01', (-195.0, 195.01)), ('500.00', (('CARD ROUND UP', '0.02'),), '584.98', (-.02,))):
    for big in (0, 700, 12345, 99999.5, 1234567.25, 9876543.21):
        t = book(DC(*(('', *m) for m in mid)), f'{float(o) + big:.2f}', f'{float(c) + big:.2f}')
        either(f'cent {mid} {big}', t, [-40.0, *am, 125.0], '5566', 'USD')
        d = book(DC(*(('03/16/2026', *m) for m in mid)), f'{float(o) + big:.2f}', f'{float(c) + big:.2f}')
        plain(f'cent, dated {mid} {big}', d, [-40.0, *am, 125.0], '5566', 'USD')
    B = lambda *r: DC(*r, w=(37, 12, 14))
    for off in (.01, -.01):
        ask(f'cent in the balances {mid} {off}', f'{CH}\nOpening Balance 500.00\n' + B(('Date', 'Description', 'Amount', 'Balance'), ('03/16/2026', 'ATM WITHDRAWAL', '-40.00', '460.00'), ('03/17/2026', 'CAFE', '-20.00', f'{440 + off:.2f}'), ('03/18/2026', 'DEPOSIT', '100.00', f'{540 + off:.2f}')) + f'\nClosing Balance {540 + off:.2f}\n')

# 04 what the page says about 'approved' goes before what the word usually means
SW = (30, 10, 12, 19)
def st4(col, a, b, end='', bal='Available Balance', w=SW, c=''):
    return f'{CH}\nOpening Balance 500.00\n' + '\n'.join(row(*x, w=w) for x in (('Date', 'Description', col, 'Amount', bal), ('03/16/2026', 'ATM WITHDRAWAL', a, '-40.00', '460.00'), ('03/17/2026', 'RED HOTEL', b, '-70.00', '390.00'))) + f'\n{c}{end}\n'
for end in ('Approved transactions are pending until settlement.', 'Approved items have not yet settled.', 'Approved = awaiting settlement', 'Approved: not yet posted', 'Approved transactions may change before they post.', 'Transactions shown as Approved are not final.', 'Items with status Approved have not been posted.', 'Approved means the merchant has not collected the payment yet.', '"Approved" purchases are still pending.', 'Approved purchases will post in 1 to 3 days.'):
    for bal in ('Available Balance', 'Balance'):
        for c in ('', 'Closing Balance 390.00\n'):
            ask(f'approved: {end} {bal} {bool(c)}', st4('Status', 'Settled', 'Approved', end, bal, c=c))
for word in ('Confirmed', 'Complete', 'Processed', 'Paid'):
    ask('legend against ' + word, st4('Status', 'Posted', word, f'{word} transactions are pending until settlement.', 'Balance'))
for a, b, end in (('X', '', 'Only items marked X have posted.'), ('X', '', ''), ('Yes', '', ''), ('✓', '', ''), ('Y', '', 'Y = posted'), ('X', '', 'X marks posted items'), ('TRUE', 'FALSE', ''), ('True', 'False', ''), ('1', '0', ''), ('Yes', 'No', ''), ('03/17', '', ''), ('T', 'F', ''), ('Yes', '-', ''), ('Yes', 'Not yet', '')):
    for col in ('Posted', 'Cleared', 'Settled'):
        ask(f'{col}: {a}/{b} {end}', st4(col, a, b, end, 'Balance'))
for a, b in (('FALSE', 'TRUE'), ('False', 'True'), ('', 'X'), ('No', 'Yes'), ('0', '1'), ('F', 'T'), ('N', 'Y'), ('', 'TRUE'), ('-', 'Yes'), ('', 'P')):
    for col in ('Pending', 'Is Pending', 'On Hold', 'Pending?'):
        ask(f'{col}: {a}/{b}', st4(col, a, b, '', 'Balance', (28, 12, 12, 19)))
for col, a in (('Posted', 'X'), ('Posted', 'Yes'), ('Cleared', 'TRUE'), ('Pending', 'FALSE'), ('Pending', 'No'), ('Status', 'Approved'), ('Status', 'Settled')):
    plain(f'all done {col} {a}', st4(col, a, a, '', 'Balance', c='Closing Balance 390.00\n'), [-40.0, -70.0], '5566', 'USD')
plain('approved, and a harmless note', st4('Status', 'Approved', 'Approved', 'Approved transactions have been posted to your account.', 'Balance', c='Closing Balance 390.00\n'), [-40.0, -70.0], '5566', 'USD')

# 05 the day of the page before goes on: a blank line, a column of words behind the amounts
def paged(top, gap, br, mid=(('', 'ATM WITHDRAWAL REF 113', '20.00'), ('', 'ATM REVERSAL REF 113', '', '20.00')), glue='\f', foot='', last=True):
    b = lambda s, x: f'{s:<78}{x}' if br else s
    L = lambda x, tail: b(row(*x, w=(39, 10, 12)), tail)
    out = f'{CH}\nOpening Balance 500.00\n' + L(HD, br and br[0]) + '\n' + L(('03/16/2026', 'ATM WITHDRAWAL REF 112', '40.00'), br and br[1]) + foot + '\n' + glue
    out += top.replace('HEAD', L(HD, br and br[0])) + gap[0] + '\n'.join(L(m, br and br[1]) for m in mid) + '\n' + gap[1]
    return out + (L(('03/18/2026', 'PAYROLL DEPOSIT', '', '125.00'), br and br[2]) + '\n' if last else '') + f'Closing Balance {585 if last else 460}.00\n'
for br in (None, ('Branch', 'West End', 'Main Office'), ('Location', 'New York NY', 'Lake City WA'), ('Channel', 'Online', 'Counter'), ('Code', 'A12', 'B07'), ('Branch', 'West End Mall 14', 'Main Office')):
    for gap in (('', ''), ('', '\n'), ('\n', ''), ('\n', '\n'), ('', '\n\n')):
        for top in ('HEAD\n03/16/2026 continued\n', 'HEAD\n', '', '03/16/2026 continued\n', 'Page 2 of 2\nHEAD\n', 'Checking Account 33445566\nHEAD\n'):
            for foot in ('', '\nPage 1 of 2', '\nContinued on next page'):
                either(f'goes on {br} {gap} {top!r} {foot!r}', paged(top, gap, br, foot=foot), [-40.0, -20.0, 20.0, 125.0], '5566')
        either(f'goes on, no other row {br} {gap}', paged('HEAD\n03/16/2026 continued\n', gap, br, last=False), [-40.0, -20.0, 20.0], '5566')
    for gap in ('\n', '\n\n'):       # on one page, a blank line before the next day
        either(f'one page {br} {gap!r}', paged('', ('', gap), br, glue=''), [-40.0, -20.0, 20.0, 125.0], '5566')
        either(f'one page, blank line above {br} {gap!r}', paged('', (gap, gap), br, glue=''), [-40.0, -20.0, 20.0, 125.0], '5566')

# 06 a number is the only text
for a, b in (('12341119', '12341120'), ('1119', '1120'), ('#1119', '#1120'), ('0001119', '0001119'), ('12-341119', '12-341120'), ('REF 1119', 'REF 1120'), ('A1119', 'A1120'), ('1119 77', '1120 78')):
    for head in ('Reference', 'Check No', 'Description', 'Ref No'):
        for br in (None, ('Branch', 'West End', 'Main Office')):
            either(f'number only {a} {head} {bool(br)}', book(DC(('', a, '20.00'), ('', b, '', '20.00')), '500.00', '585.00', first=('03/16/2026', '12341118', '40.00'), last=('03/18/2026', 'CASH DEPOSIT', '', '125.00'), hd=('Date', head, 'Debited', 'Credited')), [-40.0, -20.0, 20.0, 125.0], '5566')

# 07 the day of the purchase, wherever it stands under the row
CARD = 'Credit Card Account (GBP)\nPrevious Balance 500.00\nPayment Due Date 12 April 2025\n'
def under(note, h='Posting Date', d='18/03/2025', cols=None, card=CARD, more=''):
    return card + f"{h:<18}{'Description':<41}Amount\n{d:<18}{'BAY HOTEL':<41}20.00\n{note}\n{more}New Balance 520.00\n"
IN = ' ' * 18
for lab in ('Transaction date & time', 'Transaction Date/Time', 'Transaction date and time', 'Date and time of transaction', 'Date & time of purchase', 'Purchase date (local time)', 'Purchase date/time', 'Transaction timestamp', 'Trans date time', 'Transaction date (UK)', 'Transaction date', 'Purchase Date', 'Date of purchase', 'Purchased', 'Purchased at', 'Transacted on', 'Date transacted', 'Card transaction date', 'Payment made on', 'Payment date', 'Date of transaction'):
    for v in ('14/03/2025 16:09', '14/03/2025', '14 Mar 2025 16:09', '14 March 2025', '16:09 14/03/2025'):
        for sep in (': ', ' ', ' - '):
            for ind in (IN, '', '  '):
                either(f'made on {lab}{sep}{v} {len(ind)}', under(ind + lab + sep + v), [-20.0], None, 'GBP', '2025-03-14')
for lab in ('Purchase Date', 'Transaction date', 'Date of purchase', 'Transaction Date:', 'Trans date'):
    for a, b in ((IN, IN), (IN, ''), ('', ''), (IN, IN + '  '), (IN, ' ' * 34)):
        for v in ('14/03/2025', '14 Mar 2025', '14/03', '14/03/2025 16:09'):
            either(f'label above its day {lab} {v} {len(a)} {len(b)}', under(f'{a}{lab}\n{b}{v}'), [-20.0], None, 'GBP', '2025-03-14')
for h2 in ('Transaction Date', 'Purchase Date', 'Date of purchase', 'Tran Date'):
    for v in ('14/03/2025', '14 Mar 2025', '14/03'):
        for x in ('', '14/03/2025' if 0 else ''):
            either(f'second column, a line lower {h2} {v}', CARD + f"{'Posting Date':<18}{'Description':<24}{h2:<20}Amount\n{'18/03/2025':<18}{'BAY HOTEL':<24}{'':<21}20.00\n{'':<42}{v}\nNew Balance 520.00\n", [-20.0], None, 'GBP', '2025-03-14')
            either(f'second column, a line higher {h2} {v}', CARD + f"{'Posting Date':<18}{'Description':<24}{h2:<20}Amount\n{'':<42}{v}\n{'18/03/2025':<18}{'BAY HOTEL':<24}{'':<21}20.00\nNew Balance 520.00\n", [-20.0], None, 'GBP', '2025-03-14')
for note in (IN + 'Arrival date 14/03/2025', IN + 'Stay 14/03/2025 to 16/03/2025', IN + 'Invoice date 14/03/2025', IN + 'Reference 14032025', IN + 'Transaction date: 18/03/2025', IN + 'Transaction date & time: 18/03/2025 16:09'):
    plain('another day under a row ' + note.strip(), under(note, 'Transaction Date'), [-20.0], None, 'GBP', '2025-03-18')

# 08 the page says how it writes its dates
for say in ('Transaction dates are in DD/MM/YYYY format.', 'Dates are shown as DD/MM/YYYY.', 'Date format: DD/MM/YYYY', 'All dates DD/MM/YY', 'Dates are in day/month/year order.'):
    for lab in ('Transaction date: ', 'Purchase date ', 'Transaction date & time: '):
        either(f'turned {say} {lab}', under(IN + lab + '04/03/2025', d='03/04/2025', card=CARD.replace('12 April', '19 April').replace('(GBP)\n', f'(GBP)\n{say}\n')), [-20.0], None, 'GBP', '2025-03-04')
either('turned, no format printed', under(IN + 'Transaction date: 04/03/2025', d='03/04/2025', card=CARD.replace('12 April', '19 April')), [-20.0], None, 'GBP', '2025-03-04')

# 09 days that stand on lines of their own
GB = 'Current Account (GBP)\nMay 2025 Statement\nOpening Balance 1000.00\nDate              Description                      Amount\n'
for a, b in (('14 May 2025', 'Friday, 16 May 2025'), ('14 May 2025', 'Friday 16 May 2025'), ('14 May 2025', 'Fri 16 May'), ('14 May', '16'), ('14 May 2025', '16th May 2025'), ('14 May 2025', 'FRIDAY 16 MAY'), ('Wednesday, 14 May 2025', 'Friday, 16 May 2025'), ('14 May 2025', 'Friday, May 16, 2025'), ('14 May 2025', '16th'), ('14 May 2025', 'Fri 16'), ('14 May 2025', 'Friday 16th'), ('14 May 2025', 'Fri, 16.05.2025'), ('14 May 2025', '* 16 May 2025'), ('14 May 2025', '16.5.'), ('14 May 2025', '(16 May 2025)'), ('14 May 2025', 'Friday, the 16th of May 2025'), ('14 May 2025', '2025 May 16'), ('14 May 2025', '16 May 2025'), ('14 May 2025', 'Friday')):
    for ind in (18, 4, 0):
        for one in (True, False):
            t = GB + (f"{a}\n{'':<{ind}}{'LAKE FARM':<{51 - ind}}-20.00\n" if one else f"{a:<18}{'LAKE FARM':<33}-20.00\n") + f"{b}\n{'':<{ind}}{'FERN GATE':<{51 - ind}}-30.00\nClosing Balance 950.00\n"
            ninth.C[f'day alone {a}|{b}|{ind}|{one}'] = ([t], ('2025-05-14', '2025-05-16') if b != 'Friday' else 'ask')
    t = GB + f"{a}\n{'':<18}{'LAKE FARM':<33}-20.00\n{'':<18}{'LAKE SHOP':<33}-10.00\n{b}\n{'':<18}{'FERN GATE':<33}-30.00\nClosing Balance 940.00\n"
    ninth.C[f'day alone, two rows {a}|{b}'] = ([t], ('2025-05-14', '2025-05-14', '2025-05-16') if b != 'Friday' else 'ask')
plain('day alone, plain', GB + f"14 May 2025\n{'':<18}{'LAKE FARM':<33}-20.00\n16 May 2025\n{'':<18}{'FERN GATE':<33}-30.00\nClosing Balance 950.00\n", [-20.0, -30.0], None, 'GBP', '2025-05-14')

# 10 the heading of a month, however long
for style in ('Transactions for the month of %s', 'Account activity for the month of %s', 'Here is a list of your transactions in %s', 'Transactions posted to your account during the month of %s', 'Your transactions - month ending %s', '%s', 'MONTH OF %s', 'For the month of: %s', 'Transactions (%s)', 'Summary of all activity in the calendar month %s'):
    for a, b, c in (('January 2024', 'December 2024', 'January 2025'), ('Jan 2024', 'Dec 2024', 'Jan 2025'), ('January, 2024', 'December, 2024', 'January, 2025'), ('JANUARY 2024', 'DECEMBER 2024', 'JANUARY 2025')):
        t = 'Current Account (GBP)\nOpening Balance 1000.00\n' + ''.join(style % m + f"\n{'Date':<18}{'Description':<33}Amount\n{d:<18}{s:<33}{v}\n" for m, d, s, v in ((a, '14 Jan', 'GAS STATION', '-10.00'), (b, '14 Dec', 'SUGAR PINE', '-20.00'), (c, '14 Jan', 'BOOK SHOP', '-30.00'))) + 'Closing Balance 940.00\n'
        ninth.C[f'month {style} {a}'] = ([t], ('2024-01-14', '2024-12-14', '2025-01-14'))

# 11 'US $' with a space
FX = 'Opening Balance 1000.00\nDate          Description                         {}\n16/03/2026    FERN BOOKS                              -20.00\nClosing Balance 980.00\n'
for who in ('Current Account\nIBAN GB18DEMO60061622334455\n', 'Foreign Currency Account\nBSB 123-456\nAccount Number 12345678\n', 'Current Account\nIBAN DE18100616223344550000\n', 'Current Account\nSort Code 12-34-56\n'):
    for s, cur in (('US $', 'USD'), ('U.S. $', 'USD'), ('US$', 'USD'), ('U.S. Dollars', 'USD'), ('US dollar', 'USD'), ('USD', 'USD'), ('CA $', 'CAD'), ('NZ $', 'NZD'), ('HK $', 'HKD'), ('US-$', 'USD'), ('American dollars', 'USD')):
        for say in ('All figures in {}\n', 'Foreign Currency Current Account - {}\n', '{} Account\n', 'Currency: {}\n', 'Amounts are shown in {}\n', ''):
            for col in ('Amount (' + s + ')', 'Amount', 'Amount ' + s):
                if say or col != 'Amount':
                    either(f'{who[:20]!r} {say.format(s)!r} {col}', who + say.format(s) + FX.format(col), [-20.0], None, cur)

# 12 a title for two kinds says nothing about one account
CK, SV = ('1000.00', '03/16/2026', 'FERN BOOKS', '-20.00', '980.00'), ('500.00', '03/18/2026', 'CLOUD BOOKS', '-30.00', '470.00')
for title in ('Savings & Checking Account Statement', 'Savings / Checking Account Summary', 'Savings and Checking Statement', 'Checking & Savings Account Statement', 'Checking/Savings Statement', 'Combined Savings, Checking and Loan Statement', 'Statement of Savings & Checking', 'SAVINGS + CHECKING', 'Savings-Checking Account Statement', 'Savings or Checking Account', 'Savings Checking Statement', 'Statement of accounts'):
    for ct in ('Checking Account 55662211', 'Everyday Checking 55662211', 'CHECKING 55662211'):
        c, s = part(ct, *CK), part('Savings Account 11223344', *SV)
        for sep in ('', '\f'):
            TWO[f'QUIET {title} {ct} {sep!r}'] = title + '\n' + c + sep + s, 'cs'; TWO[f'QUIET turned {title} {ct} {sep!r}'] = title + '\n' + s + sep + c, 'sc'
        plain(f'one of two kinds {title} {ct}', title + '\n' + c, [-20.0], '2211', 'USD', None, 'CHECKING')
    plain(f'the other of two kinds {title}', title + '\n' + s, [-30.0], '3344', 'USD', None, 'SAVINGS')
    if 'accounts' not in title:
        either(f'nothing but the title {title}', title + '\n' + part('Account 55662211', *CK), [-20.0], '2211', 'USD', None, 'CHECKING')

# 13 shares of one member, however their number is written
def share(head, o, d, w, a, c, kind='Savings Account'):
    return f"MINT BAY CREDIT UNION\nMember Account Number 87654321\n{kind}\n{head}{US}\nOpening Balance {o}\n{'Date':<14}{'Description':<39}Amount\n{d:<14}{w:<38}{a}\nClosing Balance {c}\n"
for a, b in (('S-01', 'S-02'), ('S01', 'S02'), ('S 01', 'S 02'), ('01', '02'), ('S.01', 'S.02'), ('S/01', 'S/02'), ('#01', '#02'), ('0001-S', '0002-S'), ('01S', '02S'), ('A', 'B'), ('SAV-1', 'SAV-2'), ('S-0001', 'S-0002'), ('00-01', '00-02'), ('S1', 'S10')):
    for lab in ('Share ID {}', 'Share {}', 'Share ID: {}', 'Suffix {}', 'Sub-account {}', 'Share Number {}', 'Share No. {}', 'Account ID {}', 'ID {}'):
        ninth.C[f'shares {lab.format(a)}'] = ([share(lab.format(a), '25.00', '03/16/2026', 'FERN BOOKS', '-20.00', '5.00'), share(lab.format(b), '5.00', '03/20/2026', 'PAYROLL DEPOSIT', '120.00', '125.00')], 'apart')

# 14, 15 two banks; what a batch knows about its bank must not be lost
def cu(name, rt, no, o, d, w, a, c, kind='Membership Savings'):
    return f"{name}{kind}\n{rt}{no}Currency: USD\nOpening Balance {o}\n{'Date':<14}{'Description':<37}Amount\n{d:<14}{w:<37}{a}\nClosing Balance {c}\n"
for n1, n2 in (('NORTH FEN CREDIT UNION', 'GARDEN BAY CREDIT UNION'), ('FOX RIVER BANK', 'BLUE ISLE BANK'), ('Fox River Bank, N.A.', 'Blue Isle Savings Bank'), ('First National Bank', 'Second National Bank'), ('Bank of Fen', 'Bank of Isle')):
    for no in ('Account Number XXXX2211\n', 'Account ending in 2211\n', 'Account ****2211\n', 'Account Number: ...2211\n'):
        ninth.C[f'masked {n1} {no}'] = ([cu(n1 + '\n', '', no, '25.00', '03/16/2026', 'TRANSFER TO CHECKING', '-20.00', '5.00'), cu(n2 + '\n', '', no, '5.00', '03/19/2026', 'PAYROLL DEPOSIT', '120.00', '125.00')], 'apart')
import itertools
R1, R2, NO = 'Routing Number 111110332\n', 'Routing Number 222227598\n', 'Account Number 99432211\n'
A = ('140.00', '03/14/2026', 'BOOK SHOP', '-15.00', '125.00'); B = ('125.00', '03/16/2026', 'TRANSFER TO SAVINGS', '-120.00', '5.00'); D = ('5.00', '03/18/2026', 'SALARY DEPOSIT', '240.00', '245.00')
THREE = {}
for tag, trio in (('routing', (('', '', NO, A), ('', R1, NO, B), ('', R2, '', D))), ('routing first', (('', R1, NO, A), ('', '', NO, B), ('', R2, '', D))), ('names', (('', '', NO, A), ('FOX RIVER BANK\n', '', NO, B), ('BLUE ISLE BANK\n', '', '', D))), ('names first', (('FOX RIVER BANK\n', '', NO, A), ('', '', NO, B), ('BLUE ISLE BANK\n', '', '', D))), ('masked', (('', '', NO, A), ('FOX RIVER BANK\n', '', NO, B), ('BLUE ISLE BANK\n', '', NO.replace('9943', 'XXXX'), D)))):
    for order in itertools.permutations(range(3)):
        THREE[f'three files, {tag}, {order}'] = [cu(trio[k][0], trio[k][1], trio[k][2], *trio[k][3], kind='Checking Account') for k in order]
ninth.C['months of one bank'] = ([cu('FOX RIVER BANK\n', R1, NO, *A, kind='Checking Account'), cu('FOX RIVER BANK\n', R1, NO, *B, kind='Checking Account')], 'joined')

# 16 one payment in two reports, days apart, with one number
def rep(kind, o, rows, c):
    return f"Checking Account 99432211{US}\nOpening Balance {o}\n{kind:<19}{'Description':<42}Amount\n" + '\n'.join(f'{d:<19}{t:<40}{a:>9}' for d, t, a in rows) + f'\nClosing Balance {c}\n'
for idt in ('TXN ID F2NX813K', 'TXN F2NX813K', 'REF F2NX-813K', 'ID F2N813', 'CONF# AB12CD', 'REF 7K81', 'AUTH 813K22', 'REF 749471', 'TRACE NO 0813', 'F2NX813K'):
    for d2 in ('03/20/2026', '03/19/2026', '03/24/2026', '03/27/2026', '04/02/2026'):
        for k1, k2 in (('Transaction Date', 'Posting Date'), ('Date', 'Date'), ('Purchase Date', 'Date')):
            if d2 > '03/24/2026' and not any(ch.isdigit() for ch in idt.split()[-1][:3]) and k1 == 'Date':
                continue
            ask(f'overlap {idt} {d2} {k1}', rep(k1, '1000.00', [('03/12/2026', 'BOOK SHOP', '-14.00'), ('03/14/2026', 'TERRACE HOTEL ' + idt, '-100.00')], '886.00'), rep(k2, '986.00', [(d2, 'TERRACE HOTEL ' + idt, '-100.00'), ('04/04/2026', 'SPRUCE SHOP', '-30.00')], '856.00'))
JOIN = [('03/12/2026', 'BOOK SHOP', '-14.00'), ('03/14/2026', 'GYM MEMBERSHIP', '-100.00')], [('04/14/2026', 'GYM MEMBERSHIP', '-100.00'), ('04/16/2026', 'SPRUCE SHOP', '-30.00')]
ninth.C['a payment every month'] = ([rep('Date', '1000.00', JOIN[0], '886.00'), rep('Date', '886.00', JOIN[1], '756.00')], 'joined')


# seen on the way: a sort code is no date, and it must not say that 02/03/2026 is 3 February
for code in ('12-34-56', '40-47-84', '20-00-00', '09-01-28', '01-02-03', '11-12-31', '04-00-04', '12–34–56'):
    for lay in ('Sort Code {}', 'Sort Code: {}  Account Number: 12345678', 'Sort code   Account number\n{}    12345678', 'Statement for sort code {} account 12345678', '{} 12345678', '12345678 {}', 'Account Name          Sort Code      Account Number      Statement period\nA HOLDER              {}       12345678            1 March to 31 March'):
        for d1, d2, want in (('02/03/2026', '05/03/2026', ('2026-03-02', '2026-03-05')), ('16/03/2026', '17/03/2026', ('2026-03-16', '2026-03-17')), ('02 Mar', '05 Mar', None)):
            for cur in ('', '£'):
                t = f"Current Account\n{lay.format(code)}\nOpening Balance {cur}1000.00\n{'Date':<14}{'Description':<36}Amount\n{d1:<14}{'FERN BOOKS':<36}-20.00\n{d2:<14}{'FERN GATE':<36}-10.00\nClosing Balance {cur}970.00\n"
                ninth.C[f'sort code {code} {lay!r} {d1} {cur}'] = ([t], want or 'ask') if want else ([t.replace('Opening', '2 March 2026 to 31 March 2026\nOpening')], ('2026-03-02', '2026-03-05'))
# the same statements under column headings nobody has a word for: nothing may be lost there either
for k, (texts, want) in list(ninth.C.items()):
    if any('Debited' in t for t in texts) and (want == 'ask' or isinstance(want, tuple) and len(want) > 5):
        ninth.C['own headings, ' + k] = ([t.replace('Debited ', 'Taken   ').replace('Credited', 'Given   ') for t in texts], want)


def three_right():
    from seventh import export, outcome
    bad = 0
    for name, texts in THREE.items():
        files, doubts, asked = outcome(texts)
        got = sorted(sorted(t['amount'] for t in g['txs']) for g in export.by_account([(str(k), f['r']) for k, f in enumerate(files)]))
        if not asked and any(240.0 in g and len(g) > 1 for g in got):
            bad += 1; print('WRONG |', name, '|', got)
        if any(g == [-15.0] for g in got) and not asked:
            print('note  |', name, 'the two months were not joined', got)
    return bad


if __name__ == '__main__':
    import sys
    n = two_right(); print(f'{len(TWO) - n} of {len(TWO)} files with two accounts right')
    m = three_right(); print(f'{len(THREE) - m} of {len(THREE)} batches of three right')
    try:
        judge('twelfth review')
    except SystemExit as e:
        sys.exit(e.code or bool(n or m))
