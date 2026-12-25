#!/usr/bin/env python3
"""Rebuilds /remote-ml-jobs/, /remote-data-jobs/, /remote-security-jobs/, /hiring-now/, (junior.py) /junior-tech-jobs/ and (interns.py) /tech-internships/ from the companies' public job boards. Run once a day by .github/workflows/remote-ml-jobs.yml.

Sources: only Greenhouse's Job Board API and Lever's Postings API, both public and made for showing published jobs.
Never add Ashby: it does not support tools that aggregate its postings. Check another service's terms before adding it.
Any trouble with a list (too few boards answer, it shrinks by half) leaves that live page as it was and ends with an error; the other lists are still written.

  build.py            read the boards, write the files in the five folders
  build.py <file>     take the boards' answers from a JSON file instead (for tests)

With JOB_HISTORY set to a folder, the same reading is also kept there for later (history.py).
"""
import collections, concurrent.futures, csv, datetime as dt, functools, html, importlib.util, io, json, os, re, sys, threading, time, traceback, types, urllib.error, urllib.parse, urllib.request, urllib.robotparser
from email.utils import format_datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
AI = re.compile(r"\bAI\b|\bA\.I\.|artificial intelligence|machine learning|\bML\b|\bMLE\b|\bLLMs?\b|\bGen ?AI\b|\bgenerative\b|deep learning|\bagentic\b|\bNLP\b|computer vision|\bMLOps\b|\binference\b|foundation models?|large language|\bRLHF\b|reinforcement learning", re.I)
STATS = re.compile(r"data scien|causal|statistic|forecast", re.I)  # "inference" there means statistics
SURE = re.compile(r"\bAI\b|\bML\b|machine learning|LLM", re.I)
POOL = re.compile(r"talent (community|pool|network|pipeline)|general (application|interest|submission)|future (opportunit|opening|role)|expression of interest|join our talent|don.t see|\btest (job|post)", re.I)
REMOTE = re.compile(r"\bremote\b|anywhere|\bdistributed\b", re.I)
NOT_REMOTE = re.compile(r"\b(?:not|non|no)[ -]remote\b|\bin[ -]?office\b", re.I)
LABEL = re.compile(r"\bAI[- ](?:first|natives?|enabled|focus(?:ed)?)\b", re.I)  # "Payroll Specialist (AI First)" is a payroll job
# DBT is also a kind of therapy
DATA = re.compile(r"\bdata (?:engineer|analy|scien|architect|platform|infra|warehous|model|governance|quality|pipeline|integration|migration|lake|operations|visuali[sz])|\b(?:head|director|vp) of data(?! cent)\b|\btableau\b|\banalytics?\b|business intelligence|\bBI\b|\bETL\b|^(?!.*(?:therap|psycholog|counsel|licensed)).*\bdbt\b|\bbig data\b", re.I)
SECURITY = re.compile(r"\bsecurity\b|\bcyber|\bappsec\b|\binfosec\b|\b(?:dev)?secops\b|\bIAM\b|identity (?:and|&) access|\bred team|\bpen(?:etration)?[ -]?test|\bthreats?\b|\bvulnerabilit|\bdetection (?:engineer|(?:and|&) response)|\bincident respon|\bSOC (?:tier \d |L\d )?(?:analyst|engineer|manager|lead)|\bSIEM\b|\bGRC\b|\btrust (?:and|&) safety\b|\bmalware\b|\bbot detection\b", re.I)
# the word is there, the work isn't
NOT_SECURITY = re.compile(r"\bsecurity clearance\b|\b(?:national|homeland|social|food) security\b|\bsecurity (?:guard|deposit|master)\b|^(?!.*\b(?:information|systems?|cyber\w*|chief)\b).*\bsecurity officer\b", re.I)
AGENT = "rentley-remote-ml-jobs"
# Lever doesn't give a company's name, so an address that doesn't read as one gets it here
NAMES = {"lever:" + k: v for k, v in {
    "alltrails": "AllTrails", "angellist": "AngelList", "blablacar": "BlaBlaCar", "bosonai": "Boson AI", "canvasmedical": "Canvas Medical", "cfsenergy": "Commonwealth Fusion Systems",
    "charmindustrial": "Charm Industrial", "chirprobotics": "Chirp Robotics", "chownow": "ChowNow", "cred": "CRED", "diamondfoundry": "Diamond Foundry", "epwealth": "EP Wealth",
    "field-ai": "Field AI", "floqast": "FloQast", "goodleap": "GoodLeap", "includedhealth": "Included Health", "jamcity": "Jam City", "jumpcloud": "JumpCloud", "logrocket": "LogRocket",
    "lyrahealth": "Lyra Health", "matchgroup": "Match Group", "momsmeals": "Mom's Meals", "moonpay": "MoonPay", "morningbrew": "Morning Brew", "ninjavan": "Ninja Van",
    "offchainlabs": "Offchain Labs", "parallelwireless": "Parallel Wireless", "quantummetric": "Quantum Metric", "questanalytics": "Quest Analytics", "shopback-2": "ShopBack",
    "stackhawk": "StackHawk", "tri": "Toyota Research Institute", "upscale-ai": "Upscale AI", "zerotier": "ZeroTier"}.items()}
