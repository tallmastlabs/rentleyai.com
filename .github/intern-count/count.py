#!/usr/bin/env python3
"""One count, printed to the log, nothing published: open internships on the boards and what their texts say about the season and the pay."""
import base64, concurrent.futures, importlib.util, json, os, re, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "..", "remote-ml-jobs")
def load(n):
    s = importlib.util.spec_from_file_location(n, os.path.join(D, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
B, J = load("build"), load("junior")
boards = open(os.path.join(D, "boards.txt")).read().split()
T = re.compile(r"\binterns?\b|\binternships?\b|\bco-?ops?\b|\bapprentice|\bstudents?\b|\btrainee|\bnew grad|\bcampus\b|\buniversity\b", re.I)
KEEP = re.compile(r"\b202[5-9]\b|\b(?:summer|fall|autumn|spring|winter)\b|\$\s?\d|\bper (?:hour|week|month)\b|hourly|\bweeks?\b|graduat", re.I)
def one(b):
    st, d = B.fetch(J.text_url(B, b)); out = []
    if st != 200: return b, st, out
    try:
        for j in (d.get("jobs") if b.startswith("green") else d) or []:
            t = B.text(j.get("title") if b.startswith("green") else j.get("text"))
            com = B.text((j.get("categories") or {}).get("commitment")) if not b.startswith("green") else " | ".join(B.text(m.get("name")) + "=" + B.text(m.get("value")) for m in j.get("metadata") or [] if m.get("value") and re.search("type|commit|season|term|intern", str(m.get("name")), re.I))
            if not (T.search(t) or re.search(r"\bintern", com, re.I)): continue
            r = B.rows(b, {"jobs": [j]} if b.startswith("green") else [j], lambda x: True, anywhere=True)
            if r: out.append(dict(r[0], board=b, kind=com[:200], said=[s[:260] for s in J.lines(J.body(b.split(":")[0], j)) if KEEP.search(s)][:14]))
    except (AttributeError, TypeError, KeyError) as e: print("odd", b, e)
    return b, 200, out
with concurrent.futures.ThreadPoolExecutor(5) as p: got = list(p.map(one, boards))
jobs = [r for g in got for r in g[2]]
print("read", sum(g[1] == 200 for g in got), "of", len(boards), "kept", len(jobs))
s = base64.b64encode(zlib.compress(json.dumps(jobs, ensure_ascii=False).encode(), 9)).decode()
for k in range(0, len(s), 8000): print("SNAP", s[k:k + 8000])
