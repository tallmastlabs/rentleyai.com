"""The ninth outside review: statements it saved wrong without a question, with relatives, and ordinary ones that must be saved."""
import re, sys
sys.path[:0] = [__file__.rsplit('/', 1)[0] or '.']
from seventh import outcome, export
C = {}


def plain(name, texts, amounts, ending=None, cur=None, day=None, kind=None):
    C[name] = (texts if isinstance(texts, list) else [texts], (amounts, ending, cur, day, kind))


def ask(name, *texts):
    C[name] = (list(texts), 'ask')


def either(name, texts, amounts, ending=None, cur=None, day=None, kind=None):
    """Right, or asked about: never wrong and silent. No currency at all is asked about before an OFX file is made."""
    C[name] = (texts if isinstance(texts, list) else [texts], (amounts, ending, cur, day, kind, 'or ask'))


def row(d, t, *a, w=(37, 10, 14)):
    return f'{d:<14}{t:<{w[0]}}' + ''.join(f'{x:>{n}}' for x, n in zip(a, w[1:]))


def st(head, rows, o='1000.00', c='980.00', cols=('Amount',), date='Date', end='', w=(37, 10, 14)):
    return f'{head}\nOpening Balance {o}\n' + row(date, 'Description', *cols, w=w) + '\n' + '\n'.join(row(*r, w=w) for r in rows) + (f'\nClosing Balance {c}' if c else '') + (f'\n{end}' if end else '') + '\n'


# 01-02 undated rows that cancel
CH = 'Checking Account 11122233\nCurrency: USD'
DC = ('Debited', 'Credited')
A, Z = ('03/16/2026', 'ATM Withdrawal', '20.00'), ('03/19/2026', 'Deposit', '', '125.00')
for a, b in (('FOREIGN ATM SURCHARGE', 'FOREIGN ATM SURCHARGE REV'), ('LOCAL TRANSFER TO SAVINGS', 'LOCAL TRANSFER FROM SAVINGS'), ('ORIGINAL SHOE CO', 'ORIGINAL SHOE CO RETURN'), ('RATE LOCK DEPOSIT', 'RATE LOCK RETURNED'), ('ATM FEE', 'ATM FEE REFUND')):
    either('pair ' + a, st(CH, [A, ('', a, '1.50'), ('', b, '', '1.50'), Z], '300.00', '405.00', DC), [-20.0, -1.5, 1.5, 125.0], '2233', 'USD')
either('pair, refund alone in its column', st(CH, [A, ('', 'ATM FEE', '1.50'), ('', 'ATM FEE REFUND', '', '1.50'), ('03/19/2026', 'POS Purchase', '125.00')], '300.00', '155.00', DC), [-20.0, -1.5, 1.5, -125.0], '2233')
either('pair, figures set from the left', """Checking Account 11122233
Currency: USD
Opening Balance 300.00
Date          Description                      Debited       Credited
03/16/2026    ATM Withdrawal                   20.00
              ATM FEE                          1.50
              ATM FEE REFUND                                1.50
03/19/2026    Deposit                                       125.00
Closing Balance 405.00
""", [-20.0, -1.5, 1.5, 125.0], '2233')
FX = st(CH, [('03/16/2026', 'PARIS CAFE', '-20.00'), ('', 'FOREIGN AMOUNT 18.20 EUR',), ('', 'EXCHANGE RATE 1.0989',), ('03/17/2026', 'ROME CAFE', '-10.00'), ('', 'LOCAL AMOUNT 9.10 EUR @ 1.0989',)], '300.00', '270.00')
plain('exchange lines under rows', FX, [-20.0, -10.0], '2233', 'USD')
# 03 a point and a mark together
AV = lambda a, b, first='-20.00', last='125.00', end='': st('Checking Account 17786633\nCurrency: USD', [('03/16/2026', 'ATM Withdrawal', first), ('03/17/2026', 'ACCTVERIFY DEPOSIT', a), ('03/17/2026', 'ACCTVERIFY WITHDRAWAL', b), ('03/19/2026', 'Deposit', last)], '300.00', '405.00', end=end)
V = [-20.0, .13, -.13, 125.0]
either('.13 and a dagger', AV('.13†', '-.13†', end='† Processed electronically'), V)
either('.13(CR)', AV('.13(CR)', '.13(DR)', '20.00(DR)', '125.00(CR)'), V)
either('.13 CR', AV('.13 CR', '.13 DR', '20.00 DR', '125.00 CR'), V)
either('0.13(CR)', AV('0.13(CR)', '0.13(DR)', '20.00(DR)', '125.00(CR)'), V)
either('.13 and a dagger in two columns', st('Checking Account 17786633\nCurrency: USD', [A, ('03/17/2026', 'ACCTVERIFY DEPOSIT', '', '.13†'), ('03/17/2026', 'ACCTVERIFY WITHDRAWAL', '.13†'), Z], '300.00', '405.00', ('Debits', 'Credits'), end='† Processed electronically'), V)
# 04-06 not posted
EV = 'Everyday Checking Account 76243333\nCurrency: USD'
AB = ('Amount', 'Available Balance')
def av(text, amt='-60.00', end='', c=None, cols=AB, head=EV, date='Date'):
    return st(head, [('03/16/2026', 'ATM WITHDRAWAL', '-25.00', '975.00'), ('03/17/2026', text, amt, '915.00')], '1,000.00', c, cols, date, end, (39, 11, 20))