KEEP_DAYS = 3
# what some boards add to the company's name
LABELS = re.compile(r"^(?:Job Board|Careers at|Employment Opportunities at) | - (?:English|Linked ?In|Corporate|Campus Recruiting|Candidatos Externos)$| #\d+$| Careers(?: page)?$", re.I)


def wanted(title):
    title = LABEL.sub("", title)
    return bool(AI.search(title)) and not POOL.search(title) and not (STATS.search(title) and not SURE.search(title))


def data_work(title):
    return bool(DATA.search(title)) and not POOL.search(title)


def security_work(title):
    return bool(SECURITY.search(NOT_SECURITY.sub("", title))) and not POOL.search(title)


LISTS = [  # the AI list first: trouble with the others can't touch it
    {"key": "ml", "folder": "remote-ml-jobs", "words": "page.txt", "wanted": wanted, "name": "remote AI and ML jobs"},
    {"key": "data", "folder": "remote-data-jobs", "words": "page-data.txt", "wanted": data_work, "name": "remote data jobs"},
    {"key": "security", "folder": "remote-security-jobs", "words": "page-security.txt", "wanted": security_work, "name": "remote security jobs"},
]
SPACING = threading.Lock()


def fetch(url):
    """(status, JSON). 0 when it can't be read after three tries."""
    for i in range(3):
        if "lever.co/" in url:  # Lever's robots.txt asks for a second between requests
            with SPACING:
                time.sleep(1)
        try:
            q = urllib.request.Request(url, headers={"User-Agent": AGENT + "/1.0 (+https://rentleyai.com/remote-ml-jobs/)", "Accept": "application/json"})
            with urllib.request.urlopen(q, timeout=30) as r:
                return 200, json.loads(r.read(60_000_000))
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return e.code, None
            wait = e.headers.get("Retry-After", "")
            time.sleep(min(int(wait), 60) if wait.isdigit() else 2 ** (i + 1))
        except (OSError, ValueError):
            time.sleep(2 ** (i + 1))
    return 0, None


def allowed(url):
    """Whether the host's robots.txt lets us read this address. No such file means yes; one that can't be read means no."""
    try:
        q = urllib.request.Request(urllib.parse.urljoin(url, "/robots.txt"), headers={"User-Agent": AGENT + "/1.0"})
        with urllib.request.urlopen(q, timeout=30) as r:
            lines = r.read(500_000).decode("utf-8", "replace").splitlines()
    except urllib.error.HTTPError as e:
        print("robots.txt", url, e.code)
        return e.code in (404, 410)
    robots = urllib.robotparser.RobotFileParser()
    robots.parse(lines)
    print("robots.txt", url, robots.can_fetch(AGENT, url), lines[:6])
    return robots.can_fetch(AGENT, url)


def list_url(board):
    kind, slug = board.split(":", 1)
    slug = urllib.parse.quote(slug, safe="")
    return "https://boards-api.greenhouse.io/v1/boards/%s/jobs" % slug if kind == "greenhouse" else "https://api.lever.co/v0/postings/%s?mode=json" % slug


def pay_url(board, job):
    return "%s/%s?pay_transparency=true" % (list_url(board), urllib.parse.quote(job["id"], safe=""))


def moment(v):
    t = dt.datetime.fromtimestamp(v / 1000, dt.timezone.utc) if isinstance(v, (int, float)) else dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return t.astimezone(dt.timezone.utc)


def day(v):
    """A board's own time as YYYY-MM-DD, or None."""
    try:
        return moment(v).date().isoformat()
    except (ValueError, OverflowError, OSError, TypeError):
        return None


