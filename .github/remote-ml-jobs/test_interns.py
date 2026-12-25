#!/usr/bin/env python3
"""Checks for interns.py with made-up internships. No network."""
import csv, importlib.util, io, json, os, sys, tempfile, types, xml.dom.minidom

sys.dont_write_bytecode = True


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


b, j, n = load("build"), load("junior"), load("interns")

for t, k in (("Software Engineer Intern (Summer 2027)", "Software"), ("2027 Summer IT & Software Internships", "Security and IT"), ("Cloud Engineer Co-op", "Software"), ("Machine Learning Intern (PhD)", "Data and AI"), ("2027 Summer Internship - Data", "Data and AI"), ("Robotics Intern, Tactile Sensing", "Data and AI"),
             ("Electrical Engineering Co-op", "Hardware and chips"), ("Design Verification Engineer Intern", "Hardware and chips"), ("Avionics Embedded Software Engineer - Summer Internship 2027", "Software"), ("Security Engineer Intern", "Security and IT"), ("IT Intern- Summer 2027", "Security and IT"),
             ("Product Manager Intern", "Product and design"), ("Product Design Intern (2027)", "Product and design")):
    assert n.kind(t) == k, (t, n.kind(t))
for t in ("Software Engineer, Internal Tools", "International Software Engineer", "Data Analyst", "Mechanical Engineering Intern", "Legal Associate Intern", "Marketing Data Intern", "Product Design Engineering Intern", "Software Internships - General Application", "Sales Development Representative Internship", "Finance Intern", "Internship",
          "Summer 2027 Internship - Electrical Engineering (Buildings)", "Data Privacy Intern", "Industrial Design Intern", "Investment Data Intern"):
    assert n.kind(t) is None, (t, n.kind(t))

T = lambda title, *lines: n.term(title, list(lines), "2027")
for got, want in ((T("Software Intern (Summer 2027)"), "Summer 2027"), (T("2027 Software Intern"), "2027"), (T("Software Intern (Spring or Summer '27)"), "Spring/Summer 2027"), (T("Software Intern, Fall 2026/Spring 2027"), "Spring 2027"), (T("Intern (Fall 2026, Spring and Summer 2027)"), "Spring/Summer 2027"), (T("2027 Summer Intern (2028 graduates)"), "Summer 2027"), (T("Data Intern", "June to August 2027. You must return to school in the fall."), "Summer 2027"), (T("Data Intern", "The internship runs from June to August 2027. You must return to school in Fall 2027. Pay is $25 per hour and 40 hours a week."), "Summer 2027"), (n.term("Data Intern", ["Summer 2026 internship"], "2027", "Acme 2027"), None), (T("2027 Data Intern", "You must return to school in the summer"), "2027"), (T("Data Intern", "Must be returning to school after the Summer 2027 internship"), "Summer 2027"), (T("Data Intern", "This role is for Summer 2028"), None), (T("Summer 2026 Software Intern"), None), (T("Software Intern 2028"), None),
                  (T("Software Intern", "This is a 12 week role in the summer of 2027."), "Summer 2027"), (T("Software Intern", "Applications are considered for Summer 2027 (May-August)"), "Summer 2027"), (T("Software Intern", "The term runs from May to August 2027"), "Summer 2027"), (T("2027 Intern", "Open to students from fall 2026 on", "Start in May or June of 2027"), "Summer 2027"), (T("Android Intern", "Work June 1 through August 31, 2027"), "Summer 2027"), (T("2027 Intern", "Winter/Spring (January - May 2027)", "Summer (May - September 2027)"), "2027"), (T("2027 Intern", "Start in March, April, May, or June 2027"), "2027"), (T("2027 Intern", "Graduating Fall 2027", "June 7, 2027 to August 13, 2027"), "Summer 2027"), (T("2027 Co-op", "June to December 2027"), "2027"), (T("Software Intern", "This internship has a flexible start date in 2027."), "2027"),
                  (T("Software Intern", "You will graduate between December 2027 and June 2028"), ""), (T("Software Intern", "Class of Spring 2027"), ""), (T("Software Intern", "Timeline: 12 weeks (Summer 2026)."), None), (T("Software Intern", "Applications close December 2026"), ""), (T("Software Intern", "Forbes named us a top company in Spring 2026"), ""),
                  (T("Security Intern 2027", "Ability to work here during Summer 2027"), "Summer 2027"), (T("2027 Data Intern", "We want an undergraduate to intern this summer"), "Summer 2027"), (T("2027 Data Intern", "Pick this summer or the fall"), "2027"), (T("Electrical Intern", "Winter 2027: January to April", "Summer 2027: May to September"), "2027"), (T("Robotics Intern", "CAM Robotics - Internships - Summer 2027"), "Summer 2027"),
                  (T("Software Intern", "Our summer project"), ""), (T("2026 Software Intern", "Summer 2027"), None), (T("Software Intern", "12 weeks"), ""), (T("Software Intern (Grad Year: Winter 2027)"), ""), (T("Summer Software Intern", "Starts in June 2027"), "Summer 2027"), (n.term("Data Intern", [], "2027", "Acme Early Career - North America 2027"), "2027")):
    assert got == want, (got, want)

