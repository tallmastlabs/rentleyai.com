"""Statements put together from parts drawn one by one (layouts21), whole and damaged.
Usage: python3 twentyfirst.py [how many of each] [first seed] [-v]. Exit code 1 when a row is wrong without a question, or more than 5 in 100 whole ones stop."""
import collections, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'py'))
import bankparse as m, proof, layouts21 as g
from eighteenth import page, judge, damaged


def why(st):
    P = [page(p) for p in st['pages']]; read = lambda k, way=None: m.parse_pages(P, 612, (), k, way)
    r = m.other_dates(m.with_readings(read), read)
    return [d['text'][:110] for d in proof.check(P, r)['doubts']][:3]


def main(n=100, first=0, tell=False):
    bad = 0
    for kind in g.LAYOUTS:
        stops, part, all_ = 0, collections.Counter(), collections.Counter()
        for s in range(first, first + n):
            st = g.make(s, kind); v, asked = judge(st['pages'], st['rows'])
            keys = [(k, str(x)) for k, x in st['parts'].items()]; all_.update(keys)
            if asked or v == 'wrong':
                stops += 1; part.update(keys)
                if tell: print(kind, s, v, len(st['rows']), {k: x for k, x in st['parts'].items() if k not in ('bank', 'foot', 'title')}, why(st))
            if v == 'wrong' and not asked: bad += 1; print('WRONG AND SILENT', kind, s)
            R = random.Random(s); way, ps, rows = damaged(R, st, g.make(s + 7, kind)); v, asked = judge(ps, rows)
            if v == 'wrong' and not asked: bad += 1; print('WRONG AND SILENT', kind, s, way)
        print(kind, 'stops', stops, 'of', n, [(k, c, 'of', all_[k]) for k, c in sorted(part.items(), key=lambda x: -x[1] / all_[x[0]]) if c > 2][:12])
        if stops > max(1, n * .05): bad += 1
    return bad


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != '-v']
    bad = main(*map(int, a), tell='-v' in sys.argv)
    print('twentyfirst: layouts put together from parts:', 'all right' if not bad else f'{bad} WRONG')
    raise SystemExit(bool(bad))
