import os, sys,collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hidden, typed
from hidden import line
out=collections.Counter(); F=lambda v:f'{abs(v):,.2f}'
R=lambda d,t,v:line(f'03/{d:02}/2026',t,('-' if v<0 else '')+F(v)); hd=line('Date','Description','Amount')
base=[(4,'RIVER CAFE',-25.47),(12,'BARN GROCER',-36.1),(20,'ORIEL MARKET',-12.25)]; pair=[(14,'LAGOON HOTEL',-80.0),(15,'LAGOON HOTEL REFUND',80.0)]
HB=['Everyday Checking Account','Statement period 03/01/2026 - 03/31/2026','Opening Balance 1,000.00']; E='Closing Balance 926.18'
def run(tag,texts,rows,year='2026'):
    k,g=hidden.judge(texts,[(f'{y}-{m:02}-{d:02}',t,a) for (y,m,d),t,a in [((r[0] if isinstance(r[0],tuple) else (2026,3,r[0])),r[1],r[2]) for r in rows]]); out[k]+=1
    if k=='WRONG' or '-v' in sys.argv: print(k,tag,g)
top=['Everyday Checking Account','Page 2 of 2']
rows=base[:2]+pair+base[2:]
x=[R(*r) for r in rows]
for cut in range(1,5):
    a='\n'.join(HB+[hd]+x[:cut]); 
    run(('page',cut),[a,'\n'.join(top+[hd]+x[cut:]+[E])],rows)
    run(('page, no heading',cut),[a,'\n'.join(x[cut:]+[E])],rows)
    run(('page, continued',cut),[a+'\nContinued on next page','\n'.join(['Transactions (continued)']+x[cut:]+[E])],rows)
    run(('repeat of last two',cut),[a,'\n'.join(top+[hd]+x[max(0,cut-2):cut]+x[cut:]+[E])],rows)
    run(('page sums',cut),[a+f'\nPage total {sum(r[2] for r in rows[:cut]):,.2f}','\n'.join(top+[hd]+x[cut:]+[E])],rows)
run('pair on own page',['\n'.join(HB+[hd]+[R(*r) for r in base]+[E]),'\n'.join(['Other activity',hd]+[R(*r) for r in pair])],base+pair)
run('pair on own page before',['\n'.join(['Other activity',hd]+[R(*r) for r in pair]),'\n'.join(HB+[hd]+[R(*r) for r in base]+[E])],base+pair)
# year turn
for f,yr in (('{m:02}/{d:02}',0),('{m:02}/{d:02}/{y}',1)):
    q=[((2025,12,20),'RIVER CAFE',-25.47),((2025,12,30),'LAGOON HOTEL',-80.0),((2026,1,2),'LAGOON HOTEL REFUND',80.0),((2026,1,8),'BARN GROCER',-48.35)]
    for per in ('Statement period 12/15/2025 - 01/14/2026','Statement date 01/14/2026','January 2026','Statement date January 14, 2026'):
        run(('turn',f,per),'\n'.join([HB[0],per,HB[2],hd]+[line(f.format(y=r[0][0],m=r[0][1],d=r[0][2]),r[1],('-' if r[2]<0 else '')+F(r[2])) for r in q]+[E]),q)
# numbers in descriptions
for t in ('STORE 14.99 DEAL','PAY 80.00 LATER','7-ELEVEN 100.00','CLUB 24/7','INV 03/02','REF 1234567','20% OFF 10.00','USD 80.00 AT 1.1','ORDER 12.50-','3.99 SHOP','99 CENTS ONLY','UNIT 5 80.00','1,000.00 CLUB'):
    q=[(14,t,-80.0),(15,'REFUND '+t,80.0)]; r2=base[:2]+q+base[2:]
    run(('digits',t),'\n'.join(HB+[hd]+[R(*r) for r in r2]+[E]),r2)
    b=1000;o=[]
    for r in r2:
        b+=r[2]; o.append(R(*r)+f'{b:>14,.2f}')
    run(('digits, balance',t),'\n'.join(HB+[hd+f'{"Balance":>14}']+o+[E]),r2)
# amounts without any sign, by words only
for a,c in (('Withdrawal','Deposit'),('Debit','Credit'),('Purchase','Refund'),('Payment','Receipt'),('Check','Deposit'),('W/D','DEP'),('D','C')):
    q=[(4,'RIVER CAFE',-73.82),(14,'LAGOON HOTEL',-80.0),(15,'LAGOON HOTEL',80.0)]
    run(('type column',a),'\n'.join(HB+[line('Date','Type       Description','Amount')]+[line(f'03/{d:02}/2026',f'{a if v<0 else c:<11}{t}',F(v)) for d,t,v in q]+[E]),q)
    run(('type after',a),'\n'.join(HB+[line('Date','Description','Amount')+'  Type']+[line(f'03/{d:02}/2026',t,F(v))+'  '+(a if v<0 else c) for d,t,v in q]+[E]),q)
    q2=[(4,'RIVER CAFE',-73.82),(14,'LAGOON HOTEL',80.0),(15,'LAGOON HOTEL',-80.0)]
    run(('no words',a),'\n'.join(HB+[hd]+[line(f'03/{d:02}/2026',t,F(v)) for d,t,v in q2]+[E]),q2)
# card
C=['Credit Card Statement','Statement period 03/01/2026 - 03/31/2026','Previous Balance 1,000.00']
for ptxt in ('PAYMENT RECEIVED','AUTOPAY','THANK YOU','REFUND','LAGOON HOTEL'):
  for style in ('minus','CR','none','paren'):
    q=[(4,'RIVER CAFE',-73.82),(14,'LAGOON HOTEL',-80.0),(15,ptxt,80.0)]
    m=lambda v:F(v) if v<0 or style=='none' else '-'+F(v) if style=='minus' else F(v)+' CR' if style=='CR' else '('+F(v)+')'
    run(('card',ptxt,style),'\n'.join(C+[hd]+[line(f'03/{d:02}/2026',t,m(v)) for d,t,v in q]+['New Balance 1,073.82']),q)
print(out)
sys.exit(out["WRONG"] > 0)
