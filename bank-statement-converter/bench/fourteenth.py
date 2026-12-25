"""The fourteenth outside review: every statement it saw go wrong, relatives of each, and ordinary ones beside them that must be saved without a question.
Everything here is invented. Usage: python3 fourteenth.py. Exit code 1 when one is wrong and silent, or stopped for nothing."""
import ninth, thirteenth
from ninth import ask, either, judge, plain, row
from eleventh import TWO
from thirteenth import CH, US, cu, dc, kinds, one, rep, two_parts
ninth.C.clear(); TWO.clear(); thirteenth.KIND.clear()
KIND = thirteenth.KIND
days = lambda name, texts, want: ninth.C.__setitem__(name, (texts if isinstance(texts, list) else [texts], want))

# 01 a reference one space before an amount is no thousand
for a, b in (('101', '102'), ('7', '12'), ('4271', '4272'), ('10', '235')):
    for v in ('235.00', '120.50'):
        for gap in (0, 1, 2, 3):
            for sfx in (('DR', 'CR'), (' DR', ' CR'), ('-', '')):
                for cur in ('USD', 'GBP'):
                    n = float(v)
                    L = lambda d, t, r, x: f'{d:<13}{t:<34}{r:<4}{" " * gap}{x}'.rstrip()
                    dt = (lambda k: f'03/{k}/2026') if cur == 'USD' else (lambda k: f'{k}/03/2026')
                    t = f"Checking Account 33445566\nCurrency: {cur}\nOpening Balance 500.00\n" + L('Date', 'Description', 'Ref.', 'Amount') + '\n' + L(dt(16), 'RED BOOKS', a, '40.00' + sfx[0]) + '\n' + L(dt(16), 'BAY HOTEL', b, v + sfx[0]) + '\n' + L(dt(17), 'BAY HOTEL REFUND', b, v + sfx[1]) + '\n' + L(dt(18), 'CASH DEPOSIT', '', '125.00' + sfx[1]) + '\nClosing Balance 585.00\n'
                    either(f'reference before the amount {a} {b} {v} {gap} {sfx} {cur}', t, [-40.0, -n, n, 125.0], '5566', cur)

# 02 a sort code under the table says nothing about days
for code in ('11-30-22', '12-34-56', '04-00-04', '40-12-34'):
    for foot in ('Sort Code         Account Number\n{c}          11223344', 'Account Number    Sort Code\n11223344          {c}', 'Sort Code: {c}\nAccount Number: 11223344', 'Sort Code {c}', '{c}   11223344', 'Our details\nSort Code\n{c}', 'Sort Code         Account Number         BIC\n{c}          11223344               FENBGB2L'):
        for gap in ('', '\f', '\nThank you for banking with us.\n'):
            days(f'sort code under the rows {code} {foot!r} {gap!r}', f"Current Account 11223344 (GBP)\nStatement period: 1 March to 31 March 2026\nOpening Balance 1000.00\n{'Date':<18}{'Description':<33}Amount\n{'02/03/2026':<18}{'BAY HOTEL':<33}-20.00\nClosing Balance 980.00\n{gap}{foot.format(c=code)}\n", ('2026-03-02',))

# 03 two branches, one of them with no account number
gb = lambda head, o, d, w, a, c: f"Current Account\n{head}\nCurrency: GBP\nOpening Balance {o}\n{'Date':<14}{'Description':<37}Amount\n{d:<14}{w:<37}{a}\nClosing Balance {c}\n"
for s1, s2 in (('12-34-56', '40-12-34'), ('12 34 56', '40 12 34'), ('123456', '401234'), ('12-34-56', '401234')):
    for n1, n2 in (('Account Number: XXXX2211', ''), ('', 'Account Number: XXXX2211'), ('Account Number: XXXX2211', 'Account Number: XXXX2211'), ('Account Number: 55662211', '')):
        for form in ('Sort Code: {s}    {n}', 'Sort Code: {s}\n{n}', '{n}    Sort Code: {s}'):
            days(f'two branches {s1} {s2} {n1} {n2} {form!r}', [gb(form.format(s=s1, n=n1).strip(), '140.00', '16/03/2026', 'TRANSFER TO SAVER', '-120.00', '20.00'), gb(form.format(s=s2, n=n2).strip(), '20.00', '18/03/2026', 'SALARY DEPOSIT', '240.00', '260.00')], 'apart')
    days(f'one branch {s1}', [gb(f'Sort Code: {s1}    Account Number: 55662211', '140.00', '16/03/2026', 'TRANSFER TO SAVER', '-120.00', '20.00'), gb(f'Sort Code: {s1}    Account Number: 55662211', '20.00', '18/04/2026', 'SALARY DEPOSIT', '240.00', '260.00')], 'joined')

# 04 long account numbers beside a sort code
for no in ('12049876543219', '1204987654321', '120498765432', '1204987654', '120498765432198', '1204987654321987'):
    for code in ('03-05-19', '030519', '40-12-34'):
        for h in ('Account Number: {n}    Sort Code: {c}', 'Sort Code: {c}    Account Number: {n}', 'Account Number: {n}\nSort Code: {c}', 'Account Number         Sort Code\n{n}         {c}', 'Sort Code      Account Number\n{c}       {n}'):
            for cur in ('GHS', 'NGN'):
                either(f'long number {no} {code} {h!r} {cur}', one('Sable Bank\nCurrent Account\n' + h.format(n=no, c=code), '18/03/2026', cur), [-20.0], no[-4:], cur)

