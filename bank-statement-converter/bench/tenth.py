"""The tenth outside review: a card in credit, repeated amounts, notes under the table, other papers' numbers and names, with relatives of each."""
import sys
sys.path[:0] = [__file__.rsplit('/', 1)[0] or '.']
import ninth
from ninth import plain, ask, either, row, st, judge
ninth.C.clear()

# 01 a card whose purchases carry a minus while the balance falls
CARD = 'Credit Card Account 11223344\nCurrency: USD\nCredit Limit 1000.00\nStatement period 03/01/2026 - 03/31/2026'
def card(rows, end='', o='100.00', c='35.00', bal=False):
    return f'{CARD}\nPrevious Balance {o}\n' + row('Date', 'Description', 'Amount', *(['Balance'] if bal else [])) + '\n' + '\n'.join(row(*r) for r in rows) + f'\nNew Balance {c}\n{end}\n'
for end in ('No payment is due. Your account is in credit.', 'Your account has a credit balance of $35.00.', 'All withdrawals and purchases are shown as negative amounts.', 'Your card is $35.00 in credit.', 'Credit balance: do not pay.', ''):
    for a, b in (('GAS STATION', 'ATM WITHDRAWAL'), ('RED STORE', 'BLUE CAFE')):
        either(f'card in credit | {end} | {a}', card([('03/15/2026', a, '-25.00'), ('03/16/2026', b, '-40.00')], end), [-25.0, -40.0])
        either(f'card in credit, balances | {end} | {a}', card([('03/16/2026', b, '-40.00', '35.00'), ('03/15/2026', a, '-25.00', '75.00')], end, bal=True), [-25.0, -40.0])
        either(f'card in credit, balances in order | {end} | {a}', card([('03/15/2026', a, '-25.00', '75.00'), ('03/16/2026', b, '-40.00', '35.00')], end, bal=True), [-25.0, -40.0])
plain('card with two payments', card([('03/15/2026', 'PAYMENT THANK YOU', '-25.00'), ('03/16/2026', 'ONLINE PAYMENT', '-40.00')]), [25.0, 40.0], '3344', 'USD')
plain('card with a payment and purchases', card([('03/15/2026', 'PAYMENT THANK YOU', '-90.00'), ('03/16/2026', 'RED STORE', '25.00')]), [90.0, -25.0], '3344', 'USD')
for o, c in (('20.00CR', '30.00'), ('20.00 CR', '30.00'), ('80.00CR', '30.00CR')):
    either(f'card balance {o} to {c}', card([('03/16/2026', 'RED STORE', '50.00')], o=o, c=c), [-50.0], '3344', 'USD')

# 02 the same amount twice on one day, and an undated pair that cancels
CH, DC = 'Checking Account 11122233\nCurrency: USD', ('Debited', 'Credited')
Z = ('03/19/2026', 'Deposit', '', '125.00')
for a, b, c in (('ATM Withdrawal REF 8173', 'ATM Withdrawal REF 7724', 'ATM Reversal REF 7724'), ('ATM Withdrawal', 'ATM Withdrawal', 'ATM Reversal'), ('RED CAFE', 'BLUE CAFE', 'BLUE CAFE REFUND'), ('Check 101', 'Check 102', 'Check 102 Returned'), ('Transfer 55', 'Transfer 56', 'Transfer 56 back')):
    R = [('03/16/2026', a, '20.00'), ('', b, '20.00'), ('', c, '', '20.00'), Z]
    either('repeated ' + a + b, st(CH, R, '300.00', '405.00', DC), [-20.0, -20.0, 20.0, 125.0], '2233', 'USD')
    either('repeated one column ' + a + b, st(CH, [('03/16/2026', a, '-20.00'), ('', b, '-20.00'), ('', c, '20.00'), ('03/19/2026', 'Deposit', '125.00')], '300.00', '405.00'), [-20.0, -20.0, 20.0, 125.0], '2233', 'USD')