for t in ('CARD PAYMENT TO BE POSTED', 'AUTHORIZED BUT NOT CAPTURED', 'CARD PAYMENT YET TO CLEAR', 'WILL POST TOMORROW LAKE MOTEL', 'EARMARKED FOR LAKE MOTEL', 'LAKE MOTEL CARD BLOCK'):
    ask('available: ' + t, av(t))
apart = lambda name, *t: C.__setitem__(name, (list(t), 'apart'))
ask('reserved, with a note', av('CARD PAYMENT RESERVED LAKE MOTEL', end='Amounts reserved for card payments reduce what you can spend.'))
for leg in ('Unprocessed', 'Will post next business day', 'Not included in ledger balance', 'Subject to change', 'Not final', 'Awaiting merchant'):
    ask('legend: ' + leg, av('CARD PURCHASE NUTMEG DELI', '-60.00*', '* = ' + leg))
    ask('legend, ledger column: ' + leg, av('CARD PURCHASE NUTMEG DELI', '-60.00*', '* = ' + leg, cols=('Amount', 'Balance')))
for leg in ('Processed electronically', 'Foreign purchase', 'Paid by card', 'Item paid as an electronic transfer', 'Contactless payment'):
    plain('harmless legend: ' + leg, av('CARD PURCHASE NUTMEG DELI', '-60.00*', '* ' + leg, cols=('Amount', 'Balance'), c='915.00'), [-25.0, -60.0], '3333', 'USD')
ask('closing balance includes pending', st('Checking Account 55662211\nCurrency: USD', [('03/16/2026', 'FERN BOOKS', '-20.00', '980.00'), ('03/17/2026', 'CAFE*', '-12.00', '968.00')], c='968.00', cols=('Amount', 'Balance'), end='Closing balance includes pending transactions.\nTransactions marked with an asterisk are pending.'))
ask('balance includes pending card transactions', av('CARD PAYMENT TO BE POSTED', c='915.00', end='Your balance includes pending card transactions.'))
ask('balance includes pending, nothing marked', av('LAKE MOTEL', c='915.00', end='Your balance includes pending card transactions.', cols=('Amount', 'Balance')))
# D1-D3 ordinary ones
FC = lambda end: st('Checking Account 55662211\nCurrency: USD', [('03/16/2026', 'FERN BOOKS', '-20.00', '980.00'), ('03/17/2026', 'CAFE', '-12.00', '968.00')], c='968.00', cols=('Amount', 'Balance'), end=end)
for e in ('Your balance is not affected by pending transactions.', 'The running balance reflects posted transactions only. Pending payments are excluded.', 'Balances shown do not include pending transactions.', 'Pending transactions are not included in the balance.'):
    plain('note: ' + e, FC(e), [-20.0, -12.0], '2211', 'USD')
