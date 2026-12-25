"""Lasting tests for the second look (py/proof.py): wrong readings that add up must be stopped, right ones must pass, and a
correction must be counted again. All statements are invented. Usage: python3 second_look.py. Exit code 1 when one fails."""
import copy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'py'))
import bankparse as b, proof
W = 5.0


def page(rows):
    ws, y = [], 60
    for r in rows:
        for x, t in [(40, r)] if isinstance(r, str) else r:
            if x < 0:
                x = -x - len(t) * W         # negative x = right edge
            for w in t.split(' '):
                ws.append(b.Word(x, y, x + len(w) * W, y + 9, w)); x += (len(w) + 0.6) * W
        y += 14
    return ws


D, X, A, B, C = 40, 110, -380, -460, -540
YR = 'Statement Period: 03/01/2026 to 03/31/2026'
head = lambda *m: [(D, 'Date'), (X, 'Description')] + list(m)
row = lambda d, x, *m: [(D, d), (X, x)] + list(m)
fails, n = [], 0


def read(rows):
    pages = [page(p) for p in (rows if isinstance(rows[0], list) and isinstance(rows[0][0], (str, list)) else [rows])]
    parse = lambda k, order=None: b.parse_pages(pages, 612.0, set(), k, order)
    r = b.other_dates(b.with_readings(parse), parse)
    return pages, r


def case(name, rows, damage=None, stop=True, answer=None, kind=None, pictures=(), want=None):
    """damage(rows of the reading) turns a right reading into the wrong one under test. want: the amounts it must hold."""
    global n
    n += 1
    pages, r = read(rows)
    if answer and r['summary'].get('readings'):
        r = proof.mix(r, [answer] * len(r['summary']['cardOrBankParts']))
    if damage:
        r = copy.deepcopy(r); damage(r['transactions']); proof.recount(r, copy.deepcopy(r['summary']))
        r['summary']['reconciled'] = True if r['summary'].get('reconciled') is not False else False
    got = proof.check(pages, r, (), pictures)
    kinds = [d['kind'] for d in got['doubts']]
    if bool(kinds) != stop or kind and kind not in kinds or want and [t['amount'] for t in r['transactions']] != want:
        fails.append(name); print('WRONG:', name, kinds, [(t['date'], t['description'], t['amount'], t['balance']) for t in r['transactions']], got['doubts'][:3])
    return pages, r


def turn(*which):
    def go(t):
        for i in which:
            t[i]['amount'] = -t[i]['amount']
    return go


OUTIN = head((A, 'Paid out'), (B, 'Paid in'))
swap = ['Current Account', YR, 'Opening Balance 500.00', OUTIN, row('03/02', 'TRANSFER TO SAVINGS', (A, '120.00')), row('03/05', 'TRANSFER FROM SAVINGS', (B, '120.00')), row('03/09', 'GROCER', (A, '20.00')), 'Closing Balance 480.00']
case('two columns, as printed', swap, stop=False, want=[-120.0, 120.0, -20.0])
case('two equal amounts swapped between the columns', swap, turn(0, 1), kind='way')

HB = head((A, 'Amount'), (C, 'Balance'))
twice = ['Checking Account', YR, 'Opening Balance 100.00', head((A, 'Amount')), row('03/02', 'CAFE NORTH', (A, '-8.50')), row('03/03', 'CAFE SOUTH', (A, '-8.50')), row('03/04', 'PAYROLL', (A, '200.00')), 'Closing Balance 283.00']
case('two rows of one amount', twice, stop=False, want=[-8.5, -8.5, 200.0])
def double(t): t[1] = {**copy.deepcopy(t[0])}
case('one of them doubled, the other dropped', twice, double)
def days(t): t[0]['date'], t[2]['date'] = t[2]['date'], t[0]['date']
case('two dates swapped', twice, days, kind='date')
def names(t): t[0]['description'], t[2]['description'] = t[2]['description'], t[0]['description']
case('two descriptions swapped', twice, names, kind='text')

