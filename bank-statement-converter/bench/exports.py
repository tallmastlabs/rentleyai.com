"""Lasting tests for the files people import: accounts and currencies stay apart, nothing is made up.
All statements are invented. Usage: python3 exports.py. Exit code 1 on a failure."""
import importlib.util, io, os, re, sys, csv
HERE = os.path.dirname(os.path.abspath(__file__))
D = next(d for d in (os.path.join(HERE, '..', 'py'), os.path.join(HERE, '..', 'src')) if os.path.exists(os.path.join(d, 'export.py')))
def load(n):
    sp = importlib.util.spec_from_file_location(n, os.path.join(D, n + '.py')); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m
b, e = load('bankparse'), load('export')
W = 5.0
def page(rows):
    ws, y = [], 60
    for r in rows:
        for x, t in ([(40, r)] if isinstance(r, str) else r):
            if x < 0: x = -x - len(t) * W
            for w in t.split(' '):
                if w: ws.append(b.Word(x, y, x + len(w) * W, y + 9, w))
                x += (len(w) + 0.6) * W
        y += 14
    return ws
def st(title, op, rows, cur='', close=True, bal=True, label=('Opening Balance', 'Closing Balance')):
    out = [title, [(40, 'Date'), (110, 'Description'), (-380, 'Amount' + cur)] + ([(-540, 'Balance' + cur)] if bal else [])]
    if op is not None: out.insert(1, f'{label[0]} {op:,.2f}')
    n = op or 0
    for d, t, a in rows:
        n = round(n + a, 2)
        out.append([(40, d), (110, t), (-380, f'{a:,.2f}')] + ([(-540, f'{n:,.2f}')] if bal else []))
    return out + ([f'{label[1]} {n:,.2f}'] if close else [])
def parse(*rows): return b.parse_pages([page(r) for r in rows])
bad = []
def ok(name, cond, got=''):
    if not cond: bad.append(name); print('FAIL', name, got)
tag = lambda t, x: re.findall(f'<{t}>([^\n]*)', x.decode('cp1252'))
jan = st('Account Number: 000012345678 Statement 01/01/2026 to 01/31/2026', 100, [('01/05/2026', 'PAYROLL', 500), ('01/20/2026', 'RENT', -200)])
feb = st('Account Number: 000012345678 Statement 02/01/2026 to 02/28/2026', 400, [('02/05/2026', 'PAYROLL', 500), ('02/20/2026', 'RENT', -200)])
oth = st('Account Number: 000099998765 Statement 01/01/2026 to 01/31/2026', 50, [('01/06/2026', 'COFFEE', -5), ('01/21/2026', 'BOOKS', -20)])
gbp = st('Statement 01/01/2026 to 31/01/2026', 80, [('15/01/2026', 'TESCO', -5), ('21/01/2026', 'BOOKS', -20)], ' (£)')
J, F, O, G = ('jan.pdf', parse(jan)), ('feb.pdf', parse(feb)), ('other.pdf', parse(oth)), ('uk.pdf', parse(gbp))
x = e.import_files([J], 'ofx')
ok('one statement, one file', [n for n, _ in x] == ['jan.ofx'], x)
ok('account number from the statement', tag('ACCTID', x[0][1]) == ['5678'], tag('ACCTID', x[0][1]))
x = e.import_files([F, J], 'ofx')
ok('two months of one account are joined', len(x) == 1 and tag('BALAMT', x[0][1]) == ['700.00'] and len(tag('TRNAMT', x[0][1])) == 4, [(n, tag('BALAMT', t)) for n, t in x])
for fmt in ('ofx', 'xero', 'quickbooks'):
    x = e.import_files([J, O, G], fmt)
    ok('three accounts, three files: ' + fmt, len(x) == 3 and len({n for n, _ in x}) == 3, [n for n, _ in x])
x = e.import_files([J, O, G], 'ofx')
ok('currencies', [tag('CURDEF', t)[0] for _, t in x] == ['USD', 'USD', 'GBP'], [tag('CURDEF', t) for _, t in x])
ok('ids differ', len({tag('ACCTID', t)[0] for _, t in x}) == 3, [tag('ACCTID', t) for _, t in x])
two = parse(jan, oth)
ok('two accounts found', two['summary'].get('sectionKind') == 'accounts', two['summary'])
x = e.import_files([('both.pdf', two)], 'ofx')
ok('two accounts in one PDF', [n for n, _ in x] == ['both-account-1.ofx', 'both-account-2.ofx'] and [tag('BALAMT', t)[0] for _, t in x] == ['400.00', '25.00'], [(n, tag('BALAMT', t)) for n, t in x])
ok('account column', list(csv.reader(io.StringIO(e.to_csv([('both.pdf', two)]).decode('utf-8-sig'))))[1][0] == 'Account 1 (ending 5678)', '')
ok('no extra columns for one statement', e.to_csv([J]).decode('utf-8-sig').startswith('Date,'), '')
ok('file column', e.to_csv([J, O]).decode('utf-8-sig').splitlines()[1].startswith('jan.pdf,'), '')
nob = parse(st('Statement 01/01/2026 to 01/31/2026', None, [('01/05/2026', 'PAYROLL', 500), ('01/20/2026', 'RENT', -200)], close=False, bal=False))
x = e.import_files([('n.pdf', nob)], 'ofx')
ok('no closing balance is made up', tag('BALAMT', x[0][1]) == [], tag('BALAMT', x[0][1]))
z1 = parse(st('Statement 01/01/2026 to 01/31/2026', 100, [('01/05/2026', 'A', 5), ('01/20/2026', 'B', -2)]))
z2 = parse(st('Statement 02/01/2026 to 02/28/2026', 103, [('02/05/2026', 'A', 5), ('02/20/2026', 'B', -2)]))
z3 = parse(st('Statement 02/01/2026 to 02/28/2026', 777, [('02/05/2026', 'A', 5), ('02/20/2026', 'B', -2)]))
ok('joined by balance', len(e.import_files([('a.pdf', z1), ('b.pdf', z2)], 'ofx')) == 1)
ok('not joined without proof', len(e.import_files([('a.pdf', z1), ('b.pdf', z3)], 'ofx')) == 2)
sh = st('Member Number 11 Account Number: 000000007890 Statement 01/01/2026 to 01/31/2026', 5, [('01/07/2026', 'DIVIDEND', 1), ('01/22/2026', 'FEE', -2)])
x = e.import_files([('cu.pdf', parse(st('Account Number: 000000007890 Statement 01/01/2026 to 01/31/2026', 900, [('01/05/2026', 'PAY', 5), ('01/20/2026', 'GAS', -2)]), sh))], 'ofx')
ok('one member number, two accounts: ids differ', len(x) == 2 and len({tag('ACCTID', t)[0] for _, t in x}) == 2, [tag('ACCTID', t) for _, t in x])
card = parse(['VISA CREDIT CARD STATEMENT', 'Statement Period: 03/01/2026 to 03/31/2026', 'Previous Balance 100.00', [(40, 'Date'), (110, 'Description'), (-380, 'Amount')],
              [(40, '03/05'), (110, 'COFFEE SHOP'), (-380, '20.00')], [(110, '14.00 X 1.428571428 (EXCHG RATE)')], [(40, '03/10'), (110, 'PAYMENT THANK YOU'), (-380, '-50.00')], 'New Balance 70.00'])
ok('rate line is not a purchase', [t['amount'] for t in card['transactions']] == [-20.0, 50.0] and card['summary']['reconciled'], card)
x = e.import_files([('c.pdf', card)], 'ofx')
ok('card debt is negative', tag('BALAMT', x[0][1]) == ['-70.00'] and b'CREDITCARDMSGSRSV1' in x[0][1], tag('BALAMT', x[0][1]))
try:
    import openpyxl
except ImportError:
    openpyxl = None
if openpyxl:
    J[1]['transactions'][0]['description'] = '=1+1 "X"'
    ws = openpyxl.load_workbook(io.BytesIO(e.to_xlsx([J])))['Transactions']
    ok('text that starts with =', ws['B2'].data_type == 's' and ws['B2'].value == '=1+1 "X"', (ws['B2'].data_type, ws['B2'].value))
    ws = openpyxl.load_workbook(io.BytesIO(e.to_xlsx([('both.pdf', two), O])))['Transactions']
    ok('file and account columns', [c.value for c in ws[1]][:3] == ['File', 'Account', 'Date'] and ws['B2'].value == 'Account 1 (ending 5678)')
    less = ('less.pdf', {'transactions': J[1]['transactions'][1:], 'summary': {**J[1]['summary'], 'transactions': len(J[1]['transactions'])}})
    ws = openpyxl.load_workbook(io.BytesIO(e.to_xlsx([less])))['Summary']
    ok('a row left out as a copy: both counts are shown', ws.cell(1, ws.max_column).value == 'rowsSavedHere' and ws.cell(2, ws.max_column).value == len(less[1]['transactions']), [c.value for c in ws[2]])
# found by the second model's check of 23 December 2026: statements that add up as one account but aren't
yj = 'Statement Period: 01/01/2026 to 01/31/2026'
HD = [(40, 'Date'), (110, 'Description'), (-380, 'Amount'), (-540, 'Balance')]
def row(d, t, a, n=None, right=380): return [(40, d), (110, t), (-right, a)] + ([(-540, n)] if n else [])
def out(name, rows, fmt='ofx'):
    r = parse(rows); return r, e.import_files([(name + '.pdf', r)], fmt)
def pair(o2, d2='01/09', open_=True):
    n = f'{o2 + 2:,.2f}'
    return [yj, 'Checking Account Number 11111111', 'Currency: USD'] + ['Opening Balance 100.00'] * open_ + [HD, row('01/05', 'CAFE', '-10.00', '90.00'), 'Closing Balance 90.00',
            'Savings Account Number 22222222', 'Currency: GBP'] + [f'Opening Balance {o2:,.2f}'] * open_ + [HD, row(d2, 'INTEREST', '2.00', n), 'Closing Balance ' + n]
for name, rows in (('accounts active on different days', pair(200, '01/31')), ('the second opens where the first closes', pair(90)), ('no opening balances', pair(200, open_=False))):
    r, x = out('t', rows)
    ok('two accounts: ' + name, [(tag('CURDEF', t), tag('ACCTID', t), tag('BALAMT', t)[0][:2]) for _, t in x] == [(['USD'], ['1111'], '90'), (['GBP'], ['2222'], '92' if '90' in name or 'closes' in name else '20')], [(tag('CURDEF', t), tag('ACCTID', t), tag('BALAMT', t)) for _, t in x])