LB = ('Amount', 'Ledger Balance')
for e in ('Your available balance includes holds. Ledger balance is for posted items only.', 'Available balance includes pending transactions.'):
    plain('ledger column: ' + e, av('CARD PURCHASE RED SHOES', c='915.00', cols=LB, date='Posted Date', end=e), [-25.0, -60.0], '3333', 'USD')
for t in ('INTEREST ON UNCLEARED FUNDS', 'CHECK NOT HONORED FEE', 'UNPAID ITEM FEE', 'CHARGE FOR UNPROCESSED CHECK', 'NOT SUFFICIENT FUNDS FEE'):
    plain('charge: ' + t, av(t, cols=('Amount', 'Balance'), c='915.00'), [-25.0, -60.0], '3333', 'USD')
# 07-09 dates
either('date posted, text, transaction date', """Credit Card Account (CAD)
Previous Balance                   500.00
Payment Due Date                   Mar 30, 2026
Date Posted        Description        Transaction Date                  Amount
15/03/2026         RED STORE          13/03/2026                         20.00
New Balance                        520.00
""", [-20.0], None, 'CAD', '2026-03-13')
either('booked, text, value date, bank', """Checking Account 55662211
Currency: USD
Opening Balance 1000.00
Posting Date       Description        Purchase Date                     Amount
03/16/2026         RED STORE          03/14/2026                        -20.00
Closing Balance 980.00
""", [-20.0], '2211', 'USD', '2026-03-14')
GB = 'Current Account (GBP)\n'
for per, end in (('Statement Period: 1-31 March 2025', ''), ('Statement Period: March 1 to March 31, 2025', 'Page 01/25'), ('1 to 31 March 2025', ''), ('1st March 2025 to 31st March 2025', 'Page 1/1'), ('For the period 01 - 31 Mar 2025', ''), ('March 2025', ''), ('Period 1 March - 31 March 2025', ''), ('01.03.2025 - 31.03.2025', ''), ('2025-03-01 to 2025-03-31', ''), ('Period: 01Mar2025 to 31Mar2025', '')):
    either('period ' + per, st(GB + per, [('04/03/2025', 'FIR BOOKS', '-20.00')], end=end), [-20.0], None, 'GBP', '2025-03-04')
for per in ('May 2024 | Page 1 of 1', '1st May 2024 to 31st May 2024', '1 to 31 May 2024', '1-31 May 2024', 'May 1 to May 31, 2024', '01 May - 31 May 2024', 'Statement for May 2024', '01/05/2024 - 31/05/2024'):
    for made in ('Run date: 26/05/2025', 'Retrieved: 26/05/2025', 'Created on: 26/05/2025', 'Exported 26 May 2025'):
        either(f'year {per}, {made}', st(GB + per, [('14 May', 'FIR BOOKS', '-20.00')], end=made), [-20.0], None, 'GBP', '2024-05-14')