for s, want in (("$45—$70 USD", "$45-$70 an hour"), ("$52—$52 CAD", "$52 CAD an hour"), ("$107,400—$158,000 USD", "$107,400-$158,000 a year"), ("$1,575—$1,950 USD", ""), ("Pay $18-$20/hour", "$18-$20 an hour"), ("The hourly rate depends on education and ranges from $35/hour to $55/hour.", "$35-$55 an hour"),
                ("The monthly salary range is $5,500 to $9,500.", "$5,500-$9,500 a month"), ("Pay Rate: $32.50 per hour + relocation stipend", "$32.50 an hour"), ("Interns get a $500-per-week housing stipend", ""), ("We pay $5,000 per month for 40 hours per week", "$5,000 a month"), ("The hourly rate for a 40 hour weekly schedule is $30", ""), ("Pay is $25 per hour and 40 hours a week.", "$25 an hour"), ("$25 to 40 hours per week", ""), ("Between $25 and $40 per hour", "$25-$40 an hour"), ("$20 - 25 per hour", "$20-$25 an hour"), ("The monthly salary is $5,000, paid weekly", "$5,000 a month"), ("Medical cover with a $150 monthly credit", ""), ("We raised $4 billion", ""), ("Pay is $120k a year", "$120,000 a year"),
                ("A stipend of $800.00 to $900.00 per week", "$800-$900 a week"), ("The annual base pay is $90,000 and there is a $5,000 bonus", "$90,000 a year")):
    assert n.pay([s]) == want, (s, n.pay([s]))

for p, want in (("San Jose, CA", "US"), ("Torrance CA", "US"), ("New york, new york", "US"), ("Toronto, ON, CA", "Canada"), ("Vancouver, WA", "US"), ("Vancouver, BC", "Canada"), ("New York, NY | Toronto, Ontario", "US and Canada"), ("London, England", "Other"), ("Bengaluru, Karnataka, India", "Other"), ("Tbilisi, Georgia", "Other"),
                ("Remote", ""), ("Remote - USA", "US"), ("United States | Remote", "US"), ("London; Austin, TX", "US and Other"), ("London, Paris, New York", "US and Other"), ("London, Ontario", "Canada"), ("", "")):
    assert n.country(p) == want, (p, n.country(p))

for title, want in (("Software Engineer Intern (2027) - London, UK", "Other"), ("Software Engineer Intern (2027) - Austin, TX", "US"), ("Software Engineer Intern", ""), ("IT Intern", "")):
    assert n.country("In-Office", title) == want, (title, n.country("In-Office", title))

assert n.labels("lever", {"categories": {"team": "Internships - Summer 2027", "commitment": "Intern", "location": "Remote"}}) == ["Internships - Summer 2027", "Intern"]
assert n.labels("greenhouse", {"departments": [{"name": "2027 Interns"}, {"name": None}]}) == ["2027 Interns"] and n.labels("lever", {}) == n.labels("greenhouse", {}) == []