# 05, 14 what stands in another column is no part of the account number
for name, vals in (('Pg   Of', ('01   01', '02   03')), ('Page Of', ('01   01',)), ('Page', ('0001', '1', '1 of 2', '01')), ('BSB', ('062-123', '062 123', '062123')), ('Branch Code', ('0042', '4471')), ('Transit Number', ('10203', '10203-004')), ('Routing Number', ('053000219',)), ('Customer Number', ('77889900', '7788')), ('Statement No', ('0012', '12')), ('Sheet', ('004',)), ('Institution', ('004',)), ('Card Ending', ('3322',)), ('Credit Limit', ('5000',)), ('Reward Points', ('1234',)), ('Phone', ('0800 111 222',)), ('Postcode', ('2000',))):
    for v in vals:
        for w in (22, 24, 30):
            for h in (f"{'Current Account':<{w}}{name}\n{'Account 55662211':<{w}}{v}", f"{'Account':<{w}}{name}\n{'55662211':<{w}}{v}", f"{'Account Number':<{w}}{name}\n{'55662211':<{w}}{v}", f"{name:<{w}}Account Number\n{v:<{w}}55662211", f"{'Current Account':<{w}}{name}\n{'Account 5566 2211':<{w}}{v}", f"{'Current Account':<{w}}{name}\n{'Account No: 55662211':<{w}}{v}"):
                either(f'beside the account number {h!r}', one(h, '03/18/2026', 'USD'), [-20.0], '2211', 'USD')

# 06, 07, 15 names of accounts
T = {'MONEY MARKET SAVINGS ACCOUNT': 'MONEYMRKT', 'Money Market Savings Account': 'MONEYMRKT', 'High Yield Money Market Savings': 'MONEYMRKT', 'Savings Money Market Account': 'MONEYMRKT', 'MONEY MARKET ACCOUNT': 'MONEYMRKT', 'Premier Money Market': 'MONEYMRKT', 'Cash Saver Checking Account': 'CHECKING', 'Super Saver Checking': 'CHECKING', 'Saver Checking Account': 'CHECKING', 'Savers Club Checking Account': 'CHECKING', 'Smart Saver Current Account': 'CHECKING',
     'Cash Rewards Checking Account': 'CHECKING', 'Rewards Checking Account': 'CHECKING', 'Rewards Checking': 'CHECKING', 'Cashback Checking Account': 'CHECKING', 'Reward Current Account': 'CHECKING', 'Rewards Savings Account': 'SAVINGS', 'Student Checking Account': 'CHECKING', 'Business Checking Account': 'CHECKING', 'Interest Checking Account': 'CHECKING', 'Free Checking Account': 'CHECKING', 'Online Savings Account': 'SAVINGS', 'High Yield Savings Account': 'SAVINGS', 'Holiday Savings Account': 'SAVINGS', 'Direct Deposit Checking Account': 'CHECKING', 'Credit Builder Checking Account': 'CHECKING', 'Easy Saver Account': 'SAVINGS', 'Bonus Saver': 'SAVINGS', 'Checking Plus Account': 'CHECKING', 'Everyday Checking Account': 'CHECKING', 'Card Rewards Checking Account': 'CHECKING', 'Points Checking Account': 'CHECKING'}
for t, k in T.items():
    for h in (f'{t} 33445566', f'{t}\nAccount Number: 33445566', f'{t}: 33445566', f'{t}\n33445566', f'{t} Statement\nAccount Number: 33445566', f'{t} ending in 5566', f'{t} (33445566)'):
        KIND[f'{t}|{h!r}'] = one(h, '03/18/2026', 'USD'), {'5566': k}
    p = one(f'{t} 00005566', '03/16/2026', 'USD'); q = one(f'{t} 00001122', '04/16/2026', 'USD', '980.00', '960.00')
    days(f'one name, two numbers {t}', [p, q], 'apart')
    either(f'number under the name {t}', one(f'{t} 33445566', '03/18/2026', 'USD'), [-20.0], '5566', 'USD')

# 08 grouping in the rows, commas elsewhere
def zar(extra, v='1 235.00', o='2 500.00', c='1 265.00', above='', cur='ZAR', below='', b='', bh=''):
    return f"Current Account 33445566\nCurrency: {cur}\n{above}Opening Balance {o}\n" + dc('Date', 'Description', 'Debited', 'Credited', bh or None) + '\n' + dc('16/03/2026', 'BAY HOTEL', v, '', b or None) + '\n' + extra + f'Closing Balance {c}\n{below}'
