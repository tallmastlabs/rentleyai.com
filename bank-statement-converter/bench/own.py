"""Cases of our own, written after the tenth review: wordings beside the ones it named, and ordinary statements that must stay quiet.
Everything here is invented. Usage: python3 own.py. Exit code 1 when one is wrong and silent, or stopped for nothing."""
import tenth
import ninth
from ninth import ask, either, judge, plain, row, st
ninth.C.clear()
US='\nCurrency: USD'; GB='Current Account (GBP)\n'
# ordinary statements must stay quiet
R=[('03/04/2026','FERN BOOKS','-20.00'),('03/16/2026','BAY BOOKS','-30.00')]
H='Checking Account 55662211\nStatement Period: 03/01/2026 to 03/31/2026'+US
for f in ('Holds may be placed on deposits.','Pending transactions are not included in this statement.','Your balance may not include pending transactions.','* Indicates check out of sequence','* Includes tax','Authorized users: ALEX','Processing fees may apply.','If you think your bill is wrong, write to us within 60 days.','Replacement cards cost $5.00','Statement reissued on request','Form 02/28','Member since 2009','We may hold funds from deposits for up to 7 business days.','Card valid to 02/28'):
    plain('quiet '+f, st(H,R,'1000.00','950.00',end=f), [-20.0,-30.0], '2211','USD')
for t in ('Everyday Checking 55662211','Checking Account\nAccount Number: 55662211','Account Number: ****2211\nChecking','Checking (55662211)'):
    plain('quiet title '+t, st(t+'\nStatement Period: 03/01/2026 to 03/31/2026'+US,R,'1000.00','950.00'),[-20.0,-30.0],'2211','USD')
# more ways
for f in ('* On hold','* Subject to change','* Not final','* awaiting settlement','* authorised only','* Amount may differ when posted','* provisional entry','* to be confirmed','* not cleared','* uncollected funds'):
    R2=[('03/04/2026','FERN BOOKS *','-20.00'),('03/16/2026','BAY BOOKS *','20.00')]
    ask('mark '+f, st(H,R2,'100.00','100.00',end=f),None) if 0 else either('mark '+f, st(H,R2,'1000.00','1000.00',end=f),['x'],None,None)


# groups that cancel, in other shapes
def two(a,b): return [('03/04/2026',a,'-20.00'),('03/16/2026',b,'20.00')]
for a,b in (('FERN BOOKS (pending)','BAY (pending)'),('PENDING FERN','PENDING BAY'),('FERN - HOLD','BAY - HOLD'),('TEMP HOLD HOTEL','TEMP HOLD RELEASE'),('PRE-AUTH FUEL','PRE-AUTH FUEL RELEASED'),('FERN [P]','BAY [P]')):
    either('rows %s'%a, st(H,two(a,b),'1000.00','1000.00'),['x'])
plain('ordinary cancel', st(H,two('NEW BALANCE STORE','NEW BALANCE STORE'),'1000.00','1000.00'),[-20.0,20.0],'2211','USD')
plain('ordinary refund', st(H,two('FERN BOOKS','FERN BOOKS REFUND'),'1000.00','1000.00'),[-20.0,20.0],'2211','USD')
# cards
CC='VISA CREDIT CARD STATEMENT\nAccount Number 4444333322221111\nStatement Period: 03/01/2026 to 03/31/2026'+US
def cc(rows,o,c,x=''): return f"{CC}\n{x}Previous Balance {o}\n"+row('Date','Description','Amount')+'\n'+'\n'.join(row(*r) for r in rows)+f"\nNew Balance {c}\n"
plain('card buys', cc([('03/04/2026','GAS','25.00'),('03/09/2026','CAFE','40.00')],'100.00','165.00'),[-25.0,-40.0],'1111','USD')
plain('card pay only', cc([('03/04/2026','PAYMENT THANK YOU','-25.00')],'100.00','75.00'),[25.0],'1111','USD')
either('card credit', cc([('03/04/2026','GAS','-25.00'),('03/09/2026','CAFE','-40.00')],'100.00','35.00'),[-25.0,-40.0],'1111','USD')
either('card credit, one refund word', cc([('03/04/2026','GAS','-25.00'),('03/09/2026','RETURN TO NATURE STORE','-40.00')],'100.00','35.00'),[-25.0,-40.0],'1111','USD')
either('card credit, words like payment', cc([('03/04/2026','BILL PAYMENT CITY WATER','-25.00')],'100.00','75.00'),[-25.0],'1111','USD')
either('card credit, credit in shop name', cc([('03/04/2026','CREDIT REPAIR SHOP','-25.00')],'100.00','75.00'),[-25.0],'1111','USD')
either('card in credit pay', cc([('03/04/2026','PAYMENT TO UTILITY','-25.00')],'100.00','75.00','Your account is in credit\n'),[-25.0],'1111','USD')
# years
for per in ('Statement for 2024','FY 2024','Calendar year 2024','Jan - Mar 2024','March 2024 statement of account','For the month of March 2024'):
    for d in ('Issued: 02 Apr 2025','Generated on 2 April 2025','Last updated 2 April 2025','Mailing date 2 April 2025','As at 2 April 2025'):
        either(f'year {per} {d}', st(GB+per+'\n'+d,[('14 Mar','LINDEN BOOKS','-20.00')]),[-20.0],None,'GBP','2024-03-14')