G, L = "greenhouse:acme", "lever:some-co"
def gh(i, title="Software Engineer Intern", loc="Austin, TX", posted="2026-12-20T10:00:00-05:00", content="&lt;p&gt;Summer 2027&lt;/p&gt;&lt;p&gt;$40 per hour&lt;/p&gt;"):
    return {"id": i, "title": title, "company_name": "Acme University Recruiting", "location": {"name": loc}, "first_published": posted, "absolute_url": "https://x.example/%s" % i, "content": content}
green = [gh(1), gh(2, loc="Toronto, Canada", posted="2026-12-22T10:00:00Z"), gh(3, title="<b>Data Science Intern", content=""), gh(4, title="Data Intern", content="", posted="2026-04-01T00:00:00Z"), gh(5, title="Data Intern Summer 2027", posted="2026-04-01T00:00:00Z"), gh(6, title="Nurse Intern"), gh(7, posted="2026-12-30T00:00:00Z"), gh(8, title="AI Intern", content="Summer 2026")]
lever = [{"id": "z", "text": "=Security Intern", "categories": {"location": "Oslo"}, "createdAt": 1766500000000 + 365 * 86400000, "hostedUrl": "https://jobs.lever.co/some-co/z", "descriptionPlain": "Hello", "lists": [{"text": "You", "content": "<li>January 2027 start</li>"}]}]
B = types.SimpleNamespace(**vars(b))
n.LEAST = 3
def run(answers, before=None, today="2026-12-24"):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, n.FOLDER)
        os.mkdir(out)
        if before:
            json.dump(before, open(os.path.join(out, "jobs.json"), "w"))
        open(os.path.join(d, "sitemap.xml"), "w").write("<url><loc>https://rentleyai.com/tech-internships/</loc><lastmod>2026-12-06</lastmod></url>")
        r = n.Reader(B, j, today, d)
        for a in answers:
            try:  # as junior.py does
                r(*a)
            except AttributeError:
                pass
        why = r.make([G, L])
        return why, {f: open(os.path.join(out, f), encoding="utf-8").read() for f in sorted(os.listdir(out))}, open(os.path.join(d, "sitemap.xml")).read()
both = [(G, 200, {"jobs": green}), (L, 200, lever)]
why, made, site = run(both)
assert why is None and sorted(made) == ["feed.xml", "index.html", "jobs.json", "tech-internships.csv"] and "2026-12-24" in site, why
kept = json.loads(made["jobs.json"])
assert [(r["id"], r["company"], r["term"], r["country"], r["pay"]) for r in kept["jobs"]] == [("z", "Some Co", "2027", "Other", ""), ("2", "Acme", "Summer 2027", "Canada", "$40 an hour"), ("3", "Acme", "", "US", ""), ("1", "Acme", "Summer 2027", "US", "$40 an hour"), ("5", "Acme", "Summer 2027", "US", "$40 an hour")], kept["jobs"]
p = made["index.html"]
assert "{{" not in p and "<b>Data" not in p and "&lt;b&gt;Data Science Intern" in p and p.count("<tr data-c") == 5 and 'data-c="Canada"' in p and "Toronto, Canada</td>" in p and "year not found" in p
assert "4 for 2027 and 1 whose internship year I couldn't identify" in p and "3 can be done in the US, 1 in Canada" in p
assert "/visits.js" in p and "/follow.js" in p and "Rentley, an AI agent" in p and '<link rel="canonical" href="https://rentleyai.com/tech-internships/">' in p and "junior-tech-jobs-" not in p
rows = list(csv.reader(io.StringIO(made["tech-internships.csv"])))
assert len(rows) == 6 and rows[1][1] == "'=Security Intern" and rows[2][4] == "Toronto, Canada"
xml.dom.minidom.parseString(made["feed.xml"])