r, x = out('t', [yj, 'Account Number 11111111', 'Opening Balance 100.00', HD, row('01/02', 'TRANSFER TO', '-10.00', '90.00'), [(110, 'Savings Account Number 22222222')], HD, row('01/05', 'CAFE', '-5.00', '85.00'), 'Closing Balance 85.00'])
ok("a payee's account number doesn't split the statement", len(x) == 1, [n for n, _ in x])
h1 = parse(['Account Number 12345678', 'Statement Period: 01/01/2026 to 01/15/2026', HD[:3], row('01/03', 'CAFE', '-5.00'), row('01/15', 'PHONE BILL', '-20.00')])
h2 = parse(['Account Number 12345678', 'Statement Period: 01/15/2026 to 01/31/2026', HD[:3], row('01/15', 'PHONE BILL', '-20.00'), row('01/20', 'SHOP', '-7.00')])
hs = [('h1.pdf', h1), ('h2.pdf', h2)]
ok('overlapping statements stay apart', len(e.import_files(hs, 'xero')) == 2, '')      # the page asks about the shared row: bench/twice.py
ok('nothing to say about three plain statements', e.notes([J, F, O], 'xlsx') == [], e.notes([J, F, O], 'xlsx'))
r, x = out('t', [yj, 'Opening Balance 100.00', HD[:3], row('01/03', 'CAFE', '-5.00', right=410), row('01/04', 'HOTEL EUR 100.00 @ 1.1000', '-110.00', right=410), row('01/06', 'REFUND HOTEL EUR 100.00 @ 1.1000', '110.00', right=410), 'Closing Balance 95.00'])
ok('a purchase with its rate and amount on one line', [t['amount'] for t in r['transactions']] == [-5, -110, 110], r['transactions'])
r, x = out('t', [yj, 'Opening Balance £100.00', HD, row('01/03', 'CAFE', '-£5.00', '£95.00'), row('01/04', 'HOTEL', '-£10.00', '£85.00'), [(110, 'Original currency: USD')], row('01/06', 'SHOP', '-£15.00', '£70.00'), [(110, 'Original currency: USD')], 'Closing Balance £70.00'])
ok('the currency of a purchase is not the account currency', tag('CURDEF', x[0][1]) == ['GBP'], tag('CURDEF', x[0][1]))
r, x = out('t', ['CREDIT CARD STATEMENT', yj, 'Previous Balance -100.00', HD, row('01/03', 'SHOP', '-20.00', '-120.00'), row('01/06', 'PAYMENT THANK YOU', '20.00', '-100.00'), 'New Balance -100.00'])
ok('a debt printed as negative stays negative', tag('BALAMT', x[0][1]) == ['-100.00'] and b'CREDITCARD' in x[0][1], tag('BALAMT', x[0][1]))
r, x = out('t', ['Checking Account 12345678', yj, 'Opening Balance 500.00', HD[:3], row('01/03', 'VISA CREDIT CARD AUTOPAY THANK YOU', '-100.00'), row('01/06', 'DEPOSIT', '100.00'), 'Closing Balance 500.00'])
ok('paying a card does not make it a card statement', tag('BALAMT', x[0][1]) == ['500.00'] and b'CREDITCARD' not in x[0][1], tag('BALAMT', x[0][1]))
r, x = out('t', ['PREPAID VISA CARD', 'Cardmember since 2020', yj, 'Opening Balance 100.00', HD[:3], row('01/03', 'MERCHANT REFUND', '20.00'), 'Closing Balance 120.00'])
ok('a prepaid card holds own money', tag('BALAMT', x[0][1]) == ['120.00'] and tag('TRNAMT', x[0][1]) == ['20.00'], x)
n1 = parse(['Account Number 77712345', yj, 'Opening Balance 10.00', HD, row('01/03', 'A', '5.00', '15.00'), 'Closing Balance 15.00'])
n2 = parse(['Account Number 88812345', 'Statement Period: 03/01/2026 to 03/31/2026', 'Opening Balance 900.00', HD, row('03/03', 'B', '5.00', '905.00'), 'Closing Balance 905.00'])
ok('same last four digits, two accounts', len(e.import_files([('n1.pdf', n1), ('n2.pdf', n2)], 'ofx')) == 2)
r = parse([yj, 'PENDING TRANSACTIONS', HD[:3], [(40, '01/30'), (110, 'HOTEL HOLD')], [(-380, '-75.00')], 'POSTED', row('01/02', 'PAYROLL', '200.00'), row('01/08', 'GROCERIES', '-40.00')])
ok('pending notes', [bool(t.get('note')) for t in r['transactions']] == [True, False, False], r['transactions'])
r['transactions'][1]['amount'] = None
ok('rows left out of OFX are named', any(n.startswith('1 row without') for n in e.notes([('p.pdf', r)], 'ofx')), e.notes([('p.pdf', r)], 'ofx'))
ok('the file with no currency is named', any('p.ofx' in n and 'uk.ofx' not in n for n in e.notes([('p.pdf', r), G], 'ofx')), e.notes([('p.pdf', r), G], 'ofx'))
r, x = out('t', [yj, 'Opening Balance 500.00', HD, row('01/03', 'CAFE', '-5.00', '495.00'), [(40, '01/04'), (110, 'HOTEL EUR 100.00 @ 1.1000')], [(-380, '-110.00'), (-540, '385.00')], row('01/06', 'SHOP', '-5.00', '380.00'), 'Closing Balance 380.00'])
ok('a rate on the first line, the amount on the next', [(t['date'][-2:], t['amount']) for t in r['transactions']] == [('03', -5), ('04', -110), ('06', -5)], r['transactions'])
r, x = out('t', ['PREPAID VISA CARD', yj, 'Previous Balance 100.00', 'Purchases and other debits', HD[:3], row('01/03', 'MERCHANT REFUND', '20.00'), 'New Balance 80.00'])
ok('a prepaid card stays one when only debt arithmetic fits', b'CREDITCARD' not in x[0][1], x)
def users(h): return ['CREDIT CARD STATEMENT', yj, 'Previous Balance 50.00', 'ALEX ' + h + '1111', HD[:3], row('01/03', 'SHOP', '20.00'), 'SAM ' + h + '2222', HD[:3], row('01/05', 'CAFE', '5.00'), 'New Balance 75.00']
for h in ('Card ending ', 'Account ending in '):
    r, x = out('t', users(h))
    ok('two cardholders, one account: ' + h, len(x) == 1 and tag('BALAMT', x[0][1]) == ['-75.00'] and tag('TRNAMT', x[0][1]) == ['-20.00', '-5.00'], [(tag('BALAMT', t), tag('TRNAMT', t)) for _, t in x])
def visa(per, op, rows, cl): return ['VISA CREDIT CARD STATEMENT', 'Account Number 4444333322221111', 'Statement Period: ' + per, f'Previous Balance {op}', HD[:3]] + rows + [f'New Balance {cl}']
mar = parse(visa('03/01/2026 to 03/31/2026', '100.00', [row('03/05', 'SHOP', '10.00')], '110.00'))
apr = parse(visa('04/01/2026 to 04/30/2026', '110.00', [row('04/05', 'PHONE SHOP', '15.00'), [(110, 'VERIZON PREPAID')], row('04/09', 'PAYMENT THANK YOU', '-60.00')], '65.00'))
x = e.import_files([('march.pdf', mar), ('april.pdf', apr)], 'ofx')
ok("a shop's 'prepaid' doesn't change the statement", len(x) == 1 and tag('TRNAMT', x[0][1]) == ['-10.00', '-15.00', '60.00'], [(n, tag('TRNAMT', t)) for n, t in x])
r, x = out('t', [yj, 'Opening Balance 500.00', HD[:3], row('01/01', 'CAFE', '-5.00'), [(40, '01/02'), (110, 'HOTEL PARIS EXCHANGE RATE 1.1000')], [(110, 'PARIS FRANCE'), (-380, '-110.00')], 'Closing Balance 385.00'])
ok('a rate on the first line, the amount after more text', [(t['date'][-2:], t['amount']) for t in r['transactions']] == [('01', -5), ('02', -110)], r['transactions'])
r, x = out('t', ['PREPAID VISA CARD', yj, 'Opening Balance 100.00', 'Purchases and Refunds', HD[:3], row('01/03', 'MERCHANT REFUND', '20.00'), 'Closing Balance 120.00'])
ok('a refund under Purchases and Refunds', tag('TRNAMT', x[0][1]) == ['20.00'], r['transactions'])
r, x = out('t', ['Business Checking', 'Account Number 000000567890', yj, 'Beginning Balance 500.00', 'ATM & DEBIT CARD WITHDRAWALS', HD[:3], row('01/03', 'CARD PURCHASE', '100.00'), 'ATM & DEBIT CARD SUMMARY', 'ALEX DOE Card 5678', 'ELECTRONIC WITHDRAWALS', HD[:3], row('01/05', 'POWER CO', '15.00'), 'Ending Balance 385.00'])
ok('a debit card summary does not split the account', len(x) == 1 and tag('BALAMT', x[0][1]) == ['385.00'] and tag('TRNAMT', x[0][1]) == ['-100.00', '-15.00'], [(n, tag('TRNAMT', t)) for n, t in x])
r, x = out('t', [yj, 'Opening Balance £100.00', HD, row('01/03', 'CAFE', '-5.00', '95.00'), [(110, 'Merchant currency: EUR')], row('01/06', 'SHOP', '-15.00', '80.00'), 'Closing Balance £80.00'])
ok("a merchant's currency is not the account's", tag('CURDEF', x[0][1]) == ['GBP'], tag('CURDEF', x[0][1]))
r, x = out('t', [yj, 'Opening Balance USD 100.00', HD, row('01/03', 'CAFE £3.50', '-5.00', '95.00'), row('01/04', 'BOOK £4.50', '-6.00', '89.00'), row('01/06', 'SHOP £9.00', '-12.00', '77.00'), 'Closing Balance USD 77.00'])
ok('prices in descriptions are not the account currency', tag('CURDEF', x[0][1]) == ['USD'] and r['summary'].get('currency') == 'USD', r['summary'].get('currency'))
r, x = out('t', [yj, 'Opening Balance 100.00', HD[:2] + [(-360, 'Amount')], row('01/03', 'PAYROLL', '500.00', right=410), [(110, 'INTEREST CREDIT @ 4.2500%'), (-410, '3.95')], 'Closing Balance 603.95'])
ok('an interest rate is not an exchange rate', [t['amount'] for t in r['transactions']] == [500, 3.95], r['transactions'])
r = parse([yj, 'Opening Balance 300.00', HD, row('01/03', 'CAFE', '-25.00', '275.00'), 'Daily Balance: 275.00', row('01/05', 'CAFE', '-5.00', '270.00'), 'Daily Balance: 270.00', 'Closing Balance 270.00'])
ok('daily balance lines are not rows', [t['amount'] for t in r['transactions']] == [-25, -5] and r['summary']['reconciled'], r['transactions'])
r, x = out('t', visa('03/01/2026 to 03/31/2026', '100.00', [[(40, '03/05'), (110, 'CORNER STORE')], [(110, 'PREPAID CARD RELOAD'), (-380, '15.00')], row('03/09', 'PAYMENT THANK YOU', '-60.00')], '55.00'))
ok('a purchase that wraps onto PREPAID CARD', tag('TRNAMT', x[0][1]) == ['-15.00', '60.00'] and b'CREDITCARD' in x[0][1], tag('TRNAMT', x[0][1]))
r, x = out('t', [yj, 'Opening Balance 500.00', HD[:3], row('01/03', 'WITHDRAWAL', '-100.00'), [(110, 'Credit Card Payment')], row('01/06', 'DEPOSIT', '100.00'), 'Closing Balance 500.00'])
ok('Credit Card Payment under a row', tag('BALAMT', x[0][1]) == ['500.00'] and b'CREDITCARD' not in x[0][1], tag('BALAMT', x[0][1]))
def zero(per, m, name='Everyday Checking'): return parse([name, 'Account Number 000000567890', 'Statement Period: ' + per, 'Beginning Balance 0.00', HD, row(m + '/03', 'DEPOSIT', '50.00', '50.00'), row(m + '/09', 'RENT', '-50.00', '0.00'), 'Ending Balance 0.00'])
zs = [('mar.pdf', zero('03/01/2026 to 03/31/2026', '03')), ('apr.pdf', zero('04/01/2026 to 04/30/2026', '04'))]
ok('months that close and open at zero', len(e.import_files(zs, 'ofx')) == 1, [n for n, _ in e.import_files(zs, 'ofx')])
zs = [('mar.pdf', zero('03/01/2026 to 03/31/2026', '03')), ('apr.pdf', zero('04/01/2026 to 04/30/2026', '04', 'Reserve Savings'))]
ok('one member number, two accounts at zero', len(e.import_files(zs, 'ofx')) == 2, [n for n, _ in e.import_files(zs, 'ofx')])
r, x = out('t', [yj, 'Opening Balance £100.00', HD, row('01/03', 'PARIS CAFE', '-5.00', '95.00'), [(110, 'Currency: EUR')], row('01/06', 'SHOP', '-15.00', '80.00'), 'Closing Balance £80.00'])
r2, x2 = out('t', ['Account Currency: GBP', yj, 'Opening Balance 100.00', HD, row('01/03', 'PARIS CAFE', '-5.00', '95.00'), [(110, 'Currency: EUR')], row('01/06', 'SHOP', '-15.00', '80.00'), 'Closing Balance 80.00'])
ok('Currency: EUR under a purchase', tag('CURDEF', x[0][1]) == tag('CURDEF', x2[0][1]) == ['GBP'], (tag('CURDEF', x[0][1]), tag('CURDEF', x2[0][1])))
for shop in ('H&M', 'BP'):
    r, x = out('t', [yj, 'Opening Balance 500.00', HD[:3], row('01/01', 'CAFE', '-5.00'), [(40, '01/02'), (110, shop + ' EUR 100.00 @ 1.1000')], [(-380, '-110.00')], 'Closing Balance 385.00'])
    ok('a short shop name with a rate: ' + shop, [(t['date'][-2:], t['amount']) for t in r['transactions']] == [('01', -5), ('02', -110)], r['transactions'])