# order
for f in ('Page 01/25','Batch 03/25','04/28 v2','Exp 02/28 Form 04/25','Tel 01/23456789','Statement Date 05/03/2025'):
    either('order '+f, st(GB,[('04/03/2025','LINDEN BOOKS','-20.00')],end=f),['x'],None,'GBP') if f[:4]!='Stat' else either('order '+f, st(GB+f,[('04/03/2025','LINDEN BOOKS','-20.00')]),['x'])
# split accounts
for a,b in (('Joint Savings','Holiday Savings'),('Savings A','Savings B'),('Savings I','Savings II'),('Savings One','Savings Two'),('Kasasa Checking','Free Checking')):
    ninth.C[f'apart {a}']=([tenth.share(a,'1000.00','980.00',('03/16/2026','FERN BOOKS','-20.00')),tenth.share(b,'980.00','950.00',('03/26/2026','BAY BOOKS','-30.00'))],'apart')

H='Checking Account 55662211\nStatement Period: 03/01/2026 to 03/31/2026'+US
GB='Current Account (GBP)\n'
def two(a,b,d1='03/04/2026',d2='03/16/2026'): return [(d1,a,'-20.00'),(d2,b,'20.00')]
Z=('1000.00','1000.00')
# lines between or around the rows that may be lost cancelling entries
L=lambda s: st(H,two('FERN','BAY'),*Z).replace('\n03/16/2026','\n'+s+'\n03/16/2026')
for s in ('              FEE                                         -5.00\n              FEE WAIVED                                   5.00','03/05         FEE                                         -5.00\n03/05         FEE REFUND                                   5.00','Mar 5         FEE                                         -5.00\nMar 5         FEE REFUND                                   5.00','03/05/2026 FEE -5.00\n03/05/2026 FEE REFUND 5.00','03/05/2026    FEE                                         (5.00)\n03/05/2026    FEE REFUND                                   5.00','03/05/2026    FEE                                         5.00-\n03/05/2026    FEE REFUND                                   5.00','03/05/2026    FEE\n                                                          -5.00\n03/05/2026    FEE REFUND\n                                                           5.00','5 March       FEE                                         -5.00\n5 March       FEE REFUND                                   5.00','03/05/2026    FEE                                          -.50\n03/05/2026    FEE REFUND                                    .50','03/05/2026    FEE                                            -5\n03/05/2026    FEE REFUND                                      5','2026-03-05    FEE                                         -5.00\n2026-03-05    FEE REFUND                                   5.00'):
    either('between '+s.replace('\n',' / ')[:70], L(s), [-20.0,-5.0,5.0,20.0] if '.50' not in s else [-20.0,-0.5,0.5,20.0])
# sentences about waiting
for s in ('Balance shown reflects card holds.','Closing balance is after pending payments.','The figures above contain items we have not finished processing.','Items in transit are in the balance.','Transactions awaiting clearance are shown.','Some entries above are provisional.','The list contains authorizations.','Shown above: posted and pending activity','Balance after holds: $1,000.00','Uncleared cheques are included above.','This list shows all activity, posted or not.','Card holds of $20.00 are part of this list.','Not all items above have cleared.','Entries in italics have not posted.','Shaded entries are pending.','Amounts in grey are not final.'):
    either('waits: '+s, st(H,two('FERN','BAY'),*Z,end=s), ['x'])
