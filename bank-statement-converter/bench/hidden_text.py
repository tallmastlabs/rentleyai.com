import os, sys, collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import typed,proof
from hidden import line
F=lambda v:f'{abs(v):,.2f}'
out=collections.Counter()
def run(tag,texts,want):
    pages,r=typed.read(texts)
    ask=r['summary'].get('cardOrBank')=='ask'
    d=[] if ask else proof.check(pages,r)['doubts']
    got=[(t['date'],t['description'],t['amount']) for t in r['transactions'] if not t.get('pending')]
    k='stop' if ask or d else 'right' if sorted((x[0],x[2]) for x in got)==sorted((x[0],x[2]) for x in want) and all(any(w[1]==g[1] and w[2]==g[2] for g in got) for w in want) else 'WRONG'
    out[k]+=1
    if k=='WRONG' or '-v' in sys.argv: print(k,tag,got,[x['kind'] for x in d])
H=['Everyday Checking Account','Statement period 03/01/2026 - 03/31/2026','Opening Balance 1,000.00']; E='Closing Balance 926.18'; hd=line('Date','Description','Amount')
W=[('2026-03-04','RIVER CAFE',-25.47),('2026-03-12','LAGOON HOTEL',-36.1),('2026-03-20','ORIEL MARKET',-12.25)]
def body(rows,f=lambda i,l:[l]):
    o=[]
    for i,(d,t,a) in enumerate(rows): o+=f(i,line(f'{d[5:7]}/{d[8:]}/2026',t,('-' if a<0 else '')+F(a)))
    return o
# text under, above and beside a row: may belong to it, must be in it or asked
for extra in ('FLIGHT 03/25 TO PARIS','REF 8812345','ROOM 12 NIGHTS 3','INVOICE 10.00 PAID','80.00 USD AT 1.10','AMSTERDAM NL','TO: J SMITH','MERCHANT CATEGORY 5812','CARD 1234','(see note 3)'):
    for ind in (14,2,16,30):
        t='\n'.join(H+[hd]+body(W,lambda i,l:[l]+([' '*ind+extra] if i==1 else []))+[E])
        want=[(d,x+(' '+extra if x=='LAGOON HOTEL' else ''),a) for d,x,a in W]
        run(('under',extra,ind),t,want)
# footers and notes between rows and across pages
for note in ('Page 1 of 2','Continued on next page','Thank you for banking with us','Member FDIC','Call 1-800-555-1234','Fees may apply. See terms.'):
    t='\n'.join(H+[hd]+body(W,lambda i,l:[l]+([note] if i==1 else []))+[E]); run(('note',note),t,W)
    a=body(W); run(('note page',note),['\n'.join(H+[hd]+a[:2]+['',note]),'\n'.join(['Everyday Checking Account',hd]+a[2:]+[E])],W)
print(out)
sys.exit(out["WRONG"] > 0)
