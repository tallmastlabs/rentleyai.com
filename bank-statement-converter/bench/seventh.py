"""The seventh outside review: electronic account numbers, sections joined again, foreign amounts, copies' dates, status words inside a description.
Three layouts follow samples that banks publish (Michigan Schools & Government CU, RBC Royal Bank N.V., Bank of America), retyped with invented rows.
Usage: python3 seventh.py [-v]. Exit code 1 when one fails."""
import csv, io, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'py')]
import typed, proof, export
from fifth import twice

MS = '''Account Statement
Account Number: XXXXXX7890
Statement For: 09/01/2025 - 09/30/2025
ID %s - %s (Electronic Account Number: %s)
%s
Date   Description                                         Deposit   Withdrawal    Balance
%s'''
UP = '%62s Beginning Balance $%s\n%62s    Ending Balance $%s'
SIDE = 'Beginning Balance                  Ending Balance\n$%-39s$%s'
R1 = '09/16  Withdrawal ACH ORANGE ENERGY TYPE: ENERGYBILL                     -67.52   1,385.26'
R2 = '09/17  Withdrawal Debit Card FIR CAFE                                   -100.00   1,285.26'
def ms(form, a=('0075', 'CHECKING', '1751234567890'), b=('0076', 'CHECKING', '1761234567890')):
    f = (lambda x, y: UP % ('', x, '', y)) if form == 'up' else lambda x, y: SIDE % (x, y)
    return MS % (*a, f('1,452.78', '1,385.26'), R1), MS % (*b, f('1,385.26', '1,285.26'), R2)
TWO = [['-67.52'], ['-100.0']]
SEC = '''%s
Opening Balance %s
Date          Description                            Amount
%s    %-37s%8s
Closing Balance %s
'''
P, V, S = (SEC % ('Primary Checking Account', '1000.00', '03/16/2026', 'BIRCH CAFE', '-20.00', '980.00'), SEC % ('Vacation Checking Account', '980.00', '03/16/2026', 'PIER DINER', '-10.00', '970.00'),
           SEC % ('Savings Account 23334444', '800.00', '03/18/2026', 'PAYROLL DEPOSIT', '125.00', '925.00'))
RBC = '''                                                              Account Number/Currency
                                                                 8600000000002211/USD
                                                                         Account Type
                                                               RBC Day to Day Savings
Date   24/09/2015     Period   From: 24/09/2015    To: 29/09/2015  Issue # 41 Enclosures 0
Opening Balance                  582.14     Charges                                 0.00
Debits    (  2)                   40.00     Closing Balance                       542.14
BOOK  VALUE  DESCRIPTION AND
DATE  DATE   CHEQUE/TRANSACTION NUMBER                     AMOUNT                BALANCE
25/09 25/09  EUR TRANSFER A                                 -20.00                 562.14
             EUR 18.00 @ 1.1111
26/09 26/09  EUR TRANSFER B                                 -20.00                 542.14
             EUR 18.00 @ 1.1111'''
YEAR = '''Checking Account
%s
Opening Balance                             550.00
Date       Description             Amount      Balance
Dec 30     CAFE                     -15.00       535.00
Dec 31     ATM WITHDRAWAL           -30.00       505.00
Closing Balance                             505.00
%s'''
Y24 = ['2024-12-30', '2024-12-31']
def wait(w, head='              Balance', note='Balance includes pending transactions.'):
    return f'''Everyday Checking Account
Currency: USD
Opening Balance 1,000.00
Date          Description                                 Amount{head}
03/16/2026    ATM WITHDRAWAL                              -25.00              975.00
03/17/2026    {w:<43} -60.00              915.00
{note}'''
SHOP = '''Checking Account 12345678
Currency: USD
Opening Balance 250.00
Date          Description                          Amount      Balance
03/15/2026    TEA STORE                            -25.00       225.00
03/16/2026    ATM WITHDRAWAL                       -25.00       200.00
03/17/2026    %-37s-30.00       170.00
Closing Balance 170.00'''
FEES = MS % ('0075', 'CHECKING', '1751234567890', UP % ('', '2,052.80', '', '2,032.80'), '09/30  Withdrawal Transfer To Loan 0075                                 -20.00   2,032.80') + '''
                                           %s
                  Description                    Current             YTD
                  Acct-0075 Total Return Item Fees  $0.00           $0.00
                  Acct-0075 Total Overdraft Fees    $0.00          $20.00'''