# 10 the same payment in two reports
PD = lambda kind, d, t, o='1000.00', c='980.00': st('Everyday Checking Account 55662211\nCurrency: USD\nStatement period 03/01/2026 - 03/31/2026', [(d, t, '-20.00')], o, c, date=kind)
ask('one payment, two reports, purchase and posting date', PD('Purchase Date', '03/16/2026', 'LAKE INN AUTH 749471 REF 863492116'), PD('Posting Date', '03/23/2026', 'LAKE INN AUTH 749471 REF 863492116'))
ask('one payment, two reports, value and booking date', PD('Value Date', '03/16/2026', 'LAKE INN AUTH 3891'), PD('Booking Date', '03/17/2026', 'LAKE INN AUTH 3891'))
ask('one payment, two reports, same period and balances', PD('Date', '03/16/2026', 'LAKE INN'), PD('Date', '03/18/2026', 'LAKE INN'))
# 11-14 which account, which kind
MS = lambda title, d, t, a, o, c: st(f'Member Account Number: 50100213\n{title}\nCurrency: USD', [(d, t, a)], o, c)
apart('two savings shares of one member', MS('SAVINGS - 0001 - MEMBERSHIP', '03/16/2026', 'TRANSFER TO CHECKING', '-20.00', '25.00', '5.00'), MS('SAVINGS - 0002 - HOLIDAY', '03/23/2026', 'PAYROLL DEPOSIT', '120.00', '5.00', '125.00'))
apart('two savings shares, names only', MS('MEMBERSHIP SAVINGS', '03/16/2026', 'TRANSFER TO CHECKING', '-20.00', '25.00', '5.00'), MS('HOLIDAY SAVINGS', '03/23/2026', 'PAYROLL DEPOSIT', '120.00', '5.00', '125.00'))
FB = [('03/16/2026', 'FERN BOOKS', '-20.00')]
for l in ('Overdraft protection: Savings (Account Number: 11223344)', 'Savings (Linked Account Number: 11223344)', 'Overdraft Protection Account 11223344', 'Linked to Savings Account 11223344', 'Transfers from Savings Account Number 11223344 cover overdrafts'):
    either('linked: ' + l, st(f'Checking Account 55662211\n{l}\nCurrency: USD', FB), [-20.0], '2211', 'USD', None, 'CHECKING')
SUMM = 'ACCOUNT SUMMARY\nSavings Account 11223344  50.00\nChecking Account 55662211  980.00\n'
either('summary above the activity', st(SUMM + 'Checking Account Activity\nAccount Number: 55662211\nCurrency: USD', FB), [-20.0], '2211', 'USD', None, 'CHECKING')
either('summary above numbered activity', st(SUMM + 'Checking Account 55662211 Activity\nCurrency: USD', FB), [-20.0], '2211', 'USD', None, 'CHECKING')
WD = [('03/16/2026', 'WITHDRAWAL', '-20.00')]
for head, kind in (('Deposit Account Statement\nSavings Account 55662211', 'SAVINGS'), ('Savings Account 55662211       APY 2.85%', 'SAVINGS'), ('Deposit Account Statement\nMoney Market Account 55662211', 'MONEYMRKT'), ('Money Market Account 55662211   Interest Rate 2.10%', 'MONEYMRKT'), ('Account Statement\nHigh Yield Savings 55662211', 'SAVINGS'), ('Deposit Account Statement\nChecking Account 55662211', 'CHECKING')):
    either('kind ' + head.replace('\n', ' / '), st(head + '\nCurrency: USD', WD), [-20.0], '2211', 'USD', None, kind)
# 15-16 currency against the country of the IBAN
IB = 'IBAN GB18DEMO60061622334455'
FI = [('14/03/2026', 'FIR BOOKS', '-20.00')]
for pre in ('US$', 'USD', 'USD ', 'EUR', '€', 'AED ', 'CA$'):
    cur = {'US$': 'USD', '€': 'EUR', 'CA$': 'CAD'}.get(pre, pre.strip())
    either('IBAN GB, balances in ' + pre, st(f'Current Account\n{IB}', FI, pre + '1000.00', pre + '980.00'), [-20.0], None, cur)
for h, cur in (('Amount (US$)', 'USD'), ('Amount USD', 'USD'), ('Amount in EUR', 'EUR'), ('Amount (PLN)', 'PLN')):
    either('IBAN GB, ' + h, st(f'Current Account\n{IB}', FI, cols=(h,), w=(37, 14)), [-20.0], None, cur)
