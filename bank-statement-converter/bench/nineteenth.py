"""The card layouts that the second buyer's test of 25 December 2026 failed on and their relatives, drawn at random, whole and damaged, descriptions included.
Usage: python3 nineteenth.py [how many of each] [first seed]. Exit code 1 when a row is wrong without a question, a description carries more than its own words, or more than 5 in 100 whole ones stop."""
import collections, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'py'))
import bankparse as m, proof, layouts19 as g
from eighteenth import page, judge, damaged


def words_right(st):
    """Every description is the printed one, and at most a reference more."""
    pages = [page(p) for p in st['pages']]
    got = [t['description'] for t in m.parse_pages(pages, 612, ())['transactions']]
    want = collections.Counter(w for *_, w in st['rows'])
    left = collections.Counter(d.split(' Ref. ')[0] if st['layout'] == 'stroke' else d for d in got)
    return sorted((left - want).elements())


def pending():
    """A mark that a note calls pending, and a day of posting that is missing, are still asked about."""
    bad = 0
    head = [[(40, 'Blue Ledger Card')], [(40, 'Closing Date 07/31/26')], [(40, 'Previous Balance $100.00')], [(40, 'Payments/Credits -$20.00')], [(40, 'New Charges +$45.00')], [(40, 'New Balance $125.00')]]
    rows = [('2026-07-02', 20.0, 'PAYMENT THANK YOU'), ('2026-07-05', -30.0, 'PINE BAKERY'), ('2026-07-09', -15.0, 'OTTER CAFE')]
    for mark in '*†‡':
        for note in ('Pending', 'Not yet posted', 'indicates a pending charge', 'Awaiting posting date', 'No posting date', 'Posting date to follow'):
            t = [[(45, 'Date'), (180, 'Description'), (-560, 'Amount')], [(45, '07/02/26'), (180, 'PAYMENT THANK YOU'), (-560, '-$20.00')], [(45, '07/05/26'), (180, 'PINE BAKERY'), (-560, '$30.00')], [(45, '07/09/26' + mark), (180, 'OTTER CAFE'), (-560, '$15.00')], [(40, f'{mark} {note}')]]
            v, asked = judge([head + t], rows)
            if not asked: bad += 1; print('NOT ASKED: mark', mark, note, v)
    for post in ('Post Date', 'Posting Date', 'Date Posted'):
        for f in ('07/%02d', 'Jul %d'):
            for gone in (0, 1, 2):
                t = [[(40, 'Trans Date'), (141, post), (236, 'Description'), (-560, 'Amount')]]
                for k, (d, a, w) in enumerate((('02', '-$20.00', 'PAYMENT THANK YOU'), ('05', '$30.00', 'PINE BAKERY'), ('09', '$15.00', 'OTTER CAFE'))):
                    t.append([(40, f % int(d))] + ([] if k == gone else [(141, f % (int(d) + 1))]) + [(236, w), (-560, a)])
                v, asked = judge([head + t], rows)
                if not asked: bad += 1; print('NOT ASKED: no day under', post, f, gone, v)
    return bad


def main(n=25, first=0):
    bad, seen = pending(), collections.Counter()
    for kind in g.LAYOUTS:
        stops = 0
        for s in range(first, first + n):
            st = g.make(s, kind)
            v, asked = judge(st['pages'], st['rows'])
            stops += asked or v == 'wrong'
            if v == 'wrong' and not asked:
                bad += 1; print('WRONG AND SILENT', kind, s)
            if v == 'right' and (x := words_right(st)):
                bad += 1; print('WORDS', kind, s, x[:2])
            R = random.Random(s)
            way, ps, rows = damaged(R, st, g.make(s + 7, kind))
            v, asked = judge(ps, rows)
            seen[way, v, asked] += 1
            if v == 'wrong' and not asked:
                bad += 1; print('WRONG AND SILENT', kind, s, way)
        if stops > max(1, n * .05):
            bad += 1; print('STOPS TOO OFTEN', kind, stops, 'of', n)
    return bad, seen


if __name__ == '__main__':
    bad, seen = main(*map(int, sys.argv[1:3]))
    print(dict((' / '.join((a, b, 'asked' if c else 'clean')), k) for (a, b, c), k in sorted(seen.items())))
    print("nineteenth: card layouts of the second buyer's test:", 'all right' if not bad else f'{bad} WRONG')
    raise SystemExit(bool(bad))
