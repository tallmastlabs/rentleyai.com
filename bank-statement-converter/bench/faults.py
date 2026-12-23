"""Lasting tests for wrong rows that still 'added up' (found 23 December 2026), and look-alikes that must stay as they are.
All statements are invented. Usage: python3 faults.py [path to bankparse.py]. Exit code 1 when a case changes."""
import importlib.util, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
PATH = ARGS[0] if ARGS else next(p for p in (os.path.join(HERE, '..', 'py', 'bankparse.py'), os.path.join(HERE, '..', 'src', 'bankparse.py')) if os.path.exists(p))
sp=importlib.util.spec_from_file_location('bankparse',PATH);b=importlib.util.module_from_spec(sp);sys.modules['bankparse']=b;sp.loader.exec_module(b)
W=5.0
def page(rows):
    ws=[];y=60
    for r in rows:
        if isinstance(r,str): r=[(40,r)]
        for x,t in r:
            right = x<0
            if right: x=-x-len(t)*W          # negative x = right edge
            for w in t.split(' '):
                if w: ws.append(b.Word(x,y,x+len(w)*W,y+9,w))
                x+=(len(w)+0.6)*W
        y+=14
    return ws
GOT = {}
def T(name, rows):
    try:
        s = b.parse_pages([page(rows)])
    except Exception as e:
        GOT[name] = repr(e); return
    m = s['summary']
    GOT[name] = [m['reconciled'], m['openingBalance'], m['closingBalance']] + [[t['date'], t['description'], t['amount'], t['balance'], t['reference'], bool(t.get('note'))] for t in s['transactions']]
