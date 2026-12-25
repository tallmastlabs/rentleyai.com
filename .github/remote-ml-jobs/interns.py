"""Rebuilds /tech-internships/ from the same reading as junior.py (B is build.py, J is junior.py): open tech internships whose title or text names the coming year, or names no year at all.
Each autumn, when posts for the next year outnumber this one's: change NEXT and read page-interns.txt again."""
import csv, datetime as dt, html, io, json, os, re

FOLDER, NAME, WORDS, NEXT = "tech-internships", "tech internships", "page-interns.txt", "2027"
LEAST = 100  # fewer than this many lines means that something went wrong
OLDEST, OLDEST_UNDATED = 365, 180  # days: a post that names no year and is older than half a year was probably for last summer
FIRMS = {"greenhouse:studentprogram": "Esri", "greenhouse:axontalentcommunity": "Axon", "greenhouse:idmeuniversityrecruiting": "ID.me", "greenhouse:doordashusa": "DoorDash",
         "lever:futo-org": "FUTO", "lever:stradaeducation": "Strada Education Foundation", "lever:dynamiccatholic": "Dynamic Catholic", "lever:crestoperations": "Crest Operations", "lever:solopulseco": "SoloPulse"}  # boards that don't give their company's plain name
LABELS = re.compile(r"(?:\s+(?:-\s+)?(?:University Recruit(?:ing|ment)|Campus Recruiting|Early Careers?|Student Internships|Internships?(?: Program)?|Company Website|Handshake|North America|20\d\d|-))+$", re.I)

INTERN = re.compile(r"\b(?:interns?|internships?|co-?ops?)\b", re.I)  # "internal" and "international" don't match
# the first kind that fits is the one shown
KINDS = [(name, re.compile(rule, re.I)) for name, rule in [
    ("Security and IT", r"\bcyber|\b(?:information|application|product|cloud|network|IT|infrastructure|enterprise|software) security\b|\bsecurity (?:engineer|analyst|operations|research|intern)|\bIT\b(?=.{0,12}\b(?:intern|support|service|and|operations|analyst|engineer|&))|\((?:IT)\)|\binformation technology|\bICT\b|\b(?:help|service) ?desk|\bnetwork (?:engineer|administrat|operations)|\bsystems? administrat|\btechnology operations|\bcorporate systems|\benterprise (?:technology|systems)"),
    ("Software", r"\bsoftware\b|\bSWE\b|\bdevelopers?\b(?! relations)|\bprogramm(?:er|ing)\b|\bfirmware|\bembedded (?:systems?|engineer|linux)|\b(?:full|front|back)[ -]?(?:stack|end)\b|\b(?:web|mobile|ios|android|cloud|platforms?|infrastructure|devops|site reliability|compiler|middleware|gameplay|rendering|graphics|anti-cheat|test automation|GIS|forward deployed)\b.{0,25}\bengineer|\bcompiler|\bmiddleware\b|\bSRE\b|\bSDET\b|\bQA\b|\bblockchain|\bweb3\b|\brendering\b|\bgame (?:engineer|programm)|\bplatform infrastructure|\bdigital infrastructure"),
    ("Hardware and chips", r"\belectrical\b|\belectronics?\b|\bhardware\b|\bFPGA|\bASIC|\bSoC\b|\bsilicon\b|\bsemiconductor|\bRF\b|\banalog\b|\bmixed[- ]signal|\bdigital (?:design|IC)|\bdesign verification|\bDV engineer|\bDFT\b|\bphysical design|\bchip\b|\bSerDes|\bsignal integrity|\bcircuit|\bavionics\b|\bmemory (?:architecture|subsystem)|\bHBM\b|\bATE engineer|\bemulation engineer|\bVLSI|\bphotonic|\bpackage layout|\bwireless\b|\bsignal processing|\bdesign architecture engineer"),
    ("Data and AI", r"\bdata\b.{0,25}\b(?:scien|analy|engineer|platform|operations|solutions|governance|quality|intern)|\bdata$|\banalytics?\b.{0,20}\b(?:engineer|intern|data)|\bbusiness intelligence|\bmachine learning|\bdeep learning|\breinforcement learning|\b(?:AI|ML|LLMs?|NLP|RL|VLM|GenAI)\b|\bAI/ML|\bcomputer vision|\bperception\b|\bfoundation models?|\bworld model|\brobot\w*|\bautonomy\b|\bmotion planning|\bautonomous|\bautomated driving|\bquant\w*|\balgorithmic trad|\bapplied scien|\bresearch (?:scientist|engineer|science)|\bmodeling and simulation|\bspeech research|\bdriving research|\bgenerative\b|\bcomputational (?:design|cognitive)|\bhuman[- ]computer|\boperations research"),
    ("Product and design", r"\bproduct (?:manage\w*|intern\w*|analyst|owner|builder)\b|\btechnical (?:program|product|project) manage|\bproduct design\b(?! (?:engineer|mechanical))|\b(?:UX|UI)\b|\buser (?:experience|research)|\bexperience design|\bproduct engineer|\btechnical writ|\bsolutions? (?:engineer|architect)"),
]]
# other trades, and tech words that turn up in their titles
NOT = re.compile(
    r"\b(?:legal|law|tax|audit\w*|accounting|accounts?|payroll|marketing|sales|SDR|BDR|recruit\w*|talent|HR|human resources|people|social media|communications?|PR|public relations|policy|government|community|events?|creative|content|journalis\w*|writer(?<!technical writer)|editor\w*"
    r"|mechanical|civil|structur\w*|geotech\w*|environmental|survey\w*|landscape|traffic|highway|plumbing|HVAC|construction|manufacturing|industrial design\w*|industrial engineer\w*|supply chain|procurement|sourcing|logistics|warehouse|inventory|facilities|safety reporting|EHS"
    r"|propulsion|combustion|aerodynamics?|thermal|materials science|chemi\w*|biolog\w*|clinical|nurs\w*|medical|pharma\w*|laborator\w*|lab internship|radiochem\w*|plasma|laser|buildings|technical data|nuclear|reactor|petroleum|harness"
    r"|customer (?:success|support|care|service)|investment|investor|fund|equity research|wealth|treasury|M&A|partnerships?|business development|fundraising|donor|translation|localization|illustration|concept art|animat\w*|motion graphics|art|artist|graphic design\w*|fashion|industrialization|privacy|compliance|regulatory|consulting|management consulting|growth|skillbridge)\b", re.I)
