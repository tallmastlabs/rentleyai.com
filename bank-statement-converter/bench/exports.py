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
print('export tests:', 'all right' if not bad else f'{len(bad)} failed'); sys.exit(1 if bad else 0)
