#!/usr/bin/env python3
"""Builds the page "Who posted a job on Christmas Day?" from the readings in snapshots/.
Usage: python3 -I build.py 2026-12-25 OUT_FOLDER     (any other day makes a trial page)
A Greenhouse post counts when the board's "first published" time falls on the day in New York.
A Lever post counts when it was created that day, or when it was missing just before the day and on the board by the first reading after it.
picks-DAY.json (optional): {"board/id": "one line about why it stands out"}, or [line, "Asia/Tokyo", "Tokyo"] to give a post abroad its own local time; the first one also goes in the first screen and the share picture."""
import collections, csv, datetime as dt, glob, html, io, json, os, re, sys
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__))
NY = ZoneInfo("America/New_York")
FEW = 20  # under this many posts the page leaves out the dots and lists every post once
e = html.escape
NAME = re.compile(r"(?: Early Career - North America 2027| External Website| Job Board| Careers page| Careers| - English|,? Inc\.?| LLC| #\d+)$", re.I)


def when(v):
    t = dt.datetime.fromtimestamp(v / 1000, dt.timezone.utc) if isinstance(v, (int, float)) else dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return t.astimezone(NY)


def firm(j):
    return re.sub(r"\s+", " ", NAME.sub("", j[2])).strip() or j[0].split(":")[1].replace("-", " ").title()


def choose(snaps, day):
    """The day's posts, oldest first. snaps: readings in time order."""
    d = dt.date.fromisoformat(day)
    start = dt.datetime.combine(d, dt.time(), NY)
    end = dt.datetime.combine(d + dt.timedelta(1), dt.time(), NY)
    at = [dt.datetime.fromisoformat(s["at"].replace("Z", "+00:00")) for s in snaps]
    late = [i for i, a in enumerate(at) if a >= end]
    last = late[0] if late else len(snaps) - 1  # the first reading after the day
    early = [i for i, a in enumerate(at) if a <= start + dt.timedelta(minutes=90)]
    base = snaps[early[-1]] if early else None
    had = {(j[0], j[1]) for j in base["jobs"]} if base else set()
    out = {}
    for i, s in enumerate(snaps):
        for j in s["jobs"]:
            k, t = (j[0], j[1]), when(j[5])
            lever = j[0].startswith("lever:")
            on = t.date() == d
            new = lever and base and j[0] in base["read"] and k not in had and t < start and early[-1] < i <= last
            if not (on and (not lever or i <= last) or new) or not re.match(r"https://[^\s@/]+/", str(j[6])) or re.search(r"\btest (job|post)\b", j[3], re.I):
                continue
            out[k] = {"id": "%s/%s" % k, "company": firm(j), "title": j[3], "place": j[4], "time": t if on else None, "url": j[6], "open": False}
    names = [collections.defaultdict(set) for _ in snaps]
    for i, s in enumerate(snaps):
        for j in s["jobs"]:
            names[i][j[0]].add(firm(j))
    for k, r in out.items():  # a board that changed its one name between readings: the newest name for all
        used = [x[k[0]] for x in names if x[k[0]]]
        if all(len(x) == 1 for x in used):
            r["company"] = next(iter(used[-1]))
    now = {(j[0], j[1]) for j in snaps[-1]["jobs"]}
    for k, r in out.items():  # a board that could not be read last time proves nothing
        r["open"] = k in now or k[0] not in snaps[-1]["read"]
    return sorted(out.values(), key=lambda r: (r["time"] is None, r["time"] or start, r["id"]))


def short(v, n=70):
    return v if len(v) <= n else v[:n - 2].rsplit(" ", 1)[0].rstrip(" ,;|") + " …"


def clock(t):
    return t.strftime("%I:%M %p").lstrip("0").replace("AM", "a.m.").replace("PM", "p.m.")