POOL = re.compile(r"\bgeneral (?:internship |interest|application|program)|\bexpression of interest|\btalent (?:pool|community|network)|\bfuture (?:internship )?opportunit|\bsubmitting for a general|\binternship community", re.I)


def kind(title):
    """Which kind of tech internship a title names, or None."""
    if not INTERN.search(title) or NOT.search(title) or POOL.search(title):
        return None
    return next((name for name, rule in KINDS if rule.search(title)), None)


SEASON = r"(?:spring|summer|autumn|fall|winter)"
MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
YEAR = re.compile(r"(?<![\d$,.])20[12]\d(?!\d)|(?<=\s)['\u2019]2[5-9]\b")
# a term with its year, in either order: "Summer 2027", "summer or fall of 2027", "2027 Summer", "May 2027"
WHEN = re.compile(r"\b(?:%s|%s)\b(?:[\s,/&-]|\bor\b|\band\b|\bto\b|\bof\b|\bterms?\b|\bsemesters?\b|\b%s\b|\b%s\b|\b\d{1,2}(?:st|nd|rd|th)?\b){0,8}(20[12]\d)|\b(20[12]\d)\s+(?:%s|%s|interns?\b|internships?\b|co-?ops?\b)|\bstart(?:s|ing)?[ -]dates?\b[^.]{0,20}\b(20[12]\d)" % (SEASON, MONTH, SEASON, MONTH, SEASON, MONTH), re.I)
STUDY = re.compile(r"graduat|degree|class of|enrol|expected|deadline|\bclos(?:e|es|ing)\b|apply by|\buntil\b|founded|since|award|named|ranked|posted|fortune|best |\bas of\b|raised|series [a-f]\b|funding", re.I)
SOON = re.compile(r"\b(?:this|next|the|a|coming|upcoming|during|for|our)\s+summer\b", re.I)
WARM = re.compile(r"\b(?:may|june?)\b[^.;:]{0,30}\b(?:aug(?:ust)?|sep(?:t(?:ember)?)?)\b[^.;:]{0,12}\b(20[12]\d)|\bmay\b[^.;:]{0,6}\b(?:or|/)[^.;:]{0,8}\bjune\b[^.;:]{0,6}\b(20[12]\d)", re.I)  # "June 1 through August 31, 2027", "May or June of 2027"
COOL = re.compile(r"\b(?:spring|autumn|fall|winter)\b[^.;]{0,30}\b20[12]\d|\bapr(?:il)?\b[\s,/]+(?:and |or )?may\b", re.I)  # other seasons on offer
BACK = re.compile(r"\b(?:return\w*|go(?:ing)? back|back)\s+to\s+(?:[\w'\u2019-]+\s+){0,6}?(?:school|college|university|campus|stud(?:y|ies)|class(?:es)?|programs?|degree)\b(?:(?!\b(?:after|following|before|upon)\b)[^.;])*", re.I)  # "return to school in Fall 2027" is not when the job is
SEASONS = [("Spring", r"\bspring\b"), ("Summer", r"\bsummer\b"), ("Fall", r"\b(?:fall|autumn)\b"), ("Winter", r"\bwinter\b")]


