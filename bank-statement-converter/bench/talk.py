"""Random statements of one to three accounts, every question answered truthfully in random order, through the page's own review.js.
Usage: python3 talk.py <how many> <first seed> [-s, also show the ones that can't be finished]. Exit code 1 when a wrong row was saved."""
import sys, random, json, subprocess, os, collections, tempfile
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[B+'/bench',B+'/py']
import typed, proof, bankparse as b, datetime as dt
SRV='''
import sys,json
sys.path[:0]=[%r,%r]
import bankparse as b, proof
for line in sys.stdin:
    q=json.loads(line)
    if q["before"]: proof.recount(q["r"],q["before"])
    d=proof.check([[b.Word(*w) for w in p] for p in q["pages"]],q["r"])
    print(json.dumps({"r":q["r"],"doubts":d["doubts"],"facts":d["facts"]},default=str),flush=True)
'''%(B+'/bench',B+'/py')
JS='''
import { readFileSync } from 'node:fs'; import { spawn } from 'node:child_process'; import readline from 'node:readline';
const review = await import('file://%s/review.js');
const py = spawn('python3', [process.argv[3]]), rl = readline.createInterface({ input: py.stdout }), it = rl[Symbol.asyncIterator]();
py.stderr.pipe(process.stderr);
const plain = (s) => s.replace(/&quot;/g, '"').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g, '&').replace(/&#39;/g, "'");
for (const c of JSON.parse(readFileSync(process.argv[2], 'utf8'))) {
  const x = { r: c.r, src: {}, doubts: null }, log = [], truth = c.truth; let s = c.seed;
  const rnd = (n) => { s = (s * 1103515245 + 12345) %% 2147483648; return Math.floor(s / 65536) %% n; };
  const look = async () => { py.stdin.write(JSON.stringify({ pages: c.pages, r: x.r, before: x.changed ? x.before : null }) + '\\n'); const l = JSON.parse((await it.next()).value); x.r = l.r; review.take(x, l); };
  const base = c.r; let first = '';
  if (base.summary.readings) {
    const picks = base.summary.cardOrBankParts.map((p) => { if (p.signs) return null; const k = new Set(base.transactions.filter((t) => !p.accounts.length || p.accounts.includes(t.account)).map((t) => truth[t.description] && truth[t.description].card)); return k.size === 1 ? ([...k][0] ? 'card' : 'bank') : null; });
    if (picks.some((k) => !k)) { console.log(JSON.stringify({ seed: c.seed0, state: 'stuck-signs', bad: [], n: 0, want: 0, log: [] })); continue; }
    x.r = structuredClone(review.mix(base, picks)); log.push('first:' + picks);
  }
  review.start(x); await look();
  const right = (t) => { const w = truth[t.description]; return w && t.date === w.date && Math.abs(t.amount - w.amount) < 0.001; };
  let state = 'loop';
  for (let i = 0; i < 40; i++) {
    const html = review.questions(x, 0) + (review.open(x).some((d) => d.kind === 'compare') ? review.table(x, 0) : '');
    const btns = [...html.matchAll(/data-rev="0,(\\w+),([^"]*)">([^<]*)</g)].map((m) => ({ what: m[1], id: plain(m[2]), label: plain(m[3]) }));
    const asks = plain(html).split('<div class="ask">').slice(1).map((h) => ({ h, b: [...h.matchAll(/data-rev="0,(\\w+),(.*?)">([^<]*)</g)].map((m) => ({ what: m[1], id: m[2], label: m[3] })) }));
    if (!review.waiting(x)) { state = 'saved'; break; }
    const can = [];
    for (const a of asks) {
      const named = /Which (?:date|year)[^"]*"([^"]+)"/.exec(a.h), q = named && truth[named[1]] ? named[1] : Object.keys(truth).find((w) => a.h.includes(w)), w = truth[q], ls = a.b.map((z) => z.label), go = (l) => { const z = a.b.find((y) => y.label === l); if (z) can.push(z); };
      if (/Which date is right/.test(a.h)) { const z = a.b.find((y) => y.label.replace(/, \\d+$/, '') === w.long.replace(/, \\d+$/, '')); if (z) can.push(z); } else if (/Which year/.test(a.h)) go(w.date.slice(0, 4));
      else if (/credit card or a bank/.test(a.h)) { const n = /Account (\\S+) was/.exec(a.h); const rows = x.r.transactions.filter((t) => !n || String(t.account) === n[1] ); const k = new Set(rows.map((t) => truth[t.description] && truth[t.description].card)); if (k.size === 1) go([...k][0] ? 'Credit card' : 'Bank account'); }
      else if (/money in or money out\\?/.test(a.h) && w) go(w.amount > 0 ? 'Money in' : 'Money out');
      else if (ls.includes('Money in') && w) go(w.amount > 0 ? 'Money in' : 'Money out');
      else if (ls.includes('It is right as shown')) { const z = a.b.find((y) => y.what === 'right'), t = x.r.transactions.find((r) => String(r.k) === z.id); if (t && right(t)) can.push(z); }
      else if (ls.includes('The dates are right')) { if (x.r.transactions.every(right)) go('The dates are right'); }
      else if (/Which currency/.test(a.h)) go('USD');
      else if (/belong to one account/.test(a.h)) { if (c.n === 1) go('Yes, one account'); }
    }
    // now and then somebody corrects a row by hand instead of answering
    const off = x.r.transactions.filter((t) => truth[t.description] && (!right(t) || rnd(6) === 0));
    if (off.length && rnd(3) === 0) {
      const t = off[rnd(off.length)], w = truth[t.description], v = (o) => ({ value: o == null ? '' : String(o) });
      log.push('typed:' + t.description + ' ' + t.date + '>' + w.date);
      const said = review.fix(x, String(t.k), { elements: { date: v(w.date), description: v(t.description), out: v(w.amount < 0 ? -w.amount : null), in: v(w.amount > 0 ? w.amount : null), balance: v(t.balance) } });
      if (said) throw new Error(said); await look(); continue;
    }
    if (!can.length) for (const z of btns) if (z.what === 'ok' && /match page/.test(z.label) && x.r.transactions.every(right)) can.push(z);
    if (!can.length) { state = 'stuck'; log.push(asks.map((a) => a.h.slice(0, 160).replace(/<[^>]*>/g,'')).join(' || ')); break; }
    const z = can[rnd(can.length)]; log.push(`${z.what}:${z.label}`); review.act(x, z.what, z.id); await look();
  }
  const bad = x.r.transactions.filter((t) => !right(t));
  console.log(JSON.stringify({ seed: c.seed0, state, bad: bad.map((t) => [t.date, t.description, t.amount]), n: x.r.transactions.length, want: Object.keys(truth).length, log }));
}
py.stdin.end();
'''%B
NAMES=['ALDER CAFE','OWL INN','FIR BOOKS','PLUM HOTEL','BARN GROCER','WILLOW RIDGE','HILLFOG MARKET','ROSEVALE GARAGE','ORIEL FABRICS','TIDE MOTEL','MOSS BAKERY','ELM SHOES']
def make(seed):
    R=random.Random(seed); n=R.choice([1,2,2,2,3]); names=NAMES[:]; R.shuffle(names); texts=[]; truth={}
    shareyear=R.random()<.5; same_page=R.random()<.3; yr=R.choice([2024,2025,2026])
    for a in range(n):
        dmy=R.random()<.5; card=R.random()<.3; bal=R.random()<.4; year=shareyear if R.random()<.8 else not shareyear
        d=dt.date(yr,R.randint(1,12),R.randint(1,9)); rows=[]
        for k in range(R.randint(2,4)):
            m=names.pop() if names else 'SHOP %d%s'%(a,'ABCDEF'[k]); amt=round(R.uniform(3,300),2); inn=R.random()<.35
            rows.append((d,m,amt if inn else -amt)); d+=dt.timedelta(R.choice([0,1,2,3,30]))
        op=R.randint(500,3000); money=op; out=[]
        title=R.choice(['Account {}','Everyday Checking Account {}','Savings Account {}'] if not card else ['Visa Card {}','Account {}','Credit Card Account {}']).format(1111*(a+1))
        out+= [title,('Previous Balance ' if card else 'Opening Balance ')+f'{op:,.2f}','%-16s%-32s%12s'%('Date','Description','Amount')+('%14s'%'Balance' if bal else '')]
        for d,m,v in rows:
            p=-v if card else v; money+=p; f='%d/%m' if dmy else '%m/%d'
            txt=m+(' REFUND' if card and v>0 else ' DEPOSIT' if v>0 else ''); truth[txt]={'date':d.isoformat(),'amount':v,'long':d.strftime('%B %-d, %Y'),'card':card}
            out.append('%-16s%-32s%12s'%(d.strftime(f+('/%Y' if year else '')),txt,f'{p:,.2f}')+('%14s'%f'{money:,.2f}' if bal else ''))
        out.append(('New Balance ' if card else 'Closing Balance ')+f'{money:,.2f}'); texts.append('\n'.join(out))
    if same_page: texts=['\n'.join(texts)]
    return texts,truth,n