def text(v):
    return " ".join(html.unescape(str(v or "")).split())


def money(cur, lo, hi):
    """A yearly range, or nothing: an amount that can't be a yearly wage is an hourly or monthly one."""
    if isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and 20000 <= lo <= hi <= 5_000_000 and re.fullmatch(r"[A-Z]{3}", str(cur)):
        return "%s %s–%s" % (cur, format(int(lo), ","), format(int(hi), ","))
    return ""


def rows(board, data, wanted=wanted, anywhere=False):
    """The remote jobs (or, with anywhere, all jobs) with a wanted title in one board's answer."""
    kind, slug = board.split(":", 1)
    out = []
    for j in (data.get("jobs") if kind == "greenhouse" else data) or []:
        if kind == "greenhouse":
            place = " ".join(str(m.get("value") or "") for m in j.get("metadata") or [] if re.search(r"location type|workplace", str(m.get("name")), re.I))
            r = {"id": str(j.get("id")), "company": re.sub(r"(?: External Website| Job Board|,? Inc\.?| LLC)$", "", text(j.get("company_name"))) or slug, "title": text(j.get("title")), "location": text((j.get("location") or {}).get("name")),
                 "posted": day(j.get("first_published")), "url": j.get("absolute_url"), "pay": None}
        else:
            c, s = j.get("categories") or {}, j.get("salaryRange") or {}
            place = str(j.get("workplaceType") or "")
            r = {"id": str(j.get("id")), "company": NAMES.get(board) or slug.replace("-", " ").title(), "title": text(j.get("text")), "location": text(" | ".join(c.get("allLocations") or [c.get("location") or ""])),
                 "posted": day(j.get("createdAt")), "url": j.get("hostedUrl"), "pay": money(s.get("currency"), s.get("min"), s.get("max")) if "year" in str(s.get("interval")).lower() else ""}
        u = urllib.parse.urlsplit(str(r["url"] or ""))
        if re.search(r"[\s\x00-\x1f\x7f]", str(r["url"])):  # urlsplit would quietly drop a tab or a line break
            continue
        if not (r["posted"] and u.scheme == "https" and u.hostname and "@" not in u.netloc and wanted(r["title"])):
            continue
        if anywhere:
            r["at"] = moment(j.get("first_published") if kind == "greenhouse" else j.get("createdAt")).isoformat()
            out.append(r)
        elif (REMOTE.search(place) or REMOTE.search(r["location"])) and not NOT_REMOTE.search(place + " " + r["location"]):
            if not REMOTE.search(r["location"]):
                r["location"] = (r["location"] + " (marked remote)").strip()
            r["board"] = board
            out.append(r)
    return out


def pay(data):
    """The first yearly range Greenhouse shows for a job."""
    for p in (data or {}).get("pay_input_ranges") or []:
        said = "%s %s" % (p.get("title"), p.get("blurb"))
        if not re.search(r"hour|month|on.target|\bOTE\b", said, re.I):
            m = money(p.get("currency_type"), (p.get("min_cents") or 0) / 100, (p.get("max_cents") or 0) / 100)
            if m:
                return m
    return ""


def collect(boards, before, get, today, wanted=wanted):
    old = {(r["board"], r["id"]): r for r in before.get("jobs", [])}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        answers = dict(zip(boards, pool.map(lambda b: get(list_url(b)), boards)))
    jobs, read, lost = [], 0, []
    for b, (status, data) in answers.items():
        if status == 200 and isinstance(data, dict if b.startswith("greenhouse") else list):
            read += 1
            try:
                jobs += [dict(r, seen=today) for r in rows(b, data, wanted)]
                continue
            except (AttributeError, TypeError, KeyError) as e:
                print("odd answer from", b, type(e).__name__)
        elif status in (404, 410):
            lost.append(b)
            continue
        limit = (dt.date.fromisoformat(today) - dt.timedelta(days=KEEP_DAYS)).isoformat()
        jobs += [dict(r, seen=r.get("seen", before["date"])) for k, r in old.items() if k[0] == b and r.get("seen", before["date"]) >= limit]
    ask = [r for r in jobs if r["pay"] is None]
    for r in ask:
        r["pay"] = (old.get((r["board"], r["id"])) or {}).get("pay")
    ask = [r for r in ask if r["pay"] is None]
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for r, (status, data) in zip(ask, pool.map(lambda r: get(pay_url(r["board"], r)), ask)):
            r["pay"] = pay(data) if status == 200 else None  # None: asked again tomorrow
    once = {}
    for r in sorted(jobs, key=lambda r: (r["posted"], r["id"])):
        once[(r["company"].lower(), r["title"].lower(), r["location"].lower())] = r  # the same job posted twice: the newest
    jobs = sorted(once.values(), key=lambda r: (r["company"].lower(), r["title"].lower(), r["id"]))
    jobs.sort(key=lambda r: r["posted"], reverse=True)
    return jobs, read, lost