RUN = re.compile(r"[\s\u2013-]*(?:%s(?:[\s/&,\u2013-]|\b(?:or|and)\b)*)*" % SEASON, re.I)  # between "2027" and "Summer" in "2027 Spring/Summer"


def tied(text, year):
    """The seasons that go with this year in a title: "Fall 2026/Spring 2027" is Spring for 2027."""
    years = [(m.start(), m.end(), "20" + m[0][-2:]) for m in YEAR.finditer(text)]
    found = set()
    for name, rule in SEASONS:
        for m in re.finditer(rule, text, re.I):
            after = next(((a - m.end(), y) for a, _, y in years if a >= m.end()), (999, None))
            before = next(((m.start() - b, y) for _, b, y in reversed(years) if b <= m.start() and RUN.fullmatch(text[b:m.start()])), (999, None))
            if (after if after[0] <= before[0] else before)[1] == year:
                found.add(name)
    return "/".join(n for n, _ in SEASONS if n in found)


def term(title, lines, year, company=""):
    """The term a post names: "Summer 2027", "2027" when only the year is given, "" when it names no year, None when it names only other years."""
    title = re.sub(r"\(?\bgrad(?:uation)? year[^)]*\)?", "", title, flags=re.I)  # when they finish studying, not when the job is
    years = {"20" + m[-2:] for m in YEAR.findall(title)}
    names = lambda t: "/".join(n for n, rule in SEASONS if re.search(rule, t, re.I))
    if years and year not in years:
        return None
    said, lines = [], [BACK.sub("", s) for s in lines]
    for s in lines:
        for m in WHEN.finditer(s):
            if not STUDY.search(s[max(0, m.start() - 60):m.end() + 30]):
                said.append((m[1] or m[2] or m[3], m[0]))
    season = tied(title, year) if years else names(title)
    if years or any(y == year for y, _ in said):
        found = {names(t) for y, t in said if y == year} - {""}  # the season said beside the year
        if not found:
            if not any(year in s and COOL.search(s) and not STUDY.search(s) for s in lines) and len({m[0] for s in lines for m in WARM.finditer(s)}) == 1 and any(year in m.groups() for s in lines for m in WARM.finditer(s)):
                found = {"Summer"}
            elif {n for s in lines for n in names(s).split("/")} - {""} == {"Summer"} and any(SOON.search(s) for s in lines):
                found = {"Summer"}  # "to intern this summer": counts when no other season is named anywhere
        return ((season or (found.pop() if len(found) == 1 else "")) + " " + year).strip()
    if said:
        return None
    return (names(title) + " " + year).strip() if year in company else ""


AMOUNT = r"(?:US|USD|CA|CAD|C)?\s?\$\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?\s?([kK]\b)?"
RATE = re.compile(AMOUNT + r"(?:\s*(?:USD|CAD))?\s*(?:/\s?(?:hr|hour)|an hour|per hour)?\s*(?:(?:(?:-|\u2013|\u2014|to)\s*\$?|and\s*(?=[A-Z]*\s?\$))\s*" + AMOUNT.replace("\\$", "\\$?") + r"(?![\d,.]*\d|\s*(?:hours|hrs|days|weeks|months)\b|\s*%))?", re.I)
OFTEN = re.compile(r"\bpaid(?: out)? (?:weekly|monthly|every (?:week|month)|(?:once|twice) a (?:week|month))\b|\b(?:bi|semi)[- ]?(?:weekly|monthly)\b", re.I)  # how often the money comes, not what it is for
PER = [("an hour", r"\bper hour|/\s?h(?:ou)?r\b|\bhourly|\ban hour|\bper hr\b", 10, 200), ("a week", r"\bper week|/\s?week|\bweekly|\ba week", 300, 8000), ("a month", r"\bper month|/\s?month|\bmonthly|\ba month", 1000, 35000),
       ("a year", r"\bper year|/\s?y(?:ea)?r\b|\bannual\w*|\ba year\b", 30000, 400000)]
