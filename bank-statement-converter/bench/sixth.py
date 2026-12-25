"""The sixth outside review: account numbers, currencies, years, copies and pending rows that were saved wrong without a question.
Three layouts follow samples that banks publish (Heritage FCU, Hudson Valley CU, RBC Royal Bank N.V.), retyped with invented rows.
Usage: python3 sixth.py [-v]. Exit code 1 when one fails."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'py')]
import typed, proof, export
from fifth import twice

MEMBER = 'Customer Statement\nAccount Number: 123456789\nStatement Date: Jan 01, 2012 thru Jan 29, 2012\n'
SUMMARY = '''Summary - All Accounts
Product                          Account #    Ending Balance
Checking Account                  62710099            $30.01
Savings Account                 8840012345         $4,463.19
'''
CHK = '''Checking Account - 62710099
Date    Transaction Description                               Withdrawal    Deposit   Balance
        BEGINNING BALANCE                                                              $70.01
Jan 04  Withdrawal                                                -40.00                30.01
        ENDING BALANCE                                                                 $30.01'''
SAV = '''Savings Account - 8840012345
Date    Transaction Description                               Withdrawal    Deposit   Balance
        BEGINNING BALANCE                                                           $4,462.20
Jan 20  Credit Interest                                                        0.99
        ENDING BALANCE                                                              $4,463.19'''
HV = 'January 2025 Statement of Accounts\nMember Account Number           123456\nReporting Activity 01/01/25 - 01/31/25\n'
HVC = 'Tran Date  Description of Transaction                    Withdrawals    Deposits     Balance\n01/01/25   Starting Balance                                                          1000.00\n'
HV1, HV2 = HVC + '''01/05/25   Deposit Transfer                                               100.00     1100.00
01/12/25   Withdrawal Transfer                                100.00                 1000.00''', HVC + '01/22/25   Deposit Transfer                                                75.00     1075.00'
GLANCE = '''Account Balances At A Glance
Share Accounts                                               Balance    YTD Dividends Earned
0200   CLASSIC CHECKING                                     $1000.00                   $0.00
0201   CLASSIC CHECKING                                     $1075.00                   $0.00
Share Totals                                                $2075.00                   $0.00
'''
BOX = '''      Beginning                                                          Ending
        Balance               Deposits            Withdrawls            Balance
       $1000.00                %s               %s           %s
'''
HP = [('0200', 100, 100, -1), ('0201', 75)]


def rbc(head, no, opens, amount, closes, day, shop):
    return head.replace('NNNN', no) + f'''
                                                                         Account Type
                                                               RBC Day to Day Savings
Date   24/09/2015     Period   From: 24/09/2015    To: 29/09/2015  Issue # 41 Enclosures 0
Opening Balance                  {opens}     Charges                                 0.00
Debits    (  1)                   {amount}     Closing Balance                       {closes}
BOOK  VALUE  DESCRIPTION AND
DATE  DATE   CHEQUE/TRANSACTION NUMBER                     AMOUNT                BALANCE
{day}/09 {day}/09  {shop:<30}              -{amount}                 {closes}'''


def two(head, a='582.14', b='562.14', c='562.14', d='547.14'):
    return [rbc(head, '2211', a, '20.00', b, 25, 'FIR CAFE 77811'), rbc(head, '2222', c, '15.00', d, 27, 'OWL CAFE 77812')]


STACK = '                                                              Account Number/Currency\n                                                                 860000000000NNNN/USD'
SHARE = 'Account Number: 111102345\nStatement Period: 12/01/2025 - 12/31/2025\n'
SH = '\nDate      Description                                             Amount       Balance\n12/01     Previous Balance                                              %10s\n12/%s     %-50s      %8s     %8s\n'
P1 = '''Checking Account 55223344
Currency: USD
Statement period 03/01/2026 - 03/17/2026
Opening Balance 980.00
Date          Description                        Amount
03/17/2026    TIMBER INN REF 74812               -80.00
Closing Balance 900.00'''
MIX = '''Checking Account Activity
Currency: USD
Statement period 03/17/2026 - 03/31/2026
Opening Balance 980.00
Date          Description                        Amount
03/17/2026    DAILY BREAD                         -80.00
03/17/2026    TIMBER INN REF 74812               -80.00
Closing Balance 820.00'''
EFF = '''Account Statement
Member Number: XXXXXXX7890
Statement For: 04/01/2025 - 04/30/2025
PRIMARY SHARE - ID 00
Beginning Balance $150.00
1 Total Withdrawals for 65.50
Ending Balance $84.50
Date      Transaction Description                          Withdrawal    Deposit    Balance
04/%s     Withdrawal Bill Payment #574435                     -$65.50                $84.50
          FERN BOOKS SEATTLE US%s'''
FX = '''
Previous Balance                       300.00
New Balance                            330.00
Payment Due Date              Apr 21, 2026
Date          Description              Amount
03/14/2026    HOTEL                     10.00
              USD 7.00 RATE 1.4285
03/15/2026    BOOK SHOP                 20.00
              USD 14.00 RATE 1.4285'''
ONE = '\nBeginning Balance                             206.75\n%s    Description      Amount      Balance\n%s        Check 152       -100.00       106.75\nEnding Balance                                106.75'
CARD = 'Credit Card Statement\n%s\n%s\nCurrency: USD\nPrevious Balance 1000.00\nDate          Description                            Amount\n03/14/2026    FIR BOOKS                                20.00\nNew Balance 1020.00'
GB = '\nOpening Balance 1000.00\nDate          Description                            Amount\n14/03/2026    FIR BOOKS                               -20.00\nClosing Balance 980.00'


def hold(text, amount='60.00', left='915.00', head='             Balance'):
    return f'''Everyday Checking Account
Currency: USD
Opening Balance 1,000.00
Date          Description                                 Amount{head:>21}
03/16/2026    ATM WITHDRAWAL                              -25.00              975.00
03/17/2026    {text:<43} -{amount}              {left}
Balance includes pending transactions.'''


H = {'62710099'[-4:]: ['-40.0'], '2345': ['0.99']}
S2 = {'2211': ['-20.0'], '2222': ['-15.0']}
# name: (files, what each OFX account must hold, or the list of accounts' rows when the numbers aren't fixed; dates; currency)
C = {
 'member number above both products': ([[MEMBER + SUMMARY + CHK, MEMBER + SAV]], H),
 'member number, no summary': ([[MEMBER + CHK, MEMBER + SAV]], H),
 'no member number': ([[MEMBER.replace('Account Number: 123456789\n', '') + SUMMARY + CHK, MEMBER.replace('Account Number: 123456789\n', '') + SAV]], H),
 'Checking ID': ([HV + 'Checking ID 0200\n' + HV1 + '\nChecking ID 0201\n' + HV2], [['100.0', '-100.0'], ['75.0']]),
 'Checking ID on two pages': ([[HV + GLANCE + 'Checking ID 0200\n' + BOX % (' $100.00', '$100.00', '$1000.00') + HV1, 'Checking ID 0201\n' + BOX % ('  $75.00', '  $0.00', '$1075.00') + HV2]], [['100.0', '-100.0'], ['75.0']]),
 'Checking Share ID': ([HV + 'Checking Share ID 0200\n' + HV1 + '\nChecking Share ID 0201\n' + HV2], [['100.0', '-100.0'], ['75.0']]),
 'number under its label': (two(STACK), S2, None, 'USD'),
 'number under its label, currency said': (two('Currency: USD\n' + STACK), S2, None, 'USD'),
 'number under its label, round sums': (two(STACK, '120.00', '100.00', '100.00', ' 85.00'), S2),
 'number and currency on one line': (two('Account Number/Currency 860000000000NNNN/USD'), S2),
 'number on the next line': (two('Account Number:\n860000000000NNNN\nCurrency: USD'), S2),
 'number beside its label': (two('Account Number: 860000000000NNNN\nCurrency: USD'), S2),
 'numbers before the same product': ([SHARE + '0001 REGULAR SAVINGS' + SH % ('5.00', '22', 'Deposit Transfer From Share 0099', '100.00', '105.00') + '12/22     Withdrawal Transfer To Share 0099                      -100.00          5.00\n          Closing Balance                                                         5.00\n0002 REGULAR SAVINGS' + SH % ('5.00', '28', 'Deposit Transfer From Share 0050', '75.00', '80.00') + '          Closing Balance                                                        80.00'],
    [['100.0', '-100.0'], ['75.0']]),
 'numbers before the same product, two files': ([SHARE + '0001 REGULAR SAVINGS' + SH % ('735.00', '22', 'Withdrawal Transfer To Share 0002', '-730.00', '5.00') + '          Closing Balance          5.00', SHARE + '0002 REGULAR SAVINGS' + SH % ('5.00', '22', 'Deposit Transfer From Share 0001', '730.00', '735.00') + '          Closing Balance        735.00'],
    [['-730.0'], ['730.0']]),
 'another payment takes the place of the copy': ([P1, MIX], 'ask'),
 'the same, files turned round': ([MIX, P1], 'ask'),
 'purchase date here, posting date there': ([P1.replace('Date          D', 'Purchase Date D').replace('03/17/2026    T', '03/16/2026    T'), P1.replace('Date          D', 'Post Date     D').replace('03/01/2026 - 03/17/2026', '03/17/2026 - 03/31/2026')], 'ask'),
 'the same without a number': ([P1.replace(' REF 74812', '          ').replace('Date          D', 'Purchase Date D').replace('03/17/2026    T', '03/16/2026    T'), P1.replace(' REF 74812', '          ').replace('Date          D', 'Post Date     D').replace('03/01/2026 - 03/17/2026', '03/17/2026 - 03/31/2026')], 'ask'),
 'effective date in the text': ([EFF % ('18', ' Eff. Date 04/17'), EFF % ('17', '')], 'ask'),
 'zeros before the number': ([P1.replace('55223344', '0055223344'), P1], 'ask'),
 'paid from another account': ([CARD % ('Payment from Bank Account 11111111', 'Account Number: 45672233')], {'2233': ['-20.0']}, None, 'USD'),
 'taken from your account': ([CARD % ('Autopay is taken from your checking account 11111111', 'Account Number: 45672233')], {'2233': ['-20.0']}, None, 'USD'),
 'dollars and a British IBAN': (['Foreign Currency Account - US Dollars\nIBAN GB12 ORCH 1234 5612 3456 78' + GB], [['-20.0']], None, 'USD'),
 'US$ and a British IBAN': (['US$ CURRENT ACCOUNT\nIBAN GB18DEMO60061622334455' + GB], [['-20.0']], None, 'USD'),
 'Currency and a British IBAN': (['Currency: USD\nIBAN GB12 ORCH 1234 5612 3456 78' + GB], [['-20.0']], None, 'USD'),
 'Canadian Dollar Mastercard': (['Canadian Dollar Mastercard' + FX], [['-10.0', '-20.0']], None, 'CAD'),
 'Credit Card Account (CAD)': (['Credit Card Account (CAD)' + FX], [['-10.0', '-20.0']], None, 'CAD'),
 'Y/M/D': (['Checking Account\nStatement Date: 2024-06-30' + ONE % ('Date (Y/M/D)', '24/06/26')], [['-100.0']], ['2024-06-26']),
 'YY/MM/DD': (['Checking Account\nStatement Date: 2024-06-30' + ONE % ('Date (YY/MM/DD)', '24/06/26')], [['-100.0']], ['2024-06-26']),
 'nothing names the order': (['Checking Account\nStatement Date: 2024-06-30' + ONE % ('Date        ', '24/06/26')], [['-100.0']], ['2024-06-26']),
 'last century': (['Checking Account\nStatement Date: 12/31/1999' + ONE % ('Date        ', '12/14/99')], [['-100.0']], ['1999-12-14']),
}
for w in ('PENDING DEBIT CARD PURCHASE', 'UNPOSTED TRANSFER', 'DECLINED - FERN HOTEL', 'PENDING - FERN HOTEL', 'PENDING: CARD AUTHORIZATION', 'PENDING POS PURCHASE', 'ON HOLD - FERN HOTEL', 'On Hold - FERN HOTEL', 'HOLD - FERN HOTEL', 'HOLD: FERN HOTEL', 'AUTHORIZED - FERN HOTEL', 'CARD HOLD FERN HOTEL', 'PRE-AUTH FERN HOTEL', 'CARD PURCHASE PENDING', 'FERN HOTEL (ON HOLD)', 'NOT YET POSTED FERN HOTEL', 'VOID - FERN HOTEL'):
    C[w] = ([hold(w)], [['-25.0']]); C[w + ', available'] = ([hold(w, head='    Available Balance')], [['-25.0']])
C['one row, pending'] = ([hold('PENDING DEBIT CARD PURCHASE', '80.00', '920.00').replace('03/16/2026    ATM WITHDRAWAL                              -25.00              975.00\n', '')], [])
C['a letter in brackets that a note explains'] = ([hold('OWL INN (E)').replace('Balance includes pending transactions.', '(E) Transaction not yet posted')], [['-25.0']])
C['a letter in brackets, explained as paid by card'] = ([hold('OWL INN (E)').replace('Balance includes pending transactions.', '(E) Contactless payment')], [['-25.0', '-60.0']])
CARDTOO = '''Current Account ending 4618
Opening Balance 1,436.98
Date          Description                                 Amount
03/04/2026    TRANSFER FROM SAVINGS                       250.38CR
Pine Street Store Card
Balance brought forward 1,687.36
Date          Description                                 Amount          Balance
03/16/2026    DELI REVERSAL                               -33.27         1,654.09
03/27/2026    STATEMENT BALANCE ACH PAYMENT              -599.69         1,054.40
New Balance 1,054.40'''
C['a store card under a bank account'] = ([CARDTOO], 'ask')
# look-alikes that must be saved without a question
ALIKE = hold('XX').replace('Balance includes pending transactions.', 'Closing Balance 915.00')
PLAIN = {w: ([ALIKE.replace(f'{"XX":<43}', f'{w:<43}')], [['-25.0', '-60.0']]) for w in ('HOLDEN BOOKS', 'DECLINED PAYMENT FEE', 'PROCESSING FEE', 'AUTHORIZED DEALER PARTS', 'HELD HOTEL', 'SCHEDULED AIR TICKET', 'VOIDOID GAMES', 'RESERVED SEATING LLC')}
PLAIN['two months, the same shop'] = ([P1.replace(' REF 74812', '          '), P1.replace(' REF 74812', '          ').replace('03/17/2026    T', '03/18/2026    T').replace('03/01/2026 - 03/17/2026', '03/18/2026 - 03/31/2026').replace('980.00', '900.00', 1).replace('Balance 900.00', 'Balance 820.00').replace('Opening Balance 820.00', 'Opening Balance 900.00')], [['-80.0', '-80.0']])
C |= PLAIN

if __name__ == '__main__':
    bad = 0
    for name, (texts, want, *more) in C.items():
        days, cur = (more + [None] * 2)[:2]
        files, doubts = [], []
        for k, t in enumerate(texts):
            pages, r = typed.read(t); doubts += proof.check(pages, r)['doubts']; files.append({'name': f'f{k}.pdf', 'r': r})
        asked = bool(doubts) or any(f['r']['summary'].get('cardOrBank') == 'ask' for f in files) or twice(files) > 0
        out = export.import_files([(f['name'], f['r']) for f in files], 'ofx')
        got = [(re.search(rb'<ACCTID>([^<\r\n]*)', x)[1].decode(), [str(float(a)) for a in re.findall(rb'<TRNAMT>([-\d.]+)', x)]) for _, x in out]
        got = [g for g in got if g[1]]
        right = want != 'ask' and (dict(got) == want if isinstance(want, dict) else [g[1] for g in got] == want) and (not cur or all(b'<CURDEF>' + cur.encode() in x for _, x in out)) \
            and (not days or [t['date'] for f in files for t in f['r']['transactions']] == days)
        ok = right and not asked if name in PLAIN else right or asked
        if not ok or '-v' in sys.argv:
            print('right' if right else 'asked' if asked else 'WRONG', '|', name, got, [f['r']['summary'].get('currency') for f in files], [t['date'] for f in files for t in f['r']['transactions']][:3], [(d['kind'], d['text'][:70]) for d in doubts][:2])
        bad += not ok
    print('sixth review:', f'{bad} wrong of {len(C)}' if bad else f'all {len(C)} right or asked about'); sys.exit(bool(bad))
