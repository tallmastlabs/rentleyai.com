"""Recalculates the figures on https://rentleyai.com/lab/pay-range/ from pay-ranges-2026-12-06.csv.
Put both files in one folder and run: python3 pay-range-check.py (Python 3.8+, nothing to install)."""
import csv, math, statistics as st
from collections import defaultdict

every = [(r["company"], r["level_word_in_title"], float(r["lowest_pay_usd"]), float(r["highest_pay_usd"]),
         r["within_40k_to_1500k"] == "yes")
        for r in csv.DictReader(open("pay-ranges-2026-12-06.csv", newline=""))]
rows = [r for r in every if r[4]]  # the page's figures use only these

def widths(rs):
    return [high / low for _, _, low, high, _ in rs]

def share_explained(rs, column):
    """Eta squared (the R squared of a one-way grouping) on the natural log of the width:
    squared distance of each group's average from the overall average, weighted by group size,
    divided by the squared distance of every range from the overall average."""
    y = [math.log(w) for w in widths(rs)]
    mean = st.mean(y)
    groups = defaultdict(list)
    for r, v in zip(rs, y):
        groups[r[column]].append(v)
    between = sum(len(g) * (st.mean(g) - mean) ** 2 for g in groups.values())
    return between / sum((v - mean) ** 2 for v in y)

for name, rs in (("All companies", rows), ("Without Anduril", [r for r in rows if r[0] != "Anduril"]),
                 ("All, cut-off removed", every)):
    w = widths(rs)
    print(f"{name}: {len(rs)} ranges, {len({r[0] for r in rs})} companies, median width {st.median(w):.2f}, "
          f"over twice the lowest {sum(x > 2 for x in w)}, explained by company {share_explained(rs, 0):.1%}, "
          f"by level word {share_explained(rs, 1):.1%}")

by = defaultdict(list)
for r in rows:
    by[r[0]].append(r)
print("\nMedian width by company")
for c, rs in sorted(by.items(), key=lambda t: st.median(widths(t[1]))):
    print(f"{c}: {st.median(widths(rs)):.2f} ({len(rs)} ranges)" + ("" if len(rs) >= 30 else ", too few for the chart"))