D,X,A,B,C=40,110,-380,-460,-540
def R(d,x,**k): return [(D,d),(X,x)]+[(c,v) for c,v in k.get('m',[])]
H=lambda *m:[(D,'Date'),(X,'Description')]+list(m)
HB=H((A,'Amount'),(C,'Balance'))
yr='Statement Period: 03/01/2026 to 03/31/2026'
T('1 card with balance',['VISA CREDIT CARD STATEMENT',yr,'Opening Balance 100.00',HB,R('03/05','COFFEE SHOP',m=[(A,'20.00'),(C,'120.00')]),R('03/10','PAYMENT THANK YOU',m=[(A,'-50.00'),(C,'70.00')]),'Closing Balance 70.00'])
T('2 no opening',[yr,HB,R('03/05','DIRECT DEPOSIT',m=[(A,'1,000.00'),(C,'2,500.00')]),R('03/06','GROCERY STORE',m=[(A,'50.00'),(C,'2,450.00')]),'Closing Balance 2,450.00'])
H2=H((A,'Debit'),(B,'Credit'))
T('3 zero in unused col',[yr,'Opening Balance 1,000.00',H2,R('03/05','COFFEE SHOP',m=[(A,'12.50'),(B,'0.00')]),R('03/06','PAYROLL',m=[(A,'0.00'),(B,'500.00')]),'Closing Balance 1,487.50'])
H3=H((A,'Debit'),(C,'Balance'))
T('4 total wine',[yr,'Opening Balance 1,000.00',H3,R('03/05','COFFEE SHOP',m=[(A,'20.00'),(C,'980.00')]),R('03/10','TOTAL WINE',m=[(A,'30.00'),(C,'950.00')])])
T('4b total wine, printed closing',[yr,'Opening Balance 1,000.00',H3,R('03/05','COFFEE SHOP',m=[(A,'20.00'),(C,'980.00')]),R('03/10','TOTAL WINE',m=[(A,'30.00'),(C,'950.00')]),'Closing Balance 950.00'])
T('4c new balance shoes mid',[yr,'Opening Balance 1,000.00',H3,R('03/05','COFFEE SHOP',m=[(A,'20.00'),(C,'980.00')]),R('03/10','NEW BALANCE SHOES',m=[(A,'120.00'),(C,'860.00')]),R('03/11','LUNCH',m=[(A,'10.00'),(C,'850.00')])])
HA=H((A,'Amount'))
T('5 subtotal',[yr,HA,'Deposits',R('03/05','PAYROLL',m=[(A,'500.00')]),'Subtotal Deposits 500.00',R('03/08','GRAND OPENING BONUS',m=[(A,'700.00')]),'Total Deposits 1,200.00','Withdrawals',R('03/10','RENT',m=[(A,'300.00')]),'Total Withdrawals 300.00'])
T('6 future date',['Statement Period: 01/01/2026 to 01/31/2026','CD Maturity Date: 06/15/2028','Opening Balance 1,000.00',HB,R('01/05','RENT',m=[(A,'-500.00'),(C,'500.00')]),R('01/20','PAYROLL',m=[(A,'1,000.00'),(C,'1,500.00')]),'Closing Balance 1,500.00'])
T('7 marathon 15',['Statement 01/31/2026','Opening Balance 1,000.00',H3,R('01/05','COFFEE SHOP',m=[(A,'10.00'),(C,'990.00')]),[(X,'MARATHON 15 GAS'),(A,'40.00'),(C,'950.00')],[(X,'MARKET 22 FOODS'),(A,'30.00'),(C,'920.00')],'Closing Balance 920.00'])
T('8 24 hour fitness',['Statement Date: 31 Jan 2026','Opening Balance 1,000.00',H3,[(40,'03 Jan'),(74,'24 HOUR FITNESS'),(A,'35.00'),(C,'965.00')],'Closing Balance 965.00'])
T('8b wider gap',['Statement Date: 31 Jan 2026','Opening Balance 1,000.00',H3,[(40,'03 Jan'),(110,'24 HOUR FITNESS'),(A,'35.00'),(C,'965.00')],'Closing Balance 965.00'])
T('9 leap',['Statement Period: 02/01/2024 to 01/31/2025',H3,R('02/29','LEAP DAY FEE',m=[(A,'25.00'),(C,'975.00')]),R('03/01','COFFEE',m=[(A,'5.00'),(C,'970.00')]),'Closing Balance 970.00'])
T('10 split',[yr,'Opening Balance 1,000.00',HB,R('03/05','FEE $0.00 REF 03/04',m=[(A,'50.00'),(C,'950.00')]),'Closing Balance 950.00'])
nb='\u00a0'
T('11 nbsp',['Ancien solde 1'+nb+'500,00',[(D,'Date'),(X,'Libellé'),(A,'Débit'),(C,'Solde')],R('05/03/2026','CAFE',m=[(A,'50,00'),(C,'1'+nb+'450,00')]),'Nouveau solde 1'+nb+'450,00'])
T('14 rupee',['Statement Date: 31 Jan 2026','Opening Balance ₹1,00,000.00',HB,R('05/01/2026','RENT',m=[(A,'₹25,000.00'),(C,'₹75,000.00')]),'Closing Balance ₹75,000.00'])
T('14b rupee, bare',['Statement Date: 31 Jan 2026','Currency INR','Opening Balance 1,00,000.00',HB,R('05/01/2026','RENT',m=[(A,'25,000.00'),(C,'75,000.00')]),'Closing Balance 75,000.00'])
T('14c two-up checks',[yr,'Checks',[(40,'Number'),(100,'Date'),(-200,'Amount'),(280,'Number'),(340,'Date'),(-440,'Amount')],[(40,'1001'),(100,'03/05'),(-200,'150.00'),(280,'1002'),(340,'03/06'),(-440,'200.00')],'Total Checks 350.00'])

