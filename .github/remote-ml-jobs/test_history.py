#!/usr/bin/env python3
"""Checks for history.py with made-up boards. No network."""
import importlib.util, os, sys, tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


h, b = load("history"), load("build")
G, L, BOARDS = "greenhouse:acme", "lever:some-co", ["greenhouse:acme", "lever:some-co", "greenhouse:c", "greenhouse:d", "greenhouse:e"]
gh = lambda i, title="Engineer", posted="2026-12-20T10:00:00-05:00", number=70, edited="e1": {"id": i, "title": title, "location": {"name": "Oslo"}, "first_published": posted, "internal_job_id": number, "requisition_id": "R-1", "updated_at": edited, "metadata": [{"name": "Workplace Type", "value": "Hybrid"}], "content": "SECRET TEXT"}
lv = lambda i, title="Cook": {"id": i, "text": title, "categories": {"location": "Rome", "team": "Kitchen", "commitment": "Full-time"}, "workplaceType": "onsite", "salaryRange": {"min": 1, "max": 2, "currency": "EUR", "interval": "year"}, "createdAt": 1766500000000, "descriptionPlain": "SECRET TEXT"}


def day(folder, today, green, lever, boards=BOARDS):
    get = {G: green, L: lever}
    return h.record(boards, lambda x: get.get(x, (200, {"jobs": []})), today, folder)


with tempfile.TemporaryDirectory() as t:
    ok = lambda *j: (200, {"jobs": list(j)})
    assert day(t, "2026-12-25", ok(gh(1), gh(2, "Nurse", number=71), gh(3, "Pilot", number=72)), (200, [lv("a"), lv("b", "Baker")])) is None
    # 1 gets a new date, 2 is gone, Lever doesn't answer
    assert day(t, "2026-12-26", ok(gh(1, posted="2026-12-26T01:00:00Z"), gh(3, "Pilot", number=72)), (0, None)) is None
    # a second reading on one day changes nothing
    assert day(t, "2026-12-26", ok(), (200, [])) is None
    # 2 comes back as post 9, "a" is gone and "c" is the same job again
    assert day(t, "2026-12-27", ok(gh(1, posted="2026-12-26T01:00:00Z"), gh(3, "Pilot", number=72, edited="e2"), gh(9, "Nurse", number=71), gh(10, "Nurse", number=71)), (200, [lv("c"), lv("b", "Baker")])) is None
    # a bad day writes nothing; an odd answer is not an empty board
    assert "only 3 of 5" in h.record(BOARDS, lambda x: (0, None) if x in (G, L) else (200, {"jobs": []}), "2026-12-28", t)
    assert day(t, "2026-12-29", (200, {"error": "x"}), (200, [lv("b", "Baker")])) is None
    names = sorted(os.listdir(os.path.join(t, "days")))
    assert names == ["2026-12-%d.json.gz" % d for d in (25, 26, 27, 29)], names
    d = list(h.days(t))
    assert "SECRET" not in str(d) and d[1]["new"] == {} and list(d[1]["changed"][G]) == ["1"] and d[1]["gone"] == {G: ["2"]} and d[1]["unread"] == {L: 0} and d[3]["unread"] == {G: 200}
    assert d[0]["new"][G]["1"] == ["Engineer", "Oslo", "2026-12-20T10:00:00-05:00", 70, "R-1", "Hybrid", "", "", None, "e1"]
    assert d[0]["new"][L]["a"] == ["Cook", "Rome", 1766500000000, None, None, "onsite", "Kitchen", "Full-time", [1, 2, "EUR", "year"], None]
    assert d[2]["edited"] == {G: {"3": "e2"}} and d[2]["changed"] == {} and G in d[2]["read"] and h.open_jobs(t)[G]["3"][-1] == "e2"
    assert set(h.open_jobs(t)[G]) == {"1", "3", "9", "10"} and set(h.open_jobs(t)[L]) == {"b"}
    r = {(x["board"], x["id"]): x for x in h.lives(t)}
    assert (r[G, "1"]["redated"], r[G, "1"]["last"], r[G, "1"]["gone"]) == (1, "2026-12-27", None)
    assert (r[G, "2"]["first"], r[G, "2"]["last"], r[G, "2"]["gone"]) == ("2026-12-25", "2026-12-25", "2026-12-26")
    assert (r[G, "1"]["before"], r[G, "9"]["before"], r[L, "c"]["before"], r[G, "3"]["edits"]) == (None, "2026-12-26", "2026-12-25", 1)
    assert (r[L, "a"]["last"], r[L, "a"]["gone"], r[L, "b"]["last"]) == ("2026-12-25", "2026-12-27", "2026-12-29")
    assert sorted((o["id"], n["id"]) for o, n in h.reposts(list(r.values()))) == [("2", "9"), ("a", "c")]
    # the same id again after a gap
    assert day(t, "2026-12-30", ok(gh(1, posted="2026-12-26T01:00:00Z"), gh(2, "Nurse", number=71), gh(3, "Pilot", number=72)), (200, [])) is None
    assert {x["id"]: x["back"] for x in h.lives(t)}["2"] == 1
    # a board taken off the list: its posts stop being seen, they don't live on. A new one: its posts were there before us.
    assert h.record(["greenhouse:c", L, "greenhouse:new"], lambda x: (200, {"jobs": [gh(5)]}) if x == "greenhouse:new" else (200, [] if x == L else {"jobs": []}), "2026-12-31", t) is None
    r = {(x["board"], x["id"]): x for x in h.lives(t)}
    assert (r[G, "1"]["last"], r[G, "1"]["gone"], r["greenhouse:new", "5"]["before"]) == ("2026-12-30", None, None)