for l, cur in (('Account Number 0012345678\nCCY: US Dollar', 'USD'), ('Euro A/C', 'EUR'), ('Current Account - Polish Zloty', 'PLN'), ('Current Account\nAll values in South African Rand', 'ZAR'), ('Current Account\nCcy USD', 'USD'), ('US Dollar Current Account', 'USD'), ('Current Account\nDenominated in Swiss Francs', 'CHF'), ('Swedish Krona Account', 'SEK'), ('Current Account\nCurrency\nBritish Pound', 'GBP'), ('Account Currency\nBritish Pounds', 'GBP')):
    (plain if cur == 'GBP' else either)('IBAN GB, ' + l.replace('\n', ' / '), st(f'{l}\n{IB}', FI), [-20.0], None, cur)
plain('IBAN GB and nothing else', st(f'Current Account\n{IB}', FI), [-20.0], None, 'GBP')
plain('IBAN GB, pounds', st(f'Current Account\n{IB}', FI, '£1000.00', '£980.00'), [-20.0], None, 'GBP')

# relatives of the review's cases that we found ourselves
# account numbers
for h in ('Checking 55662211\nSavings 11223344 is linked','Relationship Summary\nSavings 11223344\nChecking 55662211\nChecking 55662211 Transactions',
 'Checking Account Number: 55662211\nBackup account: Savings 11223344','Primary Account Number: 55662211\nOverdraft Line of Credit Account Number: 11223344','Account 55662211\nPaid from account 11223344','Account No: 55662211\nSweep Account No: 11223344','Account No: 55662211\nInvestment Account No: 11223344',
 'Account number 55662211\nFees are charged to account number 11223344','Customer Number: 11223344\nChecking Account: 55662211','Your accounts\nSavings Account Number: 11223344\nChecking Account Number: 55662211\nChecking Account Number: 55662211','Savings Account Number: 11223344 Balance: 50.00\nChecking Account Number: 55662211'):
    either('acct '+h.replace('\n',' / '), st(h+'\nCurrency: USD',FB),[-20.0],'2211','USD',None,None)
# kinds
for h,k in (('Savings Account Statement\nAccount Number: 55662211','SAVINGS'),('Premier Money Market\nAccount Number: 55662211','MONEYMRKT'),('Smart Saver Account\nAccount Number: 55662211','SAVINGS'),('Statement Savings 55662211\nChecking and Savings customers: fees change','SAVINGS'),('Checking Account 55662211\nEarn more with a savings account','CHECKING'),('Account Type: Savings\nAccount Number: 55662211','SAVINGS'),('Account Number: 55662211\nAccount Type\nSavings','SAVINGS'),('Regular Savings\nCurrent Balance 980.00\nAccount Number: 55662211','SAVINGS'),('MMA 55662211\nAccount Number: 55662211','MONEYMRKT'),('Cash ISA\nAccount Number: 55662211','SAVINGS'),('Deposit Account\nProduct: Money Market Savings\nAccount Number: 55662211','MONEYMRKT')):
    either('kind '+h.replace('\n',' / '), st(h+'\nCurrency: USD',WD),[-20.0],'2211','USD',None,k)
# periods
for per in ('1st-31st March 2025','March 1st - March 31st, 2025','1 Mar - 31 Mar 25','Mar 1-Mar 31, 2025','1 thru 31 March 2025','from 1 to 31 March 2025','Statement for the month of March 2025','31 March 2025','Statement date 31 March 2025','March 2025 Statement','Period covered: 01/03/2025 to 31/03/2025','28 Feb to 31 March 2025','March, 2025','MARCH 1 / MARCH 31 2025','Between 1 March and 31 March 2025','03/2025'):
    for end in ('','Page 02/25','Run date 05/04/2025'):
        either(f'per {per} | {end}', st(GB+per,[('04/03/2025','FIR BOOKS','-20.00')],end=end),[-20.0],None,'GBP','2025-03-04')
    either('yr '+per, st(GB+per,[('14 Mar','FIR BOOKS','-20.00')],end='Report produced on 26/05/2026'),[-20.0],None,'GBP','2025-03-14')
    either('yr2 '+per, st(GB+per,[('14 Mar','FIR BOOKS','-20.00')],end='As at 26/05/2026'),[-20.0],None,'GBP','2025-03-14')
    either('yr3 '+per, st(GB+per,[('14 Mar','FIR BOOKS','-20.00')],end='26 May 2026'),[-20.0],None,'GBP','2025-03-14')