# look-alikes and neighbours
H2=H((A,'Debit'),(B,'Credit'));H3=H((A,'Debit'),(C,'Balance'));HA=H((A,'Amount'))
def L(d,desc,a=None,bal=None,ac=A): return R(d,desc,m=([(ac,a)] if a else [])+([(C,bal)] if bal else []))
T('bank stmt with credit card payment, signed',[yr,'Checking Account','Beginning Balance 100.00',HB,L('03/05','CREDIT CARD PAYMENT','-20.00','80.00'),L('03/06','DIRECT DEPOSIT','50.00','130.00'),'Ending Balance 130.00'])
T('bank stmt credit limit note, no bank words, signed',[yr,'Credit limit increase offer','Beginning Balance 100.00',HB,L('03/05','ACME','-20.00','80.00'),L('03/06','JOE','50.00','130.00'),'Ending Balance 130.00'])
T('card, plain purchases, no payment',['Credit Card Statement','Minimum Payment 25.00',yr,'Previous Balance 100.00',HB,L('03/05','ACME','20.00','120.00'),L('03/06','JOE','30.00','150.00'),'New Balance 150.00'])
T('card owed with CR balance',['Credit Card Statement','Minimum Payment 25.00',yr,'Previous Balance 10.00',HB,L('03/05','PAYMENT THANK YOU','-30.00','20.00 CR'),L('03/06','JOE','50.00','30.00'),L('03/07','BOB','50.00','80.00'),'New Balance 80.00'])
T('card balances negative',['Credit Card Statement','Minimum Payment 25.00',yr,'Previous Balance -100.00',HB,L('03/05','ACME','20.00','-120.00'),L('03/06','PAYMENT THANK YOU','50.00','-70.00'),'New Balance -70.00'])
T('dated labels',[yr,HB,L('03/01','Beginning Balance',None,'100.00'),L('03/05','ACME','-20.00','80.00'),L('03/31','Ending Balance',None,'80.00')])
T('dated total/closing single col',[yr,HA,L('03/01','Opening Balance','100.00'),L('03/05','ACME','-20.00'),L('03/31','Closing Balance','80.00')])
T('dated Total withdrawals',[yr,HA,'Opening Balance 100.00',L('03/05','ACME','-20.00'),L('03/31','Total withdrawals this period','20.00'),'Closing Balance 80.00'])
T('opening deposit',[yr,HB,L('03/01','OPENING DEPOSIT','500.00','500.00'),L('03/05','ACME','-20.00','480.00'),'Ending Balance 480.00'])
T('undated total wine, day grouped',[yr,'Opening Balance 1,000.00',H3,L('03/05','ACME','20.00','980.00'),[(X,'TOTAL WINE'),(A,'30.00'),(C,'950.00')],'Closing Balance 950.00'])
T('undated checking total',[yr,'Opening Balance 1,000.00',H3,L('03/05','ACME','20.00','980.00'),[(X,'Total Checking Plus'),(A,'20.00'),(C,'980.00')],'Closing Balance 980.00'])
T('new balance w/ number + city',[yr,'Opening Balance 1,000.00',H3,L('03/05','NEW BALANCE 0123','20.00','980.00'),'Closing Balance 980.00'])
T('yy real years',['Opening Balance 100.00',H3]+[[(40,f'{d:02d} Jan 24'),(110,'SHOP'),(A,'10.00'),(C,f'{b}.00')] for d,b in((3,90),(4,80),(5,70),(6,60))]+['Closing Balance 60.00'])
T('yy over new year',['Statement 31 Jan 2025','Opening Balance 100.00',H3,[(40,'30 Dec 24'),(110,'SHOP'),(A,'10.00'),(C,'90.00')],[(40,'03 Jan 25'),(110,'SHOP'),(A,'10.00'),(C,'80.00')]])
T('two-up tx',[yr,HA,[(40,'03/05'),(90,'ACME'),(-200,'10.00'),(280,'03/06'),(330,'JOE'),(-440,'20.00')]])
T('two-up daily',[yr,[(40,'Date'),(100,'Description'),(-380,'Amount')],L('03/04','X','5.00'),[(40,'03/05'),(-200,'0.00'),(280,'03/06'),(-440,'20.00')]])
T('dec-jan',['Statement Period: 12/17/2025 to 01/16/2026','Card expires 12/31/2026','Opening Balance 100.00',HB,L('12/20','ACME','-20.00','80.00'),L('01/05','JOE','-20.00','60.00'),'Closing Balance 60.00'])
T('subtotals only',[yr,HA,'Deposits',L('03/05','PAY','500.00'),'Subtotal Deposits 500.00',L('03/08','PAY2','700.00'),'Subtotal Deposits 700.00','Withdrawals',L('03/10','RENT','300.00'),'Total Withdrawals 300.00'])
T('french million',['Ancien solde 1 234 567,89',[(D,'Date'),(X,'Libellé'),(A,'Débit'),(C,'Solde')],R('05/03/2026','CAFE',m=[(A,'50,00'),(C,'1 234 517,89')]),'Nouveau solde 1 234 517,89'])
T('CAD/AUD',['Opening Balance CA$100.00',HB,L('03/05/2026','X','-CA$20.00','CAD80.00'),L('03/06/2026','Y','A$20.00','AUD100.00'),'Closing Balance C$100.00'])
T('guess first, later chain wrong',[yr,HB,L('03/05','SHOP','10.00','90.00'),L('03/06','SHOP2','10.00','70.00')])
T('02/30 bad date',[yr,'Opening Balance 100.00',HB,L('03/05','SHOP','-10.00','90.00'),L('02/30','SHOP2','-10.00','80.00'),'Closing Balance 80.00'])
T('new bal label two money',[yr,'Opening Balance 100.00',H2+[(C,'Balance')],R('03/05','SHOP',m=[(A,'10.00'),(C,'90.00')]),R('03/31','Totals',m=[(A,'10.00'),(B,'5.00')])])
T('card limit only, title-less',['Credit limit 5,000.00',yr,'Previous Balance 100.00',HB,L('03/05','ACME','20.00','120.00'),L('03/06','JOE','30.00','150.00'),'New Balance 150.00'])

