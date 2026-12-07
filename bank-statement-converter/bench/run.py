"""Score the parser against ground truth. Usage: python3 run.py [glob-filter] [--verbose]"""
import json, os, sys, glob, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src import bankparse
from src.loader import parse_file

D = os.path.join(os.path.dirname(__file__), 'data')
flt = [a for a in sys.argv[1:] if not a.startswith('--')]
verbose = '--verbose' in sys.argv
rows = []
for jf in sorted(glob.glob(os.path.join(D, '*.json'))):
    truth = json.load(open(jf))
    if flt and not any(f in truth['id'] for f in flt):
        continue
    if truth['scanned'] and '--scans' not in sys.argv:
        continue
    res = parse_file(open(os.path.join(D, truth['id'] + '.pdf'), 'rb').read())
    pred = res['transactions']
    T = truth['transactions']
    pool = collections.defaultdict(list)
    for i, p in enumerate(pred):
        pool[(p['date'], round(p['amount'] or 0, 2))].append(i)
    matched = desc_ok = bal_ok = 0
    misses = []
    used = set()
    for t in T:
        k = (t['date'], round(t['amount'], 2))
        if pool[k]:
            i = pool[k].pop(0); used.add(i); matched += 1
            p = pred[i]
            if p['description'].upper().startswith(t['description'].upper()):
                desc_ok += 1
            elif verbose:
                print('  DESC', t['description'], '|', p['description'])
            if t['balance'] is None or (p['balance'] is not None and abs(p['balance'] - t['balance']) < 0.006):
                bal_ok += 1
        else:
            misses.append(t)
    s = res['summary']
    perfect = matched == len(T) == len(pred) and desc_ok == len(T) and bal_ok == len(T) and s['reconciled'] is not False
    rows.append(dict(id=truth['id'], n=len(T), pred=len(pred), matched=matched, desc=desc_ok, bal=bal_ok,
                     reconciled=s['reconciled'], perfect=perfect,
                     open_ok=truth['opening'] is None or s['openingBalance'] == truth['opening'],
                     close_ok=truth['closing'] is None or s['closingBalance'] == truth['closing']))
    if verbose and not perfect:
        print(truth['id'], rows[-1], s)
        for t in misses[:5]:
            print('  MISS', t)
        for i, p in enumerate(pred):
            if i not in used:
                print('  EXTRA', p); break
tot = lambda k: sum(r[k] for r in rows)
for r in rows:
    print(f"{r['id']:28s} truth {r['n']:4d} pred {r['pred']:4d} match {r['matched']:4d} desc {r['desc']:4d} bal {r['bal']:4d} rec {str(r['reconciled']):5s} {'PERFECT' if r['perfect'] else ''}")
n = tot('n')
print(f"\nstatements {len(rows)}  perfect {tot('perfect')}  rows {n}  recall {tot('matched')/n:.4f}  precision {tot('matched')/max(1,tot('pred')):.4f}  "
      f"desc {tot('desc')/n:.4f}  balance {tot('bal')/n:.4f}  reconciled {sum(1 for r in rows if r['reconciled'])}/{len(rows)}  open {tot('open_ok')} close {tot('close_ok')}")