# which way round is money? A card statement can print no due date, minimum payment or limit
def way(title, rows, op='100.00', cl='187.46', words=('Previous Balance', 'New Balance'), cols=HD[:3]):
    r = parse([title, yj, f'{words[0]} {op}', f'{words[1]} {cl}', cols] + rows)
    return r['summary']['statementType'], r['summary']['reconciled'], [t['amount'] for t in r['transactions']]
buys = [row('03/13', 'CAFE TORONTO', '29.20'), row('03/20', 'RYOKAN KYOTO', '134.26'), row('04/01', 'SHOE STORE', '24.00')]
paid = [row('03/06', 'PAYMENT THANK YOU', '-100.00')] + buys
card = ('credit card', True, [100, -29.2, -134.26, -24])
for t in ('EXAMPLE BANK VISA', 'EXAMPLE MASTERCARD', 'EXAMPLE AMERICAN EXPRESS', 'EXAMPLE CARD', 'EXAMPLE BANK'):
    x = way(t, paid); ok('card without a due date: ' + t, x == card, x)
x = way('EXAMPLE BANK VISA', paid, words=('Opening Balance', 'Closing Balance')); ok('card with opening and closing balance', x == card, x)
x = way('EXAMPLE BANK VISA', [row('03/06', 'PAYMENT RECEIVED', '100.00 CR')] + buys); ok('card payment marked CR', x == card, x)
x = way('EXAMPLE BANK VISA', buys, '0.00'); ok('card without a payment', x[1] is None, x)
x = way('EXAMPLE BANK', buys, '0.00'); ok('nothing says whether it is a card: no claim', x[1] is None, x)
b1 = [row('03/06', 'RENT', '-100.00')] + [row('03/13', 'PAYROLL ACME', '187.46')]
for t in ('EXAMPLE BANK', 'EXAMPLE CHECKING', 'EXAMPLE BANK VISA DEBIT CARD ACCOUNT'):
    x = way(t, b1); ok('bank account with a new balance: ' + t, x == ('bank', True, [-100, 187.46]), x)
x = way('EXAMPLE BANK', [row('03/06', 'CREDIT CARD PAYMENT THANK YOU', '-100.00'), row('03/13', 'PAYROLL ACME', '187.46')], words=('Opening Balance', 'Closing Balance'))
ok('bank account that pays a card', x[0] == 'bank' and x[2] == [-100, 187.46], x)
x = way('EXAMPLE BANK', [row('03/06', 'PAYMENT RECEIVED FROM J DOE', '187.46'), row('03/13', 'RENT', '-100.00')]); ok('payment received by a business', x == ('bank', True, [187.46, -100]), x)
x = way('ACME CARDS LTD', [row('03/06', 'RENT', '-100.00'), row('03/13', 'CUSTOMER PAYMENT', '187.46')]); ok('a customer called Cards', x == ('bank', True, [-100, 187.46]), x)
x = way('VISA DEBIT CARD Card Number: 1234', [row('03/06', 'CAFE', '-20.00'), row('03/13', 'TRANSFER', '100.00')], cl='180.00'); ok('a debit card', x == ('bank', True, [-20, 100]), x)
x = way('Everyday Checking', ['Card Purchases', row('03/06', 'CAFE', '-5.00'), row('03/13', 'VISA PAYMENT THANK YOU', '-15.00')], cl='80.00'); ok('checking that pays a card', x == ('bank', True, [-5, -15]), x)
x = way('PLATINUM VISA', ['Cash Withdrawals 0.00', row('03/06', 'CAFE', '30.00'), row('03/13', 'SHOP', '50.00')], cl='180.00'); ok('a card with a line for cash withdrawals', x[1:] == (None, [-30, -50]), x)
x = way('EXAMPLE VISA', [row('03/06', 'CREDIT CARD PAYMENT THANK YOU', '-100.00')] + buys); ok('credit card payment on the card itself', x == card, x)
r = parse(['Checking', yj, 'Opening Balance 100.00', HD[:3], 'Pending transactions', 'No pending transactions', 'Posted transactions (2)', row('03/01', 'CAFE', '-5.00'), row('03/09', 'PAYROLL', '200.00'), 'Closing Balance 295.00'])
ok('no pending transactions: every row goes in', b'CAFE' in e.import_files([('p.pdf', r)], 'ofx')[0][1] and not any(t.get('note') for t in r['transactions']), r['transactions'])
r = parse(['EXAMPLE VISA', yj, 'Previous Balance 500.00', 'New Balance 600.00', HD[:3], 'Posted transactions', row('03/01', 'PAYMENT THANK YOU', '-100.00'), 'Pending transactions', row('03/09', 'HOTEL', '200.00')])
x = e.import_files([('p.pdf', r)], 'ofx'); ok('a pending charge the new balance counts', tag('BALAMT', x[0][1]) == ['-600.00'] and tag('TRNAMT', x[0][1]) == ['100.00', '-200.00'], (tag('BALAMT', x[0][1]), r['transactions']))
x = way('Your Checking Account', ['Purchases 0.00', row('03/06', 'CREDIT CARD PAYMENT THANK YOU', '-60.00')], cl='40.00'); ok('your checking account pays a card', x == ('bank', True, [-60]), x)
x = way('VISA CHECK CARD STATEMENT', [row('03/06', 'MERCHANT REFUND', '60.00')], cl='160.00'); ok('a check card is a debit card', x == ('bank', True, [60]), x)
x = way('Visa Platinum', [row('03/06', 'PAYMENT', '-50.00'), row('03/13', 'HOTEL DEPOSIT', '25.00')], cl='75.00'); ok('a hotel deposit on a card', x[1:] == (None, [50, -25]), x)
r = parse(['Visa Platinum', yj, 'Previous Balance 100.00', HD, row('03/06', 'PAYMENT', '-50.00', '50.00'), row('03/13', 'CAFE', '25.00', '75.00')])
ok('a card with a running balance and no closing line', r['summary']['reconciled'] is None, r)
r = parse(['Checking', yj, 'Opening Balance 500.00', HD[:3], 'Pending transactions', row('03/08', 'HOLD', '-75.00'), 'Processed Transactions', row('03/09', 'DEPOSIT', '100.00'), row('03/10', 'ATM WITHDRAWAL', '-100.00'), 'Closing Balance 500.00'])
ok('posted rows that cancel out', [bool(t.get('pending')) for t in r['transactions']] == [True, False, False] and r['summary']['reconciled'], r)
x = way('Chequing Account', [row('03/06', 'VISA PAYMENT THANK YOU', '-60.00')], cl='40.00'); ok('a chequing account pays a card', x == ('bank', True, [-60]), x)
x = way('Everyday Account', [row('03/06', 'VISA PAYMENT THANK YOU', '-60.00'), row('03/07', 'TRANSFER', '20.00')], cl='60.00'); ok('an account without a title pays a card', x[2] == [-60, 20], x)
x = way('VISA CHECKCARD STATEMENT', [row('03/06', 'MERCHANT REFUND', '60.00')], cl='160.00'); ok('a checkcard is a debit card', x == ('bank', True, [60]), x)
d1 = [row('03/06', 'DEBIT CARD PURCHASE CAFE', '-20.00'), row('03/07', 'TRANSFER FROM J DOE', '100.00'), row('03/08', 'TRANSFER FROM B DOE', '40.00')]
for h in ('Purchases 20.00', 'VISA Card ending 1234'):
    x = way('Everyday Account ' + yj, [h] + d1, cl='220.00'); ok('a debit account that names purchases or a card: ' + h, x == ('bank', True, [-20, 100, 40]), x)
    n, d2 = 100, []
    for q in d1: n += float(q[2][1]); d2.append(q + [(-540, f'{n:.2f}')])
    r = parse(['Everyday Account', h, yj, 'Previous Balance 100.00', 'New Balance 220.00', HD] + d2); ok('the same, above the rows, with a balance column: ' + h, [t['amount'] for t in r['transactions']] == [-20, 100, 40] and r['summary']['reconciled'], r)
r = parse(['Checking', yj, 'Opening Balance 500.00', HD[:3], 'Pending transactions', row('03/08', 'HOTEL HOLD', '-75.00'), 'DEPOSITS AND ADDITIONS', row('03/09', 'PAYROLL', '300.00'), 'ATM & DEBIT CARD WITHDRAWALS', row('03/10', 'SHOP', '19.99'), 'Closing Balance 780.01'])
ok('sections after a pending list keep their direction', [(t['amount'], bool(t.get('pending'))) for t in r['transactions']] == [(-75, True), (300, False), (-19.99, False)] and r['summary']['reconciled'], r)
d1 = [row('03/06', 'ONLINE PAYMENT', '-20.00'), row('03/07', 'TRANSFER FROM J DOE', '100.00')]
d3 = [row('03/06', 'ZELLE PAYMENT TO J DOE', '-20.00'), row('03/07', 'ZELLE PAYMENT FROM B DOE', '60.00'), row('03/07', 'ZELLE PAYMENT FROM A DOE', '40.00')]
d4 = [row('03/06', 'ZELLE PAYMENT TO A SMITH THANK YOU', '-20.00'), row('03/07', 'TRANSFER FROM J DOE', '100.00')]
x = way('Visa Platinum', [row('03/06', 'ACH PAYMENT', '-50.00'), row('03/07', 'CAFE', '25.00')], cl='75.00'); ok('an ACH payment on a card', x[1:] == (None, [50, -25]), x)
for d in (d1, d3, d4):
    r = parse(['Everyday Account', 'VISA Card ending 1234', yj, 'Previous Balance 100.00', 'New Balance 180.00', HD[:3]] + d); ok('payments and transfers on an account with a card', [t['amount'] for t in r['transactions']][:2] == [-20, float(d[1][2][1])] and r['summary']['reconciled'], r)
hist = [HD[:3], row('03/01', 'CAFE', '-5.00'), row('03/02', 'PAYROLL', '60.00')]
for lines in (['Pending transactions (0)', 'History'] + hist, ['Pending transactions', 'History'] + hist, [HD[:3], 'Pending transactions', row('03/08', 'HOLD', '-75.00'), 'History'] + hist[1:]):
    r = parse(['Checking', yj] + lines); ok('without balances and an end to the list, no row is lost', not any(t.get('pending') for t in r['transactions']) and r['summary']['totalCredits'] == 60, r)