# found by ChatGPT and by random statements in the check before release
LB=[(D,'Date'),(X,'Description'),(330,'Amount'),(420,'Balance')]
def K(d,x,a,bal): return [(D,d),(X,x),(330,a),(420,bal)]
T('left-aligned signed column, no opening',[yr,LB,K('03/05','DIRECT DEPOSIT','10,000.00','10,500.00'),K('03/06','RENT','-1,200.00','9,300.00'),K('03/07','REFUND CAFE','20.00','9,320.00')])
T('left-aligned unsigned column, no opening',[yr,LB,K('03/05','ACME','10,000.00','10,500.00'),K('03/06','RENT','1,200.00','9,300.00'),K('03/07','CAFE','20.00','9,320.00')])
T('bank account paying a card',[yr,'Checking Account','Opening Balance 500.00',HB,L('03/05','VISA CREDIT CARD AUTOPAY THANK YOU','-100.00','400.00'),L('03/06','GROCERY STORE','-20.00','380.00'),'Closing Balance 380.00'])
T('bank account paying a card, no bank words',[yr,'Opening Balance 500.00',HB,L('03/05','VISA CREDIT CARD AUTOPAY THANK YOU','-100.00','400.00'),L('03/06','GROCERY STORE','-20.00','380.00'),'Closing Balance 380.00'])
T('bank account, card advert',[yr,'Pay your credit card statement online','Previous Balance 100.00',HB,L('03/05','ACME','-20.00','80.00'),L('03/06','JOE','50.00','130.00'),'New Balance 130.00'])
T('two-up with currency',[yr,'Opening Balance 100.00',HA,[(40,'03/05'),(90,'BOOKSTORE'),(-200,'-10.00'),(205,'USD'),(280,'03/07'),(330,'CAFE'),(-440,'-5.00'),(445,'USD')],[(40,'03/06'),(90,'REFUND'),(-200,'+10.00'),(205,'USD'),(280,'03/08'),(330,'GROCERY'),(-440,'-15.00'),(445,'USD')],'Closing Balance 80.00'])
T('dated category totals',[yr,'Opening Balance 100.00',HA,L('03/05','POS PURCHASE CAFE','-20.00'),L('03/06','ACH REFUND','20.00'),L('03/31','Total POS Purchases','-20.00'),L('03/31','Total ACH Deposits','20.00'),'Closing Balance 100.00'])
T('previous statement date',['Previous Statement Date: 12/31/2025','01/01/2026 - 01/31/2026','Opening Balance 100.00',HB,L('01/05','ACME','-20.00','80.00'),'Closing Balance 80.00'])
T('US statement quoting a pound rate',['Statement Date: February 28, 2026','Exchange rate £1 = $1.27','Opening Balance $100.00',HB,L('02/05/2026','ACME','-$20.00','$80.00'),'Closing Balance $80.00'])
T('US statement in USD, no dollar signs, quoting a pound rate',['Statement Date: February 28, 2026','All amounts in USD','Exchange rate £1 = 1.27','Opening Balance 100.00',HB,L('02/05/2026','ACME','-20.00','80.00'),'Closing Balance 80.00'])
T('fee and its reversal, no signs, printed totals',[yr,'Opening Balance 100.00',HA,L('03/05','CASH DEPOSIT FEE','5.00'),L('03/06','REVERSAL CASH DEPOSIT FEE','5.00'),'Total Deposits 5.00','Total Withdrawals 5.00','Closing Balance 100.00'])
T('fee and its reversal, no signs',[yr,'Opening Balance 100.00',HA,L('03/05','CASH DEPOSIT FEE','5.00'),L('03/06','REVERSAL CASH DEPOSIT FEE','5.00'),'Closing Balance 100.00'])
T('all money in, no signs',[yr,'Opening Balance 100.00',HA,L('03/05','ACME','5.00'),L('03/06','JOE','7.00'),'Closing Balance 112.00'])
T('independent subtotal',[yr,HA,'Deposits',L('03/05','PAY','500.00'),'Total Deposits 500.00','Withdrawals',L('03/06','RENT','300.00'),'Total Withdrawals 300.00','Checks',L('03/07','CHECK 101','100.00'),'Subtotal Checks 100.00'])
T('card paid to zero',['Credit Card Statement',yr,'Previous Balance 100.00',HB,L('03/05','PAYMENT THANK YOU','-100.00','0.00'),'New Balance 0.00'])
T('card with beginning and ending balance',['Credit Card Statement',yr,'Beginning Balance 100.00',HB,L('03/05','ACME','20.00','120.00'),L('03/06','JOE','30.00','150.00'),'Ending Balance 150.00'])
T('card, no opening, unsigned payment first',['Credit Card Statement',yr,HB,L('03/05','PAYMENT THANK YOU','50.00','150.00'),L('03/06','PURCHASE','20.00','170.00'),'New Balance 170.00'])
T('new balance shoes and refund',[yr,'Opening Balance 100.00',HA,L('03/05','NEW BALANCE 0123','-60.00'),L('03/06','NEW BALANCE 0123','60.00'),L('03/07','CAFE','-5.00'),'Closing Balance 95.00'])
T('fee note with a date, no words after',[yr,'Opening Balance 100.00',HB,R('03/05','ATM FEE $0.00 03/04',m=[(A,'-20.00'),(C,'80.00')]),'Closing Balance 80.00'])
T('period backwards month first',['Statement Period: 11/11/2024 to 10/12/2024','Opening Balance 100.00',HB,L('27 Nov','ACME','-20.00','80.00'),L('05 Dec','JOE','-10.00','70.00'),'Closing Balance 70.00'])
T('period backwards month first, numbers',['Statement Period: 03/07/2025 to 01/08/2025','Opening Balance 100.00',HB,L('04/07/2025','ACME','-20.00','80.00'),L('01/08/2025','JOE','-10.00','70.00'),'Closing Balance 70.00'])
T('payroll tax and incoming wire, no signs',[yr,'Opening Balance 1,000.00',HA,L('03/05','PAYROLL TAX PAYMENT','250.00'),L('03/06','INCOMING WIRE','250.00'),'Total Deposits 250.00','Total Withdrawals 250.00','Closing Balance 1,000.00'])
T('payroll tax and two wires, no signs',[yr,'Opening Balance 1,000.00',HA,L('03/05','PAYROLL TAX PAYMENT','250.00'),L('03/06','INCOMING WIRE','150.00'),L('03/07','ACME','100.00'),'Closing Balance 1,000.00'])
T('prepaid debit card',['Prepaid Debit Card Statement','Statement Closing Date: 03/31/2026','Opening Balance 500.00',HB,L('03/05','POS PURCHASE BOOKS','-100.00','400.00'),L('03/06','GROCERY STORE','-20.00','380.00'),'Closing Balance 380.00'])
T('dated total bank transfers',[yr,'Opening Balance 100.00',H2,R('03/05','TRANSFER OUT',m=[(A,'75.00')]),R('03/06','TRANSFER IN',m=[(B,'75.00')]),R('03/31','Total Bank Transfers',m=[(A,'75.00'),(B,'75.00')]),'Closing Balance 100.00'])
T('dated total per card holder',['Credit Card Statement',yr,'Previous Balance 0.00',HA,L('03/05','ACME','20.00'),L('03/06','JOE','30.00'),L('03/31','TOTAL JOHN SMITH','50.00'),'New Balance 50.00'])
for cc in ('SGD','ZAR'):
    T('two-up with '+cc,[yr,'Opening Balance 100.00',HA,[(40,'03/05'),(90,'BOOKSTORE'),(-200,'-10.00'),(205,cc),(280,'03/07'),(330,'1001'),(-440,'-5.00'),(445,cc)],[(40,'03/06'),(90,'REFUND'),(-200,'+10.00'),(205,cc),(280,'03/08'),(330,'1002'),(-440,'-15.00'),(445,cc)],'Closing Balance 80.00'])
