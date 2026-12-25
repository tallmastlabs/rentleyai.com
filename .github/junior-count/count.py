#!/usr/bin/env python3
"""One count, printed to the log, nothing published: which jobs on /junior-tech-jobs/ are still open, and what the job texts say about years."""
import base64, concurrent.futures, csv, html, importlib.util, json, os, re, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
spec = importlib.util.spec_from_file_location("build", os.path.join(ROOT, ".github/remote-ml-jobs/build.py")); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
boards = open(os.path.join(ROOT, ".github/remote-ml-jobs/boards.txt")).read().split()
TAG = re.compile(r"<[^>]+>")
def plain(v):
    v = html.unescape(str(v or "")); v = re.sub(r"</?(?:p|li|br|div|h\d|ul|ol|tr)\b[^>]*>", "\n", v, flags=re.I)
    return html.unescape(TAG.sub("", v)).replace("\xa0", " ")
YEAR = re.compile(r"\b(?:years?|yrs?|años|ans|jahre)\b", re.I)
def said(t):
    out = []
    for line in re.split(r"\n+|(?<=[.!?;])\s+(?=[A-Z•])", t):
        line = " ".join(line.split())
        for m in YEAR.finditer(line):
            s = line[max(0, m.start() - 90):m.end() + 90]
            if re.search(r"\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen)\b", s, re.I) and s not in out: out.append(s)
    return out[:12]
def one(b):
    u = B.list_url(b); st, d = B.fetch(u + "?content=true" if b.startswith("green") else u)
    if st != 200: return b, st, []
    out = []
    try:
        for j in (d.get("jobs") if b.startswith("green") else d) or []:
            if b.startswith("green"):
                t = plain(j.get("content")); r = [str(j["id"]), B.text(j.get("company_name")), B.text(j.get("title")), B.text((j.get("location") or {}).get("name")), B.day(j.get("first_published")), j.get("absolute_url"), ""]
            else:
                c = j.get("categories") or {}; t = "\n".join([j.get("descriptionPlain") or "", j.get("additionalPlain") or ""] + [plain(x.get("text")) + "\n" + plain(x.get("content")) for x in j.get("lists") or []])
                r = [str(j["id"]), B.NAMES.get(b) or b[6:], B.text(j.get("text")), B.text(c.get("location")), B.day(j.get("createdAt")), j.get("hostedUrl"), B.text(c.get("commitment"))]
            out.append(r + [said(t), len(t)])
    except (AttributeError, TypeError, KeyError) as e: print("odd", b, e); return b, 0, []
    return b, 200, out
with concurrent.futures.ThreadPoolExecutor(5) as p: got = list(p.map(one, boards))
ids = {r[0] for _, _, rs in got for r in rs}; bad = [b for b, s, _ in got if s != 200]
print("boards", len(boards), "read", len(boards) - len(bad), "jobs", len(ids)); print("not read", [(b, s) for b, s, _ in got if s != 200])
rows = list(csv.DictReader(open(os.path.join(ROOT, "junior-tech-jobs/junior-tech-jobs.csv"), encoding="utf-8")))
gone = []
for r in rows:
    m = re.search(r"gh_jid=(\d+)|/jobs/(\d+)|lever\.co/[^/]+/([\w-]+)", r["url"]); i = m and next(filter(None, m.groups()))
    if i not in ids: gone.append([r["company"], i])
print("page rows", len(rows), "no longer open", len(gone))
SENIOR = re.compile(r"\b(?:senior|sr|staff|principal|lead|director|head|vp|vice president|chief|distinguished|fellow|intern|internship)\b", re.I)
data = {"gone": gone, "bad": bad, "jobs": [[b] + r for b, _, rs in got for r in rs if not SENIOR.search(r[2]) and (r[7] or re.search(r"junior|\bjr\b|entry|graduate|new grad|early career|apprentice|trainee|associate", r[2], re.I))]}
print("kept", len(data["jobs"]))
s = base64.b64encode(zlib.compress(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode()
for k in range(0, len(s), 8000): print("SNAP", s[k:k + 8000])