ONE = '''Checking Account 55662211
Currency: %s
Opening Balance 1000.00
Date          Description                            Amount
03/16/2026    %-39s-20.00
Closing Balance 980.00'''
BOA = '''Bank of America
Alaska Airlines Visa Signature Business
Account Number 1111 2222 3333 9797
March 07, 2013 - April 06, 2013
Account Summary
Previous Balance                               $250.00
Payments and Other Credits                      $0.00
Purchases and Other Charges                      $50.00
New Balance Total                               $300.00
Credit Limit                                 $5,000
Statement Closing Date                         04/06/13
Payment Due Date                               04/30/13
Transactions
%s
03/19    03/18         AZURE CAFE       SITKA  AK          12345678901234567891234        25.00
03/20    03/19         PINE TAXI        SITKA  AK          12345678901234567897835        25.00
TOTAL PURCHASES AND OTHER CHARGES FOR THIS PERIOD                                        $50.00'''
STORE = '''Checking Account 77224455
Statement Period %s
Currency: USD
Opening Balance %s
Date          Description                     Amount    Balance
%s    PARK METERS %s                -5.00      %s
Closing Balance %s'''
def store(no, second='20.00'):
    return [STORE % ('03/01/2026 - 03/31/2026', '25.00', '03/31/2026', no, '20.00', '20.00'), STORE % ('04/01/2026 - 04/30/2026', second, '04/01/2026', no, '%.2f' % (float(second) - 5), '%.2f' % (float(second) - 5))]

C = {       # name: (texts or pages, amounts per account, dates, currency, words of the last row)
 'two electronic numbers, two files': (list(ms('up')), TWO),
 'two electronic numbers, one file': ([list(ms('side'))], TWO),
 'two electronic numbers, balances beside each other': (list(ms('side')), TWO),
 'the same, files turned round': (list(ms('up'))[::-1], TWO[::-1]),
 'one electronic number, two files': (list(ms('up', b=('0075', 'CHECKING', '1751234567890'))), [['-67.52', '-100.0']]),
 'IDs without an electronic number': ([t.replace(' (Electronic Account Number: 1751234567890)', '').replace(' (Electronic Account Number: 1761234567890)', '') for t in ms('up')], TWO),
 'electronic numbers, no IDs': ([re.sub(r'ID \d+ - ', '', t) for t in ms('up')], TWO),
 'savings beside checking': (list(ms('up', b=('0001', 'SAVINGS', '1761234567890'))), TWO),
 'two checking accounts of one paper': ([P + V + S], [['-20.0'], ['-10.0'], ['125.0']]),
 'two checking accounts, no savings': ([P + V], 'ask'),
 'the same on pages': ([[P, V, S]], [['-20.0'], ['-10.0'], ['125.0']]),
 'number and currency, foreign transfers': ([RBC], [['-20.0', '-20.0']], None, 'USD'),
 'number and currency, one foreign line each': ([RBC.replace('EUR TRANSFER', 'WIRE TRANSFER')], [['-20.0', '-20.0']], None, 'USD'),
 'number and currency CAD': ([RBC.replace('/USD', '/CAD')], [['-20.0', '-20.0']], None, 'CAD'),
}
for sep in (' / USD', ' USD', '-USD', ' (USD)'):
    C['number and currency' + sep] = ([RBC.replace('/USD', sep)], [['-20.0', '-20.0']], None, 'USD')
for n, d in {'range': 'December 01 - December 31, 2024', 'range with to': 'December 1 to December 31, 2024', 'two full dates': 'December 01, 2024 - December 31, 2024', 'numbers': '12/01/2024 - 12/31/2024', 'From': 'From December 01 through December 31, 2024', 'stated': 'Statement Period December 01 - December 31, 2024', 'one month': 'December 1 - 31, 2024', 'heading': 'December 2024'}.items():
    for m, foot in {'': '', 'download date': 'Download date: 01/12/2026', 'interest rates': 'Current Interest Rates as of 01/12/2026\nAnnual Percentage Yield 2.50%', 'downloaded': 'Downloaded on 01/12/2026', 'printed': 'Printed: January 12, 2026'}.items():
        C[f'{n}, {m}'] = ([YEAR % (d, foot)], [['-15.0', '-30.0']], Y24)