# Greenhouse's own pay box: a line with a range and nothing else. Its unit isn't in the text, but tens of dollars can only be hours and tens of thousands only years
BOX = re.compile(r"^\s*\$[\d,.]+\s*\u2014\s*\$[\d,.]+\s*(?:USD|CAD)\s*$")
MONEY = re.compile(r"housing|relocation|allowance|bonus|benefit|reimburs|commut|medical|health|opt-out|sign-on|raised|revenue|valuation|ISK", re.I)


def pay(lines):
    """The first pay in US or Canadian dollars that a post names, as "$45-$60 an hour"."""
    def show(m, low, high):
        a, b = [float(x.replace(",", "") + "." + (c or "0")) * (1000 if k else 1) if x else None for x, c, k in [(m[1], m[2], m[3]), (m[4], m[5], m[6])]]
        if low <= a <= high and (b is None or a <= b <= high):
            put = lambda v: "$" + format(v, ",.0f" if v == int(v) else ",.2f")
            return put(a) + ("-" + put(b) if b and b != a else "")
    for s in lines:
        if BOX.match(s):
            for per, _, low, high in (PER[0], PER[3]):
                v = show(RATE.search(s), low, high)
                if v:
                    return v + (" CAD" if "CAD" in s else "") + " " + per
        s = OFTEN.sub(lambda m: " " * len(m[0]), s)
        units = [(m.start(), m.end(), per, low, high) for per, rule, low, high in PER for m in re.finditer(rule, s, re.I)]
        units = units or [(m.start(), m.end(), *PER[3][:1], *PER[3][2:]) for m in re.finditer(r"\bsalary\b", s, re.I)]  # with no unit named, a salary is a year's
        if units:
            for m in RATE.finditer(s):
                # the unit nearest to the amount: "$5,000 per month for 40 hours per week" is a month's pay
                gap, per, low, high = min((max(a - m.end(), m.start() - b, 0), per, low, high) for a, b, per, low, high in units)
                if gap > 90 or MONEY.search(s[max(0, m.start() - 30):m.start()] + " " + re.split(r"\+|;|, plus|\band\b", s[m.end():m.end() + 40])[0]):
                    continue
                v = show(m, low, high)
                if v:
                    return v + (" CAD" if re.search(r"\bCAD?\b\s?\$|\bCAD\b", s[max(0, m.start() - 4):m.end() + 6]) else "") + " " + per
    return ""


STATES = "Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming|District of Columbia"
CODES = "AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC"
CANADA = re.compile(r"\bCanada\b|\b(?:Ontario|Quebec|Québec|British Columbia|Alberta|Manitoba|Nova Scotia|Saskatchewan|New Brunswick|Toronto|Montr[eé]al|Ottawa|Calgary|Edmonton|Waterloo|Kitchener|Burnaby|Mississauga)\b|\bVancouver\b(?!,? (?:WA|Washington))|,\s*(?:ON|QC|BC|AB|MB|NS|SK|NB)\b")
US = re.compile(r"\bUnited States\b|\bU\.?S\.?A?\b\.?|\bAmericas?\b|\bNorth America\b|\b(?:%s)\b|,\s*(?:%s)\b|(?<=[a-z]) (?:%s)\b|\b(?:%s)\s*[-,]\s|\b(?:San Francisco|SF|Bay Area|NYC|Los Angeles|San Diego|San Jose|San Mateo|Palo Alto|Mountain View|Menlo Park|Sunnyvale|Santa Clara|Redwood City|Seattle|Bellevue|Boston|Chicago|Austin|Dallas|Houston|Denver|Boulder|Atlanta|Miami|Pittsburgh|Philadelphia|Cincinnati|Long Beach|Any SpaceX Site)\b" % (STATES, CODES, CODES, CODES))
ABROAD = re.compile(r"\b(?:India|Germany|Berlin|Munich|Israel|Tel Aviv|Tbilisi|Bangalore|Bengaluru|Mexico(?! City, MO)|MX|Brazil|Colombia|Ireland|Dublin|London|United Kingdom|UK|France|Paris|Singapore|China|Shanghai|Beijing|Hong Kong|Taiwan|Japan|Tokyo|Korea|Seoul|Australia|Sydney|Netherlands|Amsterdam|Poland|Warsaw|Spain|Portugal|Italy|Milan|Switzerland|Zurich|Serbia|Belgrade|Denmark|Finland|Sweden|Norway|Belgium|Malaysia|Indonesia|Vietnam|Thailand|Philippines|South Africa|LATAM|EMEA|APAC|Europe)\b")