# 03 a date carried over to the next page
def pages(date, a='40.00', close='385.00', top=CH, w=(37, 10, 14)):
    head = row('Date', 'Description', *DC)
    return (f'{CH}\nOpening Balance 300.00\n{head}\n' + row('03/16/2026', 'ATM Withdrawal REF 8173', a) + f'\n\f{top}\n{head}\n{date}\n' + '\n'.join(row(*r) for r in (('', 'ATM Withdrawal REF 7724', '20.00'), ('', 'ATM Reversal REF 7724', '', '20.00'), Z)) + f'\nClosing Balance {close}\n')
for date in ('03/16/2026 continued', '03/16/2026 (continued)', '03/16/2026', 'March 16, 2026 continued', 'Continued', '', '03/16/2026 cont.'):
    either('over the page | ' + date, pages(date), [-40.0, -20.0, 20.0, 125.0], '2233', 'USD')
    either('over the page, bare top | ' + date, pages(date, top='Page 2'), [-40.0, -20.0, 20.0, 125.0], '2233', 'USD')
    either('over the page, same amount | ' + date, pages(date, '20.00', '405.00'), [-20.0, -20.0, 20.0, 125.0], '2233', 'USD')

# 04 marks that a note explains
def note(end, text='RED HOTEL*', extra=''):
    return st(CH, [('03/16/2026', 'ATM WITHDRAWAL', '-40.00', '260.00'), ('03/17/2026', text, '-70.00', '190.00')], '300.00', None, ('Amount', 'Balance'), end=end)
for n in ('* Pending card authorizations: $70.00', 'Items marked * remain pending.', '* = Amount reserved on your card', '* Card hold $70.00', '* Reserved: 70.00', 'An asterisk (*) marks a pending item.', 'Transactions with * have not posted.', '* Amount blocked by the merchant', '* Card authorization', '* Hotel deposit, amount may change', 'Entries shown with an * are temporary holds.', '* These are not final', '* Temporary card charge',
          '* Total pending: 70.00', '(*) pending', 'Note: * pending purchases', '* The card issuer reserved this amount', '* Funds held for the merchant', 'Pending items are marked *', 'Pending transactions are marked with an asterisk.', 'Asterisk = pending', '* Processing', '* Card transaction in process'):
    ask('mark: ' + n, note(n))
for n in ('* The transaction was completed', '* Verified by PIN', '* Transactions made using a digital wallet', '* Processed electronically', '* Paid by phone', '* Contactless payment', '* Foreign transaction', '* Signature verified', '* Chip and PIN', '* Apple Pay', '* Posted', '* Tax deductible', '* Eligible for rewards'):
    plain('harmless mark: ' + n, note(n, 'GROCERY MARKET*') + 'Closing Balance 190.00\n', [-40.0, -70.0], '2233', 'USD')
AV = 'Checking Account 17786633\nCurrency: USD'
plain('dagger processed electronically', st(AV, [('03/16/2026', 'ATM Withdrawal', '-20.00'), ('03/17/2026', 'ACCTVERIFY DEPOSIT', '.13†'), ('03/17/2026', 'ACCTVERIFY WITHDRAWAL', '-.13†'), ('03/19/2026', 'Deposit', '125.00')], '300.00', '405.00', end='† Processed electronically'), [-20.0, .13, -.13, 125.0], '6633')

# 05 a balance that counts what is not posted
def inc(end, text='CARD AUTHORIZATION LAKE HOTEL'):
    return st('Checking Account 80112233\nCurrency: USD', [('04/16/2026', 'ATM WITHDRAWAL', '-40.00', '460.00'), ('04/17/2026', text, '-25.00', '435.00')], '500.00', None, ('Amount', 'Balance'), end=end)
for n in ('Your balance includes card authorizations that have not yet posted.', 'Card authorizations are included in the balance before they post.', 'Your balance includes pending card authorizations.', 'The balance shown counts authorizations not yet posted.', 'Authorizations reduce your balance before they post.', 'Holds are already deducted from the balance shown.', 'Pending items are part of the balance.', 'The balance includes items that have not been posted.', 'Card holds lower the balance until they post.', 'Balance is after pending items.', 'Unposted card payments are already subtracted from the balance.'):
    ask('counts: ' + n, inc(n)); ask('counts, shop: ' + n, inc(n, 'LAKE HOTEL'))
