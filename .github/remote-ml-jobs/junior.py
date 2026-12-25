#!/usr/bin/env python3
"""Rebuilds /junior-tech-jobs/: open tech jobs whose own text asks for two years of experience or less. Started by build.py after everything else.

It needs the full text of every job, so it reads the Greenhouse boards a second time, with the text, and keeps from each job only the one
sentence it shows. After LONGEST seconds it asks for nothing more. If too few boards were read by then, the live page stays as it was; missing salaries are asked for the next day.
Either way the run gets to its commit.
"""
import concurrent.futures, csv, datetime as dt, html, io, json, os, re, time

FOLDER, WORDS, NAME = "junior-tech-jobs", "page-junior.txt", "tech jobs that ask for 2 years of experience or less"
LONGEST, LEAST, OLDEST = 600, 150, 365
# work on software, data, networks, security, electronics or their design; "engineer" alone would bring in welding and rockets
TECH = re.compile(
    r"\bsoftware\b.{0,25}\b(?:engineer|developer|test|architect)|\bengineer\b.{0,20}\bsoftware\b|\b(?:developer|programmer|devops|SRE|SDET|firmware|FPGA|ASIC|UX|UI|blockchain|solana)\b(?! relations)"
    r"|\b(?:web|mobile|ios|android|salesforce|java|python|\.net|c\+\+|react|game|gameplay|application|platform|api|cloud|database|etl|bi|embedded|robotics)\b.{0,20}\b(?:engineer|developer)"
    r"|\b(?:full|front|back)[ -]?(?:stack|end)\b|\bdata (?:engineer|analy|scien|platform|quality|pipeline)|\bdata\b.{0,20}\banalyst\b|\banalytics (?:engineer|analyst)|\bbusiness intelligence\b|\bBI analyst"
    r"|\bmachine learning\b|\b(?:AI|ML)\b.{0,25}\b(?:engineer|scientist|researcher)|\bresearch engineer\b|\bapplied scien|\bsite reliability\b|\binfrastructure engineer"
    r"|\bnetwork (?:engineer|administrator|technician|analyst|operations)|\bsystems? (?:administrator|admin|analyst)|\bcyber\w*|\b(?:information|application|product|cloud|network|IT) security\b|\bsecurity (?:engineer|analyst|operations|research)|\bSOC analyst"
    r"|\bIT (?:support|technician|specialist|analyst|engineer|administrator|operations|systems|help|service|associate)|\binformation technology|\b(?:help|service) ?desk\b|\bdesktop support|\btechnical support|\bsupport engineer|\bsolutions? engineer|\bimplementation engineer|\bforward deployed .{0,20}engineer"
    r"|\bQA\b.{0,20}\b(?:engineer|analyst|tester|automation)|\bquality assurance (?:engineer|analyst|tester)|\btest automation|\belectronics engineer|\bproduct designer\b|\bquant\w* (?:dev|research|analyst|engineer)", re.I)
# above a beginner's grade, or another trade with a tech word in its title
NOT = re.compile(
    r"\b(?:manager|mgr|architect|supervisor|partner|counsel|attorney|physician|nurse|president|vp|managing|III|IV|V|senior|sr|staff|principal|lead|director|head|chief|distinguished|fellow|expert|intern|interns|internship|co-op|professor|instructor|recruit\w*"
    r"|sales|account|marketing|legal|financ\w*|accounting|payroll|tax|audit\w*|mechanical|civil|structural|structures|manufacturing|propulsion|welding|production|assembly|construction|supply chain|procurement|facilities|clinical|laborator\w*|biolog\w*|chemi\w*|customer success|policy|physical|guard|thermal|life support|fluids?|CNC|CMM|scheduling|localization|linguistic|calls?)\b", re.I)
ONES = dict(zip("zero one two three four five six seven eight nine ten eleven twelve fifteen".split(), list(range(13)) + [15]))
NUM = r"(\d{1,2}(?:\.\d)?|" + "|".join(ONES) + ")"
YEARS = re.compile(r"(?<![\w$€£.,/])" + NUM + r"\s*(?:\(\s*\d{1,2}\s*\+?\s*\)\s*)?\s*(?:\+|plus\b|or more\b)?\s*(?:(?:-|–|—|to\b|or\b)\s*" + NUM + r"\s*(?:\(\s*\d+\s*\))?\s*\+?)?[\s-]*(?:or more |full |solid )?\+?\s*(?:years?|yrs?)\b", re.I)
AFTER = re.compile(r"\b(?:years?|yrs?)(?: of)?(?: \w+){0,2} experience(?: required| needed)?\s*(?:[:\-–]|is|of)\s*" + NUM + r"\b", re.I)
WORK = re.compile(r"experien|\bexp\b|background|track record|professional|hands[- ]on|\b(?:years?|yrs?)\b[^.]{0,15}\b(?:in|as|of|working|with|building|using|doing|writing)\b", re.I)
# "2 years" that isn't about experience: a contract, a visa, a studies or a company's age
OTHER = re.compile(
    r"contract|fixed[- ]term|temporary|\bterm of|visa|authori[sz]|resid(?:e|ed|ing|ency)|lived|living in|vest(?:s|ing|ed)?\b|sabbatical|anniversar|tenure|\bafter (?:one|two|1|2)|every (?:one|two|1|2)|per year|a year\b|founded|\bwe have|\bwe've|\bour (?:team|company)|years? old|years of age"
    r"|warrant|commitment|programme? (?:is|lasts|runs)|rotation|valid|driv(?:er|ing)|licen[sc]e|graduat|remaining|\b(?:within|last|past|previous|next|first) (?:the )?(?:last |past |next |first )?(?:one|two|1|2)\b|in (?:one|two|1|2) years|college|diploma|associate'?s? degree", re.I)
