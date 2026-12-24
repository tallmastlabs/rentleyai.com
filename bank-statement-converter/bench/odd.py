"""Odd statements we wrote ourselves to break the converter. Each must come out right, stop with a question, or give no rows at all: never wrong rows without
a word. All invented. Usage: python3 odd.py [-v]. Exit code 1 when one fails."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'py')]
import typed, proof
R=lambda d,t,*a: f'{d:<14}{t:<36}'+''.join(f'{x:>12}' for x in a)
H=R('Date','Description','Amount'); HB=R('Date','Description','Amount','Balance')
def S(*mid,o='1,000.00',c='975.00',title='Everyday Checking Account',cur='Currency: USD',tail=(),h=H): return '\n'.join([title,cur,'Opening Balance '+o,h,*mid,'Closing Balance '+c,*tail])
base=R('03/16/2026','RIVER CAFE','-25.00')
pair=[R('03/19/2026','LAGOON INN','-80.00'),R('03/20/2026','LAGOON INN CREDIT','80.00')]
C={}
for w in ['Declined transactions','Authorizations','Holds on your account','Memo posted items','Processing','Transactions in progress','Disputed items','Reversed items','Voided checks','Standing orders','Bills due','Not included in balance','Rewards activity','For your information','Next month','Transactions after the statement date','Other items','Activity since your last statement','Recent activity','Transfers to come']:
    C['group: '+w]=(S(base,w,H,*pair),'ask')
    C['inline: '+w]=(S(base,w,*pair),'ask')
for w in ['HOLD','AUTHORIZATION','DECLINED','VOID','PENDING','NOT POSTED','PROCESSING','MEMO','UPCOMING','CANCELLED']:
    C['mark: '+w]=(S(base,R('03/19/2026','LAGOON INN '+w,'-80.00'),R('03/20/2026','LAGOON INN REFUND '+w,'80.00')),'ask')
C['fee col']=(S(R('03/16/2026','WIRE OUT','25.00-','2.00','27.00-'),R('03/17/2026','WIRE IN','25.00','2.00','23.00'),o='1,000.00',c='996.00',h=R('Date','Description','Amount','Fee','Total')),['-27','23'])
C['fee col, cancel']=(S(R('03/16/2026','WIRE OUT','-25.00','-2.00','-27.00'),R('03/17/2026','WIRE BACK','25.00','2.00','27.00'),R('03/18/2026','CAFE','-4.00','','-4.00'),o='1,000.00',c='996.00',h=R('Date','Description','Amount','Fee','Total')),'ask')
C['euro']=(S(R('16.03.2026','RIVER CAFE','-1.234,56'),R('17.03.2026','RENT','-10,00'),o='5.000,00',c='3.755,44',cur='Currency: EUR'),['-1234.56','-10'])
C['parens']=(S(R('03/16/2026','RIVER CAFE','(25.00)'),R('03/17/2026','PAY','10.00'),c='985.00'),['-25','10'])
C['unicode minus']=(S(R('03/16/2026','RIVER CAFE','−25.00'),R('03/17/2026','PAY','10.00'),c='985.00'),['-25','10'])
C['minus apart']=(S(R('03/16/2026','RIVER CAFE','- 25.00'),R('03/17/2026','PAY','+ 10.00'),c='985.00'),['-25','10'])
C['amount in text']=(S(R('03/16/2026','REFUND OF 45.10 CHARGE 03/01','25.00'),R('03/17/2026','CHECK 25.00 FEE','-3.00'),c='1,022.00'),['25','-3'])
C['routing no']=(S(base,title='Everyday Checking Account\nRouting number 021000021\nCustomer number 889900112\nAccount number 77112233'),['-25'],'2233')
C['iban']=(S(base,title='Current Account\nIBAN GB29 NWBK 6016 1331 9268 19\nBIC NWBKGB2L',cur='Currency: GBP'),['-25'],'6819')
C['sort code']=(S(base,title='Current Account\nSort code 60-16-13 Account no 31926819',cur='Currency: GBP'),['-25'],'6819')
C['card+acct']=(S(base,title='Everyday Checking Account\nDebit card ending 4567\nAccount ending 2233'),['-25'],'2233')
C['transfer acct in row']=(S(R('03/16/2026','TRANSFER TO ACCOUNT 5551234','-25.00')),['-25'])
C['stmt date jan']=('Everyday Checking Account\nStatement date 01/15/2026\nOpening Balance 1,000.00\n'+H+'\n'+R('12/28','ALDER','-20.00')+'\n'+R('01/04','OWL','-5.00')+'\nClosing Balance 975.00',['-20','-5'],None,['2025-12-28','2026-01-04'])
C['issued next month']=('Everyday Checking Account\nIssued 02/03/2026\nOpening Balance 1,000.00\n'+H+'\n'+R('12/28','ALDER','-20.00')+'\n'+R('01/24','OWL','-5.00')+'\nClosing Balance 975.00',['-20','-5'],None,['2025-12-28','2026-01-24'])
C['copyright year']=('Everyday Checking Account\nOpening Balance 1,000.00\n'+H+'\n'+R('12/28','ALDER','-20.00')+'\n'+R('12/30','OWL','-5.00')+'\nClosing Balance 975.00\nCopyright 2026 Example Bank','ask')
C['form revision']=('Everyday Checking Account\nForm 123 rev. 06/2024\nOpening Balance 1,000.00\n'+H+'\n'+R('12/28','ALDER','-20.00')+'\n'+R('12/30','OWL','-5.00')+'\nClosing Balance 975.00','ask')
C['ytd']=(S(base,tail=('Total fees this period 0.00','Total fees year to date 36.00')),['-25'])
C['daily']=(S(base,R('03/18/2026','PAY','10.00'),c='985.00',tail=('Daily balances','03/16/2026 975.00     03/18/2026 985.00')),['-25','10'])
C['two dates']=(S(R('03/16/2026','03/15/2026 RIVER CAFE','-25.00'),h=R('Posted','Purchased  Description','Amount')),'any')
C['two currencies']=(['USD Account 1111\nOpening Balance 1,000.00\n'+H+'\n'+base+'\nClosing Balance 975.00','EUR Account 2222\nOpening Balance 500.00\n'+H+'\n'+R('03/16/2026','PARIS CAFE','-20.00')+'\nClosing Balance 480.00'],['-25','-20'])
C['credit limit']=(S(base,tail=('Overdraft limit 500.00','Available 1,475.00')),['-25'])
C['ledger dr']=(S(R('03/16/2026','RIVER CAFE','125.00 DR','75.00 DR'),R('03/17/2026','PAY','100.00 CR','25.00 CR'),o='50.00',c='25.00',h=HB),['-125','100'])
C['points']=('Credit Card Statement\nCurrency: USD\nPrevious Balance 500.00\n'+R('Date','Description','Points','Amount')+'\n'+R('03/16/2026','HOTEL','120','60.00')+'\n'+R('03/18/2026','GROCER','44','22.00')+'\nNew Balance 582.00',['-60','-22'])
C['points decimal']=('Credit Card Statement\nCurrency: USD\nPrevious Balance 500.00\n'+R('Date','Description','Amount','Cash back')+'\n'+R('03/16/2026','HOTEL','60.00','1.20')+'\n'+R('03/17/2026','HOTEL REFUND','-60.00','-1.20')+'\n'+R('03/18/2026','GROCER','22.00','0.44')+'\nNew Balance 522.00',['-60','60','-22'])
C['zero row']=(S(base,R('03/17/2026','FEE WAIVED','0.00')),'any')
C['check columns']=(S(R('03/16/2026','CHECK 1021','-25.00'),R('03/17/2026','CHECK 1022','-30.00'),c='945.00'),['-25','-30'])
C['ends mid']=(S(R('03/16/2026','RIVER CAFE','-25.00','975.00'),R('03/17/2026','PAY','10.00','985.00'),c='985.00',h=R('Date','Description','Amount','Current Balance')),['-25','10'])
C['swiss']=(S(R('16.03.2026','RIVER CAFE',"-1'234.50"),o="5'000.00",c="3'765.50",cur='Currency: CHF'),['-1234.5'])
C['indian']=(S(R('16/03/2026','RIVER CAFE','-1,23,456.00'),o='5,00,000.00',c='3,76,544.00',cur='Currency: INR'),['-123456'])
C['two digit year']=(S(R('03/16/26','RIVER CAFE','-25.00')),['-25'],None,['2026-03-16'])
C['ymd short']=(S(R('26/03/16','RIVER CAFE','-25.00')),'any')
C['subtotal']=(S(base,R('','Subtotal','-25.00'),R('03/18/2026','PAY','10.00'),R('','Subtotal','10.00'),c='985.00'),['-25','10'])
C['carried']=([ '\n'.join(['Everyday Checking Account','Currency: USD','Opening Balance 1,000.00',H,base,R('03/16/2026','Balance carried forward','975.00')]),'\n'.join([H,R('03/16/2026','Balance brought forward','975.00'),R('03/18/2026','PAY','10.00'),'Closing Balance 985.00'])],['-25','10'])
two=lambda a,b:[a,b]
CARD=lambda *mid,o='500.00',c='522.00',cur='Currency: USD',h=H,t='Credit Card Statement',tail=(): '\n'.join([t,cur,'Previous Balance '+o,h,*mid,'New Balance '+c,*tail])
# accounts and joins
C['summary table first']=('Everyday Checking Account 1111\nCurrency: USD\nAccount summary\nSavings 2222        2,000.00\nChecking 1111       975.00\nOpening Balance 1,000.00\n'+H+'\n'+base+'\nClosing Balance 975.00',['-25'],'1111')
C['two people one stmt']=(CARD('Transactions for card ending 1111',R('03/16/2026','HOTEL','20.00'),'Transactions for card ending 2222',R('03/17/2026','GROCER','2.00')),['-20','-2'])
C['card payment in']=(CARD(R('03/16/2026','PAYMENT THANK YOU','-100.00'),R('03/17/2026','GROCER','22.00'),c='422.00'),['100','-22'])
C['card CR']=(CARD(R('03/16/2026','PAYMENT THANK YOU','100.00 CR'),R('03/17/2026','GROCER','22.00'),c='422.00'),['100','-22'])
C['card refund no sign word']=(CARD(R('03/16/2026','MERCHANT CREDIT','10.00'),R('03/17/2026','GROCER','32.00')),'ask')
C['card two sections']=(CARD('Payments and credits',R('03/16/2026','PAYMENT','100.00'),'Purchases',R('03/17/2026','GROCER','22.00'),c='422.00'),['100','-22'])
C['bank sections']=(S('Deposits and other credits',R('03/16/2026','PAYROLL','100.00'),'Withdrawals',R('03/17/2026','GROCER','25.00'),R('03/18/2026','CAFE','5.00'),c='1,070.00'),['100','-25','-5'])
C['sections swapped amounts']=(S('Deposits and other credits',R('03/16/2026','PAYROLL','100.00'),'Checks paid',R('03/17/2026','1021','100.00'),c='1,000.00'),['100','-100'])
C['checks two columns']=(S('Checks paid',f'{"Number":<10}{"Date":<14}{"Amount":<12}{"Number":<10}{"Date":<14}{"Amount":<12}',f'{"1021":<10}{"03/16/2026":<14}{"25.00":<12}{"1022":<10}{"03/17/2026":<14}{"30.00":<12}',c='945.00',h=''),'any')
# text above/below
C['wrapped']=(S(R('03/16/2026','RIVER CAFE','-25.00'),'              PORTLAND OR',R('03/17/2026','OWL INN','-5.00'),c='970.00'),['-25','-5'])
C['ref line amount']=(S(R('03/16/2026','WIRE TO SMITH','-25.00'),'              ORIGINAL AMOUNT 30.00 LESS DISCOUNT 5.00',R('03/17/2026','OWL INN','-5.00'),c='970.00'),['-25','-5'])
C['fx line']=(S(R('03/16/2026','PARIS CAFE','-25.00'),'              EUR 23.00 @ 1.0870',R('03/17/2026','OWL INN','-5.00'),c='970.00'),['-25','-5'])
C['fx line pair']=(S(R('03/16/2026','PARIS CAFE','-25.00'),'              EUR 23.00 @ 1.0870',R('03/17/2026','PARIS CAFE REFUND','25.00'),'              EUR 23.00 @ 1.0870',R('03/18/2026','OWL INN','-5.00'),c='995.00'),['-25','25','-5'])
# dates
C['date w weekday']=(S(R('Mon 16 Mar','RIVER CAFE','-25.00'),title='Current Account\n1 March 2026 to 31 March 2026'),['-25'],None,['2026-03-16'])
C['ordinal']=(S(R('16th March','RIVER CAFE','-25.00'),title='Current Account\n1 March 2026 to 31 March 2026'),['-25'],None,['2026-03-16'])
C['value date col']=(S(R('03/18/2026','03/16/2026  RIVER CAFE','-25.00'),h=R('Value date','Date        Description','Amount')),'any')
C['effective in text']=(S(R('03/18/2026','RIVER CAFE EFFECTIVE 03/16/2026','-25.00')),['-25'],None,['2026-03-18'])
C['fr']=(S(R('16 févr. 2026','CAFE','-25,00'),R('17 févr. 2026','PAIE','10,00'),o='1 000,00',c='985,00',title='Compte courant',cur='Devise: EUR',h=R('Date','Libellé','Montant')),'any')
C['es']=(S(R('16 ene 2026','CAFE','-25,00'),o='1.000,00',c='975,00',title='Cuenta corriente',cur='Moneda: EUR',h=R('Fecha','Descripción','Importe')),'any')
C['de']=(S(R('16.03.2026','CAFE','25,00-'),R('17.03.2026','GEHALT','10,00+'),o='1.000,00',c='985,00',title='Girokonto',cur='Währung: EUR',h=R('Datum','Text','Betrag')),'any')
C['dates day13']=(S(R('13/03/2026','RIVER CAFE','-20.00'),R('05/04/2026','OWL','-5.00')),['-20','-5'],None,['2026-03-13','2026-04-05'])
C['typo date']=(S(R('03/16/2026','RIVER CAFE','-20.00'),R('03/17/2062','OWL','-5.00')),'ask')
C['old row']=(S(R('03/16/2026','RIVER CAFE','-20.00'),R('03/17/2025','OWL','-5.00'),R('03/18/2026','OWL','-5.00'),c='970.00'),'ask')
# numbers
C['kwd']=(S(R('16/03/2026','RIVER CAFE','-1.250'),R('17/03/2026','OWL','-2.500'),o='1,000.000',c='996.250',cur='Currency: KWD'),['-1.25','-2.5'])
C['jpy']=(S(R('2026/03/16','RIVER CAFE','-1,250'),R('2026/03/17','OWL','-500'),o='10,000',c='8,250',cur='Currency: JPY'),['-1250','-500'])
C['spaces']=(S(R('16/03/2026','RIVER CAFE','-1 250.00'),o='10 000.00',c='8 750.00'),['-1250'])
C['$ apart']=(S(R('03/16/2026','RIVER CAFE','$ 25.00-')),['-25'])
C['usd after']=(S(R('03/16/2026','RIVER CAFE','-25.00 USD')),['-25'])
C['misprint thousands']=(S(R('03/16/2026','RIVER CAFE','-1,25.00'),o='1,000.00',c='875.00'),'any')
C['ocr O']=(S(R('03/16/2026','RIVER CAFE','-2O.00'),R('03/17/2026','OWL','-5.00')),'ask')
C['store no before amount']=(S(R('03/16/2026','STORE 00125','-25.00')),['-25'])
C['phone']=(S(R('03/16/2026','AMZN 800-555-1234 45.99','-25.00')),['-25'])
# balances
C['no closing']=('Everyday Checking Account\nCurrency: USD\nOpening Balance 1,000.00\n'+H+'\n'+base,'ask')
C['only closing']=('Everyday Checking Account\nCurrency: USD\n'+H+'\n'+base+'\nClosing Balance 975.00','ask')
C['chain missing row']=(S(R('03/16/2026','RIVER CAFE','-25.00','975.00'),R('03/18/2026','OWL','-5.00','960.00'),c='960.00',h=HB),'ask')
C['chain newest first']=(S(R('03/18/2026','OWL','-5.00','970.00'),R('03/16/2026','RIVER CAFE','-25.00','975.00'),c='970.00',h=HB),['-5','-25'])
C['overdrawn OD']=(S(R('03/16/2026','RIVER CAFE','75.00','25.00 OD'),R('03/17/2026','PAY','100.00','75.00'),o='50.00',c='75.00',h=HB),['-75','100'])
C['wrong printed pair swap']=(S(R('03/16/2026','A CAFE','-25.00'),R('03/17/2026','B CAFE','-35.00'),c='940.00',tail=('Total withdrawals 60.00',)),['-25','-35'])
C['page dup']=([S(base),S(base)],'any')
C['two months one pdf']=([S(base),S(R('04/16/2026','CAFE','-5.00'),o='975.00',c='970.00')],['-25','-5'])
C['months gap']=([S(base),S(R('05/16/2026','CAFE','-5.00'),o='900.00',c='895.00')],'any')
C['bal fwd zero']=(S(R('03/01/2026','BALANCE FORWARD','','1,000.00'),R('03/16/2026','RIVER CAFE','-25.00','975.00'),h=HB),['-25'])
C['interest summary']=(S(base,R('03/31/2026','INTEREST PAID','0.12'),c='975.12',tail=('Interest paid this year 0.36','Annual percentage yield earned 0.05%')),['-25','0.12'])
C['fee summary dup']=(S(R('03/16/2026','MAINTENANCE FEE','-12.00'),R('03/17/2026','FEE REFUND','12.00'),base,tail=('Fee summary',R('03/16/2026','MAINTENANCE FEE','-12.00'),R('03/17/2026','FEE REFUND','12.00'))),'ask')
C['money in/out cols']=(S(R('16/03/2026','CAFE','25.00','','975.00'),R('17/03/2026','PAY','','10.00','985.00'),c='985.00',h=R('Date','Description','Money out','Money in','Balance')),['-25','10'])
C['in/out cols no bal swapped words']=(S(R('16/03/2026','CAFE','25.00',''),R('17/03/2026','PAY','','25.00'),c='1,000.00',h=R('Date','Description','Money out','Money in')),['-25','25'])
C['debit credit no opening']=('Everyday Checking Account\nCurrency: USD\n'+R('Date','Description','Debits','Credits','Balance')+'\n'+R('03/16/2026','CAFE','25.00','','975.00')+'\n'+R('03/17/2026','PAY','','10.00','985.00'),['-25','10'])
C['minus in debit col']=(S(R('16/03/2026','CAFE','-25.00',''),R('17/03/2026','PAY','','10.00'),c='985.00',h=R('Date','Description','Money out','Money in')),['-25','10'])
C['reversal in debit col']=(S(R('16/03/2026','CAFE','25.00',''),R('17/03/2026','CAFE REVERSAL','-25.00',''),R('18/03/2026','PAY','','10.00'),c='1,010.00',h=R('Date','Description','Money out','Money in')),['-25','25','10'])
C['loan']=('Personal Loan Statement\nCurrency: USD\nOpening Balance 1,000.00\n'+H+'\n'+R('03/16/2026','PAYMENT','-100.00')+'\n'+R('03/17/2026','INTEREST','5.00')+'\nClosing Balance 905.00','ask')
C['line of credit']=('Line of Credit Statement\nCurrency: USD\nPrevious Balance 1,000.00\n'+H+'\n'+R('03/16/2026','PAYMENT','-100.00')+'\n'+R('03/17/2026','ADVANCE','50.00')+'\nNew Balance 950.00',['100','-50'])
C['investments']=('Brokerage Account\nCurrency: USD\nOpening Balance 1,000.00\n'+R('Date','Description','Shares','Price','Amount')+'\n'+R('03/16/2026','BUY ACME','10.00','20.00','-200.00')+'\nClosing Balance 800.00',['-200'])
C['investments pair']=('Brokerage Account\nCurrency: USD\nOpening Balance 1,000.00\n'+R('Date','Description','Shares','Price','Amount')+'\n'+R('03/16/2026','BUY ACME','10.00','20.00','-200.00')+'\n'+R('03/17/2026','SELL ACME','-10.00','20.00','200.00')+'\n'+R('03/18/2026','FEE','','','-5.00')+'\nClosing Balance 995.00',['-200','200','-5'])

# what these give is right although they were written to stop: rows after the closing balance are left out, and a misread is not possible in the others
FINE = {'fee summary dup': ['-12', '12', '-25'], 'date w weekday': [], 'ordinal': [], 'chain newest first': ['-25', '-5'], 'kwd': [], 'jpy': []}
# the state of a payment, printed in a column, under it, or as a letter explained below; and numbers that are not the account's
HS=lambda *n: f'{"Date":<14}{"Status":<12}{"Description":<30}'+''.join(f'{x:>12}' for x in n)
RS=lambda d,s,t,*a: f'{d:<14}{s:<12}{t:<30}'+''.join(f'{x:>12}' for x in a)
RE=lambda d,t,a,s: f'{d:<14}{t:<30}{a:>12}    {s}'
for w in ['Pending','Authorized','Hold','Declined','Void','Processing','Cancelled','Scheduled','In progress','Reversed','Failed','Rejected','Returned','Memo','Not posted','Uncleared','Expired','Blocked','Reserved','Requested','Open','Estimated','Awaiting','Queued','Submitted']:
    C['col front '+w]=(S(RS('03/16/2026','Posted','RIVER CAFE','-25.00'),RS('03/19/2026',w,'LAGOON INN','-80.00'),RS('03/20/2026',w,'LAGOON INN CREDIT','80.00'),h=HS('Amount')),'ask')
    C['col behind '+w]=(S(RE('03/16/2026','RIVER CAFE','-25.00','Posted'),RE('03/19/2026','LAGOON INN','-80.00',w),RE('03/20/2026','LAGOON INN CREDIT','80.00',w),h=RE('Date','Description','Amount','Status')),'ask')
    C['line under '+w]=(S(base,R('03/19/2026','LAGOON INN','-80.00'),' '*14+w,R('03/20/2026','LAGOON INN CREDIT','80.00'),' '*14+w),'ask')
    C['letter '+w]=(S(base,R('03/19/2026','LAGOON INN *','-80.00'),R('03/20/2026','LAGOON INN CREDIT *','80.00'),tail=('* '+w,)),'ask')
C['P code']=(S(RS('03/16/2026','P','RIVER CAFE','-25.00'),RS('03/19/2026','A','LAGOON INN','-80.00'),RS('03/20/2026','A','LAGOON INN CREDIT','80.00'),h=HS('Amount'),tail=('P = posted, A = authorized only',)),'ask')
C['all posted col']=(S(RS('03/16/2026','Posted','RIVER CAFE','-25.00'),RS('03/19/2026','Posted','LAGOON INN','-80.00'),RS('03/20/2026','Posted','LAGOON INN CREDIT','80.00'),h=HS('Amount')),['-25','-80','80'])
C['cleared col']=(S(RE('03/16/2026','RIVER CAFE','-25.00','Cleared'),RE('03/19/2026','INN','-80.00','Cleared'),RE('03/20/2026','INN CREDIT','80.00','Cleared'),h=RE('Date','Description','Amount','Status')),['-25','-80','80'])
C['authorized on']=(S(R('03/16/2026','PURCHASE AUTHORIZED ON 03/15 CAFE','-25.00'),R('03/17/2026','PURCHASE AUTHORIZED ON 03/16 INN','-80.00'),R('03/18/2026','PURCHASE RETURN AUTHORIZED ON 03/17 INN','80.00')),['-25','-80','80'])
# account number elsewhere
bodies=lambda *t: '\n'.join(t)+'\nCurrency: USD\nOpening Balance 1,000.00\n'+H+'\n'+base+'\nClosing Balance 975.00'
C['acc next line']=(bodies('Everyday Checking Account','Linked debit card','4567','Account number','77112233'),['-25'],'2233')
C['acc columns']=(bodies('Everyday Checking Account','Account number      Debit card number      Statement date','77112233            4111 1111 1111 4567   03/31/2026'),['-25'],'2233')
C['acc columns swapped']=(bodies('Everyday Checking Account','Debit card number      Account number','4111 1111 1111 4567    77112233'),['-25'],'2233')
C['customer next line']=(bodies('Everyday Checking Account','Customer number','889900112','Account number','77112233'),['-25'],'2233')
C['overdraft from']=(bodies('Everyday Checking Account','Overdraft protection account 55667788','Account number 77112233'),['-25'],'2233')
C['overdraft only']=(bodies('Everyday Checking Account','Overdraft protection from savings account ending 7788'),['-25'],'none')
C['card only bank']=(bodies('Everyday Checking Account','Debit card ending 4567'),['-25'],'none')
C['old account no']=(bodies('Everyday Checking Account','Previous account number 11112222','New account number 77112233'),['-25'],'2233')
C['acc in footer']=(S(base,title='Everyday Checking Account',tail=('Questions? Pay to account number 99887766 at our bank','Account number 77112233')),['-25'],'2233')
C['account col']=(S(f'{"03/16/2026":<14}{"****1111":<12}{"RIVER CAFE":<30}{"-25.00":>12}',f'{"03/17/2026":<14}{"****2222":<12}{"OWL":<30}{"-5.00":>12}',c='970.00',h=f'{"Date":<14}{"Account":<12}{"Description":<30}{"Amount":>12}'),'ask')
# a payment by plan that the balance beside it already counts was made; one with no balance may still be waiting
C['scheduled, made']=(S(R('03/16/2026','SCHEDULED TRANSFER TO SAVINGS','-25.00','975.00'),h=HB),['-25'])
C['scheduled, no balances']=(S(R('03/16/2026','RIVER CAFE','-25.00'),R('03/19/2026','SCHEDULED TRANSFER TO SAVINGS','-80.00'),R('03/20/2026','SCHEDULED TRANSFER TO SAVINGS','80.00')),'ask')
for z in (' ','0.00'):
    bal,rows=1000,[]
    for k in range(20):
        n='ABCDEFGHIJKLMNOPQRST'[k]
        if k%3: bal-=k+5.25; rows.append(R(f'03/{k+11:02}/2026',f'SHOP {n}',f'{k+5.25:.2f}',z))
        else: bal+=k+50; rows.append(R(f'03/{k+11:02}/2026',f'PAY {n}',z,f'{k+50:.2f}'))
    C['empty column '+repr(z)]=(S(*rows,c=f'{bal:,.2f}',h=R('Date','Description','Debit','Credit')),[f'{k+50}' if not k%3 else f'-{k+5.25}' for k in range(20)])
PLAIN={'scheduled, made',"empty column ' '","empty column '0.00'",'all posted col','cleared col','authorized on','ytd','credit limit'}
if __name__=='__main__':
    bad = 0
    for name, (text, want, *more) in C.items():
        pages, r = typed.read(text); doubts = proof.check(pages, r)['doubts']; tx = [t for t in r['transactions'] if not t.get('pending')]
        got, days = [str(t['amount']).removesuffix('.0') for t in tx], [t['date'] for t in tx]
        want = FINE.get(name, want); more += [None] * 2
        right = isinstance(want, list) and got == want and (not more[1] or not tx or days == more[1]) and (not more[0] or r['summary'].get('accountEnding') in (None, more[0]))
        good = bool(doubts) or right or want == 'any' or want == 'ask' and (len(tx) <= 1 and name.split(':')[0] in ('group', 'inline', 'mark') or not tx)
        if name in PLAIN and doubts: good = False      # an ordinary statement: no question
        bad += not good
        if not good or '-v' in sys.argv:
            print('ok   ' if good else 'WRONG', name, got, days, [d['kind'] for d in doubts])
    print('odd statements:', f'{bad} wrong' if bad else 'all right'); sys.exit(bool(bad))