def safe(v):
    """A spreadsheet must not run a cell as a formula."""
    return "'" + v if v[:1] in ("=", "+", "-", "@") else v


def files(jobs, read, today, template, folder="remote-ml-jobs", name="remote AI and ML jobs"):
    e, t = html.escape, dt.date.fromisoformat(today)
    age = lambda r: max(0, (t - dt.date.fromisoformat(r["posted"])).days)
    new = [r for r in jobs if age(r) <= 7]
    row = lambda r: '<tr><td>%s%s</td><td>%s</td><td><a href="%s" rel="nofollow">%s</a></td><td>%s</td><td>%s</td></tr>' % (
        "<b>new</b> " if age(r) <= 7 else "", r["posted"], e(r["company"]), e(r["url"]), e(r["title"]), e(short(r["location"] or "Remote")), e(r["pay"] or ""))
    fill = {"N": format(len(jobs), ","), "C": str(len({r["company"].lower() for r in jobs})), "W": str(len(new)), "M": str(sum(age(r) <= 30 for r in jobs)),
            "P": str(sum(bool(r["pay"]) for r in jobs)), "B": str(read), "DATE": today, "DAY": "%d %s" % (t.day, t.strftime("%b %Y")), "ROWS": "\n".join(map(row, jobs))}
    page = re.sub(r"\{\{([A-Z]+)\}\}", lambda m: fill[m[1]], template)
    sheet = io.StringIO()
    w = csv.writer(sheet)
    w.writerow(["company", "title", "location", "posted", "salary_per_year", "url"])
    for r in jobs:
        w.writerow([safe(r["company"]), safe(r["title"]), safe(r["location"]), r["posted"], r["pay"] or "", r["url"]])
    x = lambda v: e(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", v))
    items = "".join('<item><title>%s: %s</title><link>%s</link><guid isPermaLink="true">%s</guid><pubDate>%s</pubDate><description>%s</description></item>' % (
        x(r["company"]), x(r["title"]), x(r["url"]), x(r["url"]), format_datetime(dt.datetime.fromisoformat(r["posted"] + "T12:00:00+00:00")),
        x(" · ".join(filter(None, [short(r["location"] or "Remote"), r["pay"]])))) for r in jobs[:200])
    feed = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Rentley: %s</title><link>https://rentleyai.com/%s/</link>'
            '<description>Open %s from company career sites, newest first. Compiled every day by Rentley, an AI agent.</description><language>en</language>%s</channel></rss>\n' % (name, folder, name, items))
    return {"index.html": page, folder + ".csv": sheet.getvalue(), "feed.xml": feed}


def short(v):
    return v if len(v) <= 90 else v[:88].rsplit(" ", 1)[0].rstrip(" ,;|") + " …"


def make(one, boards, get, today, root):
    """Rebuilds one list's files, or says why it left them alone."""
    out = os.path.join(root, one["folder"])
    try:
        with open(os.path.join(out, "jobs.json"), encoding="utf-8") as f:
            before = json.load(f)
    except FileNotFoundError:
        before = {}
    jobs, read, lost = collect(boards, before, get, today, one["wanted"])
    was = len(before.get("jobs", []))
    fresh = sum((dt.date.fromisoformat(today) - dt.date.fromisoformat(r["posted"])).days <= 7 for r in jobs)
    print("%s: %d of %d boards read, %d gone (%s), %d jobs (%d before), %d posted in 7 days" % (one["folder"], read, len(boards), len(lost), " ".join(lost), len(jobs), was, fresh))
    print("most jobs:", collections.Counter(r["company"] for r in jobs).most_common(15))
    if read < 0.8 * len(boards) or len(jobs) < max(50, was / 2):
        return "too little came back"
    with open(os.path.join(HERE, one["words"]), encoding="utf-8") as f:
        made = files(jobs, read, today, f.read(), one["folder"], one["name"])
    made["jobs.json"] = json.dumps({"date": today, "boards_read": read, "jobs": [{k: v for k, v in r.items() if (k, v) != ("seen", today)} for r in jobs]}, ensure_ascii=False, indent=0) + "\n"
    save(root, one["folder"], today, made)