for n in ('Pending transactions are not included in the balance.', 'The balance does not include authorizations.', 'Your balance excludes pending items.', 'Card authorizations that have not posted are not shown.', 'Your balance includes posted transactions only.'):
    plain('posted only: ' + n, inc(n, 'LAKE HOTEL') + 'Closing Balance 435.00\n', [-40.0, -25.0], '2233', 'USD')
for h in ('POSTED TRANSACTIONS ONLY', 'Only posted transactions are included below.', 'This list shows posted transactions only.', 'Posted transactions'):
    (either if h == 'Posted transactions' else plain)('available, but ' + h, f'{CH}\nOpening Balance 300.00\n{h}\n' + row('Posted Date', 'Description', 'Amount', 'Available Balance', w=(37, 8, 20)) + '\n' + row('03/16/2026', 'ATM WITHDRAWAL', '-40.00', '260.00', w=(37, 8, 20)) + '\n' + row('03/17/2026', 'RED HOTEL', '-70.00', '190.00', w=(37, 8, 20)) + '\nClosing Balance 190.00\n', [-40.0, -70.0], '2233', 'USD')

# 06 the day of the purchase in a column further on
for a in ('Date Posted', 'Posted', 'Post Dt', 'Posting Date', 'Date', 'Booked', 'Process Date', 'Entry Dt', 'Value Dt'):
    for b in ('Txn Date', 'Purchase Dt', 'Transaction Dt', 'Tran Date', 'Trn Date', 'Trans Dt', 'Txn Dt', 'Date of Purchase', 'Bought', 'Trans', 'Purchased On', 'Sale Dt', 'Tx Date', 'Date Txn', 'Activity Date', 'Original Date', 'Date Made'):
        either(f'{a} / {b}', f"""Credit Card Account (GBP)
Previous Balance 500.00
Payment Due Date 12 April 2025
{a:<19}Description          {b:<22}Amount
18/03/2025         FIR HOTEL            14/03/2025             20.00
New Balance 520.00
""", [-20.0], None, 'GBP', '2025-03-14')

# 07 month and year in a footer is no evidence for the order of day and month
GB = 'Current Account (GBP)\n'
FOOT = ('Card valid to 02/28', 'Statement 01/25', 'Card valid thru 02/28', 'Expiry 02/28', 'Form 04/25', 'Version 02/28', 'Sheet 02/25', 'Your card expires 02/28', 'Statement No 03/25', 'Rev 04/28', 'Ref 02/28', 'Valid until 02/28', 'Statement number 02/28')
for per in ('Statement Period: 1 March 2025 to 31 March 2025', 'Statement date 31 March 2025', 'Period 01/03/2025 - 31/03/2025', 'March 2025'):
    for f in FOOT:
        for d in ('04/03/2025', '03/04/2025'):
            want = '2025-03-04'
            either(f'footer {f} | {per} | {d}', st(GB + per, [(d, 'LINDEN BOOKS', '-20.00')], end=f), [-20.0], None, 'GBP', None if d == '03/04/2025' else want)
for f in FOOT:
    either(f'footer, two rows | {f}', st(GB + 'Statement Period: 1 March 2025 to 31 March 2025', [('04/03/2025', 'LINDEN BOOKS', '-10.00'), ('14/03/2025', 'FIR BOOKS', '-10.00')], end=f), [-10.0, -10.0], None, 'GBP', '2025-03-04')