T('two-digit years, account opened 2012',['Account opened in 2012','Opening Balance 100.00',H3,[(40,'03 Jan 24'),(110,'RENT'),(A,'10.00'),(C,'90.00')],[(40,'04 Jan 24'),(110,'CAFE'),(A,'10.00'),(C,'80.00')]])
T('closing balance contradicts a misread one',[yr,'Opening Balance 1,000.00',HB,L('03/05','RENT','-520.00','980.00'),'Closing Balance 480.00'])
def P2(rows, dx): return page([[(x+dx if x>0 else x-dx,t) for x,t in r] for r in rows])
_p=[page([[(40,yr)],HB,L('03/05','DEBIT CARD COFFEE SHOP','5.00','95.00'),L('03/06','REFUND CAFE','9.00','104.00')]),P2([HB,L('03/07','SUPERMARKET','20.00','84.00')],20)]
_o=b.parse_pages; b.parse_pages=lambda p,_o=_o: _o(_p)
T('two pages, other margins',['x'])
b.parse_pages=_o
T('US account with purchases in pounds',['Statement Date: February 28, 2026','Currency: USD','Opening Balance 100.00',HB,L('02/05/2026','LONDON CAFE £7.50','-10.00','90.00'),L('02/06/2026','LONDON BOOKS £15.00','-20.00','70.00'),'Closing Balance 70.00'])
T('prepaid mastercard',['Prepaid Mastercard Statement','Statement Closing Date: 03/31/2026','Opening Balance 500.00',HB,L('03/05','POS PURCHASE BOOKS','-100.00','400.00'),L('03/06','GROCERY STORE','-20.00','380.00'),'Closing Balance 380.00'])
T('two-digit years, reprinted later',['Reprinted 05 Feb 2026','Opening Balance 100.00',H3,[(40,'03 Jan 24'),(110,'RENT'),(A,'10.00'),(C,'90.00')],[(40,'04 Jan 24'),(110,'CAFE'),(A,'10.00'),(C,'80.00')]])
T('dated totals of external transfers',[yr,'Opening Balance 100.00',HA,L('03/05','TRANSFER OUT','-100.00'),L('03/06','TRANSFER IN','100.00'),L('03/31','Total External Transfers Out','-100.00'),L('03/31','Total External Transfers In','100.00'),'Closing Balance 100.00'])
T('returned deposit, no signs, day balances',[yr,'Opening Balance 100.00',HB,L('03/05','MOBILE CHECK DEPOSIT','250.00'),L('03/05','DEPOSIT RETURNED','250.00','100.00'),L('03/06','CAFE','10.00','90.00'),'Closing Balance 90.00'])
T('returned deposit, no signs, totals only',[yr,HA,L('03/05','MOBILE CHECK DEPOSIT','250.00'),L('03/06','DEPOSIT RETURNED','250.00'),'Total Deposits 250.00','Total Withdrawals 250.00'])
T('no signs, day balances settle them',[yr,'Opening Balance 100.00',HB,L('03/05','ACME','250.00'),L('03/05','JOE','30.00','320.00'),L('03/06','CAFE','10.00','310.00'),'Closing Balance 310.00'])
T('period month first',['Statement Period: 11/11/2024 to 12/10/2024','Opening Balance 100.00',HB,L('11/12','ACME','-20.00','80.00'),L('12/05','JOE','-10.00','70.00'),'Closing Balance 70.00'])
T('card with balances, payment instructions',['Credit Card Statement',yr,'We will debit your bank account automatically','Previous Balance 100.00',HB,L('03/05','ACME','20.00','120.00'),L('03/06','PAYMENT THANK YOU','-50.00','70.00'),'New Balance 70.00'])
T('card with balances, debits a card account',['Credit Card Statement',yr,'We will debit your card account automatically','Previous Balance 100.00',HB,L('03/05','ACME','20.00','120.00'),L('03/06','PAYMENT THANK YOU','-50.00','70.00'),'New Balance 70.00'])
T('checking and savings, no signs',[yr,'Checking','Opening Balance 1,000.00',HA,L('03/05','ACME','200.00'),'Closing Balance 800.00','Savings','Opening Balance 1,000.00',HA,L('03/06','JOE','100.00'),'Closing Balance 1,100.00'])
T('pound account, one purchase in dollars',['Statement Date: 30 September 2025','Opening Balance £100.00',HB,L('07/09/2025','ACME','-£10.00','£90.00'),[(X,'Original currency: USD')],L('08/09/2025','JOE','-£20.00','£70.00'),'Closing Balance £70.00'])
T('a code column that looks like a year',['Statement Period: 1 January 2026 to 31 January 2026','Opening Balance 100.00',H3,[(40,'03 Jan'),(80,'22'),(110,'RENT'),(A,'10.00'),(C,'90.00')],[(40,'04 Jan'),(80,'22'),(110,'CAFE'),(A,'10.00'),(C,'80.00')]])
_q=b.parse_pages; b.parse_pages=lambda p,_q=_q: _q(p, ocr_pages=(0,))
T('scan, misread deposit, no signs',[yr,'Opening Balance 100.00',HB,L('03/05','MONTHLY FEE','10.00'),L('03/05','DEPOSIT','60.00','170.00'),'Closing Balance 170.00'])
# found by the buyer's test of 23 December 2026
HC=H((A,'Amount'))
T('exchange rate line on a card',['VISA CREDIT CARD STATEMENT',yr,'Previous Balance 0.00',HC,R('03/02','HOTEL LONDON',m=[(A,'34.81')]),[(X+6,'24.99 X 1.392957183 (EXCHG RATE)')],R('03/09','CORNER CAFE',m=[(A,'21.94')]),'New Balance 56.75'])
T('exchange rate line under a dated currency name',['VISA CREDIT CARD STATEMENT',yr,HC,R('03/02','HOTEL LONDON',m=[(A,'34.81')]),[(D,'03/03'),(X+6,'POUND STERLING')],[(X+6,'24.99 X 1.392957183 (EXCHG RATE)')],R('03/09','CORNER CAFE',m=[(A,'21.94')])])
T('real foreign fee stays a row',['VISA CREDIT CARD STATEMENT',yr,'Previous Balance 0.00',HC,R('03/02','HOTEL LONDON',m=[(A,'34.81')]),R('03/02','FOREIGN TRANSACTION FEE',m=[(A,'1.04')]),'New Balance 35.85'])
T('amount inside a description',[yr,'Opening Balance 100.00',HB,R('03/02','PAYROLL REF 1,250.00 PART',m=[(A,'1,250.00'),(C,'1,350.00')]),R('03/05','REFUND SHOP 12.99',m=[(A,'12.99'),(C,'1,362.99')]),'Closing Balance 1,362.99'])
T('page header with an amount',[yr,'Opening Balance 100.00',HB,R('03/02','PAYROLL',m=[(A,'50.00'),(C,'150.00')]),[(D,'Page header Account 1234 Total due 1,999.99')],HB,R('03/05','CAFE',m=[(A,'-5.00'),(C,'145.00')]),'Closing Balance 145.00'])
T('pending item is marked',[yr,'PENDING TRANSACTIONS',HC,R('03/30','FUEL HOLD',m=[(A,'-75.00')]),'POSTED TRANSACTIONS',HB,R('03/02','PAYROLL',m=[(A,'200.00'),(C,'500.00')]),R('03/08','FUEL',m=[(A,'-40.00'),(C,'460.00')])])
T('trailing plus',['Kontoauszug 03/2026',[(D,'Buchung'),(X,'Verwendungszweck'),(A,'Betrag'),(C,'Saldo')],'Anfangssaldo 01.03.2026 100,00',R('02.03.2026','GEHALT',m=[(A,'3.812,09+'),(C,'3.912,09')]),R('05.03.2026','MIETE',m=[(A,'450,00-'),(C,'3.462,09')]),'Endsaldo 31.03.2026 3.462,09'])
T('balances right of the table',[yr,[(D,'Date'),(X,'Description'),(-330,'Deposits'),(-410,'Withdrawals')],[(X,'Previous balance'),(-540,'$1,000.00')],R('03/02','CHECK DEPOSIT',m=[(-330,'250.00')]),R('03/03','PET SHOP',m=[(-410,'19.99')]),[(X,'New balance'),(-540,'$1,230.01')]])
T('card without a card hint',['EXAMPLE CARD '+yr,'Previous Balance $0.00','New Balance $56.75',HC,'PURCHASE',R('03/02','HOTEL LONDON',m=[(A,'34.81')]),R('03/09','CORNER CAFE',m=[(A,'21.94')])])
b.parse_pages=_q

WANT_FILE = os.path.join(HERE, 'faults-expected.json')
if '--write' in sys.argv:
    json.dump(GOT, open(WANT_FILE, 'w'), indent=1, ensure_ascii=False)
want = json.load(open(WANT_FILE))
bad = [n for n in want if GOT.get(n) != want[n]]
for n in bad:
    print('CHANGED', n, '\n  want', want[n], '\n  got ', GOT.get(n))
print(f'{len(want) - len(bad)} of {len(want)} cases right')
sys.exit(bool(bad))