# one odd post costs nothing but its odd field, and a file that can't be put in place leaves nothing behind
odd = [dict(gh(1), location="Oslo", metadata=["x", None]), dict(gh(2), location=None)]
assert [j[:2] for j in h.jobs(G, 200, {"jobs": odd}).values()] == [["Engineer", ""], ["Engineer", ""]]
assert [j[1] for j in h.jobs(L, 200, [dict(lv("a"), categories=[1]), dict(lv("b"), categories={"allLocations": ["Rome", None, 3]}, salaryRange="x")]).values()] == ["", "Rome | | 3"]
assert h.jobs(G, 200, {"jobs": [None]}) is None and h.jobs(G, 404, None) is None
with tempfile.TemporaryDirectory() as t:
    real, os.replace = os.replace, lambda a, b: 1 / 0
    try:
        day(t, "2026-12-25", (200, {"jobs": []}), (200, []))
        assert False
    except ZeroDivisionError:
        assert os.listdir(os.path.join(t, "days")) == []
    finally:
        os.replace = real

# the pages come out the same with and without it, also when it breaks
with tempfile.TemporaryDirectory() as t:
    many = [dict(gh(i, "ML Data Engineer Security %d" % i), location={"name": "Remote"}, company_name="Acme %d" % (i % 150), absolute_url="https://x.example/%d" % i) for i in range(300)]
    get = lambda u: (200, {"pay_input_ranges": []}) if "pay_transparency" in u else (200, {"jobs": many}) if "acme" in u else (200, [])
    made = []
    for name, keep in (("off", None), ("on", os.path.join(t, "h")), ("broken", os.path.join(t, "file"))):
        root = os.path.join(t, name)
        for one in b.LISTS + [b.HIRING]:
            os.makedirs(os.path.join(root, one["folder"]))
        with open(os.path.join(root, "sitemap.xml"), "w") as f:
            f.write("<x/>")
        with open(os.path.join(t, "file"), "w") as f:
            f.write("not a folder")
        os.environ.pop("JOB_HISTORY", None)
        if keep:
            os.environ["JOB_HISTORY"] = keep
        try:
            b.main(get, "2026-12-25", root, [G, L])
            assert name != "broken"
        except SystemExit as e:
            assert name == "broken" and "job history" in str(e) and "pages" not in str(e), e
        made.append({p: open(os.path.join(root, p), encoding="utf-8").read() for one in b.LISTS + [b.HIRING] for p in (one["folder"] + "/" + x for x in sorted(os.listdir(os.path.join(root, one["folder"]))))})
    import re
    same = [{p: re.sub(r"\b\d\d:\d\d\b", "", v) for p, v in m.items()} for m in made]  # /hiring-now/ shows the minute it was read
    assert len(same[0]) == 15 and same[0] == same[1] == same[2], len(same[0])
    assert h.open_jobs(os.path.join(t, "h"))[G]["5"][0] == "ML Data Engineer Security 5"
print("history checks passed")