# signs in columns
for a,b in (('Out','In'),('Paid Out','Paid In'),('Withdrawn','Deposited'),('Money Out','Money In'),('Dr','Cr'),('Debit','Credit'),('Charges','Credits'),('Spent','Received'),('Payments','Receipts'),('Minus','Plus'),('Subtractions','Additions'),('Checks','Deposits'),('From account','To account'),('Lodgements','Withdrawals')):
    o=(a,b); t='1000.00'
    either('cols %s/%s'%o, st(H,[('03/04/2026','FERN','20.00','') ,('03/16/2026','BAY','','30.00')],t,'1010.00' if a!='Lodgements' else '990.00',cols=(a,b)), [-20.0,30.0] if a!='Lodgements' else [20.0,-30.0])
    either('cancel %s/%s'%o, st(H,[('03/04/2026','FERN','20.00','') ,('03/16/2026','BAY','','20.00')],t,t,cols=(a,b)), [-20.0,20.0] if a!='Lodgements' else [20.0,-20.0])
# dates
for a,b in (('Tran Date','Value'),('Date','Effective'),('Date','Settled'),('Purchase Date','Posted'),('Date Made','Date Posted')):
    either(f'd {a}/{b}', f"{GB}Opening Balance 100.00\n{a:<14}{b:<14}Description         Amount\n04/03/2025    18/03/2025    LINDEN               -20.00\nClosing Balance 80.00\n",[-20.0],None,'GBP','2025-03-04')
    either(f'rev {b}/{a}', f"{GB}Opening Balance 100.00\n{b:<14}{a:<14}Description         Amount\n18/03/2025    04/03/2025    LINDEN               -20.00\nClosing Balance 80.00\n",[-20.0],None,'GBP','2025-03-04')
for r1,r2,w in (('28 Dec','03 Jan','2025-12-28'),('28 Dec 25','03 Jan 26','2025-12-28'),("28 Dec '25","03 Jan '26",'2025-12-28')):
    for head in ('Statement date 5 January 2026','Period 20 December 2025 to 5 January 2026','January 2026'):
        either(f'turn {r1} {head}', st(GB+head,[(r1,'LINDEN','-10.00'),(r2,'FIR','-10.00')]),[-10.0,-10.0],None,'GBP',w)


# a shop called OPENING NIGHT is not an opening balance, and the closing balance of one of two accounts is checked as well
V = """Visa Card ending 9924
Previous Statement Balance 56.90
Payments and Credits -375.12
Purchases +307.28
Date         Description              Amount     Balance
03/02/2026   REFUND STATION CAFE      -95.21      -38.31
03/20/2026   REFUND SAVINGS MART     -279.91     -318.22
             OPENING NIGHT THEATRE    307.28      -10.94
Statement Balance -10.94
"""
M = """Money Market
Account ending 2708
Statement period 03/01/2026 to 03/28/2026
Opening Balance 292.30
Date         Description              Amount     Balance
03/04        STATION CAFE             -92.30      200.00
Closing Balance 200.00
"""
either('OPENING NIGHT after another account', M + V, [-92.3, 95.21, 279.91, -307.28])
# twelve months in one file, and the rows of one of them were not read
def month(o, c, r=''): return f"Savings Account 55662211\nBeginning Balance {o}\nDate         Description              Amount\n{r}Ending Balance {c}\n"
A1, A3 = month('3,000.00', '3,000.12', '01/31/2026   Interest Payment           0.12\n'), month('3,000.25', '3,000.37', '03/31/2026   Interest Payment           0.12\n')
ask('a month without its rows', A1 + month('3,000.12', '3,000.25', 'the row here could not be read\n') + A3)
either('a month in which nothing happened', A1 + month('3,000.12', '3,000.12') + A3.replace('3,000.25', '3,000.12').replace('3,000.37', '3,000.24'), [0.12, 0.12])
if __name__ == '__main__':
    judge('our own')