if __name__=='__main__':
    N,F=int(sys.argv[1]),int(sys.argv[2]); cases=[]; keep={}
    for s in range(F,F+N):
        t,truth,n=make(s); pages,r=typed.read(t); keep[s]=t
        if not r['transactions']: continue
        cases.append({'r':r,'pages':[[(w.x0,w.y0,w.x1,w.y1,w.t) for w in p] for p in pages],'truth':truth,'seed':s%2147483648,'seed0':s,'n':n,'names':{}})
    d=tempfile.mkdtemp(); open(d+'/a.mjs','w').write(JS); open(d+'/s.py','w').write(SRV); json.dump(cases,open(d+'/c.json','w'),default=str)
    out=subprocess.run(['node',d+'/a.mjs',d+'/c.json',d+'/s.py'],capture_output=True,text=True); print(out.stderr[-1500:])
    cnt=collections.Counter(); shown=0
    for l in out.stdout.splitlines():
        g=json.loads(l); wrong=g['state']=='saved' and (g['bad'] or g['n']!=g['want']); k='WRONG' if wrong else g['state']; cnt[k]+=1
        if wrong and shown<4 or '-s' in sys.argv and k=='stuck' and shown<6: shown+=1; print(k,g,'\n'+'\n=====\n'.join(keep[g['seed']]))
    print(cnt)
    sys.exit(cnt['WRONG'] > 0)