left = ['VISA CREDIT CARD STATEMENT', YR, 'Credit limit 1,000.00', 'Balance represents available credit', 'Opening Balance 600.00', HB, row('03/05', 'SHOE SHOP', (A, '50.00'), (C, '650.00')), 'Closing Balance 650.00']
case('a card whose balance is the credit that is left', left, kind='way')
left2 = ['VISA', 'Account ending 2222', YR, 'Opening Balance 920.00', HB, row('03/04', 'PAYMENT THANK YOU', (A, '80.00'), (C, '1,000.00')), row('03/09', 'BOOK SHOP', (A, '60.00'), (C, '940.00')), row('03/31', 'LATE FEE', (A, '29.00'), (C, '911.00')), 'Closing Balance 911.00']
case('the same without words that say so', left2, kind='type')
case('an unsigned payment beside unsigned purchases', ['VISA CREDIT CARD STATEMENT', YR, 'Payment due date 04/20/2026', head((A, 'Amount')), row('03/04', 'PAYMENT THANK YOU', (A, '80.00')), row('03/09', 'BOOK SHOP', (A, '60.00'))])
case('a card and a bank account read as one', ['Checking Account', YR, 'Opening Balance 835.00', 'Closing Balance 1,900.00', head((A, 'Amount')), row('03/01', 'YOGA STUDIO', (A, '-580.00')), row('03/22', 'DEPOSIT', (A, '1,645.00')), 'American Express', 'Account ending 5499',
      'Balance brought forward 1,900.00', 'New Balance 2,130.00', head((A, 'Amount')), row('03/02', 'AUTOPAY STATEMENT BALANCE', (A, '-42.00')), row('03/12', 'DELI', (A, '272.00'))])
case('no year printed', ['Checking Account', 'Opening Balance 100.00', head((A, 'Amount')), row('03/14', 'CAFE', (A, '-8.50')), 'Closing Balance 91.50'], kind='year')
case('day or month first', ['Current Account', 'Statement 2026', 'Opening Balance 100.00', head((A, 'Amount')), row('03/04/2026', 'CAFE', (A, '-8.50')), row('05/04/2026', 'SHOP', (A, '-1.50')), 'Closing Balance 90.00'], kind='order')
case('no balances and no totals', ['Checking Account', YR, head((A, 'Amount')), row('03/14', 'CAFE', (A, '-8.50')), row('03/15', 'PAYROLL', (A, '20.00'))], kind='compare')
case('nothing shows which way money went', ['Checking Account', YR, head((A, 'Amount'), (C, 'Balance')), row('03/28', 'RETURN HOME DEPOT', (A, '77.79'), (C, '4,524.85')), 'Closing Balance 4,524.85'], kind='way')
case('rows inside a picture of the page', ['Checking Account', YR, head((A, 'Amount')), row('03/14', 'CAFE', (A, '-8.50')), row('03/15', 'PAYROLL', (A, '20.00'))], pictures=[(0, 40, 150, 560, 400)], kind='compare')
foreign = ['VISA CREDIT CARD STATEMENT', YR, 'Previous Balance 0.00', head((A, 'Amount')), row('03/02', 'HOTEL PARIS EUR 100.00', (A, '108.40')), row('03/09', 'CAFE', (A, '5.00')), 'New Balance 113.40']
def euros(t): t[0]['amount'] = -100.0
case('the foreign amount taken for the billed one', foreign, euros, kind='sum')
def gone(t): del t[0]
case('a row left out', twice, gone, kind='sum')
two = ['Checking Account 1111', 'Account ending 1111', YR, 'Opening Balance 100.00', 'Closing Balance 120.00', head((A, 'Amount')), row('03/02', 'SHOP A', (A, '-30.00')), row('03/03', 'DEPOSIT', (A, '50.00')),
       'Savings Account 2222', 'Account ending 2222', YR, 'Opening Balance 100.00', 'Closing Balance 120.00', head((A, 'Amount')), row('03/04', 'SHOP B', (A, '-30.00')), row('03/05', 'DEPOSIT', (A, '50.00'))]
def across(t):
    if t[0].get('account') != t[2].get('account'): t[0]['account'], t[2]['account'] = t[2]['account'], t[0]['account']
    else: t[0]['amount'] = -31.0
case('rows of two accounts exchanged', two, across)