number = lambda s: ONES[s.lower()] if s.lower() in ONES else float(s)


def tech(title):
    return bool(TECH.search(title)) and not NOT.search(title)


def lines(body):
    """A job's text, HTML or plain, as its separate lines and sentences."""
    v = html.unescape(str(body or ""))
    v = re.sub(r"</?(?:p|li|br|div|h\d|ul|ol|tr)\b[^>]*>", "\n", v, flags=re.I)
    v = html.unescape(re.sub(r"<[^>]+>", "", v)).replace("\u2019", "'").replace("\u2011", "-").replace("\u2012", "-")
    return [s for s in (" ".join(s.split()) for s in re.split(r"\n+|(?<=[.!?;])\s+(?=[A-Z•])", v)) if s]


def asks(body):
    """(years, the words that say so) for the largest number of years a job's text asks for, or None when that is over two or no number is given."""
    best = None
    for s in lines(body):
        if any(2 < number(m[1]) <= 25 for m in AFTER.finditer(s)):
            return None
        for m in YEARS.finditer(s):
            n = number(m[1])
            if 2 < n <= 25 or n == 2 and re.search(r"\b(?:more than|over|above|exceeding)\s*$", s[:m.start()], re.I):  # whatever it is about, better to leave the job out
                return None
            near = s[max(0, m.start() - 70):m.end() + 75]
            if n <= 2 and WORK.search(near) and not OTHER.search(near) and (best is None or n > best[0]):
                best = (n, quote(s, m.start(), m.end()))
    return best


def quote(s, a, b, size=120):
    start = 0 if a <= 45 else s.rfind(" ", 0, a - 25) + 1
    v = s[start:].lstrip("•·-–*▪● ")
    if len(v) > size:
        v = v[:size].rsplit(" ", 1)[0].rstrip(" ,;:(") + " …"
    return ("… " if start else "") + v


def text_url(B, board):
    return B.list_url(board) + ("?content=true" if board.startswith("greenhouse") else "")


def body(kind, j):
    if kind == "greenhouse":
        return j.get("content")
    return "\n".join([str(j.get("descriptionPlain") or ""), str(j.get("additionalPlain") or "")] + ["%s\n%s" % (x.get("text"), x.get("content")) for x in j.get("lists") or []])


def found(B, board, data, today):
    """The jobs that belong on the page, from one board's answer. The job texts are let go here."""
    kind = board.split(":", 1)[0]
    texts = {str(j.get("id")): j for j in (data.get("jobs") if kind == "greenhouse" else data) or []}
    since, out = (dt.date.fromisoformat(today) - dt.timedelta(days=OLDEST)).isoformat(), []
    for r in B.rows(board, data, lambda t: tech(t) and not B.POOL.search(t), anywhere=True):
        said = asks(body(kind, texts[r["id"]])) if since <= r["posted"] <= today else None
        if said:
            r.pop("at")
            out.append(dict(r, company=B.LABELS.sub("", r["company"]) or r["company"], board=board, years=said[0], says=said[1]))
    return out


def collect(B, boards, before, get, today, late, also=None):
    """(jobs, boards read). `also` is shown every board's answer too, so that another list can use the same reading. `get` must not keep its answers: together the texts are hundreds of megabytes."""
    old = {(r["board"], r["id"]): r for r in before.get("jobs", [])}
    limit = (dt.date.fromisoformat(today) - dt.timedelta(days=B.KEEP_DAYS)).isoformat()

    def one(board):
        if late():
            return 0, []
        status, data = get(text_url(B, board))
        try:
            return mine(board, status, data)
        finally:
            if also:
                also(board, status, data)

    def mine(board, status, data):
        if status == 200 and isinstance(data, dict if board.startswith("greenhouse") else list):
            try:
                return 1, [dict(r, seen=today) for r in found(B, board, data, today)]
            except (AttributeError, TypeError, KeyError) as e:
                print("odd answer from", board, type(e).__name__)
        if status in (404, 410):
            return 0, []
        return 0, [dict(r, seen=r.get("seen", before["date"])) for k, r in old.items() if k[0] == board and r.get("seen", before["date"]) >= limit]

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        got = list(pool.map(one, boards))
    jobs = [r for _, rs in got for r in rs]

    def salary(r):
        if r["pay"] is None:
            r["pay"] = (old.get((r["board"], r["id"])) or {}).get("pay")
        if r["pay"] is None and not late():
            status, data = get(B.pay_url(r["board"], r))
            r["pay"] = B.pay(data) if status == 200 else None  # None: asked again tomorrow
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(salary, jobs))
    jobs.sort(key=lambda r: (r["company"].lower(), r["title"].lower(), r["id"]))
    jobs.sort(key=lambda r: r["posted"], reverse=True)
    return jobs, sum(n for n, _ in got)