r = b.parse_pages([page(['Checking', yj, 'Pending transactions', HD[:3], row('03/08', 'HOLD', '-75.00')]), page(['History'] + hist)]); ok('the same over two pages', not any(t.get('pending') for t in r['transactions']), r)
for foot in ('Total transactions: 2', 'Total credits $300.00', 'Credits $300.00', 'Fees'):
    r = parse(['Checking', yj, HD[:3], 'Pending transactions', row('03/08', 'HOTEL HOLD', '-75.00'), row('03/09', 'PAYROLL', '300.00'), row('03/10', 'SHOP', '-19.99'), foot]); ok('a line under the last row does not turn posted rows into pending ones: ' + foot, not any(t.get('pending') for t in r['transactions']) and len(r['transactions']) >= 3, r)
for name in ('Everyday Account ending 5678', 'Everyday Account number: 12-3456 5678', 'Everyday Account xxxx5678', 'Everyday 5678', 'Your Everyday Account ending 5678', 'Everyday Account Statement', 'Statement for Everyday Account', 'JOINT ACCOUNT 1234'):
  for paid in ('INTEREST EARNED', 'INTEREST CREDIT', 'CREDIT INTEREST', 'INTEREST'):
    r = parse([name, 'VISA Card ending 1234', yj, 'Previous Balance 100.00', 'New Balance 80.00', HD[:3], row('03/06', 'ACH PAYMENT', '-20.50'), row('03/07', paid, '0.50')]); ok('an account with a card and interest: ' + name, name == 'Everyday 5678' and r['summary'].get('cardOrBank') == 'ask' or [t['amount'] for t in r['transactions']] == [-20.5, .5], r)
x = way('Visa Platinum', [row('03/06', 'ACH PAYMENT THANK YOU', '-50.00'), row('03/07', 'CAFE', '25.00')], cl='75.00'); ok('an ACH payment with thank you on a card', x == ('credit card', True, [50, -25]), x)
x = way('Visa Platinum', [row('03/06', 'ACH PMT', '-50.00'), row('03/07', 'CAFE', '25.00')], cl='75.00'); ok('ACH PMT on a card', x[1:] == (None, [50, -25]), x)
x = way('Your Visa account ending 1234', [row('03/06', 'PAYMENT THANK YOU', '-50.00'), row('03/07', 'CAFE', '25.00')], cl='75.00'); ok('a card called an account', x == ('credit card', True, [50, -25]), x)
for first in ('Premier Plus', 'My Account', 'Account ending 5678'):
    for card in ('VISA Card ending 1234', 'Card: VISA 1234'):
        for lines in ([first, card], [card, first]):
            r = parse(lines + [yj, 'Previous Balance 100.00', 'New Balance 90.00', HD[:3], row('03/06', 'ONLINE PAYMENT', '-20.50'), row('03/07', 'PAYPAL', '10.50')]); ok('it may be a card or an account with a card: ask, no claim', [t['amount'] for t in r['transactions']] == [20.5, -10.5] and r['summary']['reconciled'] is None and r['summary']['cardOrBank'] == 'ask', r)
for first in ('Statement of Account', 'Business Select'):
    for card in ('VISA Card ending 1234', 'Purchases $0.00'):
        for bal in (0, 1):
            r = parse([first, 'Account Number 5678', card, yj, 'Previous Balance 100.00', 'New Balance 160.00', HD if bal else HD[:3], row('03/06', 'INCOMING WIRE', '20.00', '120.00' if bal else None), row('03/07', 'INCOMING WIRE', '40.00', '160.00' if bal else None)]); ok('only money in, on an account with a card', card[0] == 'P' and not bal or [t['amount'] for t in r['transactions']] == [20, 40], r)
x = way('Visa Platinum', [row('03/06', 'ACH PMT', '-50.00'), row('03/07', 'PURCHASE INTEREST', '25.00')], cl='75.00'); ok('interest on purchases', x[1:] == (None, [50, -25]), x)
for h in ('New charges', 'Recent', 'Earlier this month', 'Last 30 days', 'March 2026', 'Statement period'):
    r = parse(['Card activity', yj, HD[:3], 'Pending transactions', row('03/08', 'HOTEL HOLD', '-75.00'), h, row('03/10', 'SHOP', '-19.99'), 'Posted payments', row('03/09', 'PAYMENT', '300.00')])
    ok('rows under a line of their own are not left out: ' + h, not [t for t in r['transactions'] if t['description'] == 'SHOP' and t.get('pending')], r)
for name in ('Visa Prepaid', 'Your Visa Prepaid Card', 'Visa Reloadable', 'Visa Gift Card', 'Mastercard Travel Money'):
    r = parse([name, yj, 'Previous Balance 0.00', 'New Balance 100.00', HD[:3], row('03/06', 'RELOAD', '100.00')]); ok('a prepaid card is one\'s own money: ' + name, [t['amount'] for t in r['transactions']] == [100], r)
r = parse(['Everyday Account ending 5678', 'Visa ending 1234', yj, 'Opening Balance 100.00', 'Closing Balance 75.00', HD[:3], row('03/06', 'VISA PAYMENT THANK YOU', '-20.00'), row('03/07', 'POS DEBIT CAFE', '-5.00')]); ok('POS debits are a bank account\'s', [t['amount'] for t in r['transactions']] == [-20, -5], r)
for h in ('03/09/2026 - 03/31/2026', 'March 9 - March 31', [(110, 'New charges')], '03/09 New charges'):
    r = parse(['Card activity', yj, HD[:3], 'Pending transactions', row('03/08', 'HOTEL HOLD', '-75.00'), h, row('03/10', 'SHOP', '-19.99'), 'Posted payments', row('03/09', 'PAYMENT', '300.00')])
    ok('a date range or a heading further right: ' + str(h), [t for t in r['transactions'] if 'SHOP' in t['description'] and not t.get('pending')], r)
for two, t in (('Travel Money Card', 'MONEY ADDED'), ('Travel Card', 'CARD LOAD'), ('Currency Card', 'FUNDS ADDED'), ('Spending Card', 'SAVINGS JAR')):
    r = parse(['Visa', two, yj, 'Previous Balance 0.00', 'New Balance 100.00', HD[:3], row('03/06', t, '100.00')]); ok('a travel card named over two lines: ' + two, [t['amount'] for t in r['transactions']] == [100], r)
pd = [(40, 'Date'), (110, 'Description'), (240, 'Posted Date'), (-380, 'Amount')]
hold = ['Card activity', yj, 'Pending transactions', HD[:3], row('03/08', 'HOTEL HOLD', '-75.00')]
rest = [row('03/10', 'SHOP', '-19.99'), 'Posted payments', row('03/09', 'PAYMENT', '300.00')]
for pages in ([hold + [pd] + rest], [hold, [pd] + rest], [hold, [HD[:3]] + rest], [hold, rest]):
    r = b.parse_pages([page(x) for x in pages]); ok('a table on the same or the next page: no posted row is lost', [t for t in r['transactions'] if 'SHOP' in t['description'] and not t.get('pending')], r)
r = parse(['Card activity', yj, 'Posted transactions', HD[:3], row('03/08', 'PENDING AUTHORIZATION REVERSAL', '200.00'), row('03/09', 'GROCERY', '-20.00')]); ok('a posted row whose text starts with pending', not any(t.get('pending') for t in r['transactions']), r)
r = parse(['Visa', 'Cash Card', yj, 'Previous Balance 0.00', 'New Balance 100.00', HD[:3], row('03/06', 'INITIAL LOAD', '100.00')]); ok('a cash card', [t['amount'] for t in r['transactions']] == [100], r)
for hd in ([(40, 'Date Posted'), (150, 'Description'), (-380, 'Amount')], HD[:3]):
    for z in ('0', '$0.00', 'None', 'No items'):
        for pages in ([['Card activity', yj, 'Pending transactions', z, hd] + rest], [['Card activity', yj, 'Pending transactions', z], [hd] + rest]):
            r = b.parse_pages([page(x) for x in pages]); ok('an empty pending section: ' + z, [t for t in r['transactions'] if 'SHOP' in t['description'] and not t.get('pending')], r)
r = parse(hold + ['Posted transactions', row('03/09', 'PAYMENT', '300.00')]); ok('a plain pending list is left out', [bool(t.get('pending')) for t in r['transactions']] == [True, False], r)
for line in ('Neue Umsätze', '01.03.26 - 31.03.26', 'New charges 09.03.26', '09.03.26 New charges'):
    r = parse(['Card activity', yj, HD[:3], 'Pending transactions', row('08.03.26', 'HOTEL HOLD', '-75,00'), line, row('10.03.26', 'SHOP', '-19,99'), 'Posted payments', row('09.03.26', 'PAYMENT', '300,00')])
    ok('dates with dots: ' + line, [t for t in r['transactions'] if 'SHOP' in t['description'] and not t.get('pending')], r)
for name, pay in (('Everyday Account ending 5678', 'VISA PAYMENT THANK YOU'), ('Statement of Account', 'PAYMENT RECEIVED REVERSAL')):
    for buy in ('DEBIT CARD PURCHASE CAFE', 'CAFE'):
        r = parse([name, yj, 'Previous Balance 100.00', 'New Balance 75.00', HD[:3], row('03/06', pay, '-20.00'), row('03/07', buy, '-5.00')]); ok('a payment out of an account: ' + pay + buy, [t['amount'] for t in r['transactions']] == [-20, -5], r)
for line in (row('03/09', 'OPENING BALANCE', '500.00'), row('03/09', 'Balance brought forward', '500.00'), row('03/09', 'Previous balance', '500.00'), row('03/09', 'Total', '75.00'), row('03/09', 'Closing balance', '500.00')):
    r = parse(['Card activity', yj, HD[:3], 'Pending transactions', row('03/08', 'HOTEL HOLD', '-75.00'), line, row('03/10', 'SHOP', '-19.99'), 'Posted payments', row('03/09', 'PAYMENT', '300.00')])
    ok('a dated balance line in the list: ' + line[1][1], [t for t in r['transactions'] if 'SHOP' in t['description'] and not t.get('pending')], r)
r = parse(['Statement of Account', yj, 'Previous Balance 100.00', 'New Balance 75.00', HD[:3], row('03/06', 'RETURN OF PAYMENT RECEIVED', '-20.00'), row('03/07', 'CAFE', '-5.00')]); ok('a payment sent back', [t['amount'] for t in r['transactions']] == [-20, -5], r)
auto = [row('03/04', 'AUTOPAY PAYMENT', '-80.00'), row('03/09', 'BOOK SHOP', '60.00'), row('03/31', 'LATE FEE', '29.00')]
def total(name, words, rows, op, cl): return parse([name, yj, 'Account ending 2222', 'Previous Balance ' + op] + words + ['New Balance ' + cl, HD[:3]] + rows)
for name in ('EXAMPLE REWARDS CARD', 'EXAMPLE', 'EXAMPLE VISA CARD'):
    r = total(name, ['Purchases +$60.00'], auto, '80.00', '89.00'); ok('only the purchases total: no claim', not r['summary']['reconciled'], r)
    for words in (['Payments and Credits -$80.00', 'Purchases $60.00', 'Fees $29.00'], ['Payments -$80.00', 'Purchases 60.00', 'Fees 29.00', 'Interest 0.00']):
        r = total(name, words, auto, '80.00', '89.00'); ok('a printed total for purchases proves a card: ' + name, [t['amount'] for t in r['transactions']] == [80, -60, -29] and r['summary']['reconciled'], r)
