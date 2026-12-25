"""The layouts that the third buyer's test of 25 December 2026 failed on and their relatives, drawn at random, whole and damaged, descriptions included. 'card_trap' has labels that say nothing: it may stop, but never be wrong in silence.
Usage: python3 twentieth.py [how many of each] [first seed]. Exit code 1 when a row is wrong without a question, a description carries more than its own words, or more than 5 in 100 whole ones stop."""
import collections, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'py'))
import bankparse as m, proof, layouts20 as g
from eighteenth import page, judge, damaged


def words_right(st):
    """Every description is the printed one, and at most a reference more."""
    pages = [page(p) for p in st['pages']]
    got = [t['description'] for t in m.parse_pages(pages, 612, ())['transactions']]
    want = collections.Counter(w for *_, w in st['rows'])
    left = collections.Counter(d for d in got)
    return sorted((left - want).elements())


def main(n=25, first=0):
    bad, seen = 0, collections.Counter()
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
        if stops > max(1, n * .05) and kind != 'card_trap':
            bad += 1; print('STOPS TOO OFTEN', kind, stops, 'of', n)
    return bad, seen


if __name__ == '__main__':
    bad, seen = main(*map(int, sys.argv[1:3]))
    print(dict((' / '.join((a, b, 'asked' if c else 'clean')), k) for (a, b, c), k in sorted(seen.items())))
    print("twentieth: layouts of the third buyer's test:", 'all right' if not bad else f'{bad} WRONG')
    raise SystemExit(bool(bad))