IN = ' ' * 13
for e in ('Original amount JPY 10,300.00', 'USD 1,300.00 @ 18.05', 'Daily limit 8,500.00', 'Foreign amount 1,000,000.00 VND', 'Amount 65,00 EUR', 'Ref 12,34'):
    for kw in (dict(extra=IN + e + '\n'), dict(extra='', above=e + '\n'), dict(extra='', below=e + '\n')):
        for cur in ('ZAR', 'SEK', 'PLN'):
            for v, o, c, n in (('1 235.00', '2 500.00', '1 265.00', 1235.0), ('1 235.00', '2 235.00', '1 000.00', 1235.0), ('12 235.00', '22 500.00', '10 265.00', 12235.0), ('1 000.00', '2 000.00', '1 000.00', 1000.0)):
                either(f'commas elsewhere {e} {sorted(kw)[-1]} {cur} {v} {o}', zar(v=v, o=o, c=c, cur=cur, **{'extra': '', **kw}), [-n], '5566', cur)
                either(f'commas elsewhere, balance {e} {sorted(kw)[-1]} {cur} {v} {o}', zar(v=v, o=o, c=c, cur=cur, b=c, bh='Balance', **{'extra': '', **kw}), [-n], '5566', cur)

# 09, 10 a figure in pieces
for v, o, c in (('1  235{p}00', '2  500{p}00', '1  265{p}00'), ('1   235{p}00', '2   500{p}00', '1   265{p}00'), ('1 235{p}00', '2 500{p}00', '1 265{p}00'), ('1,235 {p}00', '2,500 {p}00', '1,265 {p}00'), ('1,235{p} 00', '2,500{p} 00', '1,265{p} 00'), ('1,235 {p} 00', '2,500 {p} 00', '1,265 {p} 00'), ('1 235 {p}00', '2 500 {p}00', '1 265 {p}00'), ('1, 235{p}00', '2, 500{p}00', '1, 265{p}00'), ('1 ,235{p}00', '2 ,500{p}00', '1 ,265{p}00'), ('1235  {p}00', '2500  {p}00', '1265  {p}00'), ('$ 1,235 {p}00', '$ 2,500 {p}00', '$ 1,265 {p}00'), ('1 235 00', '2 500 00', '1 265 00'), ('1,235 00', '2,500 00', '1,265 00')):
    for pt in '.·,' if ',' not in v else '.·':
        for cur in ('ZAR', 'USD'):
            f = lambda x: x.format(p=pt)
            for b, bh in (('', ''), (f(c), 'Balance')):
                either(f'in pieces {f(v)!r} {cur} {bh}', zar('', f(v), f(o), f(c), cur=cur, b=b, bh=bh), [-1235.0], '5566', cur)
for v, o, c, n in (('1,235 .25', '2,500 .75', '1,265 .50', -1235.25), ('235 .25', '2,500 .75', '2,265 .50', -235.25), ('35 .25', '500 .75', '465 .50', -35.25), ('5 .25', '500 .75', '495 .50', -5.25)):
    for cur in ('USD', 'GBP'):
        either(f'cents apart {v} {cur}', zar('', v, o, c, cur=cur).replace('16/03/2026', '03/16/2026' if cur == 'USD' else '16/03/2026'), [n], '5566', cur)
        either(f'cents apart, balances whole {v} {cur}', zar('', v, o.replace(' .', '.'), c.replace(' .', '.'), cur=cur), [n], '5566', cur)

# 11, 12, 13 rows without a day under a day, at the end of a table, over a page, in uneven parts, and beside a balance of nothing
def grouped(rows, o='500.00', c='585.00', brk=None, last=('03/18/2026', 'CASH DEPOSIT', '', '125.00', '585.00'), head=CH, bal=True, again=False):
    H = dc('Date', 'Description', 'Debited', 'Credited', 'Balance' if bal else None)
    R = [('03/16/2026', 'ATM CASH REF 551', '40.00', '', '460.00'), *rows, *([last] if last else [])]
    L = [dc(*(r if bal else r[:4])) for r in R]
    if brk is not None: L.insert(brk, '\f' + (H if again else '')); L = [x for x in L if x]
    return (f'{head}\nOpening Balance {o}\n{H}\n' + '\n'.join(L) + f'\nClosing Balance {c}\n').replace('\f\n', '\f')
for nm in ('NEW BALANCE', 'TOTAL 6023', 'TOTAL', 'OPENING BALANCE', 'SUBTOTAL FOODS', 'BALANCE FORWARD', '---', '', 'PAGE 2 BOOKS', 'DAILY BALANCE CAFE', 'TOTAL WINE', 'HOTEL FERN'):
    for bal in (True, False):
        for back in (nm, nm + ' REFUND'):
            pair = [('', nm, '20.00', '', '440.00'), ('', back, '', '20.00', '460.00')]
            uneven = [('', nm, '20.00', '', '440.00'), ('', back, '', '12.00', '452.00'), ('', back, '', '8.00', '460.00')]
            whole = [('', nm, '460.00', '', '0.00'), ('', back, '', '460.00', '460.00')]
            three = [('', nm, '20.00', '', '440.00'), ('', nm + ' B', '30.00', '', '410.00'), ('', back, '', '50.00', '460.00')]
            for tag, rows, vs in (('pair', pair, [-20.0, 20.0]), ('uneven', uneven, [-20.0, 12.0, 8.0]), ('whole', whole, [-460.0, 460.0]), ('three', three, [-20.0, -30.0, 50.0])):
                either(f'no day, last {tag} {nm}|{back} {bal}', grouped(rows, c='460.00', last=None, bal=bal), [-40.0, *vs], '5566', 'USD')
                either(f'no day, middle {tag} {nm}|{back} {bal}', grouped(rows, bal=bal), [-40.0, *vs, 125.0], '5566', 'USD')
                for brk in range(1, len(rows) + 2):
                    for again in (False, True):
                        either(f'no day, over a page {tag} {brk} {again} {nm}|{back} {bal}', grouped(rows, brk=brk, bal=bal, again=again), [-40.0, *vs, 125.0], '5566', 'USD')