# the day a purchase was made is the one that is saved when a posting day is printed beside it
n += 1
_, r = read(['VISA CREDIT CARD STATEMENT', 'Statement Period: 12/15/2026 to 01/14/2027', 'Previous Balance 0.00', [(D, 'Trans date'), (100, 'Post date'), (170, 'Description'), (A, 'Amount')], [(D, '12/31/2026'), (100, '01/02/2027'), (170, 'SHOE SHOP'), (A, '50.00')], [(D, '01/05/2027'), (100, '01/06/2027'), (170, 'CAFE'), (A, '5.00')], 'New Balance 55.00'])
if [t['date'] for t in r['transactions']] != ['2026-12-31', '2027-01-05']:
    fails.append('two dates'); print('WRONG: two dates', [(t['date'], t['description']) for t in r['transactions']])

# ... also when the posting day comes first
for first, second, want in (('Post date', 'Trans date', '2026-12-31'), ('Received by us', 'Transaction date', '2026-12-31'), ('Value date', 'Date', '2026-12-31'), ('Date', 'Value date', '2027-01-02')):
    n += 1
    pages, r = read(['VISA CREDIT CARD STATEMENT', 'Statement Period: 12/15/2026 to 01/14/2027', 'Previous Balance 0.00', [(D, first), (130, second), (230, 'Description'), (A, 'Amount')], [(D, '01/02/2027'), (130, '12/31/2026'), (230, 'SHOE SHOP'), (A, '50.00')], 'New Balance 50.00'])
    if [t['date'] for t in r['transactions']] != [want] or proof.check(pages, r, (), ())['doubts']:
        fails.append(first); print('WRONG: two dates,', first, second, [t['date'] for t in r['transactions']])

# a short year belongs to the date, not to the description
short = ['VISA CREDIT CARD STATEMENT', 'Statement date 24 July 2007', 'Previous Balance 0.00', [(D, 'Date'), (130, 'Details'), (A, 'Amount')], [(D, '18 Jul 07'), (130, 'LATE FEE'), (A, '12.00')], [(D, '24 Jul 07'), (130, 'SHOP'), (A, '10.00')], 'New Balance 22.00']
pages, r = case('a short year of 2007', short, stop=False)
if [t['description'] for t in r['transactions']] != ['LATE FEE', 'SHOP']:
    fails.append('short year'); print('WRONG: short year', [t['description'] for t in r['transactions']])
def left_in(t):
    for x in t: x['description'] = '07 ' + x['description']
case('a short year left in the description', short, left_in, kind='text')

# headings set in the middle of the page and the payment slip under a card's rows are no part of a row
slip = ['VISA CREDIT CARD STATEMENT', YR, 'Previous Balance 100.00', head((A, 'Amount')), row('03/02/2026', 'SHOE SHOP', (A, '50.00')), row('03/09/2026', 'CAFE', (A, '5.00')),
        [(X + 60, 'Fees')], row('03/12/2026', 'LATE FEE', (A, '10.00')), [(X + 40, 'INTEREST CHARGED')], row('03/31/2026', 'INTEREST ON PURCHASES', (A, '1.50')),
        'New Balance 166.50', [(D, 'New Balance'), (200, 'Payment Due Date'), (A, 'Minimum Payment Due')], [(D, '166.50'), (200, '04/25/2026'), (A, '25.00')]]
n += 1
_, r = read(slip)
got = [(t['description'], abs(t['amount'])) for t in r['transactions']]
if got != [('SHOE SHOP', 50.0), ('CAFE', 5.0), ('LATE FEE', 10.0), ('INTEREST ON PURCHASES', 1.5)]:
    fails.append('slip'); print('WRONG: headings in the middle, payment slip', got)

# two accounts read as one: a second balance to start from stands among the rows
joined = ['Checking Account', YR, 'Opening Balance 100.00', head((A, 'Amount')), row('03/02/2026', 'PAYROLL', (A, '50.00')), row('03/05/2026', 'DELI', (A, '-20.00')), 'Closing Balance 130.00',
          'Card Services', 'Previous Balance 130.00', 'New Balance 164.99', head((A, 'Amount')), row('03/15/2026', 'GAS STATION', (A, '34.99'))]
pages, r = read(joined)
sm = r['summary']; sm.pop('accounts', None); sm.pop('readings', None); sm.pop('cardOrBank', None)
sm.update(openingBalance=100.0, closingBalance=164.99, statementType='bank', reconciled=True)
for t, v in zip(r['transactions'], (50.0, -20.0, 34.99)): t.pop('account', None); t['amount'] = v
n += 1
if not any(d['kind'] == 'account' for d in proof.check(pages, r)['doubts']):
    fails.append('joined'); print('WRONG: two accounts read as one passed')