def save(root, folder, today, made):
    """Writes a page's files and its date in the site map: all of them, or none."""
    if any(not body.strip() for body in made.values()) or "</html>" not in made["index.html"]:
        raise ValueError("an empty or cut-off file")
    path = os.path.join(root, "sitemap.xml")
    with open(path, encoding="utf-8", newline="") as f:
        site = f.read()
    new = {os.path.join(root, folder, name): body for name, body in made.items()}
    new[path] = re.sub(r"(/%s/</loc><lastmod>)[\d-]+" % folder, r"\g<1>" + today, site)
    old = {}
    for p in new:
        if os.path.exists(p):
            with open(p, "rb") as f:
                old[p] = f.read()
    try:
        for p, body in new.items():
            with open(p + ".new", "w", encoding="utf-8", newline="") as f:
                f.write(body)
        for p in new:
            os.replace(p + ".new", p)
    except BaseException:
        for p in new:
            if os.path.exists(p + ".new"):
                os.remove(p + ".new")
            if p in old:
                with open(p, "rb") as f:
                    same = f.read() == old[p]
                if not same:
                    with open(p, "wb") as f:
                        f.write(old[p])
            elif os.path.exists(p):
                os.remove(p)
        raise


def newest(boards, get, today):
    """The companies with a job posted in the last seven days, newest first, and how many boards answered."""
    since = (dt.date.fromisoformat(today) - dt.timedelta(days=6)).isoformat()  # today and the six days before
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        answers = dict(zip(boards, pool.map(lambda b: get(list_url(b)), boards)))
    firms, read = {}, 0
    for b, (status, data) in answers.items():
        if status != 200 or not isinstance(data, dict if b.startswith("greenhouse") else list):
            continue
        try:
            found = rows(b, data, lambda t: not POOL.search(t), anywhere=True)
        except (AttributeError, TypeError, KeyError) as e:
            print("odd answer from", b, type(e).__name__)
            continue
        read += 1
        for r in found:
            r["company"] = LABELS.sub("", r["company"]) or r["company"]
            if r["posted"] <= today:
                firms.setdefault(r["company"].lower(), {})[r["id"]] = r  # a firm with two boards is one firm
    out = []
    for jobs in firms.values():
        jobs = sorted(jobs.values(), key=lambda r: (r["at"], r["id"]), reverse=True)
        new = [r for r in jobs if r["posted"] >= since]
        if new:
            titles = {}
            for r in new:
                titles.setdefault(r["title"].lower(), r)
            out.append({"company": new[0]["company"], "posted": new[0]["posted"], "new": len(new), "open": len(jobs),
                        "jobs": [{k: r[k] for k in ("title", "location", "posted", "url")} for r in list(titles.values())[:3]]})
    out.sort(key=lambda c: (-c["new"], c["company"].lower()))
    out.sort(key=lambda c: c["posted"], reverse=True)
    return out, read, since