for foot in ('TOTAL                                              40.00      125.00', 'Totals                                             40.00      125.00', 'Total for the period                               40.00      125.00', 'Closing totals                                     40.00      125.00          585.00'):
    plain(f'a real total {foot[:12]}', f'{CH}\nOpening Balance 500.00\n' + dc('Date', 'Description', 'Debited', 'Credited', 'Balance') + '\n' + dc('03/16/2026', 'ATM CASH REF 551', '40.00', '', '460.00') + '\n' + dc('03/18/2026', 'CASH DEPOSIT', '', '125.00', '585.00') + f'\n{foot}\nClosing Balance 585.00\n', [-40.0, 125.0], '5566', 'USD')

# 16 the statement's own words for its money outweigh the country of its IBAN
WHO = {'GB': 'Northmoor Bank\nCurrent Account 55662211\nIBAN GB18DEMO60061655662211', 'DE': 'Northmoor Bank\nCurrent Account 55662211\nIBAN DE18100616225566221100', 'sort': 'Northmoor Bank\nCurrent Account 55662211\nSort Code 12-34-56', 'routing': 'Northmoor Bank\nChecking Account 55662211\nRouting Number 111110332', 'bsb': 'Northmoor Bank\nCurrent Account 55662211\nBSB 062-123'}
for who, h in WHO.items():
    for s, cur in (('RMB', 'CNY'), ('Renminbi', 'CNY'), ('Chinese Yuan', 'CNY'), ('CNY', 'CNY'), ('Brazilian Real', 'BRL'), ('Brazilian Reais', 'BRL'), ('R$', 'BRL'), ('SG $', 'SGD'), ('SG$', 'SGD'), ('S$', 'SGD'), ('HK $', 'HKD'), ('NZ $', 'NZD'), ('NT$', 'TWD'), ('Taiwan Dollars', 'TWD'), ('Korean Won', 'KRW'), ('UAE Dirham', 'AED'), ('Dhs', 'AED'), ('Saudi Riyal', 'SAR'), ('Turkish Lira', 'TRY'), ('Thai Baht', 'THB'), ('Philippine Peso', 'PHP'), ('Nigerian Naira', 'NGN'), ('Kenyan Shillings', 'KES'), ('KSh', 'KES'), ('Israeli Shekel', 'ILS'), ('Czech Koruna', 'CZK'), ('Hungarian Forint', 'HUF'), ('Ghana Cedis', 'GHS'), ('Pakistani Rupees', 'PKR'), ('Malaysian Ringgit', 'MYR'), ('RM', 'MYR'), ('Indonesian Rupiah', 'IDR'), ('Russian Roubles', 'RUB'), ('Icelandic Krona', 'ISK'), ('Norwegian Kroner', 'NOK'), ('Egyptian Pounds', 'EGP'), ('Lebanese Pounds', 'LBP'), ('Jamaican Dollars', 'JMD'), ('J$', 'JMD'), ('TT$', 'TTD'), ('Bermudian Dollars', 'BMD'), ('Kuwaiti Dinar', 'KWD'), ('Vietnamese Dong', 'VND'), ('Peruvian Soles', 'PEN'), ('Colombian Pesos', 'COP'), ('Fijian Dollars', 'FJD'), ('XCD', 'XCD'), ('Zedonian Crowns', None)):
        for say, col in (('All amounts in {}\n', 'Amount'), ('Currency: {}\n', 'Amount'), ('', 'Amount ({})'), ('Amounts shown in {}\n', 'Amount'), ('Account currency {}\n', 'Amount'), ('(All figures are in {})\n', 'Amount'), ('Statement currency: {}\n', 'Amount'), ('Denominated in {}\n', 'Amount')):
            t = f"{h}\n{say.format(s)}Opening Balance 1000.00\n{'Date':<16}{'Description':<25}{col.format(s)}\n{'17/03/2026':<16}{'GARDEN CENTRE':<25}-15.00\nClosing Balance 985.00\n"
            either(f'own words for the money {who} {say.format(s)!r} {col.format(s)}', t, [-15.0], '2211', cur or 'none we know')
for who, h in WHO.items():
    if who in ('GB', 'DE'):
        cur = {'GB': 'GBP', 'DE': 'EUR'}[who]
        plain(f'the usual one {who}', f"{h}\nAll amounts in {cur}\nOpening Balance 1000.00\n{'Date':<16}{'Description':<25}Amount\n{'17/03/2026':<16}{'GARDEN CENTRE':<25}-15.00\nClosing Balance 985.00\n", [-15.0], '2211', cur)

