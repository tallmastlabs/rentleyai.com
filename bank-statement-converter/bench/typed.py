"""Statements typed line by line on a plain page (Courier 10, six points a character), as ChatGPT wrote them for its second and third reviews.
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
    pages = [page(x, skip) for t in ([texts] if isinstance(texts, str) else texts) for x in t.split('\f')]       # a form feed starts the next page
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

# the third review
CASES['plus under Credit / Debit'] = '''
Everyday Checking Account
Currency: USD
Date          Description                   Credit / Debit      Balance
03/16/2026    PAYROLL DEPOSIT                      +125.00     1,125.00
03/17/2026    ATM WITHDRAWAL                        -80.00     1,045.00
03/18/2026    CARD PURCHASE                         -20.00     1,025.00
'''
CASES['CR and DR under Credit / Debit'] = v('plus under Credit / Debit', (' +125.00', '125.00CR'), ('  -80.00', ' 80.00DR'), ('  -20.00', ' 20.00DR'))
CASES['CR and DR under Debit/Credit'] = v('CR and DR under Credit / Debit', ('Credit / Debit', '  Debit/Credit'))
CASES['plus under Withdrawals / Deposits'] = v('plus under Credit / Debit', ('     Credit / Debit', 'Withdrawals/Deposits'), ('PAYROLL DEPOSIT', 'ACME 0099      '))
CASES['first row without a sign'] = '''
Everyday Checking Account
Currency: USD
Date          Description                         Amount      Balance
03/16/2026    BRANCH DEPOSIT                       125.00     1,125.00
03/17/2026    ATM WITHDRAWAL                       80.00     1,045.00
03/18/2026    CARD PURCHASE                        20.00     1,025.00
'''
CASES['first row without a sign or a word'] = v('first row without a sign', ('BRANCH DEPOSIT', 'ACME 0099     '))
CASES['dollars beside euros'] = '''
Credit Card Statement
Currency: USD
Previous Balance 500.00
Date          Description                         USD Amount             EUR Amount
03/16/2026    MIRABEL HOTEL                           108.00                 100.00
03/17/2026    MIRABEL HOTEL REFUND                   -108.00                -100.00
03/18/2026    LOCAL GROCER                             22.00
New Balance 522.00
'''
CASES['euros beside dollars'] = v('dollars beside euros', ('USD Amount             EUR Amount', 'EUR Amount             USD Amount'), ('Currency: USD', 'Currency: EUR'))
CASES['euros beside dollars, no currency'] = v('euros beside dollars', ('Currency: EUR\n', ''))
CASES['two amounts without names'] = v('dollars beside euros', ('USD Amount             EUR Amount', '    Amount                 Amount'))
CASES['pending in the available balance'] = '''
Everyday Checking Account
Currency: USD
Opening Balance 1,000.00
Date          Description                         Amount       Available Balance
03/16/2026    ATM WITHDRAWAL                      -25.00                  975.00
03/17/2026    LAGOON INN (PENDING)                -80.00                  895.00
Ledger Balance 975.00
'''
CASES['more in the available balance'] = v('pending in the available balance', (' (PENDING)', '          '))
CASES['upcoming'] = '''
Everyday Checking Account
Opening Balance 1,000.00
Date          Description                         Amount
03/16/2026    RIVER CAFE                          -25.00
Upcoming transactions
Date          Description                         Amount
03/19/2026    RECURRING SAVINGS                   -80.00
03/19/2026    AUTO DEPOSIT                         80.00
Closing Balance 975.00
'''
for k in ('Scheduled payments and deposits', 'Future activity', 'What comes next', 'Planned transfers'):
    CASES['upcoming: ' + k] = v('upcoming', ('Upcoming transactions', k))
CASES['upcoming, no second heading'] = v('upcoming', ('Upcoming transactions\nDate          Description                         Amount\n', 'Upcoming transactions\n'))
CASES['january'] = '''
Everyday Checking Account 1111
January 2026 Statement
Opening Balance as of 12/31/2025 1000.00
Date                            Description                 Amount
01/14                           ALDER CAFE                 -20.00
01/15                           OWL INN                    -30.00
Closing Balance 950.00
'''
CASES['january, no heading'] = v('january', ('January 2026 Statement\n', ''))
CASES['january, printed in words'] = v('january', ('12/31/2025', 'December 31, 2025'), ('01/14  ', 'Jan 14 '), ('01/15  ', 'Jan 15 '))
CASES['january, balance forward'] = v('january', ('Opening Balance as of 12/31/2025 1000.00', 'Balance forward 12/31/2025        1000.00'))
CASES['january, closed on the 31st'] = v('january, no heading', ('Closing Balance 950.00', 'Closing Balance as of 01/31/2026 950.00'))
CASES['january, statement of the year before'] = v('january', ('January 2026 Statement', 'Prior statement date 12/31/2025'))
CASES['two date formats'] = ['''
Everyday Checking Account 1111
Opening Balance 1000.00
Date (MM/DD/YYYY)               Description                 Amount
03/14/2026                      ALDER CAFE                 -20.00
03/16/2026                      OWL INN                    -30.00
Closing Balance 950.00
''', '''
Everyday Checking Account 2222
Statement period 1 March 2026 - 31 March 2026
Opening Balance 1000.00
Date                            Description                 Amount
01/03/2026                      FIR BOOKS                  -20.00
02/03/2026                      PLUM HOTEL                 -30.00
Closing Balance 950.00
''']
CASES['pounds unless stated'] = '''
Current Account
All amounts shown in GBP unless otherwise stated
Opening Balance 1,000.00
Date          Description                         Amount
16/03/2026    WILLOW RIDGE USD 12.00               -9.20
18/03/2026    GOLDEN INN USD 100.00               -76.00
Closing Balance 914.80
'''
CASES['only the purchases name a currency'] = v('pounds unless stated', ('All amounts shown in GBP unless otherwise stated\n', ''))
CASES['the bank says pounds in other words'] = v('pounds unless stated', ('All amounts shown in GBP unless otherwise stated', 'Figures below are pounds, GBP, except where noted'))
CASES['linked card'] = '''
Everyday Checking Account
Linked debit card **** 4567
Account number 77112233
Currency: USD
Opening Balance 750.00
Date          Description                        Amount
03/16/2026    RIVER CAFE                         -20.00
03/17/2026    BARN GROCER                        -36.00
Closing Balance 694.00
'''
CASES['linked account'] = v('linked card', ('Linked debit card **** 4567', 'Overdraft protection from account 99884567'))
CASES['card above'] = v('linked card', ('Linked debit card **** 4567', 'Card number **** **** **** 4567'))
SHARES = '''
Everyday Checking - Share 70
Member Account 1234567
Currency: USD
Opening Balance 100.00
Date          Description                        Amount      Balance
03/16/2026    RIVER CAFE                         -20.00        80.00
03/17/2026    TRANSFER IN                         20.00       100.00
Closing Balance 100.00
'''
OTHER = '''
Reserve Savings - Share 01
Member Account 1234567
Currency: USD
Opening Balance 100.00
Date          Description                        Amount      Balance
03/24/2026    DEPOSIT                            730.00       830.00
03/31/2026    INTEREST PAID                        0.50       830.50
Closing Balance 830.50
'''
CASES['shares with balances'] = SHARES + OTHER.strip('\n') + '\n'
CASES['shares on two pages'] = [SHARES, OTHER]
CASES['shares, only their numbers differ'] = (SHARES + OTHER.strip('\n')).replace('Everyday Checking - ', '').replace('Reserve Savings - ', '')
CASES['empty0'] = '''
Everyday Checking - Share 70
Member Account 1234567
Currency: USD
Opening Balance 750.00
Date          Description                        Amount
03/16/2026    RIVER CAFE                         -20.00
03/17/2026    CLOSE SHARE                       -730.00
Closing Balance 0.00
'''
CASES['empty1'] = '''
Reserve Savings - Share 01
Member Account 1234567
Currency: USD
Opening Balance 0.00
Date          Description                        Amount
03/30/2026    DEPOSIT                            730.00
03/31/2026    INTEREST PAID                        0.50
Closing Balance 730.50
'''
CASES['three waiting'] = '''
Everyday Checking Account
Currency: USD
Opening Balance 500.00
Date          Description                               Amount
03/16/2026    RIVER CAFE                                -10.00
03/17/2026    TEMPORARY HOLD RELEASE (POSTED)            25.00
03/18/2026    HOTEL FERN (PENDING)                      -80.00
03/19/2026    HOTEL FERN REVERSAL (PENDING)              80.00
Closing Balance 515.00
'''
CASES['newest beside a month in words'] = ['''
Everyday Checking Account 1111
Closing Balance 950.00
Date                            Description                 Amount     Balance
02/04/2026                      OWL INN                    -30.00      950.00
08/03/2026                      ALDER CAFE                 -20.00      980.00
Opening Balance 1000.00
''', '''
Everyday Checking Account 2222
March 2026 Statement
Opening Balance 300.00
Date                            Description                 Amount
03/05/2026                      FIR BOOKS                  -20.00
03/06/2026                      PLUM HOTEL                 -30.00
Closing Balance 250.00
''']

# from its fourth review
HOTEL = '''
Credit Card Statement
Currency: USD
Previous Balance 500.00
Date          Description                Debit / Credit  Foreign Currency Amount
03/16/2026    MIRABEL HOTEL                      108.00                   100.00
03/17/2026    MIRABEL HOTEL REFUND              -108.00                  -100.00
03/18/2026    LOCAL GROCER                        22.00
New Balance 522.00
'''
CASES['two headings that touch'] = HOTEL
CASES['two headings that touch, one amount in dollars left out'] = HOTEL.replace('Credit  Foreign', 'Credit   Foreign')
CASES['a year that is printed as the period'] = '''
Everyday Checking Account 1111
Statement period 01/01/2025 - 12/31/2025
Opening Balance 1000.00
Date                            Description                 Amount
01/14                           ALDER CAFE                 -20.00
10/19                           OWL INN                    -30.00
Closing Balance 950.00
'''
CASES['first row with a foreign amount'] = '''
Everyday Checking Account
Currency: USD
Opening Balance 1,000.00
Date          Description             Billed Amount           Foreign Amount      Balance
03/16/2026    MIRABEL HOTEL                 -108.00                  -100.00       892.00
03/17/2026    FIRST CAFE                     -30.00                                862.00
03/18/2026    LOCAL GROCER                   -22.00                                840.00
Closing Balance 840.00
'''
CASES['held'] = '''
Everyday Checking Account
Currency: USD
Opening Balance 1,000.00
Date          Description           Status                  Amount   Available Balance
03/16/2026    ATM WITHDRAWAL        POSTED                  -25.00              975.00
03/17/2026    FERN HOTEL            HELD                    -80.00              895.00
'''
CASES['authorised'] = CASES['held'].replace('HELD      ', 'AUTHORISED')
CASES['all posted'] = CASES['held'].replace('HELD  ', 'POSTED') + 'Closing Balance 895.00\n'
CASES['loan instalment'] = '''
Everyday Checking Account 1111
Statement period 1 March 2026 - 31 March 2026
Opening Balance 1000.00
Date          Description                            Amount
01/03/2026    CAR LOAN INSTALMENT 01/24               -20.00
02/03/2026    OWL INN                                 -30.00
Closing Balance 950.00
'''
CASES['loan instalment, no period'] = CASES['loan instalment'].replace('Statement period 1 March 2026 - 31 March 2026\n', '')
CASES['year first'] = '''
Everyday Checking Account
Currency: USD
Opening Balance 1,000.00
Date (YY/MM/DD)   Description                          Amount
26/03/30          GRANITE SHOP                          -8.00
26/03/30          BEECH CAFE                           -15.00
Closing Balance 977.00
'''
CASES['two tables, date columns turned'] = '''
Everyday Checking Account 1111
Opening Balance 1000.00
Debit Card Activity
Post Date          Transaction Date   Description             Amount
03/14/2026         03/12/2026         ALDER CAFE              -20.00
03/16/2026         03/15/2026         OWL INN                 -30.00
Electronic Payments
Transaction Date   Post Date          Description             Amount
03/14/2026         03/17/2026         UTILITY AUTOPAY         -20.00
03/18/2026         03/20/2026         LOAN PAYMENT            -30.00
Closing Balance 900.00
'''
JANS = ['''
Everyday Checking Account 1111
January 2026 Statement
Opening Balance 1000.00
Date                            Description                 Amount
01/14                           ALDER CAFE                 -20.00
01/16                           OWL INN                    -30.00
Closing Balance 950.00
''', '''
Everyday Checking Account 2222
January 2025 Statement
Opening Balance 1000.00
Date                            Description                 Amount
01/10                           FIR BOOKS                  -20.00
01/15                           PLUM HOTEL                 -30.00
Closing Balance 950.00
''']
CASES['two Januaries'] = JANS
CASES['two Januaries, the older one first'] = JANS[::-1]
CASES['two Januaries on one page'] = JANS[0].strip('\n') + '\n' + JANS[1].strip('\n')
CASES['share1'] = '''
Primary Savings
Share ID 01
Member Account 1234567
Account number: 44332211
Currency: USD
Opening Balance 750.00
Date          Description                        Amount
03/16/2026    MONTHLY FEE                        -20.00
03/17/2026    TRANSFER TO VACATION              -730.00
Closing Balance 0.00
'''
CASES['share2'] = '''
Vacation Savings
Share ID 02
Member Account 1234567
Account number: 44332222
Currency: USD
Opening Balance 0.00
Date          Description                        Amount
03/17/2026    TRANSFER FROM PRIMARY              730.00
03/31/2026    INTEREST PAID                        0.50
Closing Balance 730.50
'''
CASES['a bare dollar sign'] = '''
Canadian Dollar Current Account 2222
Opening Balance $1,000.00
Date          Description                         Amount
03/16/2026    WILLOW RIDGE USD 12.00              -16.20
03/18/2026    GOLDEN INN USD 100.00              -135.00
Closing Balance $848.80
'''
CASES['a bare dollar sign, second account'] = ['''
Everyday Checking Account 1111
Currency: USD
Opening Balance 500.00
Date          Description                         Amount
03/16/2026    RIVER TAXI                          -25.00
03/18/2026    GOLDEN INN                          -80.00
Closing Balance 395.00
''', CASES['a bare dollar sign']]
CASES['only purchases name a currency, second account'] = [CASES['a bare dollar sign, second account'][0], CASES['a bare dollar sign'].replace('Canadian Dollar ', '').replace('$', '')]

# name: the amounts it must hold and nothing asked, or the kind of question it must ask
M = {'savings': None}
WANT = {'doublefees': 'row', 'recap, no totals': 'row', 'recap, no heading of its own': 'sum', 'recap first': 'row', 'pending-inline': 'row', 'pending, no totals': 'row', 'pending, in front': 'row', 'pending, a status after it': 'row',
        'whole-dollars': 'missed', 'whole dollars, $': 'missed', 'whole dollars, no sign': 'missed', 'whole dollars, minus behind': 'missed', 'one decimal': 'missed', 'picfirst': 'compare',
        'wraplost': ['2026-03-16 POS PURCHASE 03/14/2026 AT FIR BOOKS -85.0', '2026-03-18 POS PURCHASE 03/17/2026 AT ORIEL MARKET -22.0'],
        'postcard': ['2025-12-29 FERN SHOP -20.0', '2026-01-14 APPLE HOTEL -30.0', '2026-01-16 MARBLE CAFE -40.0'], 'march': 'order',
        'a refund that stands twice in one table': [], 'eurx': 'EUR', 'aed': 'AED', 'cad': 'CAD', 'newest': 'order', 'avail': 'way', 'twoshares': 'USD', 'shares that follow on by chance': 'USD', 'member0': 'USD', 'member1': 'USD',
        'money: Savings Account - EUR': 'EUR', 'money: Statement of account in CHF': 'CHF', 'money: All amounts in CAD': 'CAD', 'money: Amounts are shown in Canadian dollars': 'CAD', 'money: Currency of account: Swiss francs': 'CHF',
        'money: Account currency : SEK': 'SEK', 'money: CURRENCY PLN': 'PLN', 'money: Currency: Bitcoin': 'money', 'money: JPY Savings Account': 'JPY'}
SIGNED = ['2026-03-16 PAYROLL DEPOSIT 125.0', '2026-03-17 ATM WITHDRAWAL -80.0', '2026-03-18 CARD PURCHASE -20.0']
JAN = ['2026-01-14 ALDER CAFE -20.0', '2026-01-15 OWL INN -30.0']
CAFE = ['2026-03-16 RIVER CAFE -20.0', '2026-03-17 BARN GROCER -36.0']
USD = ['2026-03-16 MIRABEL HOTEL -108.0', '2026-03-17 MIRABEL HOTEL REFUND 108.0', '2026-03-18 LOCAL GROCER -22.0']
WANT |= {'plus under Credit / Debit': SIGNED, 'CR and DR under Credit / Debit': SIGNED, 'CR and DR under Debit/Credit': SIGNED, 'plus under Withdrawals / Deposits': ['2026-03-16 ACME 0099 125.0', *SIGNED[1:]],
         'first row without a sign': ['2026-03-16 BRANCH DEPOSIT 125.0', *SIGNED[1:]], 'first row without a sign or a word': 'way', 'dollars beside euros': USD, 'euros beside dollars': USD, 'euros beside dollars, no currency': 'row', 'two amounts without names': 'row',
         'pending in the available balance': 'row', 'more in the available balance': 'sum', 'upcoming': 'row', 'upcoming, no second heading': 'row', **{k: 'row' for k in CASES if k.startswith('upcoming: ')},
         **{k: JAN for k in CASES if k.startswith('january')}, 'two date formats': 'order', 'pounds unless stated': 'GBP', 'only the purchases name a currency': 'money', 'the bank says pounds in other words': 'money',
         'linked card': CAFE, 'linked account': CAFE, 'card above': CAFE, 'shares with balances': 'USD', 'shares on two pages': 'USD', 'shares, only their numbers differ': 'type', 'empty0': 'USD', 'empty1': 'USD', 'three waiting': 'row', 'newest beside a month in words': 'order'}
OLD = ['2026-01-14 ALDER CAFE -20.0', '2026-01-16 OWL INN -30.0', '2025-01-10 FIR BOOKS -20.0', '2025-01-15 PLUM HOTEL -30.0']
WANT |= {'two headings that touch': ['2026-03-16 MIRABEL HOTEL -108.0', '2026-03-17 MIRABEL HOTEL REFUND 108.0', '2026-03-18 LOCAL GROCER -22.0'], 'two headings that touch, one amount in dollars left out': ['2026-03-16 MIRABEL HOTEL -108.0', '2026-03-17 MIRABEL HOTEL REFUND 108.0', '2026-03-18 LOCAL GROCER -22.0'], 'a year that is printed as the period': ['2025-01-14 ALDER CAFE -20.0', '2025-10-19 OWL INN -30.0'], 'first row with a foreign amount': ['2026-03-16 MIRABEL HOTEL -108.0', '2026-03-17 FIRST CAFE -30.0', '2026-03-18 LOCAL GROCER -22.0'],
         'held': 'row', 'authorised': 'row', 'all posted': [], 'loan instalment': ['2026-03-01 CAR LOAN INSTALMENT 01/24 -20.0', '2026-03-02 OWL INN -30.0'], 'loan instalment, no period': 'order', 'year first': ['2026-03-30 GRANITE SHOP -8.0', '2026-03-30 BEECH CAFE -15.0'],
         'two tables, date columns turned': ['2026-03-12 ALDER CAFE -20.0', '2026-03-15 OWL INN -30.0', '2026-03-14 UTILITY AUTOPAY -20.0', '2026-03-18 LOAN PAYMENT -30.0'],
         'two Januaries': OLD, 'two Januaries, the older one first': [*OLD[2:], *OLD[:2]], 'two Januaries on one page': OLD, 'share1': 'USD', 'share2': 'USD', 'a bare dollar sign': 'CAD',
         'a bare dollar sign, second account': [], 'only purchases name a currency, second account': 'money'}
ENDS = {'linked card': '2233', 'linked account': '2233', 'card above': '2233'}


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
        good = good and s.get('accountEnding') == ENDS.get(name, s.get('accountEnding')) and (not name.startswith('shares ') and not name.startswith('shares,') or kinds or len(s.get('accounts') or []) == 2 and s['sectionKind'] == 'accounts')
        ok(name, good, kinds, s.get('currency'), s.get('accountEnding'), rows)
    tag = lambda t, x: re.findall('<%s>([^\n<]*)' % t, x.decode('cp1252'))
    for name, files in (('two shares in one file', ['twoshares']), ('two files with one member number', ['member0', 'member1']), ('two files, one empty, the other new', ['empty0', 'empty1']), ('two shares with numbers of their own', ['share1', 'share2'])):
        out = [x for _, x in export.import_files([(f + '.pdf', show(f)[1]) for f in files], 'ofx')]
        ok(name + ': two accounts in OFX', [tag('TRNAMT', x) for x in out] == ([['-20.00', '-730.00'], ['730.00', '0.50']] if files[0] in ('empty0', 'share1') else [['-20.00', '-36.00'], ['240.00', '2.50']]) and len({tag('ACCTID', x)[0] for x in out}) == 2, [(tag('TRNAMT', x), tag('BALAMT', x), tag('ACCTID', x)) for x in out])
        csv = export.to_csv([(f + '.pdf', show(f)[1]) for f in files]).decode('utf-8-sig').split('\n')[0]
        ok(name + ': told apart in the CSV', 'Account' in csv or 'File' in csv, csv)
    _, r, _ = show('a bare dollar sign, second account')
    ok('two accounts, two kinds of dollar', [a['currency'] for a in r['summary']['accounts']] == ['USD', 'CAD'])
    _, r, _ = show('avail')
    for t in r['transactions']:
        t['amount'] = -t['amount']
    out = export.import_files([('a.pdf', r)], 'ofx')[0][1]
    ok('credit that is left is no balance', tag('TRNAMT', out) == ['-25.00', '-80.00'] and not tag('BALAMT', out), tag('BALAMT', out))
    print('typed statements:', f'{bad} wrong' if bad else 'all right')
    sys.exit(bool(bad))