for words, rows, cl in ((['Purchases $60.00'], [row('03/04', 'CAFE', '-60.00'), row('03/09', 'J DOE', '40.00')], '80.00'), (['Purchases $60.00'], [row('03/04', 'CAFE', '-60.00'), row('03/09', 'J DOE', '60.00'), row('03/10', 'BILL', '-5.00')], '95.00'),
                        (['Purchases $60.00'], [row('03/04', 'CAFE', '-25.00'), row('03/05', 'SHOP', '-35.00'), row('03/06', 'RENT', '-10.00'), row('03/09', 'J DOE', '60.00')], '90.00')):
    r = total('EXAMPLE BUSINESS', words, rows, '100.00', cl); ok('purchases that lower the balance are not a card\'s', r['summary']['reconciled'] is not True or [t['amount'] < 0 for t in r['transactions']] == [x[2][1][0] == '-' for x in rows], r)
r = parse(['EXAMPLE VISA CARD', yj, HD[:3], row('03/04', 'PAYMENT RECEIVED THANK YOU', '-300.00'), row('03/09', 'BOOK SHOP', '45.10')]); ok('a card without balances asks for a look', 'purchases' in (r['summary'].get('reconcileNote') or '') and r['summary']['reconciled'] is None, r)
for words, rows, cl in ((['Purchases +24.99'], [row('03/04', 'REFUND SHOP', '24.99'), row('03/09', 'CAFE', '-5.00')], '119.99'), (['Payments -5.00', 'Purchases +24.99'], [row('03/04', 'REFUND SHOP', '24.99'), row('03/09', 'CAFE', '-5.00')], '119.99'),
                        (['Purchases 100.00'], [row('03/04', 'J DOE', '100.00 CR'), row('03/09', 'CAFE', '2.00 DR'), row('03/10', 'SHOP', '98.00 DR')], '100.00')):
    r = total('EXAMPLE BUSINESS', words, rows, '100.00', cl); ok('a refund, and marked amounts, are not turned', r['summary']['reconciled'] is not True or [t['amount'] > 0 for t in r['transactions']] == [True] + [False] * (len(rows) - 1), r)
r = total('EXAMPLE REWARDS CARD', ['Purchases 60.00', 'Fees 29.00'], [row('03/04', 'AUTOPAY', '-60.00')] + auto[1:], '80.00', '109.00'); ok('AUTOPAY, and a payment as large as the purchases', not (r['summary']['reconciled'] and r['transactions'][0]['amount'] < 0), r)
for name, words, rows, cl, want in (('EXAMPLE BUSINESS', [(40, 'Purchases'), (-300, '+24.99')], [row('03/04', 'REFUND SHOP', '24.99'), row('03/09', 'CAFE', '-5.00')], '119.99', [24.99, -5]),
                                    ('Travel Money Card', [(40, 'Purchases'), (-300, '+24.99')], [row('03/04', 'J DOE', '24.99'), row('03/09', 'CAFE', '-5.00')], '119.99', [24.99, -5]),
                                    ('EXAMPLE BUSINESS', [(40, 'Purchases'), (-300, '100.00')], [row('03/04', 'J DOE', '100.00 CR'), row('03/09', 'CAFE', '2.00 DR'), row('03/10', 'SHOP', '98.00 DR')], '100.00', [100, -2, -98])):
    r = parse([name, yj, 'Previous Balance 100.00', 'New Balance ' + cl, HD[:3]] + rows + [words]); ok('the total printed below the rows: ' + name, [t['amount'] for t in r['transactions']][:len(want)] == want, r)
two = [row('03/04', 'PAYMENT THANK YOU', '-80.00'), row('03/09', 'GROCERY STORE', '60.00')]
for name in ('EXAMPLE REWARDS', 'TRAVEL REWARDS VISA', 'Cash Rewards Visa'):
    for extra in ([], ['Cash Advances 0.00'], ['Currency: USD'], ['Fees 0.00', 'Interest 0.00']):
        for rows in (two, [row('03/04', 'AUTOPAY PAYMENT', '-80.00'), two[1]]):
            r = total(name, ['Payments -80.00', 'Purchases 60.00'] + extra, rows, '80.00', '60.00'); ok('card summary: %s %s' % (name, extra), [t['amount'] for t in r['transactions']] == [80, -60], r)
for words in (['Purchases 24.99', 'Payments 80.00'], ['Payments 80.00', 'Purchases 24.99', 'Fees 0.00'], ['Payments 80.00', 'Purchases 24.99', 'Interest 0.00']):
    r = total('EXAMPLE BUSINESS', words, [row('03/04', 'BALANCE ADJUSTMENT', '24.99'), row('03/09', 'DIRECT DEBIT ENERGY', '-80.00')], '100.00', '44.99'); ok('an adjustment and a direct debit stay', not r['summary']['reconciled'] or [t['amount'] for t in r['transactions']] == [24.99, -80], r)
for words in (['Payments -80.00', 'Purchases and Refunds +24.99', 'Fees 0.00'], ['Payments -80.00', 'Purchases 24.99', 'Fees 0.00']):
    for a in ('CARD PURCHASE ADJUSTMENT', 'J DOE'):
        for pay in ('ONLINE PAYMENT', 'AUTOPAY'):
            r = total('EXAMPLE BUSINESS', words, [row('03/04', a, '24.99'), row('03/08', pay, '-34.21'), row('03/09', 'DIRECT DEBIT CITY WATER', '-45.79')], '100.00', '44.99'); ok('bills paid from an account: %s %s' % (words[1], a), not r['summary']['reconciled'] or [t['amount'] > 0 for t in r['transactions']] == [True, False, False], r)
    r = total('EXAMPLE BUSINESS', words, [row('03/04', 'CARD PURCHASE ADJUSTMENT', '24.99'), row('03/08', 'ONLINE PAYMENT', '-80.00')], '100.00', '44.99'); ok('a purchase adjustment and one payment', not r['summary']['reconciled'] or r['transactions'][0]['amount'] > 0, r)
for a in ('POS REV BOOK SHOP', 'BOOK SHOP'):
    for low in ('DIRECT DEBIT CREDIT CARD', 'CREDIT CARD BILL', 'CARD REFUND PAID'):
        r = total('EXAMPLE BUSINESS', ['Payments -80.00', 'Purchases 24.99', 'Fees 0.00'], [row('03/04', a, '24.99'), row('03/08', 'ONLINE PAYMENT', '-34.21'), row('03/09', low, '-45.79')], '100.00', '44.99'); ok('a bill named credit card: %s %s' % (a, low), not r['summary']['reconciled'] or [t['amount'] > 0 for t in r['transactions']] == [True, False, False], r)
def after(h): return parse(['Checking', yj, 'Opening Balance 500.00', HD[:3], 'Pending transactions', row('03/08', 'HOTEL HOLD', '-75.00')] + h + ['Closing Balance 780.01'])
want = [(-75, True), (300, False), (-19.99, False)]
r = after(['DEPOSITS AND ADDITIONS $300.00', row('03/09', 'PAYROLL', '300.00'), 'ATM & DEBIT CARD WITHDRAWALS $19.99', row('03/10', 'SHOP', '19.99')])
ok('a section heading with its total ends the pending list', [(t['amount'], bool(t.get('pending'))) for t in r['transactions']] == want, r)
r = after(['Transactions since last statement', HD[:3], row('03/09', 'PAYROLL', '300.00'), row('03/10', 'SHOP', '-19.99')])
ok('a new table on the same page ends the pending list', [(t['amount'], bool(t.get('pending'))) for t in r['transactions']] == want, r)
r = after(['Since last statement', row('03/09', 'PAYROLL', '300.00'), row('03/10', 'SHOP', '-19.99')])
ok('if it adds up neither way, no row is left out', not any(t.get('pending') for t in r['transactions']) and len(r['transactions']) >= 3, r)
for rows, cl in (([row('03/06', 'ONLINE PAYMENT', '50.00'), row('03/08', 'CAFE', '-40.00'), row('03/13', 'REFUND', '10.00')], '-80.00'), ([row('03/06', 'PAYMENT', '50.00'), row('03/08', 'REFUND', '10.00'), row('03/13', 'CAFE', '-5.00')], '-45.00'), ([row('03/06', 'REFUND', '50.00'), row('03/08', 'REFUND', '10.00'), row('03/13', 'CAFE', '-5.00')], '-45.00')):
    x = way('Visa Platinum', rows, '-100.00', cl); ok('a card that prints its debt as a negative balance', x[1:] == (True, [-abs(a) if t == 'CAFE' else abs(a) for t, a in [(q[1][1], float(q[2][1])) for q in rows]]), x)
r = parse(['Checking', yj, 'Opening Balance 500.00', HD[:3], 'Posted transactions', row('03/01', 'CAFE', '-5.00'), 'Closing Balance 495.00', 'Pending transactions', row('03/09', 'HOTEL HOLD', '-75.00')])
ok('a pending row is read, and the balance adds up without it', [t['amount'] for t in r['transactions']] == [-5, -75] and r['summary']['reconciled'], r)
ok('and the totals leave it out', (r['summary']['totalDebits'], r['summary']['netChange']) == (5, -5), r['summary'])
for h in ('Posted this period', 'Recent card activity', 'Transactions 01', 'Deposits and other credits', 'Settled', 'Processed Transactions', 'Posted Transactions 03/01/2026 - 03/31/2026', 'Posted transactions from March 1 to March 31, 2026', 'Posted transactions as of 03/31/2026', [(40, 'Posted Date'), (110, 'Description'), (-380, 'Amount')]):
    q = parse(['Checking', yj, HD[:3], 'Pending transactions', row('03/09', 'HOTEL HOLD', '-75.00'), h, row('03/01', 'CAFE', '-5.00'), row('03/02', 'BOOKS', '-6.00')])
    ok(f'the pending list ends at: {h}', [bool(t.get('pending')) for t in q['transactions']] == [True, False, False], q['transactions'])
for f in ('quickbooks', 'xero', 'ofx'):
    x = e.import_files([('p.pdf', r)], f); ok('pending rows stay out of ' + f, len(x) == 1 and b'CAFE' in x[0][1] and b'HOTEL' not in x[0][1], x)
    ok('and the page says so: ' + f, any('1 pending row is left out' in n for n in e.notes([('p.pdf', r)], f)), e.notes([('p.pdf', r)], f))
