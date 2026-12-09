# Our own re-implementation of olmOCR-bench's test semantics (approximate; not the official runner).
# Usage: put the olmOCR-bench test .jsonl files in the current folder and one Markdown file per PDF named <pdf>_pg1_repeat1.md in OUTDIR, then: python3 olmocr-subset-score.py OUTDIR
# Needs rapidfuzz. Benchmark: https://github.com/allenai/olmocr/tree/main/olmocr/bench (data ODC-BY). MIT licensed, like the rest of this repo.
import json,glob,os,re,sys,unicodedata
from rapidfuzz import fuzz
R={"‘":"'","’":"'","‚":"'","“":'"',"”":'"',"„":'"',"＿":"_","–":"-","—":"-","‑":"-","‒":"-","−":"-","µ":"μ"}
def norm(s):
    if s is None: return None
    s=re.sub(r"<br/?>"," ",s); s=re.sub(r"\s+"," ",s)
    s=re.sub(r"\*\*(.*?)\*\*",r"\1",s); s=re.sub(r"__(.*?)__",r"\1",s); s=re.sub(r"</?[bi]>","",s)
    s=re.sub(r"\*(.*?)\*",r"\1",s); s=re.sub(r"_(.*?)_",r"\1",s)
    s=unicodedata.normalize("NFC",s)
    for a,b in R.items(): s=s.replace(a,b)
    return s
def tables(md):
    out=[];cur=[]
    for line in md.split('\n')+['']:
        l=line.strip()
        if l.startswith('|') and l.count('|')>=2:
            cells=[c.strip() for c in l.strip('|').split('|')]
            if all(re.fullmatch(r':?-{2,}:?',c) or c=='' for c in cells) and cur: continue
            cur.append(cells)
        else:
            if cur: out.append(cur); cur=[]
    return out
def t_table(t,md):
    cell=norm(t['cell']); md_=md
    th=max(0.5,1-t.get('max_diffs',0)/max(1,len(cell)))
    for tb in tables(md_):
        w=max(len(r) for r in tb); tb=[r+['']*(w-len(r)) for r in tb]
        for i,row in enumerate(tb):
            for j,c in enumerate(row):
                if fuzz.ratio(cell,norm(c))/100<th: continue
                ok=True
                def chk(v,x):
                    return v is None or (x is not None and fuzz.ratio(norm(v),norm(x))/100>=max(0.5,1-t.get('max_diffs',0)/max(1,len(v))))
                ok&=chk(t.get('up'),tb[i-1][j] if i>0 else None)
                ok&=chk(t.get('down'),tb[i+1][j] if i+1<len(tb) else None)
                ok&=chk(t.get('left'),row[j-1] if j>0 else None)
                ok&=chk(t.get('right'),row[j+1] if j+1<w else None)
                if t.get('top_heading'): ok&=any(fuzz.ratio(norm(t['top_heading']),norm(tb[k][j]))/100>=0.5 for k in range(0,i))
                if t.get('left_heading'): ok&=any(fuzz.ratio(norm(t['left_heading']),norm(row[k]))/100>=0.5 for k in range(0,j))
                if ok: return True
    return False
def t_text(t,md):
    q=norm(t['text']); m=norm(md)
    if not t.get('case_sensitive',True): q=q.lower(); m=m.lower()
    fn,ln=t.get('first_n'),t.get('last_n')
    if fn and ln: m=m[:fn]+m[-ln:]
    elif fn: m=m[:fn]
    elif ln: m=m[-ln:]
    th=1-t.get('max_diffs',0)/max(1,len(q)); r=fuzz.partial_ratio(q,m)/100
    return r>=th if t['type']=='present' else r<th
def t_order(t,md):
    m=norm(md); b=norm(t['before']); a=norm(t['after'])
    th=100*(1-t.get('max_diffs',0)/max(1,min(len(a),len(b))))-0.01
    x=fuzz.partial_ratio_alignment(b,m); y=fuzz.partial_ratio_alignment(a,m)
    if x.score<th or y.score<th: return False
    return x.dest_start<y.dest_start
def run(cand):
    res={}
    for f in sorted(glob.glob('*.jsonl')):

        ok=n=0
        for l in open(f):
            t=json.loads(l)
            if t['type']=='baseline': continue
            fp=os.path.join(cand,t['pdf'][:-4]+'_pg1_repeat1.md')
            md=open(fp).read() if os.path.exists(fp) else ''
            r={'table':t_table,'present':t_text,'absent':t_text,'order':t_order}[t['type']](t,md)
            ok+=bool(r); n+=1
        res[f[:-6]]=(ok,n)
    return res
for c in sys.argv[1:]:
    r=run(c); tot=sum(a for a,b in r.values()); N=sum(b for a,b in r.values())
    print(c,{k:f"{100*a/b:.1f}% ({a}/{b})" for k,(a,b) in r.items()},f"macro {100*sum(a/b for a,b in r.values())/len(r):.1f}%",f"micro {100*tot/N:.1f}%")
