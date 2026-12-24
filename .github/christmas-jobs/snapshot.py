#!/usr/bin/env python3
"""Reads the same public Greenhouse and Lever job boards as the daily lists and prints what is open right now, packed, into the run's log.
Run several times over 25 December 2026 for one page: which companies posted a job on Christmas Day. Writes and publishes nothing.

Kept: every open Lever job (Lever only says when a job was created, so one that is new on the board shows by comparing two readings),
and the Greenhouse jobs first published since 18 December."""
import base64, concurrent.futures, datetime as dt, importlib.util, json, os, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("build", os.path.join(HERE, "..", "remote-ml-jobs", "build.py"))
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
SINCE = "2026-12-18"


def snapshot(boards, get):
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        answers = list(zip(boards, pool.map(lambda x: get(b.list_url(x)), boards)))
    read, jobs = [], []
    for board, (status, data) in answers:
        green = board.startswith("greenhouse:")
        found = (data.get("jobs") if isinstance(data, dict) else None) if green else data
        if status != 200 or not isinstance(found, list):
            continue
        read.append(board)
        for j in found:
            if not isinstance(j, dict):
                continue
            if green:
                if str(j.get("first_published") or "") >= SINCE:
                    jobs.append([board, str(j.get("id")), b.text(j.get("company_name")), b.text(j.get("title")), b.text((j.get("location") or {}).get("name")), j["first_published"], j.get("absolute_url")])
            else:
                c = j.get("categories") or {}
                jobs.append([board, str(j.get("id")), b.NAMES.get(board) or board.split(":")[1].replace("-", " ").title(), b.text(j.get("text")),
                             b.text(" | ".join(c.get("allLocations") or [c.get("location") or ""])), j.get("createdAt"), j.get("hostedUrl")])
    return {"at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "read": read, "jobs": jobs}


def pack(v):
    return base64.b64encode(zlib.compress(json.dumps(v, ensure_ascii=False).encode(), 9)).decode()


def unpack(v):
    return json.loads(zlib.decompress(base64.b64decode(v)))


if __name__ == "__main__":
    if not all(map(b.allowed, (b.list_url("greenhouse:stripe"), b.list_url("lever:spotify")))):
        sys.exit("STOPPED: a job service's robots.txt no longer allows this")
    with open(os.path.join(HERE, "..", "remote-ml-jobs", "boards.txt"), encoding="utf-8") as f:
        boards = f.read().split()
    out = snapshot(boards, b.fetch)
    print("%s: %d of %d boards read, %d jobs kept" % (out["at"], len(out["read"]), len(boards), len(out["jobs"])))
    line = pack(out)
    for i in range(0, len(line), 4000):
        print("SNAP " + line[i:i + 4000])
    if len(out["read"]) < 0.8 * len(boards):
        sys.exit("Too few boards answered")