ok('pending rows stay in the CSV, with a note', b'HOTEL' in e.to_csv([('p.pdf', r)]) and not any('pending' in n for n in e.notes([('p.pdf', r)], 'csv')), '')
# the statement doesn't say whether it is a card's or a bank account's: both readings come back, the likelier one first, and nothing is claimed
SB = 'Statement period 03/01/2026 - 03/31/2026 Account ending 2222'
pay, book, fee = row('03/04', 'AUTOPAY PAYMENT', '-80.00'), row('03/09', 'BOOK SHOP', '60.00'), row('03/31', 'LATE FEE', '29.00')
full = [row('03/04', 'PAYMENT RECEIVED THANK YOU', '-300.00'), row('03/09', 'BOOK SHOP', '45.10'), row('03/12', 'REFUND SHOE STORE', '-24.00'), row('03/21', 'AIRLINE TICKET', '412.35')]
CARDS = {
    'no summary': (['EXAMPLE REWARDS CARD', SB, 'Previous Balance $80.00', 'New Balance $89.00', HD[:3]], [pay, book, fee], [80, -60, -29]),
    'no balances': (['EXAMPLE VISA CARD', SB, HD[:3]], full, [300, -45.1, 24, -412.35]),
    'credit balance': (['EXAMPLE MASTERCARD', SB, 'Previous Balance -$50.00', 'New Balance $61.25', HD[:3]], [row('03/05', 'COFFEE BAR', '11.25'), row('03/19', 'HARDWARE STORE', '100.00')], [-11.25, -100]),
    'from zero': (['EXAMPLE CARD', SB, 'Previous Balance $0.00', 'New Balance $75.50', HD[:3]], [row('03/09', 'BOOK SHOP', '45.10'), row('03/21', 'GAS STATION', '30.40')], [-45.1, -30.4]),
    'payments line': (['EXAMPLE CARD', SB, 'Previous Balance $80.00', 'Payments and Credits -$80.00', 'New Balance $89.00', HD[:3]], [pay, book, fee], [80, -60, -29]),
    'purchases line': (['EXAMPLE CARD', SB, 'Previous Balance $80.00', 'Purchases +$60.00', 'New Balance $89.00', HD[:3]], [pay, book, fee], [80, -60, -29]),
    'fees line': (['EXAMPLE CARD', SB, 'Previous Balance $80.00', 'Fees +$29.00', 'New Balance $89.00', HD[:3]], [pay, book, fee], [80, -60, -29]),
}
r = b.parse_pages([page(['EXAMPLE CARD SERVICES', SB, 'Previous Statement Balance $300.00', 'Statement Balance $433.45', HD[:3]] + full)])
ok('a statement balance and a payment received: a card', [t['amount'] for t in r['transactions']] == [300, -45.1, 24, -412.35] and r['summary']['statementType'] == 'credit card' and r['summary']['reconciled'], r)
for name, (top, rows, want) in CARDS.items():
    r = b.with_readings(lambda kinds: b.parse_pages([page(top + rows)], kinds=kinds)); s = r['summary']
    am = lambda q: [t['amount'] for t in q['transactions']]
    ok('asks, and reads it as a card meanwhile: ' + name, s.get('cardOrBank') == 'ask' and s['reconciled'] is None and am(r) == want, r)
    c, k = s.get('readings', {}).get('card'), s.get('readings', {}).get('bank')
    ok('the answer gives each reading, checked and without a note: ' + name, c and k and am(c) == want and am(k) == [-a for a in want] and all(q['summary']['reconciled'] is (None if name == 'no balances' else True)
       and not q['summary'].get('signUnsure') and not any(t.get('note') for t in q['transactions']) for q in (c, k)) and (c['summary']['statementType'], k['summary']['statementType']) == ('credit card', 'bank'), s)
two = [[x.replace('26 - 0', '26 to 0') if isinstance(x, str) else x for x in CARDS['no summary'][0] + CARDS['no summary'][1]]]
two.append([x.replace('2222', '3333') if isinstance(x, str) else x for x in two[0]])
r = b.with_readings(lambda kinds: b.parse_pages([page(x) for x in two], kinds=kinds)); s = r['summary']
ok('two accounts in one file: a question each', [p['accountEnding'] for p in s.get('cardOrBankParts', [])] == ['2222', '3333'] and [t['amount'] for t in s['readings']['card']['transactions'][:3] + s['readings']['bank']['transactions'][3:]] == [80, -60, -29, -80, 60, 29], s)
two[1] = [x.replace('03/01/2026 to 03/31/2026', '04/01/2026 to 04/30/2026').replace('89.00', '98.00').replace('Balance $80.00', 'Balance $89.00') if isinstance(x, str) else [(q, t.replace('03/', '04/').replace('/31', '/30')) for q, t in x] for x in two[0]]
r = b.with_readings(lambda kinds: b.parse_pages([page(x) for x in two], kinds=kinds)); s = r['summary']
ok('two months of one account in one file: one question', len(s.get('cardOrBankParts', [])) == 1 and [t['amount'] for t in s['readings']['card']['transactions']] == [80, -60, -29] * 2, s)
r = b.with_readings(lambda kinds: b.parse_pages([page(['EXAMPLE VISA CARD', SB, 'Previous Balance 80.00', 'New Balance 89.00', HD[:3], row('03/04', 'AUTOPAY', '80.00CR'), row('03/09', 'BOOK SHOP', '89.00')])], kinds=kinds))
ok('CR marks settle it: nothing to ask', [t['amount'] for t in r['transactions']] == [80, -89] and not r['summary'].get('cardOrBank') and r['summary']['reconciled'], r)
both = lambda *pp: b.with_readings(lambda kinds: b.parse_pages([page(x) for x in pp], kinds=kinds))
amt = lambda q: [t['amount'] for t in q['transactions']]
D4 = [(40, 'Date'), (110, 'Description'), (-380, 'Amount'), (-460, 'Balance')]
r = both(['Online Banking', 'Card ending 1111', 'Previous Balance 100.00', 'Purchases and Refunds', D4, [(40, '03/15/2026'), (110, 'CITY MARKET CREDIT'), (-380, '+50.00'), (-460, '150.00')], [(40, '03/16/2026'), (110, 'DELI REVERSAL'), (-380, '+20.00'), (-460, '170.00')], 'New Balance 170.00'])
ok('credits under "Purchases and Refunds" are not purchases', r['summary'].get('cardOrBank') == 'ask' or amt(r) == [50, 20], r)
r = both(['VISA PLATINUM', 'Revolving Account', 'Previous Statement Balance 250.00', 'Statement Balance 346.21', HD[:3], row('03/01/2026', 'PURCHASE CORNER MARKET', '25.75'), row('03/05/2026', 'PURCHASE GIFT SHOP', '50.00'), row('03/14/2026', 'PURCHASE STATION CAFE', '20.46')])
ok("a card's 'Revolving Account' is not a bank account", (r['summary'].get('cardOrBank') == 'ask' and amt(r['summary']['readings']['card']) or amt(r)) == [-25.75, -50, -20.46], r)
r = both(['Credit Card Statement', 'Previous Balance 250.00', 'New Balance 69.00', HD[:3], row('03/01/2026', 'CORNER MARKET', '46.50'), row('03/05/2026', 'ONLINE PAYMENT - STATEMENT BALANCE', '-250.00'), row('03/14/2026', 'STATION CAFE', '22.50')])
ok('a payment of the statement balance is a row: card', amt(r) == [-46.5, 250, -22.5] and r['summary']['reconciled'], r)
for d in ('CARD PAYMENT - STATEMENT BALANCE', 'STATEMENT BALANCE PAYMENT', 'PAID PREVIOUS STATEMENT BALANCE', 'AUTOPAY STATEMENT BALANCE'):
    r = both(['Everyday Checking', 'Opening Balance 1000.00', HD[:3], row('03/15/2026', 'PAYROLL', '500.00'), row('03/16/2026', d, '-100.00'), row('03/17/2026', 'CITY MARKET', '-25.00'), 'Closing Balance 1375.00'])
    ok('a payment of the statement balance is a row: ' + d, amt(r) == [500, -100, -25] and r['summary']['reconciled'], r)
visa = ['Previous Balance 100.00', 'Purchases', HD[:3], row('03/15/2026', 'CITY MARKET', '50.00'), 'New Balance 150.00']
acct = lambda no, who, a: [no, 'March 1 - March 31, 2026', 'Opening Balance 1000.00', HD[:3], row('03/19/2026', who, a), 'Closing Balance %.2f' % (1000 + float(a))]
ends = lambda r: [(p['accountEnding'], p['accounts']) for p in r['summary'].get('cardOrBankParts', [])]
r = both(['Visa Card ending 1111', 'March 1 - March 31, 2026'] + visa, acct('Account ending 2222', 'ACME CORP', '500.00'))
ok('a period under the account number: still two accounts', ends(r) == [('1111', [1]), ('2222', [2])], r['summary'])
r = both(['Visa Card ending 1111'] + visa, *(acct('Account ending ' + n, w, a) for n, w, a in (('2222', 'ACME CORP', '500.00'), ('3333', 'NORTH LLC', '300.00'), ('4444', 'SHOP EAST', '250.00'))))
ok('four accounts: four questions, two readings', ends(r) == [('1111', [1]), ('2222', [2]), ('3333', [3]), ('4444', [4])] and set(r['summary']['readings']) == {'card', 'bank'}, r['summary'])
r = both(['Visa Platinum Card', 'Account ending 1010', 'Suffix 06'] + visa, ['Account ending 1010', 'Regular Share 01', 'Opening Balance 500.00', HD[:3], row('03/14/2026', 'INTEREST', '1.25'), 'Closing Balance 501.25'])
ok('two accounts with the same ending are not one question', len(ends(r)) != 1 or ends(r)[0][1] == [1], r['summary'])
r = both(['Checking ending 7306', 'Opening Balance 1000.00', HD[:3], row('03/01/2026', 'DELI', '-20.00'), row('03/09/2026', 'PAYROLL', '300.00'), 'Closing Balance 1280.00', 'Credit Card ending 5642', 'Previous Balance 100.00', HD[:3], row('03/03/2026', 'BOOK SHOP', '50.00'), 'New Balance 150.00'])
ok("the next account's heading does not name the one above it", amt(r)[:2] == [-20, 300] and ends(r) in ([], [('5642', [2])]), r)
r = both(['Checking', 'Opening Balance 1000.00', HD[:3], row('03/01/2026', 'DELI', '-20.00'), row('03/09/2026', 'PAYROLL', '300.00'), 'Closing Balance 1280.00'], ['Credit Card', 'March 1 - March 31, 2026', 'Previous Balance 100.00', HD[:3], row('03/03/2026', 'BOOK SHOP', '50.00'), 'New Balance 150.00'])
ok('nor when a period stands under it on the next page', amt(r)[:2] == [-20, 300], r)
# ChatGPT's second look: each was read wrong, or lost a row, without a question
T = lambda d, who, a, bal=None: [(40, d), (110, who), (-380, a)] + ([(-460, bal)] if bal else [])
either = lambda r, want: r['summary'].get('cardOrBank') == 'ask' and want in [amt(q) for q in r['summary']['readings'].values()] or amt(r) == want and r['summary']['reconciled']
def parts(r, want):
    """Can the answers give these rows, one answer for each question?"""
    qs, rd = r['summary'].get('cardOrBankParts', []), r['summary'].get('readings')
    if amt(r) == want: return True
    asked = {a for q in qs for a in q['accounts']}
    return bool(rd) and all(any(rd[k]['transactions'][i]['amount'] == w for k in rd) if t.get('account') in asked else t['amount'] == w for i, (t, w) in enumerate(zip(r['transactions'], want))) and len(r['transactions']) == len(want)
r = both(['Checking Account ending 1111', 'Opening Balance 500.00', D4, T('12/10/2026', 'BIRCH PHARMACY', '-16.45', '483.55'), [(110, 'DEBIT CARD PURCHASE')], [(110, 'HARBOR BOOKS'), (-380, '-23.55'), (-460, '460.00')],
          'Savings Account ending 2222', 'Opening Balance 600.00', D4, T('12/12/2026', 'DEPOSIT', '10.00', '610.00'), T('12/14/2026', 'ATM', '-20.00', '590.00')])
ok('text under a row is not the next heading', amt(r) == [-16.45, -23.55, 10, -20], r)
r = both(['Savings Account ending 1111', 'Beginning Balance 500.00', HD[:3], T('03/15', 'INTEREST EARNED', '1.00'), 'Ending Balance 501.00', 'Checking Account ending 2222', 'Overdraft Credit Limit 250.00', 'Opening Balance 100.00', HD[:3],
          T('03/19', 'PAYROLL', '1200.00'), T('03/20', 'CITY MARKET', '-25.00'), 'Closing Balance 1275.00'])
ok('an overdraft limit does not make a card', amt(r) == [1, 1200, -25] and r['summary']['reconciled'], r)
r = both(['Visa Platinum Card', 'Account ending 1010', 'Suffix 06', 'Previous Balance 75.00', 'Purchases', HD[:3], T('03/14', 'STATION CAFE', '25.00'), 'New Balance 100.00'],
         ['Account ending 1010', 'Regular Share 01', 'Opening Balance 100.00', HD[:3], T('03/14', 'INTEREST', '1.25'), 'Closing Balance 101.25'], ['Checking Account ending 9911', 'Opening Balance 500.00', HD[:3], T('03/14', 'RENT', '-90.00'), 'Closing Balance 410.00'])