C['a range over New Year'] = ([YEAR.replace('Dec 31', 'Jan 02') % ('December 15 - January 14, 2025', 'Download date: 01/12/2026')], [['-15.0', '-30.0']], ['2024-12-30', '2025-01-02'])
for w in ('POS PURCHASE PENDING RED CAFE', 'CARD AUTHORIZATION ONLY RED CAFE', 'RED CAFE - PENDING SETTLEMENT', 'VISA PURCHASE NOT POSTED - RED CAFE', 'ATM CASH WITHDRAWAL DECLINED REF 7564', 'POS PREAUTH RED CAFE', 'RED CAFE (PENDING AUTHORIZATION)',
          'RED CAFE PRE-AUTHORIZATION 1234', 'DEBIT CARD UNPOSTED RED CAFE', 'POS NOT YET POSTED RED CAFE', 'RED CAFE TEMPORARY HOLD 03/17', 'RED CAFE AWAITING SETTLEMENT', 'RED CAFE AUTHORISED ONLY', 'CARD PURCHASE ON HOLD RED CAFE',
          'CARD AUTH RED CAFE', 'CHECK 1021 VOIDED', 'TRANSFER CANCELLED RED CAFE', 'RED CAFE PROCESSING', 'RED CAFE IN PROCESS 7564', 'PURCHASE REVERSED RED CAFE', 'PROVISIONAL DEBIT RED CAFE', 'SCHEDULED PAYMENT GYM', 'PREAUTHORIZED DEBIT GYM'):
    C[w] = ([wait(w)], [['-25.0']]); C[w + ', available'] = ([wait(w, '    Available Balance')], [['-25.0']])
for w in ('7/11 STORE 8841', '01/24 INSTALMENT', '7/11 #2231 AUSTIN TX', '24/7 FITNESS', '9/11 MUSEUM SHOP'):
    C[w] = ([SHOP % w], [['-25.0', '-25.0', '-30.0']], None, 'USD', w)
C['mostly one shop'] = ([(SHOP % '7/11 STORE 8841').replace('TEA STORE     ', '7/11 STORE 212').replace('ATM WITHDRAWAL', '7/11 STORE 33 ')], [['-25.0', '-25.0', '-30.0']], ['2026-03-15', '2026-03-16', '2026-03-17'], 'USD', '7/11 STORE 8841')
C['two dates and no heading for the second'] = ([(SHOP % '03/18 PIER DINER').replace('TEA STORE      ', '03/16 TEA STORE').replace('ATM WITHDRAWAL      ', '03/17 ATM WITHDRAWAL')], [['-25.0', '-25.0', '-30.0']], ['2026-03-15', '2026-03-16', '2026-03-17'], 'USD', 'PIER DINER')
for w in ('Fees Paid', 'Fees Charged', 'Overdraft Fees', 'Interest Paid', 'Fees Summary'):
    C['a table of ' + w] = ([FEES % w], [['-20.0']], ['2025-09-30'], None, 'Withdrawal Transfer To Loan 0075')
