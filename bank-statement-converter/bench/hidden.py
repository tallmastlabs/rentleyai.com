"""Two transactions that cancel each other leave every printed balance right, so no sum shows when the pair is lost, added or doubled.
This prints such a pair in many ways among ordinary rows. Each statement must come out right, or stop. Usage: python3 hidden.py [-v]"""
import collections, itertools, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import typed
from typed import b, proof

HEADS = {'bank': ['Everyday Checking Account', 'Statement period 03/01/2026 - 03/31/2026', 'Opening Balance 1,000.00'], 'card': ['Credit Card Statement', 'Statement period 03/01/2026 - 03/31/2026', 'Previous Balance 1,000.00']}
DATES = {'as the others': '{m:02}/{d:02}/2026', 'no year': '{m:02}/{d:02}', 'iso': '2026-{m:02}-{d:02}', 'words': 'Mar {d}, 2026', 'day first in words': '{d} Mar 2026', 'words, no year': 'Mar {d}', 'dots': '{d:02}.{m:02}.2026', 'ordinal': 'Mar {d}th', 'weekday': 'Mon {m:02}/{d:02}', 'only a day': '{d}', 'none': '', 'two digits': '{m:02}/{d:02}/26', 'dashes': '{m:02}-{d:02}-2026', 'year first': '2026 Mar {d}', 'a star': '*{m:02}/{d:02}/2026', 'no zeros': '{m}/{d}/2026', 'glued': '{d:02}MAR26'}
AMOUNTS = {'as the others': ('-80.00', '80.00'), 'plus': ('-80.00', '+80.00'), 'dollar': ('-$80.00', '$80.00'), 'dollar in front': ('$-80.00', '$80.00'), 'dollar apart': ('- $ 80.00', '$ 80.00'), 'brackets': ('(80.00)', '80.00'), 'behind': ('80.00-', '80.00'), 'behind apart': ('80.00 -', '80.00'), 'CR DR': ('80.00 DR', '80.00 CR'),
           'whole': ('-80', '80'), 'whole dollars': ('-$80', '$80'), 'one decimal': ('-80.0', '80.0'), 'comma': ('-80,00', '80,00'), 'code': ('-80.00 USD', '80.00 USD'), 'code in front': ('USD -80.00', 'USD 80.00'), 'long minus': ('−80.00', '80.00'), 'dash': ('–80.00', '80.00'), 'thousands apart': ('-1 080.00', '1 080.00'), 'no comma': ('-1080.00', '1080.00'),
           'apostrophe': ("-1'080.00", "1'080.00"), 'star': ('-80.00*', '80.00*'), 'cents only': ('-.80', '.80'), 'three decimals': ('-80.000', '80.000'), 'spelled': ('80.00 debit', '80.00 credit')}
PLACES = ('first', 'middle', 'last')
NAMES = (('LAGOON HOTEL', 'LAGOON HOTEL REVERSAL'), ('ATM WITHDRAWAL', 'ATM WITHDRAWAL REVERSED'))


def line(date, text, amount):
    return f'{date:<14}{text:<38}{amount:>14}'


def statement(kind, date, amount, place, name):
    dash = lambda m: ('' if kind == 'bank' else '-') if m > 0 else '-' if kind == 'bank' else ''
    plain = [(4, 'RIVER CAFE', -25.47), (12, 'BARN GROCER', -36.1), (20, 'ORIEL MARKET', -12.25)]
    rows = [(line(f'03/{d:02}/2026', t, f'{dash(a)}{abs(a):.2f}'), (f'2026-03-{d:02}', t, a)) for d, t, a in plain]
    k = PLACES.index(place) * 3 // 2
    size = float(''.join(c for c in AMOUNTS[amount][1].replace(',00', '.00') if c in '0123456789.') or 0)
    day = (2, 8, 25)[PLACES.index(place)]
    neg, pos = AMOUNTS[amount]
    if kind == 'card':
        neg, pos = pos, neg
    if amount == 'CR DR' or amount == 'spelled':
        neg, pos = AMOUNTS[amount]
    shown = lambda d: '2026-03-%02d' % (d if DATES[date] else ([4, 12, 20][k - 1] if k else 0))        # a row without a date has the date above it
    pair = [(line(DATES[date].format(d=day, m=3), name[0], neg), (shown(day), name[0], -size)), (line(DATES[date].format(d=day + 1, m=3), name[1], pos), (shown(day + 1), name[1], size))]
    rows[k:k] = pair
    end = 926.18 if kind == 'bank' else 1073.82
    text = '\n'.join(HEADS[kind] + [line('Date', 'Description', 'Amount')] + [r[0] for r in rows] + [('Closing Balance' if kind == 'bank' else 'New Balance') + f' {end:,.2f}'])
    return text, [r[1] for r in rows]


def judge(text, rows):
    pages, r = typed.read(text)
    if r['summary'].get('cardOrBank') == 'ask':
        return 'stop', []
    doubts = proof.check(pages, r)['doubts']
    got = sorted((t['date'], t['amount']) for t in r['transactions'] if not t.get('pending'))
    return ('stop' if doubts else 'right' if got == sorted((d, a) for d, _, a in rows) else 'WRONG'), [(t['date'], t['description'], t['amount']) for t in r['transactions']]


if __name__ == '__main__':
    n, bad = collections.Counter(), collections.defaultdict(list)
    for kind, date, amount, place, name in itertools.product(HEADS, DATES, AMOUNTS, PLACES, NAMES):
        text, rows = statement(kind, date, amount, place, name)
        k, got = judge(text, rows)
        n[k] += 1
        if k == 'WRONG':
            bad[date, amount].append((kind, place, name[0], got, text))
    for (d, a), v in sorted(bad.items()):
        print('WRONG', '| date:', d, '| amount:', a, len(v), v[0][:3], v[0][3] if '-v' in sys.argv else '')
    print('hidden pairs:', dict(n))
    sys.exit(bool(bad))
