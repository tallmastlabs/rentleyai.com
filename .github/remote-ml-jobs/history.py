#!/usr/bin/env python3
"""Keeps what the job boards show each day, from the reading build.py has already made: no request of its own.
It lives in .github/job-history, no page shows it. One small file a day: the first holds every open job, the later ones only what is new, changed or gone.

Kept for each post, in this order (FIELDS): title, place, the board's own posting date, the number of the job behind the post (Greenhouse;
a second post for the same job is a repost), the company's own job number, workplace type, team, kind of contract, pay and, last, when the board
says the post was edited. The day's list of boards read is kept too. Never the text of a post. Greenhouse and Lever only, never Ashby.

  history.py <folder>     what the saved days say so far
"""
import collections, datetime as dt, glob, gzip, json, os, re, sys

FIELDS = "title place posted number requisition workplace team contract pay edited".split()


def jobs(board, status, data):
    """{id: [FIELDS]} for one board's answer, or None when it can't be trusted. A field that looks odd is left empty."""
    green = board.startswith("greenhouse:")
    found = (data.get("jobs") if isinstance(data, dict) else None) if green else data
    if status != 200 or not isinstance(found, list) or not all(isinstance(j, dict) and j.get("id") is not None for j in found):
        return None
    clean = lambda v: " ".join(str(v or "").split())
    a_dict = lambda v: v if isinstance(v, dict) else {}
    a_list = lambda v: v if isinstance(v, list) else []
    out = {}
    for j in found:
        if green:
            kind = " ".join(clean(m.get("value")) for m in a_list(j.get("metadata")) if isinstance(m, dict) and re.search(r"location type|workplace", str(m.get("name")), re.I))
            row = [clean(j.get("title")), clean(a_dict(j.get("location")).get("name")), j.get("first_published"), j.get("internal_job_id"), j.get("requisition_id"), kind, "", "", None, j.get("updated_at")]
        else:
            c, pay = a_dict(j.get("categories")), a_dict(j.get("salaryRange"))
            row = [clean(j.get("text")), clean(" | ".join(map(clean, a_list(c.get("allLocations")) or [c.get("location")]))), j.get("createdAt"), None, None, clean(j.get("workplaceType")),
                   clean(" / ".join(clean(c[k]) for k in ("department", "team") if c.get(k))), clean(c.get("commitment")), [pay.get(k) for k in ("min", "max", "currency", "interval")] if pay else None, None]
        out[str(j["id"])] = row
    return out


def days(folder):
    for path in sorted(glob.glob(os.path.join(folder, "days", "*.json.gz"))):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            yield json.load(f)


def open_jobs(folder):
    """What was open at the last saved day: {board: {id: [...]}}. A board that didn't answer keeps what it had."""
    now = collections.defaultdict(dict)
    for d in days(folder):
        for b, ids in d["gone"].items():
            for i in ids:
                now[b].pop(i, None)
        for part in ("new", "changed"):
            for b, found in d[part].items():
                now[b].update(found)
        for b, found in d["edited"].items():
            for i, when in found.items():
                now[b][i][-1] = when
    return now


def record(boards, answer, today, folder):
    """Writes today's file, or says why it didn't. answer(board) gives (status, data). The first good reading of a day stays."""
    path = os.path.join(folder, "days", today + ".json.gz")
    if os.path.exists(path):
        print("job history: %s is saved already" % today)
        return
    old, out = open_jobs(folder), {"date": today, "at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "read": [], "open": 0, "unread": {}, "new": {}, "changed": {}, "edited": {}, "gone": {}}
    for b in boards:
        status, data = answer(b)
        now = jobs(b, status, data)
        if now is None:
            out["unread"][b] = status
            continue
        was = old.get(b, {})
        out["read"].append(b)
        out["open"] += len(now)
        both = [i for i in now if i in was]
        for part, found in (
            ("new", {i: now[i] for i in now if i not in was}),
            ("changed", {i: now[i] for i in both if was[i][:-1] != now[i][:-1]}),
            ("edited", {i: now[i][-1] for i in both if was[i][:-1] == now[i][:-1] and was[i][-1] != now[i][-1]}),  # only the board's edit date moved
            ("gone", [i for i in was if i not in now]),
        ):
            if found:
                out[part][b] = found
    if len(out["read"]) < 0.8 * len(boards):
        return "only %d of %d boards answered" % (len(out["read"]), len(boards))
    body = gzip.compress(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        with open(path + ".part", "wb") as f:
            f.write(body)
        os.replace(path + ".part", path)
    finally:
        if os.path.exists(path + ".part"):
            os.remove(path + ".part")
    count = lambda part: sum(map(len, out[part].values()))
    print("job history: %s, %d of %d boards, %d jobs open, %d new, %d changed, %d edited, %d gone, %d bytes" % (today, len(out["read"]), len(boards), out["open"], count("new"), count("changed"), count("edited"), count("gone"), len(body)))


def lives(folder):
    """Every post: FIELDS, board, id, first and last day seen, `before` (the last day its board was read without it; None = it was already open
    when we first read that board, so its start is unknown), the day it was missing (or None), and how often its posting date or edit date moved."""
    out, live, last = {}, collections.defaultdict(set), {}
    for d in days(folder):
        for b, ids in d["gone"].items():
            for i in ids:
                out[b, i]["gone"] = d["date"]
                live[b].discard(i)
        for part in ("new", "changed"):
            for b, found in d[part].items():
                for i, row in found.items():
                    new = dict(zip(FIELDS, row))
                    r = out.setdefault((b, i), {"board": b, "id": i, "first": d["date"], "before": last.get(b), "redated": 0, "edits": 0, "back": 0})
                    r["redated"] += "posted" in r and r["posted"] != new["posted"]
                    r["edits"] += "edited" in r and r["edited"] != new["edited"]
                    r["back"] += part == "new" and r.get("gone") is not None
                    r.update(new, gone=None)
                    live[b].add(i)
        for b, found in d["edited"].items():
            for i, when in found.items():
                out[b, i]["edited"] = when
                out[b, i]["edits"] += 1
        for b in d["read"]:  # a board we didn't read, or no longer read, says nothing about its posts
            last[b] = d["date"]
            for i in live[b]:
                out[b, i]["last"] = d["date"]
    return list(out.values())


def reposts(found):
    """Pairs (older post, newer post): the same Greenhouse job, or the same title, at the same company and place, posted again after the older post was gone.
    A post counts as the older one once."""
    same, out = collections.defaultdict(list), []
    for r in sorted(found, key=lambda r: r["first"]):
        key = (r["board"], r["number"] or r["title"].lower(), r["place"].lower())
        older = [o for o in same[key] if o["gone"] and o["gone"] <= r["first"]]
        if older:
            out.append((older[-1], r))
            same[key].remove(older[-1])
        same[key].append(r)
    return out


if __name__ == "__main__":
    all_days = list(days(sys.argv[1]))
    found = lives(sys.argv[1])
    for d in all_days:
        print(d["date"], "boards read", len(d["read"]), "open", d["open"], *(x for p in ("new", "changed", "edited", "gone") for x in (p, sum(map(len, d[p].values())))), "unread", len(d["unread"]))
    print("posts seen", len(found), "| gone", sum(bool(r["gone"]) for r in found), "| start known", sum(r["before"] is not None for r in found), "| own date moved", sum(r["redated"] > 0 for r in found), "| came back under the same id", sum(r["back"] > 0 for r in found), "| posted again as a new post", len(reposts(found)))