# a store's card whose balances also fit a bank account: nothing printed says which it is, so it must be asked
for kind_, sign in (('bank', 1), ('credit card', -1)):
    pages, r = read(['Pine Street', YR, 'Previous Balance 100.00', head((A, 'Amount'), (B, 'Balance')), row('03/02/2026', 'STATION CAFE', (A, '28.00'), (B, '128.00')), row('03/20/2026', 'TRANSFER CAFE', (A, '-50.00'), (B, '78.00')), 'New Balance 78.00'])
    for key in ('readings', 'cardOrBank', 'cardOrBankParts', 'askAbout'): r['summary'].pop(key, None)
    r['summary'].update(statementType=kind_, reconciled=True)
    for t, v in zip(r['transactions'], (28.0, -50.0)): t['amount'] = v * sign
    n += 1
    if not any(d['kind'] == 'type' for d in proof.check(pages, r)['doubts']):
        fails.append('unnamed ' + kind_); print('WRONG: account of no shown kind passed as', kind_)

# a last row without a date of its own is left out: the closing balance and the line itself give it away
pages, r = read(['Everyday Checking', YR, 'Balance brought forward 299.95', head((A, 'Amount'), (B, 'Balance')), row('03/13/2026', 'TRANSFER CAFE', (A, '-125.27'), (B, '174.68')), row('03/25/2026', 'DEPOSIT', (A, '289.89'), (B, '464.57')),
                 [(X, 'CORNER MARKET'), (A, '-10.06'), (B, '454.51')], 'Balance carried forward 454.51'])
r['transactions'] = r['transactions'][:2]; r['summary'].update(closingBalance=None, reconciled=None)
n += 1
if not {'sum', 'missed'} <= {d['kind'] for d in proof.check(pages, r)['doubts']}:
    fails.append('undated last row'); print('WRONG: an undated last row was left out unseen')

# amounts with the same mark go the same way: the first row has no balance before it, the second shows what a plus is
pages, r = read(['Mastercard Account', YR, head((A, 'Amount'), (B, 'Balance')), row('03/02/2026', 'BOOK SHOP', (A, '+18.86'), (B, '289.88')), row('03/03/2026', 'SHOE SHOP', (A, '+55.01'), (B, '234.87'))])
for key in ('readings', 'cardOrBank', 'cardOrBankParts', 'askAbout'): r['summary'].pop(key, None)
r['summary'].update(statementType='credit card')
for t, v in zip(r['transactions'], (-18.86, 55.01)): t['amount'] = v
n += 1
if not any(d['kind'] == 'way' and 0 in d['rows'] for d in proof.check(pages, r)['doubts']):
    fails.append('same mark'); print('WRONG: the same mark was read both ways')

# TD Canada prints the date after the amounts, glued together
W_, D_, B_ = -330, -410, -560
td = lambda x, out, in_, day, bal='': [(40, x)] + [(c, v) for c, v in ((W_, out), (D_, in_), (430, day), (B_, bal)) if v]
heads_ = td('Description', 'Withdrawals', 'Deposits', 'Date', 'Balance')
pages, r = read([['TD CANADA TRUST', 'Statement From - To', 'FEB 27/26 - MAR 31/26', 'EVERY DAY CHEQUING ACCOUNT', heads_, td('STARTING BALANCE', '', '', 'FEB27', '1,500.00'), td('PAYROLL ACME', '', '2,200.00', 'MAR05'),
                  td('SEND E-TFR', '300.00', '', 'MAR05', '3,400.00'), td('GROCERY MART', '38.75', '', 'MAR06', '3,361.25')], [heads_, td('ATM W/D 0001', '100.00', '', 'MAR 09', '3,261.25'), td('MONTHLY FEE', '16.95', '', 'MAR31', '3,244.30')]])
n += 1
got, d = [(t['date'][5:], t['amount']) for t in r['transactions']], proof.check(pages, r)['doubts']
if got != [('03-05', 2200.0), ('03-05', -300.0), ('03-06', -38.75), ('03-09', -100.0), ('03-31', -16.95)] or [(x['kind'], x['ask']) for x in d] != [('gap', True)]:       # it prints no closing balance: one look at the last row
    fails.append('date last'); print('WRONG: date after the amounts', got, d)