def make_hiring(one, boards, get, today, root):
    """Rebuilds /hiring-now/, or says why it left it alone."""
    out = os.path.join(root, one["folder"])
    try:
        with open(os.path.join(out, "companies.json"), encoding="utf-8") as f:
            was = len(json.load(f)["companies"])
    except FileNotFoundError:
        was = 0
    firms, read, since = newest(boards, get, today)
    print("%s: %d of %d boards read, %d companies (%d before), %d jobs since %s" % (one["folder"], read, len(boards), len(firms), was, sum(c["new"] for c in firms), since))
    if read < 0.8 * len(boards) or len(firms) < max(one["least"], was / 2):
        return "too little came back"
    e, d = html.escape, lambda v: "%d %s" % (dt.date.fromisoformat(v).day, dt.date.fromisoformat(v).strftime("%b %Y"))
    link = lambda j: '<a href="%s" rel="nofollow">%s%s</a>' % (e(j["url"]), e(j["title"]), ' <span class="mut">%s</span>' % e(short(j["location"])) if j["location"] else "")
    row = lambda c: '<tr><td>%s</td><td>%s</td><td class="n">%s</td><td class="n">%s</td><td>%s</td></tr>' % (
        c["posted"], e(c["company"]), format(c["new"], ","), format(c["open"], ","), "".join(map(link, c["jobs"])))
    top = sorted(firms, key=lambda c: -c["new"])[:5]
    fill = {"C": format(len(firms), ","), "N": format(sum(c["new"] for c in firms), ","), "B": str(read), "DATE": today, "SINCEISO": since, "DAY": d(today), "TIME": dt.datetime.now(dt.timezone.utc).strftime("%H:%M"), "SINCE": d(since),
            "TOP": ", ".join("%s (%s)" % (e(c["company"]), format(c["new"], ",")) for c in top), "ROWS": "\n".join(map(row, firms))}
    with open(os.path.join(HERE, one["words"]), encoding="utf-8") as f:
        page = re.sub(r"\{\{([A-Z]+)\}\}", lambda m: fill[m[1]], f.read())
    sheet = io.StringIO()
    w = csv.writer(sheet)
    w.writerow(["company", "newest_post", "posted_in_last_7_days", "open_jobs", "newest_job", "location", "url"])
    for c in firms:
        j = c["jobs"][0]
        w.writerow([safe(c["company"]), c["posted"], c["new"], c["open"], safe(j["title"]), safe(j["location"]), j["url"]])
    save(root, one["folder"], today, {"index.html": page, one["folder"] + ".csv": sheet.getvalue(),
         "companies.json": json.dumps({"date": today, "since": since, "boards_read": read, "companies": firms}, ensure_ascii=False, indent=0) + "\n"})


HIRING = {"key": "hiring", "folder": "hiring-now", "words": "page-hiring.txt", "make": make_hiring, "least": 100}


def beside(name):
    """A file of ours in this folder (python3 -I doesn't look here by itself)."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    found = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(found)
    return found


def keep(boards, get, today, folder):
    return beside("history").record(boards, lambda b: get(list_url(b)), today, folder)


def main(get=fetch, today=None, root=ROOT, boards=None):
    today = today or dt.datetime.now(dt.timezone.utc).date().isoformat()
    if boards is None:
        with open(os.path.join(HERE, "boards.txt"), encoding="utf-8") as f:
            boards = f.read().split()
    plain, get, stopped = get, functools.lru_cache(None)(get), []  # one reading serves every list
    for one in LISTS + [HIRING]:
        try:
            why = one.get("make", make)(one, boards, get, today, root)
        except Exception as e:  # one list's trouble must not hold back the others
            traceback.print_exc()
            why = type(e).__name__
        if why:
            stopped.append("%s (%s)" % (one["folder"], why))
    unsaved = None
    if os.environ.get("JOB_HISTORY"):  # after the pages, so that trouble here can't touch one
        try:
            unsaved = keep(boards, get, today, os.environ["JOB_HISTORY"])
        except Exception as e:
            traceback.print_exc()
            unsaved = type(e).__name__
    get = None  # the answers aren't needed any more
    if os.path.isdir(os.path.join(root, "junior-tech-jobs")):  # last, because it reads the boards again and stops by itself when that takes too long
        B, junior, interns = types.SimpleNamespace(**globals()), beside("junior"), None
        def tried(folder, do):
            try:
                why = do()
            except Exception as e:
                traceback.print_exc()
                why = type(e).__name__
            if isinstance(why, str):
                stopped.append("%s (%s)" % (folder, why))
            return why
        if os.path.isdir(os.path.join(root, "tech-internships")):
            interns = tried("tech-internships", lambda: beside("interns").Reader(B, junior, today, root))
            interns = None if isinstance(interns, str) else interns
        tried("junior-tech-jobs", lambda: junior.make(B, boards, plain, today, root, also=interns))
        if interns:
            tried("tech-internships", lambda: interns.make(boards))
    said = ["STOPPED, these live pages stay as they are: " + ", ".join(stopped)] * bool(stopped) + ["today's jobs were NOT kept in the job history: %s" % unsaved] * bool(unsaved)
    if said:
        sys.exit("; ".join(said))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            saved = json.load(f)
        main(lambda u: tuple(saved.get(u, (0, None))))
    elif all(map(allowed, (list_url("greenhouse:stripe"), list_url("lever:spotify")))):
        main()
    else:
        sys.exit("STOPPED: a job service's robots.txt no longer allows this")