ok('meeting balances do not make two accounts one question', parts(r, [-25, 1.25, -90]) and all(len(q['accounts']) == 1 for q in r['summary'].get('cardOrBankParts', [])), r)
r = both(['VISA CARD ending 1111', 'March 1 - March 31, 2026', 'Previous Balance 100.00', 'Purchases', HD[:3], T('03/15', 'CITY MARKET', '50.00'), T('03/16', 'DELI', '20.00'), 'New Balance 170.00'],
         ['Online Banking Activity', 'March 1 - March 31, 2026', 'Opening Balance 170.00', HD[:3], T('03/19', 'ACME CORP', '500.00'), T('03/20', 'PAYMENT', '-100.00'), 'Closing Balance 570.00'])
ok('nor when only one has a number', parts(r, [-50, -20, 500, -100]) and all(len(q['accounts']) == 1 for q in r['summary'].get('cardOrBankParts', [])), r)
r = both(['Credit Card Statement', 'Previous Balance 240.50', 'New Balance 309.85', HD[:3], T('12/02', 'BIRCH PHARMACY', '16.45'), T('12/12', 'STATEMENT BALANCE ACH PAYMENT', '-240.50'), T('12/13', 'STATEMENT BALANCE ACH RETURNED', '240.50'), T('12/20', 'HARBOR BOOKS', '52.90')])
ok('a returned payment of the statement balance is a row', amt(r) == [-16.45, 240.5, -240.5, -52.9], r)
r = both(['Credit Card Statement', 'Previous Balance 625.00', 'New Balance 41.95', HD[:3], T('04/07', 'NORTH END BOOKS', '12.95'), T('04/12', 'STATEMENT BALANCE - PAYMENT', '-625.00'), T('04/21', 'TOWN PIZZA', '29.00')])
ok('STATEMENT BALANCE - PAYMENT is a row', amt(r) == [-12.95, 625, -29], r)
r = both(['Pine Street Store Card', 'Revolving Account ending 6922', 'Previous Statement Balance 0.00', 'Statement Balance 153.49', HD[:3], T('04/16', 'PURCHASE HOMEWARES', '67.99'), T('04/18', 'PURCHASE GARDEN CENTRE', '85.50')])
ok('a store card is not a bank account', either(r, [-67.99, -85.5]), r)
r = both(['Online Banking', 'Account ending 1822', 'Previous Balance 500.00', 'Purchases', D4, T('04/15/2026', 'CARD PURCHASE REV MARKET', '+38.20', '538.20'), T('04/16/2026', 'CARD PURCHASE VOID FUEL', '+64.00', '602.20'), 'New Balance 602.20'])
ok('reversed purchases are credits', either(r, [38.2, 64]), r)
r = both(['Online Banking', 'Account ending 7450', 'Opening Balance 100.00', 'Credits', HD[:3], T('04/05', 'ACME INC', '+50.00'), 'Card purchases', T('04/13', 'HIGHLAND FUEL', '25.00'), T('04/14', 'HIGHLAND FUEL REVERSAL', '25.00CR'), 'Closing Balance 150.00'])
ok('a printed plus stays money in', either(r, [50, -25, 25]), r)
# and its third look
r = both(['Platinum Reserve Credit Card', 'Previous Balance 300.00', T('04/05/2026', 'BILL PAY RECEIVED', '-300.00'), 'New Balance 0.00'])
ok('a Reserve Credit Card is a card', amt(r) == [300] and r['summary']['reconciled'], r)
r = both(['Credit Card Statement', 'Previous Balance 0.00', T('05/14/2026', 'BOOK STORE REFUND', '+35.00'), 'New Balance 35.00CR'])
ok('a refund that leaves a credit balance is money in', amt(r) == [35], r)
r = both(['Credit Card Statement', 'Previous Balance -100.00', T('05/14/2026', 'PAYMENT RECEIVED', '+100.00'), 'New Balance 0.00'])
ok('and so is a payment of a debt printed below zero', amt(r) == [100], r)
r = both(['Savings Account ending 1111', 'Beginning Balance 500.00', T('03/15/2026', 'INTEREST EARNED', '1.00'), 'Ending Balance 501.00', 'Checking Account ending 2222', 'Overdraft Protection', 'Credit Limit 250.00', 'Opening Balance 100.00', T('03/19/2026', 'PAYROLL', '1200.00'), 'Closing Balance 1300.00'])
ok('an overdraft limit on two lines makes no card', amt(r) == [1, 1200] and r['summary']['reconciled'], r)
r = both(['Everyday Account', 'Credit Limit 500.00', 'Previous Balance 100.00', D4, T('04/05/2026', 'ACH CREDIT ACME INC', '+350.00', '450.00'), 'New Balance 450.00', [(110, 'Total Deposits'), (-460, '350.00')]])
ok('a deposits total under the rows says bank', amt(r) == [350], r)
for l in ([T('11/15/2026', 'ONLINE PAYMENT 4826 STATEMENT BALANCE', '-85.00')], [[(40, '11/15/2026'), (110, 'ONLINE PAYMENT')], [(110, 'STATEMENT BALANCE'), (-380, '-85.00')]]):
    r = both(['Credit Card Statement'] + l); ok('a payment that ends in STATEMENT BALANCE is a row', amt(r) == [85], r)
r = both(['Opening Balance 100.00', 'Credits', T('04/05/2026', 'ACME INC', '50.00'), 'Fees', T('04/08/2026', 'MONTHLY SERVICE FEE', '10.00'), T('04/09/2026', 'FEE REVERSAL', '10.00CR'), 'Closing Balance 150.00'])
ok('headings that agree with the balances settle the signs', amt(r) == [50, -10, 10] and r['summary']['reconciled'], r)
r = both(['Checking Account ending 1111', 'Opening Balance 500.00', D4, T('12/10/2026', 'BIRCH PHARMACY', '-16.45', '483.55'), [(40, '12/11/2026'), (110, 'CARD REFUND')], [(110, 'HARBOR BOOKS'), (-380, '23.55'), (-460, '507.10')], [(110, 'OAK CAFE'), (-380, '-14.80'), (-460, '492.30')],
          'Savings Account ending 2222', 'Opening Balance 600.00', D4, T('12/12/2026', 'DEPOSIT', '10.00', '610.00')])
ok('rows over two lines stay with their account', amt(r) == [-16.45, 23.55, -14.8, 10] and [t.get('account') for t in r['transactions']] == [1, 1, 1, 2], r)
r = both(['Visa Card ending 1111', 'Opening Balance 100.00', 'Purchases', T('03/15/2026', 'CITY MARKET', '50.00'), 'New Balance 150.00', 'Online Banking Activity', 'Opening Balance 150.00', T('03/20/2026', 'PAYMENT', '-100.00'), 'Closing Balance 50.00'])
ok('a question each when the balances meet and the labels agree', parts(r, [-50, -100]) and all(len(q['accounts']) == 1 for q in r['summary'].get('cardOrBankParts', [])), r)
r = both(['Visa Platinum Card', 'Account ending 1010', 'Suffix 06', 'Opening Balance 75.00', 'Purchases', T('03/14/2026', 'STATION CAFE', '25.00'), 'New Balance 100.00', 'Account ending 1010', 'Regular Share 01', 'Opening Balance 100.00', T('03/31/2026', 'INTEREST', '1.25'), 'Closing Balance 101.25',
          'Checking Account ending 9911', 'Opening Balance 500.00', T('03/14/2026', 'RENT', '-90.00'), 'Closing Balance 410.00'])
ok('two products of one member: a question each', parts(r, [-25, 1.25, -90]) and all(len(q['accounts']) == 1 for q in r['summary'].get('cardOrBankParts', [])), r)
# the card's own columns say the direction, whatever the title: a debit raises what is owed
for title, names in (('Visa Platinum Card', ('Debit', 'Credit')), ('Account Statement', ('Purchases', 'Payments')), ('American Express', ('Charges', 'Payments')), ('Credit Card Statement', ('Charges', 'Credits'))):
    H5 = [(40, 'Date'), (110, 'Description'), (-330, names[0]), (-430, names[1]), (-530, 'Balance')]
    r = both([title, 'Previous Balance 100.00', H5, [(40, '03/04/2026'), (110, 'BOOK SHOP'), (-330, '60.00'), (-530, '160.00')], [(40, '03/09/2026'), (110, 'ONLINE PAYMENT'), (-430, '180.00'), (-530, '-20.00')], 'New Balance -20.00'])
    ok('card columns ' + '/'.join(names), amt(r) == [-60, 180] and r['summary']['reconciled'], r)
for names in (('Debit', 'Credit'), ('Payments', 'Receipts'), ('Charges', 'Credits')):
    H5 = [(40, 'Date'), (110, 'Description'), (-330, names[0]), (-430, names[1]), (-530, 'Balance')]
    r = both(['Account Statement', 'Opening Balance 100.00', H5, [(40, '03/04/2026'), (110, 'BOOK SHOP'), (-330, '60.00'), (-530, '40.00')], [(40, '03/09/2026'), (110, 'ACME CORP'), (-430, '180.00'), (-530, '220.00')], 'Closing Balance 220.00'])
    ok('account columns ' + '/'.join(names), amt(r) == [-60, 180] and r['summary']['reconciled'], r)
H5 = [(40, 'Date'), (110, 'Description'), (-330, 'Debit'), (-430, 'Credit'), (-530, 'Balance')]
r = both(['Everyday Checking', H5] + [[(40, f'03/{d}/2026'), (110, 'ATM WITHDRAWAL'), (-330, '75.00'), (-530, b)] for d, b in (('20', '775.00'), ('13', '850.00'), ('06', '925.00'))])
ok('equal withdrawals printed newest first stay money out', amt(r) == [-75, -75, -75], r)
HF = [(40, 'Date'), (110, 'Description'), (-330, 'Payments'), (-410, 'Purchases'), (-490, 'Fees')]
r = both(['Credit Card Statement', 'Previous Balance 100.00', HF, [(40, '03/04/2026'), (110, 'PAYMENT RECEIVED'), (-330, '60.00')], [(40, '03/09/2026'), (110, 'BOOK SHOP'), (-410, '14.00')], [(40, '03/12/2026'), (110, 'ANNUAL FEE'), (-490, '50.00')], 'New Balance 104.00'])
ok('a Fees column keeps its rows', len(r['transactions']) == 3 and amt(r) == [60, -14, -50], r)
HB = [(40, 'Date'), (110, 'Description'), (-300, 'Received'), (-370, 'Payments'), (-460, 'Bank Charges'), (-540, 'Balance')]
r = both(['Business Current Account', HB, [(40, '03/04/2026'), (110, 'OFFICE SUPPLIES'), (-370, '115.00'), (-540, '885.00')], [(40, '03/09/2026'), (110, 'CUSTOMER'), (-300, '600.00'), (-540, '1485.00')], [(40, '03/12/2026'), (110, 'SERVICE'), (-460, '14.00'), (-540, '1471.00')]])
ok('payments beside bank charges are money out', amt(r) == [-115, 600, -14], r)
# what is left to spend is never an amount, wherever and however the column is named
def spare(names, sg, first=False, top=('EXAMPLE VISA CARD', 'Credit Limit $1,000.00')):
    xa, xv = (-540, -400) if first else (-400, -540)
    out = list(top)
    if names[0]: out.append([(xv, names[0])])
    out.append([(40, 'Date'), (110, 'Description'), (xa, 'Amount'), (xv, names[1])] if names[1] else [(40, 'Date'), (110, 'Description'), (xa, 'Amount')])
    if names[2]: out.append([(xv, names[2])])
    return out + [[(40, d), (110, t), (xa, f'{a * sg:.2f}'), (xv, v)] for d, t, a, v in (('03/04/2026', 'PAYMENT THANK YOU', 80, '1,000.00'), ('03/09/2026', 'BOOK SHOP', -60, '940.00'), ('03/31/2026', 'LATE FEE', -29, '911.00'))]
