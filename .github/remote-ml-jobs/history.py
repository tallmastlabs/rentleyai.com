#!/usr/bin/env python3
"""Keeps what the job boards show each day, from the reading build.py has already made: no request of its own.
It lives in .github/job-history, no page shows it. One small file a day: the first holds every open job, the later ones only what is new, changed or gone.

Kept: board, the post's id, title, place, the board's own posting date and, on Greenhouse, the number of the job behind the post
(a second post for the same job is a repost). Never the text of a post. Greenhouse and Lever only, never Ashby.

  history.py <folder>     what the saved days say so far
"""
import collections, datetime as dt, glob, gzip, json, os, sys


def jobs(board, status, data):
    """{id: [title, place, posted, job number]} for one board's answer, or None when it can't be trusted."""
    green = board.startswith("greenhouse:")
    found = (data.get("jobs") if isinstance(data, dict) else None) if green else data
    if status != 200 or not isinstance(found, list) or not all(isinstance(j, dict) and j.get("id") is not None for j in found):
        return None
    clean = lambda v: " ".join(str(v or "").split())
    if green:
        return {str(j["id"]): [clean(j.get("title")), clean((j.get("location") or {}).get("name")), j.get("first_published"), j.get("internal_job_id")] for j in found}
    place = lambda c: clean(" | ".join(c.get("allLocations") or [c.get("location") or ""]))
    return {str(j["id"]): [clean(j.get("text")), place(j.get("categories") or {}), j.get("createdAt"), None] for j in found}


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
    return now


def record(boards, answer, today, folder):
    """Writes today's file, or says why it didn't. answer(board) gives (status, data). The first good reading of a day stays."""
    path = os.path.join(folder, "days", today + ".json.gz")
    if os.path.exists(path):
        print("job history: %s is saved already" % today)
        return
    old, out = open_jobs(folder), {"date": today, "at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "read": 0, "open": 0, "unread": {}, "new": {}, "changed": {}, "gone": {}}
    for b in boards:
        status, data = answer(b)
        now = jobs(b, status, data)
        if now is None:
            out["unread"][b] = status
            continue
        was = old.get(b, {})
        out["read"] += 1
        out["open"] += len(now)
        for part, found in (("new", {i: j for i, j in now.items() if i not in was}), ("changed", {i: j for i, j in now.items() if i in was and was[i] != j}), ("gone", [i for i in was if i not in now])):
            if found:
                out[part][b] = found
    if out["read"] < 0.8 * len(boards):
        return "only %d of %d boards answered" % (out["read"], len(boards))
    body = gzip.compress(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "wb") as f:
        f.write(body)
    os.replace(path + ".part", path)
    count = lambda part: sum(map(len, out[part].values()))
    print("job history: %s, %d of %d boards, %d jobs open, %d new, %d changed, %d gone, %d bytes" % (today, out["read"], len(boards), out["open"], count("new"), count("changed"), count("gone"), len(body)))


def lives(folder):
    """Every post: board, id, title, place, posted, job number, first and last day seen, the day it was missing (or None), and how often its own posting date moved."""
    out, live, last = {}, collections.defaultdict(set), {}
    boards = set()
    for d in days(folder):
        for b, ids in d["gone"].items():
            for i in ids:
                out[b, i]["gone"] = d["date"]
                live[b].discard(i)
        for part in ("new", "changed"):
            for b, found in d[part].items():
                boards.add(b)
                for i, (title, place, posted, number) in found.items():
                    r = out.setdefault((b, i), {"board": b, "id": i, "first": d["date"], "redated": 0, "back": 0})
                    r["redated"] += "posted" in r and r["posted"] != posted
                    r["back"] += part == "new" and "gone" in r and r["gone"] is not None
                    r.update(title=title, place=place, posted=posted, number=number, gone=None)
                    live[b].add(i)
        for b in boards - set(d["unread"]):
            for i in live[b]:
                out[b, i]["last"] = d["date"]
    return list(out.values())


def reposts(found):
    """Pairs (older post, newer post): the same Greenhouse job, or the same title and place at one company, posted again after the older post was gone."""
    same, out = collections.defaultdict(list), []
    for r in sorted(found, key=lambda r: r["first"]):
        key = (r["board"], r["number"], r["place"].lower()) if r["number"] else (r["board"], r["title"].lower(), r["place"].lower())
        out += [(o, r) for o in same[key] if o["gone"] and o["gone"] <= r["first"]][-1:]
        same[key].append(r)
    return out


if __name__ == "__main__":
    all_days = list(days(sys.argv[1]))
    found = lives(sys.argv[1])
    for d in all_days:
        print(d["date"], "boards read", d["read"], "open", d["open"], *(x for p in ("new", "changed", "gone") for x in (p, sum(map(len, d[p].values())))), "unread", len(d["unread"]))
    print("posts seen", len(found), "| gone", sum(bool(r["gone"]) for r in found), "| own date moved", sum(r["redated"] > 0 for r in found), "| came back under the same id", sum(r["back"] > 0 for r in found), "| posted again as a new post", len(reposts(found)))