# 08 the year of the paper is not the year of the rows
for per in ('Period from March 1, 2024\nTo March 31, 2024', 'Statement for 2024', 'Period from 1 March 2024\nTo 31 March 2024', 'From: 01/03/2024\nTo: 31/03/2024', 'Year 2024', 'Tax year 2024', 'Period start 1 March 2024\nPeriod end 31 March 2024', '2024', 'Statement Period\n1 March 2024 to 31 March 2024', 'Statement date 31 March 2024', 'March 2024'):
    for f in ('Reissued 24/03/2025', 'Re-issued 24/03/2025', 'Second copy 24/03/2025', 'Sent 24/03/2025', 'Posted to you on 24/03/2025', 'Certified 24/03/2025', 'Reissue date 24 March 2025', 'Mailed March 24, 2025', 'Replacement statement 24/03/2025', 'Date: 24/03/2025', '24/03/2025', 'Regenerated 24/03/2025', 'Reproduced 24/03/2025', 'As requested 24/03/2025', 'Ordered 24/03/2025'):
        either(f'{per} | {f}', st(GB + per, [('14 Mar', 'LINDEN BOOKS', '-20.00')], end=f), [-20.0], None, 'GBP', '2024-03-14')
        either(f'top: {per} | {f}', st(GB + f + '\n' + per, [('14 Mar', 'LINDEN BOOKS', '-20.00')]), [-20.0], None, 'GBP', '2024-03-14')

# 09 the kind of account
US = '\nCurrency: USD'
R = [('03/16/2026', 'FERN BOOKS', '-20.00')]
for bank in ('HIGHLAND SAVINGS BANK', 'First Savings & Loan', 'Metro Savings Bank, N.A.', 'Peoples Savings', 'Citizens Savings and Loan Association', 'HOME SAVINGS CREDIT UNION', 'National Savings Institution', 'Metro Bank'):
    for title, kind in (('Everyday Checking Account 55662211', 'CHECKING'), ('Money Market Account 55662211', 'MONEYMRKT'), ('Smart Savings Account 55662211', 'SAVINGS'), ('Account 55662211\nAccount Type: Savings - Interest Earned 5.00', 'SAVINGS'), ('Account 55662211\nAccount Type: Checking', 'CHECKING'), ('Account 55662211\nProduct: Money Market', 'MONEYMRKT'), ('Checking 55662211', 'CHECKING')):
        either(f'{bank} | {title}', st(f'{bank}\n{title}{US}', R), [-20.0], '2211', 'USD', None, kind)
for x, kind in (('Savings 5.00% APY', 'SAVINGS'), ('Savings Account 55662211   Balance 980.00', 'SAVINGS'), ('Type: Money Market  Interest 5.00', 'MONEYMRKT'), ('Overdraft from savings\nChecking Account', 'CHECKING'), ('Checking with savings sweep', 'CHECKING')):
    either('kind ' + x, st(f'Metro Bank\nAccount 55662211\n{x}{US}', R), [-20.0], '2211', 'USD', None, kind)

# 10-11 whose number
for head, end in (('ACCOUNT STATEMENT\nLinked Account Details\nAccount Number 11223344\nChecking Account Statement\nAccount Number\n55662211', '2211'), ('Member Account Number: 11223344\nChecking - 55662211', '2211'), ('Member Account Number: 11223344\nChecking ***2211', '2211'), ('Member Account Number: 11223344\nChecking xxxx2211', '2211'),
                  ('Member Account Number: 11223344\nChecking (2211)', '2211'), ('Member Account Number: 11223344\nChecking ending in 2211', '2211'), ('Member Number: 11223344\nChecking #55662211', '2211'), ('Account Number: 11223344\nSuffix: 2211 Checking', '2211'), ('Member No 11223344\nEveryday Checking: 55662211', '2211'), ('Relationship Account 11223344\nChecking 55662211', '2211'),
                  ('Checking account\nAccount number: 55660000\nCustomer Account: 11223344', '0000'), ('Checking Account 55660000\nCustomer number 11223344', '0000'), ('Checking Account ending 0000\nMember Account 11223344', '0000'), ('Portfolio Account 11223344\nIncluded: Checking 55662211', '2211'), ('Account of the payer 11223344\nChecking Account 55662211', '2211'), ('Checking Account 55662211\nHousehold Account 11223344', '2211'),
                  ('Linked Accounts\nSavings 11223344\nYour account\nChecking 55662211', '2211'), ('Overdraft Account\n11223344\nChecking Account\n55662211', '2211'), ('Account holder no. 11223344\nChecking no. 55662211', '2211'), ('Client Account No 11223344\nChecking A/C 5566-2211', '2211'), ('Access number 11223344\nAccount 5566 2211\nChecking', '2211'), ('User Account: 11223344\nChecking 5566-2211', '2211')):
    either('number ' + head.replace('\n', ' / '), st(head + US, R), [-20.0], end, 'USD')
