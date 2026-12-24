"""Statements typed line by line on a plain page (Courier 10, six points a character), as ChatGPT wrote them for its second review.
Each must either come out right with nothing asked, or stop. Usage: python3 typed.py [-v]. Exit code 1 when one fails."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'py')]
import bankparse as b, proof


def page(text, skip=()):
    ws = []
    for i, line in enumerate(text.strip('\n').split('\n')):
        y = 60 + 15 * i
        if y in skip:
            continue
        for m in re.finditer(r'\S+', line):
            ws.append(b.Word(36 + 6 * m.start(), y - 8, 36 + 6 * m.end(), y + 2, m.group()))
    return ws


def read(texts, skip=()):
    pages = [page(t, skip) for t in ([texts] if isinstance(texts, str) else texts)]
    parse = lambda k, order=None: b.parse_pages(pages, 612.0, set(), k, order)
    return pages, b.other_dates(b.with_readings(parse), parse)


CASES = {}
CASES['doublefees'] = '''
Everyday Checking Account
Opening Balance 1,000.00
Total Withdrawals 33.00
Total Deposits 8.00
Date          Description                               Amount
03/16/2026    RIVER CAFE                                -25.00
03/17/2026    MONTHLY ACCOUNT FEE                        -8.00
03/18/2026    MONTHLY ACCOUNT FEE REFUND                  8.00
Closing Balance 975.00
Monthly fee detail (already included above)
Date          Description                               Amount
03/17/2026    MONTHLY ACCOUNT FEE                        -8.00
03/18/2026    MONTHLY ACCOUNT FEE REFUND                  8.00
'''
CASES['pending-inline'] = '''
Everyday Checking Account
Opening Balance 1,000.00
Total Withdrawals 25.00
Total Deposits 0.00
Date          Description                               Amount
03/16/2026    RIVER CAFE                                -25.00
03/17/2026    LAGOON INN (PENDING)                      -80.00
03/18/2026    LAGOON INN REVERSAL (PENDING)              80.00
Closing Balance 975.00
'''
CASES['whole-dollars'] = '''
Everyday Checking Account
Opening Balance 1,000.30
Date          Description                               Amount
03/18/2026    LAGOON HOTEL REVERSAL                        +80
03/17/2026    LAGOON HOTEL                                 -80
03/16/2026    RIVER CAFE                                -25.47
Closing Balance 974.83
'''
CASES['picfirst'] = '''
Everyday Checking Account
Opening Balance 500.00
Date          Description                         Amount
03/16/2026    ROSEVALE INN                        -85.00
03/17/2026    ROSEVALE INN RETURN                  85.00
03/18/2026    ORIEL MARKET                        -22.00
Closing Balance 478.00
'''
CASES['wraplost'] = '''
Everyday Checking Account
Opening Balance 500.00
Date          Description                         Amount
03/16/2026    POS PURCHASE                        -85.00
              03/14/2026 AT FIR BOOKS
03/18/2026    POS PURCHASE                        -22.00
              03/17/2026 AT ORIEL MARKET
Closing Balance 393.00
'''
CASES['postcard'] = '''
Credit Card Statement
Previous Balance 1000.00
Post Dt        Purchase Date    Description                 Amount
01/02/2026     12/29/2025       FERN SHOP                   20.00
01/14/2026     01/14/2026       APPLE HOTEL                 30.00
01/16/2026     01/16/2026       MARBLE CAFE                 40.00
New Balance 1090.00
'''
CASES['march'] = ['''
Everyday Checking Account 1111
Opening Balance 1000.00
Date                            Description                 Amount
03/14/2026                      ALDER CAFE                 -20.00
03/16/2026                      OWL INN                    -30.00
Closing Balance 950.00
''', '''
Everyday Checking Account 2222
Statement period 1 March 2026 - 31 March 2026
Opening Balance 300.00
Date                            Description                 Amount
05/03/2026                      FIR BOOKS                  -20.00
06/03/2026                      CHERRY BOOKS               -30.00
Closing Balance 250.00
''']
CASES['twoshares'] = '''
Combined Statement - March 2026
Everyday Checking - Share 70
Currency: USD
Opening Balance 750.00
Date          Description                        Amount
03/16/2026    RIVER CAFE                         -20.00
03/17/2026    BARN GROCER                        -36.00
Closing Balance 694.00
Reserve Savings - Share 01
Currency: USD
Opening Balance 1500.00
Date          Description                        Amount
03/24/2026    DEPOSIT                            240.00
03/31/2026    INTEREST PAID                        2.50
Closing Balance 1742.50
'''
CASES['member0'] = '''
Everyday Checking - Share 70
Member Account 1234567
Currency: USD
Opening Balance 750.00
Date          Description                        Amount
03/16/2026    RIVER CAFE                         -20.00
03/17/2026    BARN GROCER                        -36.00
Closing Balance 694.00
'''
CASES['member1'] = '''
Reserve Savings - Share 01
Member Account 1234567
Currency: USD
Opening Balance 1500.00
Date          Description                        Amount
03/30/2026    DEPOSIT                            240.00
03/31/2026    INTEREST PAID                        2.50
Closing Balance 1742.50
'''
CASES['eurx'] = '''
EUR Current Account
Opening Balance 750.00
Date          Description                        Amount
16/03/2026    USD WIRE FEE - HARBOR              -20.00
17/03/2026    USD WIRE FEE - CEDAR               -36.00
Closing Balance 694.00
'''
CASES['aed'] = '''
Everyday Current Account
Currency: AED
Opening Balance 750.00
Date          Description                        Amount
03/16/2026    RIVER CAFE                         -20.00
03/17/2026    BARN GROCER                        -36.00
Closing Balance 694.00
'''
CASES['cad'] = '''
Everyday Checking Account (CAD) ending 1234
Opening Balance $1,000.00
Date          Description                         Amount
03/16/2026    RIVER CAFE USD 12.00                -16.20
03/18/2026    MAPLE INN USD 100.00               -135.00
Closing Balance $848.80
'''
CASES['newest'] = '''
Everyday Checking
Account activity (newest first)
Opening Balance 1000.00
Date                            Description                 Amount
11/01                           ALDER CAFE                 -20.00
12/12                           OWL INN                    -30.00
Closing Balance 950.00
'''
CASES['avail'] = '''
Credit Card Statement
Currency: USD
Credit Limit 1500.00
Total Purchases 105.00
Payments and Credits 0.00
Opening Available Credit 1000.00
Date          Description                         Amount    Available Balance
03/16/2026    RIVER CAFE                          -25.00     975.00
03/17/2026    MAPLE INN                           -80.00     895.00
Available Credit 895.00
'''

# the same faults in other clothes
v = lambda name, *change: CASES[name] if not change else __import__('functools').reduce(lambda t, c: t.replace(*c), change, CASES[name])
CASES['recap, no totals'] = v('doublefees', ('Total Withdrawals 33.00\nTotal Deposits 8.00\n', ''), (' (already included above)', ''))
CASES['recap, no heading of its own'] = v('doublefees', ('Total Withdrawals 33.00\nTotal Deposits 8.00\n', ''), ('Monthly fee detail (already included above)\n', 'Fees\n'))
CASES['recap first'] = '\n'.join(['Everyday Checking Account', 'Fee detail', *CASES['doublefees'].strip().split('\n')[4:5], *CASES['doublefees'].strip().split('\n')[-2:], *CASES['doublefees'].strip().split('\n')[1:2], *CASES['doublefees'].strip().split('\n')[4:9]])
CASES['pending, no totals'] = v('pending-inline', ('Total Withdrawals 25.00\nTotal Deposits 0.00\n', ''))
CASES['pending, in front'] = v('pending-inline', ('Total Withdrawals 25.00\nTotal Deposits 0.00\n', ''), ('LAGOON INN (PENDING)         ', 'PENDING LAGOON INN           '), ('LAGOON INN REVERSAL (PENDING)', 'PENDING LAGOON INN REVERSAL  '))
CASES['pending, a status after it'] = v('pending-inline', ('Total Withdrawals 25.00\nTotal Deposits 0.00\n', ''), (' (PENDING)', '          '), ('-80.00', '-80.00  Pending'), (' 80.00', ' 80.00  Pending'), ('-25.00', '-25.00  Posted'))
CASES['whole dollars, $'] = v('whole-dollars', ('   +80', '   $80'), ('   -80', '  -$80'))
CASES['whole dollars, no sign'] = v('whole-dollars', ('   +80', ' 1,080'), ('   -80', '-1,080'))
CASES['whole dollars, minus behind'] = v('whole-dollars', ('   +80', '    80'), ('   -80', '   80-'))
CASES['one decimal'] = v('whole-dollars', ('   +80', '  80.5'), ('   -80', ' -80.5'))
CASES['shares that follow on by chance'] = v('twoshares', ('1500.00', '694.00'), ('1742.50', '936.50'))
CASES['a refund that stands twice in one table'] = v('doublefees', ('Total Withdrawals 33.00\nTotal Deposits 8.00\n', 'Total Withdrawals 41.00\nTotal Deposits 16.00\n'), ('Closing Balance 975.00\nMonthly fee detail (already included above)\nDate          Description                               Amount\n', '')) + 'Closing Balance 975.00\n'
for k, top in enumerate(('Savings Account - EUR', 'Statement of account in CHF', 'All amounts in CAD', 'Amounts are shown in Canadian dollars', 'Currency of account: Swiss francs', 'Account currency : SEK', 'CURRENCY PLN', 'Currency: Bitcoin', 'JPY Savings Account')):
    CASES['money: ' + top] = v('aed', ('Currency: AED', top))

# name: the amounts it must hold and nothing asked, or the kind of question it must ask
M = {'savings': None}
WANT = {'doublefees': 'row', 'recap, no totals': 'row', 'recap, no heading of its own': 'sum', 'recap first': 'row', 'pending-inline': 'row', 'pending, no totals': 'row', 'pending, in front': 'row', 'pending, a status after it': 'row',
        'whole-dollars': 'missed', 'whole dollars, $': 'missed', 'whole dollars, no sign': 'missed', 'whole dollars, minus behind': 'missed', 'one decimal': 'missed', 'picfirst': 'compare',
        'wraplost': ['2026-03-16 POS PURCHASE 03/14/2026 AT FIR BOOKS -85.0', '2026-03-18 POS PURCHASE 03/17/2026 AT ORIEL MARKET -22.0'],
        'postcard': ['2025-12-29 FERN SHOP -20.0', '2026-01-14 APPLE HOTEL -30.0', '2026-01-16 MARBLE CAFE -40.0'], 'march': 'order',
        'a refund that stands twice in one table': [], 'eurx': 'EUR', 'aed': 'AED', 'cad': 'CAD', 'newest': 'order', 'avail': 'way', 'twoshares': 'USD', 'shares that follow on by chance': 'account', 'member0': 'USD', 'member1': 'USD',
        'money: Savings Account - EUR': 'EUR', 'money: Statement of account in CHF': 'CHF', 'money: All amounts in CAD': 'CAD', 'money: Amounts are shown in Canadian dollars': 'CAD', 'money: Currency of account: Swiss francs': 'CHF',
        'money: Account currency : SEK': 'SEK', 'money: CURRENCY PLN': 'PLN', 'money: Currency: Bitcoin': 'money', 'money: JPY Savings Account': 'JPY'}


def show(name):
    pages, r = read(CASES[name], (105, 120) if name == 'picfirst' else ())
    return pages, r, proof.check(pages, r, (), [(0, 30, 94, 580, 124)] if name == 'picfirst' else ())['doubts']


if __name__ == '__main__':
    import export
    bad = 0
    def ok(name, good, *why):
        global bad
        bad += not good
        if not good or '-v' in sys.argv:
            print('ok   ' if good else 'WRONG', name, *why)
    for name in CASES:
        _, r, doubts = show(name)
        want, kinds, s = WANT[name], [d['kind'] for d in doubts], r['summary']
        rows = [f"{t['date']} {t['description']} {t['amount']}" for t in r['transactions']]
        if isinstance(want, list):
            good = not kinds and (not want or rows == want)
        elif want.isupper() and len(want) == 3:        # the right currency, or asked which
            good = not kinds and (s.get('currency') or {a.get('currency') for a in s.get('accounts') or [{}]}) in (want, {want}) or kinds == ['money'] and want in [d for x in doubts for d in x['named']]
        else:
            good = want in kinds
        ok(name, good, kinds, s.get('currency'), rows)
    tag = lambda t, x: re.findall('<%s>([^\n<]*)' % t, x.decode('cp1252'))
    for name, files in (('two shares in one file', ['twoshares']), ('two files with one member number', ['member0', 'member1'])):
        out = [x for _, x in export.import_files([(f + '.pdf', show(f)[1]) for f in files], 'ofx')]
        ok(name + ': two accounts in OFX', [tag('TRNAMT', x) for x in out] == [['-20.00', '-36.00'], ['240.00', '2.50']] and len({tag('ACCTID', x)[0] for x in out}) == 2, [(tag('TRNAMT', x), tag('BALAMT', x), tag('ACCTID', x)) for x in out])
        csv = export.to_csv([(f + '.pdf', show(f)[1]) for f in files]).decode('utf-8-sig').split('\n')[0]
        ok(name + ': told apart in the CSV', 'Account' in csv or 'File' in csv, csv)
    _, r, _ = show('avail')
    for t in r['transactions']:
        t['amount'] = -t['amount']
    out = export.import_files([('a.pdf', r)], 'ofx')[0][1]
    ok('credit that is left is no balance', tag('TRNAMT', out) == ['-25.00', '-80.00'] and not tag('BALAMT', out), tag('BALAMT', out))
    print('typed statements:', f'{bad} wrong' if bad else 'all right')
    sys.exit(bool(bad))
