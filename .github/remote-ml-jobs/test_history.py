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
gh = lambda i, title="Engineer", posted="2026-12-20T10:00:00-05:00", number=70: {"id": i, "title": title, "location": {"name": "Oslo"}, "first_published": posted, "internal_job_id": number, "content": "SECRET TEXT"}
lv = lambda i, title="Cook": {"id": i, "text": title, "categories": {"location": "Rome"}, "createdAt": 1766500000000, "descriptionPlain": "SECRET TEXT"}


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
    assert day(t, "2026-12-27", ok(gh(1, posted="2026-12-26T01:00:00Z"), gh(3, "Pilot", number=72), gh(9, "Nurse", number=71)), (200, [lv("c"), lv("b", "Baker")])) is None
    # a bad day writes nothing; an odd answer is not an empty board
    assert "only 3 of 5" in h.record(BOARDS, lambda x: (0, None) if x in (G, L) else (200, {"jobs": []}), "2026-12-28", t)
    assert day(t, "2026-12-29", (200, {"error": "x"}), (200, [lv("b", "Baker")])) is None
    names = sorted(os.listdir(os.path.join(t, "days")))
    assert names == ["2026-12-%d.json.gz" % d for d in (25, 26, 27, 29)], names
    d = list(h.days(t))
    assert "SECRET" not in str(d) and d[1]["new"] == {} and list(d[1]["changed"][G]) == ["1"] and d[1]["gone"] == {G: ["2"]} and d[1]["unread"] == {L: 0} and d[3]["unread"] == {G: 200}
    assert set(h.open_jobs(t)[G]) == {"1", "3", "9"} and set(h.open_jobs(t)[L]) == {"b"}
    r = {(x["board"], x["id"]): x for x in h.lives(t)}
    assert (r[G, "1"]["redated"], r[G, "1"]["last"], r[G, "1"]["gone"]) == (1, "2026-12-27", None)
    assert (r[G, "2"]["first"], r[G, "2"]["last"], r[G, "2"]["gone"]) == ("2026-12-25", "2026-12-25", "2026-12-26")
    assert (r[L, "a"]["last"], r[L, "a"]["gone"], r[L, "b"]["last"]) == ("2026-12-25", "2026-12-27", "2026-12-29")
    assert sorted((o["id"], n["id"]) for o, n in h.reposts(list(r.values()))) == [("2", "9"), ("a", "c")]
    # the same id again after a gap
    assert day(t, "2026-12-30", ok(gh(1, posted="2026-12-26T01:00:00Z"), gh(2, "Nurse", number=71), gh(3, "Pilot", number=72)), (200, [])) is None
    assert {x["id"]: x["back"] for x in h.lives(t)}["2"] == 1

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