CITY = re.compile(r"United States|\bUSA?\b|\b(?:New York|NYC|San Francisco|Los Angeles|San Diego|Seattle|Boston|Chicago|Austin|Dallas|Houston|Denver|Atlanta|Miami|Philadelphia)\b")


def country(place, title=""):
    """"US", "Canada", "Other" or several of them ("US and Other") for the places a job names, "" when neither they nor the title name any."""
    blank = lambda p: not re.sub(r"\b(?:remote|hybrid|in[- ]office|on[- ]?site|blank|multiple|any|locations?|available|flexible)\b|\W", "", p, flags=re.I)
    if blank(place):
        if not any(rule.search(title) for rule in (US, CANADA, ABROAD)):
            return ""
        place = title
    here = set()
    for one in re.split(r"\s*[|;]\s*|\s+or\s+", place):
        one = re.sub(r"\bnew york\b", "New York", one, flags=re.I)
        if blank(one):
            continue
        if CANADA.search(one):
            here.add("Canada")
        elif ABROAD.search(one):  # "London, Paris, New York" is both; "Tbilisi, Georgia" isn't
            here.add("Other")
            if CITY.search(one):
                here.add("US")
        else:
            here.add("US" if US.search(one) else "Other")
    return " and ".join(c for c in ("US", "Canada", "Other") if c in here)


def labels(platform, job):
    """The team or department shown beside a post's title, which can hold the term: "Internships - Summer 2027"."""
    if platform == "greenhouse":
        return [str(d.get("name")) for d in job.get("departments") or [] if d.get("name")]
    c = job.get("categories") or {}
    return [str(c[k]) for k in ("team", "department", "commitment") if c.get(k)]


def found(B, J, board, data, today):
    """The internships that belong on the page, from one board's answer."""
    platform = board.split(":", 1)[0]
    texts = {str(j.get("id")): j for j in (data.get("jobs") if platform == "greenhouse" else data) or []}
    ago = lambda n: (dt.date.fromisoformat(today) - dt.timedelta(days=n)).isoformat()
    out = []
    for r in B.rows(board, data, lambda t: bool(kind(t)), anywhere=True):
        if not ago(OLDEST) <= r["posted"] <= today:
            continue
        lines = labels(platform, texts[r["id"]]) + J.lines(J.body(platform, texts[r["id"]]))
        when = term(r["title"], lines, NEXT, r["company"])
        if when is None or not when and r["posted"] < ago(OLDEST_UNDATED):
            continue
        firm = re.sub(r",? Inc\.?(?=\s|$)", "", B.LABELS.sub("", r["company"]) or r["company"])
        out.append({"id": r["id"], "company": FIRMS.get(board) or LABELS.sub("", firm) or firm, "title": r["title"], "location": r["location"], "country": country(r["location"], r["title"]), "posted": r["posted"],
                    "url": r["url"], "kind": kind(r["title"]), "term": when, "pay": pay(lines), "board": board})
    return out


