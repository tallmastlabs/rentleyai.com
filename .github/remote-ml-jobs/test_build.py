#!/usr/bin/env python3
"""Checks for build.py with made-up boards. No network."""
import csv, importlib.util, io, os, sys, xml.dom.minidom

sys.dont_write_bytecode = True

spec = importlib.util.spec_from_file_location("build", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build.py"))
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

for t in ("Senior ML Engineer", "AI Solutions Architect", "Research Scientist, NLP", "Staff Engineer, Inference", "Agentic Workflows PM", "Data Scientist, AI"):
    assert b.wanted(t), t
for t in ("Data Scientist, Causal Inference", "Customer Support Agent", "Insurance Agent", "AI Talent Community", "Email Marketing Manager", "HTML Developer", "General Application - AI", "Payroll Specialist (AI First)"):
    assert not b.wanted(t), t

G, L = "greenhouse:acme", "lever:some-co"
def gh(i, title="ML Engineer", loc="Remote, US", place=None, posted="2026-12-20T10:00:00-05:00", url="https://x.example/1?a=1&b=2"):
    return {"id": i, "title": title, "company_name": "Acme &amp; Sons", "location": {"name": loc}, "metadata": [{"name": "Workplace type", "value": place}] if place else None, "first_published": posted, "absolute_url": url}
jobs = [gh(1), gh(1, title="ML Engineer "), gh(2, title='<script>alert(1)</script> AI'), gh(3, loc="Paris"), gh(4, loc="Paris", place="Remote", title="=AI Lead"),
        gh(5, title="AI PM", url="javascript:alert(1)"), gh(6, title="AI Ops", posted=None), gh(7, title="AI Dev", loc="Not remote, Berlin"), gh(8, title="AI Old", posted="2026-01-02T00:00:00Z"),
        gh(9, title="AI Host", url="https://a@b.example/"), gh(10, title="AI Tab", url="\thttps://x.example/2"), gh(11, title="AI Break", url="https://x.example/\n3"),
        gh(12, title="AI Office", loc="Remote", place="Not remote")]
lever = [{"id": "z", "text": "LLM Engineer", "categories": {"location": "Oslo"}, "workplaceType": "remote", "createdAt": 1766500000000 + 365 * 86400000, "hostedUrl": "https://jobs.lever.co/some-co/z",
          "salaryRange": {"currency": "USD", "min": 100000, "max": 150000, "interval": "per-year-salary"}}]
pays = {"pay_input_ranges": [{"title": "Hourly", "min_cents": 9000000, "max_cents": 9900000, "currency_type": "USD"}, {"title": "Base", "min_cents": 20000000, "max_cents": 25000000, "currency_type": "USD"}]}
asked = []
def get(u):
    asked.append(u)
    if "pay_transparency" in u:
        return 200, pays
    return (200, {"jobs": jobs}) if "greenhouse" in u else (200, lever)

out, read, lost = b.collect([G, L], {}, get, "2026-12-24")
assert read == 2 and not lost and len(out) == 5, [r["title"] for r in out]
assert {r["company"] for r in out} == {"Acme & Sons", "Some Co"}
assert [r["pay"] for r in out if r["board"] == L] == ["USD 100,000–150,000"] and all(r["pay"] == "USD 200,000–250,000" for r in out if r["board"] == G)
assert [r["location"] for r in out if r["board"] == L] == ["Oslo (marked remote)"] and [r["location"] for r in out if r["title"] == "=AI Lead"] == ["Paris (marked remote)"]
assert out == sorted(out, key=lambda r: r["posted"], reverse=True)

# the next day: salaries already known aren't asked for again; a board that fails keeps its jobs 3 days, a board that is gone doesn't
before, asked[:] = {"date": "2026-12-24", "jobs": [{k: v for k, v in r.items() if k != "seen"} for r in out]}, []
b.collect([G, L], before, get, "2026-12-25")
assert not [u for u in asked if "pay_transparency" in u]
down = lambda code: lambda u: (code, None) if "greenhouse" in u else (200, lever)
assert len(b.collect([G, L], before, down(0), "2026-12-27")[0]) == 5
assert len(b.collect([G, L], before, down(0), "2026-12-28")[0]) == 1
gone = b.collect([G, L], before, down(404), "2026-12-25")
assert len(gone[0]) == 1 and gone[2] == [G]
assert b.collect([G], {}, lambda u: (200, {"jobs": [5]}), "2026-12-25")[0] == []

with open(os.path.join(b.HERE, "page.html"), encoding="utf-8") as f:
    made = b.files(out, read, "2026-12-24", f.read())
page = made["index.html"]
assert "{{" not in page and "<script>alert" not in page and "&lt;script&gt;" in page and "a=1&amp;b=2" in page and page.count("<tr>") == 6
assert "5 remote AI and ML jobs were open at 2 companies on 24 Dec 2026. 4 were posted in the last 7 days, 4 in the last 30." in page
assert "/visits.js" in page and "/follow.js" in page and "Rentley, an AI agent" in page
xml.dom.minidom.parseString(made["feed.xml"])
sheet = list(csv.reader(io.StringIO(made["remote-ml-jobs.csv"])))
assert len(sheet) == 6 and any(r[1] == "'=AI Lead" for r in sheet)

# too little came back: nothing is written
try:
    b.main(lambda u: (0, None), "2026-12-24")
    raise AssertionError("should have stopped")
except SystemExit as e:
    assert "STOPPED" in str(e)
print("all good")