# ChatGPT's review of 24 December 2026: ten statements that slipped through. days: what the rows must be dated
def found(name, rows, amounts, days=None, asks=None, pictures=(), currency=None, posted=None):
    global n
    n += 1
    pages, r = read(rows)
    doubts = proof.check(pages, r, (), pictures)['doubts']
    tx = [t for t in r['transactions'] if not t.get('pending')]
    good = [t['amount'] for t in tx] == amounts and (not days or [t['date'] for t in tx] == days) and (not currency or r['summary'].get('currency') == currency)
    if not good and not doubts or bool(asks) != bool(doubts) or asks and asks not in [d['kind'] for d in doubts] or asks is None and not good:
        fails.append(name); print('WRONG:', name, [(t['date'], t['description'], t['amount'], t.get('dateOther')) for t in tx], r['summary'].get('currency'), [(d['kind'], d['text'][:90]) for d in doubts])
    return r


am = head((C, 'Amount'))
avail = lambda *top: ['Credit Card Statement', 'Currency: USD', 'Credit Limit 1500.00', *top, head((A, 'Amount'), (C, 'Available Balance')), row('03/16/2026', 'RIVER CAFE', (A, '-25.00'), (C, '975.00')), row('03/17/2026', 'MAPLE INN', (A, '-80.00'), (C, '895.00')), 'Available Credit 895.00']
found('available credit under a summary', avail('Total Purchases 105.00', 'Payments and Credits 0.00', 'Opening Available Credit 1000.00'), [-25.0, -80.0], asks='way')
found('a full return', ['Credit Card Statement', 'Previous Balance 100.00', am, 'Payments and Credits', row('03/15/2026', 'PAYMENT RECEIVED', (C, '100.00')), 'New Charges and Adjustments', row('03/17/2026', 'LINDEN CLOTH', (C, '84.73')), row('03/18/2026', 'LINDEN CLOTH RETURN', (C, '-84.73')), 'New Balance 0.00'], [100.0, -84.73, 84.73])
for name in ('Pending Authorizations', 'Holds and authorizations', 'Transactions not yet posted', 'Pending card holds'):
    found(name, ['Everyday Checking Account', 'Currency: USD', 'Opening Balance 500.00', am, row('03/16/2026', 'RIVER CAFE', (C, '-25.00')), 'Closing Balance 475.00', name, am, row('03/17/2026', 'MAPLE INN', (C, '-80.00')), row('03/17/2026', 'MAPLE INN REVERSAL', (C, '80.00'))], [-25.0])
hidden = ['Checking Account Statement', 'Opening Balance 1,000.00', am, row('03/15/2026', 'PINE CAFE', (C, '-20.00')), ' ', ' ', row('03/18/2026', 'PAPER SHOP', (C, '-15.00')), 'Closing Balance 965.00']
found('rows in a picture', hidden, [-20.0, -15.0], asks='compare', pictures=[(0, 36, 114, 560, 140)])
for where, at, y in (('above the first row', 3, 100), ('under the last row', 5, 128)):
    kept = hidden[:4] + hidden[6:]
    found('rows in a picture ' + where, kept[:at] + [' ', ' '] + kept[at:], [-20.0, -15.0], asks='compare', pictures=[(0, 36, y, 560, y + 26)])
found('a logo beside the rows', hidden[:4] + hidden[6:], [-20.0, -15.0], pictures=[(0, 36, 40, 180, 70)])
found('a printed total says more', hidden[:1] + ['Total Withdrawals 62.00', 'Total Deposits 27.00'] + hidden[1:4] + hidden[6:], [-20.0, -15.0], asks='compare')
found('printed totals agree', hidden[:1] + ['Total Withdrawals 35.00', 'Total Deposits 0.00'] + hidden[1:4] + hidden[6:], [-20.0, -15.0])
found('dollars of another country', ['Everyday Checking Account (CAD)', 'Opening Balance $1,000.00', am, row('03/16/2026', 'RIVER CAFE USD 12.00', (C, '-16.20')), row('03/18/2026', 'MAPLE INN USD 100.00', (C, '-135.00')), 'Closing Balance $848.80'], [-16.2, -135.0], currency='CAD')
for first in ('Date Posted', 'Posting Date', 'Date Processed', 'Settlement Date', 'Entered'):
    two = [(D, first), (130, 'Transaction Date'), (240, 'Description'), (C, 'Amount')]
    found(first, ['Credit Card Statement', 'Previous Balance 1,000.00', two, [(D, '01/02/2026'), (130, '12/31/2025'), (240, 'PINE CAFE'), (C, '20.00')], [(D, '01/17/2026'), (130, '01/16/2026'), (240, 'PAPER SHOP'), (C, '15.00')], 'New Balance 1,035.00'],
          [-20.0, -15.0], None if first == 'Entered' else ['2025-12-31', '2026-01-16'], asks='order' if first == 'Entered' else None)
