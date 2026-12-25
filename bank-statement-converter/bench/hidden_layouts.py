import os, sys,itertools,collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hidden, typed
from hidden import DATES, AMOUNTS, line
L=lambda d,t,a='',b='',c='': f'{d:<12}{t:<32}{a:>11}{b:>12}{c:>12}'
P=['Everyday Checking Account','Statement period 03/01/2026 - 03/31/2026','Opening Balance 1,000.00']; E='Closing Balance 926.18'
base=[('04','RIVER CAFE',-25.47),('12','BARN GROCER',-36.1),('20','ORIEL MARKET',-12.25)]
truth=lambda pair:[(f'2026-03-{d}',t,a) for d,t,a in base+pair]
out=collections.Counter()
def run(tag,text,pair,also=()):
    k,g=hidden.judge(text,truth(pair)); out[k]+=1
    if k=='WRONG' or '-v' in sys.argv: print(k,tag,[x for x in g])
pair=[('14','LAGOON HOTEL',-80.0),('15','LAGOON HOTEL REFUND',80.0)]
F=lambda v:f'{abs(v):,.2f}'
def cols(rows,bal=None):
    b=1000; o=[]
    for d,t,a in rows:
        b+=a; o.append(L(f'03/{d}/2026',t,F(a) if a<0 else '',F(a) if a>0 else '',F(b) if bal and bal(t) else ''))
    return o
H=L('Date','Description','Debit','Credit'); HB=L('Date','Description','Debit','Credit','Balance')
rows=base[:2]+pair+base[2:]
run('columns','\n'.join(P+[H]+cols(rows)+[E]),pair)
run('columns, some balances','\n'.join(P+[HB]+cols(rows,lambda t:'REFUND' in t or 'ORIEL' in t)+[E]),pair)
for titles in (('Withdrawals','Deposits'),('Checks and debits','Credits'),('Money out','Money in'),('Paid out','Paid in'),('Card purchases','Refunds'),('Transactions','Reversals'),('Electronic payments','Other items'),('Purchases','Returned items'),('ATM','Misc'),('Activity','Adjustments')):
  for sign in (0,1):
    a=[line(f'03/{d}/2026',t,('-' if sign else '')+F(v)) for d,t,v in rows if v<0]; c=[line(f'03/{d}/2026',t,F(v)) for d,t,v in rows if v>0]
    run(('sections',titles,sign),'\n'.join(P+[titles[0],line('Date','Description','Amount')]+a+[titles[1],line('Date','Description','Amount')]+c+[E]),pair)
    for where in ('last','after','before'):
        extra=[line(f'03/{d}/2026',t,('-' if v<0 else '')+F(v)) for d,t,v in pair]
        body=[line(f'03/{d}/2026',t,'-'+F(v)) for d,t,v in base]
        hd=line('Date','Description','Amount')
        if where=='last': tx=P+[titles[0],hd]+body+[titles[1]]+extra+[E]
        elif where=='after': tx=P+[titles[0],hd]+body+[E,titles[1]]+extra
        else: tx=P+[titles[1],hd]+extra+[titles[0]]+body+[E]
        run((where,titles),'\n'.join(tx),pair)
two=[]
for d,t,v in rows: two+=[f'03/{d}/2026  {t}',line('','CARD 1234',('-' if v<0 else '')+F(v))]
run('two lines','\n'.join(P+[line('Date','Description','Amount')]+two+[E]),pair)
two=[]
for d,t,v in rows: two+=[f'03/{d}/2026  {t}' if t in('LAGOON HOTEL','LAGOON HOTEL REFUND') else line(f'03/{d}/2026',t,'-'+F(v))]+([line('','CARD 1234',('-' if v<0 else '')+F(v))] if 'LAGOON' in t else [])
run('two lines, pair only','\n'.join(P+[line('Date','Description','Amount')]+two+[E]),pair)
S=lambda r:f'03/{r[0]}/26 {r[1]:<20}{("-" if r[2]<0 else "")+F(r[2]):>8}'
run('side by side','\n'.join(P+[S(rows[0])+'   '+S(rows[1]),S(pair[0])+'   '+S(pair[1]),S(rows[4])]+[E]),pair)
run('side by side pair only','\n'.join(P+[line('Date','Description','Amount')]+[line(f'03/{d}/2026',t,'-'+F(v)) for d,t,v in base[:2]]+[S(pair[0])+'   '+S(pair[1])]+[line(f'03/20/2026','ORIEL MARKET','-12.25')]+[E]),pair)
s1=lambda d,t,v:line(f'03/{d}/2026',t,('-' if v<0 else '')+F(v))
hd=line('Date','Description','Amount')
for gap in (1,2,4,8):
    run(('gap',gap),'\n'.join(P+[hd]+[s1(*r) for r in base]+['']*gap+[s1(*r) for r in pair]+[E]),pair)
    run(('gap, no date',gap),'\n'.join(P+[hd]+[s1(*r) for r in base]+['']*gap+[line('',t,('-' if v<0 else '')+F(v)) for d,t,v in pair]+[E]),pair)
for note in ('Fee','Service charge','Interest','Exchange rate','Foreign','Card total','Subtotal','Balance transfer','Total Wine','Opening Table','Balance Yoga','Closing gift','Minimum Fashion','Limit Bar','Rate shop','Previous Records','Page One Books','Statement copy','Amount Due Cafe','Beginning Yoga','Ending Scene Pub','New Balance Shoes','Available Foods','Credit Karma','Account Shop'):
    q=[('14',note.upper(),-80.0),('15',note.upper()+' REFUND',80.0)]
    run(('name',note),'\n'.join(P+[hd]+[s1(*r) for r in base[:2]+q+base[2:]]+[E]),q)
    c=[r if r[2]<0 else r for r in base[:2]+q+base[2:]]
    run(('name in columns',note),'\n'.join(P+[H]+cols(c)+[E]),q)
print(out)
sys.exit(out["WRONG"] > 0)