plain('number, one only', st('Checking Account\nAccount Number: 55662211' + US, R), [-20.0], '2211', 'USD', None, 'CHECKING')
plain('number and routing', st('Checking Account\nAccount Number: 55662211\nRouting Number: 011000015' + US, R), [-20.0], '2211', 'USD', None, 'CHECKING')

# 12 numbered shares of one member
def share(title, o, c, r):
    return st('Member Account Number: 50100213\n' + title + US, [r], o, c)
for t in ('SAVINGS - %s - REGULAR', 'Regular Savings (%s)', 'Regular Savings %s', 'Share %s Regular Savings', 'Regular Savings ID %s', 'Savings Suffix %s', 'Regular Savings S%s', '%s Regular Savings', 'Regular Savings-%s', 'Regular Savings #%s', 'Savings\nShare ID %s', 'Savings\nSuffix: %s', 'Savings/%s'):
    for a, b in (('0001', '0002'), ('01', '02'), ('1', '2')):
        ninth.C[f'shares {t} {a}'] = ([share(t % a, '1000.00', '980.00', ('03/16/2026', 'FERN BOOKS', '-20.00')), share(t % b, '980.00', '950.00', ('03/26/2026', 'BAY BOOKS', '-30.00'))], 'apart')

# 13-14 the currency
IB = '\nIBAN GB18DEMO60061622334455'
for who in ('European Timber Ltd', 'Eurotech Ltd', 'Euro Garages Ltd', 'Sterling Joinery Ltd', 'Yen Foods Ltd', 'Dollar Rent Ltd', 'Rand Mining Ltd', 'Polish Zloty Coins Ltd', 'Euro Foods', 'Swiss Francis Ltd', 'USD Partners', 'Pound Stretcher Ltd'):
    either('holder ' + who, st(f'Current Account\nAccount holder: {who}\nAccount denomination: UK pounds{IB}', [('14/03/2025', 'LINDEN BOOKS', '-20.00')]), [-20.0], None, 'GBP')
    either('name alone ' + who, st(f'Current Account\n{who}\nAccount denomination: UK pounds{IB}', [('14/03/2025', 'LINDEN BOOKS', '-20.00')]), [-20.0], None, 'GBP')
for t, cur in (('US$ Foreign Currency Deposit Account', 'USD'), ('Foreign Exchange Account (US$)', 'USD'), ('Foreign Currency Account - Euro', 'EUR'), ('Euro Foreign Currency Account', 'EUR'), ('FX Account US Dollars', 'USD'), ('Currency Account in US$', 'USD'), ('Foreign Currency Account\nHeld in US dollars', 'USD'), ('Foreign Currency Account\nDenomination: USD', 'USD'), ('International Payments Account USD', 'USD'), ('Dollar Account', 'USD'), ('Foreign Currency Account\nUnited States Dollar', 'USD'),
               ('Export Account €', 'EUR'), ('Foreign Currency Account\nCCY USD', 'USD'), ('Foreign Currency Account\nAll figures US$', 'USD'), ('Transfer Account (EUR)', 'EUR'), ('Foreign Currency Call Deposit EUR', 'EUR'), ('Foreign Currency Account\nDenominated in euros', 'EUR'), ('Foreign Exchange Account (CHF)', 'CHF')):
    either('currency ' + t.replace('\n', ' / '), st(t + IB, [('14/03/2025', 'LINDEN BOOKS', '-20.00')]), [-20.0], None, cur)

if __name__ == '__main__':
    judge('tenth review')