# 17 a day above its row, beside a number, whatever the headings are called and wherever the page breaks
for h1 in ('Txn Date', 'Date', 'Transaction Date', 'Posted', 'Booked', 'Day', 'Value Date', 'Post Dt', ''):
    for h2 in ('Reference', 'Cheque', 'Account', 'Serial'):
        for n1, n2 in (('12345', '12345678'), ('12345678', '12345'), ('12345678', '87654321'), ('1234567', '12345678')):
            for br in ('', '\f', '\fAccount transactions (continued)\n', '\fPage 2 of 2\n', '\fSort Code 40-12-34   Account Number 55667788\n'):
                H = f"{h1:<14}{h2:<15}{'Description':<23}Amount\n"
                days(f'day above {h1}|{h2}|{n1}|{n2}|{br!r}', f"Current Account (GBP)\nMarch 2026 Statement\nOpening Balance 1000.00\n{H}14-03-26      {n1}\n{'':<29}{'LAKE FARM':<23}-20.00\n{br}16-03-26      {n2}\n{'':<29}{'FERN GATE':<23}-30.00\nClosing Balance 950.00\n", ('2026-03-14', '2026-03-16'))

# 18 days without a year lie inside the year the statement covers
for head, end in (('Annual Statement for year ending 31 March 2025', '31 Mar'), ('Year to 31 March 2025', '31 Mar'), ('Statement for the 12 months to 31 March 2025', '31 Mar'), ('For the year ended 31 March 2025', '31 Mar'), ('Annual Statement 1 April 2024 to 31 March 2025', '31 Mar'), ('Annual statement as at 31 March 2025', '31 Mar'), ('Year ending 31/03/2025', '31 Mar'), ('Tax year ending 5 April 2025', '31 Mar'), ('Twelve months ending 31 March 2025', '31 Mar'), ('Period ending 31 March 2025', '31 Mar'), ('Statement date 31 March 2025', '31 Mar'), ('Statement to 31 March 2025', '31 Mar')):
    for d1, w1 in (('14 Apr', '2024-04-14'), ('7 Apr', '2024-04-07'), ('20 May', '2024-05-20'), ('2 Aug', '2024-08-02'), ('1 Dec', '2024-12-01')):
        for d in (d1, d1.split()[1] + ' ' + d1.split()[0]):
            days(f'inside the year {head} {d}', f"Savings Account 12345678 (GBP)\n{head}\nOpening Balance 1000.00\n{'Date':<18}{'Description':<33}Amount\n{d:<18}{'TRANSFER IN':<33} 50.00\n{end:<18}{'INTEREST PAID':<33} 20.00\nClosing Balance 1070.00\n", (w1, '2025-03-31'))

# 19 months as headings, the year first or last, in any style
for ms in (('2024-01', '2024-12', '2025-01'), ('2024/01', '2024/12', '2025/01'), ('2024.01', '2024.12', '2025.01'), ('01-2024', '12-2024', '01-2025'), ('01.2024', '12.2024', '01.2025'), ('2024 January', '2024 December', '2025 January'), ('2024 Jan', '2024 Dec', '2025 Jan'), ("Jan '24", "Dec '24", "Jan '25"), ('Jan-24', 'Dec-24', 'Jan-25'), ('January, 2024', 'December, 2024', 'January, 2025'), ('2024', '2024', '2025'), ('Month 01/2024', 'Month 12/2024', 'Month 01/2025'), ('202401', '202412', '202501'), ('Period 2024-01', 'Period 2024-12', 'Period 2025-01'), ('2024-01:', '2024-12:', '2025-01:'), ('2024-01 (1 item)', '2024-12 (1 item)', '2025-01 (1 item)'), ('== 2024-01 ==', '== 2024-12 ==', '== 2025-01 =='), ('2024-Jan', '2024-Dec', '2025-Jan'), ('Year 2024', 'Year 2024', 'Year 2025')):
    for hd in (True, False):
        for d in ('14 Jan|14 Dec', '14/01|14/12', 'Jan 14|Dec 14'):
            a, b = d.split('|')
            H = f"{'Date':<18}{'Description':<33}Amount\n"
            t = 'Current Account 12345678 (GBP)\nStatement date: 31 January 2025\nOpening Balance 1000.00\n' + ('' if hd else H) + ''.join(f"{m}\n{H if hd else ''}{x:<18}{s:<33}-{v}.00\n" for m, x, s, v in ((ms[0], a, 'GAS STATION', 10), (ms[1], b, 'SUGAR PINE', 20), (ms[2], a, 'BAY HOTEL', 30))) + 'Closing Balance 940.00\n'
            days(f'months as headings {ms[0]} {hd} {d}', t, ('2024-01-14', '2024-12-14', '2025-01-14'))