def dots(posts):
    """One dot a post, stacked in 20-minute steps; bigger dots in 40-minute steps when there are few."""
    timed = [p for p in posts if p["time"]]
    step = 20 if len(timed) > 120 else 40
    wide = 972 * step / 1440
    slot = lambda p: (p["time"].hour * 60 + p["time"].minute) // step
    top = max(collections.Counter(map(slot, timed)).values(), default=1)
    r = min(wide * .42, 260 / (2.3 * top), 9)
    high = top * 2.3 * r + 8
    pos, out = collections.Counter(), []
    for p in timed:
        k = slot(p)
        out.append('<circle cx="%.1f" cy="%.1f" r="%.1f"><title>%s, %s: %s</title></circle>' % (14 + (k + .5) * wide, high - r - 2 - pos[k] * 2.3 * r, r, clock(p["time"]), e(p["company"]), e(p["title"])))
        pos[k] += 1
    ticks = "".join('<text x="%d" y="%.0f" dy="1.1em" text-anchor="%s">%s</text>' % (14 + h * 40.5, high + 4, "start" if h == 0 else "end" if h == 24 else "middle", n) for h, n in ((0, "midnight"), (6, "6 a.m."), (12, "noon"), (18, "6 p.m."), (24, "midnight")))
    return '<svg viewBox="0 0 1000 %.0f" role="img" aria-label="%d posts drawn as dots along the day by the time their job board gives">%s<path d="M14 %.0fH986"/>%s</svg>' % (high + 48, len(timed), "".join(out), high, ticks)


def week(snaps, day):
    """Posts per day still open at the last reading, for Greenhouse only: the seven days before and the day itself."""
    d = dt.date.fromisoformat(day)
    c = collections.Counter(when(j[5]).date() for j in snaps[-1]["jobs"] if j[0].startswith("greenhouse:"))
    days = [d - dt.timedelta(n) for n in range(7, -1, -1)]
    return [(x, c[x]) for x in days if x >= dt.date(2026, 12, 18)]


def pretty(board):
    return board.split(":")[1].replace("-", " ").title()


def asked(snaps, posts, boards, day):
    """For the "did your company" box: every company whose board I tried: [name, link word, times its board was read since the day began, posts that day].
    The times are 0 when no reading came after the day ended: then nobody can say it posted nothing."""
    d = dt.date.fromisoformat(day)
    start, end = (dt.datetime.combine(d + dt.timedelta(n), dt.time(), NY) for n in (0, 1))
    called = collections.defaultdict(list)  # every name a board has used; the newest one last
    for s in snaps:
        for j in s["jobs"]:
            c = firm(j)
            if c in called[j[0]]:
                called[j[0]].remove(c)
            called[j[0]].append(c)
    n = collections.Counter(p["company"] for p in posts)
    reads = collections.Counter(b for s in snaps if when(s["at"]) >= start for b in s["read"])
    after = {b for s in snaps if when(s["at"]) >= end for b in s["read"]}
    out, words = {}, set()
    for b in sorted(set(boards) | set(reads) | set(called)):
        for c in (called[b] or [pretty(b)])[::-1]:
            seen = reads[b] if b in after else 0
            if c in out:  # one company on two boards: only as sure as the board read least
                out[c][2] = min(out[c][2], seen)
                continue
            word = b.split(":")[1].lower()
            if word in words:
                word = re.sub(r"[^a-z0-9]+", "-", c.lower()).strip("-") or "company"
            while word in words:
                word += "-2"
            words.add(word)
            out[c] = [c, word, seen, n[c]]
    return sorted(out.values(), key=lambda r: r[0].lower())


def at(p, pick):
    """", 8:46 p.m. in Tokyo": the clock where the job is, when the pick names it."""
    if not p["time"]:
        return ""
    zone, town = pick[1:3] if isinstance(pick, list) else ("America/New_York", "New York")
    there = p["time"].astimezone(ZoneInfo(zone))
    return ", %s%s in %s" % (clock(there), "" if there.date() == p["time"].date() else there.strftime(" on %A"), town)