class Reader:
    """Looks on while junior.py reads the boards: keeps the posts with an intern title, and reads them in make(), when junior.py is done."""

    def __init__(self, B, J, today, root):
        self.B, self.J, self.today, self.root, self.answers = B, J, today, root, {}
        try:
            with open(os.path.join(root, FOLDER, "jobs.json"), encoding="utf-8") as f:
                self.before = json.load(f)
        except FileNotFoundError:
            self.before = {"date": today, "jobs": []}

    def __call__(self, board, status, data):
        green = board.startswith("greenhouse")
        if status == 200 and isinstance(data, dict if green else list):
            few = [j for j in (data.get("jobs") if green else data) or [] if INTERN.search(str(j.get("title" if green else "text")))]
            self.answers[board] = 200, {"jobs": few} if green else few
        elif status in (404, 410):
            self.answers[board] = status, None

    def make(self, boards):
        """Writes the page's files, or says why it left them alone."""
        B, was, new, read, seen = self.B, self.before["jobs"], [], 0, set()
        for board, (status, data) in list(self.answers.items()):
            if status == 200:
                try:
                    new += [dict(r, seen=self.today) for r in found(B, self.J, board, data, self.today)]
                    read += 1
                except Exception as e:
                    print("odd answer from", board, type(e).__name__)
                    continue
            seen.add(board)  # answered, or gone
        limit = (dt.date.fromisoformat(self.today) - dt.timedelta(days=B.KEEP_DAYS)).isoformat()
        jobs = new + [dict(r, seen=r.get("seen", self.before["date"])) for r in was if r["board"] in set(boards) - seen and r.get("seen", self.before["date"]) >= limit]
        jobs.sort(key=lambda r: (r["company"].lower(), r["title"].lower(), r["id"]))
        jobs.sort(key=lambda r: r["posted"], reverse=True)
        lines = list({r["url"]: r for r in reversed(jobs)}.values())[::-1]  # one line for each link: the same title in another city can pay differently
        print("%s: %d of %d boards read, %d jobs (%d before) in %d lines" % (FOLDER, read, len(boards), len(jobs), len(was), len(lines)))
        if read < 0.8 * len(boards) or len(lines) < LEAST or len(jobs) < len(was) / 2:
            return "too little came back"
        with open(os.path.join(B.HERE, WORDS), encoding="utf-8") as f:
            made = files(B, lines, read, self.today, f.read())
        made["jobs.json"] = json.dumps({"date": self.today, "boards_read": read, "jobs": [{k: v for k, v in r.items() if (k, v) != ("seen", self.today)} for r in jobs]}, ensure_ascii=False, indent=0) + "\n"
        B.save(self.root, FOLDER, self.today, made)


def files(B, jobs, read, today, template):
    e, t = html.escape, dt.date.fromisoformat(today)
    age = lambda r: (t - dt.date.fromisoformat(r["posted"])).days
    row = lambda r: '<tr data-c="%s" data-k="%s"><td>%s%s</td><td>%s</td><td><a href="%s" rel="nofollow">%s</a><span class="says">%s · %s</span></td><td%s>%s</td><td>%s</td></tr>' % (
        e(r["country"]), e(r["kind"]), "<b>new</b> " if age(r) < 7 else "", r["posted"], e(r["company"]), e(r["url"]), e(r["title"]), e(r["term"] or "year not found"), e(r["kind"]),
        ' title="%s"' % e(r["location"]) if len(r["location"]) > 90 else "", e(B.short(r["location"])), e(r["pay"].replace("-", "\u2013")))
    count = lambda f: format(sum(map(bool, map(f, jobs))), ",")
    fill = {"N": count(lambda r: 1), "NEXT": NEXT, "T": count(lambda r: r["term"]), "U": count(lambda r: not r["term"]), "C": str(len({r["company"].lower() for r in jobs})), "US": count(lambda r: "US" in r["country"]), "CA": count(lambda r: "Canada" in r["country"]),
            "W": count(lambda r: age(r) < 7), "P": count(lambda r: r["pay"]), "B": str(read), "DATE": today, "MONTH": t.strftime("%b %Y"), "DAY": "%d %s" % (t.day, t.strftime("%b %Y")),
            "KINDS": "".join("<option>%s</option>" % e(k) for k, _ in KINDS), "ROWS": "\n".join(map(row, jobs))}
    page = re.sub(r"\{\{([A-Z]+)\}\}", lambda m: fill[m[1]], template)
    sheet = io.StringIO()
    w = csv.writer(sheet)
    w.writerow(["company", "title", "term", "kind", "location", "country", "posted", "pay", "url"])
    for r in jobs:
        w.writerow([B.safe(r["company"]), B.safe(r["title"]), r["term"], r["kind"], B.safe(r["location"]), r["country"], r["posted"], r["pay"], r["url"]])
    feed = B.files(jobs, read, today, "", FOLDER, NAME)["feed.xml"]
    return {"index.html": page, FOLDER + ".csv": sheet.getvalue(), "feed.xml": feed}