# 20 the day of the purchase over a page, or written another way
for lab in ('Transaction Date: 14/03/2025', 'Transaction Date: 14th March 2025', 'Transaction Date: March 14th 2025', 'Transaction Date: March 14th, 2025', 'Transaction Date: the 14th of March 2025', 'Transaction Date: 14 of March 2025', "Transaction Date: 14 Mar '25", 'Transaction Date: 14-MAR-2025', 'Transaction Date: 14MAR2025', 'Transaction Date: 20250314', 'Transaction Date: 14.03.25', 'Transaction Date: 2025-03-14', 'Transaction Date: 2025-03-14T10:22', 'Transaction Date: Fri 14th Mar', 'Transaction Date: 4 days earlier', 'Trans Dt 14/03/2025', 'Tran. date: 14/03/2025', 'Txn date 14/03/2025', 'Date of purchase 14th March 2025', 'Purchase made on 14 March 2025', 'Transacted 14/03/2025', 'Used on 14/03/2025'):
    for br in ('', '\f', '\fTransactions continued\n', '\fPage 2 of 2\nTransactions continued\n'):
        for h in ('Date Posted', 'Posting Date', 'Post Date', 'Posted On'):
            either(f'purchase day {lab!r} {br!r} {h}', f"Credit Card Account 12345678 (GBP)\nPrevious Balance 500.00\nPayment Due Date 12 April 2025\n{h:<18}{'Description':<41}Amount\n{'18/03/2025':<18}{'BAY HOTEL':<41}20.00\n{br}{'':<18}{lab}\nNew Balance 520.00\n", [-20.0], '5678', 'GBP', '2025-03-14')

# 21, 22, 23 a column that tells rows apart beside words about payments that aren't final
SW = (24, 18, 13, 21)
def col3(h, a, b, end, tot='', w=SW, bal='Balance'):
    f = lambda d, t, x, m, y: f'{d:<14}{t:<24}{x:<18}{m:<15}{y:>9}'
    return f'{CH}\nOpening Balance 500.00\n' + f('Date', 'Description', h, 'Amount', bal) + '\n' + f('03/16/2026', 'ATM WITHDRAWAL', a, '-40.00', '460.00') + '\n' + f('03/17/2026', 'RED HOTEL', b, '-70.00', '390.00') + f'\n{tot}{end}\n'
for h in ('Post Dt', 'Posting Dt', 'Settlement Dt', 'Post', 'Post Date', 'Settle Date', 'Book Date', 'Eff. Date', 'Processed On', 'Completed', 'Value', 'Date 2', 'Cleared Date', 'Entry Date', 'Pstd', 'Ledger Date'):
    for d in ('03/16/2026', '03/16', '16 Mar'):
        for end in ('Entries without a post date are pending.', 'A blank posting date indicates a pending authorization.', 'Entries with no settlement date are pending.', 'Transactions with no post date are pending.', 'Pending items show no date here.', 'Items not yet posted are left blank.', 'No date: awaiting settlement.', 'Authorizations have no date in this column.', 'Provisional entries are undated.'):
            for tot in ('', 'Closing Balance 390.00\n'):
                ask(f'blank day {h} {d} {end[:30]} {bool(tot)}', col3(h, d, '', end, tot))
for h, a, b, end in (('Hold Amount', '', '70.00', 'A hold is an authorization only.'), ('Hold', '', '70.00', 'Holds are released when the merchant settles.'), ('Hold', '', 'H', 'H = hold'), ('Hold', '', 'Y', ''), ('Authorized', '', '70.00', 'Authorized amounts have not posted.'), ('Clearing', 'Y', 'N', 'Only payments marked Y have posted.'), ('Clearing', 'Y', 'N', 'N = not yet posted'), ('Processing', 'N', 'Y', 'Y indicates the payment is still in process.'), ('Processing', '', 'Y', ''), ('In Process', '', 'X', ''), ('Final', 'Y', 'N', ''), ('Final?', 'Yes', 'No', ''), ('Prov.', '', 'P', 'P = provisional'), ('Flag', '', 'P', 'P = pending'), ('Code', '01', '09', '09 = authorization, not posted'), ('Type', 'D', 'M', 'M: memo post, pending'), ('Ind', '', '*', '* pending'), ('Stage', '3', '1', 'Stage 3 is final. Stage 1 is awaiting the merchant.'), ('Note', '', 'a', 'a Not yet posted to your account'),
                     ('Posted', '1', '2', '1 = Posted, 2 = Pending'), ('Posted', '1', '3', '1 = Posted, 3 = Reserved'), ('Posted', 'A', 'B', 'A = Posted, B = Pending'), ('Status', 'Posted', 'Cleared', 'Cleared means the merchant has approved the amount. It is not yet posted.'), ('Status', 'Posted', 'Cleared', 'Cleared items are waiting to post.'), ('Status', 'Posted', 'Completed', 'Completed payments may still change until posted.'), ('Status', 'Booked', 'Settled', 'Settled: sent to the merchant, not booked yet.'), ('Status', 'Posted', 'Cleared', 'Only Posted items are final.'), ('Status', 'Posted', 'Paid', 'Paid means we sent it. It has yet to post.'), ('Status', '1', '2', '2 is pending'), ('Status', '10', '20', '20 = pending')):
    for tot in ('', 'Closing Balance 390.00\n'):
        ask(f'told apart {h} {a}|{b} {end[:40]} {bool(tot)}', col3(h, a, b, end, tot))
        ask(f'told apart, two pages {h} {a}|{b} {end[:40]} {bool(tot)}', two_parts(h, a, b, tot + end, '\f', True, 'Balance'))
