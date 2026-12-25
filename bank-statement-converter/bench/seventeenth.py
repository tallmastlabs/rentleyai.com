"""Grok's check of 25 December 2026 and the relatives of its five findings. Usage: python3 seventeenth.py. Exit code 1 when one fails."""
import typed
from answers import play
from seventh import outcome, export

n, fails = 0, []


def expect(name, ok, *more):
    global n
    n += 1
    if not ok:
        fails.append(name); print('WRONG', name, *more)


def text(rows, over='', first='Checking Account 12345678 (USD)'):
    end = 1000 - 10 * len(rows)
    return '\n'.join([first, 'Opening Balance 1000.00'] + ([over] if over else []) + [f"{'Date':<18}{'Description':<33}Amount"] +
                     [f'{d:<18}{w:<33}-10.00' for d, w in rows] + [f'Closing Balance {end}.00'])


NAMES = ['ALPHA CAFE', 'BETA MARKET', 'GAMMA SHOP', 'DELTA FUEL']
run = lambda days: list(zip(days, NAMES))


def said(name, s, true, year, typed_=None, asks=False):
    """The year is answered truthfully: the right dates come out, or a question stays open."""
    pages, r = typed.read(s)
    got = play(pages, r, {NAMES[0]: year}, (), **({'typed': typed_} if typed_ else {}))
    days = [t['date'] for t in got['r']['transactions']]
    expect(name, days == true or got['open'], days, got['open'], got['log'])
    return days


# 1A: a long gap inside one year is no New Year; a short one over December is
for days, true in ((['15 Jan', '15 Aug'], ['-01-15', '-08-15']), (['10 Feb', '28 Sep', '30 Sep'], ['-02-10', '-09-28', '-09-30']),
                   (['5 Mar', '6 Nov'], ['-03-05', '-11-06']), (['20 Aug', '2 Jan'], ['-08-20', '-01-02']), (['3 Jan', '9 Jul', '20 Dec'], ['-01-03', '-07-09', '-12-20'])):
    for y in ('2024', '2025', '2026'):
        said(f'gap {days} {y}', text(run(days)), [y + d for d in true], y)
for y in (2024, 2025):
    said(f'new year {y}', text(run(['28 Dec', '30 Dec', '3 Jan'])), [f'{y}-12-28', f'{y}-12-30', f'{y + 1}-01-03'], str(y))
    said(f'new year backwards {y}', text(run(['3 Jan', '30 Dec', '28 Dec'])), [f'{y}-01-03', f'{y - 1}-12-30', f'{y - 1}-12-28'], str(y))

# 2: a month and year in any other line is no heading of the rows
for word in ('Promo ends', 'Offer valid until', 'APR ends', 'Card expires', 'Next statement', 'Payment due', 'Account opened', 'Rate fixed until', 'Member since', 'Printed', 'Interest rate from', 'Form'):
    for when in ('March 2025', '03/2025', 'Mar 2025', '03/2026', 'March 2026'):
        s = text(run(['14 Mar', '20 Mar']), f'{word} {when}')
        fs, ds, asked = outcome([s])
        expect(f'{word} {when}: asks', asked, [t['date'] for t in fs[0]['r']['transactions']])
        said(f'{word} {when}: answer', s, ['2024-03-14', '2024-03-20'], '2024')
# but a real one is, and needs no question
for top in ('March 2025', '03/2025', '2025-03', 'Transactions March 2025', 'March 2025 activity'):
    fs, ds, asked = outcome([text(run(['14 Mar', '20 Mar']), top)])
    expect(f'heading {top}', [t['date'] for t in fs[0]['r']['transactions']] == ['2025-03-14', '2025-03-20'], ds)

# 4B: longer bank numbers in groups
for a, b in (('02-10-00-021', '02-10-00-089'), ('12 34 56 789', '12 34 56 999'), ('12-34-56-01', '12-34-56-99'), ('021 000 021', '021 000 089'), ('021-000-021', '021-000-089'),
             ('0210-0002-1', '0210-0008-9'), ('021000021', '021000089'), ('12-34-56', '12-34-57')):
    for label in ('Routing Number:', 'Sort Code:', 'Transit Number'):
        for same in (False, True):
            page = lambda code, no, d, what, o, c: f"""Checking Account
{label} {code}
Account Number: {no}
Currency: USD
Opening Balance {o}.00
Date               Description                               Amount
{d}         {what}                             -20.00
Closing Balance {c}.00"""
            fs, ds, asked = outcome([page(a, '55662211', '18/03/2026', 'TULSE BAKERY ', 120, 100), page(a if same else b, 'XXXX2211', '15/04/2026', 'DOVE SUPPLIES', 100, 80)])
            files = export.import_files([(f['name'], f['r']) for f in fs], 'ofx')
            expect(f'{label} {a} {b} {same}', len(files) == (1 if same else 2) or asked, [f['r']['summary'].get('bankNo') for f in fs], len(files))

# twelve statements that Gemini wrote to break the converter: right, asked about, or no rows at all (the serial numbers of the eleventh)
import json, os
RIGHT = {4: [('2024-12-29', -16.4), ('2024-12-31', -43.6), ('2025-01-03', 2400), ('2025-01-09', -165)], 5: [('2025-11-03', 2100), ('2025-11-07', -500), ('2025-11-07', 500), ('2025-11-30', 14.2)],
         11: [('2025-11-03', 20000), ('2025-11-10', -14500), ('2025-11-18', 110000)]}
for i, s in enumerate(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'seventeenth.json'), encoding='utf8')), 1):
    fs, ds, asked = outcome([s])
    got = [(t['date'], t['amount']) for t in fs[0]['r']['transactions']]
    expect(f'Gemini {i}', asked or got == RIGHT.get(i) or not got, got)

print(f'{n - len(fails)} of {n} cases of the one check right')
if __name__ == '__main__':
    raise SystemExit(bool(fails))