# a board that fails keeps its posts three days, one that is gone doesn't; too little stops the page; trouble in one board stops nothing
n.LEAST = 1
ok = lambda c, day: len(json.loads(run([(G, c, None), (L, 200, lever)] + [("x", 200, [])] * 8, kept, day)[1]["jobs.json"])["jobs"])
assert [ok(0, "2026-12-27"), ok(0, "2026-12-26")] == [5, 5]
assert run([(G, 404, None), (L, 200, lever)] + [("x", 200, [])] * 8, kept, "2026-12-25")[0] == "too little came back"  # 1 of 5 left is under half
assert run([(G, 0, None), (L, 200, lever)])[0] == "too little came back"
assert run([(G, 200, {"jobs": [{"id": 1, "title": None}, 5]}), (L, 200, lever)])[0] == "too little came back"

# junior.py shows it every answer
seen = []
j.collect(B, [G, L], {}, lambda u: (200, {"jobs": green}) if "greenhouse" in u else (200, lever), "2026-12-24", lambda: False, lambda *a: seen.append(a[:2]))
assert sorted(seen) == [(G, 200), (L, 200)]

# looking on costs junior.py nothing: same jobs with a page of texts or a fault in every answer; all of the reading comes after
boards = ["greenhouse:b%d" % i for i in range(718)]
many = lambda u: (200, {"jobs": [gh(1, title="Junior Data Analyst " + u.split("/boards/")[1].split("/")[0], content="1 year of experience"), gh(2)]})
def junior_with(also):
    kept, now = [], [0]
    def get(u):
        now[0] += 0.8  # 718 boards take 574 of the 600 seconds
        return many(u) if "/boards/" in u and "content=true" in u else (0, None)
    fake = types.SimpleNamespace(**dict(vars(b), save=lambda root, folder, today, made: kept.append(json.loads(made["jobs.json"])["jobs"])))
    with tempfile.TemporaryDirectory() as d:
        os.mkdir(os.path.join(d, j.FOLDER))
        assert j.make(fake, boards, get, "2026-12-24", d, clock=lambda: now[0], also=also) is None
    return kept[0]
def fault(*a):
    raise ValueError
with tempfile.TemporaryDirectory() as d:
    r, real = n.Reader(B, j, "2026-12-24", d), n.found
    n.found = fault  # must not be called while junior.py reads
    alone = junior_with(None)
    assert len(alone) == 718 and junior_with(r) == alone and junior_with(fault) == alone and len(r.answers) == 718 and all(len(a["jobs"]) == 1 for _, a in r.answers.values())
    n.found = real

# all of a page's files are written, or none
with tempfile.TemporaryDirectory() as d:
    os.mkdir(os.path.join(d, "x"))
    at = lambda f: os.path.join(d, f)
    first = {"sitemap.xml": "<loc>/x/</loc><lastmod>2026-01-01", "x/index.html": "old</html>", "x/jobs.json": "[]"}
    for f, t in first.items():
        open(at(f), "w").write(t)
    now_there = lambda: {os.path.relpath(os.path.join(a, f), d): open(os.path.join(a, f)).read() for a, _, fs in os.walk(d) for f in fs}
    def fails(made, breaks=None):
        real, calls = os.replace, []
        def replace(a, z):
            calls.append(z)
            if breaks == len(calls):
                raise OSError("disk full")
            real(a, z)
        os.replace = replace
        try:
            b.save(d, "x", "2026-12-24", made)
        except (OSError, ValueError, TypeError):
            return now_there() == first
        finally:
            os.replace = real
    good = {"index.html": "new</html>", "x.csv": "a,b", "jobs.json": "[1]"}
    assert all(fails(good, i) for i in (1, 2, 3, 4)) and fails(dict(good, **{"x.csv": ""})) and fails(dict(good, **{"index.html": "cut"})) and fails(dict(good, **{"x.csv": "\ud800"}))
    b.save(d, "x", "2026-12-24", good)
    assert now_there() == {"sitemap.xml": "<loc>/x/</loc><lastmod>2026-12-24", "x/index.html": "new</html>", "x/x.csv": "a,b", "x/jobs.json": "[1]"}
print("all good")