for names in (('', 'Available Credit', ''), ('', 'Credit Available', ''), ('', 'Available', ''), ('', 'Remaining Credit', ''), ('', 'Open to Buy', ''), ('Available', 'Credit', ''), ('', 'Available', 'Credit'), ('Available', '', 'Credit')):
    for sg in (1, -1):
        for first in (False, True):
            r = both(spare(names, sg, first)); ok(f'{"/".join(names)} {sg} {first}', amt(r) == [80, -60, -29], r)
r = both(spare(('', 'Available Credit', ''), -1, top=('EXAMPLE VISA CARD', 'Previous Balance $80.00', 'New Balance $89.00')))
ok('and the balances still add up', amt(r) == [80, -60, -29] and r['summary']['reconciled'], r)
r = both(['Credit Card Statement', 'Credit Limit 1,000.00', D4[:3], T('03/04/2026', 'PAYMENT THANK YOU', '80.00'), T('03/09/2026', 'BOOK SHOP', '-60.00')])
ok('a card whose purchases carry the minus sign', amt(r) == [80, -60], r)
r = both(['Everyday Checking', 'Opening Balance 100.00', [(40, 'Date'), (110, 'Description'), (-300, 'Debit'), (-380, 'Credit'), (-460, 'Balance'), (-560, 'Available Credit')], [(40, '03/04/2026'), (110, 'RENT'), (-300, '60.00'), (-460, '40.00'), (-560, '540.00')], [(40, '03/09/2026'), (110, 'ACME'), (-380, '10.00'), (-460, '50.00'), (-560, '550.00')]])
ok('an account with an overdraft column', amt(r) == [-60, 10] and r['summary']['reconciled'], r)
r = both(['Credit Card Statement', [(40, 'Date'), (110, 'Description'), (-540, 'Available')], [(40, 'Date'), (110, 'Description'), (-330, 'Charges'), (-430, 'Payments'), (-540, 'Credit')], [(40, '03/04/2026'), (110, 'PAYMENT RECEIVED'), (-430, '80.00'), (-540, '1,000.00')], [(40, '03/09/2026'), (110, 'BOOK SHOP'), (-330, '60.00'), (-540, '940.00')]])
ok('payments beside charges and available credit', amt(r) == [80, -60], r)
# columns set close together or not lined up with their headings
def typed(text): return parse([[(40 + m.start() * 5, m.group()) for m in re.finditer(r'\S+', l)] or ' ' for l in text.strip('\n').split('\n')])
r = typed("""Everyday Checking
Opening Balance 1000.00
Date        Description         Amount  Available Balance
03/15/2026  PAYROLL             500.00            1500.00
03/16/2026  RENT               -250.00            1250.00
Closing Balance 1250.00""")
ok('Available Balance close to Amount', amt(r) == [500, -250] and r['summary']['reconciled'], r)
r = typed("""Everyday Checking
Opening Balance 1000.00
Date        Description         Amount     Balance Available
03/15/2026  ACME LTD            500.00               1500.00
03/16/2026  RENT                250.00               1250.00""")
ok('Balance Available settles the signs', amt(r) == [500, -250] and r['summary']['reconciled'], r)
for gap in range(8):
    r = typed(f"""Credit Card Statement
Previous Balance 200.00
Date         Description      Amount         Available
03/15/2026   CORNER CAFE       {' ' * gap}         25.00         775.00
New Balance 225.00""")
    ok(f'headings on the left, numbers on the right {gap}', amt(r) == [-25], r)
r = typed("""Credit Card Statement
Date         Description                        Amount
03/15/2026   ACH PAYMENT REF 1548               -80.00
03/18/2026   PAYMENT RECEIVED REVERSAL           80.00
Total Credits                                    80.00
Total Debits                                     80.00""")
ok('a payment taken back is no proof', amt(r) == [80, -80], r)
r = typed("""Credit Card Statement
Previous Balance 100.00
Date         Description          Amount   Available Credit
03/15/2026   CORNER CAFE           30.00             900.00
03/16/2026   BOOK SHOP             50.00             870.00
New Balance 180.00""")
ok('the dates say which row came first', amt(r) == [-30, -50] and r['summary']['reconciled'], r)
r = typed("""Visa Platinum Card
Previous Balance 80.00
Date        Description                         Amount        Credit Limit $1,000.00
03/15/2026  DIRECT DEBIT                        -80.00
03/16/2026  BOOK SHOP                            60.00
New Balance 60.00""")
ok('a credit limit beside the headings still says card', amt(r) == [80, -60], r)
for one, two in (('DIRECT DEBIT', 'PAYMENT RECEIVED - RETURN'), ('ONLINE BILL PAY', 'PAYMENT RECEIVED RVSL')):
    r = typed(f"""Credit Card Statement
Date         Description                        Amount
03/15/2026   {one:<35}-80.00
03/18/2026   {two:<35} 80.00
Total Credits                                    80.00
Total Debits                                     80.00""")
    ok('and so is ' + two, amt(r) == [80, -80], r)
r = typed("""Everyday Checking
Opening Balance 1000.00
Date         Description             Available Funds        Amount
03/15/2026   CASH DEPOSIT                     980.00        +20.00
03/16/2026   GAS STATION                     1000.00        -20.00
Closing Balance 1000.00""")
ok('a hold released does not turn the signs', amt(r) == [20, -20], r)
r = typed("""Credit Card Statement
Credit Limit $1,000.00
Previous Balance 90.00
Date        Description                      Available              Amount
03/15/2026  BOOK SHOP                           850.00               60.00
03/16/2026  PAYMENT THANK YOU                   800.00              -50.00
New Balance 100.00""")
ok('nor on a card', amt(r) == [-60, 50], r)
r = typed("""Credit Card Statement
Previous Balance 100.00
Date         Description                    Amount           Available
03/15/2026   SHOP GBP 25.00                  30.00
03/15/2026   REFUND GBP -25.00              -30.00
03/15/2026   CAFE                            20.00              880.00
New Balance 120.00""")
ok('an empty cell takes nothing from the row', amt(r) == [-30, 30, -20], r)
r = typed("""Checking Account
Opening Balance 100.00
Date         Description                   Debit            Credit   Available Funds
03/15/2026   PAYROLL                        0.00            300.00
03/15/2026   CAFE                          20.00              0.00            380.00
Closing Balance 380.00""")
ok('nor beside a zero', amt(r) == [300, -20], r)
r = typed("""Checking Account
Opening Balance 100.00
Date         Description      Debit         Credit        Balance       Available
03/15/2026   CAFE                      20.00                       80.00
03/15/2026   PAYROLL                                300.00        380.00        380.00
Closing Balance 380.00""")
ok('available at the end of the day only', amt(r) == [-20, 300], r)
# what a minus means on a card: settled by a payment or by the balances, otherwise a question
VISA = ['EXAMPLE VISA CREDIT CARD', 'Statement period 03/01/2026 - 03/31/2026', 'Payment Due Date 04/25/2026 Minimum Payment $25.00']
def minus(rows, bals=(), top=VISA):
    raw = [page(top + [f'{w} Balance {v}' for w, v in zip(('Previous', 'New'), bals)] + [HD[:3]] + [row(d, t, a) for d, t, a in rows])]
    return b.with_readings(lambda k: b.parse_pages(raw, kinds=k))
def asks(r): q = r['summary'].get('readings'); return q and [p.get('signs') for p in r['summary']['cardOrBankParts']] == [True] and (amt(q['card']), amt(q['bank']))
BUY, GAS, BACK = ('03/09', 'BOOK SHOP', '-60.00'), ('03/19', 'GAS STATION', '-31.00'), ('03/12', 'REFUND SHOE STORE', '24.00')
r = minus([BUY, GAS]); ok('only rows with a minus: asked', asks(r) == ([60, 31], [-60, -31]) and r['summary']['reconciled'] is None, r)
r = minus([BUY, BACK, GAS]); ok('a refund without a minus: asked', asks(r) == ([60, -24, 31], [-60, 24, -31]), r)
r = minus([BUY, BACK, GAS], ('0.00', '67.00')); ok('the balances settle it', not asks(r) and amt(r) == [-60, 24, -31] and r['summary']['reconciled'], r)
r = minus([BUY, GAS], ('0.00', '-91.00')); ok('money owed printed with a minus: asked', asks(r) and r['summary']['readings']['bank']['summary']['reconciled'] and r['summary']['reconciled'] is None, r)
r = minus([('03/04', 'PAYMENT - THANK YOU', '80.00'), BUY]); ok('a payment settles it', not asks(r) and amt(r) == [80, -60], r)
r = minus([('03/05', 'PHONE BILL PAYMENT', '45.00'), ('03/12', 'REFUND SHOE STORE', '-24.00'), ('03/20', 'BOOK SHOP', '60.00')]); ok('payment in the name of a shop', not asks(r) and amt(r) == [-45, 24, -60], r)
r = minus([('03/05', 'MOBILE PYMT 8841', '-45.00'), ('03/20', 'BOOK SHOP', '60.00')]); ok('a payment in other words', not asks(r) and amt(r) == [45, -60], r)
r = minus([('03/12', 'REFUND SHOE STORE', '-100.00'), ('03/20', 'BOOK SHOP', '60.00')], ('0.00', '-40.00')); ok('an overpaid card', not asks(r) and amt(r) == [100, -60] and r['summary']['reconciled'], r)
r = minus([('03/09', 'BOOK SHOP', '+60.00'), ('03/19', 'GAS STATION', '+31.00')]); ok('nothing but plus signs: asked', asks(r) == ([-60, -31], [60, 31]), r)
r = minus([('03/04', 'PAYMENT THANK YOU', '80.00')]); ok('a lone payment without a sign: asked', asks(r) == ([-80], [80]), r)
r = minus([('03/09', 'BOOK SHOP', '60.00'), ('03/19', 'GAS STATION', '31.00')]); ok('purchases without a sign: not asked', not asks(r) and amt(r) == [-60, -31], r)
SEC = VISA + ['Previous Balance 80.00', 'New Balance 0.00', HD[:3], 'Payments and Credits', row('03/04', 'PAYMENT THANK YOU', '80.00'), 'Purchases', row('03/09', 'BOOK SHOP', '60.00')]
for back in ('REFUND BOOK SHOP', 'BOOK SHOP'):
    raw = [page(SEC + [row('03/12', back, '-60.00')])]; r = b.with_readings(lambda k: b.parse_pages(raw, kinds=k))
    ok('a full refund next to a payment without a sign: ' + back, (asks(r) or r['summary']['reconciled']) and amt(r) == [80, -60, 60], r)
r = typed("""EXAMPLE VISA CREDIT CARD
Payment Due Date 04/25/2026 Minimum Payment $25.00
Date        Description         Amount    Balance
03/04/2026  PAYMENT THANK YOU    80.00     320.00
03/09/2026  BOOK SHOP            60.00     380.00
03/12/2026  REFUND SHOE STORE   -15.00     365.00""")
ok('a payment without a sign on the first row', amt(r) == [80, -60, 15], r)
r = typed("""EXAMPLE VISA CARD
Previous Balance 80.00
New Balance 140.00
Date        Description         Amount    Balance    Available Cred
03/09/2026  BOOK SHOP            60.00     140.00             940.0""")
ok('available credit cut off at the edge of the page', [t['description'] for t in r['transactions']] == ['BOOK SHOP'] and amt(r) == [-60], r)
print('export tests:', 'all right' if not bad else f'{len(bad)} failed'); sys.exit(1 if bad else 0)
