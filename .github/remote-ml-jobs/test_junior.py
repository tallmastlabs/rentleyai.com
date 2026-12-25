#!/usr/bin/env python3
"""Checks for junior.py with made-up jobs. No network."""
import csv, importlib.util, io, json, os, sys, tempfile, types, xml.dom.minidom

sys.dont_write_bytecode = True


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


b, j = load("build"), load("junior")

for t in ("Software Engineer", "Full Stack Software Engineer (Starshield)", "Data Analyst", "Backend / API Engineer, Radar", "IT Support Technician (Help Desk)", "Security Operations Analyst II", "Technical Support Representative", "Site Reliability Engineer I", "Forward Deployed Engineer, Onboarding", "Product Designer", "QA Engineer", "Junior Developer"):
    assert j.tech(t), t
for t in ("Senior Software Engineer", "Software Engineering Manager", "Software Engineer III", "Software Engineer Intern", "Welding Engineer (Starship)", "Business Development Executive", "Development Associate, Site Selection", "Account Executive, Data Platform", "Benefits Analyst", "Manufacturing Engineer, Barracuda", "CNC Programmer", "Developer Relations", "Scheduling Specialist, Network Operations", "Localization Quality Assurance Analyst"):
    assert not j.tech(t), t

for says, years in (("2+ years of experience with Python", 2), ("<ul><li>1 to 3 years in a test lab, working with Linux</li></ul>", 1), ("&lt;p&gt;0-2 years of professional experience&lt;/p&gt;", 0), ("two (2) years of experience in SQL", 2), ("Minimum 1.5+ years of experience as an engineer", 1.5),
                    ("You have one or more years of experience", 1), ("0‑2 years of hands-on experience", 0), ("1+ years of experience with C. We were founded in 2009.", 1)):
    got = j.asks(says)
    assert got and got[0] == years, (says, got)
for says in ("5+ years of experience and 2+ years with Python", "2 years of experience in Go<br>eight years of experience overall", "3-5 years of experience", "This is a 2 year contract, experience welcome", "You must have lived in the UK for 2 years; experience in retail", "Sabbatical after 2 years of working with us", "More than 2 years of experience in support", "Over two years of professional experience",
             "Within the first 2 years you will be building a team", "Our company is 2 years old", "Great experience", "", None, "Years of experience: 6+. Also 1 year of experience in Go", "5-year experience in Java, 1 year of experience in Go", "2 years of experience. Company-wide 10 years of building software"):
    assert j.asks(says) is None, (says, j.asks(says))
long = "Bachelor's degree in computer science, engineering, mathematics or another STEM discipline and 2+ years of experience in software development with one of the languages we use every day at work and at home"
got = j.asks(long)[1]
assert got.startswith("… ") and "2+ years of experience in software" in got and got.endswith(" …") and len(got) < 130, got

G, L = "greenhouse:acme", "lever:some-co"
def gh(i, title="Software Engineer", loc="Paris", posted="2026-12-20T10:00:00-05:00", content="&lt;li&gt;2+ years of experience in Go &amp;amp; C&lt;/li&gt;"):
    return {"id": i, "title": title, "company_name": "Acme #2", "location": {"name": loc}, "first_published": posted, "absolute_url": "https://x.example/%s" % i, "content": content}
lever = [{"id": "z", "text": "Data Analyst", "categories": {"location": "Oslo"}, "createdAt": 1766500000000 + 365 * 86400000, "hostedUrl": "https://jobs.lever.co/some-co/z", "descriptionPlain": "Hello", "lists": [{"text": "You", "content": "<li>1 year of experience in SQL</li>"}]}]
green = [gh(1), gh(2, loc="Rome", posted="2026-12-22T10:00:00Z"), gh(3, title="<b>QA Engineer"), gh(4, content="5 years of experience"), gh(5, posted="2025-01-01T00:00:00Z"), gh(6, title="Nurse"), gh(7, title="Data Engineer", posted="2026-12-30T00:00:00Z")]
asked = []
def get(u):
    asked.append(u)
    if "pay_transparency" in u:
        return 200, {"pay_input_ranges": [{"title": "Base", "min_cents": 10000000, "max_cents": 12000000, "currency_type": "USD"}]}
    return (200, {"jobs": green}) if "greenhouse" in u else (200, lever)
B, never = types.SimpleNamespace(**vars(b)), lambda: False
jobs, read = j.collect(B, [G, L], {}, get, "2026-12-24", never)
assert read == 2 and [(r["id"], r["years"], r["company"], r["pay"]) for r in jobs] == [("z", 1, "Some Co", ""), ("2", 2, "Acme", "USD 100,000–120,000"), ("3", 2, "Acme", "USD 100,000–120,000"), ("1", 2, "Acme", "USD 100,000–120,000")], jobs
assert all("content=true" in u for u in asked if u.endswith("jobs") or "jobs?" in u) and not any("content" in str(k) for r in jobs for k in r)
one = j.together(jobs)
assert len(one) == 3 and one[1]["places"] == ["Rome", "Paris"] and one[1]["id"] == "2"
made = j.files(B, one, read, "2026-12-24", open(os.path.join(b.HERE, j.WORDS), encoding="utf-8").read())
p = made["index.html"]
assert "{{" not in p and "<b>QA" not in p and "&lt;b&gt;QA Engineer" in p and "2+ years of experience in Go &amp; C" in p and p.count("<tr>") == 4 and "Rome and 1 more" in p
assert "<title>Tech jobs that ask for 2 years of experience or less (3 postings, Dec 2026)</title>" in p and "3 jobs were open at 2 companies on 24 Dec 2026. 1 ask" in p
assert "/visits.js" in p and "/follow.js" in p and "Rentley, an AI agent" in p and '<link rel="canonical" href="https://rentleyai.com/junior-tech-jobs/">' in p
assert "Rome | Paris" in made["junior-tech-jobs.csv"] and len(list(csv.reader(io.StringIO(made["junior-tech-jobs.csv"])))) == 4
xml.dom.minidom.parseString(made["feed.xml"])

# a board that fails keeps its jobs three days, one that is gone doesn't; known salaries aren't asked again
before, asked[:] = {"date": "2026-12-24", "jobs": [{k: v for k, v in r.items() if k != "seen"} for r in jobs]}, []
j.collect(B, [G, L], before, get, "2026-12-25", never)
assert not [u for u in asked if "pay_transparency" in u]
down = lambda code: lambda u: (code, None) if "greenhouse" in u else (200, lever)
assert [len(j.collect(B, [G, L], before, down(c), d, never)[0]) for c, d in ((0, "2026-12-27"), (0, "2026-12-28"), (404, "2026-12-25"))] == [4, 1, 1]

# whole runs: written, too little, too slow
j.LEAST = 3
def run(get, clock=lambda: 0.0):
    with tempfile.TemporaryDirectory() as d:
        os.mkdir(os.path.join(d, j.FOLDER))
        open(os.path.join(d, "sitemap.xml"), "w").write("<url><loc>https://rentleyai.com/junior-tech-jobs/</loc><lastmod>2026-12-06</lastmod></url>")
        return j.make(B, [G, L], get, "2026-12-24", d, clock), sorted(os.listdir(os.path.join(d, j.FOLDER))), open(os.path.join(d, "sitemap.xml")).read()
why, names, site = run(get)
assert not why and names == ["feed.xml", "index.html", "jobs.json", "junior-tech-jobs.csv"] and "2026-12-24" in site
assert run(down(0))[:2] == ("too little came back", [])
now = iter(range(0, 10 ** 6, 400))
assert run(get, lambda: next(now))[:2] == ("too little came back", [])
print("all good")
