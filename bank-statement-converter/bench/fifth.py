"""The fifth outside review: statements that were saved wrong without a question. Each must come out right or be asked about.
All invented. Usage: python3 fifth.py [-v]. Exit code 1 when one fails."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'py')]
import typed, proof, export
A = 'Everyday Checking Account\nCurrency: USD\nOpening Balance 1,000.00\n'
P1 = '''Checking Account 55223344
Currency: USD
Statement period 03/01/2026 - 03/17/2026
Opening Balance 980.00
Date          Description                        Amount
03/17/2026    TIMBER INN REF 74812               -80.00
Closing Balance 900.00'''
P2 = P1.replace('03/01/2026 - 03/17/2026', '03/17/2026 - 03/31/2026')
HEAD, ROW = 'Date          Description                        Amount', '03/17/2026    TIMBER INN REF 74812               -80.00'
T1 = P1.replace(HEAD, 'Transaction Date    Post Date       Description                        Amount').replace(ROW, '03/16/2026          03/17/2026      TIMBER INN REF 74812               -80.00')
T2 = P2.replace(HEAD, 'Post Date     Description                        Amount')
E3 = P2.replace('Checking Account 55223344', 'Checking Account Activity').replace('REF 74812', 'ID 74812 ')
HB = 'Date          Description                        Amount     Balance\n'
# name: (files, each a text or its pages; amounts posted; dates or None; accounts or None; currency or None)
C = {
 'one payment twice in a PDF': ([[P1, P2]], ['-80'],),
 'transaction date here, posting date there': ([T1, T2], ['-80'],),
 'REF here, ID there': ([P1, E3], ['-80'],),
 'brought forward': ([['Checking Account 55223344\nCurrency: USD\nOpening Balance 980.00\n' + HB + '03/17/2026    TIMBER INN REF 74812               -80.00     900.00\n03/17/2026    REFUND TIMBER INN REF 74813         80.00     980.00',
    'Last two entries brought forward\n' + HB + '03/17/2026    TIMBER INN REF 74812               -80.00     900.00\n03/17/2026    REFUND TIMBER INN REF 74813         80.00     980.00\nClosing Balance 980.00']], ['-80', '80']),
 'pending, and the balance counts it': ([A + '''Date          Description             Status               Amount              Balance
03/17/2026    FERN HOTEL              PENDING              -80.00               920.00
Balance includes pending transactions.'''], []),
 'status in the middle of its column': ([A + '''Date          Description                  Status          Amount    Available Balance
03/17/2026    DEBIT CARD PURCHASE         UNSETTLED        -80.00               920.00'''], []),
 'status in the middle, authorised': ([A + '''Date          Description                  Status          Amount    Available Balance
03/17/2026    DEBIT CARD PURCHASE        AUTHORISED        -80.00               920.00'''], []),
 'status on the next line': ([A + '''Date          Description                                  Amount    Available Balance
03/17/2026    DEBIT CARD PURCHASE                          -80.00               920.00
              NOT YET SETTLED'''], []),
 'status in brackets': ([A + '''Date          Description                                  Amount    Available Balance
03/17/2026    DEBIT CARD PURCHASE (HELD)                   -80.00               920.00'''], []),
 'a mark that touches the text': ([A + '''Date           Description                              Amount
03/17/2026     *FERN HOTEL                              -80.00
03/17/2026     *FERN HOTEL REVERSAL                      80.00
Closing Balance 1,000.00
* Pending transaction, not included in your closing balance.'''], []),
 'P means two things': ([['''Northwind Checking Account 1111
Currency: USD
Opening Balance 1,200.00
Date          Description                                  Amount              Balance
03/17/2026    ATM WITHDRAWAL P                                 -80.00               1,120.00
P = Posted''', '''Everyday Checking Account 2222
Currency: USD
Opening Balance 1,000.00
Date          Description                                  Amount    Available Balance
03/19/2026    ATM WITHDRAWAL P                                 -80.00               920.00
P = Pending''']], ['-80']),
 'posted rows after the pending ones': ([A + '''Date          Description              Status              Amount
Pending Transactions
03/19/2026    SILVER FERN              Pending              -8.00
Finalized charges and refunds
03/17/2026    ANGEL CAFE               Posted              -28.00
03/18/2026    ANGEL CAFE REFUND        Posted               28.00
Closing Balance 1000.00'''], ['-28', '28']),
 'the same without a status': ([A + '''Date          Description                                  Amount
Pending Transactions
03/19/2026    SILVER FERN                                   -8.00
Finalized charges and refunds
03/17/2026    ANGEL CAFE                                   -28.00
03/18/2026    ANGEL CAFE REFUND                             28.00
Closing Balance 1000.00'''], ['-28', '28']),
 'the amount is the first balance': (['''Everyday Checking Account
Currency: USD
Date          Description                USD Amount           Foreign Amount      Balance
03/16/2026    INCOMING WIRE                  108.00                   100.00       108.00
03/17/2026    FIRST CAFE                     -30.00                                 78.00
Closing Balance 78.00'''], ['108', '-30']),
 'shares S01 and S02': (['''Primary Savings
Share ID S01
Member Account 1234567
Currency: USD
Opening Balance 730.00
Date          Description                        Amount
03/17/2026    TRANSFER TO VACATION              -730.00
Closing Balance 0.00''', '''Vacation Savings
Share ID S02
Member Account 1234567
Currency: USD
Opening Balance 0.00
Date          Description                        Amount
03/17/2026    TRANSFER FROM PRIMARY              730.00
Closing Balance 730.00'''], ['-730', '730'], None, 2),
 'account numbers at the right of their column': (['''Consolidated Checking Accounts
Currency: USD
Opening Balance 1,000.00
Date          Description             Account Number       Amount
03/14/2026    FIR BOOKS                         1234       -20.00
03/19/2026    OWL INN                           3344       -30.00
Closing Balance 950.00'''], ['-20', '-30'], None, 2),
 **{'not its own number: ' + w: (['''%s
%s 11111111
Account Number: 45672233
Currency: USD
%s Balance 1000.00
Date          Description                            Amount
03/14/2026    FIR BOOKS                              %s
%s Balance %s''' % (t, w, *(('Previous', ' 20.00', 'New', '1020.00') if 'Card' in t else ('Opening', '-20.00', 'Closing', '980.00')))], ['-20'], None, 1, None, '2233')
    for t, w in (('Credit Card Statement', 'Autopay Account'), ('Everyday Checking Statement', 'Overdraft Account'), ('Everyday Checking Statement', 'Previous checking account'), ('Credit Card Statement', 'Payment account'), ('Everyday Checking Statement', 'Backup account'), ('Everyday Checking Statement', 'Sweep account number'))},
 'a UK number on an account in dollars': (['''Current Account 1111 (US Dollars)
IBAN GB12 ORCH 1234 5612 3456 78
Opening Balance $1000.00
Date          Description                            Amount
14/03/2026    FIR BOOKS                               -20.00
Closing Balance $980.00'''], ['-20'], None, 1, 'USD'),
 'instalment 12/24': (['''Everyday Checking Account 1111
Statement period 1 March 2026 - 31 March 2026
Opening Balance 1000.00
Date          Description                            Amount
01/03/2026    CAR LOAN INSTALMENT 12/24               -20.00
Closing Balance 980.00'''], ['-20'], ['2026-03-01']),
 'two tables, one with a heading we know': (['''Everyday Checking Account 1111
Opening Balance 1000.00
Debit Card Activity
Posted On          Purchase Date      Description             Amount
03/14/2026         03/12/2026         ALDER CAFE              -20.00
Electronic Payments
Transaction Date   Post Date          Description             Amount
03/16/2026         03/17/2026         UTILITY AUTOPAY         -35.00
Closing Balance 945.00'''], ['-20', '-35'], ['2026-03-12', '2026-03-16']),
 'two Januaries, short periods': ([['''Everyday Checking Account 1111
Statement period January 1 - 31, 2026
Opening Balance 1000.00
Date                            Description                 Amount
01/14                           ALDER CAFE                 -20.00
Closing Balance 980.00''', '''Everyday Checking Account 2222
Statement period January 1 - 31, 2025
Opening Balance 1000.00
Date                            Description                 Amount
01/15                           FIR BOOKS                  -20.00
Closing Balance 980.00''']], ['-20', '-20'], ['2026-01-14', '2025-01-15']),
}
# ordinary statements that look like the ones above: right, and without a question
_B = 'Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\n'
_R = lambda d, x, s, a: f'{d:<14}{x:<28}{s:<26}{a:>10}\n'
_H, _Z = _R('Date', 'Description', '', 'Amount'), 'Closing Balance 890.00'
_S = lambda a, b, note='': _B + _R('Date', 'Description', 'Transaction Status', 'Amount') + _R('03/16/2026', 'FIR BOOKS', a, '-80.00') + _R('03/17/2026', 'OWL INN', b, '-30.00') + _Z + note
PLAIN = {
 'posted': ([_S('Posted', 'Posted')], ['-80', '-30']), 'posted, in the middle': ([_S('      Posted', '      Posted')], ['-80', '-30']),
 'P = Posted': ([_S('P', 'C', '\nP = Posted  C = Cleared')], ['-80', '-30']),
 'a mark for foreign payments': ([_B + _H + _R('03/16/2026', '#FIR BOOKS', '', '-80.00') + _R('03/17/2026', 'OWL INN', '', '-30.00') + _Z + '\n# Foreign transaction, converted at the daily rate.'], ['-80', '-30']),
 **{x: ([x + '\n' + _B + _H + _R('03/16', 'FIR BOOKS', '', '-80.00') + _R('03/17', 'OWL INN', '', '-30.00') + _Z], ['-80', '-30'], ['2025-03-16', '2025-03-17'])
    for x in ('Statement period Mar 1-31, 2025', 'Statement period March 1 through 31, 2025', 'Statement period 1 - 31 March 2025', 'Statement period 01-31 March 2025', 'March 1 - 31, 2025', 'For the period Mar. 1 to 31, 2025')},
 **{x: (['Current Account 1111 ' + x + '\nIBAN GB12 ORCH 1234 5612 3456 78\nOpening Balance 1,000.00\n' + _H + _R('16/03/2026', 'FIR BOOKS', '', '-80.00') + _R('17/03/2026', 'OWL INN', '', '-30.00') + _Z], ['-80', '-30'], ['2026-03-16', '2026-03-17'], 1, c)
    for x, c in (('(Euros)', 'EUR'), ('(US Dollars)', 'USD'), ('(Canadian Dollars)', 'CAD'), ('in Pounds Sterling', 'GBP'), ('- Swiss Francs', 'CHF'))},
}
C |= PLAIN
# close relatives of the cases above, of our own making
MORE = {
 'on hold line': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    FIR BOOKS                                 -80.00      920.00\n              Status: Pending\n03/17/2026    OWL                                       -30.00      890.00\nClosing Balance 890.00'], []),
 'authorised note': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    FIR BOOKS                                 -80.00      920.00\n              Authorisation only\n03/17/2026    OWL                                       -30.00      890.00\nClosing Balance 890.00'], []),
 'bracket pend.': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    FIR BOOKS (PEND)                          -80.00      920.00\n03/17/2026    OWL                                       -30.00      890.00\nClosing Balance 890.00'], []),
 'bracket temp hold': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    FIR BOOKS (TEMP HOLD)                     -80.00      920.00\n03/17/2026    OWL                                       -30.00      890.00\nClosing Balance 890.00'], []),
 'pre-auth': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    FIR BOOKS PRE-AUTH                        -80.00      920.00\n03/17/2026    OWL                                       -30.00      890.00\nClosing Balance 890.00'], []),
 'awaiting settlement': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    FIR BOOKS - AWAITING SETTLEMENT           -80.00      920.00\n03/17/2026    OWL                                       -30.00      890.00\nClosing Balance 890.00'], []),
 'dagger': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    †FIR BOOKS                                -80.00      920.00\n03/17/2026    OWL                                       -30.00      890.00\nClosing Balance 890.00\n† Not yet posted to your account'], []),
 'dagger end amount': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    FIR BOOKS                                 -80.00†      920.00\n03/17/2026    OWL                                       -30.00      890.00\nClosing Balance 890.00\n† Not yet posted to your account'], []),
 'star balance': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    FIR BOOKS                                 -80.00      920.00*\n03/17/2026    OWL                                       -30.00      890.00\nClosing Balance 890.00\n* Balance includes pending transactions'], []),
 'note at top': (['* = pending\nEveryday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    * FIR BOOKS                               -80.00      920.00\n03/17/2026    OWL                                       -30.00      890.00\nClosing Balance 890.00'], []),
 'cleared Y/N': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                 Cleared          Amount\n03/16/2026    FIR BOOKS                   N                -80.00\n03/17/2026    OWL INN                     Y                -30.00\nClosing Balance 890.00'], []),
 'posted Y/N': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Description                 Posted           Amount\n03/16/2026    FIR BOOKS                   No               -80.00\n03/17/2026    OWL INN                     Yes              -30.00\nClosing Balance 890.00'], []),
 'direct debit acct': (['Credit Card Statement\nDirect Debit from account 11111111\nAccount Number: 45672233\nPrevious Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    X                                          80.00            \nNew Balance 1,080.00'], ['-80'], None, 1, None, '2233'),
 'paid from': (['Credit Card Statement\nPayments are taken from Account Number 11111111\nCard Number: 4567 1234 1234 2233\nPrevious Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    X                                          80.00            \nNew Balance 1,080.00'], ['-80'], None, 1, None, '2233'),
 'nominated': (['Everyday Savings\nNominated Account 11111111\nAccount No 45672233\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/16/2026    X                                         -80.00            \nClosing Balance 920.00'], ['-80'], None, 1, None, '2233'),
 'invoice 05/12': (['Everyday Checking Account 1111\nOpening Balance 1,000.00\nDate          Description                                  Amount     Balance\n03/04/2026    INVOICE 13/03                             -80.00            \n05/04/2026    STORE 14/04                               -30.00            \nClosing Balance 890.00'], [], ['2026-03-04', '2026-05-04']),
 'date cols 3': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nEntered On    Value Date    Transaction Date   Description              Amount\n03/18/2026    03/17/2026    03/16/2026         FIR BOOKS                -80.00\n03/19/2026    03/18/2026    03/17/2026         OWL INN                  -30.00\nClosing Balance 890.00'], ['-80', '-30'], ['2026-03-16', '2026-03-17']),
 'date/date': (['Everyday Checking Account 1111\nCurrency: USD\nOpening Balance 1,000.00\nDate          Date          Description              Amount\n03/18/2026    03/16/2026    FIR BOOKS                -80.00\n03/19/2026    03/17/2026    OWL INN                  -30.00\nClosing Balance 890.00'], ['-80', '-30'], ['2026-03-16', '2026-03-17']),
}
C |= MORE
JS = """import { readFileSync } from 'node:fs'; const r = await import(process.argv[1]); const fs = JSON.parse(readFileSync(0, 'utf8'));
fs.forEach((x) => { x.src = {}; x.doubts = null; r.start(x); }); console.log(r.twice(fs).open.length);"""


def twice(files):
    return int(subprocess.run(['node', '--input-type=module', '-e', JS, 'file://' + os.path.abspath(os.path.join(HERE, '..', 'review.js'))], input=json.dumps(files, default=str), capture_output=True, text=True, check=True).stdout)


if __name__ == '__main__':
    bad = 0
    for name, (texts, want, *more) in C.items():
        more += [None] * 4
        files, doubts = [], []
        for k, t in enumerate(texts):
            pages, r = typed.read(t); doubts += proof.check(pages, r)['doubts']; files.append({'name': f'f{k}.pdf', 'r': r})
        asked = bool(doubts) or any(f['r']['summary'].get('cardOrBank') == 'ask' for f in files) or twice(files) > 0
        tx = [t for f in files for t in f['r']['transactions'] if not t.get('pending')]
        got, days = [str(t['amount']).removesuffix('.0') for t in tx], [t['date'] for t in tx]
        right = got == want and more[0] in (None, days)
        if right and more[1]:
            out = export.import_files([(f['name'], f['r']) for f in files], 'ofx')
            right = len(out) == more[1] and (not more[2] or b'<CURDEF>' + more[2].encode() in out[0][1]) and (not more[3] or b'<ACCTID>' + more[3].encode() in out[0][1])
        if name in PLAIN and asked:
            right = asked = False
        if not (asked or right) or '-v' in sys.argv:
            print('right' if right else 'asked' if asked else 'WRONG', name, got, days, [(d['kind'], d['text'][:60]) for d in doubts][:2])
        bad += not (asked or right)
    print('fifth review:', f'{bad} wrong of {len(C)}' if bad else f'all {len(C)} right or asked about'); sys.exit(bool(bad))