def together(jobs):
    """One line for the same job offered in several places: the newest, with all its places."""
    once = {}
    for r in jobs:
        k = (r["company"].lower(), r["title"].lower(), r["years"])
        one = once.setdefault(k, dict(r, places=[], ids=[]))
        one["ids"].append(r["id"])
        one["places"] += [p for p in [r["location"]] if p and p not in one["places"]]
    return list(once.values())


def files(B, jobs, read, today, template):
    e, t = html.escape, dt.date.fromisoformat(today)
    age = lambda r: (t - dt.date.fromisoformat(r["posted"])).days
    def where(r):
        first = B.short(r["places"][0]) if r["places"] else ""
        return first + (" and %d more" % (len(r["places"]) - 1) if len(r["places"]) > 1 else "")
    row = lambda r: '<tr><td>%s%s</td><td>%s</td><td><a href="%s" rel="nofollow">%s</a><span class="says">%s</span></td><td%s>%s</td><td>%s</td></tr>' % (
        "<b>new</b> " if age(r) <= 7 else "", r["posted"], e(r["company"]), e(r["url"]), e(r["title"]), e(r["says"]),
        ' title="%s"' % e(" | ".join(r["places"])) if len(r["places"]) > 1 else "", e(where(r)), e(r["pay"] or ""))
    fill = {"N": format(len(jobs), ","), "C": str(len({r["company"].lower() for r in jobs})), "W": str(sum(age(r) <= 7 for r in jobs)), "M": str(sum(age(r) <= 30 for r in jobs)),
            "ONE": str(sum(r["years"] < 2 for r in jobs)), "P": str(sum(bool(r["pay"]) for r in jobs)), "B": str(read), "MONTH": t.strftime("%b %Y"), "DAY": "%d %s" % (t.day, t.strftime("%b %Y")), "ROWS": "\n".join(map(row, jobs))}
    page = re.sub(r"\{\{([A-Z]+)\}\}", lambda m: fill[m[1]], template)
    sheet = io.StringIO()
    w = csv.writer(sheet)
    w.writerow(["company", "title", "locations", "posted", "years_asked", "the_post_says", "salary_per_year", "url"])
    for r in jobs:
        w.writerow([B.safe(r["company"]), B.safe(r["title"]), B.safe(" | ".join(r["places"])), r["posted"], "%g" % r["years"], B.safe(r["says"]), r["pay"] or "", r["url"]])
    feed = B.files([dict(r, location=where(r)) for r in jobs], read, today, "", FOLDER, NAME)["feed.xml"]
    return {"index.html": page, FOLDER + ".csv": sheet.getvalue(), "feed.xml": feed}


def make(B, boards, get, today, root, clock=time.monotonic, also=None):
    """Rebuilds the page's files, or says why it left them alone."""
    end = clock() + LONGEST
    try:
        with open(os.path.join(root, FOLDER, "jobs.json"), encoding="utf-8") as f:
            before = json.load(f)
    except FileNotFoundError:
        before = {}
    spent, slow = [], 120  # seconds the other list used; they come on top of ours, up to a limit
    def look(*answer):
        if sum(spent) < slow:
            start = clock()
            try:
                also(*answer)
            except Exception as e:  # its trouble is not ours
                print("the other list stopped at", answer[0], type(e).__name__)
            spent.append(clock() - start)
    late = lambda: clock() > end + min(sum(spent), slow)
    jobs, read = collect(B, boards, before, get, today, late, look if also else None)
    lines_, was = together(jobs), len(before.get("jobs", []))
    print("%s: %d of %d boards read, %d jobs (%d before) in %d lines, %d seconds left" % (FOLDER, read, len(boards), len(jobs), was, len(lines_), end - clock()))
    if read < 0.8 * len(boards) or len(lines_) < LEAST or len(jobs) < was / 2:
        return "too little came back"
    with open(os.path.join(B.HERE, WORDS), encoding="utf-8") as f:
        made = files(B, lines_, read, today, f.read())
    made["jobs.json"] = json.dumps({"date": today, "boards_read": read, "jobs": [{k: v for k, v in r.items() if (k, v) != ("seen", today)} for r in jobs]}, ensure_ascii=False, indent=0) + "\n"
    B.save(root, FOLDER, today, made)
