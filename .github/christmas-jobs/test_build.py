#!/usr/bin/env python3
"""Checks for build.py with made-up readings."""
import importlib.util, os, sys
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("build", os.path.join(H, "build.py")); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
b.FEW = 0  # the full page first; the short one for a quiet day is checked at the end
G, L = "greenhouse:a", "lever:b"
ms = lambda s: int(b.dt.datetime.fromisoformat(s).timestamp() * 1000)
g = lambda i, t, title="Job", url="https://x.example/1", c="Acme Job Board": [G, i, c, title, "Oslo", t, url]
l = lambda i, t: [L, i, "Bee", "Lever " + i, "", ms(t), "https://jobs.lever.co/b/" + i]
in1, before, after = g("in1", "2026-12-25T00:00:00-05:00"), g("before", "2026-12-24T23:59:59-05:00"), g("after", "2026-12-25T21:00:00-08:00")
in2 = g("in2", "2026-12-25T23:59:00-05:00", '<b>&"')
old, made, waited, latecomer = l("old", "2026-11-01T00:00:00+00:00"), l("made", "2026-12-25T12:00:00+00:00"), l("waited", "2026-12-01T12:00:00+00:00"), l("latecomer", "2026-12-25T12:00:00+00:00")
s = lambda at, jobs, read=(G, L): {"at": at, "read": list(read), "jobs": jobs}
snaps = [s("2026-12-25T04:45:00Z", [before, old]), s("2026-12-25T18:00:00Z", [before, old, in1, made, waited]), s("2026-12-26T05:30:00Z", [before, old, in2, made, after]), s("2026-12-26T09:00:00Z", [before, old, in2, after, latecomer])]
p = {x["id"].split("/")[1]: x for x in b.choose(snaps, "2026-12-25")}
assert set(p) == {"in1", "in2", "made", "waited"}, set(p)       # in1 was closed again the same day and is still found
assert not p["in1"]["open"] and p["in2"]["open"] and not p["made"]["open"] and p["waited"]["time"] is None and p["in1"]["company"] == "Acme"
assert "waited" not in {x["id"].split("/")[1] for x in b.choose([s("2026-12-25T04:45:00Z", [old], [G])] + snaps[1:], "2026-12-25")}  # its board wasn't read before the day
assert all(x["open"] for x in b.choose(snaps[:3] + [s("2026-12-26T09:00:00Z", [], [])], "2026-12-25"))
assert not b.choose([s("2026-12-25T18:00:00Z", [g("x", "2026-12-25T12:00:00-05:00", url="javascript:alert(1)"), g("t", "2026-12-25T12:00:00-05:00", "Test Job")])], "2026-12-25")
with open(os.path.join(H, "page.txt"), encoding="utf-8") as f: t = f.read()
made, posts, firms = b.make(snaps, "2026-12-25", {G + "/in2": "Why & how"}, t, [G, L, "lever:never-read"])
page = made["index.html"]
assert "{{" not in page and "2 companies posted a job on Christmas Day" in page and "&lt;b&gt;" in page and "<b>&" not in page.split("<main")[1].replace("<b>&lt;", "") and page.count("<circle") == 3 and "Why &amp; how" in page and "closed since" in page
assert "scheduled" in page and "Ashby" not in page and "/visits.js" in page and "Rentley" in page
assert made["jobs-posted-2026-12-25.csv"].count("\n") == 5
ask = {r[0]: r for r in b.asked(snaps, posts, [G, L, "lever:never-read"], "2026-12-25")}
assert ask["Acme"] == ["Acme", "a", 3, 2] and ask["Never Read"] == ["Never Read", "never-read", 0, 0], ask
assert 'data-c="a"' in page and "&lt;b&gt;" in page.split('class="star"')[1][:200] and "11:59 p.m. in New York" in page and "4 times around" in page and "1 times" not in page
assert "still counts" not in page and "Friday before" not in page                      # nothing kept from 18 December here
fri = [G, "fri", "Acme", "Old", "", "2026-12-18T09:00:00-05:00", "https://x.example/2"]
again = [dict(x, jobs=x["jobs"] + [fri]) for x in snaps]
assert "1 post from Christmas Day is still open, against 1 from the Friday before (more" in b.make(again, "2026-12-25", {}, t)[0]["index.html"]
half = {r[0]: r for r in b.asked(snaps[:2] + [s("2026-12-26T05:30:00Z", [], [G])], posts, [G, L], "2026-12-25")}
assert half["Bee"][2] == 0 and half["Acme"][2] == 2, half                                # not read after the day: no "none seen"
abroad = b.make(snaps, "2026-12-25", {G + "/in2": ["Why", "Asia/Tokyo", "Tokyo"]}, t)[0]["index.html"]
assert "1:59 p.m. on Saturday in Tokyo" in abroad and "I follow 3 public" in page and page.count("This doesn't show that anyone was at work") == 2
old_name, new_name = g("n1", "2026-12-25T10:00:00-05:00", c="Old Co"), g("n2", "2026-12-25T11:00:00-05:00", c="New Co")
ren = [s("2026-12-25T18:00:00Z", [old_name]), s("2026-12-26T05:30:00Z", [new_name])]
assert {x["company"] for x in b.choose(ren, "2026-12-25")} == {"New Co"}
two = [s("2026-12-25T18:00:00Z", [old_name, new_name]), s("2026-12-26T05:30:00Z", [new_name])]    # two names on one board at once stay two
rows = b.asked(two, b.choose(two, "2026-12-25"), [G], "2026-12-25")
assert {r[0]: r[3] for r in rows if r[3]} == {"Old Co": 1, "New Co": 1} and len({r[1] for r in rows}) == 3, rows
for x in (ren, two):
    b.make(x, "2026-12-25", {}, t)
G2 = "greenhouse:a2"
twin = [s("2026-12-26T05:30:00Z", [before, [G2, "z", "Acme", "Z", "", "2026-12-20T09:00:00-05:00", "https://x.example/3"]], [G]), ]
assert [r[2] for r in b.asked(twin, [], [G, G2], "2026-12-25")] == [0]                    # one of its two boards wasn't read
b.FEW = 20
lines = {x["id"]: "Line " + x["id"] for x in b.choose(snaps, "2026-12-25")}
lines[G + "/in2"] = ["Late there", "Asia/Tokyo", "Tokyo"]
quiet = b.make(snaps, "2026-12-25", lines, t)[0]["index.html"]
assert "{{" not in quiet and "Only <em>2</em> companies" in quiet and "<circle" not in quiet and "All 4 of them" in quiet and quiet.count("<p>Line ") == 3 and "1:59 p.m. on Saturday in Tokyo" in quiet
assert quiet.index("Beside the days") < quiet.index("All 4 of them") and quiet.count("Beside the days") == 1 and 'class="firms" hidden' in quiet
print("all good")