# pairs
for a,b in (('EXCHANGE CLUB DUES','EXCHANGE CLUB REFUND'),('SERVICE CHARGE','SERVICE CHARGE WAIVED'),('TOTAL WINE','TOTAL WINE REFUND'),('BALANCE BIKES','BALANCE BIKES RETURN'),('CHECK 101','CHECK 101 RETURNED'),('PURCHASE','PURCHASE REVERSAL'),('CAD CAFE','CAD CAFE REFUND'),('1099 FEE','1099 FEE REV'),('FEE','FEE')):
    either('pair '+a, st(CH,[A,('',a,'1.50'),('',b,'','1.50'),Z],'300.00','405.00',DC),[-20.0,-1.5,1.5,125.0],'2233','USD')
    either('pair1 '+a, st(CH,[('03/16/2026','ATM Withdrawal','-20.00'),('',a,'-1.50'),('',b,'1.50'),('03/19/2026','Deposit','125.00')],'300.00','405.00'),[-20.0,-1.5,1.5,125.0],'2233','USD')
# two dates
for x,y in (('Post Date','Purchase Date'),('Booked','Transaction Date'),('Date','Trans Date'),('Posted','Purchased'),('Transaction Date','Date Posted'),('Value Date','Trade Date')):
    d1,d2=('13/03/2026','15/03/2026') if x=='Transaction Date' else ('15/03/2026','13/03/2026')
    either(f'dates {x}/{y}', f"""Credit Card Account (CAD)
Previous Balance                   500.00
{x:<19}Description        {y:<27}  Amount
{d1}         RED STORE          {d2}                         20.00
New Balance                        520.00
""",[-20.0],None,'CAD','2026-03-13')

def judge(title):
    bad = 0
    for name, (texts, want) in C.items():
        files, doubts, asked = outcome(texts)
        rows = [t for f in files for t in f['r']['transactions']]
        s = files[0]['r']['summary']
        if want == 'ask':
            ok = asked
        elif want == 'apart':
            ok = asked or len(export.import_files([(f['name'], f['r']) for f in files], 'ofx')) == len(files)
        elif want == 'joined':
            ok = not asked and len(export.import_files([(f['name'], f['r']) for f in files], 'ofx')) == 1
        elif not rows:
            ok = isinstance(want[0], str) or len(want) > 5       # the page says that it found no transactions, and saves nothing
        elif want[0] and isinstance(want[0], str):       # the days of its rows
            ok = asked or [t['date'] for t in rows] == list(want)
        elif asked:
            ok = len(want) > 5
        else:
            amounts, ending, cur, day, kind = want[:5]
            ofx = export.import_files([(f['name'], f['r']) for f in files], 'ofx')[0][1].decode('utf-8', 'replace')
            ok = [t['amount'] for t in rows] == amounts and (not ending or f'{ending}\n' in re.search(r'<ACCTID>(\S*\s)', ofx)[1]) and (not cur or s.get('currency') == cur and '<CURDEF>' + cur in ofx or s.get('currency') is None and len(want) > 5) \
                and (not day or rows[0]['date'] == day) and (not kind or '<ACCTTYPE>' + kind in ofx)
        if not ok or '-v' in sys.argv:
            print('right' if ok else 'WRONG', '|', name, '|', 'asked' if asked else 'silent', [t['amount'] for t in rows], s.get('accountEnding'), s.get('currency'), [t['date'] for t in rows][:1], [d['text'][:90] for d in doubts][:2])
        bad += not ok
    print(title + ':', f'{bad} wrong of {len(C)}' if bad else f'all {len(C)} right or asked about'); sys.exit(bool(bad))


if __name__ == '__main__':
    judge('ninth review')
