"""The eighth outside review: another account's number in a transfer, amounts abroad on a line of their own, cents without a zero, fees and rebates
that cancel, payments not posted yet, print times, currencies under their label, two reports of one month.
The first statement of each kind is the reviewer's own; TD Bank's educational statement is retyped with an invented shop.
Usage: python3 eighth.py [-v]. Exit code 1 when one fails."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'py')]
import export
from seventh import YEAR, outcome, wait

# name: texts, 'ask' or (amounts, ending, currency, first day), and the texts that must be saved without a question are in PLAIN
C, PLAIN = {}, set()
def plain(name, texts, amounts, ending=None, cur=None, day=None, words=None):
    C[name] = (texts if isinstance(texts, list) else [texts], (amounts, ending, cur, day, words)); PLAIN.add(name)
def ask(name, *texts):
    C[name] = (list(texts), 'ask')

DEST = """Checking Account 55662211
Currency: USD
Opening Balance 1000.00
Date          Description                                  Amount
03/16/2026    %-43s -20.00
Closing Balance 980.00"""
for w in ('TRANSFER TO SAVINGS (ACCOUNT 11223344)', 'Transfer to Savings (Account No. 11223344)', 'TRANSFER TO SAVINGS ACCOUNT 11223344', 'SAVINGS (ACCOUNT 11223344)', 'CHECKING (ACCT # 11223344)'):
    plain('sent to: ' + w, DEST % w, [-20.0], '2211', 'USD')
for w in ('SAVINGS (ACCOUNT 11223344)', 'TO SAVINGS (ACCOUNT 11223344)', 'CHECKING (ACCT 11223344)'):
    plain('sent to, on a second line: ' + w, DEST.replace('Closing', '              ' + w + '\nClosing') % 'ONLINE TRANSFER', [-20.0], '2211', 'USD')
FX = '''Credit Card Account (CAD)
Previous Balance                   500.00
Payment Due Date                   Mar 30, 2026
Date          Description                     Amount
03/14/2026    RED HOTEL                        35.00
              %s 25.00
03/15/2026    RED HOTEL REFUND                -35.00
              %s -25.00
New Balance                        500.00'''
for k in ('USD', 'US DOLLARS', 'US$', 'MXN', 'Mexican Pesos', 'EUR', 'U.S. Dollars', 'A$', 'Original amount USD'):
    plain('abroad: ' + k, FX % (k, k), [-35.0, 35.0], None, 'CAD')
plain('abroad, the currency last', FX.replace('%s 25.00', '25.00 USD').replace('%s -25.00', '-25.00 USD'), [-35.0, 35.0])
plain('abroad, not indented', FX.replace('              %s', 'USD'), [-35.0, 35.0])
plain('abroad, the same amount', (FX % ('USD', 'USD')).replace('25.00', '35.00'), [-35.0, 35.0])
VERIFY = '''Checking Account 22334455
Opening Balance 255.00
Date          Description                    Debits   Credits
03/16/2026    FIR BAKERY                       5.00
03/17/2026    ACCTVERIFY DEPOSIT                          .13
03/17/2026    ACCTVERIFY DEPOSIT                          .27
03/17/2026    ACCTVERIFY WITHDRAWAL             .40
03/19/2026    ATM CASH                        20.00
Closing Balance 230.00'''
plain('cents without a zero', VERIFY, [-5.0, .13, .27, -.4, -20.0])
plain('cents with a zero', VERIFY.replace(' .', '0.'), [-5.0, .13, .27, -.4, -20.0])
plain('cents without a zero, one column', '''Checking Account 22334455
Opening Balance 255.00
Date          Description                    Amount
03/16/2026    FIR BAKERY                      -5.00
03/17/2026    ACCTVERIFY DEPOSIT                .13
03/17/2026    ACCTVERIFY WITHDRAWAL            -.13
03/18/2026    INTEREST                         $.02
03/19/2026    ATM CASH                        -20.02
Closing Balance 230.00''', [-5.0, .13, -.13, .02, -20.02])
plain('cents without a zero, minus behind', '''Checking Account 22334455
Opening Balance 255.00
Date          Description                    Amount
03/16/2026    FIR BAKERY                       5.00-
03/17/2026    ACCTVERIFY DEPOSIT                .13
03/17/2026    ACCTVERIFY WITHDRAWAL             .13-
03/19/2026    ATM CASH                        20.00-
Closing Balance 230.00''', [-5.0, .13, -.13, -20.0])
FEE = '''Checking Account 11122233
Opening Balance 300.00
Date          Description                          Debited       Credited
03/16/2026    ATM Withdrawal                         20.00
              Foreign ATM Fee                         1.50
              ATM Rebate                                             1.50
03/19/2026    Deposit                                              125.00
Closing Balance 405.00'''
def fees(a, b): return FEE.replace(f'{"Foreign ATM Fee":<24}', f'{a:<24}').replace(f'{"ATM Rebate":<24}', f'{b:<24}')
for a, b in (('Foreign ATM Fee', 'ATM Rebate'), ('FOREIGN TRANSACTION FEE', 'FOREIGN TRANSACTION FEE CREDIT'[:24]), ('ATM Surcharge', 'ATM Surcharge Rebate'), ('OVER LIMIT FEE', 'OVER LIMIT FEE WAIVED'), ('Available Funds Fee', 'Fee Credit'), ('Wire Fee', 'Refund'), ('INTEREST ADJ', 'INTEREST ADJ'), ('Balance Transfer Fee', 'Balance Transfer Fee Rev'), ('PAST DUE', 'PAST DUE REV')):
    plain('fee and rebate: ' + a, fees(a, b), [-20.0, -1.5, 1.5, 125.0])        # 'Debited' and 'Credited' are read as columns since the twelfth review
    ask('fee and rebate, headings of its own: ' + a, fees(a, b).replace('Debited ', 'Taken   ').replace('Credited', 'Given   '))
plain('fee and rebate, one column', '''Checking Account 11122233
Opening Balance 300.00
Date          Description                          Amount
03/16/2026    ATM Withdrawal                       -20.00
              Foreign ATM Fee                       -1.50
              ATM Rebate                             1.50
03/19/2026    Deposit                              125.00
Closing Balance 405.00''', [-20.0, -1.5, 1.5, 125.0])
for w in ('PENDING MONTHLY FEE', 'PENDING CARD CHARGE'):
    ask(w, wait(w)); ask(w + ', no note', wait(w, note=''))
for w in ('PAYMENT NOT PROCESSED', 'UNBOOKED CARD TRANSACTION', 'CARD PAYMENT ON-HOLD RED CAFE', 'PAYMENT NOT YET PROCESSED', 'PAYMENT FAILED', 'PAYMENT UNSUCCESSFUL', 'CHECK 101 NOT HONORED', 'PAYMENT DID NOT POST', 'PAYMENT NOT TAKEN', 'TO BE POSTED RED CAFE', 'RED CAFE (NOT FINAL)', 'PENDING ANNUAL FEE'):
    ask(w, wait(w, '    Available Balance', 'Available balance reflects outstanding authorizations.'))
for h, f in (('For the month ending December 31, 2024', '01/12/2026  17:03                        Page 1 of 1'), ('December 2024', '01/12/2026  17:03                        Page 1 of 1'), ('December 01 - December 31, 2024', '01/12/2026  17:03                        Page 1 of 1'), ('Statement for December 2024', '01/12/2026  17:03'), ('Activity through December 31, 2024', '01/12/2026 5:03 PM'),
             ('As of December 31, 2024', 'Printed 01/12/2026'), ('Dec 2024', 'Jan 12, 2026 17:03'), ('Quarter ending December 31, 2024', '01/12/2026 17:03'), ('Period ended 12/31/2024', '01/12/2026 17:03')):
    plain('year: ' + h, YEAR % (h, f), [-15.0, -30.0], day='2024-12-30')
for h, f in (('December 2024', '01/12/2026                               Page 1 of 1'), ('12/2024', '01/12/2026 17:03'), ):
    ask('year open: ' + h + ' ' + f[:15], YEAR % (h, f))
for h, f in (('Statement Month: December 2024', 'Report date 01/12/2026'), ('December 2024', 'Run Date: 01/12/2026')):
    plain('year: ' + h + ' ' + f[:15], YEAR % (h, f), [-15.0, -30.0], day='2024-12-30')
MONEY = '''Current Account
%s
Opening Balance 1000.00
Date          Description                            Amount
14/03/2026    FIR BOOKS                             -20.00
Closing Balance 980.00'''
GB = 'IBAN GB18DEMO60061622334455'
for a, cur in (('Account Currency\nU.S. Dollars', 'USD'), ('Account Currency\nEuro', 'EUR'), ('Account Currency:\nPLN', 'PLN'), ('Account Currency\nUSD', 'USD'), ('Currency\nPLN', 'PLN'), ('Account Currency          Account Type\nPLN                       Current', 'PLN'), ('Account Type          Account Currency\nCurrent               PLN', 'PLN'),
               ('Statement Currency:\nSwiss Francs', 'CHF'), ('Account Currency: Polish Zloty', 'PLN'), ('Currency of account\nPLN', 'PLN'), ('PLN Account', 'PLN'), ('Currency Code\nPLN', 'PLN'), ('Account No. 12345678 PLN', 'PLN'),
               # not understood: the page asks before it writes an OFX file
               ('Account denominated in PLN', 'PLN'), ('Current Account PLN', 'PLN'), ('Ccy: PLN', 'PLN'), ('Sort Code 60-06-16', 'GBP')):
    plain('currency: ' + a.replace('\n', ' | '), MONEY % (a + '\n' + GB), [-20.0], cur=cur)
plain('currency over a BSB', MONEY % 'Account Currency:\nCNY\nBSB 123-456  Account No. 12345678', [-20.0], cur='CNY')
ask('a currency we do not know', MONEY % ('Account Currency\nKuna\n' + GB))
RUPEES = '''Current Account - PKR
IBAN PK36DEMO0000000123456789
Opening Balance Rs.1000.00
Date          Description                            Amount       Balance
14/03/2026    FIR BOOKS                              -20.00    Rs.980.00
15/03/2026    CARD PURCHASE                          -50.00    Rs.930.00
Closing Balance Rs.930.00'''
plain('rupees, PKR behind the title', RUPEES, [-20.0, -50.0], cur='PKR')
plain('rupees, PKR in brackets', RUPEES.replace(' - PKR', ' (PKR)'), [-20.0, -50.0], cur='PKR')
plain('rupees, PKR before the title', RUPEES.replace('Current Account - PKR', 'PKR Current Account'), [-20.0, -50.0], cur='PKR')
plain('rupees of no country', RUPEES.replace(' - PKR', ''), [-20.0, -50.0], cur='?')
plain('rupees of India', RUPEES.replace(' - PKR', '').replace('IBAN PK36DEMO0000000123456789', 'IFSC DEMO0001234'), [-20.0, -50.0], cur='INR')
def report(head, day, o='1000.00', c='1000.00', per='03/01/2026 - 03/31/2026', back='20.00', ref='748129'): return f'''Checking Account 55662211
Currency: USD
Statement period {per}
Opening Balance {o}
{head:<14}Description                            Amount
{day}    BIRCH CAFE REF {ref}                  -20.00
{day}    REFUND BIRCH CAFE REF {ref}{back:>17}
Closing Balance {c}'''
ask('one month by value and by booking date', report('Value Date', '03/16/2026'), report('Booking Date', '03/17/2026'))
ask('one month, posting and transaction date', report('Posting Date', '03/18/2026'), report('Transaction Date', '03/16/2026'))
TD = '''SAMPLE CHECKING ACCOUNT STATEMENT
Statement Date: 11/15/18
Account Number: 1112223339
*** Checking ***
Account Number 1112223339
Previous Statement Balance as Of 10/14/18 .................... 300.00
Plus 3 Deposits and Other Credits ............................ 211.50
Less 6 Checks and Other Debits ............................... 149.70
Current Statement Balance as Of 11/15/18 .................... 361.80
Number of Days in This Statement Period 33
***Checking Transactions***
Serial                     Date                        Amount
101                        10/25                        17.75
102                        10/25                         9.45
103                        11/6                         18.00
***Checking Account Transactions***
Date     Description                             Debits       Credits
10/17    POS Debit 10/15                          63.00 
         MAPLE STORE
10/21    Deposit                                                43.25
10/25    Withdrawal 10/25                         20.00
         TD Bank, N.A.
\fStatement Date: 11/15/18
1112223339
Account Number
***Checking Account Transactions***
Date     Description                             Debits       Credits
11/5     Deposit                                                43.25
11/7     Withdrawal                               20.00
         Fee Assessed                              1.50
         By Non-TD Bank
11/12    Deposit                                               125.00'''
plain('TD Bank, educational statement', TD, [-17.75, -9.45, -18.0, -63.0, 43.25, -20.0, 43.25, -20.0, -1.5, 125.0], '3339', day='2018-10-25', words='Check 103')
plain('TD Bank, plain labels', TD.replace('Previous Statement', 'Opening').replace('Current Statement', 'Closing'), [-17.75, -9.45, -18.0, -63.0, 43.25, -20.0, 43.25, -20.0, -1.5, 125.0], '3339')

# marks printed right against an amount, and dates that start with the weekday: two rows that cancel must not vanish
def noted(rows):
    return 'Checking Account 11122233\nCurrency: EUR\nOpening Balance 300.00\nDate                Description                          Amount\n' + '\n'.join(f'{d:<20}{t:<30}{a:>12}' for d, t, a in rows) + '\nClosing Balance 280.00\n'
NOTED = [('03/16/2026', 'ATM WITHDRAWAL', '-20.00'), ('03/17/2026', 'FIR SHOP', '-25.00'), ('03/17/2026', 'FIR REFUND', '25.00')]
for mark in ('\u20ac', 'EUR', '*', '\u2020', '\u00b9', '(1)', '#', '+', '^1', '\u00a7'):
    if mark != '+':
        plain('mark on every amount ' + mark, noted([(d, t, a + mark) for d, t, a in NOTED]), [-20.0, -25.0, 25.0], '2233', 'EUR')
    plain('mark on two amounts ' + mark, noted(NOTED[:1] + [(d, t, a + mark) for d, t, a in NOTED[1:]]), [-20.0, -25.0, 25.0], '2233', 'EUR')
for mark in ('a', 'R', 'xx'):
    C['letter on two amounts ' + mark] = ([noted(NOTED[:1] + [(d, t, a + mark) for d, t, a in NOTED[1:]])], 'ask')
C['letter before two amounts'] = ([noted(NOTED[:1] + [(d, t, 'a' + a) for d, t, a in NOTED[1:]])], 'ask')
C['weekday, date and text run together'] = ([noted(NOTED[:1]).replace('\nClosing', '\nTue 03/17/2026FIR SHOP                    -25.00\nTue 03/17/2026FIR REFUND                   25.00\nClosing')], 'ask')

if __name__ == '__main__':
    bad = 0
    for name, (texts, want) in C.items():
        files, doubts, asked = outcome(texts)
        rows = [t for f in files for t in f['r']['transactions']]
        s = files[0]['r']['summary']
        if want == 'ask':
            ok = asked
        else:
            amounts, ending, cur, day, words = want
            ofx = export.import_files([(f['name'], f['r']) for f in files], 'ofx')[0][1].decode('utf-8', 'replace')
            ok = not asked and [t['amount'] for t in rows] == amounts and [float(a) for a in re.findall(r'<TRNAMT>([-\d.]+)', ofx)] == amounts and (not ending or f'{ending}\n' in re.search(r'<ACCTID>(\S*\s)', ofx)[1]) \
                and (not cur or (s.get('currency') is None if cur == '?' else s.get('currency') == cur and '<CURDEF>' + cur in ofx)) and (not day or rows[0]['date'] == day) and (not words or words in [t['description'] for t in rows])
        if not ok or '-v' in sys.argv:
            print('right' if ok else 'WRONG', '|', name, '|', 'asked' if asked else 'silent', [t['amount'] for t in rows], s.get('accountEnding'), s.get('currency'), [t['date'] for t in rows][:1], [d['text'][:90] for d in doubts][:2])
        bad += not ok
    print('eighth review:', f'{bad} wrong of {len(C)}' if bad else f'all {len(C)} right or asked about'); sys.exit(bool(bad))