C |= {
 'Polish letters': ([ONE % ('PLN', 'ŻÓŁTY SKLEP ŁÓDŹ')], [['-20.0']], None, 'PLN', 'ŻÓŁTY SKLEP ŁÓDŹ'),
 'Cyrillic letters': ([ONE % ('USD', 'МАГАЗИН ВЕСНА')], [['-20.0']], None, 'USD', 'МАГАЗИН ВЕСНА'),
 'French letters': ([ONE % ('USD', 'CAFÉ TILIA')], [['-20.0']], None, 'USD', 'CAFÉ TILIA'),
 'posting date first, stacked': ([BOA % 'Posting  Transaction\nDate     Date          Description                         Reference Number            Amount'], [['25.0', '25.0']], ['2013-03-18', '2013-03-19']),
 'post date first, stacked': ([BOA % 'Post     Trans.\nDate     Date          Description                         Reference Number            Amount'], [['25.0', '25.0']], ['2013-03-18', '2013-03-19']),
 'posting date first, one line': ([BOA % 'Posting Date  Transaction Date  Description                Reference Number            Amount'], [['25.0', '25.0']], ['2013-03-18', '2013-03-19']),
 'the same meter in two months': (store('52367'), [['-5.0', '-5.0']]),
 'the same meter, short number': (store('2367'), [['-5.0', '-5.0']]),
 'one payment in two months': (store('52367', '25.00'), 'ask'),
}
# saved without any question
PLAIN = {'two electronic numbers, two files', 'two electronic numbers, one file', 'two checking accounts of one paper', 'number and currency, foreign transfers', '7/11 STORE 8841', '01/24 INSTALMENT', 'a table of Fees Paid',
         'Polish letters', 'Cyrillic letters', 'French letters', 'the same meter in two months', 'the same meter, short number'} | {k for k in C if k.startswith(('range', 'stated', 'From', 'numbers', 'two full', 'one month', 'heading'))}
SURE = 'Closing Balance 915.00'
for w in ('DECLINED PAYMENT FEE', 'PENDING ITEM CHARGE', 'AUTHORIZED DEALER PARTS', 'DEPOSIT HOLD RELEASED', 'POSTED NOTES SHOP', 'HOLD MUSIC RECORDS', 'PREAUTHORIZED ACH DEBIT GYM', 'PRE-AUTHORIZED PAYMENT GYM', 'AUTO PAY PREAUTHORIZED DEBIT GYM'):
    C[w] = ([wait(w, note=SURE)], [['-25.0', '-60.0']]); PLAIN.add(w)

def outcome(texts):
    files, doubts = [], []
    for k, t in enumerate(texts):
        pages, r = typed.read(t); doubts += proof.check(pages, r)['doubts']; files.append({'name': f'f{k}.pdf', 'r': r})
    asked = bool(doubts) or any(f['r']['summary'].get('cardOrBank') in ('ask', 'signs') for f in files) or twice(files) > 0
    return files, doubts, asked

if __name__ == '__main__':
    bad = 0
    # two files with one name are still two files
    files = [('statement.pdf', typed.read(t)[1]) for t in store('52367')]
    if [len(g['txs']) for g in export.by_account(files)] != [2]:
        bad += 1; print('WRONG | two files with one name')
    for name, (texts, want, *more) in C.items():
        days, cur, words = (more + [None] * 3)[:3]
        files, doubts, asked = outcome(texts)
        out = export.import_files([(f['name'], f['r']) for f in files], 'ofx')
        got = [[str(float(a)) for a in re.findall(rb'<TRNAMT>([-\d.]+)'.decode(), x.decode('utf-8' if b'UTF-8' in x[:200] else 'cp1252'))] for _, x in out]
        got = [g for g in got if g]
        rows = [t for f in files for t in f['r']['transactions']]
        last = lambda x: x.decode('utf-8' if b'UTF-8' in x[:200] else 'cp1252')
        right = want != 'ask' and ([[x.lstrip('-') for x in g] for g in got] == [[x.lstrip('-') for x in g] for g in want] if 'stacked' in name or 'one line' in name else got == want) and (not cur or all('<CURDEF>' + cur in last(x) for _, x in out)) \
            and (not days or [t['date'] for t in rows] == days) and (not words or rows[-1]['description'] == words and words[:20] in last(out[-1][1]))
        ok = right and not asked if name in PLAIN else right or asked
        if not ok or '-v' in sys.argv:
            print('right, asked' if right and asked else 'right' if right else 'asked' if asked else 'WRONG', '|', name, got, [f['r']['summary'].get('currency') for f in files], [t['date'] for t in rows][:3], [t['description'] for t in rows][-1:], [(d['kind'], d['text'][:70]) for d in doubts][:2])
        bad += not ok
    print('seventh review:', f'{bad} wrong of {len(C)}' if bad else f'all {len(C)} right or asked about'); sys.exit(bool(bad))