# N1 only posted ones, whatever word each carries
import itertools
for a, b in itertools.permutations(('Posted', 'Settled', 'Completed', 'Processed', 'Cleared', 'Booked', 'SETTLED', 'Complete', 'Paid'), 2):
    for say in ('Posted transactions only', 'Only posted transactions are shown.', 'All transactions listed have posted.'):
        for h in ('Status', 'State'):
            plain(f'posted only {a} {b} {say} {h}', col3(h, a, b, '', 'Closing Balance 390.00\n').replace('Date  ', say + '\nDate  ', 1), [-40.0, -70.0], '5566', 'USD')
for h, a, b in (('Type', 'ATM', 'POS'), ('Code', 'W1', 'P2'), ('Branch', '0042', ''), ('Category', 'Cash', 'Travel'), ('Card', '3322', ''), ('Type', 'DD', 'BP')):
    for end in ('', 'Thank you for banking with us.', 'Call us on 0800 111 222.'):
        plain(f'an ordinary column {h} {end}', col3(h, a, b, end, 'Closing Balance 390.00\n'), [-40.0, -70.0], '5566', 'USD')

# 24, 25, 26 one payment in two reports: its check number, a short number, or a number named only in the heading
def rp(k, h, o, rows, c, w=13, bal=True, side='r'):
    f = lambda d, t, i, a, b: f'{d:<18}{t:<28}' + (f'{i:>{w}}' if side == 'r' else f'  {i:<{w}}') + f'{a:>13}' + (f'{b:>13}' if bal else '')
    return f'Checking Account 74219019{US}\nOpening Balance {o}\n' + f(k, 'Description', h, 'Amount', 'Balance') + '\n' + '\n'.join(f(*r) for r in rows) + f'\nClosing Balance {c}\n'
for h, i, w1, w2 in (('Check No.', '4271', 'CHECK PAID', 'CHECK PAID'), ('Check #', '4271', 'CHECK', 'CHECK 4271'), ('Cheque No', '104271', 'CHEQUE', 'CHEQUE'), ('Check Number', '101', 'CHECK PAID', 'CHECK PAID'), ('Transaction ID', 'BZQ98', 'SOUND MOTEL', 'SOUND MOTEL'), ('Txn ID', '0143', 'SOUND MOTEL', 'SOUND MOTEL'), ('Transaction ID', 'BZQ98', 'SOUND MOTEL', 'SM LODGING'), ('Reference', 'WLMR', 'SOUND MOTEL', 'SOUND MOTEL'), ('Reference No.', '88123', 'SOUND MOTEL', 'SOUND MOTEL'), ('Trace No', '5512', 'SOUND MOTEL', 'SOUND MOTEL'), ('Confirmation', 'KJ7', 'SOUND MOTEL', 'SOUND MOTEL'), ('Tran ID', '7F', 'SOUND MOTEL', 'SOUND MOTEL')):
    for k1, k2 in (('Date', 'Date'), ('Transaction Date', 'Posting Date')):
        for d2 in ('03/15/2026', '03/20/2026', '03/26/2026') + (('04/20/2026',) if 'eck' in h or 'heq' in h or 'ID' in h else ()):
            for bal in (True, False):
                for side in 'rl':
                    ask(f'named in the heading {h} {i} {w2} {k1} {d2} {bal} {side}', rp(k1, h, '1000.00', [('03/12/2026', 'FRESH PRODUCE', '', '-14.00', '986.00'), ('03/14/2026', w1, i, '-100.00', '886.00')], '886.00', bal=bal, side=side), rp(k2, h, '986.00', [(d2, w2, i, '-100.00', '886.00'), ('04/28/2026', 'HILL BOOKS', '', '-30.00', '856.00')], '856.00', bal=bal, side=side))
for idt, idt2 in (('CHECK NO 4271', 'CHECK NO 4271'), ('CHECK 4271', 'CHECK 4271'), ('CHECK #4271', 'CHECK NO 4271'), ('CHEQUE 104271', 'CHEQUE 104271'), ('CHK 4271', 'CHECK 4271'), ('TXN ID WLMR', 'TXN ID WLMR'), ('TXN ID K6REPY', 'K6REPY'), ('K6REPY', 'TXN ID K6REPY'), ('TXN ID K6R', 'TXN ID K6R'), ('TRANSACTION ID 0143', 'TRANSACTION ID 0143'), ('TXN ID 53784521', 'TXN ID 53784521'), ('TXN 53784521', 'TXN ID 53784521'), ('CONF K6REPY', 'CONFIRMATION K6REPY')):
    for w1, w2 in (('BAY HOTEL', 'BAY HOTEL'), ('BAY HOTEL', 'WATERFRONT SUITES')):
        for d2 in ('03/15/2026', '03/16/2026', '04/04/2026', '04/05/2026', '04/14/2026', '05/20/2026'):
            for k1, k2 in (('Date', 'Date'), ('Transaction Date', 'Posting Date')):
                if d2 > '04/04/2026' and 'ID' not in idt + idt2 and 'CH' not in idt: continue
                ask(f'number in the words {idt}|{idt2} {w2} {d2} {k1}', rep(k1, '1000.00', [('03/12/2026', 'BLUE CAFE', '-14.00'), ('03/14/2026', f'{w1} {idt}', '-100.00')], '886.00'), rep(k2, '986.00', [(d2, f'{w2} {idt2}', '-100.00'), ('05/27/2026', 'DEPOSIT ATM', '70.00')], '956.00'))