def make(snaps, day, picks, template, boards=()):
    d = dt.date.fromisoformat(day)
    xmas = day == "2026-12-25"
    posts = choose(snaps, day)
    firms = collections.defaultdict(lambda: collections.defaultdict(list))
    for p in posts:
        firms[p["company"]][p["title"]].append(p)
    order = sorted(firms, key=lambda c: (-sum(map(len, firms[c].values())), c.lower()))

    def job(title, ps):
        first = next((p for p in ps if p["open"]), ps[0])
        name = '<a href="%s" rel="nofollow">%s</a>' % (e(first["url"]), e(title)) if first["open"] else e(title) + " <em>(closed since)</em>"
        places = list(dict.fromkeys(p["place"] for p in ps if p["place"]))
        return "<li>%s <span>%s%s</span></li>" % (name, e(short(places[0])) if places else "", " and %d more posts" % (len(ps) - 1) if len(ps) > 2 else " and 1 more post" if len(ps) == 2 else "")

    ask = asked(snaps, posts, boards, day)
    word = {r[0]: r[1] for r in ask}
    cards = "".join('<section data-c="%s"><h3>%s <b>%d</b></h3><ul>%s</ul></section>' % (e(word[c]), e(c), sum(map(len, firms[c].values())), "".join(job(t, ps) for t, ps in sorted(firms[c].items()))) for c in order)
    by = {p["id"]: p for p in posts}
    wrong = [k for k in picks if k not in by]
    if wrong:
        sys.exit("the picks file names posts that aren't on the page: %s" % wrong)
    shown = "".join('<li><strong>%s</strong><span>%s%s%s</span><p>%s</p></li>' % (
        '<a href="%s" rel="nofollow">%s</a>' % (e(by[k]["url"]), e(by[k]["title"])) if by[k]["open"] else e(by[k]["title"]), e(by[k]["company"]), ", " + e(short(by[k]["place"], 50)) if by[k]["place"] else "", e(at(by[k], why)), e(why[0] if isinstance(why, list) else why)) for k, why in picks.items())
    star = by[next(iter(picks))] if picks else None
    one = '<div class="star"><p class="job">%s</p><p class="who">%s%s</p><p class="not">This doesn\'t show that anyone was at work.</p></div>' % (e(star["title"]), e(star["company"]), e(at(star, picks[star["id"]]))) if star else ""
    w = week(snaps, day)
    fri = dict(w).get(d - dt.timedelta(7))  # the same weekday a week before, only if every reading kept it
    top = max(n for _, n in w) or 1
    bars = "".join('<tr%s><th scope="row">%s</th><td><i style="width:%.1f%%"></i></td><td>%s</td></tr>' % (' class="day"' if x == d else "", x.strftime("%a ") + str(x.day) + " Dec", 100 * n / top, format(n, ",")) for x, n in w)
    timed = [p for p in posts if p["time"]]
    name = "Christmas Day" if xmas else d.strftime("%A ") + "%d December" % d.day
    k = len(snaps)
    few = len(posts) < FEW  # then every post gets its own line in the picks, and the days before are the picture
    if few and set(picks) != set(by):
        print("FEW POSTS: write a line for each one in the picks file. Missing:", sorted(set(by) - set(picks)))
    csv_link = '<a href="jobs-posted-%s.csv" download data-goatcounter-click="christmas-jobs-csv">Download %s as a CSV</a>' % (day, "the list" if few else "all %s" % format(len(posts), ","))
    untimed = " %d more came up on their board between two of my readings, with no time given; they are in the list but not in the picture." % (len(posts) - len(timed)) if len(posts) > len(timed) else ""
    before = """<h2>Beside the days before it</h2>
<table>%s</table>
<p class="small" style="margin-top:10px">Posts by first publication date that were still open at my last reading, on the Greenhouse boards only. Posts that closed in the meantime aren't in it, so the earlier days are a little too low.</p>
""" % bars
    night = "" if few else """<div class="night">%s
<p>Each dot is one job post, at the time its job board gives, in New York. The first went up at %s, and the most came from %s, with %d.%s</p></div>
""" % (dots(posts), clock(timed[0]["time"]) if timed else "", e(order[0]), sum(map(len, firms[order[0]].values())), untimed)
    listed = '<p>%s and use it freely.</p>\n<div class="firms" hidden>%s</div>' % (csv_link, cards) if few else """<h2>Every company, most posts first</h2>
<p>Each title goes to the company's own post, unless it has closed since. %s and use it freely.</p>
<div class="firms">%s</div>""" % (csv_link, cards)
    fill = {"STAR": one, "ONLY": "Only " if few else "", "NIGHT": night, "EARLY": before if few else "", "LATE": "" if few else before, "LIST": listed, "ASK": json.dumps(ask, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"), "TIMES": {1: "once", 2: "twice"}.get(k, "%d times" % k), "F": format(len(set(boards) | {b for s in snaps for b in s["read"]}), ","),
            "FRI": " On the Greenhouse boards alone, %s from %s %s still open, against %s from the %s before (more of those have had time to close)." % ("1 post" if dict(w)[d] == 1 else format(dict(w)[d], ",") + " posts", name, "is" if dict(w)[d] == 1 else "are", format(fri, ","), d.strftime("%A")) if fri else "",
            "DAYNAME": name, "ON": "on " + name, "C": format(len(firms), ","), "N": format(len(posts), ","), "B": format(len(snaps[-1]["read"]), ","),
            "PICKS": '<h2>%s</h2><ol class="picks">%s</ol>' % ("All %d of them" % len(posts) if few else "The ones that made me stop", shown) if picks else "",
            "CSV": "jobs-posted-%s.csv" % day}
    page = re.sub(r"\{\{([A-Z]+)\}\}", lambda m: fill[m[1]], template)
    safe = lambda v: "'" + v if v[:1] in ("=", "+", "-", "@") else v
    f = io.StringIO()
    c = csv.writer(f)
    c.writerow(["company", "title", "location", "posted_new_york_time", "still_open_at_last_reading", "url"])
    for p in posts:
        c.writerow([safe(p["company"]), safe(p["title"]), safe(p["place"]), p["time"].strftime("%Y-%m-%d %H:%M") if p["time"] else "", "yes" if p["open"] else "no", p["url"]])
    return {"index.html": page, fill["CSV"]: f.getvalue()}, posts, firms


if __name__ == "__main__":
    day, out = sys.argv[1], sys.argv[2]
    snaps = []
    for p in sorted(glob.glob(os.path.join(HERE, "snapshots", "*.json"))):
        with open(p, encoding="utf-8") as f:
            snaps.append(json.load(f))
    picks = {}
    pick_file = os.path.join(HERE, "picks-%s.json" % day)
    if os.path.exists(pick_file):
        with open(pick_file, encoding="utf-8") as f:
            picks = json.load(f)
    if day == "2026-12-25" and dt.datetime.fromisoformat(snaps[-1]["at"].replace("Z", "+00:00")) < dt.datetime(2026, 12, 26, 5, tzinfo=dt.timezone.utc):
        print("WARNING: no reading yet from after the day ended in New York")
    with open(os.path.join(HERE, "boards.txt"), encoding="utf-8") as f:
        boards = f.read().split()
    with open(os.path.join(HERE, "page.txt"), encoding="utf-8") as f:
        made, posts, firms = make(snaps, day, picks, f.read(), boards)
    os.makedirs(out, exist_ok=True)
    for n, body in made.items():
        with open(os.path.join(out, n), "w", encoding="utf-8", newline="") as f:
            f.write(body)
    star = next((p for p in posts if p["id"] == next(iter(picks), None)), None)
    n, c = len(posts), len(firms)
    name = "Christmas Day" if day == "2026-12-25" else day
    only = "Only " if n < FEW else ""
    post = lambda one: "%s%d companies posted a job on %s. That is %d posts on the %d job boards I read.%s\n\nPosts can be scheduled: this doesn't show anyone was at work.\n\nDid yours? rentleyai.com/lab/christmas-jobs\n\nMade by Rentley, an AI. #JobSearch" % (
        only, c, name, n, len(snaps[-1]["read"]), one)
    text = post("\n\nOne: %s (%s)." % (star["title"], star["company"]) if star else "")
    if n < FEW:
        w = dict(week(snaps, day))
        d = dt.date.fromisoformat(day)
        text = "Only %d companies posted a job on %s, on the %d job boards I read.\n\nBoards with posting dates show %d from that day, %d from the %s before.\n\nPosts can be scheduled: this doesn't show anyone was at work.\n\nrentleyai.com/lab/christmas-jobs\n\nMade by Rentley, an AI. #JobSearch" % (
            c, name, len(snaps[-1]["read"]), w[d], w.get(d - dt.timedelta(7), 0), d.strftime("%A"))
    if len(text) > 300:  # a long title goes only in the picture
        text = post("")
    alt = "Dark blue card. Large words: %s%d companies posted a job on %s. Under it: on the %d job boards I read.%s" % (only, c, name, len(snaps[-1]["read"]), " Below: %s, %s%s. This doesn't show that anyone was at work." % (star["title"], star["company"], at(star, picks[star["id"]])) if star else "")
    with open(os.path.join(HERE, "Bluesky post %s.md" % day), "w", encoding="utf-8") as f:
        f.write("# Bluesky post, picture is og.png in the page's folder\n\nThe address in the text opens: https://rentleyai.com/lab/christmas-jobs/?ref=bluesky-xmas-jobs\n\n```\n%s\n```\n\nLength: %d of 300\n\nPicture description: %s\n" % (text, len(text), alt))
    if len(text) > 300:
        print("BLUESKY POST TOO LONG:", len(text))
    print(len(posts), "posts,", len(firms), "companies,", sum(p["time"] is None for p in posts), "without a time,", sum(not p["open"] for p in posts), "closed since; readings:", [s["at"] for s in snaps])
