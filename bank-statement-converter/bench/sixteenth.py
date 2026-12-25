"""Safety and ordinary-statement controls for the follow-up review. Run with python3 sixteenth.py."""
from seventh import outcome, export

checks = failed = 0


def expect(name, ok):
    global checks, failed
    checks += 1
    if not ok:
        print('WRONG', name)
        failed += 1


def branch(code, no, later, gap):
    return f"""Current Account
Sort Code{' ' * gap}Account Number
{code}{' ' * (gap + 1)}{no}
Currency: GBP
Opening Balance {100 if later else 120}.00
Date               Description                               Amount
{'15/04/2026' if later else '18/03/2026'}         {'DOVE SUPPLIES' if later else 'TULSE BAKERY '}                             -20.00
Closing Balance {80 if later else 100}.00"""


for gap in (2, 4, 5, 8):
    for same in (True, False):
        fs, _, asked = outcome([branch('12-34-56', '55662211', False, gap),
                                branch('12-34-56' if same else '40-12-34', 'XXXX2211', True, gap)])
        files = export.import_files([(f['name'], f['r']) for f in fs], 'ofx')
        expect(f'sort code, gap {gap}, same {same}', not asked and len(files) == (1 if same else 2))


for amount in ('40.00', '40'):
    s = f"""Checking Account 33445566
Currency: USD
Opening Balance 500.00
Date         Description                        Debited    Credited     Balance
03/16/2026   NEW BALANCE                          40.00                  460.00
             NEW BALANCE                     {amount:>10}                  420.00
             NEW BALANCE REFUND                          {amount:>10}      460.00
Closing Balance 460.00"""
    fs, ds, _ = outcome([s])
    rows = fs[0]['r']['transactions']
    expect(f'cancelling activity equal to the subtotal {amount}',
           [r['amount'] for r in rows] == [-40, -40, 40] or
           any(d['kind'] in ('missed', 'sum') for d in ds))

def ordinary(title, body):
    return f"""Checking Account 55662211
Currency USD
{title}
Opening Balance 500.00
{body}
Closing Balance 390.00"""


for label in ('Online', 'Contactless', 'Flag', 'Posted'):
    table = f"""{'Date':<14}{'Description':<22}{label:<18}Amount        Balance
03/18/2026    LIME CAFE             Yes               -40.00         460.00
03/19/2026    LOFT HOTEL            No                -70.00         390.00"""
    _, _, ask = outcome([ordinary('Transactions', table)])
    expect(label, ask == (label in ('Flag', 'Posted')))
    if label == 'Online':
        _, _, ask = outcome([ordinary('Online = Yes means a pending payment.', table)])
        expect('information flag with contradictory legend', ask)


for h in ('Previous statement date', 'Prior statement ending'):
    for l in ('Merchant', 'Payee'):
        table = f"""{l:<30}Posted                 Amount        Balance
LIME CAFE                     03/18                  -40.00         460.00
LOFT HOTEL                    03/19                  -70.00         390.00"""
        fs, _, ask = outcome([ordinary(h + ' 02/28/2026', table)])
        tx = fs[0]['r']['transactions']
        expect((h, l), not ask and [(r['date'], r['description'], r['amount']) for r in tx] ==
               [('2026-03-18', 'LIME CAFE', -40), ('2026-03-19', 'LOFT HOTEL', -70)])


table = """Transaction Date     Posting Date        Description              Amount        Balance
02/28/2026           03/02/2026          LIME CAFE                -40.00         460.00
03/19/2026           03/19/2026          LOFT HOTEL               -70.00         390.00"""
fs, _, ask = outcome([ordinary('Statement period March 1 to March 31, 2026', table)])
expect('transaction before the posting period', not ask and
       [t['date'] for t in fs[0]['r']['transactions']] == ['2026-02-28', '2026-03-19'])


s = """Account Statement
Statement Date May 6, 2025
Advantage Checking Account 00844262
Currency USD
Balance on 04/06                                       $1,200.00
Deposits and interest                                     220.50
Withdrawals                                              -110.00
Balance on 05/06                                       $1,310.50
Activity detail
Deposits and interest
Date         Description                                              Amount
04/23        Deposit                                                 $220.00
05/06        Interest Payment                                           0.50
Total deposits and interest $220.50\fAccount Statement
Statement Date May 6, 2025
Page 2 of 2
Withdrawals
Checks
Number      Date          $ Amount         Number      Date          $ Amount
7169        04/18            25.00         7170        04/24            65.00
Total checks $90.00
Other withdrawals
Date         Description                                              Amount
04/15        Bay Utilities                                             20.00
Total other withdrawals $20.00
Total withdrawals $110.00
Daily balance summary
Date               $ Balance            Date               $ Balance
04/06               1,200.00            04/23               1,375.00
04/15               1,180.00            04/24               1,310.00
04/18               1,155.00            05/06               1,310.50"""
fs, _, ask = outcome([s])
expect('two checks side by side', not ask and
       sorted((t['date'], t['amount']) for t in fs[0]['r']['transactions']) ==
       [('2025-04-15', -20), ('2025-04-18', -25), ('2025-04-23', 220), ('2025-04-24', -65), ('2025-05-06', 0.5)])


s = """Credit Card Statement
Account Number 9999 **** **** 9011
Currency: EUR
Statement date 30 April 2026
Payment due date 18 May 2026
Previous balance 100.00
Merchant                      Purchase Date     Date Posted      Amount EUR
QUIET FALL STATION            14/04/2026        15/04/2026            64.20
                              70.00 USD @ 0.917143
SILVER TRAM                   17/04/2026        18/04/2026            42.00
PAYMENT RECEIVED              22/04/2026        22/04/2026          100.00CR
New Balance 106.20"""
fs, _, ask = outcome([s])
expect('credit suffix after two dates', not ask and
       sorted((t['date'], t['amount']) for t in fs[0]['r']['transactions']) ==
       [('2026-04-14', -64.2), ('2026-04-17', -42), ('2026-04-22', 100)])


s = """Current Account Number     Customer Number
90127832                   380694455
Currency: ZAR
Opening balance 9 000.15
Date           Reference         Payee                   Amount           Balance
17-03-2026     307                FERN TAXI             1 200.00DR         7 800.15
18-03-2026     505                FERN TAXI REFUND      1 200.00CR         9 000.15
20-03-2026     101                GROVE STAND             108.01DR         8 892.14
Closing balance 8 892.14"""
fs, _, ask = outcome([s])
expect('balance with spaces under a reference column', not ask and
       sorted((t['date'], t['amount']) for t in fs[0]['r']['transactions']) ==
       [('2026-03-17', -1200), ('2026-03-18', 1200), ('2026-03-20', -108.01)])


# counts in a summary box over the rows are no amounts
s = """Checking Account 33445566
Currency: USD
Date         Description                        Withdrawals  Deposits     Balance
FREEDOM CHECKING                                14 ID 0014  Beginning Balance 500.00
JOINT OWNER MEMBER                              1   Total Deposits for    60.00
                                                2   Total Withdrawals for 90.00
03/16/2026   LIME CAFE                            40.00                   460.00
03/17/2026   PAYROLL                                          60.00       520.00
03/18/2026   LOFT HOTEL                           50.00                   470.00
Closing Balance 470.00"""
fs, ds, ask = outcome([s])
expect('counts in a summary box', not [d for d in ds if d['kind'] == 'missed'] and
       [t['amount'] for t in fs[0]['r']['transactions']] == [-40, 60, -50])


print(f'{checks - failed} of {checks} follow-up checks right')
if __name__ == '__main__':
    raise SystemExit(bool(failed))