# N2 what a person writes after REF comes back, week after week
for w in ('CITY BUS REF TRAVEL', 'SCHOOL LUNCH REF CHILD', 'STORE TRANS TYPE ATM', 'TRANSFER REF RENT', 'PIANO REF LESSONS', 'TRANSFER REF POCKET MONEY', 'GYM REF 4417', 'CLEANER REFERENCE HOUSE', 'TRANSFER TO REF SAVINGS', 'MARKET STALL REF FOOD', 'PAYMENT REF THANKS'):
    for d1, d2, d3 in (('03/16/2026', '03/23/2026', '03/25/2026'), ('03/09/2026', '03/23/2026', '03/25/2026'), ('03/16/2026', '04/16/2026', '04/18/2026')):
        days(f'comes back {w} {d1} {d2}', [rep('Date', '1000.00', [('02/27/2026', 'PAYROLL', '100.00'), (d1, w, '-10.00')], '1090.00'), rep('Date', '1090.00', [(d2, w, '-10.00'), (d3, 'FERN HOTEL', '-30.00')], '1050.00')], 'joined')
for n1, n2 in (('4271', '4272'), ('101', '110')):
    days(f'two checks {n1} {n2}', [rep('Date', '1000.00', [('03/12/2026', 'BLUE CAFE', '-14.00'), ('03/14/2026', f'CHECK {n1}', '-100.00')], '886.00'), rep('Date', '886.00', [('03/20/2026', f'CHECK {n2}', '-100.00'), ('03/28/2026', 'HILL BOOKS', '-30.00')], '756.00')], 'joined')

# 27 rows that come again inside one file
RW = lambda d, t, a, b: f'{d:<15}{t:<50}{a:>7}{b:>13}'
def again(a1, b1, a2, b2, glue, head=True, top='', bal=True):
    R = (lambda *x: RW(*x)) if bal else (lambda d, t, a, b: RW(d, t, a, '').rstrip())
    h = R('Date', 'Description', ' Amount', 'Balance') + '\n'
    return f'Checking Account 99554433{US}\nOpening Balance 1000.00\n{h}' + '\n'.join((R('03/14/2026', 'WILLOW MARKET', '-40.00', '960.00'), R('03/16/2026', a1, '-70.00', '890.00'), R('03/16/2026', b1, '70.00', '960.00'))) + f'\n{glue}{top}' + (h if head else '') + '\n'.join((R('03/16/2026', a2, '-70.00', '890.00'), R('03/16/2026', b2, '70.00', '960.00'), R('03/18/2026', 'PAYROLL DEPOSIT', '120.00', '1080.00'))) + '\nClosing Balance 1080.00\n'
A, B = 'HOTEL FERN TXN ID 742919618', 'HOTEL FERN REFUND TXN ID 742919780'
for a2, b2 in ((A, B), ('HOTEL FERN NYC TXN ID 742919618', 'HOTEL FERN NYC REFUND TXN ID 742919780'), ('HOTEL FERN REF 742919618', 'HOTEL FERN REFUND REF 742919780'), ('HF LODGING 742919618', 'HF LODGING CREDIT 742919780'), ('HOTEL FERN #742919618', 'HOTEL FERN REFUND #742919780')):
    for glue, head, top in (('\f', True, ''), ('\f', False, ''), ('', True, ''), ('', False, ''), ('\f', True, 'Previous 2 transactions\n'), ('', True, 'Previous 2 transactions\n'), ('\f', True, 'Checking Account 99554433\n')):
        for bal in (True, False):
            ask(f'again in the file {a2} {glue!r} {head} {top!r} {bal}', again(A, B, a2, b2, glue, head, top, bal))
for c1, c2 in (('CHECK 4271', 'CHECK 4271'), ('CHECK NO 4271', 'CHECK #4271')):
    for glue in ('\f', ''):
        ask(f'one check twice {c1} {c2} {glue!r}', again(c1, c1 + ' RETURNED', c2, c2 + ' RETURNED', glue))
for a, b in (('BUS FARE', 'BUS FARE REFUND'), ('COFFEE CART', 'COFFEE CART REFUND')):          # nothing says these are the same: two fares on one day are common
    either(f'alike without a number {a}', again(a, b, a, b, '', False), [-40.0, -70.0, 70.0, -70.0, 70.0, 120.0], '4433', 'USD')


if __name__ == '__main__':
    import sys
    m = 0
    for name, (text, want) in KIND.items():
        if not kinds(text, want):
            m += 1; print('WRONG | kind', name)
    print(f'{len(KIND) - m} of {len(KIND)} kinds of account right')
    try:
        judge('fourteenth review')
    except SystemExit as e:
        sys.exit(e.code or bool(m))