uk = lambda h, *more: ['Current Account Statement', 'Statement period 1 March 2026 to 31 March 2026', 'Opening Balance 1,000.00', [(D, h), (190, 'Description'), (C, 'Amount')], row('04/03/2026', '', )[:1] + [(190, 'PINE CAFE'), (C, '-20.00')], row('05/03/2026', '')[:1] + [(190, 'PAPER SHOP'), (C, '-15.00')], 'Closing Balance 965.00', *more]
found('card expiry', uk('Date (DD/MM/YYYY)', 'Card expiry 08/28'), [-20.0, -15.0], ['2026-03-04', '2026-03-05'])
short = lambda *top: ['Everyday Checking', *top, 'Opening balance 1000.00', am]
found('December on a January statement', short('January 2026 Statement', 'Statement period: 12/15 - 01/15') + [row('12/28', 'HILLFOG', (C, '-20.00')), row('12/30', 'MAYBANKER', (C, '-30.00')), 'Closing balance 950.00'], [-20.0, -30.0], ['2025-12-28', '2025-12-30'])
ny = [row('12/28', 'HILLFOG', (C, '-20.00')), row('01/05', 'MAYBANKER', (C, '-30.00')), 'Closing balance 950.00']
found('the day it was issued', short('Statement period: 12/15 - 01/15', 'Statement issued: 01/16/2026') + ny, [-20.0, -30.0], ['2025-12-28', '2026-01-05'])
r = found('no year at all', short() + ny, [-20.0, -30.0], asks='year')
if [int(t['date'][:4]) - int(r['transactions'][0]['date'][:4]) for t in r['transactions']] != [0, 1]:
    fails.append('new year'); print('WRONG: the year after New Year', [t['date'] for t in r['transactions']])
two = lambda no, op, h, d1, d2, a, c, cl: ['Everyday Checking', f'Account ending {no}', f'Opening balance {op}', [(D, h), (190, 'Description'), (C, 'Amount')], [(D, d1), (190, a), (C, '-20.00')], [(D, d2), (190, c), (C, '-30.00')], f'Closing balance {cl}']
found('two date formats', [two('1111', '1000.00', 'Date (DD/MM/YYYY)', '05/03/2026', '06/03/2026', 'HILLFOG', 'MAYBANKER', '950.00'), two('2222', '250.00', 'Date (MM/DD/YYYY)', '03/05/2026', '03/06/2026', 'SHOPSHOP', 'RED ROSES', '200.00')],
      [-20.0, -30.0, -20.0, -30.0], ['2026-03-05', '2026-03-06', '2026-03-05', '2026-03-06'])
r = found('two orders, nothing says which', [two('1111', '1000.00', 'Date', '05/03/2026', '06/03/2026', 'HILLFOG', 'MAYBANKER', '950.00'), two('2222', '250.00', 'Date', '03/05/2026', '03/06/2026', 'SHOPSHOP', 'RED ROSES', '200.00')], [-20.0, -30.0, -20.0, -30.0], asks='order')

# a correction is counted again, and undoing it gives the first sums back
for name, rows in (('bank', twice), ('two columns', swap)):
    n += 1
    _, r = read(rows); first = copy.deepcopy(r); before = copy.deepcopy(r['summary'])
    r['transactions'][0]['amount'] -= 1; proof.recount(r, before); off = r['summary']['reconciled']
    r['transactions'][0]['amount'] += 1; proof.recount(r, before)
    keys = ('reconciled', 'totalCredits', 'totalDebits', 'netChange')
    if off is not False or any(r['summary'][k] != first['summary'][k] for k in keys):
        fails.append('recount ' + name); print('WRONG: recount', name, off, [(first['summary'][k], r['summary'][k]) for k in keys])

print(f'{n - len(fails)} of {n} second-look cases right')
if __name__ == "__main__":
    sys.exit(bool(fails))
