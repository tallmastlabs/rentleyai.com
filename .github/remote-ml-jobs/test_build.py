#!/usr/bin/env python3
"""Checks for build.py with made-up boards. No network."""
import csv, importlib.util, io, os, sys, tempfile, xml.dom.minidom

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

with open(os.path.join(b.HERE, "page.txt"), encoding="utf-8") as f:
    made = b.files(out, read, "2026-12-24", f.read())
page = made["index.html"]
assert "{{" not in page and "<script>alert" not in page and "&lt;script&gt;" in page and "a=1&amp;b=2" in page and page.count("<tr>") == 6
assert "5 remote AI and ML jobs were open at 2 companies on 24 Dec 2026. 4 were posted in the last 7 days, 4 in the last 30." in page
assert "/visits.js" in page and "/follow.js" in page and "Rentley, an AI agent" in page
xml.dom.minidom.parseString(made["feed.xml"])
sheet = list(csv.reader(io.StringIO(made["remote-ml-jobs.csv"])))
assert len(sheet) == 6 and any(r[1] == "'=AI Lead" for r in sheet)

# the two other lists: their own titles
data, sec = b.LISTS[1], b.LISTS[2]
assert [l["key"] for l in b.LISTS] == ["ml", "data", "security"] and [l["wanted"] for l in b.LISTS][0] is b.wanted
for t in ("Senior Data Engineer", "Analytics Engineer", "Data Scientist, Causal Inference", "Business Intelligence Manager II", "BI Developer", "Senior Software Engineer - Data Platform", "ETL Developer", "Data Science Manager", "Database & Data Warehouse Lead", "Data Governance Lead", "Senior dbt Developer", "Head of Data", "Tableau Developer", "Data Visualization Developer"):
    assert data["wanted"](t), t
for t in ("Data Center Technician", "Data Entry Clerk", "Data Privacy Counsel", "Backend Engineer", "Data Science Talent Community", "Data Protection Officer", "Head of Data Center Construction", "Mobile Engineer", "Licensed DBT Therapist for Adults - DBT Master’s", "Licensed DBT Psychologist"):
    assert not data["wanted"](t), t
for t in ("Application Security Engineer", "Senior Engineer, AppSec", "Cybersecurity Sales Specialist", "Staff Engineer, IAM", "Threat Researcher", "Detection Engineer II", "SOC Analyst", "GRC Analyst", "Trust & Safety Lead", "Trust and Safety Analyst", "Penetration Tester", "Red Team Lead", "Software Engineer, Vulnerability Management", "Incident Response Manager", "Chief Information Security Officer", "Information Security Officer", "Information System Security Officer (ISSO)", "Business Information Security Officer", "Chief Security Officer", "SOC Tier 2 Analyst", "SIEM Engineer"):
    assert sec["wanted"](t), t
for t in ("Policy Lead, Digital Securities", "Engineer (Security Clearance Required)", "Sales Director, National Security", "Social Security Specialist", "Iambic Teacher", "Security Talent Pool", "Security Guard", "Security Officer, Night Shift", "SOC 2 Program Coordinator", "Food Security Manager", "Secretary", "Staff Engineer - Corporate Actions & Security Master"):
    assert not sec["wanted"](t), t

# one run makes all three pages, asks every address once, and a list with trouble neither stops nor changes the others
boards = "greenhouse:acme"
b.HIRING["least"] = 1
def run(titles, days=("2026-12-24",)):
    said = []
    def web(u):
        said.append(u)
        if "pay_transparency" in u:
            return 200, pays
        return 200, {"jobs": [gh(i, title="%s %d" % (t, i), loc="Remote, US") for i, t in enumerate(titles)]}
    with tempfile.TemporaryDirectory() as d:
        for l in b.LISTS + [b.HIRING]:
            os.mkdir(os.path.join(d, l["folder"]))
            with open(os.path.join(d, l["folder"], "index.html"), "w") as f:
                f.write("old")
        with open(os.path.join(d, "sitemap.xml"), "w") as f:
            f.write("".join("<url><loc>https://rentleyai.com/%s/</loc><lastmod>2026-12-06</lastmod></url>\n" % x for x in [l["folder"] for l in b.LISTS + [b.HIRING]] + ["remote-jobs"]))
        stopped = ""
        try:
            b.main(web, days[0], root=d, boards=[boards])
        except SystemExit as e:
            stopped = str(e)
        read = lambda *p: open(os.path.join(d, *p), encoding="utf-8").read()
        return stopped, {l["key"]: read(l["folder"], "index.html") for l in b.LISTS + [b.HIRING]}, read("sitemap.xml"), said, {l["key"]: sorted(os.listdir(os.path.join(d, l["folder"]))) for l in b.LISTS + [b.HIRING]}

