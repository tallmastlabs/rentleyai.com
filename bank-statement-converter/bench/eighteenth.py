"""The layouts that a buyer's test of 25 December 2026 stopped on, drawn at random, and the same ones damaged.
Usage: python3 eighteenth.py [how many of each] [first seed]. Exit code 1 when a row is wrong without a question, or when more than 5 in 100 whole ones stop."""
import collections, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'py'))
import bankparse as m, proof, layouts18 as g


def page(lines):
    ws, y = [], 60
    for l in lines:
        for x, t in l:
            if x < 0:
                x = -x - (sum(len(a) * 5 + 3 for a in t.split(' ')) - 3)
            for a in t.split(' '):
                if a:
                    ws.append(m.Word(x, y, x + len(a) * 5, y + 9, a))
                x += len(a) * 5 + 3
        y += 14
    return ws


cents = lambda a: round((a or 0) * 100)


def judge(pages, rows):
    """'right' or 'wrong', and whether anything is asked."""
    pages = [page(p) for p in pages]
    read = lambda k, way=None: m.parse_pages(pages, 612, (), k, way)
    r = m.other_dates(m.with_readings(read), read)
    all_ = list(r['summary'].get('readings', {}).values()) or [r]
    want = sorted((d, cents(a), w.lower()) for d, a, w in rows)
    def ok(x):
        got = sorted((t['date'] or '', cents(t['amount']), t['description'].lower()) for t in x['transactions'])
        return len(got) == len(want) and all(a[:2] == b[:2] for a, b in zip(got, want)) and all(any(a[:2] == b[:2] and b[2][:12] in a[2] for a in got) for b in want)
    best = next((x for x in all_ if ok(x)), None)
    asked = len(all_) > 1 or bool(r['summary'].get('dateOrderOpen')) or not r['transactions'] or bool(proof.check(pages, best or all_[0])['doubts'])
    return 'right' if best else 'wrong', asked


def damaged(R, st, other):
    """The same statement with something gone, turned round or added."""
    ps = [list(p) for p in st['pages']]
    way = R.choice(['a line is gone', 'balances gone', 'pages turned', 'a figure is gone', 'another account behind', 'a line twice', 'page gone'])
    p = R.choice(ps)
    money = [i for i, l in enumerate(p) if any(',' in t[-3:] or '.' in t[-7:-1] and any(c.isdigit() for c in t) for _, t in l)]
    if way == 'a line is gone': del p[R.choice(money or [0])]
    if way == 'balances gone': ps = [[l for l in q if any(w.lower() in ' '.join(t for _, t in l).lower() for *_, w in st['rows']) or not any(w in ' '.join(t for _, t in l).lower() for w in ('opening ', 'anfangssaldo', 'amount ow', 'balance on', 'montant dû pr', 'nouveau', 'brought', 'carried', 'beginning', 'ending'))] for q in ps]
    if way == 'pages turned': ps.reverse()
    if way == 'a figure is gone' and money:
        i = R.choice(money); p[i] = p[i][:-1] or p[i]
    if way == 'another account behind': ps += other['pages']; return way, ps, st['rows'] + other['rows']
    if way == 'a line twice': i = R.choice(money or [0]); p.insert(i, p[i])
    if way == 'page gone' and len(ps) > 1: ps.remove(p)
    return way, ps, st['rows']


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
    print('eighteenth: layouts of the buyer\'s test:', 'all right' if not bad else f'{bad} WRONG')
    raise SystemExit(bool(bad))