all3 = ["ML Engineer"] * 60 + ["Data Engineer"] * 61 + ["Security Engineer"] * 62 + ["Security Data Engineer"] * 3
stopped, pages, site, said, names = run(all3)
assert not stopped, stopped
assert "<title>60 remote AI and ML jobs" in pages["ml"] and "<title>64 remote data jobs" in pages["data"] and "<title>65 remote security jobs" in pages["security"]
assert len(said) == len(set(said)) == 1 + len(all3)
assert site.count("2026-12-24") == 4 and "remote-jobs/</loc><lastmod>2026-12-06" in site
for l in b.LISTS:
    p = pages[l["key"]]
    assert names[l["key"]] == sorted(["index.html", l["folder"] + ".csv", "feed.xml", "jobs.json"]) and "{{" not in p
    assert "Greenhouse and Lever" in p and "paused" not in p and '<link rel="canonical" href="https://rentleyai.com/%s/">' % l["folder"] in p
    assert '/%s/%s.csv" data-goatcounter-click="%s-csv"' % (l["folder"], l["folder"], l["folder"]) in p and "?from=/%s/" % l["folder"] in p
stopped, pages, site, said, names = run(["ML Engineer"] * 60 + ["Data Engineer"] * 3 + ["Security Engineer"] * 60)
assert "STOPPED" in stopped and "remote-data-jobs" in stopped and "remote-ml-jobs" not in stopped
assert pages["data"] == "old" and names["data"] == ["index.html"] and "60 remote" in pages["ml"] and "60 remote" in pages["security"] and site.count("2026-12-24") == 3
real = data["wanted"]
data["wanted"] = lambda t: 1 / 0
stopped, pages, site, said, names = run(all3)
data["wanted"] = real
assert "remote-data-jobs" in stopped and pages["data"] == "old" and "60 remote" in pages["ml"] and "65 remote" in pages["security"]

# who's hiring: every job counts wherever it is, a week back, one row per company
def job(i, title, posted, loc="Paris", name="Acme"):
    return dict(gh(i, title=title, loc=loc, posted=posted + "T12:00:00Z", url="https://x.example/%d" % i), company_name=name)
web = {"greenhouse:a": [job(1, "Cook", "2026-12-18"), job(2, "Clerk", "2026-12-17"), dict(job(0, "Late Nurse", "2026-12-23"), first_published="2026-12-23T17:06:00-05:00"), dict(job(9, "Night", "2026-12-17"), first_published="2026-12-17T10:00:00Z"), job(3, "=Nurse <b>", "2026-12-23"), job(4, "Talent Pool", "2026-12-24"), job(5, "Pilot", "2026-12-25")],
       "greenhouse:b": [job(6, "Old", "2026-12-01", name="Quiet")], "greenhouse:c": [job(i, "Driver", "2026-12-24", name="Big") for i in range(10, 15)] + [job(20, "Guard", "2026-12-20", name="ACME")]}
firms, read, since = b.newest(list(web), lambda u: (200, {"jobs": web["greenhouse:" + u.split("/")[-2]]}), "2026-12-24")
assert read == 3 and since == "2026-12-18"
assert [(c["company"], c["posted"], c["new"], c["open"], len(c["jobs"])) for c in firms] == [("Big", "2026-12-24", 5, 5, 1), ("Acme", "2026-12-23", 4, 6, 3)], firms
assert firms[1]["jobs"][0]["title"] == "Late Nurse"  # the later one of the same day
assert b.newest(["greenhouse:a", "greenhouse:b"], lambda u: (0, None) if "/a/" in u else (200, {"jobs": [5]}), "2026-12-24")[:2] == ([], 0)
for a, c in (("Job Board Spin - Candidatos EXTERNOS", "Spin"), ("ATOMS Careers page", "ATOMS"), ("At-Bay #2", "At-Bay"), ("Stone - Linkedin", "Stone"), ("Careers at Tide", "Tide"), ("G-P", "G-P")):
    assert b.LABELS.sub("", a) == c, a
stopped, pages, site, said, names = run(all3)
p = pages["hiring"]
assert names["hiring"] == ["companies.json", "hiring-now.csv", "index.html"] and "{{" not in p and "<title>Who's hiring right now: 1 companies" in p
assert "posted 186 jobs between 18 Dec 2026 and 24 Dec 2026" in p and "/visits.js" in p and "/follow.js" in p and "Rentley, an AI agent" in p and "Acme &amp; Sons (186)" in p
assert '/hiring-now/hiring-now.csv" data-goatcounter-click="hiring-now-csv"' in p and "?from=/hiring-now/" in p and "hiring-now/</loc><lastmod>2026-12-24" in site
b.HIRING["least"] = 100
stopped, pages, site, said, names = run(all3)
assert "hiring-now" in stopped and pages["hiring"] == "old" and "60 remote" in pages["ml"]

# too little came back: nothing is written
try:
    b.main(lambda u: (0, None), "2026-12-24")
    raise AssertionError("should have stopped")
except SystemExit as e:
    assert "STOPPED" in str(e)
print("all good")
