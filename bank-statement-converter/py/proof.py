"""A second look at a reading, before anything is saved.

It rereads the words of the page by itself (its own lines, numbers and dates, nothing from the parser but the finished rows) and
asks of every row: where on the page does it stand, is that its amount and its date, and what shows that the money went in or out?
What it can't show becomes a doubt. The page hides the downloads until each doubt is answered or corrected; the API marks them.

check(pages, res, ocr_pages) -> {'doubts': [...], 'facts': [...]}
A doubt: {'kind', 'text', 'rows': [row numbers from 0], 'page': page number from 1 or None, 'account'}. Kinds:
  sum      the rows don't add up            compare  nothing printed can prove the rows, or it is a scan: compare the page
  row      a row that isn't on the page     missed   a line of the page that is in no row
  date     a date that isn't the printed one, 'order' day or month first, 'year' no year printed
  way      money in or out isn't shown, or something contradicts it     type  card or bank account
  text     a description that differs       account  more accounts or currencies than the reading has
  money    which currency the account is in     number  which digits are the account number
"""
import re, functools, datetime as dt, collections

_CUR = r'(?:US|CA|C|AU|A|NZ|S|HK)?\$|[€£¥₹]|USD|EUR|GBP|INR|CAD|AUD|NZD|CHF|SGD|ZAR|HKD|Rs\.?'
_NUM = re.compile(r'^(?P<a>[-–−(+]*)(?P<cur>%s)?(?P<b>[-–−(+]*)(?P<n>\d{1,3}(?:[.,\'’\s]\d{2,3})+[.,]\d{2}|\d*[.,]\d{2})(?P<c>\)|[-–−+]|CR|DR|OD|C|D|S|H)?[*]*$' % _CUR, re.I)
_CODE = {'$': 'USD', '€': 'EUR', '£': 'GBP', '¥': 'JPY', '₹': 'INR', 'RS': 'INR', 'RS.': 'INR', 'US$': 'USD', 'CA$': 'CAD', 'C$': 'CAD', 'AU$': 'AUD', 'A$': 'AUD', 'NZ$': 'NZD', 'S$': 'SGD', 'HK$': 'HKD'}
_MONTHS = {}
for i_, names_ in enumerate(('jan januar january januari janvier enero gennaio janv', 'feb februar february februari fevrier février febrero febbraio fév',
                             'mar mrz marz märz march maart mars marzo', 'apr april avril abril aprile avr', 'may mai mei mayo maggio', 'jun june juni juin junio giugno',
                             'jul july juli juillet julio luglio juil', 'aug august augustus août aout agosto', 'sep sept september septembre septiembre settembre',
                             'oct okt october oktober octobre octubre ottobre', 'nov november novembre noviembre', 'dec dez december dezember décembre decembre diciembre dicembre déc'), 1):
    for n_ in names_.split():
        _MONTHS[n_] = i_
_D1 = re.compile(r'^(\d{1,2})([/.\-])(\d{1,2})(?:\2(\d{4}|\d{2})?)?$')
_D2 = re.compile(r'^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$')
_D3 = re.compile(r'^(\d{1,2})[-/ ]?([^\W\d_]{3,10})\.?(?:[-/ ,]*(\d{4}|\d{2}))?\.?$')
_D4 = re.compile(r'^([^\W\d_]{3,10})\.?[-/ ]?(\d{1,2})(?:[-/ ,]+(\d{4}|\d{2}))?\.?$')

_OTHERBAL = re.compile(r'\b(?:average|avg|minimum|lowest|highest|maximum|available|daily|collected|interest|limit|overdraft|loan|savings\s+rate|ytd|transfer)\b', re.I)
_BAL = re.compile(r'\b(balances?|saldo|solde|brought\s+forward|carried\s+forward|b/f|c/f|bal)\b|kontostand', re.I)
_SUMWORD = re.compile(r'\b(sub-?totals?|totals?|summe|sum|average|minimum|limit|available|ytd|year[- ]to[- ]date|apr|percentage|rate|owed|due|past\s+due|over\s*limit)\b', re.I)
# the words of a printed sum or balance; 'BALANCE TRANSFER FEE', 'PAST DUE ADJ' and 'RATE LOCK' among the rows are payments
_LABEL = re.compile(r'\b(sub-?totals?|totals?|summe|sum|average|minimum|ytd|year[- ]to[- ]date|apr|percentage|limit|opening|closing|ending|beginning|starting|previous|prior|new|statement|daily|available|avail|running|ledger|current|forward|b/f|c/f|saldo|solde|owed)\b|kontostand|\b(balances?|bal|rate)\W*(\d|[-+($€£]|$)', re.I)
_COL_IN = re.compile(r'^(credited|deposited|received|deposits?|credits?|receipts?|additions|received|lodgements?|haben|gutschrift(en)?|cr[ée]dit|abonos?|in)$', re.I)
_COL_OUT = re.compile(r'^(withdrawals?|withdrawn|debits?|debited|subtractions|soll|lastschrift(en)?|d[ée]bit|cargos?|purchases?|charges?|spent|out|cheques?)$', re.I)
_COL_BAL = re.compile(r'^(balances?|saldo|solde|kontostand|bal\.?)$', re.I)
_COL_AMT = re.compile(r'^(amounts?|betrag|montant|importe|value|amt\.?)$', re.I)
# 'USD 25.00', '25.00 US DOLLARS', 'US$ 25.00' alone on a line under a purchase: what it cost abroad
_FX_NAMES = r"(?:(?:u\.?s\.?|american|canadian|australian|new\s+zealand|singapore|hong\s+kong|mexican|swiss|indian|british|japanese|chinese|brazilian|danish|norwegian|swedish|polish|turkish|thai|czech|hungarian|philippine|colombian|chilean|argentine|south\s+african)\s+)?(?:dollars?|euros?|pounds?(?:\s+sterling)?|sterling|pesos?|yen|yuan|renminbi|won|rand|rupees?|francs?|kron[aeo]r?|krona|kronor|reais|real|lira|dirhams?|shekels?|baht|zloty|forint|koruna|riyals?|ringgit|rupiah)|(?:US|CA|C|AU|A|NZ|S|HK|MX|R)\s?\$|[€£¥₹]|AED|ARS|AUD|BDT|BGN|BHD|BRL|CAD|CHF|CLP|CNY|COP|CRC|CZK|DKK|DOP|EGP|EUR|FJD|GBP|GEL|GHS|HKD|HRK|HUF|IDR|ILS|INR|ISK|JMD|JOD|JPY|KES|KRW|KWD|KZT|LBP|LKR|MAD|MOP|MUR|MXN|MYR|NGN|NOK|NPR|NZD|OMR|PEN|PGK|PHP|PKR|PLN|PYG|QAR|RON|RSD|RUB|RWF|SAR|SEK|SGD|THB|TND|TRY|TTD|TWD|TZS|UAH|UGX|USD|UYU|VND|XAF|XCD|XOF|XPF|ZAR|ZMW"
_FX_ALONE = re.compile(r'^\W*(?:(?:in|local|amount|amt|original|foreign|purchase|transaction|currency)\W+)*(?:(?P<a>%s)\s*[-–−+(]*\s*(?:\d[\d.,\s]*|[.,]\d\d)|[-–−+(]*\s*(?:\d[\d.,\s]*|[.,]\d\d)[)\s-]*(?P<b>%s))\W*(?:CR|DR)?\W*$' % (_FX_NAMES, _FX_NAMES), re.I)
_SHOPSUM = re.compile(r'^\W*(?!.*\b(?:balances?|totals?\s+(?:for|of|in|on|to|paid|checks?|cheques?|deposits?|withdraw\w*|debits?|credits?|fees?|charges?|interest|amounts?|payments?|purchases?|transactions?|activity|additions?|subtractions?|new|due|this|year|ytd|overdraft|returned|nsf|money|days?|page|other|electronic|card|account)|sub-?totals?|ytd|year|apr|limit|due)\b)(?=.*[^\W\d_]{3}\W+(?:\S+\s+)*?[^\W\d_]{3})', re.I)
_FXWORDS = re.compile(r'\b(?:(?:exchange|exch|conversion|fx)\s+(?:rate|rt|at|to|from|amount)|converted\s+(?:at|to|from|into|by|using))\b|\brate\W*(?:\d|of\b|:)|\b(?:foreign|original|local|purchase|transaction)\s+(?:amount|amt|currency|value)\b', re.I)
_FXSUM = re.compile(r'(?<![A-Za-z])(?P<a>%s)\s*[-–−+(]*\s*(?=[\d.])|\d\s*(?P<b>%s)(?![A-Za-z])' % (_FX_NAMES, _FX_NAMES), re.I)
_D_ = r'\$|(?:%s)\W{0,2}\$|(?:(?:%s)\s+)?dollars?'
_OWNSUM = {'USD': _D_ % ('US', r'u\.?s\.?|american'), 'CAD': _D_ % ('CA?', 'canadian'), 'AUD': _D_ % ('AU?', 'australian'), 'NZD': _D_ % ('NZ', r'new\s+zealand'), 'SGD': _D_ % ('S', 'singapore'), 'HKD': _D_ % ('HK', r'hong\s+kong'), 'EUR': '€|euros?', 'GBP': r'£|(?:british\s+)?pounds?(?:\s+sterling)?|sterling', 'INR': r'₹|rs|(?:indian\s+)?rupees?', 'JPY': '¥|yen', 'CHF': r'(?:swiss\s+)?francs?', 'MXN': r'(?:mexican\s+)?pesos?', 'ZAR': r'R|(?:south\s+african\s+)?rand'}
_COL_ANY = re.compile(r'^(date|datum|fecha|description|details|transactions?|particulars|narration|reference|payee|merchant|libell[ée]|buchungstext|verwendungszweck)$', re.I)
_SEC_IN = re.compile(r'^\W*(deposits?|other\s+credits|credits?(?!\s+(card|limit|line|union|score|report))|additions|money\s+in|paid\s+in|receipts|(electronic|mobile|atm|other|direct)\s+(deposits|credits|additions)|payments?\s*(and|&|,)\s*(other\s+)?(credits|refunds)|payments?\s+received|refunds)\b', re.I)
_SEC_OUT = re.compile(r'^\W*(withdrawals?|debits?|subtractions|checks?(\s+paid)?|cheques|(service\s+)?(fees|charges)|purchases?|card\s+(purchases|transactions)|interest\s+charged|fees\s+charged|cash\s+advances?|balance\s+transfers?|money\s+out|paid\s+out|(electronic|atm|other|online)\s+(withdrawals|debits|payments|subtractions)|new\s+(charges|purchases))\b', re.I)
_BACK = r'\b(fee|charge|return(ed)?|revers\w*|unpaid|fail\w*|declined|bounced|insufficient|nsf)\b'
_PAID = re.compile(r'^\W*((online|internet|mobile|auto\w*|web|electronic|ach|direct\s+debit|bank|your|regular|recurring|scheduled|bpay|e-?|card)\W+)*(payments?|pymt|pmt|autopay)\b(?!.*%s)|\bthank\s*you\b|\bpayments?\s+(received|thank)|\bpayment\s*-\s*thank' % _BACK, re.I)
_BACKIN = re.compile(r'\b(refund(ed)?|cash\s*back|statement\s+credit|credit\s+(adjustment|voucher)|rebate|reward\s+credit)\b', re.I)
_CARDOUT = re.compile(r'\b(late\s+fee|annual\s+fee|interest\s+charged?|finance\s+charge|cash\s+advance|purchase|foreign\s+transaction\s+fee)\b', re.I)
_BANKIN = re.compile(r'^\W*(((mobile|cash|atm|check|cheque|remote|opening|initial|counter|branch|direct|payroll|online)\s+)*(deposit|dep)\b|direct\s+dep|payroll\b|salary\b|wages\b|refund\b|interest\s+(paid|earned|credit)|credit\s+interest|transfer\s+from\b|incoming\b|(zelle|wire)\s+(payment\s+)?from\b)', re.I)
_BANKOUT = re.compile(r'^\W*(atm\s+(cash\s+)?withdrawal|cash\s+withdrawal|withdrawal\b|(debit\s+card|card|pos|visa)\s+purchase|purchase\b|transfer\s+to\b|(bill|direct\s+debit)\s+pay|standing\s+order|direct\s+debit\b|(monthly|service|maintenance|overdraft|atm|wire)\s+(\w+\s+)?(fee|charge)|che(ck|que)\s*#?\s*\d+|(zelle|wire)\s+(payment\s+)?to\b)', re.I)
_CARDISH = re.compile(r'\bminimum\s+(payment|amount)\b|\bpayment\s+due\b|\bcredit\s+limit\b|\bcash\s+advance\s+limit\b|\bcredit\s+card\b(?!\s+(payment|pmt|pymt|bill))|\b(amount|balance)\s+owed\b|\bavail(able|\.)?\s+credit\b|\bcredit\s+available\b|^\W*(?!.*\b(debit|prepaid|cheque|check(ing)?|bank)\b).*\b(visa|master\s*card|amex|american\s+express|credit\s+card|discover)\b', re.I)
_BANKISH = re.compile(r'\b(checking|savings|current\s+account|money\s+market|deposits?|withdrawals?|overdraft|sort\s+code|iban|routing|share\s+draft|debit\s+card)\b', re.I)
_CARDNAME = re.compile(r'^\W*(?!.*\b(debit|prepaid|cheque|check(ing)?|bank)\b)(?:\w+\W+){0,3}(visa|master\s*card|amex|american\s+express|credit\s+card|discover)\W*(?:\w+\W*){0,3}$', re.I)
_DAY1 = re.compile(r'(tran(s(action)?)?\.?|purchase|sale|activity)\s*(date|dt\.?)?\W+((and|/)\W*)?(post|value|valuta|val\b|book|process|settle|entry|clear|date\s+(posted|processed|entered|of\s+posting))|^\W*date\W+(post(ing|ed)?|value|valuta|val\.?|booking|process(ing|ed)?|settle(ment|d)?|entry|effective)\b|date\s+of\s+(transaction|purchase)', re.I)
_ACCOUNT = re.compile(r'^\W*(?:\w+\W+){0,3}(checking|savings|current|money\s+market|deposit)\s+(account|summary|statement)\b', re.I)
_LEFT = re.compile(r'\b(available|avail|remaining|left|unused)\b', re.I)
_PERIOD = re.compile(r'\b(period|statement|from|between|through|thru|to|ending|closing|activity|beginning|opening|date|as\s+of|zeitraum|du|vom)\b|[-–]', re.I)
_COPY = re.compile(r'\b(?:re-?\s?issued?|re-?issue\s+date|re-?generated|re-?produced|re-?\s?sent|second\s+copy|replacement|certified|mailed|ordered|requested)\b|\b(?:run|report|retrieval|creation|export|download|print)\s*(?:date|on|time)\b|\b(?:retrieved|created|exported|extracted|accessed|viewed|produced|requested|prepared)\b|\b(re-?)?print(ed)?\b|\bduplicate\b|\bcopy\b|\bdownload(ed)?\b|\brates?\s+(as\s+of|effective|on)\b|\bgenerated\b|\bexpir|\bmatur|\boffer|\brenew|\bopened\b|\bsince\b|\bcopyright\b|©|\bissued\b|\beffective\b|\brev\b|^(?!.*\d[.,]\d\d(?!\d)).*\b\d{1,2}:\d{2}(:\d{2})?\b', re.I)
# 'Pine Street Store Card', 'Visa Platinum' as a title; not 'Debit Card Purchases' or 'Card number'
_CARDTITLE = re.compile(r'^\W*(?!.*\b(?:debit|atm|check|bank|purchases?|payments?|transactions?|activity|fees?|withdrawals?|deposits?)\b)(?:[^\W\d_][\w&.\'-]*\s+){0,4}?(?:card|visa|master\s?card|american\s+express|amex)\b', re.I)
_ENDS = re.compile(r'\b(closing|ending|new|final|current)\s+(statement\s+)?balance\b|\bcarried\s+forward\b|\b(endsaldo|nouveau\s+solde|saldo\s+final)\b|\bbalance\s+(on|at|as\s+of)\b', re.I)
_PAGE_NO = re.compile(r'\b(?:page|seite|página|pagina|pg\.?)\s+(\d{1,3})\s+(?:of|von|de|di|/)\s+(\d{1,3})\b', re.I)
_OPENS = re.compile(r'\b(opening|previous|beginning|starting|prior|last)\s+(statement\s+)?balance\b|\b(brought|balance)\s+forward\b', re.I)
_TOTAL_IN = re.compile(r'^\W*(total\s+(of\s+)?)?(all\s+|other\s+)?(deposits|credits|money\s+in|paid\s+in|additions|receipts|payments\s*(and|&|,)\s*(other\s+)?credits|deposits\s*(and|&|/)\s*(other\s+)?(credits|additions))\W*(?=[-+(]?\W?\d|$)', re.I)
_TOTAL_OUT = re.compile(r'^\W*(total\s+(of\s+)?)?(all\s+|other\s+|new\s+)?(withdrawals|debits|money\s+out|paid\s+out|purchases|charges|subtractions|withdrawals\s*(and|&|/)\s*(other\s+)?(debits|subtractions))\W*(?=[-+(]?\W?\d|$)', re.I)
_NOTTOTAL = re.compile(r'\b(ytd|year|limit|available|average|pending|hold|last|previous|prior|number|count|daily|apr|rate|balance)\b|%', re.I)
_OUTWORD, _INWORD = r'(?:debits?|withdrawals?|money\s+out|paid\s+out|charges?|purchases?|dr)', r'(?:credits?|deposits?|money\s+in|paid\s+in|cr)'
_BOTHWAYS = re.compile(r'^\(?(?:%s\s*(?:/|\bor\b|\band\b|&|\()\s*%s|%s\s*(?:/|\bor\b|\band\b|&|\()\s*%s)\)?(\s+(amt\.?|amounts?))?:?$' % (_OUTWORD, _INWORD, _INWORD, _OUTWORD), re.I)      # one column for both, and a mark says which
_TITLED = re.compile(r'\b(che(?:cking|quing)|savings|current|money\s+market|certificate|club)\b|\b(?:share|suffix|sub-?account)\W*(?:id\W*|no\.?\W*|#\W*)?([A-Z]{0,2}\d{1,4})\b', re.I)
_WAITS = re.compile(r'^\W*(\w+\W+){0,3}(upcoming|scheduled|future|planned|expected|forthcoming|projected|anticipated|awaiting|outstanding|not\s+yet|pending|authori[sz]ations?|authori[sz]ed|holds?|unposted|not\s+(yet\s+)?posted|processing|memo[- ]?posted|in\s+progress|to\s+come|declined|void(ed)?|cancell?ed|after\s+(the\s+)?(statement|closing|end))\b', re.I)
# 'SCHEDULED TRANSFER TO SAVINGS' is a payment's name; a balance beside it that already counts it shows that it was made
_BY_PLAN = re.compile(r'^\W*scheduled\s+(online\s+|bill\s+)?(transfer|payment|deposit|withdrawal)\b(?!.*\b(pending|hold|held|not|unposted|declined|cancell?ed|void(ed)?|process\w*|progress)\b)', re.I)
_WAITING = re.compile(r'\b(pending|unposted|not\s+(yet\s+)?posted|memo[- ]?post(ed)?|auth(ori[sz]ation)?\s+hold|temporary\s+(hold|authori[sz]ation)|declined|void(ed)?|cancell?ed|upcoming|scheduled|not\s+completed|in\s+progress)\b|\b(hold|processing|authori[sz]ation|expected|(?<!debit )(?<!credit )memo)\W*(?:[-+(]?[$€£]?[\d.,]+\)?-?\s*(CR|DR)?\s*)*$|^\W*[\d/.-]+\s+(hold|processing|authori[sz]ation)\b', re.I)
# words that say a payment is not (or no longer) on the account, where they stand in a place of their own: after the date, at the end of the line, or alone under it
_STATE = r'(?:pending|posting|unposted|not\s+(?:yet\s+)?(?:posted|cleared|settled)|authori[sz]ed(?:\s+only)?|auth|on\s+hold|hold|held|processing|in\s+(?:progress|process|review)|under\s+review|declined|void(?:ed)?|cancell?ed|scheduled|upcoming|revers(?:ed|al)|failed|rejected|returned|refused|denied|memo|uncleared|unsettled|unpaid|expired|blocked|reserved|requested|open|estimated|awaiting(?:\s+\w+)?|queued|submitted|initiated|received|disputed|suspended|unconfirmed|incomplete|provisional|temporary|tentative|planned|future|expected|outstanding|dropped|removed|stopped|inactive|draft|new)'
_ONHOLD = r'(?:pend(?:ing)?|unposted|not\s+(?:yet\s+)?(?:posted|cleared|settled|booked)|on\s+hold|held|(?:temp(?:orary)?\s+)?hold|unsettled|uncleared|(?:pre-?\s?)?authori[sz](?:ed|ation)(?:\s+only)?|pre-?\s?auth|processing|memo[- ]?posted|awaiting(?:\s+\w+)?|in\s+progress)'
_HOLDS = re.compile(r'[(\[]\s*%s\s*[)\]]' % _ONHOLD, re.I)
_HOLDLINE = re.compile(r'^\W*%s\W*$' % _ONHOLD, re.I)
_HOLDEND = re.compile(r'\b%s\W*$' % _ONHOLD, re.I)
_NOTYET = re.compile(r'\b(?:pending|unposted|not\s+yet\s+(?:posted|cleared|settled|booked)|unsettled|uncleared|pre-?\s?auth(?:ori[sz](?:ed|ation))?|awaiting(?:\s+\w+)?)\W*$', re.I)
# 'PENDING DEBIT CARD PURCHASE', 'ON HOLD - FERN HOTEL', 'DECLINED - FERN HOTEL': the row begins with what it is waiting for. 'DECLINED TRANSACTION FEE' was booked
_HOLDHEAD = re.compile(r'^\W*(?:(?:pending|unposted|not\s+(?:yet\s+)?(?:posted|cleared|settled|booked)|unsettled|uncleared|on[- ]hold|awaiting|pre-?\s?auth(?:ori[sz](?:ed|ation))?|(?:temp(?:orary)?|card|auth(?:ori[sz]ation)?)\s+hold|declined|cancell?ed|void(?:ed)?|rejected|memo[- ]?post(?:ed)?)\b|(?:hold|held|authori[sz](?:ed|ation)|auth|processing|scheduled|failed|refused|reserved|in\s+progress)\s*(?:[-–—:/|]|\)))(?!.*\b(?:fees?|charges?|releas\w*)\W*$)', re.I)
# anywhere in the text: 'POS PURCHASE PENDING RED CAFE', 'CARD AUTHORIZATION ONLY RED CAFE'
_HOLDANY = re.compile(r'\b(?:pending|unposted|not\s+(?:yet\s+)?(?:posted|cleared|settled|booked)|pre-?\s?auth(?:ori[sz](?:ed|ation))?|auth(?:ori[sz](?:ed|ation))?\s+only|declined|on\s+hold|temp(?:orary)?\s+(?:hold|authori[sz]ation)|awaiting\s+(?:settlement|posting|clearance))\b(?!.*\b(?:fees?|charges?|releas\w*)\W*$)', re.I)
# not on the account yet, whatever the payment is called: 'PENDING MONTHLY FEE', 'PAYMENT NOT PROCESSED', 'UNBOOKED CARD TRANSACTION'
_UNDONE = re.compile(r'\b(?:pending|un-?\s?(?:posted|booked|cleared|settled|processed|executed|successful)|not\s+(?:yet\s+)?(?:been\s+)?(?:posted|cleared|settled|booked|processed|completed|executed|successful|debited|charged|credited|collected|honou?red|approved|accepted|paid|captured|finali[sz]ed|final|included|reflected)|(?:to\s+be|will(?:\s+be)?|yet\s+to(?:\s+be)?|due\s+to(?:\s+be)?|waiting\s+to(?:\s+be)?)\s+(?:post|settle|clear|book|process|captur|finali[sz]|debit|charg)\w*|earmark\w*|card\s+block|did\s+not\s+(?:post|clear|settle|complete|process)|on[-\s]hold|awaiting\s+(?:settlement|posting|clearance|clearing|booking|processing|approval))\b(?!\s+releas)', re.I)
# 'PREAUTHORIZED ACH DEBIT', 'PRE-AUTHORIZED PAYMENT': the usual name of a direct debit that is booked
_DIRECT = re.compile(r'\bpre-?\s?authori[sz]ed\s+(?=(?:ach|eft|debits?|credits?|payments?|pmt|pymt|deposits?|transfers?|withdrawals?|wd|bills?|contributions?|cheques?|checks?)\b)', re.I)
# where the page itself says that its balance includes pending items, a weaker word is enough
_INCLUDES = re.compile(r'\b(?:includ\w*|reflect\w*|counts?|counting|adjusted\s+for|net\s+of|after|affected\s+by|reduced\s+by|takes?\s+into\s+account)\b.*\b(?:pending|unposted|uncleared|holds?|authori[sz]ations?|not\s+(?:yet\s+)?(?:posted|cleared|settled))\b', re.I)
_HARMLESS = re.compile(r'\b(?:electronic\w*|foreign|international|overseas|abroad|contactless|online|internet|mobile|phone|card|cash|atm|fees?|charges?|interest|tax\w*|cheques?|checks?|sequence|gap|skip\w*|break|direct\s+debit|standing\s+order|automatic\w*|recurring|posted|cleared|settled|booked|image\w*|substitute|convert\w*|conver\w*|reward\w*|points|refund\w*|deposit\w*|transfer\w*|branch|teller|promotion\w*|rate|purchase\w*|returned|variable|average|daily|total|number|page|customer|merchant\s+(?:name|category)|reference|completed|verified|pin|chip|signature|signed|wallet|(?:apple|google|samsung)\s+pay|tap(?:ped)?|swiped?|qr|eligible|deductible|paid|approved|processed)\b|^\W*(?:indicates?|denotes?|shows?|means|is|are)?\s*(?:the\s+|a\s+)?(?:posting|transaction|settlement|booking)\s+dates?\W*$', re.I)
# the other way round: 'Holds are already deducted from the balance shown', 'Authorizations reduce your balance before they post'
_COUNTED = re.compile(r"\b(?:pending|unposted|uncleared|holds?|authori[sz]ations?)\b(?!.*\b(?:may|might|could|if)\b).*\b(?:includ\w*|reflect\w*|count\w*|part\s+of|deduct\w*|subtract\w*|reduc\w*|lower\w*|affect\w*|taken\s+(?:off|out|from)|already)\b.*\bbalances?\b", re.I)
# 'Some entries above are provisional', 'This list shows all activity, posted or not', 'Shaded entries are pending', 'Items in transit are in the balance'
_LISTWORD = r'(?:entries|entry|items?|transactions?|rows?|lines?|list(?:ed|ing)?|above|below|shown|figures?|amounts?|activity|payments?|statement|balances?|included|here)'
_NOTDONE = r"(?:pending|unposted|uncleared|unsettled|provisional|tentative|unconfirmed|in\s+transit|in\s+(?:grey|gray|italics?)|authori[sz]ations|(?:card|account)\s+holds|(?:are|is|were)\s+on\s+hold|awaiting\s+\w+|posted\s+or\s+not|(?:not|n't)\s+(?:yet\s+)?(?:all\s+)?(?:be(?:en)?\s+)?(?:final|finali[sz]ed|finished|posted|cleared|settled|booked|completed?|processed)|not\s+all\b.{0,40}\b(?:posted|cleared|settled|final))"
_LISTED = re.compile(r'(?=.*(?:\b(?:are|is|were|was|have|has|contains?|includes?|shows?)\b|\w:\s))(?:.*\b%s\b.*\b%s\b|.*\b%s\b.*\b%s\b|.*\bnot\s+all\b.*\b(?:posted|cleared|settled|final|completed?)\b)' % (_LISTWORD, _NOTDONE, _NOTDONE, _LISTWORD), re.I)
_NOTLISTED = re.compile(r"\b(?:(?:not|never|n't)\s+(?:be\s+|been\s+|yet\s+)?(?:includ\w*|shown|list\w*|appear\w*|reflect\w*|part|affect\w*|count\w*)|exclud\w*|without|only|no|none|if|when|until|unless|may|might|could|can|cannot|will|would|should|please|call|contact|next|future|later|separate\w*|does\s+not|do\s+not|don't|doesn't)\b", re.I)
_POSTEDONLY = re.compile(r'\bposted\s+(?:transactions?|items?|activity|payments?|entries)\s+only\b|\bonly\s+(?:the\s+)?posted\b|\bpending\s+(?:transactions?|items?|payments?)\s+(?:are\s+)?(?:not\s+(?:shown|listed|included)|excluded)\b', re.I)
_MARKBAD = re.compile(r"\b(?:reserv\w*|holds?|held|on[- ]hold|block(?:ed|s)?|earmark\w*|authori[sz](?:ation|ations|ed)(?!\s+(?:users?|signers?|debits?|payments?))|pre-?auth\w*|temporar\w*|estimat\w*|in\s+(?:process|progress)|pending|processing|(?:not|n't)\s+(?:yet\s+)?(?:been\s+)?(?:final|posted|cleared|settled|booked|completed?)|unposted|uncleared|unsettled|(?:may|might|can|could)\s+(?:still\s+)?change|provisional\w*|tentative)\b(?!.*\breleas)", re.I)
_ABOUTPAPER = re.compile(r"\b(?:not|n't)\s+(?:be|appear|show|listed|included)\s+(?:up\s+)?(?:on|in)\s+this\s+statement\b|\bimages?\s+of\s+(?:this|the|your)\s+(?:check|cheque|item)", re.I)       # '* All of your recent checks may not be on this statement'
_UNSURE = re.compile(r"\b(?:not|never|until|unless|subject\s+to|will|yet|awaiting|await|tentative|provisional\w*|estimat\w*|preliminary|expected|may|might|could|n't)\b|\bun(?:posted|processed|cleared|settled|booked|confirmed|verified)\b", re.I)
_CHARGEFOR = re.compile(r'^\W*(?:[^\W\d_]+\s+){0,2}?(?:interest|fees?|charges?)\s+(?:on|for)\b', re.I)
_WEAK = re.compile(r'\b(?:auth(?:ori[sz](?:ed|ation))?|preauthori[sz]ed|pre-authori[sz]ed|provisional|tentative|revers(?:ed|al)|void(?:ed)?|cancell?ed|processing|in\s+(?:process|progress)|scheduled|hold|held|memo|rejected|refused|returned|blocked|reserved|upcoming)\b(?!.*\b(?:fees?|charges?|releas\w*)\W*$)', re.I)
_STATED = re.compile(r'^\W*%s\W*$' % _STATE, re.I)
_ENDSTATE = re.compile(r'(?:^\W*%s\b|\b%s\W*$)' % (_STATE, _STATE), re.I)
_ISDONE, _ISOPEN = re.compile(r'^\W*(is\s+)?(posted|cleared|settled|booked|completed?|processed)\s*\??\W*$', re.I), re.compile(r'^\W*(is\s+)?(pending|on\s+hold|held|hold|unposted|uncleared|unsettled)\s*\??\W*$', re.I)
# columns whose cells name one payment
_IDCOLS = (('check', re.compile(r'\W*(check|cheque|chq|chk|ck)\W*(no|nr|num|number|serial|#)?\W*$', re.I)), ('id', re.compile(r'\W*(?:(?:trans(?:action)?|tran|trn|txn|payment|bank|unique)\W+(?:id|no|nr|num|number|ref(?:erence)?|code)|trace|conf(?:irmation)?|auth(?:ori[sz]ation)?|seq(?:uence)?|arn|rrn)\b(?:\W+(?:id|no|nr|num|number|code|#))?\W*$', re.I)), ('ref', re.compile(r'\W*(?:(?:customer|your|our)\W+)?ref(?:erence)?\b(?:\W+(?:id|no|nr|num|number|code|#))?\W*$', re.I)))
_IDWORDS = re.compile(r'(?<![A-Z0-9])(?:(?P<c>CHECK|CHEQUE|CHQ|CHK|CK)\W*(?:(?:NO|NR|NUM|NUMBER)\b\W*)?(?P<n>\d{1,10})\b(?![.,/]\d)|(?:(?:TXN|TRN|TRAN|TRANS|TRANSACTION|PAYMENT)\W*(?:(?:ID|NO|NR|NUM|NUMBER|REF)\b\W*)?|(?:TRACE|CONF|CONFIRMATION|SEQ|ARN|RRN|(?<!CCD )(?<!PPD )(?<!WEB )(?<!TEL )(?<!CTX )(?<!CO )(?<!COMPANY )(?<!ORIG )(?<!MERCHANT )(?<!TERMINAL )(?<!CARD )ID|REF)\b\W*(?:(?:ID|NO|NR|NUM|NUMBER|CODE)\b\W*)?)(?P<v>(?=[A-Z]*\d)[A-Z0-9][A-Z0-9/._-]{3,}))')
# columns that say nothing about whether a payment is final
_PLAINCOL = re.compile(r'\W*(?:(?:trans(?:action)?|payment|merchant)\W+)?(?:descriptions?|details?|particulars|narrati\w*|payee|memo|merchant|name|text|transactions?|amounts?|balances?|debit\w*|credit\w*|withdraw\w*|deposit\w*|paid|money|in(?!\s+process)|out|charges?|payments?|purchases?|check\w*|cheque\w*|chq|ref\w*|serial|number|no|nr|id|card\w*|branch\w*|currency|ccy|location|city|country|account|running|ledger\s+bal\w*|available|avail\w*|usd|gbp|eur|dr|cr)\b(?!\W*(?:status|state|flag))', re.I)
_STATECOL = re.compile(r'\W*(?:(?:is|in|on|not|yet)\s+)*(?:holds?|held|pending|un(?:cleared|posted|settled|booked)|approv\w*|accept\w*|confirm\w*|verif\w*|valid\w*|auth\w*|clear\w*|process\w*|final\w*|prov\w*|settle\w*|sett|post|posts|posting|posted|pstd|book|booked|booking|entry|ledger|value|eff\w*|complete\w*|status|state|stage)\b(?:\W+(?:amounts?|debits?|credits?|sums?|date|dt|day|on|status|flag|ind\w*))?\W*$', re.I)
_ALLDONE = re.compile(r'\W*(?:posted|settled|completed?|processed|cleared|booked|paid|final|done)\W*$', re.I)
# a short note about payments that aren't final
_TELLS = re.compile(r"\b(?:pending|authori[sz]ations?|authori[sz]ed\s+(?:amounts?|only)|holds?|unposted|provisional\w*|(?<!rights )reserved|awaiting|waiting|(?:is|are|has|have|was)\s+(?:not|yet)\s+(?:yet\s+)?(?:to\s+)?(?:been\s+)?(?:posted|post|booked|final|settled?|cleared?)|(?:not|n't)\s+(?:yet\s+)?(?:been\s+)?(?:posted|booked|final|settled|cleared)|until|in\s+process|memo\s+post\w*|yet\s+to\s+(?:post|settle|clear)|final|undated|left\s+blank)\b", re.I)
# 'This statement does not include pending payments', 'Holds are not listed on this statement': nothing is said about the rows
_ABSENT = re.compile(r"\W*(?!.*\b(?:balances?|marked|with|column|rows?|but|except|unless|amounts?)\b)(?:(?:this|the|your)\s+(?:statement|list|report)\s+(?:(?:does|do)\s+not|doesn't|never)\s+(?:include|show|list|contain)\w*\b|(?:this|the|your)\s+(?:statement|list|report)\s+excludes?\b|no\s+(?:pending|unposted|authori[sz]\w*|held)\s+\w+\s+(?:are|is|were)\s+(?:listed|shown|included)\b|(?:[^\W\d_]+\s+){1,7}(?:are|is)\s+(?:not|never)\s+(?:listed|shown|included)\b(?:\s+(?:here|(?:on|in)\s+this\s+(?:statement|list|report)))?\W*$|(?:[^\W\d_]+\s+){1,7}will\s+(?:appear|be\s+(?:shown|listed|included))\s+(?:on|in)\s+(?:your|the|a)\s+(?:next|following|later|future)\s+statement\b)", re.I)
_STATUS = re.compile(r'^\W*((transaction|trans|txn|posting|payment)\W+)?(status|state|stage)\W*$', re.I)
_FIRMSTATE = re.compile(r'^\W*(posted|cleared|settled|booked|final(i[sz]ed)?|reconciled)\W*$', re.I)
_DAYCOL = re.compile(r'^\W*((posting|post|posted|settlement|settled|clearing|cleared|booking|booked|value|process(ing|ed)?|effective|entry)\W+(date|day|on)|date\W+(posted|settled|cleared|booked|processed|of\s+(posting|settlement|booking)))\W*$', re.I)
_ISIT = re.compile(r'\W*(y|yes|x|v|true|t|1|ok|posted|cleared|settled|booked|final(i[sz]ed)?|completed?|processed|done|paid|reconciled)\W*$|[^\w\s]+$', re.I)
_ACCOL = re.compile(r'^\W*(((from|to|your|bank)\W+)?(account|acct|a/c|card)|share|suffix)\.?(\W*(number|numbers|num|no|nr|id|ending|#))?\W*$', re.I)
_DONE = re.compile(r'^\W*(posted|cleared|completed?|settled|booked|paid|done|processed|success(ful)?|executed|final(i[sz]ed)?|confirmed|reconciled|ok|yes|approved|closed)\W*$', re.I)
_RECAP = re.compile(r'\b(already\s+)?included\s+(above|in\s+(the\s+)?(above|total|activity|transactions))|\bincluded\s+above\b|\bfor\s+(your\s+)?information\s+only\b|\bmemo\s+(items|only)\b|\b(repeated|listed)\s+(from\s+)?above\b', re.I)
_ISO = set('AED ARS AUD BDT BGN BHD BRL CAD CHF CLP CNY COP CRC CZK DKK DOP EGP EUR FJD GBP GEL GHS HKD HRK HUF IDR ILS INR ISK JMD JOD JPY KES KRW KWD KZT LBP LKR MAD MOP MUR MXN MYR NGN NOK NPR NZD OMR PEN PGK PHP PKR PLN PYG QAR RON RSD RUB RWF SAR SEK SGD THB TND TRY TTD TWD TZS UAH UGX USD UYU VND XAF XCD XOF XPF ZAR ZMW'.split())
_ACCWORD = r'account|acct|statement|chequing|checking|savings|current|card|mastercard|visa|amex'
_ACCT = re.compile(r'\b(?:account|acct|a/c|konto|compte)\b\W*(?:number|no\.?|#|ending(?:\s+in)?|num|nummer)\W*((?:[xX*•]+[\s-]*)*\d[\dxX*•\s-]{2,24}\d)', re.I)

E0 = 0.006
_FORMAT = re.compile(r'\b(dd?\s?[/.\-]\s?mm?|mm?\s?[/.\-]\s?dd?)(?=\s?[/.\-]\s?y|\b)', re.I)


class _Tok:
    __slots__ = ('page', 'line', 'x0', 'x1', 'y', 'vals', 'neg', 'mark', 'cur', 'used', 'n', 'bare')


_DAY2 = re.compile(r'((value|val\.?|valuta|post(ing|ed)?|booking|process(ing|ed)?|settle(ment|d)?|entry|clearing)\s*(date|dt\.?)?|(date|day)\s+(posted|processed|entered|booked|settled|cleared|of\s+posting)|received\s+by\s+us|(posted|booked|processed|settled|cleared)\s+on)\s+(purchased?\s+(date|dt|on)\b|(made|bought)\s+on|purchase\s+(date|dt)\b|sale\s+(date|dt)\b|date\b(?!\s+(of\s+)?(post|value))|tran(s(action)?)?\.?(\s*date)?\b|txn\s*date|buchungs(tag|datum)|datum)', re.I)      # the column with the row's own date comes second

_LIKE_DATE = re.compile(r"\W*(?:(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*[.,]?\s+)?(\d{1,2}(st|nd|rd|th|er|\.)?\s|\d{1,4}\s?[./'’-]\s?(\d{1,2}|[a-z]{3,9})\b|\d{1,2}\s?(%s)[a-z]*\b|([a-z]{2,9}[.,]?\s+)?(%s)[a-z]*[.,]?\s*\d{1,4})" % (('|'.join(sorted(_MONTHS, key=len, reverse=True)),) * 2), re.I)


_NOTED = re.compile(r'^((?:[*†‡§¶#~^]|[a-z](?![a-z])\.?)*)([-–−(+$€£¥₹]*(?:\d[\d.,]*)?[.,]\d\d[)-]?(?:CR|DR)?)((?![x×-]\d)(?:[^\d\s%.,:/\'’-][^\s%/]{0,4})?)$', re.I)


def _noted(words):
    """An amount with a sign, a letter or a footnote mark right against it ('25.00€', '25.00†', '25.00a') is still an amount."""
    out = []
    for w in words:
        b = re.match(r'^(\S*[.,]\d\d)?\((CR|DR)\)$', w.t, re.I)
        if b and (b[1] or out and _NUM.match(out[-1].t)):
            w = type(w)(w.x0, w.y0, w.x1, w.y1, (b[1] or '') + b[2].upper())      # '20.00(DR)'
        m = None if _NUM.match(w.t) else _NOTED.match(w.t)
        if not m or not (m[1] or m[3]):
            out.append(w); continue
        at, step = w.x0, (w.x1 - w.x0) / len(w.t)
        for t in m.groups():
            if t:
                out.append(type(w)(at, w.y0, at + step * len(t), w.y1, t)); at += step * len(t)
    return out


def _lines(words):
    """The words of a page in lines, by the middle of their height."""
    out, words = [], _noted(words)
    for w in sorted((w for w in words if w.t.strip()), key=lambda w: ((w.y0 + w.y1) / 2, w.x0)):
        m, h = (w.y0 + w.y1) / 2, max(1.0, w.y1 - w.y0)
        for l in reversed(out[-4:]):
            if abs(l['m'] - m) < 0.45 * max(h, l['h'] * 0.8):
                l['w'].append(w); break
        else:
            out.append({'m': m, 'h': h, 'w': [w]})
    out.sort(key=lambda l: l['m'])
    for l in out:
        l['w'].sort(key=lambda w: w.x0)
        l['t'] = ' '.join(w.t for w in l['w'])
    return out


def _month_no(t):
    return _MONTHS.get(t.lower())


_RANGES = [re.compile(r'(?<![\w/.-])' + x, re.I) for x in (
    r"(?P<d1>\d{1,2})(?:st|nd|rd|th)?\s*(?:[-–—]|to|through|thru|until|and)\s*(?:the\s+)?(?P<d2>\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<m1>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?,?\s+(?P<y2>20\d\d)\b",
    r"(?P<d1>\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<m1>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?(?:,?\s+(?P<y1>20\d\d)\b)?\s*(?:[-–—]|to|through|thru|until|and)\s*(?:the\s+)?(?P<d2>\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<m2>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?,?\s+(?P<y2>20\d\d)\b",
    r"(?P<m1>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+(?P<d1>\d{1,2})(?:st|nd|rd|th)?\s*(?:[-–—]|to|through|thru|until|and)\s*(?:the\s+)?(?P<d2>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<y2>20\d\d)\b",
    r"(?P<m1>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+(?P<d1>\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(?P<y1>20\d\d)\b)?\s*(?:[-–—]|to|through|thru|until|and)\s*(?:the\s+)?(?P<m2>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+(?P<d2>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<y2>20\d\d)\b")]


def _whole_range(ws, month_no):
    """'January 1 - 31, 2026', '1-31 March 2025' and '1st March to 31st March 2025': both days get their month and year."""
    text = ' '.join(w.t for w in ws)
    if not re.search(r'20\d\d', text) or len(ws) > 30 or any(re.search(r'\d[.,]\d\d\b(?![.,/]\d)', w.t) for w in ws):
        return ws
    for rx in _RANGES:
        m = rx.search(text)
        if not m:
            continue
        g = m.groupdict()
        a, b = month_no(g['m1'].strip('.')), month_no((g.get('m2') or g['m1']).strip('.'))
        d, e, z = int(g['d1']), int(g['d2']), int(g['y2'])
        y = int(g.get('y1') or z - ((a, d) > (b, e)))
        if not a or not b or not 1 <= d <= 31 or not 1 <= e <= 31 or (y, a, d) >= (z, b, e) or (g.get('m2') or '') == '' and d >= e:
            continue
        at, first, last = 0, None, None         # the words it stands in
        for k, w in enumerate(ws):
            if at + len(w.t) > m.start() and first is None:
                first = k
            if at < m.end():
                last = k
            at += len(w.t) + 1
        start = sum(len(w.t) + 1 for w in ws[:first])
        before, behind = text[start:m.start()].strip(), text[m.end():sum(len(w.t) + 1 for w in ws[:last + 1]) - 1].strip(' ,.;)')
        if behind:
            continue
        p, q, W = ws[first], ws[last], type(ws[first])
        new = ([before] if before else []) + [_EN[a - 1], '%d,' % d, str(y), '-', _EN[b - 1], '%d,' % e, str(z)]
        step = (q.x1 - p.x0) / len(new)
        return ws[:first] + [W(p.x0 + i * step, p.y0, p.x0 + (i + 0.8) * step, p.y1, t) for i, t in enumerate(new)] + ws[last + 1:]
    return ws
_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def _sort_codes(lines, copy, seen=None, accounts=None):
    """A sort code is no date: '12-34-56' above the rows must not say which number of 02/03/2026 is the month, and it is no part of the account number beside it.
    Such words come back as '12·34·56'. lines: the words of each line of a page. Once the rows have begun, on this page or an earlier one (seen: a list that all pages share),
    only a word that calls itself a sort code counts: '16-03-26   12345678' is a day and a reference there."""
    out, under, seen, accounts = {}, [], [] if seen is None else seen, set() if accounts is None else accounts
    for ws in lines:
        t = ' '.join(w.t for w in ws)
        if re.search(r'\b(account|acct|a/c)\b', t, re.I):
            accounts.update(re.findall(r'(?<!\d)\d{7,8}(?!\d)', t))
    for n, ws in enumerate(lines):
        t = ' '.join(w.t for w in ws)
        if not re.search(r'\d', t) and len(ws) > 2 and (re.match(r'\W*((trans\w*|post\w*|value|booking|txn|entry)\W+)?(date|dt|day)\b', t, re.I) or re.search(r'\b(amount|debits?|withdrawals?|money\s+out|paid\s+out)\b', t, re.I) and re.search(r'\b(description|details?|particulars|reference|balance|narrative)\b', t, re.I)):
            seen.append(n); under = []      # a new table begins: what stands under 'Sort Code' ends here
        coded = any(re.fullmatch(r'\W*\d\d[-–]\d\d[-–]\d\d\W*', w.t) for w in ws)
        if re.search(r'\bsort\s*code\b', t, re.I) and not (coded and re.search(r'sort\s*code\W*\d\d[-–]', t, re.I)):
            under += [(n, w) for w in ws if re.match(r'sort', w.t, re.I)]
        figure = lambda ws: any(re.search(r'\d[.,]\d\d(?!\d)(?!\s*%)', w.t) for w in ws)
        money = seen or figure(ws)
        # at the foot of a page, beside a number that another line calls an account's
        foot = seen and not figure(ws) and len(ws) < 6 and not any(figure(q) for q in lines[n + 1:])
        for k, w in enumerate(ws):
            m = re.fullmatch(r'(\W*)(\d\d)[-–](\d\d)[-–](\d\d)(\W*)', w.t)
            if not m:
                continue
            a, b = int(m[2]), int(m[3])
            label = re.search(r'\b(sort|sort\s*code|s/c|bsb)\W*$', ' '.join(x.t for x in ws[:k]), re.I)
            beside = not money and any(re.fullmatch(r'\W*\d{7,8}\W*', ws[j].t) for j in (k - 1, k + 1) if 0 <= j < len(ws))
            beside = beside or bool(foot) and any(ws[j].t.strip(' ()|,;:.') in accounts for j in (k - 1, k + 1) if 0 <= j < len(ws))
            over = ' '.join(x.t for x in lines[n - 1]) if n else ''
            beside = beside or bool(foot) and not re.search(r'\b(date|period|from|to|printed|page|as\s+(of|at))\b', t + ' ' + over, re.I) and any(re.fullmatch(r'\W*[\dXx*•]*\d{4}\W*', ws[j].t) for j in (k - 1, k + 1) if 0 <= j < len(ws)) and bool(re.search(r'\b(account|acct|a/c|sort|s/c|sc|branch|bank)\b', t + ' ' + over, re.I))
            below = any(n - 4 < i < n and u.x0 - (20 if seen else 40) < w.x1 and w.x0 < u.x1 + (30 if seen else 60) for i, u in under)
            if label or beside or below or not seen and not (0 < a <= 12 and 0 < b <= 31 or 0 < b <= 12 and 0 < a <= 31):
                out[id(w)] = copy(w, m[1] + m[2] + '·' + m[3] + '·' + m[4] + m[5])
    return out


# what can stand for the point or the comma in an amount: a raised or middle dot
_DOTS = '·•‧∙˙⋅․。‚٫'
_ODDSUM = re.compile(r"([-–−(+]*(?:[A-Z]{0,3}[$€£¥₹])?[-–−(+]*)(\d{1,3}(?:[,.'’%s_]\d{3})+|\d+)([,.%s'’:_])(\d\d)([-–−)+]?(?:CR|DR)?)" % (_DOTS, _DOTS), re.I)


# headings of columns whose numbers are no part of the amount beside them
_NOSUM = re.compile(r'\W*(ref\w*|che(ck|que)s?|chq|chk|no|nos|nr|number|#|code|branch|serial|trace|id|type|qty|card|slip|doc\w*|conf\w*|trans\w*|txn|tran|voucher|item|batch|auth\w*)\b|\W*#', re.I)


def _groups(lines):
    """How do the statement's own balances and totals set their thousands apart? -> (with a space?, with a comma or a point?)"""
    gap = mark = False
    for ws in lines:
        t = ''
        for k, w in enumerate(ws):
            t += (' ' if k and w.x0 - ws[k - 1].x1 < 3.2 * max(w.y1 - w.y0, 1) else ' | ' if k else '') + w.t
        if re.search(r'\b(balances?|totals?|saldo|solde|saldi|forward|b/f|c/f)\b', t, re.I) and not re.search(r'\b(limit|rate|foreign|original)\b', t, re.I):
            gap = gap or bool(re.search(r'(?<![\d.,/-])\d{1,3}(?: \d{3})+ ?[.,%s] ?\d\d(?!\d)' % _DOTS, t))
            mark = mark or bool(re.search(r'\d ?,\d{3} ?[.%s] ?\d\d(?!\d)|\d\.\d{3},\d\d(?!\d)' % _DOTS, t))
    return gap, mark


_PIECES = re.compile(r"([-–−(+]*(?:[A-Z]{0,3}[$€£¥₹]|R)?[-–−(+]*)(\d{1,3}(?:(?P<s> |_|[ _]?[,.][ _]?)\d{3})(?:(?P=s)\d{3})*|\d{1,2}(?:[ _]?,[ _]?\d\d)+[ _]?,[ _]?\d{3}|\d+)([ _]?[.,%s][ _]?)(\d\d)([-–−)+]|CR|DR)?" % _DOTS, re.I)


_SUMCOL = re.compile(r'\b(amounts?|amt|debit\w*|credit\w*|withdraw\w*|deposit\w*|paid|money|in|out|balances?|bal|value|charges?|payments?|purchases?|sum|total|taken|dr|cr|receipts?|spent|received|betrag|saldo|solde|soll|haben|montant|importe)\b|[$€£¥₹]', re.I)


def _headings(ws):
    """The headings of a table's columns as (left, right, words): 'Transaction Amount' is one heading, 'Terminal   Amount' are two."""
    out = []
    for w in ws:
        if out and w.x0 - out[-1][1] < 0.9 * max(w.y1 - w.y0, 1):
            out[-1] = (out[-1][0], w.x1, out[-1][2] + ' ' + w.t)
        else:
            out.append((w.x0, w.x1, w.t))
    return out


_MONEY_END = r'(?=\W{0,3}(?:[A-Z]{0,3}[$€£₹]|(?:usd|gbp|eur|cad|aud|inr)\b)?\W{0,3}\d[\d., ]*[.,]\d\d(?!\d))'
_LABELS = [(re.compile(a, re.I), b) for a, b in (
    (r'(?<!\S)(?:previous|prior|last|opening|old)\s+(?:amount|total|sum)\s+(?:owed|owing|outstanding)\W*' + _MONEY_END, 'Previous balance owed'),
    (r'(?<!\S)(?:new|current|closing|present)\s+(?:amount|total|sum)\s+(?:owed|owing|outstanding)\W*' + _MONEY_END, 'New balance owed'),
    (r'(?<!\S)(?:ancien\s+montant\s+dû|montant\s+dû\s+précédent)\W*' + _MONEY_END, 'Previous balance owed'),
    (r'(?<!\S)nouveau\s+montant\s+dû\W*' + _MONEY_END, 'New balance owed'),
    (r'^opening(?::|\s)\s*(?=\W{0,3}(?:[A-Z]{0,3}[$€£₹]|(?:usd|gbp|eur|cad|aud|inr)\b)?\W{0,3}\d[\d., ]*[.,]\d\d\W?(?:\s?(?:CR|DR))?$)', 'Opening balance'),
    (r'^closing(?::|\s)\s*(?=\W{0,3}(?:[A-Z]{0,3}[$€£₹]|(?:usd|gbp|eur|cad|aud|inr)\b)?\W{0,3}\d[\d., ]*[.,]\d\d\W?(?:\s?(?:CR|DR))?$)', 'Closing balance'),
    (r'(?<!\S)opening:?\s*' + _MONEY_END + r'(?=.*(?<!\S)closing\b)', 'Opening balance'),
    (r'(?<=\d)\W+(?:\S+\s+/\s+)?closing:?\s*' + _MONEY_END + r'(?<=\W)', 'Closing balance'),
    (r'^(?:daily|day|day\W?s|end\s+of\s+day)\s+(?:closing|ending|end)(?:\s+balance)?\W*' + _MONEY_END, 'Balance c/f'),
    (r'^balance\s+(?:on|at|as\s+of)\s+\d{4}-\d\d-\d\d\W*' + _MONEY_END, 'Balance c/f'),
    (r'(?<!\S)(?:anfangssaldo|anfangsbestand|alter\s+(?:konto)?(?:saldo|stand))\W*' + _MONEY_END + '|(?<!\\S)anfangssaldo(?=.*endsaldo)', 'Opening balance'),
    (r'(?<!\S)(?:endsaldo|endbestand|neuer\s+(?:konto)?(?:saldo|stand))\W*' + _MONEY_END, 'Closing balance'),
    (r'^übertrag\b\W*' + _MONEY_END, 'Page total'),
    (r'^summe\s+eingänge\b' , 'Total deposits'), (r'^summe\s+ausgänge\b' , 'Total withdrawals'), (r'^summe\s+' , 'Total '))]
_ALONE = [(re.compile(a, re.I), b) for a, b in ((r'eingänge|gutschriften', 'Deposits'), (r'ausgänge|lastschriften', 'Withdrawals'), (r'gebühren', 'Fees'), (r'zinsen', 'Interest'), (r'(?:ihre\s+)?kreditkarten?-?abrechnung', 'Credit card statement'), (r'(?:business|corporate|commercial|purchasing|company)\s+card\s+(?:account\s+)?statement(?:\s+of\s+account)?', 'Credit card statement'))]
_PAGE_OF = re.compile(r'(?:page|seite|página|pagina)\s+(\d+)\s+(?:of|von|de|di)\s+(\d+)', re.I)
_MONTH_WORD = r'(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?'
_WHOLE_DATE = r'(?:\d{1,2}\s+%s\s+\d{4}|%s\s+\d{1,2},?\s+\d{4}|\d{1,2}[/.-]\d{1,2}[/.-]\d{4}|\d{4}-\d\d-\d\d)' % (_MONTH_WORD, _MONTH_WORD)
_DAY_ALONE = re.compile(r'(?:(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*,?\s+)?' + _WHOLE_DATE, re.I)
_LEAD_DATE = re.compile(r'\W*(?:\d{1,2}[/.-]\d{1,2}(?=[/.-]\d{2,4}\b|\s+[^\W\d_]|\s+\d{1,2}[/-]\d{1,2}\b|\s*$)|\d{4}-\d\d|\d{1,2}\s+%s\b|%s\s+\d{1,2}\b)' % (_MONTH_WORD, _MONTH_WORD), re.I)
_FIGURES = re.compile(r'((?:(?!\S*\d[.,]\d\d)\S+\s+){0,3}?)((?:[-–−+(]?\s?[$€£₹]?[-–−]?(?:\d{1,3}(?:[., ]\d{3})+|\d+)[.,]\d\d\)?[-–−]?(?:\s?(?:CR|DR))?(?:\s+|$)){1,2})')
_FIELD_MONEY = r'[-–−+(]?\s?(?:[$€£₹]|(?:EUR|USD|GBP|CAD|AUD|INR)\s)?\s?[-–−]?(?:\d{1,3}(?:[., ]\d{3})+|\d+)[.,]\d\d\)?(?:\s?(?:CR|DR))?(?!\S)'
_FIELD_NAME = r'amount\s+owed|montant\s+dû|amount|montant|betrag|débit|debit|crédit|credit|paid\s+(?:out|in)|money\s+(?:out|in)|withdrawal|deposit|soll|haben|balance|solde|saldo'
_FIELD = re.compile(r'(?<!\S)(%s):?(?:\s+(%s))?(?=\s|$)' % (_FIELD_NAME, _FIELD_MONEY), re.I)
_FIELDS = re.compile(r'(?:(?:%s):?(?:\s+%s)?(?:\s+|$))+' % (_FIELD_NAME, _FIELD_MONEY), re.I)
_FIELD_DATE = re.compile(r'(?:(?:date|datum|fecha|data):?\s+)?(%s)(?=\s|$)(?!\s+(?:to|through|bis|au|[-–—])\s)' % _WHOLE_DATE, re.I)
_FIELD_TEXT = re.compile(r'(?:description|details|particulars|narrative|libellé|verwendungszweck|text|payee)\s*:\s*(?=\S)', re.I)
_FIELD_ANY = re.compile(r'(?:amount|montant|betrag)$', re.I)
_FIELD_OUT = re.compile(r'(?:débit|debit|soll|withdrawal|(?:paid|money)\s+out)$', re.I)
_FIELD_IN = re.compile(r'(?:crédit|credit|haben|deposit|(?:paid|money)\s+in)$', re.I)
_DAY_LABEL = r'(?:daily|day\W?s?|end\s+of\s+day|closing|opening|ending|previous|new)\s+(?:closing|ending|end|balance|total)s?\b|balance\b|(?:sub\W?)?total\W*(?:[\d$€£₹]|(?:paid|money|for|in|out|debits?|credits?|deposits?|withdrawals?|payments?)\b)|carried\s+f|brought\s+f|page\s+\d'
_DAY_END = re.compile(r'(?:daily|day|day\W?s|end\s+of\s+day)\s+(?:closing|ending|end)(?:\s+balance)?\W*?\s([-–−]?[$€£₹]?\s?[-–−]?\d[\d., ]*[.,]\d\d)', re.I)
_OWED_COL = re.compile(r'(?<!\S)(?:amount|balance|total)\s+(?:owed|owing|outstanding)(?!\S)', re.I)
_COLWORD = re.compile(r'\b(date|description|details|particulars|transactions?|amounts?|debits?|credits?|charges|payments|purchases|paid|money|withdrawals?|deposits?|balance)\b', re.I)


_ROLE_FIRST = re.compile(r'\b(?:previous|prior|last|old|opening|begin(?:ning)?|start(?:ing)?|earlier|letzte[rnsm]?|alte[rnsm]?|vorige[rnsm]?|vorherige[rnsm]?|anfangs\w*|beginsaldo|vorig|oude?|ancien|précédent|initial|anterior|inicial|iniziale|precedente)\b', re.I)
_BALANCE_ON = re.compile(r'(?:your\s+|the\s+|account\s+)?balance\s+(?:on|at|as\s+(?:of|at))\s+(?:%s|%s)' % (_WHOLE_DATE, r'\d{1,2}[/.-]\d{1,2}[/.-]\d{2}'), re.I)
_MONEYCOL = re.compile(r'(?:(?:payments?|money|funds|paid)\s+(?:out|in)|withdrawn|deposited|subtractions|additions|value|(?:transaction\s+)?amounts?(?:\s+in\s+[A-Z]{3})?|debits?|credits?|withdrawals?|deposits?|charges|(?:your\s+)?payments(?:\s*(?:and|&|/)\s*(?:other\s+)?credits)?|(?:new\s+)?(?:purchases|charges)(?:\s*(?:and|&|/)\s*(?:fees|charges|debits))?|(?:running\s+|ledger\s+|closing\s+)?balance)(?:\s*\((?:[$€£₹]|[A-Z]{3})\))?', re.I)
_SAYSWHAT = re.compile(r'(?:transactions?\s+)?(?:descriptions?|details)|particulars|narrative|narration|transactions?|merchant|memo|remarks', re.I)
_ROLE_BALANCE = re.compile(r'balance|saldo|solde|(?:konto|begin|end|eind)stand|\btotal\b|\bposition\b|\bow(?:e|ed|ing)\b', re.I)
_ROLE_LAST = re.compile(r'\b(?:new|closing|ending|end|current|present|final|neue[rnsm]?|end(?:saldo|bestand|stand)|eind(?:saldo|stand)?|nieuwe?|nouveau|actuel|nuevo|nuovo|finale|now|this\s+(?:month|statement|period|time)|total\s+(?:account\s+)?(?:balance|saldo|solde))\b', re.I)
_ROLE_NEITHER = re.compile(r'\b(?:payments?|purchases?|charges?|fees?|interest|credits?|debits?|withdrawals?|deposits?|advances?|limit|available|minimum|due|past|overdue|rewards?|points|cash|average|refunds?|returns?|transactions?|spen\w+|zahlung\w*|umsätze|gebühren|zinsen|limiet|betaling\w*|pagos?|límite|paiements?|achats?|year|ytd|loan|page)\b', re.I)
_ROLE_KNOWN = re.compile(r'\b(?:opening|beginning|previous|starting|closing|ending|new)\s+(?:balance|bal)\b|\b(?:anfangs|end)saldo\b|\bneuer\s+kontostand\b|\balter\s+kontostand\b|\bsaldo\s+(?:anterior|inicial|iniziale|precedente|final|finale)\b|\b(?:ancien|nouveau)\s+solde\b|\bsolde\s+(?:pr[ée]c[ée]dent|initial|final)', re.I)
_ONE_MONEY = r'(?<!\S)([-–−+(]?\s?(?:[$€£₹]|(?:EUR|USD|GBP|CAD|AUD|NZD|INR|CHF)\s)?\s?[-–−+]?)(\d{1,3}(?:[.,]\d{3})+|\d+)[.,](\d\d)(\)?[-–−+]?)(?:\s?(CR|DR)\b)?(?:\s?(?:€|EUR|USD|GBP|CAD|AUD|NZD|INR|CHF)(?!\S))?(?!\S)'
_ROW_DATE = re.compile(r'\W*(?:(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?,?\s+)?(?:\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?(?!\S)|\d{4}-\d\d-\d\d|\d{1,2}[\s.-]?\s*%s(?!\w)|%s\s+\d{1,2}(?!\d))' % (_MONTH_WORD, _MONTH_WORD), re.I)


def _cents(m):
    v = int(re.sub(r'\D', '', m[2]) + m[3])
    return -v if re.search('[-–−(]', m[1] + m[4]) or m[5] and m[5].upper() == 'CR' else v


_WEEKDAY = re.compile(r'(?:mon|tues?|wed|thur?s?|fri|sat|sun)(?:day|nesday|sday|rsday|urday)?[.,]?', re.I)
_AMOUNT_IN = re.compile(r'(?<!\S)(?:betrag|umsatz|importe|importo|montant|bedrag|amounts?|value)\s+(?:in|en)(?=\s+\W?(?:[$€£₹]|(?:EUR|USD|GBP|CAD|AUD|NZD|INR|CHF)\b))', re.I)
_MADE_DE = re.compile(r'(?<!\S)(?:beleg|umsatz|kauf|einkaufs|transaktions)datum(?!\S)', re.I)
_POST_DE = re.compile(r'(?<!\S)(?:buchungs(?:datum|tag)|wertstellung|valuta)(?!\S)', re.I)


_BONUS_HEAD = re.compile(r'(?:daily\s+cash|cash\s?back|rewards?(?:\s+earned)?|points(?:\s+earned)?|miles(?:\s+earned)?)$', re.I)
_WAY_HEAD = re.compile(r'(?:af\s?/\s?bij|bij\s?/\s?af)$', re.I)


def _side_columns(pages):
    """A column that is no part of the payment: 'Daily Cash' with '1% $1.85' goes, and 'Af' or 'Bij' under 'Af/Bij' becomes DR or CR behind the amount. Only under such a heading, and only where an amount follows. -> {id of a word: words in its place}"""
    out, head = {}, None
    for l in (l for ls in pages for l in ls):
        t = ' '.join(w.t for w in l)
        if not re.search(r'\d', t) and len(set(x.lower() for x in re.findall(r'\b(date|datum|description|omschrijving|merchant|details|transaction|amount|bedrag|saldo|balance)\b', t, re.I))) >= 2:
            head = next(((l[a].x0, l[z - 1].x1, 'way' if way else 'bonus') for a in range(1, len(l)) for z in range(min(len(l), a + 2), a, -1)
                         for name in [' '.join(w.t for w in l[a:z])] for way in [_WAY_HEAD.match(name)] if way or _BONUS_HEAD.match(name)), None)
            continue
        if not head or not _ROW_DATE.match(t):
            continue
        x0, x1, kind = head
        money = [k for k, w in enumerate(l) if re.fullmatch(r'[-–−+(]?[$€£₹]?[-–−+]?\d[\d.,]*[.,]\d\d[)]?[-–−+]?', w.t)]
        if kind == 'way':
            k = next((k for k, w in enumerate(l) if re.fullmatch(r'af|bij', w.t, re.I) and abs(w.x0 - x0) < 4 or re.fullmatch(r'af|bij', w.t, re.I) and abs(w.x1 - x1) < 4), None)
            n = next((n for n in money if k is not None and n > k), None)
            if n is not None:
                w = l[n]
                out[id(l[k])] = []
                out[id(w)] = [w, type(w)(w.x1 + 1, w.y0, w.x1 + 8, w.y1, 'DR' if l[k].t.lower() == 'af' else 'CR')]
        else:
            k = next((k for k, w in enumerate(l) if k in money + [i for i, v in enumerate(l) if re.fullmatch(r'\+?\d[\d,]*', v.t)] and (abs(w.x1 - x1) < 4 or abs(w.x0 - x0) < 4) and any(n > k for n in money)), None)
            if k is not None:
                out[id(l[k])] = []
                if re.fullmatch(r'\d+(?:\.\d+)?%', l[k - 1].t) and l[k].x0 - l[k - 1].x1 < l[k].y1 - l[k].y0:
                    out[id(l[k - 1])] = []
    return out


def _balances_by_sum(pages):
    """Two figures above the rows whose labels neither reader knows ('Beginsaldo', 'Total balance'): the opening and the closing balance when one of them is named like it AND the page's own figures lead from
    the first to the second to the cent. A wrong guess can't prove anything: the rows still have to add up between the two. -> [(line, 'Previous balance'), (line, 'New balance')], or []"""
    ls = [l for p in pages for l in p]
    texts = [' '.join(w.t for w in l) for l in ls]
    rows = [k for k, t in enumerate(texts) if _ROW_DATE.match(t) and re.search(_ONE_MONEY, t, re.I)]
    if len(rows) < 2:
        return []
    cells = _label_cells(ls[:rows[0]])
    tail = _label_cells(ls[rows[-1] + 1:rows[-1] + 7])
    tail = [c for c in tail if _ROLE_BALANCE.search(t := ' '.join(w.t for w in c[0])) and not _ROLE_NEITHER.search(t) and not _ROLE_FIRST.search(t)][:1]
    if tail and not any(_ROLE_LAST.search(t := ' '.join(w.t for w in c[0])) and not _ROLE_FIRST.search(t) and _ROLE_BALANCE.search(t) and not _ROLE_NEITHER.search(t) for c in cells):
        cells += tail       # the closing balance is printed under the last entry
    top = [(k, re.sub(r'\b(?<!minimum )(?<!min )(balance now|now|total (?:payment|amount|balance)|new (?:payment|amount|balance)) due\b', 'new balance', re.sub(r'^[-–—+=]\s*', '', ' '.join(w.t for w in own)), flags=re.I) + ' ', v)
           for k, (own, _, v) in enumerate(cells) if len(' '.join(w.t for w in own)) < 60]        # '= Total Payment Due'
    dated = [k for k, a, _ in top if _BALANCE_ON.fullmatch(a.strip())]
    if len(dated) == 2 and cells[dated[0]][0] != cells[dated[1]][0]:        # 'Balance on 1 May 2025' and 'Balance on 31 May 2025': the first is the earlier one when it is printed first
        top = [(k, 'opening balance ' if k == dated[0] else 'closing balance ' if k == dated[1] else a, v) for k, a, v in top]
    known = [len(_ROLE_KNOWN.findall(' '.join(w.t for w in cells[k][0]))) if k not in dated else 0 for k, _, _ in top]
    if len(top) < 2 or sum(known) > 1:
        return []
    got = [[_cents(m) for m in re.finditer(_ONE_MONEY, texts[k], re.I)] for k in rows]
    found, named = set(), set()
    worth = [(bool(_ROLE_FIRST.search(a)), bool(_ROLE_LAST.search(a))) for _, a, _ in top if _ROLE_BALANCE.search(a) and not _ROLE_NEITHER.search(a)]
    alone = len(worth) == 2 and (worth[0][0] or worth[1][1]) and not worth[1][0]      # only two figures are called a balance, and one says which it is
    for i, (ka, a, va) in enumerate(top):
        for j, (kb, b, vb) in enumerate(top):
            if i == j or _ROLE_NEITHER.search(a) or _ROLE_NEITHER.search(b) or _ROLE_LAST.search(a) and not _ROLE_FIRST.search(a) or _ROLE_FIRST.search(b):
                continue
            first, last = bool(_ROLE_FIRST.search(a)), bool(_ROLE_LAST.search(b))
            if not (first or last) or not (first and last) and j < i or sum(known) and not (known[i] or known[j]):
                continue
            between = [v for _, _, v in top[i + 1:j]] if 1 < j - i <= 9 else []
            sums = {va}
            for v in between:
                sums = {s + x for s in sums for x in (v, -v)}
            way, half = 'box' if between and vb in sums else None, False
            if not way and all(len(g) >= 2 for g in got):      # a running balance beside every row, oldest or newest first
                for gs in (got, got[::-1]):
                    was, fits = va, True
                    half = abs(gs[0][-1] - va) == abs(gs[0][-2]) or gs[-1][-1] == vb
                    for g in gs:
                        fits = fits and abs(g[-1] - was) == abs(g[-2]); was = g[-1]
                    if fits and was == vb:
                        way = 'chain'
                    if half:
                        break
            if not way and all(len(g) == 1 for g in got) and va != vb and vb - va in (s := sum(g[0] for g in got), -s):
                way = 'rows'
            if way:
                found.add((ka, kb, way))
            elif (first and last or half or alone) and _ROLE_BALANCE.search(a) and _ROLE_BALANCE.search(b):
                named.add((ka, kb, 'chain'))        # 'Beginsaldo' and 'Eindsaldo', but the figures don't lead there: a row is missing, and both readers have to see it
    found = found or named
    if len({f[:2] for f in found}) != 1:
        return []
    ka, kb, way = found.pop()
    debt = ' owed' if any(re.search(r'\bow(?:ed|e|ing)\b', w.t, re.I) for k in (ka, kb) for w in cells[k][0]) else ''        # 'Previous amount owed' is a debt, also beside a running balance
    return [(cells[k][0], w) for k, w in ((ka, 'Opening balance' if way == 'chain' and not debt else 'Previous balance' + debt), (kb, 'Closing balance' if way == 'chain' and not debt else 'New balance')) if k in dated or not _ROLE_KNOWN.search(' '.join(w.t for w in cells[k][0]))]


def _parted(l):
    """The words of a line, cut where a gap is too wide for a space."""
    out = []
    for w in l:
        if out and w.x0 - out[-1][-1].x1 < 1.2 * (w.y1 - w.y0):
            out[-1].append(w)
        else:
            out.append([w])
    return out


def _label_cells(ls):
    """'Opening balance 100.00', two of these on one line, or a row of labels with their figures under them. -> [(words of the label, words of the figure, cents)]"""
    out, k = [], 0
    while k < len(ls):
        t, l = ' '.join(w.t for w in ls[k]), ls[k]
        ms = list(re.finditer(_ONE_MONEY, t, re.I))
        if ms and not t[ms[-1].end():].strip():
            at, own, a = 0, [], 0
            starts = []
            for w in l:
                starts.append(at); at += len(w.t) + 1
            for m in ms:
                own.append(([w for w, x in zip(l, starts) if a <= x < m.start()], [w for w, x in zip(l, starts) if m.start() <= x < m.end()], _cents(m))); a = m.end()
            if all(re.match(r'\W*[^\W\d_]{3}', ' '.join(w.t for w in o[0])) for o in own):
                out += own
        elif not ms and k + 1 < len(ls) and len(parts := _parted(l)) > 1:
            under = [(p, re.fullmatch(_ONE_MONEY, ' '.join(w.t for w in p), re.I)) for p in _parted(ls[k + 1])]
            if len(under) == len(parts) and all(m for _, m in under) and all(re.match(r'\W*[^\W\d_]{3}', ' '.join(w.t for w in a)) and a[0].x0 < b[-1].x1 and b[0].x0 < a[-1].x1 for a, (b, _) in zip(parts, under)):
                out += [(a, b, _cents(m)) for a, (b, m) in zip(parts, under)]; k += 1
        k += 1
    return out


def _label_table(ls, gone):
    """Labels in one row and their figures under them, above the first entry: two of them to a line, each beside its own figure."""
    out, texts = {}, [' '.join(w.t for w in l) for l in ls]
    first = next((k for k, t in enumerate(texts) if _ROW_DATE.match(t) and re.search(_ONE_MONEY, t, re.I)), 0)
    for k in range(first - 1):
        got = _label_cells(ls[k:k + 2])
        if len(got) < 2 or got[0][0][0].y0 == got[0][1][0].y0 or any(gone.get(id(w)) == [] for _, b, _ in got for w in b):
            continue
        y, step = ls[k][0].y0, (ls[k + 1][0].y1 - ls[k][0].y0) / len(got)
        for n, (a, b, _) in enumerate(got):
            name, at, row = [v for w in a for v in gone.get(id(w), [w])], min(w.x0 for w in ls[k]), []
            for m, w in enumerate(name + b):
                at += 24 if m == len(name) else 0
                row.append(type(w)(at, y + n * step, at + w.x1 - w.x0, y + (n + .8) * step, w.t)); at = row[-1].x1 + 2
            out.update((id(w), []) for w in a + b)
            out[id(a[0])] = row
    return out


def _column_names(l, t, legend=False):
    """The names of a table's columns that say the same as a known one: 'Payments out', 'Value', or whatever stands where the description goes. -> [(words, name)]"""
    parts = []
    for p in _parted(l):        # 'Paid in Running balance', too close together to be told apart by the gap
        say = lambda q: re.sub(r'(?<=\w)\s+[-–—]\s+(?=\w)', ' ', ' '.join(w.t for w in q)).strip(' :')        # 'Payments - out'
        cut = next((k for k in range(1, len(p)) if _MONEYCOL.fullmatch(say(p[:k])) and _MONEYCOL.fullmatch(say(p[k:]))), 0) if not _MONEYCOL.fullmatch(say(p)) else 0
        parts += [(q, say(q)) for q in ((p[:cut], p[cut:]) if cut else (p,))]
    if len(parts) < 3 or re.search(r'\d', t) or not re.match(r'(?:(?:trans(?:action)?|post(?:ing|ed)?|value|booking|entry)\.?\s*)?date\b|posted$', parts[0][1], re.I):
        return []
    out, money = [], [k for k, (_, x) in enumerate(parts) if k and _MONEYCOL.fullmatch(x)]
    if not money or money != list(range(money[0], len(parts))):
        return []
    if parts[0][1].lower() == 'posted':
        out.append((parts[0][0], 'Date'))
    for k in money:
        x = parts[k][1].lower()
        if re.fullmatch(r'(?:payments?|money|funds)\s+out|withdrawn|subtractions', x):
            out.append((parts[k][0], 'Withdrawals'))
        if re.fullmatch(r'(?:payments?|money|funds)\s+in|deposited|additions', x):
            out.append((parts[k][0], 'Deposits'))
        if x == 'value' and not any(re.match(r'amount|debit|credit|withdraw|deposit|paid|money|payment|charge', y[1], re.I) for y in parts):
            out.append((parts[k][0], 'Amount'))
    mine = {parts[k][1].lower(): parts[k][0] for k in money}
    if (p := [x for x in mine if re.fullmatch(r'(?:your\s+)?payments(?:\s*(?:and|&|/)\s*(?:other\s+)?credits)?', x)]) and (b := [x for x in mine if re.fullmatch(r'(?:new\s+)?(?:purchases|charges)(?:\s*(?:and|&|/)\s*(?:fees|charges|debits))?', x)]) and len(p) == len(b) == 1:
        out += [(mine[p[0]], 'Credits'), (mine[b[0]], 'Debits')]        # a card's own two columns
    if not legend and not any(re.match(r'ref|number|no\b|check|cheque', x, re.I) for _, x in parts):
        out += [(p, 'Ref') for p, x in parts[1:money[0]] if re.fullmatch(r'branch|(?:branch\s+|tran\w*\s+)?code', x, re.I)]
    free = [k for k in range(1, money[0]) if not re.search(r'date|\bref|number|\bno\b|check|cheque|\bcode\b|\btype\b|branch|categor|status|card', parts[k][1], re.I)]
    if len(free) == 1 and free[0] == money[0] - 1 and not _SAYSWHAT.fullmatch(parts[free[0]][1]):
        out.append((parts[free[0]][0], 'Description'))
    return out


def _plain_labels(pages):
    """Labels said another way, as the words both readers know: 'Previous amount owed' as 'Previous balance', '£ Paid out' as 'Paid out'.
    Only labels: a line with a date keeps its words. pages: the lines (lists of words) of each page. -> {id of a word: words in its place}"""
    out = _running_head(pages)
    for pi, ls in enumerate(pages):
        for l in ls:
            if len(l) == 1 and l[0].t == f'{pi + 1}/{len(pages)}' or len(l) == 1 and re.fullmatch(r'(\d{1,3})/(\d{1,3})', l[0].t) and l is ls[-1] and all(q and re.fullmatch(r'\d{1,3}/' + l[0].t.split('/')[1], ' '.join(w.t for w in q[-1])) for q in pages):
                out[id(l[0])] = [type(l[0])(l[0].x0, l[0].y0, l[0].x1, l[0].y1, 'Page ' + l[0].t.replace('/', ' of '))]      # '2/2' at the foot of the page is no day
    out.update(_field_rows(pages))
    out.update(_day_blocks(pages, out))
    out.update(_two_lines(pages, out))
    out.update({k: v for k, v in _side_columns(pages).items() if k not in out})
    for l, name in _balances_by_sum(pages):
        own = list(l)
        if own and not any(id(w) in out for w in own):
            out[id(own[0])] = [type(own[0])(own[0].x0, own[0].y0, own[-1].x1, own[0].y1, name)]
            out.update((id(w), []) for w in own[1:])
            line = next((x for ls in pages for x in ls if any(w is own[0] for w in x)), [])
            out.update((id(w), []) for w in line if name in ('New balance', 'Closing balance') and re.fullmatch(r'EUR|USD|GBP|CAD|AUD|NZD|INR|CHF', w.t) and own[-1].x1 <= w.x0 and len(line) == len(own) + 2)     # 'Balance this month USD 8,682.87' under the last entry
    for ls in pages[:1]:
        out.update(_label_table(ls, out))
    legend = any(len(l) > 2 and re.match(r'\W?\w{0,4}\W?\s*(?:=|:\s|means\b|(?:is|are|indicates?)\s)', ' '.join(w.t for w in l), re.I) for ls in pages for l in ls)      # '09 = not posted': the codes tell rows apart
    for l in (l for ls in pages for l in ls):
        if any(id(w) in out for w in l):
            continue
        t = ' '.join(w.t for w in l)
        at, n = [], 0
        for w in l:
            at.append((n, n + len(w.t))); n += len(w.t) + 1
        def put(a, z, new):
            own = [k for k, (x, y) in enumerate(at) if x < z and y > a]
            if own and not any(id(l[k]) in out for k in own):
                w = l[own[0]]
                out[id(w)] = [type(w)(w.x0, w.y0, l[own[-1]].x1, w.y1, new)]
                out.update((id(l[k]), []) for k in own[1:])
        if (f_ := re.search(r'\b(?:balance\s+(?:brought\s+)?forward|brought\s+forward|balance\s+b/f|(?:opening|starting|beginning|previous)\s+balance)(?!\w)', t, re.I)) and re.fullmatch(r'\W*(?:' + _ONE_MONEY + r')\W*', t[f_.end():], re.I) and (not t[:f_.start()].strip() or _ROW_DATE.match(t) and len(l) <= 7 and not re.search(r'[^\W\d_]{4}', t[:f_.start()])):
            if re.match(r'balance\s+forward', f_[0], re.I):
                put(*f_.span(), 'Balance brought forward')      # it says what the account held, however the line is printed
            page = next(ls for ls in pages if any(x is l for x in ls)); k = next(k for k, x in enumerate(page) if x is l) + 1; own = l[:next(k for k, (_, y) in enumerate(at) if y > f_.start())]
            nxt = page[k] if k < len(page) else []
            if own and len(nxt) > 1 and not any(id(w) in out for w in nxt) and nxt[0].x0 > own[-1].x1 + 5 and not _ROW_DATE.match(u := ' '.join(w.t for w in nxt)) and re.search(_ONE_MONEY + r'\W*$', u, re.I):
                out[id(nxt[0])] = [type(w)(w.x0, nxt[0].y0, w.x1, nxt[0].y1, w.t) for w in own] + [nxt[0]]        # the day is printed once: the entry under it is of the same day
        if not re.search(r'\d', t):
            for rx, new in _ALONE:
                if rx.fullmatch(t):
                    put(0, len(t), new)
            if (i_ := _AMOUNT_IN.search(t)) and len(_parted(l)) > 1:       # 'Betrag in EUR' is no column 'in' ('All amounts in CAD' is a sentence)
                put(*i_.span(), 'Amount')
            if (b := _MADE_DE.search(t)) and (p := _POST_DE.search(t)):       # the day of the purchase, and the day it was booked
                put(*b.span(), 'Transaction Date'); put(*p.span(), 'Posting Date')
            for own, new in _column_names(l, t, legend):
                if not any(id(w) in out for w in own):
                    out[id(own[0])] = [type(own[0])(own[0].x0, own[0].y0, own[-1].x1, own[0].y1, new)]
                    out.update((id(w), []) for w in own[1:])
            if len(set(x.lower() for x in _COLWORD.findall(t))) >= 2:
                for m in _OWED_COL.finditer(t):
                    put(m.start(), m.end(), 'Balance')
                named = [' '.join(v.t for v in l[k + 1:k + (3 if re.match('paid|money', l[k + 1].t, re.I) else 2)]).lower() for k, w in enumerate(l[:-1]) if re.fullmatch(r'\(?[$€£₹]\)?', w.t)]
                for k, w in enumerate(l[:-1] if len(set(named)) == len(named) > 1 else []):      # the sign printed before the name of its column (twice the same name: two lists side by side)
                    if re.fullmatch(r'\(?[$€£₹]\)?', w.t) and l[k + 1].t[:1].isalpha() and l[k + 1].x0 - w.x1 < 1.5 * (w.y1 - w.y0) and (not k or w.x0 - l[k - 1].x1 > l[k + 1].x0 - w.x1):
                        out[id(w)] = []
            continue
        if len(l) > 2 and _WEEKDAY.fullmatch(l[0].t) and l[1].x0 - l[0].x1 < 1.5 * (l[0].y1 - l[0].y0) and _ROW_DATE.match(t[len(l[0].t):]) and re.search(_ONE_MONEY, t, re.I):
            out[id(l[0])] = []      # 'Mon 3 Oct'
        for rx, new in _LABELS:
            for m in rx.finditer(t):
                a, z = m.span()
                while a < z and not t[a].isalpha():
                    a += 1
                while z > a and not t[z - 1].isalnum():
                    z -= 1
                put(a, z, new.strip())
    return out


def _running_head(pages):
    """The heading a statement prints on every page, balances included: from 'Page 2 of 3' on it says nothing new, and it is no second account."""
    out, first, last = {}, None, None
    for ls in pages:
        text = [' '.join(w.t for w in l) for l in ls]
        at = next((k for k, t in enumerate(text[:25]) if _PAGE_OF.fullmatch(t)), None)
        no = None if at is None else tuple(int(x) for x in _PAGE_OF.fullmatch(text[at]).groups())
        if no and no[0] == 1:
            first, last = text[:at], no
        elif no and last and no == (last[0] + 1, last[1]) and text[:at] == first:
            last = no
            out.update((id(w), []) for l, t in zip(ls[:at], text) if re.search(r'\d[.,]\d\d(?!\d)', t) for w in l)
        else:
            first = last = None
    return out


def _two_lines(pages, gone):
    """'02/02 ATM CASH' on one line and '3.75- 167.25 CR' on the next, all through the statement: the figures go up to their entry."""
    out, all_, two = {}, 0, []
    for ls in pages:
        text = [' '.join(w.t for w in l) for l in ls]
        for k, l in enumerate(ls):
            if any(id(w) in gone for w in l) or not _LEAD_DATE.match(text[k]) or _DAY_ALONE.fullmatch(text[k]):
                continue
            all_ += 1
            m = _FIGURES.fullmatch(text[k + 1]) if k + 1 < len(ls) and not re.search(r'\d[.,]\d\d(?!\d)', text[k]) and re.search(r'[^\W\d_]{2}', _LEAD_DATE.sub('', text[k])) else None
            if m and not _LEAD_DATE.match(text[k + 1]) and not any(id(w) in gone for w in ls[k + 1]) and not re.match(_DAY_LABEL, text[k + 1], re.I):
                two.append((ls, k, len(m[1].split())))
    if len(two) < 4 or len(two) < 0.8 * all_:
        return out
    right = max(w.x1 for ls, k, n in two for l in ls[k:k + 2] for w in l)
    for ls, k, n in two:
        row, more = ls[k], ls[k + 1]
        head = next((h for h in reversed(ls[:k]) if len(set(x.lower() for x in _COLWORD.findall(' '.join(w.t for w in h)))) >= 3 and not re.search(r'\d', ' '.join(w.t for w in h))), None)
        cols = [w.x1 for w in head if re.fullmatch(r'amount|balance|debits?|credits?', w.t, re.I)] if head else []
        figs, high = [], row[-1].y1 - row[-1].y0
        for w in more[n:]:
            if re.search(r'\d', w.t) or not figs:
                figs.append([w])
            else:
                figs[-1].append(w)          # 'CR' behind its figure
        need = row[-1].x1 + (more[n - 1].x1 - more[0].x0 + 0.4 * high * n if n else 0)
        room = cols[0] - (figs[0][-1].x1 - figs[0][0].x0) - 2 * high if len(cols) == len(figs) else 0
        text = next((w.x0 for w in row if re.search(r'[^\W\d_]{2}', w.t) and not re.fullmatch(_MONTH_WORD, w.t, re.I)), row[-1].x0)
        if room < text + 40:
            cols, room = [right + 200 + 100 * j for j in range(len(figs))], 1e9
        if need > room:             # a long description would run into the figures: closer together, in the same order
            tight = (room - text) / (need - text)
            row = [w if w.x0 < text else type(w)(text + (w.x0 - text) * tight, w.y0, text + (w.x1 - text) * tight, w.y1, w.t) for w in row]
            out.update((id(a), [b]) for a, b in zip(ls[k], row))
            more = [type(w)(more[0].x0 + (w.x0 - more[0].x0) * tight, w.y0, more[0].x0 + (w.x1 - more[0].x0) * tight, w.y1, w.t) for w in more[:n]] + more[n:]
        new, at = [row[-1]], row[-1].x1 + 0.3 * high
        for w in more[:n]:
            new.append(type(w)(at, row[-1].y0, at + w.x1 - w.x0, row[-1].y1, w.t)); at += w.x1 - w.x0 + 0.3 * high
        for x1, f in zip(cols, figs):
            d = x1 - f[0].x1        # the figure itself stands under its heading
            new += [type(w)(w.x0 + d, row[-1].y0, w.x1 + d, row[-1].y1, w.t) for w in f]
        out[id(ls[k][-1])] = new
        out.update((id(w), []) for w in ls[k + 1])
    return out


def _field_rows(pages):
    """Entries printed as a block of named fields, one block or two side by side: '29/04/2025 Rent' / 'Amount -60.78' /
    'Balance 146.43', or 'Date: 01/03/2024' / 'Details: Rent' / 'Debit: 78.19 Credit:' / 'Balance: 2,205.41'. Each becomes one row."""
    out, good, bad = {}, 0, 0
    starts = [l[k].x0 for ls in pages for l in ls for k in range(1, len(l)) if l[k].x0 - l[k - 1].x1 > 3 * (l[k].y1 - l[k].y0) and _FIELD_DATE.match(' '.join(w.t for w in l[k:]))]
    half = next((x for x in starts if sum(1 for y in starts if abs(x - y) < 3) > 2), 1e9) - 3
    for ls in pages:
        open_, base = {}, min((w.x0 for l in ls for w in l), default=0)
        right = max((w.x1 for l in ls for w in l), default=0)
        done = []
        for l in ls:
            for side, part in enumerate(([w for w in l if w.x0 < half], [w for w in l if w.x0 >= half])):
                t = ' '.join(w.t for w in part)
                if not part:
                    continue
                m = _FIELD_DATE.match(t)
                if m:
                    n = len(t[:m.end(1)].split()) - len(m[1].split())
                    k = len(m[1].split())
                    rec = open_[side] = {'date': part[n:n + k], 'text': part[n + k:], 'lines': [part], 'figs': [], 'bal': [], 'side': side, 'y': part[0]}
                    done.append(rec)
                    continue
                rec = open_.get(side)
                if not rec:
                    continue
                d = _FIELD_TEXT.match(t)
                if d and not rec['text']:
                    rec['text'] = part[len(d[0].split()):]; rec['lines'].append(part)
                    continue
                if not _FIELDS.fullmatch(t):
                    open_.pop(side)
                    continue
                for g in _FIELD.finditer(t):
                    if g[2]:
                        way = '' if _FIELD_ANY.match(g[1]) else '-' if _FIELD_OUT.match(g[1]) else '+' if _FIELD_IN.match(g[1]) else None
                        rec['bal' if way is None else 'figs'].append(('' if way is None else way) + g[2].replace(' ', ''))
                if side and len(rec['lines']) == 1:
                    rec['y'] = part[0]      # beside another one: a line lower, so that they stay two rows
                rec['lines'].append(part)
        for r in done:
            if len(r['lines']) == 1:
                bad += 1
            elif not re.search(r'[^\W\d_]{2}', ' '.join(w.t for w in r['text'])) or len(r['figs']) != 1 or len(r['bal']) > 1:
                bad += 5
            else:
                good += 1
                y, high, at, row = r['y'], r['y'].y1 - r['y'].y0, base, []
                for w in r['date'] + r['text']:
                    row.append(type(w)(at, y.y0, at + w.x1 - w.x0, y.y1, w.t)); at += w.x1 - w.x0 + 0.3 * high
                for x1, x in zip((right + 300, right + 400), r['figs'] + r['bal']):
                    row.append(type(y)(x1 - 0.5 * high * len(x), y.y0, x1, y.y1, x))
                out.update((id(w), []) for part in r['lines'] for w in part)
                out[id(y)] = row
    return out if good > 3 and bad * 10 <= good else {}


def _day_blocks(pages, gone):
    """A date alone on its line, the day's entries under it without one, and 'Daily closing: 1,234.56': each entry gets the
    day's date, and the last one the day's balance."""
    out, days = {}, 0
    for ls in pages:
        day, block, right = None, [], max((w.x1 for l in ls for w in l), default=0)
        for l in ls:
            t = ' '.join(w.t for w in l)
            if _DAY_ALONE.fullmatch(t):
                day, block = l, []
                continue
            if not day or any(id(w) in gone for w in l):
                continue
            end = _DAY_END.fullmatch(t)
            if end and block:
                days += 1
                for b in block:
                    w, step = b[0], (b[0].y1 - b[0].y0) * 6
                    wide = step / len(day)
                    out[id(w)] = [type(w)(w.x0 - 1.3 * step + k * wide, w.y0, w.x0 - 1.3 * step + (k + 0.9) * wide, w.y1, d.t) for k, d in enumerate(day)] + [w]
                w, n = block[-1][-1], (l[-1].x1 - l[-1].x0)
                out[id(w)] = [*out.get(id(w), [w]), type(w)(right + 30, w.y0, right + 30 + n, w.y1, end[1])]
                out.update((id(w), []) for w in (*l, *day))
                day = None
            elif re.fullmatch(r'(?=.*[^\W\d_]{2}).*\s[-–−+(]?\s?[$€£₹]?\s?[-–−+]?\d[\d., ]*[.,]\d\d\)?-?', t) and not _LEAD_DATE.match(t) and not re.match(_DAY_LABEL, t, re.I):
                block.append(l)
            else:
                day = None      # something else stands under the date: leave the page as it is printed
    return out if days > 1 else {}


def _spaced(lines, copy, groups=None, heads=None):
    """'1 235.00' is one amount: a statement can set its thousands apart with a space. Also '1,234·56', with a raised point, and '1,235 .25', a sum in two pieces.
    groups: what _groups found in all pages; heads: a list that the pages share, with the last headings. A number under a heading of its own ('Ref.') is no part of the amount beside it.
    -> ({id of a word: the word to put in its place, or None when it went into the one before it}, [amounts with a number right in front of them that may belong to them])"""
    out, open_, heads = {}, [], [] if heads is None else heads
    gap, mark = groups or _groups(lines)
    for ws in lines:
        for w in ws:
            m = _ODDSUM.fullmatch(w.t)
            if m and (m[3] in _DOTS or m[3] not in ',.' and re.search(r'[,.]', m[2]) or any(c in m[2] for c in _DOTS)):
                eu = m[3] == ','
                out[id(w)] = copy(w, m[1] + re.sub(r'\D', '.' if eu else ',', m[2]) + (',' if eu else '.') + m[4] + m[5], w.x1)
        t = ' '.join(w.t for w in ws)
        if len(ws) > 2 and not re.search(r'\d', t) and re.search(r'\b(amount|debit\w*|withdraw\w*|out|paid|balance|taken)\b', t, re.I):
            heads[:] = _headings(ws)
        k = 0
        while k < len(ws):
            h, n = max(ws[k].y1 - ws[k].y0, 1), 0
            if re.match(r'[-–−(+]*(?:[A-Z]{0,3}[$€£¥₹]|R)?[-–−(+]*\d', ws[k].t):
                s = ws[k].t
                for j in range(k + 1, min(k + 7, len(ws))):
                    far = ws[j].x0 - ws[j - 1].x1
                    if far > 3.2 * h or not re.match(r'[\d.,%s]' % _DOTS, ws[j].t):
                        break
                    s += ('_' if far > 0.8 * h else ' ') + ws[j].t
                    if m := _PIECES.fullmatch(s):
                        n, whole = j, m
            if not n:
                k += 1; continue
            before, last = ' '.join(x.t for x in ws[:k]), ws[n]
            free = not k or ws[k].x0 - ws[k - 1].x1 > 1.4 * h or re.fullmatch(r'[-–−(+$€£¥₹]+|[A-Z]{3}|R|Rs\.?|[A-Z]{1,2}\$', ws[k - 1].t) or re.search(r'\b(balance|bal|saldo|solde|forward|b/f|c/f)\W*$', before, re.I) or re.search(r'^\D', ws[k].t)
            over = [x for x in heads if x[0] - 6 < ws[k].x1 and ws[k].x0 < x[1] + 6]
            sep = whole['s'] or ''
            # A balance on its own line need not align with the table above it.
            balance_line = k and n == len(ws) - 1 and re.fullmatch(r'(?:opening|closing|beginning|ending)\s+balance\W*', before, re.I)
            if over and not balance_line and not any(_SUMCOL.search(x[2]) for x in over) and not re.search(r'^\D', ws[k].t):
                if not any(_NOSUM.match(x[2]) for x in over) and ws[k + 1].x0 - ws[k].x1 < 0.8 * h:
                    open_.append(last)
                k += 1; continue        # '102  235.00' under 'Ref.  Amount'
            blank, cents = sep in (' ', '_'), re.search(r'[ _]', whole[4])
            sure = free and (gap and not mark if blank else True) and not ('_' in sep and not gap) and not (cents and '_' in whole[4])
            tail = whole[4].strip(' _')
            if blank and mark and not gap:
                k += 1; continue        # this statement would have printed a comma
            if not sure and (not free and (blank or cents) or '_' in s and not blank and not cents):
                open_.append(last); k = n + 1; continue
            eu = tail == ','
            new = copy(ws[k], whole[1] + re.sub(r'\D+', '.' if eu else ',', whole[2]) + (',' if eu else '.') + whole[5] + (whole[6] or ''), last.x1)
            out[id(ws[k])] = new
            out.update((id(x), None) for x in ws[k + 1:n + 1])
            if not sure:
                open_.append(new)
            k = n + 1
    return out, open_


def _dates(ws):
    """Every date on a line: (first word, words, [(day, month)...], year or None, both orders possible)."""
    out, i = [], 0
    while i < len(ws):
        hit = None
        for n in (3, 2, 1):
            if i + n > len(ws):
                continue
            if n > 1 and any(ws[k + 1].x0 - ws[k].x1 > 1.6 * (ws[k].y1 - ws[k].y0) for k in range(i, i + n - 1)):
                continue
            t = re.sub(r'(?<=\w)[*†‡§]+$|^[*†‡§]+(?=\d)', '', ' '.join(w.t for w in ws[i:i + n]).strip(',;:()'))
            hit = _date(t, n)
            if hit and n == 1 and re.fullmatch(r'\d+\.\d+\.', ws[i].t) and i > 1 and not (out and out[-1][0] + out[-1][1] == i):
                hit = None      # '9.24.' in the middle of a line is an amount
            if hit and i and hit[1] is None and re.match(r'\W*(page|pages|pg|sheet|seite)\W*$', ws[i - 1].t, re.I):
                hit = None      # 'Page 02/25'
            if hit:
                out.append((i, n) + hit); i += n; break
        if not hit:
            i += 1
    return out


_MONTH_TOP = re.compile(r"""\W*(?:(?:month|period|year|for|of|the|in|transactions|activity|statement|entries|ending|ended)\W+){0,4}
    (?:(?P<y1>20\d\d)\W{0,3}(?P<m1>0[1-9]|1[0-2])|(?P<m2>0?[1-9]|1[0-2])\W{1,3}(?P<y2>20\d\d)|(?P<y3>20\d\d)\W{0,3}(?P<w3>[^\W\d_]{3,10})|(?P<w4>[^\W\d_]{3,10})(?:\W{0,3}(?P<y4>20\d\d)|\W{0,2}['’‘`-]\s?(?P<y5>\d\d))|(?P<y6>20\d\d))
    (?:\W+(?:transactions|activity|statement|entries|cont\w*))?(?:\W*[(\[]?\s*\d{1,4}\s+[^\W\d_]+\s*[)\]]?)?\W*""", re.I | re.X)


def _own_month(t):
    """'March 2025' and 'Statement for March 2025' name the statement's own month. 'Promo ends March 2025' and 'Next statement 03/2025' don't."""
    if _month_top(t, _MONTHS):
        return True
    return bool(re.search(r'\b(statement|period|activity|transactions|account)\b', t, re.I)) and not re.search(
        r'\b(next|previous|prior|last|due|pay(ment)?|expir\w*|valid|opened|since|until|promo\w*|offer|apr|rates?|fixed|matur\w*|print\w*|form|rev(ised)?|member)\b', t, re.I)



def _month_top(t, months):
    """'2024-01', "Jan '24", 'Year 2024 (3 items)' alone on a line: (month or None, year), else None."""
    m = _MONTH_TOP.fullmatch(t)
    if not m:
        return None
    g = m.groupdict()
    w = g['w3'] or g['w4']
    if w and w.lower() not in months:
        return None
    y = next(int(g[k]) for k in ('y1', 'y2', 'y3', 'y4', 'y5', 'y6') if g[k])
    return months[w.lower()] if w else int(g['m1'] or g['m2'] or 0) or None, y + 2000 * (y < 100)


def _date(t, n=1):
    m = _D2.match(t)
    if m:
        y, a, b = int(m[1]), int(m[2]), int(m[3])
        return ([(b, a)], y, False) if 1 <= a <= 12 and 1 <= b <= 31 else None
    m = _D1.match(t)
    if m:
        a, b, y = int(m[1]), int(m[3]), m[4]
        if m[2] == '.' and y is None and not t.endswith('.'):
            return None         # 12.50 is money
        o = [(d, mo) for d, mo in ((a, b), (b, a)) if 1 <= d <= 31 and 1 <= mo <= 12]
        return (o, _year(y), True) if o else None
    for rx, d, mo in ((_D3, 1, 2), (_D4, 2, 1)):
        m = rx.match(t)
        if m and m[mo].lower().strip('.') in _MONTHS and 1 <= int(m[d]) <= 31:
            y = m[3]
            if y and len(y) == 2 and n > 1 and not re.search(r"[-/,']\s*\d\d$", t):
                return None         # '03 Jan 24 HOUR FITNESS': the shorter date is read, and the number stays text
            return [(int(m[d]), _MONTHS[m[mo].lower().strip('.')])], _year(y), False
    return None


def _year(y):
    if not y or len(y) == 4:
        return int(y) if y else None
    return 2000 + int(y) if 2000 + int(y) <= dt.date.today().year + 1 else 1900 + int(y)


def _money(ws, page, li, y):
    """The amounts of a line, with the marks around them, and every way the digits can be read ('1 234,56')."""
    out = []
    for k, w in enumerate(ws):
        m = _NUM.match(w.t if re.match(r'[-–−(+]*[.,]\d\d\D*$', w.t) else w.t.strip(',;:.'))      # '.13' is thirteen cents
        if not m:
            continue
        t = _Tok()
        t.page, t.line, t.x0, t.x1, t.y, t.used, t.n = page, li, w.x0, w.x1, y, None, k
        d = re.sub(r'\D', '', m['n'])
        t.vals = {int(d)}
        h = w.y1 - w.y0
        j, whole = k - 1, m['n']
        while j >= 0 and re.fullmatch(r'[-–−(+$€£]*\d{1,3}', ws[j].t) and ws[j + 1].x0 - ws[j].x1 < 0.6 * h and re.match(r'\d{3}(\D|$)', whole):
            whole = re.sub(r'\D', '', ws[j].t) + whole
            t.vals.add(int(re.sub(r'\D', '', whole))); t.x0 = ws[j].x0; j -= 1
        pre = m['a'] + m['b'] + (ws[k - 1].t if k and re.fullmatch(r'[-–−(+$€£]+', ws[k - 1].t) and w.x0 - ws[k - 1].x1 < h else '')
        post = (m['c'] or '') + (ws[k + 1].t if k + 1 < len(ws) and re.fullmatch(r'[-–−)+]|CR|DR|OD|[CDHS]|Cr|Dr', ws[k + 1].t) and ws[k + 1].x0 - w.x1 < 1.5 * h else '')
        t.mark = 'CR' if re.search(r'CR|^C$|H$', post, re.I) else 'DR' if re.search(r'DR|OD|^D$|S$', post, re.I) else '-' if re.search(r'[-–−(]', pre) or re.search(r'[-–−)]', post) else '+' if '+' in pre + post else ''
        c = m['cur'] or (ws[k - 1].t if k and re.fullmatch(_CUR, ws[k - 1].t.strip('-(+'), re.I) and w.x0 - ws[k - 1].x1 < 2 * h else '') \
            or (ws[k + 1].t if k + 1 < len(ws) and re.fullmatch(r'USD|EUR|GBP|INR|CAD|AUD|NZD|CHF|SGD|ZAR|HKD', ws[k + 1].t) and ws[k + 1].x0 - w.x1 < 2 * h else '')
        t.cur = _CODE.get(c.strip('-(+').upper(), c.strip('-(+').upper()) if c else ''
        out.append(t)
    return out


def _norm(s):
    return re.findall(r'[^\W_]+', s.lower())


def _match(rows, toks, score):
    """Each row its own amount on the page: the pairing with the best score. Rows and amounts all have the same value."""
    n, k = len(rows), len(toks)
    if n * k > 4000:        # hundreds of equal amounts: in the order they are printed
        return {r: t for r, t in zip(rows, toks)}
    cost = [[-score(r, t) for t in toks] + [1000.0] * n for r in rows]
    m = k + n
    u, v, p, way = [0.0] * (n + 1), [0.0] * (m + 1), [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i; j0 = 0
        minv, seen = [float('inf')] * (m + 1), [False] * (m + 1)
        while True:
            seen[j0] = True
            i0, delta, j1 = p[j0], float('inf'), 0
            for j in range(1, m + 1):
                if not seen[j]:
                    c = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if c < minv[j]:
                        minv[j] = c; way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]; j1 = j
            for j in range(m + 1):
                if seen[j]:
                    u[p[j]] += delta; v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            p[j0] = p[way[j0]]; j0 = way[j0]
    return {rows[p[j] - 1]: toks[j - 1] for j in range(1, k + 1) if p[j]}


def _iso(s):
    try:
        return dt.date.fromisoformat(s)
    except (TypeError, ValueError):
        return None


class _Look:
    def __init__(self, pages, res, ocr_pages):
        self.res, self.sm, self.tx = res, res['summary'], res['transactions']
        self.ocr = set(ocr_pages)
        self.lines, self.toks, self.dates, self.year1st, self.spans, self.unsure = [], [], [], False, [], set()
        read, seen = [], []
        for pi, p in enumerate(pages):
            mark = max([w.y1 - w.y0 for w in p if re.match(r'\*(start|end)\*', w.t)] or [0])
            if 0 < mark < 3:
                p = [w for w in p if w.y1 - w.y0 > 1.3 * mark]     # invisible marks
            tiny = [w for w in p if w.y1 - w.y0 < 1.0]
            read.append(_lines([w for w in p if not (len(tiny) >= 10 and w.y1 - w.y0 < 1.0) and w.t != 'blank']))
        coded = any(re.search(r'\d\d[-–]\d\d[-–]\d\d(?!\d)', w.t) for p in pages for w in p)
        accounts = set()
        for ls in read if coded else ():
            new = _sort_codes([l['w'] for l in ls], lambda w, t: type(w)(w.x0, w.y0, w.x1, w.y1, t), seen, accounts)
            for l in ls if new else ():
                l['w'] = [new.get(id(w), w) for w in l['w']]; l['t'] = ' '.join(w.t for w in l['w'])
        new = _plain_labels([[l['w'] for l in ls] for ls in read])
        for l in (l for ls in read for l in ls) if new else ():
            l['w'] = [x for w in l['w'] for x in new.get(id(w), [w])]; l['t'] = ' '.join(w.t for w in l['w'])
        if new:
            read = [[l for l in ls if l['w']] for ls in read]
        groups = _groups([l['w'] for ls in read for l in ls])
        heads = []
        for pi, ls in enumerate(read):
            new, near_ = _spaced([l['w'] for l in ls], lambda w, t, x1: type(w)(w.x0, w.y0, x1, w.y1, t), groups, heads)
            for li, l in enumerate(ls):
                if any(id(w) in new for w in l['w']):
                    l['w'] = [x for w in l['w'] for x in [new.get(id(w), w)] if x]; l['t'] = ' '.join(w.t for w in l['w'])
                self.unsure |= {(pi, li, w.x1) for w in l['w'] if any(w is x for x in near_)}
            for l in ls:        # 'Date (YY/MM/DD)' above them: 26/03/30 is the 30th of March
                if re.search(r'\b(?:yy|y)\s?[/.\-]\s?mm?\s?[/.\-]\s?dd?\b', l['t'], re.I):
                    self.year1st = True
                elif _FORMAT.search(l['t']):
                    self.year1st = False
                elif self.year1st:
                    l['w'] = [w if not (m := re.fullmatch(r'(\d\d)([./-])(\d\d)\2(\d\d)', w.t)) or not 1 <= int(m[3]) <= 12 else type(w)(w.x0, w.y0, w.x1, w.y1, f'20{m[1]}-{m[3]}-{m[4]}') for w in l['w']]
                    l['t'] = ' '.join(w.t for w in l['w'])
            for l in ls:
                l['w'] = _whole_range(l['w'], _month_no); l['t'] = ' '.join(w.t for w in l['w'])
            self.lines.append(ls)
            self.dates.append([_dates(l['w']) for l in ls])
            for li, l in enumerate(ls):
                indate = {k for d in self.dates[pi][li] for k in range(d[0], d[0] + d[1])}
                self.toks += [t for t in _money(l['w'], pi, li, l['m']) if t.n not in indate]
        self.at = collections.defaultdict(list)
        for t in self.toks:
            self.at[t.page, t.line].append(t)
        self.doubts, self.facts = [], []
        self.card = self.sm.get('statementType') == 'credit card'

    def doubt(self, kind, text, rows=(), page=None, **more):
        # ask: comparing the row with the picture of the page can't answer it
        self.doubts.append({'kind': kind, 'text': text, 'rows': sorted(set(rows)), 'page': page, **more})

    def rows_of(self, pi):
        return [i for i, t in enumerate(self.tx) if t['page'] == pi + 1]

    # ---- where each row stands
    def place(self):
        tx, self.spot = self.tx, {}
        groups = collections.defaultdict(list)
        for i, t in enumerate(tx):
            if t.get('amount') is not None and t['page'] - 1 not in self.ocr:
                groups[t['page'] - 1, round(abs(t['amount']) * 100)].append(i)
        for (pi, v), rows in groups.items():
            toks = [t for t in self.toks if t.page == pi and v in t.vals]
            words = {id(t): self._near(t) for t in toks}
            when = {id(t): self._when(t) for t in toks}
            order = sorted(rows)
            def score(i, t):
                r, s = tx[i], 1.0
                d = _iso(r['date'])
                own = _norm(r['description'] or '')
                line, around = words[id(t)]
                if own:
                    s += 6.0 * sum(1 for w in own if w in line) / len(own) + 2.0 * sum(1 for w in own if w in around) / len(own)
                if d and any((d.day, d.month) in o for o, *_ in when[id(t)]):
                    s += 3.0
                if t.n < len(self.lines[pi][t.line]['w']) - 1 and r.get('balance') is not None and any(u is not t and u.x0 > t.x0 and round(abs(r['balance']) * 100) in u.vals for u in self.at[pi, t.line]):
                    s += 2.0        # its balance stands to the right of it
                if _BAL.search(self.lines[pi][t.line]['t']) and not own:
                    s -= 3.0
                return s - 0.001 * abs(order.index(i) - toks.index(t))
            for i, t in _match(rows, toks, score).items():
                self.spot[i] = t; t.used = i
        gone = [i for i, t in enumerate(tx) if t.get('amount') is not None and t['page'] - 1 not in self.ocr and i not in self.spot]
        near = [i for i, t in self.spot.items() if any((t.page, t.line) == u[:2] and abs(t.x1 - u[2]) < 1 for u in self.unsure)]
        if near:        # 'GATE 1 235.00'
            self.doubt('row', 'A number stands right in front of this amount. Check whether it belongs to the amount or to the text.', near, tx[near[0]]['page'])
        for i in gone:
            self.doubt('row', "We can't find this row's amount on the page.", [i], tx[i]['page'])
        none = [i for i, t in enumerate(tx) if t.get('amount') is None or not t.get('date')]
        for i in none:
            self.doubt('row', 'The amount of this row could not be read.' if tx[i].get('amount') is None else 'The date of this row could not be read.', [i], tx[i]['page'])

    def _near(self, t):
        ls = self.lines[t.page]
        return set(_norm(ls[t.line]['t'])), set(_norm(' '.join(l['t'] for l in ls[max(0, t.line - 2):t.line + 6])))

    def _when(self, t):
        """The dates that can belong to an amount, the likeliest first: the one its line (or its half of the line) starts with, then
        the one the row above starts with when the amount stands on a second line, then any other on the line, then the last one above."""
        ws, ds = self.lines[t.page][t.line]['w'], self.dates[t.page][t.line]
        give = lambda ds, ws: [(d[2], d[3], d[4], ws[d[0]].x0) for d in ds]
        before = max([u.n for u in self.at[t.page, t.line] if u.n < t.n] or [-1])
        starts = lambda ws, d, a: not any(re.search(r'[^\W\d_]{2}', w.t) for w in ws[a + 1:d[0]])
        left = [d for d in ds if d[0] < t.n]
        half = [d for d in left if d[0] > before]
        if half and starts(ws, half[0], before):
            return give(half, ws)
        if left and starts(ws, left[0], -1):
            return give(left, ws)
        # the row began on a line above
        for li in range(t.line - 1, max(-1, t.line - 5), -1):
            up, wu = self.dates[t.page][li], self.lines[t.page][li]['w']
            if self.at[t.page, li]:
                break
            if up and starts(wu, up[0], -1):
                return give(up, wu)
        if ds:
            return give(half or left or ds, ws)
        for pi in range(t.page, -1, -1):
            for li in range((t.line if pi == t.page else len(self.lines[pi])) - 1, -1, -1):
                up, wu = self.dates[pi][li], self.lines[pi][li]['w']
                if up and starts(wu, up[0], -1) and not (len(up) > 1 and re.fullmatch(r'to|bis|au|until|through|-|–', wu[min(len(wu) - 1, up[0][0] + up[0][1])].t, re.I)):
                    return give(up[:1], wu)
        if t.line + 1 < len(self.lines[t.page]) and self.dates[t.page][t.line + 1]:
            return give(self.dates[t.page][t.line + 1], self.lines[t.page][t.line + 1]['w'])
        return []

    @staticmethod
    def _day(d):
        for day, mon in d[2]:
            try:
                return dt.date(d[3], mon, day)
            except ValueError:
                pass

    # ---- dates
    def short_years(self, full):
        """26/03/16 is the 16th of March 2026 or the 26th of March 2016: with two digits for the year it has to show which end it stands at."""
        got = {}
        for i, tok in self.spot.items():
            m = next((m for w in self.lines[tok.page][tok.line]['w'][:3] for m in [re.fullmatch(r'(\d\d)[./-](\d\d)[./-](\d\d)', w.t)] if m), None)
            if m and self.tx[i].get('date'):
                got[i] = tuple(map(int, m.groups()))
        if not got or not all(1 <= b <= 12 and 1 <= c <= 31 for _, b, c in got.values()):
            return
        first, last = {a for a, _, _ in got.values()}, {c for _, _, c in got.values()}
        years = {int(y) % 100 for ls in self.lines for l in ls for y in re.findall(r'\b20(\d\d)\b', l['t'])}
        own = {_iso(self.tx[i]['date']).year % 100 for i in got}
        # read with the year behind although it looks like the other, or the other way round
        front = len(first) <= 2 and max(first) - min(first) <= 1 and (len(last) > 2 or min(first) > max(last) and min(first) >= 15)
        if own <= last and front and not (years and years & last and not years & first) or own <= first and not own <= last and not front:
            self.doubt('date', 'The year has two digits, and nothing shows whether it stands first or last in its date.', list(got), None, ask=True)

    def when(self):
        tx, both, bad, odd, orders = self.tx, {}, [], [], {}
        full = []
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                for d in self.dates[pi][li]:
                    if d[3]:
                        full.append((pi, li, d, l['t']))
        self.short_years(full)
        year_free, two, pairs, unnamed = False, 0, 0, []
        signs = collections.defaultdict(lambda: collections.defaultdict(list))      # 03/04/2026 or 03.04.2026
        # a table can print another date first ('Value date  Date', 'Posting date  Transaction date')
        says = [(pi, li, bool(_DAY2.match(l['t'].strip()))) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if not re.search(r'\d', l['t']) and (_DAY2.match(l['t'].strip()) or _DAY1.search(l['t']))]
        some = any(x for *_, x in says)
        for i, tok in self.spot.items():
            d = _iso(tx[i]['date'])
            if not d:
                continue
            later = next((x for pi, li, x in reversed(says) if (pi, li) < (tok.page, tok.line)), some)      # its own table's heading
            seen = self._when(tok)
            hit = [(o, y, num) for o, y, num, _ in seen if (d.day, d.month) in o and (y is None or y == d.year)]
            if not hit:
                bad.append(i); continue
            o, y, num = hit[0]
            ds = self.dates[tok.page][tok.line]
            if len(ds) > 1 and ds[0][0] <= 1 and ds[1][0] == ds[0][0] + ds[0][1]:
                head = next((x[:2] for x in reversed(self.heads) if x[:2] < (tok.page, tok.line)), None)
                named = max((x[:2] for x in says if x[:2] < (tok.page, tok.line)), default=None)
                if head and (named is None or named < head and not (named[0] == head[0] and head[1] - named[1] <= 2)):
                    unnamed.append((i, ds[0][2] != ds[1][2]))       # (its own table doesn't say which date is which)
            pairs += len(ds) > 1 and ds[0][0] <= 1 and ds[1][0] == ds[0][0] + ds[0][1]
            two += len(ds) > 1 and ds[0][0] <= 1 and ds[1][0] == ds[0][0] + ds[0][1] and ds[0][2] != ds[1][2]       # two date columns
            if later and len(seen) > 1 and not any((d.day, d.month) in c[0] for c in seen[:1]) and (d.day, d.month) in seen[1][0]:
                pass
            elif (o, y) != (seen[0][0], seen[0][1]) and seen[0][0] != o or later and len(seen) > 1 and (d.day, d.month) not in seen[1][0]:
                bad.append(i); continue         # a later date on the line than the first one
            year_free = year_free or all(h[1] is None for h in hit)
            if num and d.day != d.month:
                raw = o[0]          # (first number, second number) when both orders are possible, else the only one
                if len(o) == 2:
                    signs[tx[i].get('account')][_D1.match(self.lines[tok.page][tok.line]['w'][ds[0][0]].t.strip(',;:()'))[2] if ds and _D1.match(self.lines[tok.page][tok.line]['w'][ds[0][0]].t.strip(',;:()')) else ''].append(i)
                    way, said = 'day' if raw == (d.day, d.month) else 'month', self._format(tok, tx[i].get('account'))
                    if said and said != way:
                        odd.append(i)
                    elif not said:
                        acc = tx[i].get('account')
                        both.setdefault(acc, []).append(i)
                        orders.setdefault(acc, collections.Counter())[way] += 1
        # 'Date Posted   Description   Transaction Date': the day of the purchase stands further along, and the day of the posting was used
        for pi, li in [(pi, li) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if len(l['w']) > 2 and not re.search(r'\d', l['t']) and re.search(r'\bdate|\bpurchased\b', l['t'], re.I)] if tx else ():
            t_ = self.lines[pi][li]['t']
            a, b = re.search(r'\b(?:date\s+(?:posted|booked|processed)|(?<!trans )(?<!transaction )(?<!purchase )(?<!sale )(?<!trans\. )(?<!tran )date\b(?!\s+of)|(?:posted|booked|processed)\b(?!\s+(?:date|by))|(?:post(?:ing|ed)?|book(?:ing|ed)?|process(?:ing|ed)?|entry|settlement|value)\s+date)\b', t_, re.I), re.search(r'\b(?:(?:tran(?:s(?:action)?)?|trn|txn|purchase|sale)\.?\s+date|date\s+of\s+(?:transaction|purchase|sale)|purchased)\b', t_, re.I)
            if not a or not b or not re.search(r'\w', re.sub(r'\bdate\b', '', t_[min(a.end(), b.end()):max(a.start(), b.start())], flags=re.I)):
                continue
            col = [w for w in self.lines[pi][li]['w'] if w.t.lower() in b[0].lower().split()]
            col = [w for w in col if any(abs(w.x0 - v.x0) < 90 for v in col if v is not w)] or col
            apart_ = []
            for i, tok in self.spot.items():
                if (tok.page, tok.line) < (pi, li):
                    continue
                rows_ = {(t.page, t.line) for t in self.spot.values()}
                for li2, d in [(k, d) for k in (tok.line - 1, tok.line, tok.line + 1) if k == tok.line or k > li * (tok.page == pi) and k < len(self.lines[tok.page]) and (tok.page, k) not in rows_ and len(self.lines[tok.page][k]['w']) < 5 for d in self.dates[tok.page][k]]:
                    ws = self.lines[tok.page][li2]['w']
                    if any(ws[d[0]].x0 < w.x1 and ws[d[0] + d[1] - 1].x1 > w.x0 for w in col) and tx[i].get('date') and (_iso(tx[i]['date']).day, _iso(tx[i]['date']).month) not in d[2]:
                        apart_.append(i)
            if apart_ and not any(d['kind'] == 'date' and set(apart_) <= set(d['rows']) for d in self.doubts):
                self.doubt('date', 'Two dates are printed for these rows, in columns that stand apart. We used the one of the posting, not the one of the purchase.', apart_, None, ask=True)
        # '03/04/2025  04/03/2025': both dates of a row are read the same way round, and a purchase isn't booked before it is made
        turned_, far_ = [], []
        for i, tok in self.spot.items():
            ds, used = self.dates[tok.page][tok.line], _iso(tx[i].get('date'))
            h = next((h for h in reversed(self.heads) if h[:2] < (tok.page, tok.line)), None)
            if not h or not used or len(ds) != 2 or not re.search(r'\b(post\w*|book\w*|process\w*|settle\w*|clear\w*)\b', self.lines[h[0]][h[1]]['t'], re.I) or not re.search(r'\b(trans?\w*|trn|txn|purchase\w*|sale)\W+(date|day)\b|\bdate\s+of\s+(transaction|purchase|sale)\b|\bpurchased\b', self.lines[h[0]][h[1]]['t'], re.I):
                continue
            mine = [d for d in ds if (used.day, used.month) in d[2]]
            if not mine or not any(len(d[2]) == 2 for d in ds):
                continue
            way = self._format(tok, tx[i].get('account'))
            way = 0 if way == 'day' else 1 if way == 'month' else mine[0][2].index((used.day, used.month)) if len(mine[0][2]) == 2 else None
            if len(mine[0][2]) == 2 and mine[0][2][0] == mine[0][2][1] and used.day == used.month:
                # '05/05  05/07': the first says nothing about the order, so the other one stands for the day nearest to it
                far = lambda k: min([abs((dt.date(d[3] or used.year, d[2][k % len(d[2])][1], d[2][k % len(d[2])][0]) - used).days) for d in ds if d is not mine[0] and d[2][k % len(d[2])][1] <= 12] or [0])
                try:
                    way = min((0, 1), key=far)
                except ValueError:
                    pass
            if way is None:
                continue
            days = []
            for d in ds:
                o = d[2][way] if len(d[2]) == 2 else d[2][0]
                try:
                    days.append(dt.date(d[3] or used.year, o[1], o[0]))
                except ValueError:
                    pass
            if used not in days:
                turned_.append(i)
            hw = self.lines[h[0]][h[1]]['w']
            late = next((w.x0 for w in hw if re.match(r'\W*(post|book|process|settle|clear)', w.t, re.I)), None)
            if len(days) == 2 and late is not None:
                ws = self.lines[tok.page][tok.line]['w']
                k = min((0, 1), key=lambda k: abs(ws[ds[k][0]].x0 - late))
                gap = (days[k] - days[1 - k]).days
                if not (-3 <= gap <= 60) and not (d[3] is None and abs(gap) > 300):
                    far_.append(i)
                elif days[k] == used and days[1 - k] != used:
                    turned_.append(i)
        turned_ = [i for i in dict.fromkeys(turned_ + far_) if not any(d['kind'] == 'date' and i in d['rows'] and d.get('ask') for d in self.doubts)]
        if turned_:
            self.doubt('date', 'Two dates are printed for these rows, and they do not fit together the way we read them. Check which one is the day of the payment.', turned_, None, ask=True)
        # whatever the second column is called: a date of its own under its own heading, that isn't named after the booking
        late_, lines_n = [], collections.Counter((t.page, t.line) for t in self.spot.values())
        for i, tok in self.spot.items():
            ds, ws = self.dates[tok.page][tok.line], self.lines[tok.page][tok.line]['w']
            h = next((h for h in reversed(self.heads) if h[:2] < (tok.page, tok.line)), None)
            used = _iso(tx[i].get('date'))
            if not h or not used or len(ds) < 2 or ds[0][0] > 1 or lines_n[tok.page, tok.line] > 1:       # two checks side by side each have their own
                continue
            hw = self.lines[h[0]][h[1]]['w']
            def named_(d):
                ks = [k for k, w in enumerate(hw) if w.x0 < ws[d[0] + d[1] - 1].x1 + 2 and w.x1 > ws[d[0]].x0 - 2]
                while ks and ks[-1] + 1 < len(hw) and hw[ks[-1] + 1].x0 - hw[ks[-1]].x1 < 0.8 * (hw[ks[-1]].y1 - hw[ks[-1]].y0):
                    ks.append(ks[-1] + 1)
                while ks and ks[0] and hw[ks[0]].x0 - hw[ks[0] - 1].x1 < 0.8 * (hw[ks[0]].y1 - hw[ks[0]].y0):
                    ks.insert(0, ks[0] - 1)
                return ' '.join(hw[k].t for k in ks)
            first_ = named_(ds[0])
            if re.search(r'\b(tran\w*|trn|txn?|purchas\w*|sale|activity|made|bought|original)\b', first_, re.I) and not re.search(r'post|book|process|entry|value|settle', first_, re.I):
                continue
            for d in ds[1:]:
                over = named_(d)
                if over and (used.day, used.month) not in d[2] and re.search(r'\b(tran\w*|trn|txn?|purchas\w*|sale|bought|made|original)\b', over, re.I) and re.search(r'\b(date|dt|day|on)\b', over, re.I) and not re.search(r'post|book|process|entry|value|settle', over, re.I):
                    late_.append(i); break          # 'Date of Debit   Date of Purchase'
                if d[0] > ds[0][0] + ds[0][1] and over and (used.day, used.month) not in d[2] and not re.search(r'\b(post\w*|value|val|valuta|settle\w*|process\w*|entry|clear\w*|book\w*|due|effective|statement|descriptions?|details|particulars|narrati\w*|reference|ref|memo|payee|merchant|transactions?(?=\W*$)(?!\s+d))\b', re.sub(r'\b(tran\w*|purchas\w*|sale)\s+(date|dt)\b', 'made', over, flags=re.I), re.I):
                    late_.append(i); break
        if late_ and not any(d['kind'] == 'date' and set(late_) <= set(d['rows']) for d in self.doubts):
            self.doubt('date', 'A second date is printed for these rows, further along the line. We used the first one: check which one is the day of the payment.', late_, None, ask=True)
        # 'Transaction date: 14/03/2025' in the text of a row that goes by the day of the posting
        told_, rowat_ = [], {(t.page, t.line) for t in self.spot.values()}
        # what can stand between 'Transaction date' and the day: '& time', '(UK)', '16:09'
        plain_ = lambda x: re.sub(r'\b(?:mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?|sun)(?:day)?\b[.,]?', ' ', re.sub(r'[(\[][^()\[\]]*[)\]]', ' ', x), flags=re.I)      # '(DD/MM/YYYY)', '(UK time)', 'Friday,'
        soft_ = lambda x: re.sub(r'\b(?:and|time|timestamp|stamp|local|uk|us|gmt|utc|est|bst|pst|cst|edt|pdt|is|was|the|at|on|in)\b|\b\d{1,2}:\d\d(?::\d\d)?\s*(?:am|pm)?\b|[&/()|.–—-]', ' ', re.sub(r'\b(date|day)\s*(?:/|and|&)?\s*(time)?\s*(?:stamp)?\b', r'\1 ', re.sub(r'\btime\s*stamp\b', 'date', plain_(x), flags=re.I), flags=re.I), flags=re.I)
        made_ = re.compile(r'\b(trans(action)?|tran|trn|txn?|purchase|sale|original|payment)\W*(date|dt|day|time\w*)\b\W*(of\W*)?$|\b(date|day)\s+(of\s+)?(the\s+)?(purchased?|transact(ion|ed)|sale|payment)\W*$|\b(purchased|bought|made|transacted|card\s+used|used)\W*$', re.I)
        for i, tok in self.spot.items():
            used = _iso(tx[i].get('date'))
            if not used:
                continue
            ls, h = self.lines[tok.page], next((h for h in reversed(self.heads) if h[:2] < (tok.page, tok.line)), None)
            by_post = bool(h and re.search(r'\b(post\w*|book\w*|process\w*|value|valuta|entry|settle\w*|clear\w*|effective)\b', self.lines[h[0]][h[1]]['t'], re.I))
            at_ = [tok.line]
            if not (self.dates[tok.page][tok.line] and self.dates[tok.page][tok.line][0][0] <= 1):
                at_ += [k for k in range(tok.line - 1, max(-1, tok.line - 4), -1) if not any(self.at[tok.page, j] for j in range(k, tok.line))]
            for k in range(tok.line + 1, min(tok.line + 14, len(ls))):
                if (tok.page, k) not in rowat_ and not self.at[tok.page, k] and len(ls[k]['w']) < 13 and (made_.search(soft_(ls[k]['t'])) or self.dates[tok.page][k] and made_.search(soft_(' '.join(w.t for w in ls[k]['w'][:self.dates[tok.page][k][0][0]] or (ls[k - 1]['w'] if k - 1 > tok.line and len(ls[k - 1]['w']) < 8 else []))))):
                    at_.append(k); continue         # it says itself what it is, wherever it begins
                if (tok.page, k) in rowat_ or self.dates[tok.page][k] and self.dates[tok.page][k][0][0] == 0 or ls[k]['w'][0].x0 < ls[tok.line]['w'][0].x0 + (15 if tok.line == at_[-1] else -2):
                    break
                at_.append(k)
            for k in at_:
                for d in self.dates[tok.page][k]:
                    said = ' '.join(w.t for w in ls[k]['w'][max(0, d[0] - 9):d[0]])
                    if not re.search(r'[^\W\d_]', said) and k > tok.line and (tok.page, k - 1) not in rowat_:
                        said = ' '.join(w.t for w in ls[k - 1]['w'][-6:])       # the label stands above its day
                    # 04/03 is read the way the row's own date was read
                    opts = d[2]
                    if len(opts) == 2:
                        mine = next((e for e in self.dates[tok.page][tok.line] if (used.day, used.month) in e[2] and e[4]), None)
                        way = self._format(tok, tx[i].get('account')) or mine and ('day' if (used.day, used.month) == mine[2][0] and not (len(mine[2]) == 1 and used.month > 12) and (len(mine[2]) == 2 or used.day > 12 and self._number1(mine, ls[tok.line]) == used.day) else 'month')
                        opts = opts[:1] if way == 'day' else opts[1:] if way == 'month' else opts
                    if (used.day, used.month) in opts or not said:
                        continue
                    if made_.search(soft_(said)) or re.search(r'\b(trans(action)?|tran|trn|txn?|purchase|sale|original)\W*(date|dt)\W*(of\W*|on\W*|:\W*)?$|\b(date|day)\s+of\s+(the\s+)?(purchase|transaction|sale|payment)\W*$|\b(purchased|bought|made|card\s+used|used|txn|trans)\W*(on\W*)?$', said, re.I) \
                            or by_post and re.search(r'(^|\s)on\W*$', said, re.I) and any(0 < (used - dt.date(y, o[1], o[0])).days < 15 for o in opts for y in (used.year, used.year - 1) if o[0] < 29) \
                            or by_post and re.search(r'\b(trans(action)?|tran|trn|txn?|purchased?|sale|made|used|bought|authori[sz]ed|original|spent|occurred|paid|dated)\W*((date|dt|made|on|at|of)\W*){0,2}$', said, re.I):
                        told_.append(i)
        # the same below the row in any other way of writing it, or on the next page
        label_ = re.compile(r'\W*(?:(?:original|actual|card)\s+)?(?:(?:trans(?:action)?|tran|trn|txn?|purchased?|sale)\.?\s*(?:date|dt|day|made\s+on|on)\b|(?:date|day)\s+(?:of\s+)?(?:the\s+)?(?:purchased?|transact\w*|sale)\b|(?:purchase\s+|payment\s+)?made\s+(?:on|at)\b|(?:purchased|bought|transacted|card\s+used|used)\b(?:\s+on)?)\W*(?=.*\d)', re.I)
        order_ = sorted((t.page, t.line, i) for i, t in self.spot.items())
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                m = label_.match(l['t']) if l['w'] and (pi, li) not in rowat_ and not self.at[pi, li] and len(l['w']) < 13 else None
                up = [x for x in order_ if x[:2] < (pi, li)][-1:] if m else ()
                if not up or up[0][0] < pi - 1 or up[0][2] in told_:
                    continue
                tok, used = self.spot[up[0][2]], _iso(tx[up[0][2]].get('date'))
                h = next((h for h in reversed(self.heads) if h[:2] < (tok.page, tok.line)), None)
                if not used or not h or not re.search(r'\b(post\w*|book\w*|process\w*|value|valuta|entry|settle\w*|clear\w*|effective)\b', self.lines[h[0]][h[1]]['t'], re.I) or re.search(r'\b(trans?\w*|trn|txn|purchase\w*|sale)\W+(date|dt|day)\b|\bdate\s+of\s+(transaction|purchase|sale)\b', self.lines[h[0]][h[1]]['t'], re.I):
                    continue
                rest = re.sub(r'\b(the|of)\b|(?<=\d)(st|nd|rd|th)\b|(?<=\d)T\d\d:.*|,', ' ', plain_(l['t'][m.end():]), flags=re.I).split()
                got = [d for n in (3, 2, 1) for d in [_date(' '.join(rest[:n]), n)] if d]
                if not got or (used.day, used.month) not in got[0][0]:
                    told_.append(up[0][2])
        # further along such a line, behind a reference, or under its label
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                if (pi, li) in rowat_ or self.at[pi, li] or not self.dates[pi][li] or len(l['w']) > 14:
                    continue
                up = [x for x in order_ if x[:2] < (pi, li)][-1:]
                if not up or up[0][0] < pi - 1 or up[0][2] in told_ or up[0][0] == pi and li - up[0][1] > 6:
                    continue
                used = _iso(tx[up[0][2]].get('date'))
                for d in self.dates[pi][li]:
                    said = ' '.join(w.t for w in l['w'][max(0, d[0] - 9):d[0]])
                    if not re.search(r'[^\W\d_]', said) and li:
                        said = ' '.join(w.t for w in ls[li - 1]['w'][-6:])
                    if used and (used.day, used.month) not in d[2] and (made_.search(soft_(said)) or up[0][0] == pi - 1 and re.fullmatch(r'\W*(?:ref\w*\W+\w*\d\w*\W+)?on\W*', said, re.I)):
                        told_.append(up[0][2]); break
        if told_:
            self.doubt('date', 'The text of these rows names the day of the purchase, and another day stands in the date column. We used the date column.', told_, None, ask=True)
        # 'January 2024 transactions' above a row '14 Jan': the month's own heading says the year
        tops_ = {h[:2] for h in self.heads} | rowat_       # a line with a sum is a month's heading where the table or a row begins right below it
        heads_ = [(pi, li, _MONTHS[m[1].lower()], int(m[2])) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if (not self.at[pi, li] or any((pi, k) in tops_ for k in (li + 1, li + 2))) and (pi, li) not in rowat_ and not _COPY.search(l['t']) and not re.search(r'\b(due|pay(ment)?\s+by|next|print\w*)\b', l['t'], re.I) and len(l['w']) < 15
                  for m in [re.match(r'\W*(?:\w+\W+){0,12}?(%s)[a-z]*\.?,?\s+(20\d\d)\b(?!\s*(?:[-–—]|to\b)\s*(?:\d{1,2}(?:st|nd|rd|th)?\s+)?(?:%s|\d+[./-]\d|the\b|end\b|$))' % (('|'.join(sorted(_MONTHS, key=len, reverse=True)),) * 2), l['t'], re.I)] if m and m[1].lower() in _MONTHS]
        heads_ += [(pi, li, int(m[1]), int(m[2])) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if (pi, li) not in rowat_ and any((pi, k) in tops_ for k in (li + 1, li + 2)) and len(l['w']) < 15 for m in [re.match(r'\W*(?:[^\W\d_]+\W+){0,4}?(0?[1-9]|1[0-2])/(20\d\d)(?![\d/])', l['t'])] if m]
        heads_ += [(pi, li, *m) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if 0 < len(l['w']) < 9 and (pi, li) not in rowat_ and any((pi, k) in tops_ for k in (li + 1, li + 2)) for m in [_month_top(l['t'], _MONTHS)] if m]
        heads_.sort(key=lambda h: h[:2])
        # Carry only evidence from this account into the page's year correction.
        # Recompute it after edits, including when a row moves out of its printed month.
        for t in tx:
            t.pop('yearAnchor', None)
        off_, regions = [], {}
        for i, tok in self.spot.items():
            used = _iso(tx[i].get('date'))
            if used and heads_ and all(y is None for _, y, _, _ in self._when(tok)):
                acc = tx[i].get('account')
                if acc not in regions:
                    regions[acc] = self._region(acc)
                h = next((h for h in reversed(heads_) if h[:2] < (tok.page, tok.line) and regions[acc](*h[:2])), None)
                if h and h[2] in (None, used.month):
                    if h[3] != used.year:
                        off_.append((used, i))
                    elif h[2] and not tx[i].get('dayByHand'):
                        # only a line that is nothing but a month: not 'Promo ends March 2025', 'Card expires 03/2026' or 'Statement date 31 January 2025'
                        if _month_top(self.lines[h[0]][h[1]]['t'], _MONTHS):
                            tx[i]['yearAnchor'] = used.strftime('%Y-%m')
        if off_:
            self._ask_year('The heading above these rows names another year.', off_)
        # a date in a style that wasn't read ('Mar 8th', '8', '*03/08/2026') left its row on the date of the row above
        col = collections.defaultdict(list)
        for i, tok in self.spot.items():
            ds = self.dates[tok.page][tok.line]
            if ds and ds[0][0] == 0:
                col[tok.page].append(self.lines[tok.page][tok.line]['w'][0].x0)
        for i, tok in self.spot.items():
            ws, ds = self.lines[tok.page][tok.line]['w'], self.dates[tok.page][tok.line]
            if col[tok.page] and not (ds and ds[0][0] <= 1):
                # '04' above 'June', or '04 Jun' above '2025': a date over two lines
                x, ls = min(col[tok.page], key=lambda x: abs(ws[0].x0 - x)), self.lines[tok.page]
                part = lambda w: re.fullmatch(r'(\d{1,2}(st|nd|rd|th)?|%s|20\d\d)[a-z]{0,6}[./,-]?' % '|'.join(sorted(_MONTHS, key=len, reverse=True)), w.t, re.I) and abs(w.x0 - x) < 6
                bits = [k for k in range(max(0, tok.line - 2), min(len(ls), tok.line + 2)) if k <= tok.line and part(ls[k]['w'][0]) and not re.fullmatch(r'[^\W\d_]+ [^\W\d_]{3,}( .*)?', ' '.join(w.t for w in ls[k]['w'] if w.x0 < ls[k]['w'][0].x1 + 40)) and not (self.dates[tok.page][k] and self.dates[tok.page][k][0][0] == 0) or k > tok.line and len(ls[k]['w']) == 1 and part(ls[k]['w'][0])]
                if bits:
                    self.doubt('date', 'The date beside this row stands on two lines and could not be read.', [i], tx[i]['page']); continue
            if col[tok.page] and not (ds and ds[0][0] <= 1) and min(abs(ws[0].x0 - x) for x in col[tok.page]) < 12 and _LIKE_DATE.match(' '.join(w.t for w in ws[:min(4, tok.n)]) + ' '):
                self.doubt('date', 'The date printed beside this row could not be read: "%s"' % ' '.join(w.t for w in ws[:3])[:30], [i], tx[i]['page'])
        # days on lines of their own: the last one above a row is its day, however it is written ('Friday, 16 May 2025', '16th')
        names_ = '|'.join(sorted(_MONTHS, key=len, reverse=True))
        bit_ = re.compile(r'\W*(?:(?:mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?|sun)(?:day)?|(?:%s)[a-z]*|the|of|\d{1,2}(?:st|nd|rd|th)?|20\d\d|\d{1,4}[./-]\d{1,2}[./-]?(?:\d{1,4})?|\d{1,2}[-/]?(?:%s)[a-z]*[-/]?(?:\d{2,4})?)?\W*$' % (names_, names_), re.I)
        lone_ = lambda pi, k: not self.at[pi, k] and len(self.dates[pi][k]) < 2 and len(self.lines[pi][k]['w']) < 8 and re.search(r'\w', self.lines[pi][k]['t']) and all(bit_.match(w.t) for w in self.lines[pi][k]['w'])
        for i, tok in self.spot.items():
            used, ls = _iso(tx[i].get('date')), self.lines[tok.page]
            if not used or self.dates[tok.page][tok.line] and self.dates[tok.page][tok.line][0][0] <= 1:
                continue
            up = [k for k in range(tok.line - 1, -1, -1) if lone_(tok.page, k)]
            week = re.match(r'\W*(mon|tue|wed|thu|fri|sat|sun)', ls[up[0]]['t'], re.I) if up else None
            if not up or not any(self.dates[tok.page][k] for k in up) and (not week or 'mon tue wed thu fri sat sun'.split()[used.weekday()] == week[1].lower()) or any(self.dates[tok.page][k] and self.dates[tok.page][k][0][0] == 0 for k in range(up[0] + 1, tok.line)):
                continue
            ds = self.dates[tok.page][up[0]]
            if not any((used.day, used.month) in d[2] and d[3] in (None, used.year) for d in ds) and not any(i in d['rows'] for d in self.doubts if d['kind'] == 'date'):
                self.doubt('date', '"%s" stands above this row, and its date is another one.' % ls[up[0]]['t'][:40], [i], tx[i]['page'], ask=True)
        # an empty date means 'the same day' only where the statement never prints the same day twice in a row
        order, last, again, bare = sorted(self.spot, key=lambda i: (self.spot[i].page, self.spot[i].line, self.spot[i].x0)), None, 0, []
        for i in order:
            tok, own = self.spot[i], False
            for li in range(tok.line, max(-1, tok.line - 5), -1):
                if li < tok.line and self.at[tok.page, li]:
                    break
                if self.dates[tok.page][li] and self.dates[tok.page][li][0][0] <= 1:
                    own = True; break
            if not own and last is not None and tx[i].get('date') == tx[last].get('date') and self.spot[last].page == tok.page:
                ls = self.lines[tok.page]
                steps = [ls[k + 1]['m'] - ls[k]['m'] for k in range(self.spot[last].line, tok.line)]
                usual = sorted(ls[k + 1]['m'] - ls[k]['m'] for k in range(min(t.line for t in self.spot.values() if t.page == tok.page), tok.line)) or [0]
                bare.append((i, bool(steps) and max(steps) > max(18, 1.7 * usual[len(usual) // 2])))
            elif own and last is not None and tx[i].get('date') == tx[last].get('date'):
                again += 1
            last = i
        for i in [i for i, far in bare if far or again > len(bare)]:
            self.doubt('date', 'No date is printed beside this row. We used the date of the row above it.', [i], tx[i]['page'])
        for by in signs.values():
            by.pop('', None)
            for rows in sorted(by.values(), key=len)[:-1]:
                self.doubt('date', 'Its date is written in another style than the others, so the day and the month may stand the other way round.', rows, None if len({tx[i]['page'] for i in rows}) > 1 else tx[rows[0]]['page'])
        for i in bad:
            self.doubt('date', "This row's date isn't the one printed beside it.", [i], tx[i]['page'])
        for i in odd:
            self.doubt('date', 'The heading of its table says that the day and the month stand the other way round.', [i], tx[i]['page'])
        if two and pairs * 3 > len(self.spot) and not some and not any(_DAY1.search(l['t']) for ls in self.lines for l in ls if not re.search(r'\d', l['t'])):
            self.doubt('order', 'Two different dates are printed beside its rows, and nothing shows which one is the date of the transaction. We used the first.', [i for i in self.spot if tx[i].get('date')])
        elif any(x for _, x in unnamed) and says:
            self.doubt('order', 'Two different dates are printed beside these rows, and the heading of their table does not say which one is the date of the transaction. We used the first.', [i for i, _ in unnamed], self.tx[unnamed[0][0]]['page'])
        for acc, rows in both.items():
            # read the other way, 12/12 can fall in another year too: the answer sets every row of the account
            rows = sorted(set(rows) | {i for i in self.spot if tx[i].get('account') == acc and tx[i].get('dateOther') and tx[i]['dateOther'] != tx[i]['date']})
            if len(orders[acc]) > 1:
                self.doubt('order', 'Some dates were read with the day first and others with the month first.', rows, account=acc)
            elif not self._order_shown(next(iter(orders[acc])), full, acc if len(both) > 1 or isinstance(self.sm.get('accounts'), list) else None):
                self.doubt('order', "Nothing on this statement shows whether its dates put the day or the month first.", rows, None, read=next(iter(orders[acc])), account=acc)
        rows = [(_iso(t['date']), i) for i, t in enumerate(tx) if _iso(t.get('date')) and t['page'] - 1 not in self.ocr]
        if rows:
            accs = {tx[i].get('account') for _, i in rows if i in self.spot}
            if isinstance(self.sm.get('accounts'), list) and self.sm.get('sectionKind') != 'periods' and len(accs) > 1 and all(i in self.spot for _, i in rows):
                for acc in sorted(accs, key=str):       # the years that stand with one account say little about another
                    inside, own = self._region(acc), [x for x in rows if tx[x[1]].get('account') == acc]
                    named = any(inside(*f[:2]) and not _COPY.search(f[3]) for f in full) or any(m[1].lower() in _MONTHS for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if inside(pi, li) and not self.at[pi, li] and not _COPY.search(l['t']) for m in re.finditer(r'\b([^\W\d_]{3,10})\.?,?\s+20\d\d\b', l['t']))
                    self._years(own, [f for f in full if inside(*f[:2])] if named else full, year_free, inside if named else None)
            else:
                self._years(rows, full, year_free)
            self._years_apart(full)
            # no row without a year of its own can lie after the end that the statement prints
            ends_ = [dt.date(d[3], d[2][0][1], d[2][0][0]) for pi, li, d, t in full if len(d[2]) == 1 and d[3] and not self.at[pi, li] and not _COPY.search(t) and re.search(r'\b(ending|ended|ends|as\s+(at|of)|statement(\s+(date|to|of))?|closing\s+date|to|until|through)\W*$', ' '.join(w.t for w in self.lines[pi][li]['w'][max(0, d[0] - 4):d[0]]), re.I)
                     and not re.search(r'\b(due|next|pay(ment)?\s+by|expir\w*|valid|printed|issued)\b', t, re.I)
                     and not re.search(r'\b(prior|previous|preceding|last)\s+statement\b', t, re.I)]
            last_ = max([b for _, b in self.spans] + ends_, default=None)
            # ('31 Mar' in a statement from 1 April 2024 to 31 March 2025 is the last day, not the one before the first)
            held_ = lambda d: any(a <= d <= b for a, b in self.spans)
            next_ = lambda d: any(held_(d + dt.timedelta(n)) for n in (365, 366, -365, -366))
            if last_:
                over_ = [(_iso(tx[i]['date']), i) for i, t in self.spot.items() if _iso(tx[i].get('date')) and (_iso(tx[i]['date']) > last_ + dt.timedelta(5) or not held_(_iso(tx[i]['date'])) and next_(_iso(tx[i]['date']))) and self._when(t) and all(y is None for _, y, _, _ in self._when(t))]
                over_ = [x for x in over_ if not any(d['kind'] == 'year' and x[1] in d['rows'] for d in self.doubts)]
                if over_:
                    self._ask_year(f'These rows print no year, and the one we used puts them outside the time that the statement covers (it ends on {last_.isoformat()}).', over_)
            # rows without a year that jump by more than half a year: another year stands closer
            asked = {i for d in self.doubts if d['kind'] == 'year' for i in d['rows']}
            by = {}
            for i in sorted((i for i, t in self.spot.items() if i not in asked and _iso(tx[i].get('date')) and self._when(t) and all(y is None for _, y, _, _ in self._when(t))), key=lambda i: (self.spot[i].page, self.spot[i].line)):
                by.setdefault(tx[i].get('account'), []).append((_iso(tx[i]['date']), i))
            for own in by.values():
                # a printed period with years that holds them all leaves one year for each
                if any(a <= min(own)[0] and max(own)[0] <= b and (b - a).days <= 366 for a, b in self.spans):
                    continue
                # (or one period for each part, and none that would hold it a year earlier or later)
                def held(d):
                    fits = {k for k in (-1, 0, 1) for a, b in self.spans if (b - a).days < 100 and a <= d + dt.timedelta(round(365.25 * k)) <= b}
                    return fits == {0}
                if any(abs((b[0] - a[0]).days) > 184 and not (held(a[0]) and held(b[0])) for a, b in zip(own, own[1:])):
                    self._ask_year('The rows print no year, and their dates jump by more than half a year.', own)

    @staticmethod
    def _number1(d, l):
        """The first number of a printed date."""
        m = re.search(r'\d+', ' '.join(w.t for w in l['w'][d[0]:d[0] + d[1]]))
        return int(m[0]) if m else None

    def _years_apart(self, full):
        """An account whose rows have no year, beside one that prints them: the other one's rows don't show its year unless they stand close."""
        if not isinstance(self.sm.get('accounts'), list):
            return
        lines = {(t.page, t.line) for t in self.spot.values()}
        for a in self.sm['accounts']:
            acc = a.get('account')
            mine = [i for i, t in self.spot.items() if self.tx[i].get('account') == acc and _iso(self.tx[i].get('date')) and self._when(t)]
            if any(d['kind'] == 'year' and (d.get('account') in (None, acc) or set(mine) & set(d['rows'])) for d in self.doubts):
                continue        # asked already; a question about another account's year says nothing about this one
            if not mine or any(y is not None for i in mine for _, y, _, _ in self._when(self.spot[i])):
                continue
            inside = self._region(acc)
            if any(((pi, li) not in lines) and (inside(pi, li) or (pi, li) < min(lines)) for pi, li, _, _ in full) or any(re.search(r'\b20\d\d\b', l['t']) and not _COPY.search(l['t']) and not self.at[pi, li] for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if (pi, li) not in lines and (inside(pi, li) or (pi, li) < min(lines))):
                continue
            days = [_iso(self.tx[i]['date']) for i in mine]
            near = [_iso(self.tx[i]['date']) for i, t in self.spot.items() if i not in mine and _iso(self.tx[i].get('date')) and any(y is not None for _, y, _, _ in self._when(t))]
            if near and not (min(near) - dt.timedelta(31) <= min(days) and max(days) <= max(near) + dt.timedelta(31) and min(near + days).year == max(near + days).year):
                first = min(mine, key=lambda i: (self.spot[i].page, self.spot[i].line))
                y = _iso(self.tx[first]['date']).year
                self.doubt('year', f'No year is printed with this account. We used {y}.', mine, None, year=y, last=max(days).year, account=acc, reason='account')

    def _format(self, tok, acc=None):
        """'Date (DD/MM/YYYY)' above the row, printed with its own account: 'day' or 'month', else None."""
        if not hasattr(self, 'zones'):
            self.zones = {}
        if acc not in self.zones:
            self.zones[acc] = self._region(acc) if acc is not None and isinstance(self.sm.get('accounts'), list) and self.sm.get('sectionKind') != 'periods' else lambda pi, li: True
        for pi in range(tok.page, -1, -1):
            for li in range((tok.line if pi == tok.page else len(self.lines[pi])) - 1, -1, -1):
                if not self.zones[acc](pi, li):
                    return None
                got = {'day' if m[0][0] in 'dD' else 'month' for m in _FORMAT.finditer(self.lines[pi][li]['t'])}
                if got:
                    return got.pop() if len(got) == 1 else None
        return None

    def _region(self, acc):
        """The lines of one account: from under the last row of the account before it to its own last row."""
        at = collections.defaultdict(list)
        for i, t in self.spot.items():
            at[self.tx[i].get('account')].append((t.page, t.line))
        end, before = max(at[acc]), [max(v) for a, v in at.items() if a != acc and max(v) < min(at[acc])]
        start = max(before, default=(-1, -1))
        return lambda pi, li: start < (pi, li) <= end or start == (-1, -1) and (pi, li) <= end

    def _order_shown(self, way, full, acc=None):
        """acc: only what is printed with this account counts. Two statements bound in one file can write their dates differently."""
        inside = self._region(acc) if acc is not None else lambda pi, li: True
        mine = [t for t in self.tx if acc is None or t.get('account') == acc]
        full = [f for f in full if inside(f[0], f[1])]
        ends = set()
        k = 0 if way == 'day' else 1        # which number is the month's: the other must pass 12 somewhere
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                if not inside(pi, li):
                    continue
                row = bool(self.dates[pi][li]) and self.dates[pi][li][0][0] <= 1 and (bool(self.at[pi, li]) or self.dates[pi][li][0][0] == 0 and any(re.search(r'\d[.,]\d\d\b', w.t) for w in l['w'][1:]))
                if not row and (_COPY.search(l['t']) or not re.search(r'\b(statement|period|from|to|cycle|closing|opening|balance)\b|[-–]', l['t'], re.I)):
                    continue            # 'Card expiry 08/28' is a month and a year
                bare_ = not row and sum(1 for w in l['w'] if _D1.match(w.t.strip(',;:()'))) < 2       # 'Statement 01/25', 'Card valid to 02/28'
                own = [t for (p_, l_), t in ((k, self.at[k]) for k in [(pi, li)]) if t] and next((self.tx[i] for i, t in self.spot.items() if (t.page, t.line) == (pi, li)), None)
                lead = next((d[0] for d in self.dates[pi][li]), 0)      # the end of the dates the row starts with
                for d in self.dates[pi][li]:
                    lead = d[0] + d[1] if d[0] == lead else lead
                for n, w in enumerate(l['w']):
                    m = _D1.match(w.t.strip(',;:()'))
                    if m and (m[2] != '.' or m[4]) and (m[4] or not bare_):
                        a, b = int(m[1]), int(m[3])
                        if way == 'day' and a > 12 and b <= 12 or way == 'month' and b > 12 and a <= 12:
                            if row and n >= lead:
                                # in the text of a row it can be 'INSTALMENT 01/24': a purchase was made in the days before the row's own date
                                at, day, mon = _iso((own or {}).get('date')), (a if way == 'day' else b), (b if way == 'day' else a)
                                said = re.search(r'\b(on|purchase|authori[sz]ed|auth|date|dated|pos|made|trans\w*)\W*$', ' '.join(x.t for x in l['w'][:n]), re.I)
                                if not at or not said and not n == len(l['w']) - 2 or not any(0 <= (at - dt.date(y, mon, day)).days <= 10 for y in (at.year, at.year - 1) if day <= 28 or mon != 2):
                                    continue
                                if not said:
                                    # a number that ends a line can be 'LOAN 12/24' as well: one alone shows nothing
                                    if not re.search(r'\b(inst\w*|payment|pmt|pymt|part|no|nr|of|exp\w*|valid|thru|ref\w*|page|term|loan|rate|unit|lot|box|week|wk|size|qty|series|season|route|hwy)\W*$', ' '.join(x.t for x in l['w'][:n]), re.I):
                                        ends.add((a, b))
                                    if len(ends) < 2:
                                        continue
                            return True
        if self.sm.get('dateOrderUnsure'):
            return False
        # a month in words: the rows must fall in it, and only this way round
        named = {(o[0][1], y) for _, _, (_, _, o, y, num), t in full if not num and not _COPY.search(t)}
        if named:
            here = {(_iso(t['date']).month) for t in mine if _iso(t.get('date'))}
            months = {m for m, _ in named}
            near = months | {(m - 2) % 12 + 1 for m in months}
            other = {(_iso(t['date']).day) for t in mine if _iso(t.get('date'))}
            if here <= near and not other <= near:
                return True
        # a printed period in numbers that only makes sense one way
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                ds = [d for d in self.dates[pi][li] if d[4] and d[3] and len(d[2]) == 2]
                if len(ds) == 2 and not self.at[pi, li] and inside(pi, li):
                    ok = {}
                    for j, w in enumerate(('day', 'month')):
                        try:
                            a, b = (dt.date(d[3], d[2][j][1], d[2][j][0]) for d in ds)
                            rows = [_iso(t['date']) for t in mine if _iso(t.get('date'))]
                            turned = [dt.date(r.year, r.day, r.month) if w != way and r.day <= 12 else r for r in rows]
                            ok[w] = 20 <= (b - a).days <= 100 and all(a - dt.timedelta(6) <= r <= b + dt.timedelta(6) for r in turned)
                        except ValueError:
                            ok[w] = False
                    if ok[way] and not ok['month' if way == 'day' else 'day']:
                        return True
        return False

    def _told(self, lines):
        """The periods printed on one line, or as a start above an end ('From: 01/03/2024' over 'To: 31/03/2024')."""
        out = []
        for pi, ls in enumerate(lines):
            for li, l in enumerate(ls):
                if not l['w'] or self.at[pi, li] or _COPY.search(l['t']):
                    continue
                ds = [d for d in self.dates[pi][li] if d[3]]
                up = self.dates[pi][li]
                if len(up) == 2 and not up[0][3] and up[1][3]:
                    ds = [(*up[0][:3], up[1][3] - (up[0][2][0][::-1] > up[1][2][0][::-1]), *up[0][4:]), up[1]]
                if len(ds) == 1 and li + 1 < len(ls) and re.match(r'\W*(\w+\W+){0,3}(from|start\w*|begin\w*)\b', l['t'], re.I) and re.match(r'\W*(\w+\W+){0,3}(to|end\w*|through|thru|until)\b', ls[li + 1]['t'], re.I):
                    ds += [d for d in self.dates[pi][li + 1] if d[3]][:1]
                if len(ds) != 2:
                    continue
                for x in ds[0][2]:
                    for y in ds[1][2]:
                        try:
                            a, b = dt.date(ds[0][3], x[1], x[0]), dt.date(ds[1][3], y[1], y[0])
                        except ValueError:
                            continue
                        if 0 <= (b - a).days <= 400:
                            out.append((a, b))
        return out

    def _ask_year(self, text, rows):
        """One question for each account: the year of one says little about another that covers other months."""
        several = isinstance(self.sm.get('accounts'), list) and self.sm.get('sectionKind') != 'periods'
        by = {}
        for d, i in rows:
            if i in self.spot and any(y is not None for _, y, _, _ in self._when(self.spot[i])):
                continue
            by.setdefault(self.tx[i].get('account') if several else None, []).append((d, i))
        for acc, own in by.items():
            self.doubt('year', f'{text} We used {own[0][0].year}.', [i for _, i in own], None, reason=text, year=own[0][0].year, last=max(d.year for d, _ in own), **({'account': acc} if acc is not None else {}))

    def _years(self, rows, full, free, inside=None):
        lines_ = [[l if inside is None or inside(pi, li) else {**l, 't': '', 'w': []} for li, l in enumerate(ls)] for pi, ls in enumerate(self.lines)]
        ends, spans = [], []
        on = [t.page for t in self.spot.values()] if inside is None and self.spot else [self.tx[i]['page'] - 1 for _, i in rows]
        full = [x for x in full if min(on) - 1 <= x[0] <= max(on) + 1]      # not the dates of other papers bound in the same file
        for pi, li, d, text in full:
            if _COPY.search(text) and not re.search(r'\bperiod\b|\bstatement\s+(date|from|issued)\b', text, re.I):
                continue
            for day, mon in d[2]:
                try:
                    ends.append(dt.date(d[3], mon, day))
                except ValueError:
                    pass
        yrs = set() if ends else {int(y) for ls in lines_ for l in ls if not _COPY.search(l['t']) and _own_month(l['t']) and re.search(r'\b(statement|period|month|year|%s)\b' % '|'.join(m for m in _MONTHS if len(m) > 2), l['t'], re.I)
                                 for y in re.findall(r'(?<![\d.,/-])(20\d\d)(?![\d.,/-]\d)', l['t'])}
        if free and not ends and not yrs:
            self._ask_year('No year is printed on this statement.', rows)
            return
        if free and rows and not any(a - dt.timedelta(5) <= min(d for d, _ in rows) and max(d for d, _ in rows) <= b + dt.timedelta(5) and (b - a).days < 370 for a, b in self._told(lines_)):
            # nothing prints a period that holds them: every other date and year on the paper has to agree
            lo, hi, at = min(d for d, _ in rows), max(d for d, _ in rows), {(t.page, t.line) for t in self.spot.values()}
            other = [e for pi, li, d, text in full if (pi, li) not in at and not _COPY.search(text) and not re.search(r'\b(due|next|matur\w*|opened|since|member|expir\w*|valid|born|birth)\b', text, re.I) for e in [self._day(d)] if e and not (hi - dt.timedelta(200) <= e <= hi + dt.timedelta(200) or lo - dt.timedelta(60) <= e <= hi)]
            for pi, ls in enumerate(lines_):
                for li, l in enumerate(ls):
                    if (pi, li) in at or self.at[pi, li] or len(l['w']) > 7 or _COPY.search(l['t']) or self.dates[pi][li] or not re.search(r'\b(statement|period|year|fy|annual|yearly|for|activity|month|from|to|%s)\b|^\W*20\d\d\W*$' % '|'.join(m for m in _MONTHS if len(m) > 2), l['t'], re.I) or re.search(r'\b(due|next|matur\w*|opened|since|member|expir\w*|valid)\b', l['t'], re.I):
                        continue
                    ys = {int(y) for y in re.findall(r'(?<![\d.,/-])(20\d\d)(?![\d.,/-]\d|\d)', l['t'])}
                    if hi.month > 10 and re.search(r'\b(jan|feb)', l['t'], re.I):
                        ys -= {hi.year + 1}         # December's rows on 'January 2026 Statement'
                    if ys and not ys & {lo.year, hi.year}:
                        other.append(ys)
            if other:
                self._ask_year('The dates on this statement name different years.', rows)
                return
        # 'January 2026 Statement': the rows belong to that month, or to the weeks before it
        heads = [dt.date(int(m[2]) + _MONTHS[m[1].lower()] // 12, _MONTHS[m[1].lower()] % 12 + 1, 1) for ls in lines_ for l in ls if (yrs or re.search(r'\b(statement|activity|period)\b', l['t'], re.I) and not re.search(r'\b(next|previous|prior|last|due)\b', l['t'], re.I)) and len(l['w']) <= 7 and not _COPY.search(l['t'])
                 for m in re.finditer(r'\b([^\W\d_]{3,10})\.?,?\s+(20\d\d)\b', l['t']) if m[1].lower() in _MONTHS]
        # 'December 2024' as the title, over rows that were put in another year because of a date further down
        first = min(((t.page, t.line) for t in self.spot.values()), default=(0, 0))
        named = [dt.date(int(m[2]), _MONTHS[m[1].lower()], 15) for pi, ls in enumerate(lines_) for li, l in enumerate(ls) if (pi, li) < first
                 for m in [re.fullmatch(r'\W*(?:(?:statement|activity|account|transactions|for|of|month|ending)\W+)*([^\W\d_]{3,10})\.?,?\s+(?:\d{1,2},?\s+)?(20\d\d)(?:\W+(?:statement|activity))?\W*', l['t'], re.I)] if m and m[1].lower() in _MONTHS]
        if free and named and rows and not any(abs((d - m).days) <= 75 for d, _ in rows for m in named):
            self._ask_year('The month in the title and the dates on this statement name different years.', rows)
            return
        for pi, ls in enumerate(lines_):
            for li, l in enumerate(ls):
                if not l['w']:
                    continue
                ds = [d for d in self.dates[pi][li] if d[3]]
                both = self.dates[pi][li]
                if len(both) == 2 and not both[0][3] and both[1][3] and not self.at[pi, li] and all(re.fullmatch(r'[-–—]|to|through|thru|until', w.t, re.I) for w in l['w'][both[0][0] + both[0][1]:both[1][0]]):
                    # 'December 01 - December 31, 2024': the year stands once
                    ds = [(*both[0][:3], both[1][3] - any((ma, da) > (mb, db) for da, ma in both[0][2][:1] for db, mb in both[1][2][:1]), *both[0][4:]), both[1]]
                if len(ds) == 2 and (not self.at[pi, li] or re.search(r'\bperiod\b', l['t'], re.I)):
                    got = []
                    for da, ma in ds[0][2]:
                        for db, mb in ds[1][2]:
                            try:
                                got.append((dt.date(ds[0][3], ma, da), dt.date(ds[1][3], mb, db)))
                            except ValueError:
                                pass
                    got = [x for x in got if 5 <= (x[1] - x[0]).days <= 370]
                    if got:
                        spans.append(min(got, key=lambda x: x[1] - x[0]))      # 12/01/25 - 12/31/25 is December, not most of a year
        self.spans += spans
        # 24/06/26 under 'Statement Date: 2024-06-30': a year at the wrong end of the date is years away from the statement's own
        if not free:
            at, own = {(t.page, t.line) for t in self.spot.values()}, []
            for pi, li, d, text in full:
                if (pi, li) in at or _COPY.search(text) or not re.search(r'\b(statement|period|closing|ending|as\s+of)\b', text, re.I) or re.search(r'\b(payment|due|next|matur\w*)\b', text, re.I):
                    continue
                for day, mon in d[2]:
                    try:
                        own.append(dt.date(d[3], mon, day))
                    except ValueError:
                        pass
            if own:
                far = [i for d, i in rows if not any(-46 <= (e - d).days <= 400 for e in own)]
                if far:
                    self.doubt('date', "The date is years away from the date the statement prints for itself." if len(far) == len(rows) else "This row's date is far from the date the statement prints for itself.", far, self.tx[far[0]]['page'], ask=True)
        late = [i for d, i in rows if d > dt.date.today() + dt.timedelta(45)]
        if late:
            self.doubt('date', "This date lies in the future.", late, self.tx[late[0]]['page'], ask=True)
        # the statement's first and last day, where its balances name them
        since, until = [], []
        for pi, li, d, text in full:
            to = since if _OPENS.search(text) else until if re.search(r'\b(closing|ending|new|final)\s+(statement\s+)?balance\b', text, re.I) else None
            if to is not None and self.at[pi, li] and not (pi, li) in {(t.page, t.line) for t in self.spot.values()} and not re.search(r'\b(payment|due)\b', text, re.I):
                for day, mon in d[2]:
                    try:
                        to.append(dt.date(d[3], mon, day))
                    except ValueError:
                        pass
        if free and ends and not spans and rows and not any(d['kind'] in ('date', 'year') and not d.get('page') for d in self.doubts):
            told, bare = [], []
            at = {(t.page, t.line) for t in self.spot.values()}
            for pi, li, d, text in full:
                if (pi, li) in at or _COPY.search(text) and not re.search(r'\bperiod\b|\bstatement\s+(date|from|issued)\b', text, re.I):
                    continue
                if re.search(r'\b(due|next|matur\w*|opened|since|member|expir\w*)\b', text, re.I):
                    continue
                named_ = re.search(r'\b(statement|period|closing|ending|opening|beginning|balance|cycle|month|from)\b', text, re.I)
                (told if named_ else bare).extend(x for x in [self._day(d)] if x)
            months = [dt.date(int(m[2]), int(m[1]), 28) for pi, ls in enumerate(lines_) for li, l in enumerate(ls) if (pi, li) < first for m in [re.fullmatch(r'\W*(?:(?:statement|period|month|for)\W+)*(0?[1-9]|1[0-2])[/.-](20\d\d)\W*', l['t'], re.I)] if m]
            both_ = bare + months + heads
            if not told and both_ and (max(both_) - min(both_)).days > 200:
                self._ask_year('The dates on this statement name different years, and nothing says which one its rows belong to.', rows)
                return
        if free and ends and not spans and not heads and not any(d['kind'] == 'date' for d in self.doubts):
            # rows without a year, and dates in full that stand far from all of them
            days = [d for d, _ in rows]
            if not any(-46 <= (e - max(days)).days <= 100 or -46 <= (min(days) - e).days <= 100 for e in ends):
                self._ask_year('The dates on this statement leave the year of its rows open.', rows)
                return
        # one date far from the rows on both sides of it, which agree with each other: a slip of the printer's or of ours
        if not any(d['kind'] == 'date' and not d.get('page') for d in self.doubts):
            line = [(d, i) for d, i in sorted(rows, key=lambda x: (self.spot[x[1]].page, self.spot[x[1]].line) if x[1] in self.spot else (1e9, x[1]))]
            for k, (d, i) in enumerate(line):
                near = [line[j][0] for j in (k - 1, k + 1) if 0 <= j < len(line) and self.tx[line[j][1]].get('account') == self.tx[i].get('account')]
                if not self.tx[i].get('yearAnchor') and near and all(abs((d - n).days) > (180 if len(near) == 2 else 330) for n in near) and (max(near) - min(near)).days < 100:
                    self.doubt('date', "This row's date lies far from the dates of the rows beside it.", [i], self.tx[i]['page'], ask=True)
        # 'For the year ended 31 March 2025' over a row '14 Apr' that was put in 2025
        if free and rows:
            last_ = [x for pi, li, d, text in full if (pi, li) < first and not _COPY.search(text) and re.search(r'\b(?:year|months|period|statement|annual)\b', text, re.I) and not re.search(r'\b(due|next|payment|matur\w*|opened|since|member|expir\w*)\b', text, re.I) for day, mon in d[2] for x in [self._day((*d[:2], [(day, mon)], *d[3:]))] if x]
            # (a few days past the date of the statement, in their order at its end, are only a late page)
            run_ = [d for d, i in sorted(rows, key=lambda x: (self.spot[x[1]].page, self.spot[x[1]].line) if x[1] in self.spot else (1e9, x[1]))]
            run_ = run_ if run_ == sorted(run_) or run_[0] <= run_[-1] else run_[::-1]
            odd_ = last_ and not spans and (run_ != sorted(run_) or run_[-1] > max(last_) + dt.timedelta(days=40) or any(re.search(r'\b(?:year|12\s+months|twelve\s+months|annual)\b', text, re.I) for pi, li, d, text in full if (pi, li) < first))
            if odd_ and any(d > max(last_) for d, _ in rows) and not any(d['kind'] == 'year' for d in self.doubts):
                self._ask_year('Some rows lie after the last day this statement names for itself.', [x for x in rows if x[0] > max(last_)])
        for d, i in rows:
            if free and (since and d < min(since) - dt.timedelta(45) or until and d > max(until) + dt.timedelta(45)):
                self.doubt('date', "This row's date doesn't fit the dates of the printed balances.", [i], self.tx[i]['page'], ask=True)
            elif spans and not any(a - dt.timedelta(75) <= d <= b + dt.timedelta(20) for a, b in spans):
                self.doubt('date', "This row's date lies outside the period the statement prints.", [i], self.tx[i]['page'], ask=True)
            elif self.tx[i].get('yearAnchor'):
                continue    # this month has its own year, even on a sparse statement
            elif free and heads and not any(-35 <= (e - d).days <= 130 for e in heads) or free and ends and not any(-46 <= (e - d).days <= 366 for e in ends) or free and yrs and not ({d.year, d.year + 1} & yrs):
                self.doubt('date', "This row's year doesn't fit the dates the statement prints.", [i], self.tx[i]['page'], ask=True)

    # ---- lines that are in no row
    def missed(self):
        tx = self.tx
        cols, lost, weak = collections.defaultdict(list), [], []
        for i, t in self.spot.items():
            cols[t.page].append(t)
        for pi, ls in enumerate(self.lines):
            if pi in self.ocr:
                continue
            here = cols.get(pi, [])
            began, headat = any(p < pi for p in cols), {h[:2] for h in self.heads}
            first = min((t.line for t in here), default=None)
            last = max((t.line for t in here), default=None)
            taken = {t.line for t in here}
            bal = {}
            for i, t in self.spot.items():
                if t.page == pi and tx[i].get('balance') is not None:
                    v = round(abs(tx[i]['balance']) * 100)
                    for li in (t.line, t.line + 1, t.line + 2, t.line - 1):
                        for u in self.at[pi, li]:
                            if u.used is None and v in u.vals:
                                bal[id(u)] = i
            edge = list(self.spot.values())
            heads_w = [w for p, k in headat if p <= pi for w in self.lines[p][k]['w'] if re.match(r'\W*(amount|debit(ed|s)?|credit(ed|s)?|withdrawals?|withdrawn|deposits?|deposited|payments?|charges?|out|in)\W*$', w.t, re.I)]
            # and the last words of any heading, whatever it calls its columns
            heads_w += [w for p in range(pi + 1) for l in self.lines[p] if len(l['w']) > 2 and not re.search(r'\d', l['t']) and re.match(r'\W*((trans\w*|post\w*|value|booking)\W+)?date\b', l['t'], re.I) for w in l['w'][2:] if w.x0 - l['w'][0].x1 > 10 * l['h']]
            def column(li):
                """Does a figure of this line end, or begin, in a column where the rows have theirs?"""
                return any(abs(x - u.x1) < 2.5 or abs(t.x0 - u.x0) < 1.5 for t in self.at[pi, li] for x in [t.x1] + [w.x1 for w in ls[li]['w'][t.n + 1:t.n + 2] if w.x0 - t.x1 < 1.5 * ls[li]['h']] for u in edge) or any(w.x0 - 2.5 < t.x1 and t.x0 < w.x1 + 2.5 for t in self.at[pi, li] for w in heads_w)
            def steps(a, b, far=30):
                return all(ls[k + 1]['m'] - ls[k]['m'] < far for k in range(a, b))
            def carried(li):
                """A page can go on with the day of the page before it: lines without a date above its first row, or on a page that has no other."""
                inrow = column(li)      # (a branch can stand behind the amounts, and a blank line above the next day)
                if self.dates[pi][li] or not self.at[pi, li] or not inrow and max(t.n for t in self.at[pi, li]) < len(ls[li]['w']) - 2 or not (first is None and began or first is not None and li < first):
                    return False
                up = range(li, first) if first is not None else range(max((k for p, k in headat if p == pi and k < li), default=li) + 1, li)
                return all(ls[k + 1]['m'] - ls[k]['m'] < (62 if inrow else 30) for k in up) and not any(_BAL.search(ls[k]['t']) or (pi, k) in headat for k in up) and (first is not None or inrow or any(p == pi and k < li for p, k in headat))
            # 'TOTAL 20.00' out and 'TOTAL 20.00' in again, or two lines without a name: what is printed like a sum but undoes another line is a payment
            alone, balx = [], [u.x1 for t in here for u in self.at[pi, t.line] if id(u) in bal]
            for li in range(first + 1, last) if first is not None else ():
                in_ = [t for t in self.at[pi, li] if t.used is None and id(t) not in bal and (any(abs(t.x1 - u.x1) < 2.5 for u in edge) or any(w.x0 - 2.5 < t.x1 and t.x0 < w.x1 + 2.5 for w in heads_w)) and not any(abs(t.x1 - x) < 2.5 for x in balx)]
                if li not in taken and len(in_) == 1 and not (self.dates[pi][li] and self.dates[pi][li][0][0] <= 1):
                    alone.append((li, in_[0], '-' in ls[li]['w'][in_[0].n].t or '(' in ls[li]['w'][in_[0].n].t))
            undone = {li for a, t, neg in alone for b, u, pos in alone if a != b and min(t.vals) == min(u.vals) and min(t.vals) and (abs(t.x1 - u.x1) > 5 and abs(t.x0 - u.x0) > 5 or neg != pos) for li in (a, b)}
            for li, l in enumerate(ls):
                free = [t for t in self.at[pi, li] if t.used is None and id(t) not in bal]
                # "34'56" or '1:234.56' where the rows have their amounts: printed with a sign we don't read as a point
                odd = next((w for w in l['w'] if re.fullmatch(r"\W*(?:\d{1,3}(?:[^\w\s]|_))*\d+(?:[^\w\s]|_)\d\d\W*", w.t) and any(abs(w.x1 - u.x1) < 2.5 for u in here)), None) if li not in taken and not any(abs(t.x1 - u.x1) < 2.5 for t in self.at[pi, li] for u in here) else None
                if odd and (first < li < last or self.dates[pi][li] and self.dates[pi][li][0][0] <= 1):
                    lost.append((pi, li, l, [int(re.sub(r'\D', '', odd.t))])); continue
                if li in undone:
                    lost.append((pi, li, l, [min(t.vals) for t in free])); continue
                if not self.at[pi, li]:
                    free = self._whole(pi, li, here)
                if not free or (_BAL.search(l['t']) or _SUMWORD.search(l['t'])) and (_LABEL.search(l['t']) or not (first is not None and first <= li <= last or carried(li))) and not (self.dates[pi][li] and self.dates[pi][li][0][0] == 0) and not (re.search(r'\b(fee|charge|rebate|reimbursement|refund)\b', l['t'], re.I) and not re.search(r'\b(totals?|sum|summe|average|minimum|ytd|year|apr|percentage)\b', l['t'], re.I)):
                    if free and li not in taken and (first is not None and first < li < last or carried(li)) and _SHOPSUM.match(l['t']):
                        weak.append((pi, li, l, [min(t.vals) for t in free]))      # 'TOTAL WINE 1.50'
                    continue
                dated = bool(self.dates[pi][li]) and self.dates[pi][li][0][0] <= 1
                if li in taken:
                    if dated and len(self.dates[pi][li]) > 1 and any(d[0] > min(t.n for t in free) for d in self.dates[pi][li]):
                        pass        # two entries side by side
                    else:
                        continue        # a second number on a row's own line: an exchange rate, a limit, a foreign amount
                inside = first is not None and (first <= li <= last or last < li <= last + 3 and steps(last, li) or last < li <= last + 12 and column(li) and steps(last, li, 62) and not any(_BAL.search(ls[k]['t']) or (pi, k) in headat for k in range(last + 1, li)))
                ends = [x for t in free for x in [t.x1] + [w.x1 for w in l['w'][t.n + 1:t.n + 2] if w.x0 - t.x1 < 1.5 * l['h']]]        # with the mark behind it: '80.00 CR'
                aligned = any(abs(x - u.x1) < 2.5 for x in ends for u in here)
                if first is not None and li < first and aligned and not inside:
                    # the lines right above the first row, up to the heading or the opening balance
                    up = range(li, first)
                    inside = all(ls[k + 1]['m'] - ls[k]['m'] < 30 for k in up) and not any(_BAL.search(ls[k]['t']) or not re.search(r'\d', ls[k]['t']) and re.search(r'\b(date|amount|description|details|balance)\b', ls[k]['t'], re.I) for k in up)
                words = [w for w in _norm(l['t']) if not w.isdigit()]
                # '12341119   20.00': a check or a payment that only a number names
                number = not words and aligned and any(re.fullmatch(r'#?(?:[\dA-Z]+-)*[\dA-Z]*\d{3}[\d-]*', w.t) and not any(k == t.n for t in self.at[pi, li]) for k, w in enumerate(l['w'])) and not any(re.fullmatch(r'(19|20)\d\d', w.t) for w in l['w'])
                goes_on = not inside and bool(words or number) and carried(li)
                if dated and not words and self._balances_above(pi, li):
                    continue        # a daily balance table repeats the balances of the rows
                if (dated or not inside and not goes_on) and self._repeats(pi, li, free):
                    continue        # a list of checks or card payments that stand in the rows above as well
                if dated and (inside or aligned or here == []) or inside and aligned and words:
                    if not self._explained(pi, li, free, aligned):
                        lost.append((pi, li, l, [min(t.vals) for t in free])); continue
                # 'FOREIGN ATM SURCHARGE 1.50' and its refund, wherever their figures stand: no balance shows that both are missing
                if (inside or goes_on) and (words or number) and not self._fx(l, aligned) and not (not aligned and any(u.cur and self.sm.get('currency') and u.cur != self.sm['currency'] for u in free)):
                    weak.append((pi, li, l, [min(t.vals) for t in free]))

        self.ends()
        # where the printed opening and closing balance prove the sum, a line left out can only be wrong together with others that cancel it
        if self.proof and all(p['ok'] == 'sum' for p in self.proof.values()) and not self._cancel([v for *_, v in lost]):
            if not self._cancel([v for *_, v in lost + weak]):
                return
            lost = sorted(lost + weak, key=lambda x: x[:2])
        for pi, li, l, vals in lost:
            text, before = l['t'][:140], [i for i, t in self.spot.items() if t.page == pi and t.line < li]
            self.doubt('missed', 'This line of the page is in no row: "%s"' % text, [], pi + 1, line=text, at=li, amount=vals[0] / 100, after=max(before) if before else min((i for i, t in enumerate(tx) if t['page'] > pi), default=len(tx)) - 1)

    def loose(self):
        """Lines without a date whose figure stands in a column of the rows' amounts, whatever they are called ('TOTAL', 'NEW BALANCE', nothing at all): each is a sum of
        the rows or a balance that is known, or it is an entry. Where such lines undo each other no balance shows that they are missing."""
        tx, rows = self.tx, sorted((t.page, t.line, i) for i, t in self.spot.items())
        if not rows:
            return
        at, asked = {x[:2] for x in rows}, {(d.get('page'), d.get('at')) for d in self.doubts if d['kind'] == 'missed'}
        amounts = [(t.x0, t.x1) for t in self.spot.values()]
        bals = {round(u.x1, 1) for i, t in self.spot.items() if tx[i].get('balance') is not None for u in self.at[t.page, t.line] if u is not t and u.used is None and round(abs(tx[i]['balance']) * 100) in u.vals}
        money_, balance_ = [], []
        for p, k, *_ in self.heads:
            for w in self.lines[p][k]['w']:
                if re.match(r'\W*(amount|debit(ed|s)?|credit(ed|s)?|withdrawals?|withdrawn|deposits?|deposited|payments?|charges?|paid|out|in)\W*$', w.t, re.I):
                    money_.append(w)
                elif re.match(r'\W*balance\W*$', w.t, re.I):
                    balance_.append(w)
        start = min([rows[0][:2]] + [h[:2] for h in self.heads])
        ins, outs, cents = [0], [0], lambda v: round(abs(v) * 100)
        sums = {}        # what the rows come to, as far as each of them
        a = b = 0
        for q in rows:
            v = tx[q[2]]['amount']
            a, b = a + cents(v) * (v > 0), b + cents(v) * (v < 0)
            sums[q[:2]] = (a, b)
        per = collections.defaultdict(lambda: [0, 0])
        for p, l, i in rows:
            for key in (('page', p), ('day', tx[i]['date']), ('acc', tx[i].get('account'))):
                per[key][tx[i]['amount'] > 0] += cents(tx[i]['amount'])
        known = {v for s in list(sums.values()) + list(per.values()) for v in (*s, abs(s[0] - s[1]))} | {0}
        states = {cents(v) for v in [self.sm.get('openingBalance'), self.sm.get('closingBalance')] + [t.get('balance') for t in tx] if v is not None}
        found, low, whole_ = [], None, []
        for pi, ls in enumerate(self.lines):
            if pi in self.ocr or pi < start[0] or pi > rows[-1][0] + 1:
                continue
            # a box that leads from one balance to the next ('Beginning balance ... Service fees ... Ending balance') is no part of the table
            boxed, open_at, joined = set(), None, False
            for li, l in enumerate(ls):
                joined = (pi, li - 1) in at or joined and bool(self.at[pi, li]) and l['m'] - ls[li - 1]['m'] < 30      # right below the rows
                if (pi, li) in at or any(h[:2] == (pi, li) for h in self.heads):
                    open_at = None
                elif self.at[pi, li] and _OPENS.search(l['t']) and not joined:
                    open_at = li
                elif open_at is not None and self.at[pi, li] and _BAL.search(l['t']) and re.search(r'\b(closing|ending|new|final)\b', l['t'], re.I):
                    boxed |= set(range(open_at, li + 1))
            for li, l in enumerate(ls):
                if (pi, li) <= start or (pi, li) in at:
                    continue
                # a figure under 'Debited' and another under 'Balance': an entry, whatever the shop is called
                under_ = lambda w, cols: any(c.x0 - 2.5 < w.x1 and w.x0 < c.x1 + 2.5 for c in cols)
                bal_ = [t for t in self.at[pi, li] if under_(t, balance_)]
                sum_ = [w for w in l['w'] if under_(w, money_) and not under_(w, balance_) and re.fullmatch(r'[-–−+($€£₹]*\d[\d,]*(?:[.,]\d\d)?[-–−+)]*', w.t)] if bal_ else []
                if li in boxed and not sum_:
                    continue
                if sum_ and len(sum_) == 1 and not any(re.search(r'[.,]\d\d\W*$', w.t) for w in sum_) and re.search(r'[^\W\d_]{2}', l['t']) and not _COPY.search(l['t']):
                    v = float(re.sub(r'[^\d]', '', sum_[0].t) or 0)
                    # A separate running balance makes this a candidate even
                    # if the amount happens to equal a subtotal of earlier rows.
                    # ('2 Total Withdrawals for -101.05' in a box is a count: the words of the total stand between the two)
                    gap_ = ' '.join(w.t for w in l['w'] if sum_[0].x1 <= w.x0 and w.x1 <= bal_[0].x0 + 2)
                    if v and not (_SUMWORD.search(gap_) or _BAL.search(gap_)):
                        whole_.append((pi, li, l, v))
                if (pi, li) > rows[-1][:2]:
                    # below the last row: as long as the table goes on
                    if low == 'end':
                        break
                    if pi == rows[-1][0] and li and l['m'] - ls[li - 1]['m'] > 62:
                        low = 'end'; break
                if self.dates[pi][li] and self.dates[pi][li][0][0] <= 1:
                    continue
                here = [t for t in self.at[pi, li] if t.used is None]
                col = [t for t in here if (any(abs(t.x1 - y) < 2.5 or abs(t.x0 - x) < 1.5 for x, y in amounts) or any(w.x0 - 2.5 < t.x1 and t.x0 < w.x1 + 2.5 for w in money_)) and not any(abs(t.x1 - x) < 2.5 for x in bals) and not any(w.x0 - 2.5 < t.x1 and t.x0 < w.x1 + 2.5 for w in balance_)]
                called = re.search(r'\b(closing|ending|final)\b', l['t'], re.I) and _BAL.search(l['t'])
                if (pi, li) > rows[-1][:2] and called and any(v in states for t in here for v in t.vals) and not col[1:] and not (balance_ and col):
                    low = 'end'; break
                if len(col) != 1 or self._fx(l, True):
                    continue
                if not min(col[0].vals):
                    continue
                t, words = col[0], _SUMWORD.search(l['t']) or _BAL.search(l['t'])
                if words and not bal_ and any(v in known for v in t.vals) or _COPY.search(l['t']) and not words:
                    continue
                # 'Credit Limit $5,800.00 Credit Available $5,577.45', 'Total withdrawals and other subtractions': a box above the rows, or a section's own end
                called = [w for w in re.findall(r'[^\W\d_]+', l['t'].lower()) if w not in ('usd', 'gbp', 'eur', 'of', 'and', 'your', 'the', 'for', 'this', 'period')]
                if len(called) > 1 and (set(called) <= {'credit', 'limit', 'available', 'line', 'cash', 'advance', 'remaining', 'minimum', 'payment', 'due'} and {'limit', 'available', 'due'} & set(called) or
                                        set(called) <= {'total', 'totals', 'withdrawals', 'subtractions', 'deposits', 'additions', 'credits', 'debits', 'checks', 'fees', 'charges', 'service', 'other', 'electronic', 'paid', 'purchases', 'payments'} and {'withdrawals', 'subtractions', 'deposits', 'additions', 'credits', 'debits'} & set(called)):
                    continue
                raw = l['w'][t.n].t
                found.append((pi, li, l, t, '-' in raw or '(' in raw, bool(words) and any(v in states for v in t.vals)))
        undo = {x[:2] for x in found for y in found if x[:2] != y[:2] and min(x[3].vals) == min(y[3].vals) and min(x[3].vals) and (abs(x[3].x1 - y[3].x1) > 5 and abs(x[3].x0 - y[3].x0) > 5 or x[4] != y[4])}
        open_ = [x for x in found if not x[5]]
        # lines that stand together (a few apart at most) and can come to nothing
        for k, x in enumerate(open_):
            near = [y for y in open_[k:k + 8]]
            for n in range(2, len(near) + 1):
                if not undo & {y[:2] for y in near[:n]} and self._cancel([y[3].vals for y in near[:n]]):
                    undo |= {y[:2] for y in near[:n]}; break
        if len(whole_) > 1:
            for pi, li, l, v in whole_:
                if (pi + 1, li) not in asked:
                    before = [i for p, k, i in rows if p == pi and k < li]
                    self.doubt('missed', 'This line of the page is in no row: "%s"' % l['t'][:140], [], pi + 1, line=l['t'][:140], at=li, amount=v, after=max(before) if before else min((i for i, x in enumerate(tx) if x['page'] > pi), default=len(tx)) - 1)
        for pi, li, l, t, *_ in found:
            if (pi, li) in undo and (pi + 1, li) not in asked:
                text, before = l['t'][:140], [i for p, k, i in rows if p == pi and k < li]
                self.doubt('missed', 'This line of the page is in no row: "%s"' % text, [], pi + 1, line=text, at=li, amount=min(t.vals) / 100, after=max(before) if before else min((i for i, x in enumerate(tx) if x['page'] > pi), default=len(tx)) - 1)

    def ends(self):
        """The running balances alone can't show that the last rows are there, or that all of them were booked: the balance printed under them does."""
        tx, end = self.tx, max(((t.page, t.line, i) for i, t in self.spot.items()), default=None)
        if not end or len(self.proof) != 1 or next(iter(self.proof.values()))['ok'] not in ('chain', 'sum') or tx[end[2]].get('balance') is None or any(d['kind'] == 'sum' for d in self.doubts):
            return
        below = [(l['t'], self.at[pi, li]) for pi in range(end[0], len(self.lines)) for li, l in enumerate(self.lines[pi]) if (pi, li) > end[:2] and self.at[pi, li]
                 and re.search(r'\b(closing|ending|final|ledger|book|booked|posted|actual|statement)\s+balance\b|\b(balance\s+)?carried\s+forward\b', l['t'], re.I)]
        last = {round(abs(v) * 100) for v in (self.sm.get('closingBalance'), tx[end[2]]['balance'], tx[-1].get('balance')) if v is not None}
        if below and not any(k in last for _, ts in below for t in ts for k in t.vals):
            self.doubt('sum', f'The rows end at {tx[end[2]]["balance"]:,.2f}, and "{below[0][0][:80]}" is printed below them. A row may be missing, or one may not be booked yet.', [], None)

    def _whole(self, pi, li, here):
        """'-80' or '$1,200' at the end of a line, where the other rows have an amount with cents."""
        ws, out = self.lines[pi][li]['w'], []
        dated = bool(self.dates[pi][li]) and self.dates[pi][li][0][0] <= 1
        inside = bool(here) and li <= max(u.line for u in here) + 3       # aligned with the amounts, see below
        used = {k for d in self.dates[pi][li] for k in range(d[0], d[0] + d[1])}
        for k, w in enumerate(ws):
            m = re.fullmatch(r'([-–−+($€£]*)((?:\d{1,3}(?:,\d{3})+|\d{1,6})(?:\.\d?|\.\d{3})?|\.\d\d?)([-–−+)*]*|CR|DR)', w.t)
            if not m or not k or k in used or not (m[1] or m[3] or any(abs(w.x1 - u.x1) < 2.5 for u in here) or dated and inside and k == len(ws) - 1 and here and w.x0 > min(u.x0 for u in here) - 40 and w.x0 - ws[k - 1].x1 > 12):
                continue
            if k + 1 < len(ws) and re.search(r'[^\W\d_]{2}', ' '.join(x.t for x in ws[k + 1:])) or not dated and not (m[1] or m[3] or inside):
                continue
            t = _Tok()
            t.page, t.line, t.x0, t.x1, t.y, t.used, t.n = pi, li, w.x0, w.x1, self.lines[pi][li]['m'], None, k
            t.vals, t.mark, t.cur = {round(float('0' + m[2].replace(',', '')) * 100)}, '', ''
            out.append(t)
        return out if out and any(any(v for v in t.vals) for t in out) else []

    @staticmethod
    def _cancel(lines):
        """Can some of these lines, each with one of its amounts as money in or out, come to nothing together?"""
        sums = {0: 0}           # sum -> fewest lines
        for vals in lines:
            new = dict(sums)
            for s, n in sums.items():
                for v in vals:
                    for k in (s + v, s - v):
                        if k == 0 and n:
                            return True
                        if k not in new:
                            new[k] = n + 1
            sums = new
            if len(sums) > 40000:
                return True
        return False

    def _balances_above(self, pi, li):
        for k in range(li - 1, -1, -1):
            l = self.lines[pi][k]
            if any(re.search(r'[^\W\d_]{3}', w.t) for w in l['w']) and not self.dates[pi][k]:
                return bool(_BAL.search(l['t'])) or bool(re.match(r'^\W*(date|amount|\W)+$', l['t'], re.I)) and (self._balances_above(pi, k) if k or not pi else self._balances_above(pi - 1, next((n + 1 for n in range(len(self.lines[pi - 1]) - 1, -1, -1) if self.dates[pi - 1][n]), 0)))
        return False

    def _repeats(self, pi, li, free):
        if not hasattr(self, 'have'):
            self.have = {(round(abs(t['amount']) * 100), _iso(t['date']).day, _iso(t['date']).month) for t in self.tx if t.get('amount') and _iso(t.get('date'))}
        return self._sure() and all(any((v, d, m) in self.have for v in t.vals for o, *_ in self._when(t)[:1] for d, m in o) for t in free)

    def _sure(self):
        return bool(self.proof) and all(p['ok'] == 'sum' for p in self.proof.values())

    def _fx(self, l, column=False):
        """Words of a conversion, or a sum in other money than the account's own. 'INTL FEE USD' with 20.00 in the column beside it isn't 'USD 20.00'.
        column: its figure stands in a column of the rows, where a purchase and its name are a row whatever the money."""
        t = ''.join((' | ' if k and w.x0 - l['w'][k - 1].x1 > 2 * l['h'] else ' ') + w.t for k, w in enumerate(l['w']))
        if _FXWORDS.search(t):
            return True
        own, names = self.sm.get('currency'), [re.sub(r'\s+', ' ', m['a'] or m['b']) for m in _FXSUM.finditer(t)]
        if not own or not any(not re.fullmatch(own + '|' + _OWNSUM.get(own, own), n, re.I) for n in names):
            return False
        return not column or not re.search(r'[^\W\d_]{3}', _FXSUM.sub(' ', re.sub(r'\b(?:in|local|amount|original|foreign|currency)\b', ' ', t, flags=re.I)))

    def _explained(self, pi, li, free, column=False):
        """Foreign amounts, rates and the like, which stand under a row and belong to it."""
        t = self.lines[pi][li]['t']
        if re.search(r'\b(fees?|charges?|rebates?|refund(ed)?|reimburse\w*|revers\w*|credit(ed)?|waive[dr]?|adjustment)\b', t, re.I):
            return False        # 'FOREIGN TRANSACTION FEE' is money of its own
        m = _FX_ALONE.match(t)
        if m and self.sm.get('currency') and not re.search(r'\b%s\b' % self.sm['currency'], t) and _CODE.get(re.sub(r'\s', '', (m['a'] or m['b'])).upper()) != self.sm['currency']:
            return True
        return bool(self._fx(self.lines[pi][li], column) or not column and any(u.cur and self.sm.get('currency') and u.cur != self.sm['currency'] for u in free)) and not (self.dates[pi][li] and self.dates[pi][li][0][0] == 0)

    # ---- adding up
    def add_up(self):
        sm, tx = self.sm, self.tx
        accts = sm.get('accounts') if isinstance(sm.get('accounts'), list) else None
        self.known = set()
        for a in [sm] + (accts or []):
            for k in ('openingBalance', 'closingBalance', 'totalCredits', 'totalDebits'):
                if a.get(k) is not None:
                    self.known.add(round(abs(a[k]) * 100))
        for t in tx:
            if t.get('balance') is not None:
                self.known.add(round(abs(t['balance']) * 100))
        self.proof = {}
        for a in accts or [sm]:
            rows = [i for i, t in enumerate(tx) if not accts or t.get('account') == a.get('account')]
            self.proof[a.get('account') if accts else None] = self._sum(a, rows)

    def _sum(self, a, rows):
        tx = self.tx
        rows = [i for i in rows if not tx[i].get('pending')]
        op, cl = a.get('openingBalance'), a.get('closingBalance')
        total = sum(tx[i]['amount'] or 0 for i in rows)
        card = a.get('statementType', self.sm.get('statementType')) == 'credit card'
        ways = []
        printed = {k: v is not None and self._printed(v) for k, v in (('o', op), ('c', cl))}
        summed = None
        if op is not None and cl is not None:
            fits = [s for s in (1, -1) if abs(op + s * total - cl) < 0.006]
            summed = bool(fits)
            ways = fits
        # the running balances, one by one
        chain, steps, bad, own, prev = [], 0, [], 0, op
        way, left = ways[0] if len(ways) == 1 else None, False
        have = [i for i in rows if tx[i].get('balance') is not None]
        if have:
            best = None
            for s in ([way] if way else [1, -1]):
                prev, b, ok = op, [], 0
                run = 0.0
                for i in rows:
                    run += tx[i]['amount'] or 0
                    if tx[i].get('balance') is None:
                        continue
                    if prev is not None:
                        if abs(prev + s * run - tx[i]['balance']) < 0.006:
                            ok += 1
                        else:
                            b.append(i)
                    prev, run = tx[i]['balance'], 0.0
                if best is None or len(b) < len(best[1]):
                    best = (s, b, ok)
            way, bad, steps = best
            if bad and summed and ways:     # a column of the credit that is left moves against the balance that is owed
                prev, run, off = None, 0.0, 0
                for i in rows:
                    run += tx[i]['amount'] or 0
                    if tx[i].get('balance') is not None:
                        off += prev is not None and abs(prev - way * run - tx[i]['balance']) > 0.006
                        prev, run = tx[i]['balance'], 0.0
                if not off:
                    bad, left = [], True
        name = f"account {a['account']}" if a.get('account') else ''
        if a.get('reconciled') is False or summed is False or bad:
            gap = abs(abs(op + (way or (-1 if card else 1)) * total) - abs(cl)) if summed is False else None
            self.doubt('sum', ("The rows don't add up to the printed balances" if op is not None and cl is not None or bad else "The rows don't add up to the printed totals") + (f' of {name}' if name else '')
                       + (f": they are off by {gap:,.2f}" if gap else '') + '. A row may be missing or wrong.', bad, None, account=a.get('account'))
            return {'ok': False, 'way': way, 'each': set(), 'card': card}
        totals = self._totals(a)
        if summed and printed['o'] and printed['c']:
            kind = 'sum'
        elif steps and steps >= len(rows) - 1 - sum(1 for i in rows if tx[i].get('balance') is None) and tx[rows[-1]].get('balance') is not None and (op is not None or tx[rows[0]].get('balance') is not None):
            kind = 'chain'
        elif totals:
            kind = 'totals'
        else:
            kind = None
        # rows with a balance of their own on both sides are settled one by one
        each, prev_has = set(), op is not None and printed['o']
        for i in rows:
            has = tx[i].get('balance') is not None and not left
            if has and prev_has:
                each.add(i)
            prev_has = has
        return {'ok': kind, 'way': way, 'each': each, 'card': card, 'open': printed['o'], 'rows': rows, 'gap': None if op is None or cl is None or not (printed['o'] and printed['c']) else cl - op, 'totals': totals}

    def _printed(self, v):
        c = round(abs(v) * 100)
        for t in self.toks:
            if c in t.vals:
                ls = self.lines[t.page]
                if any(_BAL.search(l['t']) or re.search(r'\b(opening|closing|owed|owing|start|end)\b', l['t'], re.I) for l in ls[max(0, t.line - 3):t.line + 2]):
                    return True
        return any(t['page'] - 1 in self.ocr for t in self.tx)

    def _totals(self, a):
        """Both totals, money in and money out, printed on lines that say so."""
        got = 0
        for key, rx in (('totalCredits', r'credit|deposit|\bin\b|payment|addition|receipt|refund'), ('totalDebits', r'debit|withdraw|\bout\b|purchase|charge|subtract|fee|check|spent')):
            v = a.get(key)
            if not v:
                got += 1 if v == 0 else 0
                continue
            c = round(v * 100)
            got += any(c in t.vals and t.used is None and any(re.search(rx, l['t'], re.I) or re.search(r'\btotal', l['t'], re.I) for l in self.lines[t.page][max(0, t.line - 2):t.line + 1]) for t in self.toks)
        return got == 2 and bool(a.get('totalCredits') or a.get('totalDebits')) and a.get('printedTotalsCheck') == 'ok'

    # ---- money in or out
    def _columns(self):
        """For every amount in use: what the heading of its column says ('in', 'out', 'amount', 'balance' or '')."""
        heads = []          # (page, line, [(role, x0, x1, left)])
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                if self.at[pi, li] or len(l['w']) > 22:
                    continue
                roles, any_ = [], 0
                ws, both = l['w'], set()
                for k in range(len(ws)):
                    for n in range(5, 0, -1):
                        seg = ws[k:k + n]
                        if len(seg) == n and not both & set(range(k, k + n)) and all(b.x0 - a.x1 < 1.5 * (a.y1 - a.y0) for a, b in zip(seg, seg[1:])) and _BOTHWAYS.match(' '.join(w.t for w in seg)):
                            roles.append(('amount', seg[0].x0, seg[-1].x1)); both |= set(range(k, k + n)); break
                for k, w in enumerate(ws):
                    if k in both:
                        continue
                    t = re.sub(r'\([^)]*\)|[^\w]', '', w.t)
                    near = ws[k - 1].t if k and w.x0 - ws[k - 1].x1 < 1.2 * (w.y1 - w.y0) else ''
                    after = ws[k + 1].t if k + 1 < len(ws) and ws[k + 1].x0 - w.x1 < 1.2 * (w.y1 - w.y0) else ''
                    if re.fullmatch(r'in|out', t, re.I) and not re.match(r'(paid|money|payments?|amounts?)\W*$', near, re.I) and (near or after):
                        continue
                    if _COL_IN.match(t):
                        r = 'left' if _LEFT.search(near) or re.match(r'(limit|card|line)', after, re.I) else 'in'
                    elif _COL_OUT.match(t):
                        r = 'out'
                    elif re.match(r'payments?$', t, re.I) and not after:
                        r = 'pay'
                    elif _COL_BAL.match(t):
                        r = 'left' if _LEFT.search(near) else 'balance'
                    elif _COL_AMT.match(t):
                        r = 'amount'
                        if roles and near and roles[-1][0] in ('in', 'out', 'pay'):
                            roles[-1] = (roles[-1][0], roles[-1][1], w.x1); continue
                    else:
                        any_ += bool(_COL_ANY.match(t))
                        continue
                    roles.append((r, w.x0, w.x1))
                if (len({r[0] for r in roles}) >= 2 or roles and any_) and not (len(l['w']) > 8 and re.search(r'[a-z]{3}\.\W*$', l['t']) and not re.search(r'\b(no|ref|bal|amt|desc|dep)\.\W*$', l['t'], re.I)):      # a sentence is no heading
                    if any(r[0] == 'pay' for r in roles):
                        beside = {r[0] for r in roles}
                        roles = [('in' if r[0] == 'pay' and 'out' in beside and 'in' not in beside else 'out' if r[0] == 'pay' and 'in' in beside and 'out' not in beside else '' if r[0] == 'pay' else r[0],) + r[1:] for r in roles]
                    heads.append((pi, li, roles))
        self.heads = heads
        role = {}
        for i, t in self.spot.items():
            above = [h for h in heads if (h[0], h[1]) < (t.page, t.line)]
            if not above:
                continue
            h = next((h for h in reversed(above) if h[0] == t.page), above[-1])
            def far(r):
                return min(abs(t.x1 - r[2]), abs(t.x0 - r[1]), abs((t.x0 + t.x1) / 2 - (r[1] + r[2]) / 2))
            best = min(h[2], key=far)
            role[i] = best[0] if far(best) < 60 else ''
        return role

    def _sections(self):
        marks, self.under = [], {}
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                if self.dates[pi][li] and self.dates[pi][li][0][0] == 0 or any(t.used is not None for t in self.at[pi, li]) or len(l['w']) > 9:
                    continue
                if any(h[0] == pi and (h[1] == li or h[1] == li - 1 and len(l['w']) < 3 and l['m'] - ls[li - 1]['m'] < 1.7 * l['h']) for h in self.heads):
                    continue
                s = 'in' if _SEC_IN.match(l['t']) else 'out' if _SEC_OUT.match(l['t']) else None
                if s and self.at[pi, li]:
                    # 'Payments and Credits 0.00' in a summary says nothing about the rows further down
                    near = [k for k in (li - 1, li + 1) if 0 <= k < len(ls) and self.at[pi, k] and not self.dates[pi][k]]
                    s = '' if near or not any(v for t in self.at[pi, li] for v in t.vals) else s
                if s:
                    marks.append((pi, li, s))
                elif any(h[:2] == (pi, li + 1) for h in self.heads) and not self.at[pi, li] and re.search(r'[^\W\d_]{3}', l['t']) and not re.search(r'\b(page|continued|cont)\b', l['t'], re.I) and l['w'][0].x0 < 150:
                    marks.append((pi, li, ''))        # another heading right above a table: what stood before it no longer counts
                elif re.match(r'^\W*(totals?|transactions?|account\s+activity|activity|closing|ending|new\s+balance|(your\s+)?transaction)', l['t'], re.I):
                    marks.append((pi, li, ''))
        out = {}
        for i, t in self.spot.items():
            above = [m for m in marks if (m[0], m[1]) < (t.page, t.line)]
            out[i] = above[-1][2] if above else ''
            self.under[i] = above[-1] if above else None
        return out

    def _word(self, i):
        d, card = self.tx[i]['description'] or '', self.card_of(i)
        if re.match(r'\W*returns?\b(?!\s*(of|check|cheque|item|payment|pmt|fee|charge|deposit|debit|ach|dd|direct|unpaid))', d, re.I) and not re.search(r'\b(fee|charge)\b', d, re.I):
            return 1        # goods taken back to a shop
        if card and re.search(r'\breturn(ed)?\W*$', d, re.I) and not re.search(r'\b(che(ck|que)|item|payment|pmt|pymt|fee|charge|deposit|debit|ach|dd|autopay|tax)\b', d, re.I):
            return 1
        if card:
            return 1 if _PAID.search(d) else 1 if _BACKIN.search(d) and not re.search(_BACK, d, re.I) else -1 if _CARDOUT.search(d) else 0
        return 1 if _BANKIN.search(d) and not re.search(r'\bfee\b|\bcharge\b|return|revers|bounced|\btax\b|service', d, re.I) else -1 if _BANKOUT.search(d) and not re.search(r'revers|refund|return|credit|\bfrom\b', d, re.I) else 0

    def card_of(self, i):
        p = self.proof.get(self.tx[i].get('account'), self.proof.get(None))
        return p['card'] if p and 'card' in p else self.card

    def ways(self):
        tx = self.tx
        col, sec = self._columns(), self._sections()
        answered = self.sm.get('askAbout') == 'signs'
        for acc, p in self.proof.items():
            rows = [i for i in (p.get('rows') or [j for j, t in enumerate(tx) if acc is None or t.get('account') == acc]) if tx[i].get('amount')]
            if not rows:
                continue
            card, sure = p['card'], bool(p['ok'])
            sign = {i: 1 if tx[i]['amount'] > 0 else -1 for i in rows}
            why = {i: 0 for i in rows}         # +1 shown, -1 contradicted, 0 nothing shown
            for i in rows:
                t = self.spot.get(i)
                if t is None:
                    continue
                c, s, m = col.get(i, ''), sec.get(i, ''), t.mark
                turn = -1 if m == '-' else 1
                if not card and (c == 'out' and m in ('CR', '+') or c == 'in' and m == 'DR'):
                    if i not in p['each']:
                        self.doubt('way', 'Its column says one way and the mark beside it the other. We read it as money %s.' % ('in' if sign[i] > 0 else 'out'), [i], tx[i]['page'])
                elif c in ('in', 'out'):
                    want = (1 if c == 'in' else -1) * (turn if c == 'in' or not self._all_minus(rows, col, c) else 1)
                    why[i] = 1 if want == sign[i] else -1
                elif m in ('CR', 'DR') and not (m == 'DR' and card is None):
                    why[i] = 1 if (m == 'CR') == (sign[i] > 0) else -1
                elif s and c != 'balance':
                    want = 1 if s == 'in' else -1
                    mates = [self.spot[j].mark for j in rows if j in self.spot and self.under.get(j) == self.under[i]]
                    minus = sum(1 for x in mates if x == '-')
                    if m == '-' and minus * 2 <= len(mates):
                        want = -want        # a minus among plain amounts under one heading: it goes the other way
                    if m == '-' and minus == 1 == len(mates) and s == 'out' and card:
                        why[i] = 0          # one single minus under 'Purchases' may be a return
                    else:
                        why[i] = 1 if want == sign[i] else -1 if m != '-' or minus * 2 <= len(mates) else 0
            # amounts printed alike (same column, same mark, same section) must go the same way
            alike = collections.defaultdict(list)
            for i in rows:
                if i in self.spot and why[i] == 0:
                    t = self.spot[i]
                    alike[col.get(i, ''), t.mark, sec.get(i, '')].append(i)
            words = {i: self._word(i) for i in rows}
            single = self._one_way(rows, p, alike)
            self._against(rows, col, sec, why, sign)
            said_cr = any(_BAL.search(l['t']) and re.search(r'\d[.,]\d\d\s?CR\b', l['t']) for ls in self.lines for l in ls)      # 'Previous Balance 20.00CR' on a card is the holder's
            if card and p['ok'] and not answered and self._owed_minus(rows, acc, words, sign, why):
                continue        # what is owed carries a minus, and so does every purchase: the sums leave no other choice
            if card and self._credit_side(acc) and not answered and not said_cr and not any(why[i] == 1 for i in rows):
                self.doubt('way', 'The balances are printed with a minus, and nothing shows whether that is money owed or money in your favor.', [], None, all=True, account=acc)
            if card and rows and all(sign[i] > 0 for i in rows) and any(words[i] != 1 and why[i] != 1 for i in rows):
                self.doubt('way', 'Every row of this card was read as money in, and not all of them read like a payment or a refund. With a balance in your favor, purchases can be printed this way too.', [i for i in rows if words[i] != 1 and why[i] != 1], None, all=True, account=acc)
            if card and rows and all(sign[i] > 0 for i in rows) and any(re.search(r"\bin\s+credit\b|\b(?:have|has|is|with|your|this)\s+a?\s*credit\s+balance\b", l['t'], re.I) and not re.search(r'\b(if|when|any|may|refund\w*)\b', l['t'], re.I) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if not any(t.used is not None for t in self.at[pi, li])):
                self.doubt('way', 'The statement says the account is in credit, so these rows can be purchases printed with a minus. They were read as money in.', list(rows), None, all=True, account=acc)
            if card and p['way'] == 1 and p['ok'] and not self._credit_side(acc):
                self.doubt('way', 'The amount owed goes up when we read money coming in. Money in and money out may be the wrong way round.', [], None, all=True, account=acc)
            if not card and p['way'] == -1 and p['ok']:
                self.doubt('way', 'The printed balance goes down when we read money coming in. Money in and money out may be the wrong way round.', [], None, all=True, account=acc)
            self._first(rows, p, col, why, words, sign)
            left = self._left_balance(rows) if p['each'] or p['ok'] == 'chain' else False
            pro = [i for i in rows if words[i] == sign[i]]
            con = [i for i in rows if words[i] == -sign[i]]
            if not left and (pro or not con) and p['way'] == (-1 if card else 1) and self._settled(rows, p, why, alike, sign, con):
                continue        # the printed balances leave no other choice of money in and out
            for i in rows:
                if why[i] == -1 and i not in p['each']:
                    self.doubt('way', 'Its column or mark says money %s, and we read it as money %s.' % (('out', 'in') if sign[i] > 0 else ('in', 'out')), [i], tx[i]['page'])
                elif why[i] == -1 and words[i] != sign[i]:
                    self.doubt('way', 'Its column or mark says money %s, and we read it as money %s.' % (('out', 'in') if sign[i] > 0 else ('in', 'out')), [i], tx[i]['page'])
            for key, g in alike.items():
                kinds = {sign[i] for i in g}
                if len(kinds) > 1:
                    if key[1] and any(sign[i] > 0 for i in g):
                        few = min((1, -1), key=lambda k: sum(1 for i in g if sign[i] == k))
                        odd = [i for i in g if sign[i] == few]
                        # rows settled by their balances say which way that mark goes; the rest must follow them
                        shown_ = {sign[i] for i in g if i in p['each']}
                        if len(shown_) == 1:
                            odd = [i for i in g if sign[i] not in shown_]
                        for i in odd:
                            if i not in p['each'] and words[i] != sign[i]:
                                self.doubt('way', 'It is printed like the rows that go the other way.', [i], tx[i]['page'])
                    else:
                        for i in g:
                            if i not in p['each'] and i not in single and words[i] != sign[i]:
                                self.doubt('way', f'Nothing on the page shows whether this is money in or money out. We read it as money {"in" if sign[i] > 0 else "out"}.', [i], tx[i]['page'])
            if not card and not p['ok']:        # an account without a proven sum: rows with no sign, no column and no word that says which way
                mute = [i for g in alike.values() if len({sign[i] for i in g}) == 1 and not any(words[i] == sign[i] for i in g) for i in g if self.spot[i].mark != '-' and words[i] == 0]
                if mute and len(mute) == len(rows):
                    self.doubt('way', 'Nothing on the page shows whether its rows are money in or money out.', [], None, all=True, account=acc)
                else:
                    for i in mute:
                        self.doubt('way', f'Nothing on the page shows whether this is money in or money out. We read it as money {"in" if sign[i] > 0 else "out"}.', [i], tx[i]['page'])
            strong = [i for i in con if why[i] != 1]
            if card:
                for i in strong:
                    self.doubt('way', ('It reads like a payment or a refund' if words[i] > 0 else 'It reads like a charge') + f', and we read it as money {"in" if sign[i] > 0 else "out"}.', [i], tx[i]['page'])
                plus = [i for i in rows if i in self.spot and self.spot[i].mark == '+']
                if plus and len(plus) == len(rows) and not any(words[i] or col.get(i) or sec.get(i) for i in rows):
                    # with '+5.20' alone nobody can tell whether the shop gave it back
                    self.doubt('way', 'Every amount of this card is printed with a plus, and nothing shows whether that is money spent or money given back.', plus, tx[plus[0]]['page'])
                shown = {(col.get(i, ''), self.spot[i].mark, sec.get(i, '')) for i in rows if i in self.spot and (words[i] == sign[i] == 1)}
                for i in rows:
                    if sign[i] > 0 and words[i] == 0 and why[i] == 0 and i in self.spot:
                        t = self.spot[i]
                        key = (col.get(i, ''), t.mark, sec.get(i, ''))
                        plain = any(sign[j] < 0 and j in self.spot and self.spot[j].mark != t.mark for j in rows)
                        if left or not (t.mark and (key in shown or plain and sure)) and not (sure and not left and i in p['each'] and pro):
                            if not (t.mark and answered and not left):
                                self.doubt('way', 'This is a card, and nothing on the page shows that this row is a refund or a payment. We read it as money in.', [i], tx[i]['page'])
            else:
                if strong and (not pro or not sure):
                    for i in strong:
                        if not (i in p['each'] and pro):
                            self.doubt('way', ('It reads like money coming in' if words[i] > 0 else 'It reads like money going out') + f', and we read it as money {"in" if sign[i] > 0 else "out"}.', [i], tx[i]['page'])
            col_left = any(r[0] == 'left' for _, _, roles in self.heads for r in roles)      # then a heading above the rows is not enough
            if left and not any(why[i] == 1 and (not col_left or col.get(i) in ('in', 'out') or self.spot[i].mark in ('CR', 'DR')) for i in rows) and not pro:
                self.doubt('way', 'The printed balance may be the credit that is left, not what is owed. Then money in and money out would be the other way round.', [], None, all=True, account=acc)

    def _against(self, rows, col, sec, why, sign):
        """The balances turned a row round: its own column or sign says the other way. When a row above it is missing and was exactly twice as much the other way, the balances fit like that too,
        so they don't settle it: both have to agree."""
        odd = {i for i in rows if why[i] == -1}
        groups = collections.defaultdict(list)
        for i in rows:
            if i in self.spot:
                groups[col.get(i, ''), self.spot[i].mark or '', sec.get(i, '')].append(i)
        ways = {k: sum(sign[i] for i in g) for k, g in groups.items()}
        for k, g in groups.items():
            few = [i for i in g if sign[i] * ways[k] < 0] if ways[k] else g if len(g) > 1 else []
            pure = [len(groups[j]) for j in groups if j[0] == k[0] and j[1] != k[1] and abs(ways[j]) == len(groups[j])]
            if few and (pure and (len(few) * 4 <= len(g) or max(pure) > 1) or len(few) * 4 <= len(g) and (k[0] in ('in', 'out') or k[1])):
                odd |= set(few)
        for i in sorted(odd):
            self.doubt('way', 'Its column or sign on the page says money %s, and the balances around it say money %s. A row near it may be missing.' % (('out', 'in') if sign[i] > 0 else ('in', 'out')), [i], self.tx[i]['page'])

    def _first(self, rows, p, col, why, words, sign):
        """No balance is printed before the first rows, so theirs prove nothing about which way they went: it has to show on the page."""
        if p['ok'] != 'chain' or p.get('open'):
            return
        out = lambda j: self.spot[j].mark in ('-', 'DR')
        for i in rows:
            if i in p['each']:
                break
            if i in self.spot and why[i] != 1 and words[i] != sign[i]:
                mates = [j for j in rows if j in p['each'] and j in self.spot and col.get(j) == col.get(i)]
                own, other = {sign[j] for j in mates if self.spot[j].mark == self.spot[i].mark}, {sign[j] for j in mates if out(j) != out(i)}
                m = self.spot[i].mark
                ok = (not own or own == {sign[i]}) and (m and own or other == {-sign[i]} or not mates and not p['card'] and m and (sign[i] < 0) == out(i))
                if not ok or words[i] == -sign[i] and not m:
                    self.doubt('way', 'No balance is printed before this row, and nothing shows whether it is money in or money out. We read it as money %s.' % ('in' if sign[i] > 0 else 'out'), [i], self.tx[i]['page'])
            if self.tx[i].get('balance') is not None:
                break

    def two_amounts(self):
        """Two amounts on the line of a row: 'USD Amount' and 'EUR Amount'. Which one counts must show, or taking the wrong one must break the sum."""
        for acc, p in self.proof.items():
            rows = [i for i in p.get('rows') or [] if i in self.spot and i not in p.get('each', ())]
            a = next((a for a in self.sm.get('accounts') or [] if a.get('account') == acc), self.sm)
            own, odd, wrong = a.get('currency') or self.sm.get('currency'), {}, []
            for i in rows:
                t = self.spot[i]
                ws = self.lines[t.page][t.line]['w']
                h = next((h for h in reversed(self.heads) if h[0] == t.page and h[1] < t.line), None)
                bal = next((u for u in reversed(self.at[t.page, t.line]) if u is not t and self.tx[i].get('balance') is not None and round(abs(self.tx[i]['balance']) * 100) in u.vals), None)       # (another one can be the same number)
                for u in self.at[t.page, t.line]:
                    if u.vals == {0} and t.vals != {0}:
                        continue        # 0.00 in the column that isn't used
                    if u is t or u.used is not None or u.cur and own and u.cur != own or u.vals & t.vals:
                        continue
                    if u is bal:
                        continue
                    lo, hi = min(u.n, t.n), max(u.n, t.n)
                    names = [self._named(h, x) for x in (t, u)] if h else ['', '']
                    if u.n < t.n and not re.search(r'\b(amounts?|amt|value|total|billed|debits?|credits?)\b|[$€£¥₹]', names[1], re.I) and any(re.search(r'[^\W\d_]{2}', w.t) and w.t.upper() not in _ISO and w.t.upper() not in ('CR', 'DR') for w in ws[lo + 1:hi]):
                        continue        # a number in the middle of the description
                    codes = [{c for c in re.findall(r'\b[A-Z]{3}\b', n) if c in _ISO} | {v for k, v in _CODE.items() if len(k) == 1 and k in n} for n in names]
                    if own and codes[0] == {own} and codes[1] != {own}:
                        continue
                    if h and re.search(r'\b(balance|bal|available|limit|rate|points|qty|quantity|units|tax|vat|gst|original|foreign|local|merchant|ref|reference|number|no|cheque|check)\b', names[1], re.I) and not re.search(r'\b(original|foreign|local|merchant)\b', names[0], re.I):
                        continue
                    if h and not names[1] and names[0] and hi - lo > 1 + sum(w.t.upper() in ('CR', 'DR') or w.t in '$€£' for w in ws[lo + 1:hi]):
                        continue        # under no heading: a part of the description
                    if own and codes[0] != {own} and (codes[1] == {own} or codes[0] and not codes[1]) or re.search(r'\b(original|foreign|local|merchant)\b', names[0], re.I):
                        wrong.append(i)
                    odd[i] = [abs(min(t.vals) - v) for v in u.vals]
            free = []        # no balance is printed before these rows: nothing tests their amounts
            if not p.get('open'):
                for i in rows:
                    free.append(i)
                    if self.tx[i].get('balance') is not None:
                        break
            if odd and (wrong or not p.get('ok') or set(free) & set(odd) or self._cancel(list(odd.values()))):
                self.doubt('row', 'Two amounts are printed on its line, and nothing shows which of them counts. Check that ours is the one in the currency of the account.', list(odd), self.tx[min(odd)]['page'], ask=bool(p.get('ok')))

    def _named(self, h, t):
        """The words of the heading above an amount."""
        l = self.lines[h[0]][h[1]]
        groups = []
        for w in l['w']:
            if groups and w.x0 - groups[-1][-1].x1 < 1.5 * (w.y1 - w.y0):
                groups[-1].append(w)
            else:
                groups.append([w])
        far = lambda g: min(abs(t.x1 - g[-1].x1), abs(t.x0 - g[0].x0), abs((t.x0 + t.x1) / 2 - (g[0].x0 + g[-1].x1) / 2))
        best = min(groups, key=far)
        return ' '.join(w.t for w in best) if far(best) < 40 else ''

    def _settled(self, rows, p, why, alike, sign, con):
        """With the opening and the closing balance printed, a wrong direction needs others that cancel it. Rows printed alike and
        read alike count as one; every row that something speaks against, or that is printed like rows of the other way, on its own."""
        if p.get('gap') is None or p['ok'] != 'sum' or any(i not in self.spot for i in rows):
            return False
        cents, alone, units = lambda i: round(self.tx[i]['amount'] * 100), set(con) | {i for i in rows if why[i] == -1}, []
        for g in alike.values():
            g = [i for i in g if i not in alone]
            if len({sign[i] for i in g}) > 1:
                alone.update(g)
            elif g:
                units.append(sum(cents(i) for i in g))
        units += [cents(i) for i in alone if i not in p['each']]
        sums = set()
        for v in units:
            new = {v} | {x + v for x in sums}
            if 0 in new:
                return False
            sums |= new
            if len(sums) > 60000:
                return False
        return True

    def _owed_minus(self, rows, acc, words, sign, why):
        """'Neuer Saldo 566,20-', 'SHOP 18,20-', 'PAYMENT THANK YOU 80,00': every row goes the way of its own mark, the sums lead from one
        balance below zero to the other, and what is plainly a payment or a refund carries no minus."""
        a = next((a for a in self.sm.get('accounts') or [] if a.get('account') == acc), self.sm)
        o, c = a.get('openingBalance'), a.get('closingBalance')
        if None in (o, c) or max(o, c) >= 0 or any(i not in self.spot or self.spot[i].mark not in (None, '', '+', '-') or (self.spot[i].mark == '-') != (sign[i] < 0) or why[i] == -1 for i in rows):
            return False
        plainly = [i for i in rows if words[i] == 1 and re.search(r'thank\s*you|\bauto\W?pay\b|\brefund|\breturns?\b|\breversal|\bpayment\s+received', self.tx[i]['description'] or '', re.I)]
        return round(o * 100) + sum(round(self.tx[i]['amount'] * 100) for i in rows) == round(c * 100) and bool(plainly) and all(sign[i] > 0 for i in plainly) and any(sign[i] < 0 for i in rows)

    def _credit_side(self, acc):
        """Are this card's balances printed below zero, as an account with the bank would print them?"""
        a = next((a for a in self.sm.get('accounts') or [] if a.get('account') == acc), self.sm)
        return min(a.get('openingBalance') or 0, a.get('closingBalance') or 0, *[t.get('balance') or 0 for t in self.tx if acc is None or t.get('account') == acc]) < 0

    def _all_minus(self, rows, col, c):
        t = [self.spot[i].mark for i in rows if i in self.spot and col.get(i) == c]
        return bool(t) and sum(1 for m in t if m == '-') * 2 > len(t)

    def _one_way(self, rows, p, alike):
        """Rows without any mark, between two printed balances: settled when only one choice of in and out fits."""
        g = [i for v in alike.values() if len({self.tx[i]['amount'] > 0 for i in v}) > 1 for i in v]
        if not g or p.get('gap') is None or len(g) > 22 or not p['way']:
            return set()
        want = round(p['gap'] * p['way'] * 100) - sum(round(self.tx[i]['amount'] * 100) for i in rows if i not in g)
        n = collections.Counter({0: 1})
        for i in g:
            v = round(abs(self.tx[i]['amount']) * 100)
            m = collections.Counter()
            for k, c in n.items():
                m[k + v] += c; m[k - v] += c
            n = m
            if len(n) > 60000:
                return set()
        return set(g) if n[want] == 1 else set()

    def _left_balance(self, rows):
        """Is there a sign that the running balance is credit left rather than money owed?"""
        for _, _, roles in self.heads:
            if any(r[0] == 'left' for r in roles):
                return True
        for ls in self.lines:
            for l in ls:
                if re.search(r'\bbalance\b.{0,40}\b(available|remaining|left|unused)\b|\b(credit\s+left|remaining\s+credit)\b', l['t'], re.I):
                    return True
        # it starts at the credit limit and falls
        cap = [v for ls, pi in zip(self.lines, range(len(self.lines))) for li, l in enumerate(ls) if re.search(r'\bcredit\s+(limit|line)\b', l['t'], re.I) for t in self.at[pi, li] for v in t.vals]
        bal = [abs(self.tx[i]['balance']) for i in rows if self.tx[i].get('balance') is not None]
        if cap and bal and self.card:
            down = sum(1 for i in rows if self.tx[i].get('balance') is not None)
            top = max(cap) / 100
            if max(bal) > top * 0.5 and max(bal) <= top + E0:
                return True
        return False

    # ---- what the statement is, whose, and in what money
    def kind(self):
        sm = self.sm
        if sm.get('cardOrBank') == 'ask':
            self.doubt('type', 'The statement does not say whether it is a credit card or a bank account.' if sm.get('askAbout') != 'signs' else 'The statement does not show what a minus means.', [])
            return
        accts = sm.get('accounts') if isinstance(sm.get('accounts'), list) else None
        if not accts and self.spot:
            # another kind of account that starts among the rows: two accounts read as one
            at = {(t.page, t.line) for t in self.spot.values()}
            mid = [l['t'] for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if min(at) < (pi, li) < max(at) and (pi, li) not in at and not self.at[pi, li] and len(l['w']) <= 8]
            card = sm.get('statementType') == 'credit card'
            other = [t for t in mid if (_ACCOUNT if card else _CARDNAME).search(t)]
            if other or 'seems to hold' in (sm.get('reconcileNote') or ''):
                self.doubt('account', 'A credit card and a bank account seem to have been read as one account' + (f': "{other[0][:80]}"' if other else '') + '.', [], None)
        used, end = {(t.page, t.line) for t in self.spot.values()}, (-1, -1)
        for a in accts or [sm]:
            mine = [(t.page, t.line) for i, t in self.spot.items() if not accts or self.tx[i].get('account') == a.get('account')]
            if not mine:
                continue
            start, end = end, max(mine)         # its heading stands between the last row of the account before and its own rows
            if a.get('cardOrBank') in ('card', 'bank') or not accts and sm.get('cardOrBank'):
                continue
            here = [l['t'] for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if (pi, li) not in used and (not accts or start < (pi, li) < end)]
            say, bank = [t for t in here if _CARDISH.search(t)], [t for t in here if _BANKISH.search(t)]
            card, name = a.get('statementType', sm.get('statementType')) == 'credit card', f"Account {a['account']} was" if accts and a.get('account') else 'It was'
            if not card and say and not bank:
                self.doubt('type', f'{name} read as a bank account, but it also reads like a credit card: "%s"' % say[0][:80], [], account=a.get('account'))
            elif card and bank and not say:
                self.doubt('type', f'{name} read as a credit card, but it also reads like a bank account: "%s"' % bank[0][:80], [], account=a.get('account'))
            else:
                # printed balances fit both ways round, a card's and a bank account's: something must show which it is
                own = [i for i in self.spot if not accts or self.tx[i].get('account') == a.get('account')]
                if self.proof.get(a.get('account') if accts else None, {}).get('ok') and not any(self._word(i) * self.tx[i]['amount'] > 0 for i in own if self.tx[i].get('amount')):
                    top, skip = [], start != (-1, -1)
                    for pi, ls in enumerate(self.lines):
                        for li, l in enumerate(ls):
                            if (start < (pi, li) < min(mine) or not accts and (pi, li) > max(mine)) and (pi, li) not in used:
                                skip = skip and not self.at[pi, li]     # what follows the last row of the account before may be the rest of its description
                                if not skip:
                                    top.append(l['t'])
                    # 'CR' beside every balance is money that the customer has, on a card too: a balance that falls is money out
                    ends = [self.lines[self.spot[i].page][self.spot[i].line]['t'] for i in own if self.tx[i].get('balance') is not None]
                    if not card and len(ends) > 1 and all(self.tx[i]['balance'] > 0 for i in own if self.tx[i].get('balance') is not None) and all(re.search(r'\d[.,]\d\d\s*CR\W*$', t, re.I) for t in ends):
                        continue
                    if not any((_CARDISH if card else _BANKISH).search(t) for t in top):
                        self.doubt('type', f'{name} read as a {"credit card" if card else "bank account"}, but nothing printed shows that. If it is the other kind, money in and money out change places.', [], account=a.get('account'))

    def _totals_each(self):
        """The same for a file with several accounts: what is printed between two of them must fit one of the two. One that fits neither is a row lost, or read into the wrong account."""
        order, at = [], sorted((t.page, t.line, i) for i, t in self.spot.items())
        for *_, i in at:
            a = self.tx[i].get('account')
            if not order or order[-1][0] != a:
                order.append((a, []))
            order[-1][1].append(i)
        if len({a for a, _ in order}) != len(order):
            return          # rows of one account among those of another: asked elsewhere
        cents = lambda i: round((self.tx[i]['amount'] or 0) * 100)
        have = [{k: {sum(max(0, s * cents(i)) for i in own), sum(max(0, s * cents(i)) for i in own if not self.tx[i].get('pending'))} for k, s in (('in', 1), ('out', -1))} for _, own in order]
        accts = {a.get('account'): a for a in self.sm['accounts']}
        rowat = [x[:2] for x in at]
        ends_ = {k: str(accts.get(a, {}).get('accountEnding') or '') for k, (a, _) in enumerate(order)}
        whose = None       # the account that a line names, until the next row: a list of them all can stand before or after the rows
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                if (pi, li) in rowat:
                    whose = None
                elif not self.at[pi, li]:
                    said = [k for k, no in ends_.items() if len(no) == 4 and list(ends_.values()).count(no) == 1 and re.search(r'\d*%s(?!\d)' % no, re.sub(r'(?<=\d)[ -](?=\d)', '', l['t']))]
                    whose = said[0] if len(said) == 1 else whose
                if (pi, li) in rowat or len(self.at[pi, li]) != 1 or self.dates[pi][li] or len(l['w']) > 9:
                    continue
                n = sum(1 for own in order if (self.spot[own[1][0]].page, self.spot[own[1][0]].line) < (pi, li)) - 1       # the account whose rows started last
                v = min(map(abs, self.at[pi, li][0].vals))
                if n >= 0 and re.match(r'\W*(?:(?:your|total)\s+)?(?:(?:closing|ending|new|final|statement)\s+)+balance\b', l['t'], re.I):
                    ends = [accts.get(order[k][0], {}).get('closingBalance') for k in ((whose,) if whose is not None else (n, n + 1)) if k < len(order)]
                    if None not in ends and len(accts) > 1 and all(a.get('closingBalance') is not None for a in accts.values()) and v == abs(round(sum(a['closingBalance'] for a in accts.values()) * 100)):
                        continue        # all accounts together
                    if None not in ends and v not in {round(abs(e) * 100) for e in ends}:
                        self.doubt('sum', f'"{l["t"][:80]}" is printed, and our rows of that account end at {ends[0]:,.2f}. A row may be missing.', [], None, account=order[n][0])
                        return
                way = 'in' if _TOTAL_IN.match(l['t']) else 'out' if _TOTAL_OUT.match(l['t']) else None
                near = [whose] if whose is not None else [k for k in (n, n + 1) if 0 <= k < len(order)]
                if way and not _NOTTOTAL.search(l['t']) and not any(v in have[k][way] for k in near) and v > max(max(have[k][way]) for k in near) and v not in {sum(max(h[way]) for h in have), sum(min(h[way]) for h in have)}:
                    self.doubt('compare', f'"{l["t"][:80]}" is printed, and our rows of money {way} beside it come to {max(max(have[k][way]) for k in near) / 100:,.2f}. A row may be missing, or go the other way.', [i for k in near for i in order[k][1]], pi + 1, account=order[near[-1]][0])
                    return

    def open_end(self):
        """A balance beside every row proves the rows in between, not that the first and the last one are here. The page must print where they start and end:
        when it prints one of the two, or a balance that fits neither, a row at that end may be missing."""
        sm = self.sm
        if len(sm.get('accounts') or []) > 1 or len(self.tx) < 2 or sum(1 for t in self.tx if t.get('balance') is not None) * 2 < len(self.tx) or any(d['kind'] in ('gap', 'compare') for d in self.doubts):
            return
        op, cl = sm.get('openingBalance'), sm.get('closingBalance')
        if op is None or cl is None:
            return
        op, cl = abs(round(op * 100)), abs(round(cl * 100))
        rows = {(t.page, t.line) for t in self.spot.values()}
        said, free = set(), []
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                if (pi, li) not in rows:
                    for t in self.at[pi, li]:
                        said |= {abs(v) for v in t.vals}
                    if _BAL.search(l['t']) and not _OTHERBAL.search(l['t']) and len(l['w']) < 16:
                        free += [(pi, l['t'], {abs(v) for v in t.vals}) for t in self.at[pi, li]]
        first, last = op in said or not op, cl in said or not cl
        if first and last:
            return
        odd = [x for x in free if not x[2] & (self.known | {op, cl})]
        if odd:
            self.doubt('gap', f'"{odd[0][1][:80]}" is printed, and our rows don\'t start or end there. A row may be missing.', [], odd[0][0] + 1, ask=True)
        elif first != last:
            self.doubt('gap', f"The page prints the balance at the {'start' if first else 'end'} but none at the {'end' if first else 'start'}, so nothing shows whether the {'last' if first else 'first'} rows are here.", [], len(self.lines) if first else 1, ask=True)

    def pages_gone(self):
        """'Page 1 of 3' and 'Page 2 of 3', and no page 3: what stood there is missing, unless the rows add up to the closing balance that is printed."""
        runs, bare, plain = [], 0, []
        for pi, ls in enumerate(self.lines):
            m = next((m for l in ls if len(l['w']) < 9 for m in [_PAGE_NO.search(l['t'])] if m), None)
            if m and 0 < int(m[1]) <= int(m[2]) < 200:
                n, of = int(m[1]), int(m[2])
                if not runs or runs[-1][0] != of or n in runs[-1][1]:
                    runs.append((of, set(), pi))
                runs[-1][1].add(n)
            elif n := next((int(m[1]) for l in ls for m in [re.fullmatch(r'\W*(?:.{0,40}\s)?page\s+(\d{1,2})\W*', l['t'], re.I)] if m), 0):
                plain.append(n)
                bare += 1
            else:
                bare += 1        # a page without a number can be the one that seems to be missing
        accts = self.sm.get('accounts') if isinstance(self.sm.get('accounts'), list) else [self.sm]
        ends = {abs(round(a['closingBalance'] * 100)) for a in accts if a.get('closingBalance') is not None}
        said = {v for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if _ENDS.search(l['t']) for t in self.at[pi, li] for v in map(abs, t.vals)}
        if plain and not runs and self.tx and len(plain) == len(self.lines) and (gone := sorted(set(range(1, max(plain) + 1)) - set(plain))):
            self.doubt('gap', f"The pages of this file carry the numbers {', '.join(map(str, plain[:8]))}. Page {gone[0]} is missing. If transactions stand there, they are missing here too.", [], 1, ask=True)
            return
        for of, got, pi in runs:
            gone = sorted(set(range(1, of + 1)) - got)
            if len(gone) > bare and self.tx and not (ends and ends <= said and self.sm.get('reconciled')):
                self.doubt('gap', f"This file has {len(got)} of the statement's {of} pages. {'Page' if len(gone) == 1 else 'Pages'} {', '.join(map(str, gone[:5]))}{' and more' if len(gone) > 5 else ''} {'is' if len(gone) == 1 else 'are'} missing. If transactions stand there, they are missing here too.", [], pi + 1, ask=True)
                return

    def empty_part(self):
        """'Beginning balance 100.00' and 'Ending balance 80.00' with no row that belongs to them: a month or an account whose rows were not read."""
        rowat, parts = {(t.page, t.line) for t in self.spot.values()}, []       # [amount it starts from, amounts it ends on, has rows, page, text]
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                if (pi, li) in rowat:
                    if parts:
                        parts[-1][2] = True
                    continue
                ts = self.at[pi, li]
                if len(ts) != 1 or len(l['w']) > 14 or not (m := re.match(r'\W*(?:your\s+)?(?:(opening|beginning|previous|starting)|(closing|ending|new))\s+(?:statement\s+)?balance\b', l['t'], re.I)):
                    continue
                v = min(map(abs, ts[0].vals))
                if m[1] and (not parts or parts[-1][0] != v):
                    parts.append([v, set(), False, pi, l['t']])
                elif m[2] and parts:
                    parts[-1][1].add(v)
        full = {x[0] for x in parts if x[2]}
        accts = self.sm.get('accounts') if isinstance(self.sm.get('accounts'), list) else []
        if accts and all(a.get(k) is not None for a in accts for k in ('openingBalance', 'closingBalance')):       # what all accounts hold together
            both = [abs(round(sum(a[k] for a in accts) * 100)) for k in ('openingBalance', 'closingBalance')]
            parts = [x for x in parts if not (x[0] == both[0] and both[1] in x[1])]
        for v, ends, rows, pi, text in parts:
            if self.spot and not rows and v not in full and ends and v not in ends:
                self.doubt('missed', f'"{text[:80]}" is printed with another balance to end on, and no row was read between them. Rows of that part are missing.', [], pi + 1, ask=True)
                return

    def printed_totals(self):
        """'Total Purchases 105.00' over rows that come to something else: a row is missing, went the other way or was counted twice.
        Balances alone can't show that when the rows cancel each other."""
        if isinstance(self.sm.get('accounts'), list):
            self._totals_each()
            return
        if not all(p.get('ok') for p in self.proof.values()):
            return
        cents = [(round((t['amount'] or 0) * 100), bool(t.get('pending'))) for t in self.tx]
        have = {k: {sum(max(0, s * v) for v, p in cents), sum(max(0, s * v) for v, p in cents if not p)} for k, s in (('in', 1), ('out', -1))}      # some banks count pending rows
        at = sorted((t.page, t.line, i) for i, t in self.spot.items())
        rowat, seen = {x[:2] for x in at}, {'in': [], 'out': []}
        other = []          # the other sums of a summary: 'Checks paid 500.00', 'Fees 8.00'
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                if (pi, li) in rowat or not self.at[pi, li] or self.dates[pi][li] or len(l['w']) > 9 or _NOTTOTAL.search(l['t']):
                    continue
                way = 'in' if _TOTAL_IN.match(l['t']) else 'out' if _TOTAL_OUT.match(l['t']) else None
                v = min(map(abs, self.at[pi, li][0].vals)) if len(self.at[pi, li]) == 1 else None
                if way and v is not None:
                    seen[way].append((pi, li, l['t'], v))
                else:
                    other += [min(map(abs, t.vals)) for t in self.at[pi, li]]
        for way, got in seen.items():
            for pi, li, text, v in got:
                if v in have[way]:
                    continue
                if v < min(have[way]):
                    if not self.card and re.search(r'\bcharges\b', text, re.I):
                        continue        # a bank's own charges, not all that was spent
                    # a part of the whole: it needs the other parts beside it, or the rows right above or below it
                    rest = {0}
                    for u in other + [g[3] for g in got if g[:2] != (pi, li)]:
                        rest |= {r + u for r in rest if len(rest) < 20000}
                    if any(h - v in rest for h in have[way]):
                        continue
                    amt = [max(0, (1 if way == 'in' else -1) * cents[i][0]) for *_, i in at]
                    k = sum(1 for x in at if x[:2] < (pi, li))
                    run = lambda xs: any(v == sum(xs[:n]) for n in range(1, len(xs) + 1))
                    if k and (run(amt[:k][::-1]) or run(amt[k:])):
                        continue
                    why = 'A row may be in the table twice, or go the other way.'
                else:
                    why = 'A row may be missing, or go the other way.'
                self.doubt('compare', f'"{text[:80]}" is printed, and our rows of money {way} come to {max(have[way]) / 100:,.2f}. {why}', list(range(len(self.tx))), self.tx[0]['page'])
                return

    def twice(self):
        """Rows printed again further down, in a detail or a summary: a fee and its refund cancel each other, so no sum shows it."""
        at = collections.defaultdict(list)
        for i, t in self.spot.items():
            at[self.tx[i].get('account')].append((t.page, t.line, i))
        for acc, rows in at.items():
            rows.sort()
            p = self.proof.get(acc, self.proof.get(None)) or {}
            a = next((a for a in self.sm.get('accounts') or [] if a.get('account') == acc), self.sm)
            op, cl, odd = a.get('openingBalance'), a.get('closingBalance'), set()
            cents = {i: round((self.tx[i]['amount'] or 0) * 100) for *_, i in rows if not self.tx[i].get('pending')}
            whole = sum(cents.values())
            if op is not None and cl is not None:
                for pi in range(rows[0][0], rows[-1][0] + 1):
                    for li, l in enumerate(self.lines[pi]):
                        if not rows[0][:2] < (pi, li) < rows[-1][:2] or not self.at[pi, li] or not re.search(r'\b(opening|closing|ending|beginning|starting|previous|new|final)\s+(statement\s+)?balance\b', l['t'], re.I):
                            continue
                        if not any(round(abs(b) * 100) in t.vals for t in self.at[pi, li] for b in (op, cl)):
                            continue
                        up, down = [i for *x, i in rows if tuple(x) < (pi, li)], [i for *x, i in rows if tuple(x) > (pi, li)]
                        su, sd = (sum(cents.get(i, 0) for i in g) for g in (up, down))
                        if sd == 0 and su == whole and (whole or len(down) <= len(up)):
                            odd |= set(down)
                        elif su == 0 and sd == whole:
                            odd |= set(up)
            # a whole table of rows that all stand in the tables above it as well, and that change nothing in the sum
            tables = collections.OrderedDict()
            for pi, li, i in rows:
                tables.setdefault(max((h[:2] for h in self.heads if h[:2] < (pi, li)), default=None), []).append((pi, li, i))
            key = lambda i: (self.tx[i]['date'], cents.get(i), ' '.join(_norm(self.tx[i]['description'] or '')))
            above = collections.Counter()
            for g in tables.values():
                keys = collections.Counter(key(i) for *_, i in g)
                if above and sum(cents.get(i, 0) for *_, i in g) == 0 and all(above[k] >= n for k, n in keys.items()):
                    odd |= {i for *_, i in g}
                else:
                    above += keys
            # the last rows of a page printed again at the top of the next one
            ks, again = [key(i) for *_, i in rows], set()
            for n in range(2, len(ks) // 2 + 1):
                for j in range(n, len(ks) - n + 1):
                    if rows[j][0] > rows[j - 1][0] and ks[j] == ks[j - n] and ks[j:j + n] == ks[j - n:j] and len(set(ks[j:j + n])) > 1 and sum(cents.get(i, 0) for *_, i in rows[j:j + n]) == 0:
                        again |= {i for *_, i in rows[j:j + n]}       # (their running balances come out right a second time as well)
            # a payment and what gave it back, printed once more under other days: the balances come out right a second time
            bare_ = lambda i: (cents.get(i), ' '.join(_norm(self.tx[i]['description'] or '')))
            ks = [bare_(i) for *_, i in rows]
            for j in range(2, len(ks) - 1):
                if ks[j][0] and ks[j][0] == -(ks[j + 1][0] or 0) and all(re.search(r'\d{2}', k[1]) for k in ks[j:j + 2]) and any(ks[m:m + 2] == ks[j:j + 2] for m in range(j - 1)):
                    again |= {i for *_, i in rows[j:j + 2]}
            # the same check or the same numbers once more, whatever words stand beside them ('HOTEL FERN TXN ID 7429', 'HF LODGING 7429')
            order = [i for *_, i in rows if not self.tx[i].get('pending')]
            same = lambda a, b: (self.tx[a]['date'], cents.get(a)) == (self.tx[b]['date'], cents.get(b)) and bool(cents.get(a)) and (2 if lone(a, b, 0) else 1 if lone(a, b, 1) else 0)
            # (a number that comes back on other days or with other amounts is a shop's or a company's)
            many = collections.defaultdict(set)
            for i in order:
                for v in self.ids[i][0] | self.ids[i][1]:
                    many[v].add((self.tx[i]['date'], abs(cents.get(i) or 0)))
            lone = lambda a, b, k: any(len(many[v]) == 1 for v in self.ids[a][k] & self.ids[b][k])
            by = collections.defaultdict(list)
            for n, i in enumerate(order):
                for m in by[self.tx[i]['date'], cents.get(i)]:
                    s = same(order[m], i)
                    if s == 2 or s and (m + 1 < n and n + 1 < len(order) and same(order[m + 1], order[n + 1]) or m and n - 1 > m and same(order[m - 1], order[n - 1])):
                        again.add(i)
                by[self.tx[i]['date'], cents.get(i)].append(n)
            for pi, li, i in rows:
                if i not in odd and self.under_recap(pi, li):
                    odd.add(i)
            odd = sorted(i for i in odd | again if (i in again or i not in p.get('each', ())) and not self.tx[i].get('pending'))
            if odd:
                self.doubt('row', 'It stands apart from the other rows, and the printed balances are reached without it. It may be a detail or a copy of rows that are already in the table. If so, delete it.', odd, self.tx[odd[0]]['page'], ask=True)

    def numbers(self):
        """The number of a row that only the heading of its column names ('Check No.', 'Transaction ID'): review.js compares it with the rows of other files."""
        self.ids = {}
        for i, t in self.spot.items():
            h = next((h for h in reversed(self.heads) if h[0] == t.page and h[1] < t.line), None) or next((h for h in reversed(self.heads) if h[0] < t.page), None)
            ws, got = self.lines[t.page][t.line]['w'], []
            x = f"{self.tx[i].get('description') or ''} {self.tx[i].get('reference') or ''}".upper()
            for name, *_ in self._phrases(h) if h else ():
                kind = next((k for k, rx in _IDCOLS if rx.match(name)), None)
                if not kind and re.match(r'\W*(?:check\W*/?\W*)?(?:serial|item|doc\w*|instrument|slip|voucher)?\W*(?:no|nr|num|number|#)\W*$', name, re.I):
                    kind = 'check' if re.search(r'\b(check|cheque|chq|chk)\b', x + ' ' + name, re.I) else 'ref'        # 'Serial Number' beside 'CHECK PAID'
                cell = kind and self._cell(h, re.compile(re.escape(name) + '$'), t.page, t.line, [k for k in range(len(ws)) if k != t.n and not any(d[0] <= k < d[0] + d[1] for d in self.dates[t.page][t.line])])
                v = re.sub(r'[^A-Z0-9]', '', cell[0].upper()) if cell else ''
                if len(v) > (kind != 'check') and len(cell[0].split()) < 4 and not re.fullmatch(r'0+', v):
                    got.append(f'{kind}:{v.lstrip("0") if kind == "check" else v}')
            self.tx[i].pop('numberIs', None)
            if got:
                self.tx[i]['numberIs'] = got
            for m in _IDWORDS.finditer(x):
                got = got + [('check:' + m['n'].lstrip('0')) if m['c'] else 'id:' + re.sub(r'[^A-Z0-9]', '', m['v'])]
            self.ids[i] = set(got), {w for w in re.findall(r'[A-Z0-9]{6,}', x) if len(re.findall(r'\d', w)) > 3}

    def under_recap(self, pi, li):
        for k in range(li - 1, -1, -1):
            l = self.lines[pi][k]
            if any(t.used is not None for t in self.at[pi, k]):
                continue
            if _RECAP.search(l['t']) and len(l['w']) <= 12:
                return True
            if self.at[pi, k] or re.search(r'\b(transactions|activity|deposits|withdrawals|purchases|payments)\b', l['t'], re.I) and not any(h[:2] == (pi, k) for h in self.heads):
                return False
        return False

    def _phrases(self, h):
        """The headings of a table's columns, 'Account Number' as one: [(words as text, left, right)]"""
        out = []
        for w in self.lines[h[0]][h[1]]['w']:
            if out and w.x0 - out[-1][2] < 0.9 * (w.y1 - w.y0):
                out[-1] = (out[-1][0] + ' ' + w.t, out[-1][1], w.x1)
            else:
                out.append((w.t, w.x0, w.x1))
        return out

    def _cell(self, h, rx, pi, li, free):
        """What a line has under the heading that rx names: (its words, the words that touch them on the left), or None without such a column. Left, right or in the middle of the column."""
        cols = self._phrases(h)
        n = next((n for n, c in enumerate(cols) if rx.match(c[0])), None)
        if n is None:
            cols = [(w.t, w.x0, w.x1) for w in self.lines[h[0]][h[1]]['w']]
            n = next((n for n, c in enumerate(cols) if rx.match(c[0])), None)
            if n is None:
                return None
        _, x0, x1 = cols[n]
        end, ws = cols[n + 1][1] - 4 if n + 1 < len(cols) else 1e9, self.lines[pi][li]['w']
        in_ = [k for k in free if ws[k].x0 < end and (ws[k].x0 >= x0 - 4 or ws[k].x1 > x0 - 2 and (abs(ws[k].x1 - x1) < 6 or ws[k].x1 >= x1 or abs(ws[k].x0 + ws[k].x1 - x0 - x1) < 20))]
        more = []
        while in_ and (k := (more or in_)[0] - 1) in free and ws[k + 1].x0 - ws[k].x1 < 0.9 * (ws[k].y1 - ws[k].y0):
            more.insert(0, k)
        return ' '.join(ws[k].t for k in in_), ' '.join(ws[k].t for k in more)

    def _second_day(self, pi, li):
        """Where a row's second date starts, when it begins with two: '01/04  01/05  FEE'."""
        d, ws = self.dates[pi][li], self.lines[pi][li]['w']
        return ws[d[1][0]].x0 if len(d) > 1 and d[0][0] == 0 and d[1][0] == d[0][1] else None

    def _states(self):
        """What a row says about itself in a column 'Status', by a mark or letter that a note explains, or in a word that stands alone. -> (rows to ask about, groups that must not come to nothing)"""
        ask, groups, own = set(), collections.defaultdict(set), {(t.page, t.line): i for i, t in self.spot.items()}
        found = collections.defaultdict(list)      # '*' or 'A' -> where a note says what it means, and what
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                if (pi, li) in own:
                    continue
                if _MARKBAD.search(l['t']) and not self.dates[pi][li]:       # 'Items marked * remain pending', 'Asterisk = pending', '* Card holds: $70.00'
                    for mark in {m[1] for m in re.finditer(r'''(?:^|[\s"'(\[])([*†‡§¶^~°]{1,3})(?=$|[\s"')\].,:=])''', l['t'])} | ({'*'} if re.search(r'\basterisk', l['t'], re.I) else set()) | ({'†'} if re.search(r'\bdagger', l['t'], re.I) else set()):
                        found[mark].append((pi, l['t']))
                if self.at[pi, li]:
                    continue
                m = re.match(r'^\W*?([*†‡§¶#^~+°]+|\(?\d\)|[¹²³])\s*([^\W\d_].*)', l['t'])
                if m:
                    found[m[1]].append((pi, m[2]))
                m = re.match(r'^\s*[(\[]([A-Z]{1,3})[)\]]\s*([^\W\d_].*)', l['t'])     # '(E) Not yet posted'
                if m:
                    found[m[1]].append((pi, m[2]))
                for m in re.finditer(r"(?:^|[\s,;(])['\"]?([A-Z]{1,3}|[*†‡§¶#^~+°]+)['\"]?\s*(?:=|:|[-–—]|\bmeans\b|\bindicates?\b)\s*([^\W\d_](?:(?!\s+['\"]?[A-Z]{1,3}['\"]?\s*[=:])[^=;,:])*)", l['t']):
                    found[m[1]].append((pi, m[2]))
        # a mark that some rows carry: its note either says something harmless, or the reader decides. A letter can be any code, so only words of doubt count there
        waits = lambda x, mark='A': not (_ABOUTPAPER.search(x) and not _WAITING.search(x)) and bool(_MARKBAD.search(x) and not re.match(r'\w', mark) or _WAITING.search(x) or _WAITS.match(x) or _STATED.match(x) or _UNDONE.search(x) or _UNSURE.search(x) or not re.match(r'\w', mark) and not _HARMLESS.search(x))
        def notes_of(page):
            """What the marks mean on this page: the note on it goes before one further on, and that before one further back. Of two on one page, the one that says 'pending' counts."""
            out = {}
            for mark, at in found.items():
                near = min((pi - page if pi >= page else 1000 + page - pi) for pi, _ in at)
                said = [x for pi, x in at if (pi - page if pi >= page else 1000 + page - pi) == near]
                out[mark] = next((x for x in said if waits(x, mark)), said[0])
            return out
        legend = {pi: notes_of(pi) for pi in {pi for pi, _ in own}}
        avail = any(re.search(r'\bavail\w*', self.lines[h[0]][h[1]]['t'], re.I) and not re.search(r'\b(ledger|book|booked|posted|actual|current|closing)\s+bal', self.lines[h[0]][h[1]]['t'], re.I) for h in self.heads if any(p == h[0] and l > h[1] for p, l in own)) and any(t.get('balance') is not None for t in self.tx)

        def counts(text):
            """'Your balance includes pending transactions': one sentence at a time, without 'not affected by' or 'posted only', and not where it speaks of an available balance that isn't the one beside the rows."""
            for x in re.split(r'[.;!]\s+|[.;!]$', text):
                x = re.sub(r"\b((?:have|has|had|are|is|were|was)\s+)?(?:not|n't)\s+(?:yet\s+)?(?:been\s+)?(?:posted|cleared|settled|booked|finali[sz]ed)(?:\s+yet)?\b", lambda m: ('are ' if m[1] else '') + 'unposted', x, flags=re.I)
                m = _INCLUDES.search(x) or _COUNTED.search(x)
                if _LISTED.match(x) and not _NOTLISTED.search(x) and len(x.split()) < 16 and (avail or not re.search(r'\bavailable\b', x, re.I)):
                    return True
                if m and not re.search(r"\b(?:not|never|exclud\w*|without|only|no|neither|n't)\b", x, re.I) and (avail or not re.search(r'\bavailable\b', x[:m.start()], re.I)):
                    return True
            return False
        noted = any(not self.dates[pi][li] and counts(l['t']) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if (pi, li) not in own)
        def meant(word):
            """What the page says about a word of its status column: 'Approved transactions are pending until settlement.'"""
            rx = re.compile(r'''^\W*(?:(?:only|the|all|any|items?|entries|transactions?|payments?|purchases?|rows?|shown|marked|listed|with|as|a|an|of|status|labell?ed|card)\W+){0,6}%s\b(?P<x>.*)''' % re.escape(word), re.I)
            return any(m and (waits(m['x'].strip(' "\'=:-–—')) or len(re.findall(r'[^\W\d_]{2,}', m['x'])) > 2) and not re.search(r'\b(?:have|has|had|are|were|is|was)\s+(?:been\s+|already\s+)?(?:posted|settled|cleared|booked)\b', m['x'], re.I) for m in (rx.match(l['t']) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if (pi, li) not in own and not self.at[pi, li]))
        meaning = functools.lru_cache(None)(meant)
        posted, marked = set(), collections.defaultdict(list)       # (heading, is it a column 'Posted'?) -> [(row, what stands there)]
        top = lambda pi, li: next((h[:2] for h in reversed(self.heads) if h[0] == pi and h[1] < li), None) or next((h[:2] for h in reversed(self.heads) if h[0] < pi), None)
        days = [(x, top(*at)) for at in own for x in [self._second_day(*at)] if x is not None]
        under = collections.Counter(top(*at) for at in own)
        for (pi, li), i in own.items():
            ws, t, notes = self.lines[pi][li]['w'], self.spot[i], legend[pi]
            free = [k for k in range(len(ws)) if not any(d[0] <= k < d[0] + d[1] for d in self.dates[pi][li]) and not any(k == u.n for u in self.at[pi, li])]
            h = next((h for h in reversed(self.heads) if h[0] == pi and h[1] < li), None) or next((h for h in reversed(self.heads) if h[0] < pi), None)
            cell = self._cell(h, _STATUS, pi, li, free) if h else None
            if cell and cell[0]:
                said = notes.get(cell[0], cell[0])
                marked['', 'status'].append((i, cell[0].strip(' .').lower()))
                done = not (said is cell[0] and _DONE.match(said) and meaning(cell[0].strip(' *.')) and not re.match(r'\W*posted\b', said, re.I)) and bool(_DONE.match(said) or said is not cell[0] and re.match(_DONE.pattern[:-4] + r'\b', said, re.I)) and not re.search(r'\b(not|yet|un|never)\W*$', cell[1], re.I)
                posted |= {i} if done else set()
                if done and self.tx[i].get('pending'):
                    self.held.append(i)
                elif not done and not self.tx[i].get('pending'):
                    ask.add(i)
            if cell and not cell[0]:
                marked['', 'status'].append((i, ''))
            if self.tx[i].get('pending') or cell:
                continue
            # 'Posted' above 'Yes' and 'No', 'X' and nothing, a day and nothing
            for rx in (_ISDONE, _ISOPEN) if h else ():
                cell = self._cell(h, rx, pi, li, [k for k in range(len(ws)) if not any(k == u.n for u in self.at[pi, li])])
                if cell:
                    marked['', 'done' if rx is _ISDONE else 'open'].append((i, cell[0].strip()))
            # 'Posting Date' beside the day of the purchase: empty where others have a day
            two = self._second_day(pi, li)
            cell = self._cell(h, _DAYCOL, pi, li, list(range(len(ws)))) if h and len(self.dates[pi][li]) else None
            same = [y for x, y in days if two is not None and abs(x - two) < 4]
            if cell and two is not None and (len(same) * 2 > len(own) or same.count(h[:2]) > 1 and same.count(h[:2]) * 2 > under[h[:2]]):
                d = self.dates[pi][li][1]
                cell = (' '.join(w.t for w in ws[d[0]:d[0] + d[1]]), '')       # its two days stand where those of most rows do, wherever the heading is printed
            if cell and (cell[0] or len(self.dates[pi][li]) == 1):
                name = next((c[0].lower() for c in self._phrases(h) if _DAYCOL.match(c[0])), '')
                marked[name, 'day'].append((i, cell[0].strip()))
            text = ' '.join(ws[k].t for k in free)
            for k in free:
                for mark in {ws[k].t.strip('[]'), ws[k].t.strip('[]()'), (re.search(r'(?<=\w)([*†‡§¶^~+°]+|[¹²³]|\(\d\))$', ws[k].t) or [''])[0]} & set(notes):
                    if waits(notes[mark], mark):
                        ask.add(i)
                    if waits(notes[mark], mark) or not _HARMLESS.search(notes[mark]):
                        groups[mark].add(i)
            # '*FERN HOTEL'
            m = re.match(r'([*†‡§¶#^~+°]+|[¹²³]|\(\d\))(?=\w)', ws[free[0]].t) if free else None
            if m and m[1] in notes:
                if waits(notes[m[1]], m[1]) or not _HARMLESS.search(notes[m[1]]):
                    groups[m[1]].add(i)
                if waits(notes[m[1]], m[1]):
                    ask.add(i)
            for m in re.finditer(r'[*†‡§¶^~]+(?=\s|$)', self.lines[pi][li]['t']):
                if m[0] in notes:
                    if waits(notes[m[0]], m[0]) or not _HARMLESS.search(notes[m[0]]):
                        groups[m[0]].add(i)
                    if waits(notes[m[0]], m[0]):
                        ask.add(i)
            m = re.search(r'(?:^|\s)([(\[][A-Z]{1,2}[)\]])$', self.lines[pi][li]['t'][:len(self.lines[pi][li]['t'])] if not free else ' '.join(ws[k].t for k in free))      # '[P]' and no note that explains it
            if m and m[1].strip('[]()') not in notes:
                groups[m[1]].add(i)
            if _ENDSTATE.search(re.sub(r'\bnew\s+(?=(?:balance|york|jersey|orleans|england|mexico|hampshire|zealand|haven|delhi|world|era|look|age|charges)\b)', '', text, flags=re.I)):       # 'NEW BALANCE STORE'
                groups['state'].add(i)
            text = _DIRECT.sub('', text) if not noted else text
            if (u := _UNDONE.search(text)) and (noted or not _CHARGEFOR.match(text) and not re.search(r'\bitems?\s+(fees?|charges?)\W*$', text, re.I) and not (u.start() > 2 and re.search(r'\b(fees?|charges?)\W*$', text[u.end():], re.I))) or noted and _WEAK.search(text) or _HOLDS.search(text) or _NOTYET.search(text) or _HOLDANY.search(text) or _HOLDHEAD.match(text) or _HOLDEND.search(text) and self._left_balance([i]):
                ask.add(i)
            # a line of its own under the row
            for k in range(li + 1, min(li + 4, len(self.lines[pi]))):
                if (pi, k) in own or self.at[pi, k] or self.dates[pi][k]:
                    break
                if _STATED.match(self.lines[pi][k]['t']):
                    groups['state'].add(i)
                if _HOLDLINE.match(self.lines[pi][k]['t']):
                    ask.add(i)
        rest_ = [(l['t'], len(l['w'])) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if (pi, li) not in own and not any(h[:2] == (pi, li) for h in self.heads)]
        only = any(_POSTEDONLY.search(x) or re.match(r'\W*(?:all\s+)?(?:the\s+)?(?:transactions?|entries|items|payments)\b[^.]*\bhave\s+(?:been\s+)?posted\W*$|\W*(?:only\s+)?posted\s+(?:transactions?|entries|items)(?:\s+only|\s+are\s+(?:shown|listed))\W*$', x, re.I) for x, _ in rest_)
        legends = [x for x, n in rest_ if n < 16 and not re.match(r'\W*(?:saldo|solde)\s+final\b', x, re.I) and _TELLS.search(x) and not _ABSENT.match(x) and not (_POSTEDONLY.search(x) and not re.search(r'\bfinal\b', x, re.I)) and not re.match(r'\W*(?:only\s+)?posted\s+(?:transactions?|entries|items)(?:\s+only|\s+are\s+(?:shown|listed))\W*$', x, re.I)]
        if only and not legends:
            fine = {i for i, x in marked['', 'status'] if _ALLDONE.match(x)}
            if fine and len(fine) == len(marked['', 'status']):
                ask -= fine
                marked['', 'status'] = []
        ask |= self._divided(own, legends)
        nay = re.compile(r'\W*(n|no|not(\s+yet)?|yet|false|f|0|none|nil)?\W*$', re.I)
        rest = [l['t'] for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if (pi, li) not in own and not self.at[pi, li] and not any(h[:2] == (pi, li) for h in self.heads)]
        doubtful = any(_WAITING.search(x) or re.search(r'\b(until|yet\s+to|awaiting|not\s+final|may\s+change|on\s+(its|their|the)\s+way|will\s+(post|settle|clear))\b', x, re.I) for x in rest)
        for (h, kind), got in marked.items():
            for i, x in got:
                x = re.sub('[✓✔☑]', 'y', x)
                if kind == 'open' and not nay.match(x) \
                        or kind == 'done' and (nay.match(x) and (re.search(r'\w', x) or any(not nay.match(re.sub('[✓✔☑]', 'y', y)) for _, y in got)) or not nay.match(x) and not _ISIT.match(x) and not re.search(r'\d', x)) \
                        or kind == 'day' and not re.search(r'\d', x) and any(re.search(r'\d', y) for _, y in got) \
                        or kind == 'status' and not _FIRMSTATE.match(legend[self.spot[i].page].get(x.upper(), x)) and (doubtful or len({y for _, y in got}) > 1):      # 'Settled' and 'Approved' side by side: the page tells them apart
                    if not self.tx[i].get('pending'):
                        ask.add(i)
        self.counted = {None: 'noted'} if noted else {}
        for rows, near in () if noted else self._zones():
            # an available balance counts what is only waiting. What another account of the file prints says nothing about this one
            heads = {next((h[:2] for h in reversed(self.heads) if h[:2] < (self.spot[i].page, self.spot[i].line)), None) for i in rows if self.tx[i].get('balance') is not None} - {None}
            if not any(re.search(r'\bavail\w*', self.lines[p][k]['t'], re.I) and not re.search(r'\b(ledger|book|booked|posted|actual|current|closing)\s+bal', self.lines[p][k]['t'], re.I) for p, k in heads):
                continue
            mine = [(pi, li, l) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if (pi, li) not in own and near(pi, li)]
            sealed = any(re.search(r'\b(closing|ending|new|final)\s+(statement\s+)?balance\b', l['t'], re.I) and (self.at[pi, li] or li + 1 < len(self.lines[pi]) and self.at[pi, li + 1]) for pi, li, l in mine)
            if not sealed and not posted >= set(rows) and not any(_POSTEDONLY.search(l['t']) for *_, l in mine):
                self.counted[rows[0]] = 'avail'
        return ask, list(groups.values())

    def _divided(self, own, legends):
        """A column of the table that tells its rows apart: its heading says that it is about what is final ('Hold', 'Post Dt', 'Final?'), or a short note on the page speaks of payments that aren't."""
        cols, out = collections.defaultdict(list), set()
        for (pi, li), i in own.items():
            if self.tx[i].get('pending'):
                continue
            h = next((h for h in reversed(self.heads) if h[0] == pi and h[1] < li), None) or next((h for h in reversed(self.heads) if h[0] < pi), None)
            if not h:
                continue
            ws, ds, t = self.lines[pi][li]['w'], self.dates[pi][li], self.spot[i]
            names = self._phrases(h)
            lead = set(range(ds[0][0], ds[0][0] + ds[0][1])) if ds and ds[0][0] <= 1 else set()
            free = [k for k in range(len(ws)) if k not in lead]
            for name, x0, x1 in names[1:]:
                if _PLAINCOL.match(name) or not re.search(r'\w', name):
                    continue
                cell = self._cell(h, re.compile(re.escape(name) + '$'), pi, li, free)
                if cell is None:
                    continue
                x = re.sub(r'(?<!\S)[€$£¥₹](?!\S)', '', cell[0]).strip()
                kind = '' if not x or re.fullmatch(r'\W*(?:0*[.,]?0+|nil|none|n/a)?\W*', x, re.I) else 'day' if any(x0 - 30 < ws[d[0]].x0 < x1 + 30 for d in ds if not set(range(d[0], d[0] + d[1])) & lead) else 'sum' if re.fullmatch(r'\W*[\d.,]*\d[.,]\d\d\W*', x) else x.lower().strip(' .')
                cols[name.lower().strip(' ?.:'), self.tx[i].get('account')].append((i, kind))
        for (name, _), got in cols.items():
            kinds = collections.Counter(k for _, k in got)
            if len(kinds) < 2:
                continue
            state = _STATECOL.match(name)
            # 'Yes' beside one row and 'No' beside another, under a heading that we don't know: only the reader can say what it means
            flag = all(re.fullmatch(r'\W*(yes|no|y|n|x|ok|open|done|waiting|true|false|not yet|)\W*', k) for k in kinds) and any(re.search(r'\w', k) for k in kinds)
            # A yes/no attribute of a purchase need not be its posting status.
            # An explicit legend or a status column still takes precedence.
            if flag and not state and not legends and re.fullmatch(
                    r'(?:contactless|online|recurring|international|foreign|taxable|receipt|business|cashback|card present)', name):
                continue
            if flag:
                state = True
            if state and (flag or not _STATUS.match(name)) or legends and (len(kinds) <= 6 or _STATUS.match(name)):
                if '' in kinds and ('day' in kinds or not re.match(r'\W*(on\s+hold|hold|held|pend|un(?:cleared|posted|settled|booked)|auth\w*\W+(?:amount|sum|debit|credit)|auth$|prov|process|in\s)', name) and state):
                    out |= {i for i, k in got if not k}
                elif '' in kinds:
                    out |= {i for i, k in got if k}
                else:
                    out |= {i for i, k in got if not re.fullmatch(r'posted|booked', k) or len(kinds) == 1}
        return out

    def _zones(self):
        """Each account's rows, with a test for the lines that belong to it: from its heading to the heading of the next one."""
        order = sorted(self.spot, key=lambda i: (self.spot[i].page, self.spot[i].line))
        if not order:
            return []
        if not isinstance(self.sm.get('accounts'), list) or self.sm.get('sectionKind') == 'periods':
            return [(order, lambda pi, li: True)]
        parts, out = [], []
        for i in order:
            if not parts or self.tx[parts[-1][-1]].get('account') != self.tx[i].get('account'):
                parts.append([])
            parts[-1].append(i)
        cuts = [(-1, -1)]
        for a, b in zip(parts, parts[1:]):
            lo, hi = ((self.spot[i].page, self.spot[i].line) for i in (a[-1], b[0]))
            gap = [(pi, li, l['t']) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if lo < (pi, li) < hi]
            cuts.append(next(((pi, li) for pi, li, t in gap if re.search(r'\b(checking|chequing|savings|money\s+market|(account|acct|a/c)\s*(number|no\b|#|\d)|share\s+draft|current\s+account|credit\s+card|opening|beginning|starting|previous)\b', t, re.I) and not re.search(r'\b(closing|ending|new|final)\s+(\w+\s+)?balance\b|[.!]\s*$', t, re.I)), next(((pi, li) for pi, li, _ in gap if any(h[:2] == (pi, li) for h in self.heads)), hi)))
        for k, rows in enumerate(parts):
            out.append((rows, lambda pi, li, a=cuts[k], z=cuts[k + 1] if k + 1 < len(cuts) else (10 ** 9, 0): a <= (pi, li) < z))
        return out

    def posted(self):
        """Rows under a heading for payments that are not posted yet, saved as if they were."""
        at = {(t.page, t.line) for t in self.spot.values()}
        below = {}
        for i, t in sorted(self.spot.items(), key=lambda x: (x[1].page, x[1].line)):
            for pi in range(t.page, max(-1, t.page - 2), -1):
                hit = None
                for li in range((t.line if pi == t.page else len(self.lines[pi])) - 1, -1, -1):
                    l = self.lines[pi][li]
                    if (pi, li) in at or self.at[pi, li] or len(l['w']) > 9 or any(h[:2] == (pi, li) for h in self.heads):
                        continue
                    if _WAITS.search(l['t']) and not re.search(r'\bno\b|[.;]\s|\bmay\b|\bwill\b', l['t'], re.I):
                        hit = True; break
                    if _SEC_IN.match(l['t']) or _SEC_OUT.match(l['t']) or re.match(r'^\W*((account|posted|your|recent|all|other)\s+)*(transactions?|activity|history|posted)\b', l['t'], re.I):
                        hit = False; break
                if hit is not None:
                    if hit and not self.tx[i].get('pending'):
                        below.setdefault(self.tx[i].get('account'), []).append(i)
                    break
        for i, t in self.spot.items():
            if not self.tx[i].get('pending') and _WAITING.search(self.lines[t.page][t.line]['t'] + ' ' + (self.tx[i]['description'] or '')) and i not in below.get(self.tx[i].get('account'), ()) and not (_BY_PLAN.match(self.tx[i]['description'] or '') and i in (self.proof.get(self.tx[i].get('account'), self.proof.get(None)) or {}).get('each', ())):
                below.setdefault(self.tx[i].get('account'), []).append(i)
        self.held = []
        ask, groups = self._states()
        firm = set(ask)       # its own status, a mark that a note explains or a word in brackets says so: no balance outweighs that
        for rows in groups:
            by = collections.defaultdict(list)
            for i in rows:
                by[self.tx[i].get('account')].append(i)
            for acc, got in by.items():
                each = (self.proof.get(acc, self.proof.get(None)) or {}).get('each', ())
                got = [i for i in got if i not in each]
                if len(got) > 1 and self._cancel([self.spot[i].vals for i in got]):
                    ask |= set(got)
        for i in sorted(ask):
            if i not in below.get(self.tx[i].get('account'), ()):
                below.setdefault(self.tx[i].get('account'), []).append(i)
        for acc, rows in below.items():
            p = self.proof.get(acc, self.proof.get(None)) or {}
            # (a running balance can be the available one, which counts what is only waiting)
            if rows and not (p.get('ok') == 'sum' and not self._left_balance(rows) and abs(sum(self.tx[i]['amount'] or 0 for i in rows)) > E0 and len(rows) == 1 and not firm & set(rows)):
                self.doubt('row', 'It is listed under payments that are not posted yet, and nothing shows that it was. Delete it if it is still pending.', rows, self.tx[rows[0]]['page'], ask=True)

        for first, kind in self.counted.items():
            # no list of words finds every way to say it, so the reader looks once at all rows
            self.doubt('row', ("The page says that its balance counts payments that are not posted yet." if kind == 'noted' else "The balance beside the rows is the available one, which also counts payments that are not posted yet.") + " Check that every row is posted, and delete the ones that are not.", [], (self.spot[first] if first is not None else next(iter(self.spot.values()))).page + 1, ask=True)
        self.left_out()

    def left_out(self):
        """Rows we took as pending and leave out of the files, although something says that they were posted."""
        for i, t in self.spot.items():
            if not self.tx[i].get('pending') or i in self.held:
                continue
            for li in range(t.line - 1, -1, -1):
                l = self.lines[t.page][li]
                if self.at[t.page, li] or any(h[:2] == (t.page, li) for h in self.heads) or self.dates[t.page][li] and self.dates[t.page][li][0][0] == 0 or not re.search(r'[^\W\d_]{3}', l['t']) or len(l['w']) > 8:
                    continue
                up = [self.lines[t.page][k]['t'] for k in range(li)]
                if not _WAITS.search(l['t']) and not _WAITING.search(l['t']) and any(_WAITS.search(x) for x in up) and re.search(r'\b(final\w*|posted|cleared|completed?|settled|booked|processed|transactions?|activity|charges?|purchases?|payments?|deposits?|withdrawals?|credits?|debits?|refunds?|history)\b', l['t'], re.I):
                    self.held.append(i)
                break
        by = collections.defaultdict(list)
        for i in self.held:
            by[self.tx[i].get('account')].append(i)
        for acc, rows in by.items():
            p = self.proof.get(acc, self.proof.get(None)) or {}
            if p.get('ok') and not self._cancel([self.spot[i].vals for i in rows]):
                continue        # the balances are reached without them
            for i in sorted(rows):
                self.doubt('held', 'We read it as pending: the QuickBooks, Xero and OFX files leave it out, and Excel and CSV only mark it. Something printed beside or above it says that it was posted.', [i], self.tx[i]['page'], ask=True)

    def copies(self):
        """The same page twice in one file: each copy adds up by itself, and its rows would be saved twice."""
        got = {}
        for pi, ls in enumerate(self.lines):
            rows = [i for i, t in self.spot.items() if t.page == pi]
            if not rows:
                continue
            key = tuple(t for t in (re.sub(r'\W+', ' ', l['t']).strip().lower() for l in ls) if not re.fullmatch(r'(page )?\d+( (of )?\d+)?', t))
            if key in got:
                self.doubt('row', f'Page {pi + 1} is a copy of page {got[key] + 1}, so this row may be in the table twice. If so, delete it.', rows, pi + 1, ask=True)
            else:
                got[key] = pi

    def apart(self):
        """Rows under a heading of their own that come to nothing: the balances are the same without them, so they don't show that they belong to it."""
        at = sorted((t.page, t.line, i) for i, t in self.spot.items())
        if not at:
            return
        taken, left = {x[:2] for x in at}, min(self.lines[p][l]['w'][0].x0 for p, l, _ in at)
        known = re.compile(r'^\W*((account|posted|your|all|other|card|daily|new|standard|bank|checking|savings|electronic|online|atm|debit|credit|and|of|the|with|summary|detailed?|continued|cont)\W+)*'
                           r'(transactions?|activity|history|posted|details?|deposits?|withdrawals?|credits?|debits?|payments?|purchases?|charges?|fees?|interest|refunds?|transfers?|checks?|cheques?|additions?|subtractions?|statement|account|summary|page|continued|cont|adjustments?|returns?)(\W+(and|&|other|detailed?|details?|continued|cont|history|summary|activity|transactions?|deposits?|withdrawals?|credits?|debits?|payments?|purchases?|charges?|fees?|interest|refunds?|transfers?|checks?|cheques?|additions?|subtractions?|adjustments?|returns?|paid|earned|charged|posted|of|the|on|in|to|by|from|for|your|this|account|period|date|number|page|cleared|made|received|electronic|online|atm|card|bank))*\W*$', re.I)
        marks = []
        for pi in range(at[0][0], at[-1][0] + 1):
            for li, l in enumerate(self.lines[pi]):
                if at[0][:2] < (pi, li) < at[-1][:2] and (pi, li) not in taken and not self.at[pi, li] and not self.dates[pi][li] and len(l['w']) <= 9 and l['w'][0].x0 < left + 12 \
                        and re.search(r'[^\W\d_]{3}', l['t']) and not re.search(r'\d', l['t']) and not any(h[:2] == (pi, li) for h in self.heads) and not known.match(l['t']):
                    marks.append((pi, li))
        for m, end in zip(marks, marks[1:] + [(1e9, 0)]):
            rows = [i for p, l, i in at if m < (p, l) < end and not self.tx[i].get('pending')]
            above = [i for p, l, i in at if (p, l) < m]
            accs = {self.tx[i].get('account') for i in rows}
            if len(rows) > 1 and len(accs) == 1 and any(self.tx[i].get('account') in accs for i in above) and abs(sum(self.tx[i]['amount'] or 0 for i in rows)) < E0:
                p = self.proof.get(next(iter(accs)), self.proof.get(None)) or {}
                if not all(i in p.get('each', ()) for i in rows) and not any(d['kind'] == 'row' and set(rows) <= set(d['rows']) for d in self.doubts):
                    self.doubt('row', 'It stands under "%s", and the printed balances are reached without it. Delete it if it is not a part of this statement.' % self.lines[m[0]][m[1]]['t'][:60], rows, self.tx[rows[0]]['page'], ask=True)

    def number(self):
        """'Account Number 11223344   5566': one number in two pieces, or an account and something else? Nothing on the page says so."""
        end = re.sub(r'\W', '', str(self.sm.get('accountEnding') or ''))[-4:]
        for pi in range(min(2, len(self.lines))) if end else ():
            ls = self.lines[pi]
            for li, l in enumerate(ls):
                ws, h = l['w'], l['h']
                if self.at[pi, li] or self.dates[pi][li]:
                    continue
                up = ls[li - 1]['w'] if li else []
                if not re.search(r'\b(account|acct|a/c|checking|chequing|savings|current)\b', l['t'] + ' ' + (' '.join(w.t for w in up) if re.fullmatch(r'[\dXx*•\s-]+', l['t']) else ''), re.I) or re.search(r'\b(linked|overdraft|transfer\w*|to|from|member|customer|phone|call|fax|sort\s*code|routing|transit|bsb|statement\s+(no|number)|period|date)\b', l['t'], re.I):
                    continue
                for k in range(1, len(ws)):
                    a, z = ws[k - 1], ws[k]
                    if not re.fullmatch(r'[\dXx*•-]*\d', a.t) or not re.fullmatch(r'\d{2,}', z.t) or z.x0 - a.x1 < 0.9 * h or k + 1 < len(ws) and re.match(r'of\b|/', ws[k + 1].t, re.I):
                        continue
                    if any(abs(u.x0 - z.x0) < h and (not n or u.x0 - up[n - 1].x1 > 0.9 * h) for n, u in enumerate(up)):
                        continue        # it has a heading of its own
                    i = k - 1
                    while i and re.fullmatch(r'[\dXx*•-]+', ws[i - 1].t):
                        i -= 1
                    j = k
                    while j + 1 < len(ws) and re.fullmatch(r'\d+', ws[j + 1].t):
                        j += 1
                    one, all_ = re.sub(r'[^\d]', '', ''.join(w.t for w in ws[i:k])), re.sub(r'[^\d]', '', ''.join(w.t for w in ws[i:j + 1]))
                    sizes = [len(w.t) for w in ws[i:j + 1]]
                    if len(one) < 5 or len(all_) > 20 or len(set(sizes[:-1])) == 1 and len(sizes) > 2 and sizes[-1] <= sizes[0]:
                        continue        # '1234   5678   2211' is one number
                    if end in (one[-4:], all_[-4:]) and one[-4:] != all_[-4:]:
                        self.doubt('number', f'Two numbers stand side by side where the account number is printed: "{" ".join(w.t for w in ws[i:j + 1])}". We took the one that ends in {end}. If the other one belongs to it, write its last four digits in the last look before you save.', (), pi + 1)
                        return

    def whose(self):
        sm, tx = self.sm, self.tx
        accts = sm.get('accounts') if isinstance(sm.get('accounts'), list) else None
        # rows of one account stand together, in the order the accounts are printed
        if accts:
            order = [(self.spot[i].page, self.spot[i].line, tx[i].get('account'), i) for i in self.spot]
            order.sort()
            seen, last, odd = [], None, []
            for pg, li, a, i in order:
                if a != last:
                    if a in seen:
                        odd.append(i)
                    seen.append(a); last = a
            first = [a for k, a in enumerate(seen) if a not in seen[:k]]
            want = [a.get('account') for a in accts if a.get('account') in first]
            if odd or first != want:
                self.doubt('account', 'Rows of one account stand among the rows of another.', odd or [i for *_, i in order[:1]])
        nos = {}
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                if any(t.used is not None for t in self.at[pi, li]) or self.dates[pi][li] and self.dates[pi][li][0][0] == 0:
                    continue
                for m in _ACCT.finditer(l['t']) if len(l['w']) <= 14 and not re.search(r'\bto\s+account|\bfrom\s+account|\btransfer', l['t'], re.I) else ():
                    d = re.sub(r'\D', '', m[1])
                    if len(d) >= 4:
                        nos.setdefault(d[-4:], (pi, l['t']))
                m = re.search(r'\bending(?:\s+in)?\W*(?:[xX*•]+\s*)*(\d{4,5})$', l['t'], re.I) if len(l['w']) <= 9 else None
                if m:
                    nos.setdefault(m[1][-4:], (pi, l['t']))
        inrow = collections.defaultdict(set)
        for i, t in self.spot.items():
            h = next((h for h in reversed(self.heads) if h[0] == t.page and h[1] < t.line), None)
            cell = self._cell(h, _ACCOL, t.page, t.line, [k for k in range(len(self.lines[t.page][t.line]['w'])) if not any(k == u.n for u in self.at[t.page, t.line])]) if h else None
            said = ' '.join(w for w in (cell or [''])[0].split() if re.search(r'\d{2}', w))
            if said:
                inrow[tx[i].get('account') if accts else None].add(said)
        if any(len(x) > 1 for x in inrow.values()):
            self.doubt('account', 'Its rows name more than one account or card (%s), and they were read as one.' % ', '.join(sorted(max(inrow.values(), key=len))[:4]), [], None)
        if sm.get('accountEnding') and not accts and self.spot:
            start, near = min((t.page, t.line) for t in self.spot.values()), None
            for pi, ls in enumerate(self.lines[:start[0] + 1]):
                for li, l in enumerate(ls):
                    if (pi, li) < start and len(l['w']) <= 9 and not self.at[pi, li] and not re.search(r'\b(to|from|link\w*|connected|overdraft|protect\w*|transfers?|payments?|debit|card|cards|loan|member\w*|customer|routing|sort|reference|ref|electronic|former|previous|old|other|beneficiary|payee|external)\b', l['t'], re.I):
                        m = re.search(r'\b(?:account|acct|a/c|savings|che(?:cking|quing)|money\s+market)\b\W*(?:(?:number|no|nr|account|acct|ending|in)\b\W*)*([xX*•\d][\dxX*•-]{4,24}\d{4})(?![\d.,/])', l['t'], re.I)
                        near = m[1][-4:] if m else near
            for pi, ls in enumerate(self.lines[:start[0] + 1]):
                for li, l in enumerate(ls):
                    m = re.search(r'\b(?:savings|che(?:cking|quing)|money\s+market)\s*\((\d{4})\)|\bsuffix\W*(\d{4})\b', l['t'], re.I) if (pi, li) < start and len(l['w']) <= 6 else None
                    near = (m[1] or m[2]) if m and not near else near
            if near and near != sm['accountEnding'] and not (len(nos) > 1) and not ((near[0] == '0' or '-' in (sm.get('accountName') or '')) and (near.lstrip('0') or '0') in re.split(r'[\s-]', sm.get('accountName') or '')):
                self.doubt('account', f'The number nearest to the rows ends in {near}, and {sm["accountEnding"]} was read as the account.', [], None)
        if len(nos) > 1 and not accts:
            self.doubt('account', 'More than one account or card number is printed (ending %s), and all rows were read as one account.' % ' and '.join(sorted(nos)[:4]), [], None)
        # a balance to start from, printed among the rows of one account: another account or another statement begins there
        own = collections.defaultdict(list)
        for i, t in self.spot.items():
            own[tx[i].get('account') if accts else None].append((t.page, t.line, i))
        from_ = {a.get('account') if accts else None: a.get('openingBalance') for a in accts or [sm]}
        for acc, at in own.items():
            at.sort()
            for (p1, l1, h), (p2, l2, i) in zip(at, at[1:]):
                closed = bool(p1 != p2 and tx[h].get('date') and tx[i].get('date') and tx[i]['date'] < tx[h]['date'])      # the dates start again
                for pi in range(p1, p2 + 1):
                    for li in range(l1 + 1 if pi == p1 else 0, l2 if pi == p2 else len(self.lines[pi])):
                        l, m = self.lines[pi][li], _OPENS.search(self.lines[pi][li]['t'])
                        closed = closed or bool(re.search(r'\b(closing|ending|new)\s+balance\b', l['t'], re.I))
                        # "brought forward" at the top of the next page only carries the sum over, unless a closing balance came before it or the dates start again
                        same = lambda t: round(abs(from_.get(acc) or -1) * 100) in t.vals      # the account's own opening balance, printed once more
                        if m and self.at[pi, li] and not any(map(same, self.at[pi, li])) and (closed or p1 == p2 or 'forward' not in m[0].lower()) and not any(d['kind'] == 'account' and d.get('account') == acc for d in self.doubts):
                            self.doubt('account', f'"{l["t"][:80]}" is printed among the rows, so another account or another statement may begin there.', [], None, account=acc)
        # 'Reserve Savings - Share 01' over rows that were read as part of 'Everyday Checking - Share 70'
        for acc, at in own.items():
            got, late = [], []
            for pi in range(at[-1][0] + 1):
                for li, l in enumerate(self.lines[pi]):
                    if (pi, li) >= at[-1][:2] or self.at[pi, li] or len(l['w']) > 8 or self.dates[pi][li] and self.dates[pi][li][0][0] == 0 or any(h[:2] == (pi, li) for h in self.heads):
                        continue
                    if accts and acc is not None and not self._region(acc)(pi, li):
                        continue
                    if not any(_OPENS.search(x['t']) for x in self.lines[pi][li + 1:li + 7]):
                        continue
                    for m in _TITLED.finditer(l['t']):
                        (got if (pi, li) < at[0][:2] else late).append(('n', re.sub(r'(?<!\d)0+(?=\d)', '', m[2]).upper()) if m[2] else ('w', m[1].lower()))
                    if _CARDTITLE.match(l['t']):
                        (got if (pi, li) < at[0][:2] else late).append(('w', 'card'))
            for k in 'nw':
                names, new = {x for x in got + late if x[0] == k}, {x for x in late if x[0] == k} - set(got)
                if new and len(names) > 1 and not any(d['kind'] == 'account' and d.get('account') == acc for d in self.doubts):
                    self.doubt('account', 'Its headings name more than one account (%s), and all rows were read as one.' % ', '.join(sorted(x[1] for x in names)), [], None, account=acc)
                    break
        cur = sm.get('currency')
        # a currency that only the text of purchases names is not shown to be the account's
        top, end = min(((t.page, t.line) for t in self.spot.values()), default=(0, 0)), max(((t.page, t.line) for t in self.spot.values()), default=(0, 0))
        if cur and not accts and any(re.search(r'\b%s\b' % cur, self.lines[t.page][t.line]['t']) for t in self.spot.values()):
            said = any(t.cur == cur for t in self.spot.values()) or any(((pi, li) < top or (pi, li) > end or _BAL.search(l['t'])) and (re.search(r'\b%s\b' % cur, l['t']) or any(t.cur == cur for t in self.at[pi, li]) or any(_CODE.get(ch) == cur for ch in l['t']) or cur in (self._codes(l['t'], not self.at[pi, li]) or ()))
                                                                              for pi, ls in enumerate(self.lines) for li, l in enumerate(ls))
            if not said:
                more = sorted({w for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if (pi, li) < top or (pi, li) > end for w in re.findall(r'\b[A-Z]{3}\b', l['t']) if w in _ISO})
                self.doubt('money', f'Only the text of its rows names {cur}, which can be the currency of a purchase.', [], None, read=cur, named=more, account=None)
        # the same for one account of several, and for a bare '$', which is also the sign of other dollars
        for a in accts or [sm]:
            acc, of = a.get('account') if accts else None, a.get('currency') or cur
            mine = [i for i in self.spot if not accts or tx[i].get('account') == acc]
            if not of or not mine or any(d['kind'] == 'money' and d.get('account') == acc for d in self.doubts):
                continue
            inside = self._region(acc) if accts and self.sm.get('sectionKind') != 'periods' else lambda pi, li: True
            at = {(self.spot[i].page, self.spot[i].line) for i in mine}
            texts = {c for k in at for c in re.findall(r'\b[A-Z]{3}\b', self.lines[k[0]][k[1]]['t']) if c in _ISO}
            other = [(pi, li, l) for pi, ls in enumerate(self.lines) for li, l in enumerate(ls) if inside(pi, li) and (pi, li) not in at]
            plain = re.compile({'USD': r'\bUSD\b|\bUS\s?\$|\bU\.?S\.?\s+dollars?', 'EUR': '\\bEUR\\b|€|\\beuros?\\b', 'GBP': r'\bGBP\b|£|\bsterling\b', 'INR': r'\bINR\b|₹|\bRs\b'}.get(of, r'\b%s\b' % of + (r'|\bcanadian\s+dollar' if of == 'CAD' else r'|\baustralian\s+dollar' if of == 'AUD' else '')), re.I)
            if texts and not any(plain.search(l['t']) for _, _, l in other) and not any(self.spot[i].cur == of and of not in ('USD',) for i in mine):
                self.doubt('money', f"Its rows name {', '.join(sorted(texts))}, which can be the currency of a purchase, and nothing beside them says that this account is in {of}.", [], None, read=of, named=sorted(texts - {of}), account=acc)
        rowat = {(t.page, t.line): i for i, t in self.spot.items()}
        named = {}
        for pi, ls in enumerate(self.lines):
            for li, l in enumerate(ls):
                text = l['t']
                if re.search(r'(?:^|\b(?:account|acct|statement|base)\s+)currency\W*$', text, re.I) and li + 1 < len(ls) and not self.at[pi, li + 1] and len(ls[li + 1]['w']) <= 5:
                    text = re.sub(r'\W*$', ': ', text) + ls[li + 1]['t']        # the value stands under its label
                codes = self._codes(text, not self.at[pi, li])
                if codes is not None and (pi, li) not in rowat and not self.dates[pi][li] and len(l['w']) <= 9 and not re.search(r'\b(original|foreign|purchase|transaction|merchant|local|exchange|rate|convert\w*)\b', l['t'], re.I) and (pi, li) < max(rowat, default=(0, 0)):
                    acc = tx[rowat[min(k for k in rowat if k > (pi, li))]].get('account') if accts else None       # the account whose rows follow
                    of = next((a for a in accts or () if a.get('account') == acc), {}).get('currency') or (None if any(a.get('currency') for a in accts or ()) else cur)
                    if codes != {of}:
                        named.setdefault(acc, []).append((codes, l['t'][:80], of, pi + 1))
        for acc, got in named.items():
            self.doubt('money', f'"{got[0][1]}" is printed, and ' + (f'we read the account as {got[0][2]}.' if got[0][2] else "we can't tell its currency."), [], got[0][3], read=got[0][2], named=sorted({c for g in got for c in g[0]} - {got[0][2]}), account=acc)
        used = collections.Counter(t.cur for t in self.spot.values() if t.cur)
        for i, t in self.spot.items():
            others = [u for u in self.at[t.page, t.line] if u is not t and u.cur and t.cur and u.cur != t.cur]
            if t.cur and cur and t.cur != cur and not (t.cur == 'USD' and cur in ('CAD', 'AUD', 'NZD', 'SGD', 'HKD')):
                self.doubt('account', f'This amount is printed in {t.cur}, and the account is in {cur}.', [i], tx[i]['page'])
        if len(used) > 1 and not accts:
            top = used.most_common(1)[0][0]
            odd = [i for i, t in self.spot.items() if t.cur and t.cur != top]
            if not any(d['kind'] == 'account' and set(d['rows']) & set(odd) for d in self.doubts):
                self.doubt('account', 'Some amounts are printed in another currency.', odd)

    @staticmethod
    def _codes(text, title):
        """The currencies a line names as an account's: a set, empty when it names one we don't know, or None. title: a line without an amount."""
        text = re.sub(r'\W*\b(unless|except)\b.*$', '', text, flags=re.I)
        text = re.sub(r'\bcurrency\s+of\s+(the\s+|your\s+|this\s+)?(account|statement)\b', 'account currency', text, flags=re.I)
        m = re.match(r'\W*(?:(?:all|the)\s+)?(?:amounts?|balances?|figures?|values?|transactions?)\b(?:\s+\w+){0,5}?\s+in\s+(.{3,40})$', text, re.I) if title and not re.search(r'\b(original|foreign|local)\b', text, re.I) else None
        if m and (m[1].strip(' .') in _ISO or re.search(r'\b(dollars?|euros?|pounds?|sterling|francs?|rupees?|kron\w+|yen|dirhams?|zloty|pesos?)\b', m[1], re.I)):
            text = 'Account currency: ' + m[1].strip(' .')
        m = re.search(r'\bcurrency\b\s*(?:is\b|[:\-–])?\s*(.*)$', re.sub(r'\bccy\b', 'currency', text, flags=re.I), re.I)
        if m and re.search(r'(?:^|\b(?:account|statement|base|home|your|the)\s+|[^\w\s]\s*|\d\s+)currency\b', text, re.I) and re.search(r'\w', m[1]):
            got = {c for c in re.findall(r'\b[A-Z]{3}\b', m[1].upper() if len(m[1].split()) == 1 else m[1]) if c in _ISO}
            if got or re.search(r'currency\s*[:\-–]', text, re.I):
                return got or {c for k, c in (('us dollar', 'USD'), ('u.s. dollar', 'USD'), ('canadian dollar', 'CAD'), ('australian dollar', 'AUD'), ('new zealand dollar', 'NZD'), ('euro', 'EUR'), ('pounds sterling', 'GBP'), ('pound sterling', 'GBP'), ('sterling', 'GBP'), ('british pound', 'GBP'), ('swiss franc', 'CHF'), ('indian rupee', 'INR'), ('pakistani rupee', 'PKR'), ('zloty', 'PLN'), ('yen', 'JPY'), ('yuan', 'CNY'), ('renminbi', 'CNY'), ('mexican peso', 'MXN'), ('philippine peso', 'PHP'), ('south african rand', 'ZAR'), ('uae dirham', 'AED'), ('danish kron', 'DKK'), ('norwegian kron', 'NOK'), ('swedish kron', 'SEK'), ('czech koruna', 'CZK'), ('forint', 'HUF'), ('turkish lira', 'TRY'), ('baht', 'THB'), ('ringgit', 'MYR'), ('singapore dollar', 'SGD'), ('hong kong dollar', 'HKD')) if k in m[1].lower()}
        m = re.match(r'\W*(?:[^\W\d_]+\s+){0,2}?(US|U\.S\.|American|Canadian|Australian|New\s+Zealand|Singapore|Hong\s+Kong)\s+dollars?\s+(?:[^\W\d_]+\s+){0,3}(?:%s)\b(?!.*\b(payment|transfer|fee|charge|purchase)\b)' % _ACCWORD, text, re.I) if title else None
        if m:
            return {{'us': 'USD', 'american': 'USD', 'canadian': 'CAD', 'australian': 'AUD', 'newzealand': 'NZD', 'singapore': 'SGD', 'hongkong': 'HKD'}[re.sub(r'\W', '', m[1]).lower()]}
        m = re.search(r'\b(?i:%s)\b.{0,40}?[-–:/|,]\s*([A-Z]{3})\W*$' % _ACCWORD, text) if title else None
        if m and m[1] in _ISO:
            return {m[1]}       # 'Current Account - PKR'
        m = re.search(r'(?<![\w/.,])[\dXx*•]{5,}(?:[ -]?[\dXx*•]{2,})*(?:\s*[/(–-]\s*|\s+)([A-Z]{3})\)?(?=\s|$|/)', text) if title else None
        if m and m[1] in _ISO:
            return {m[1]}
        main = 'USD|EUR|GBP|INR|CAD|AUD|NZD|CHF|SGD|ZAR|HKD'
        m = re.search(r'\b(?:%s|currency)\b.*?\b(%s)\b' % (_ACCWORD, main), text, re.I)
        if m:
            return {m[1].upper()}
        got = {c for c in re.findall(r'\(([A-Z]{3})\)', text) if c in _ISO} if re.search(r'\b(%s)\b' % _ACCWORD, text, re.I) else set()
        m = re.match(r'\W*([A-Z]{3})\s+(?:[^\W\d_]+\s+){0,2}(?:%s)\b(?!.*\b(payment|transfer|fee|charge|purchase)\b)' % _ACCWORD, text, re.I) if title else None
        if m and m[1].isupper() and m[1] in _ISO and m[1] not in ('TRY', 'TOP', 'CUP', 'PEN', 'MAD'):
            got.add(m[1])
        return got or None

    # ---- the words
    def text(self):
        order = sorted(self.spot, key=lambda i: (self.spot[i].page, self.spot[i].line, self.spot[i].x0))
        lines = collections.defaultdict(list)       # the lines of a page that hold a row's amount
        head = {(h[0], h[1]) for h in self.heads}
        for i in order:
            lines[self.spot[i].page].append(self.spot[i].line)
        # '18 Jul 07  LATE FEE' read as 'on 18 Jul: 07 LATE FEE': the same short number before nearly every description
        first = collections.Counter(m.group(1) for r in self.tx if (m := re.match(r'(\d\d)\s+\S', r['description'] or '')))
        year, often = (first.most_common(1) or [('', 0)])[0]
        for i in order:
            t, r = self.spot[i], self.tx[i]
            if often * 2 > len(self.tx) and (r['description'] or '').startswith(year + ' ') and re.search(r'[^\W\d_]{3}\.?\s+%s\b' % year, self.lines[t.page][t.line]['t']):
                self.doubt('text', 'Its description starts with "%s", which may be part of the date.' % year, [i], r['page']); continue
            ls, mine = self.lines[t.page], lines[t.page]
            above = max([k for k in mine if k < t.line], default=-1)
            below = min([k for k in mine if k > t.line], default=len(ls))
            zone = ls[max(above + 1, t.line - 6):min(below, t.line + 9)]
            said = (r['description'] or '') + ' ' + str(r.get('reference') or '')
            have, glued = set(_norm(said)), ''.join(_norm(said))
            if not have:
                self.doubt('text', 'This row has no description.', [i], r['page']); continue
            near, around = set(_norm(' '.join(l['t'] for l in zone))), ''.join(_norm(' '.join(l['t'] for l in zone)))
            more = ''
            if below == len(ls) and t.page + 1 < len(self.lines):       # it can go on at the top of the next page
                more = ''.join(_norm(' '.join(l['t'] for l in self.lines[t.page + 1][:30])))
            if t.line - above > 0 and above == -1 and t.page and t.line < 14:
                more += ''.join(_norm(' '.join(l['t'] for l in self.lines[t.page - 1][-14:])))
            off = [w for w in have if w not in near and w not in around and w not in more and w not in ('check', 'cheque')]
            if off:
                self.doubt('text', 'Its description has words that are not printed there: ' + ', '.join(off[:4]), [i], r['page']); continue
            # and nothing left out, from the line the row starts on to its amount
            ds = self.dates[t.page]
            top = t.line
            while top - 1 > above and t.line - top < 4 and not (ds[top] and ds[top][0][0] <= 1) and (t.page, top - 1) not in head:
                top -= 1
            if not (ds[top] and ds[top][0][0] <= 1):
                top = t.line
            miss = []
            # A second check on the same line has its own number and date.
            prev = max((u.n for u in self.at[t.page, t.line] if u.n < t.n and u.used is not None), default=-1)
            ds0 = [d for d in ds[t.line] if prev < d[0] < t.n]
            if ds0 and not any(prev < u.n < ds0[0][0] for u in self.at[t.page, t.line]):
                miss += [w.t for w in ls[t.line]['w'][prev + 1:ds0[0][0]] if re.search(r'[^\W\d_]{3}|\d{4}', w.t) and not any(x in glued for x in _norm(w.t))]
            for li in range(top, t.line + 1):
                ws, nums = ls[li]['w'], [u.n for u in self.at[t.page, li]]
                before = max([n for n in nums if li == t.line and n < t.n] or [-1])
                here = [d for d in ds[li] if d[0] > before and (li < t.line or d[0] < t.n)]
                indate = {k for d in ds[li] for k in range(d[0], d[0] + d[1])}
                lo = max([d[0] + d[1] - 1 for d in here if d[0] - before <= 4] or [before if li == t.line and any(d[0] > before for d in here) else -1])
                stop = min([n for n in nums if n > lo] or [len(ws)])
                miss += [w.t for k, w in enumerate(ws) if lo < k < stop and k not in indate and re.search(r'[^\W\d_]{3}|\d{4}', w.t) and not any(x in glued for x in _norm(w.t))]
            if miss:
                self.doubt('text', 'Its description leaves out: ' + ' '.join(miss)[:80], [i], r['page'])
                continue
            tail = ls[t.line]['w'][max([u.n for u in self.at[t.page, t.line]], default=t.n) + 1:]
            far = next((k for k in range(1, len(tail)) if tail[k].x0 - tail[k - 1].x1 > 3 * (tail[k].y1 - tail[k].y0)), 0)
            if far and re.search(r'\w', ' '.join(w.t for w in tail[:far])):
                self.doubt('text', '"%s" stands apart at the right of this row. We added it to the description, but it may be a note beside the table.' % ' '.join(w.t for w in tail[far:])[:60], [i], r['page']); continue
            # the lines right under it, set in the same column
            edge, h, prev = None, ls[t.line]['h'], ls[t.line]['m']
            after = [w for k, w in enumerate(ls[t.line]['w']) if not any(d[0] <= k < d[0] + d[1] for d in ds[t.line]) and k < t.n]
            edge = after[0].x0 if after else None
            dated = next((ls[t.line]['w'][d[0]].x0 for d in ds[t.line] if d[0] <= 1), None)      # a date further right than the row's own is part of the text
            for li in range(t.line + 1, min(below, t.line + 6)):
                l = ls[li]
                if below < len(ls) and l['m'] - prev <= 2.0 * h and edge is not None and edge - l['w'][0].x0 > 1.5 * h and dated is not None and abs(l['w'][0].x0 - dated) < 1.5 * h and not (ds[li] and ds[li][0][0] == 0) and (t.page, li + 1) not in head and (re.search(r'\d', l['t']) or l['t'].isupper() or len(l['w']) > 4) and not any(u.x1 > t.x0 for u in self.at[t.page, li]) \
                        and abs(l['h'] - h) <= 0.25 * h and l['w'][-1].x1 < t.x0 and (t.page, li) not in head and not _SUMWORD.search(l['t']) and not _BAL.search(l['t']) and not _SEC_IN.match(l['t']) and not _SEC_OUT.match(l['t']):
                    year = str(r.get('date') or '')[:4]      # '1 May' over '2026' in a narrow date column
                    out = [w.t for w in l['w'] if not (w.t == year and w.x0 < edge - h) and re.search(r'[^\W\d_]{3}|\d{4}', w.t) and not any(x in glued for x in _norm(w.t))]
                    if out:
                        self.doubt('text', 'A line under it is in no description: ' + l['t'][:80], [i], r['page']); break
                if edge is None or l['m'] - prev > 2.0 * h or ds[li] and ds[li][0][0] <= 1 and not (dated and l['w'][0].x0 > dated + h) or self.at[t.page, li] or abs(l['w'][0].x0 - edge) > 1.5 * h or abs(l['h'] - h) > 0.25 * h:
                    break
                prev = l['m']
                k = order.index(i) + 1
                then = ''.join(_norm(self.tx[order[k]]['description'] or '')) if k < len(order) else ''
                gone = [w.t for w in l['w'] if re.search(r'[^\W\d_]{3}|\d{4}', w.t) and not _D1.match(w.t) and not any(x in glued or x in then for x in _norm(w.t))]
                if gone and not re.fullmatch(r'\*{2,}[^*]+\*{2,}', l['t'].strip()) and not _SUMWORD.search(l['t']) and not _BAL.search(l['t']) and not _SEC_IN.match(l['t']) and not _SEC_OUT.match(l['t']):
                    self.doubt('text', 'Its description leaves out the line under it: ' + l['t'][:80], [i], r['page'])
                break

    def gap_in(self, pi, x0, y0, x1, y1, top, end):
        """Is there room for a row in this picture: a strip without any text, as wide as a row, between the first and the last row?"""
        lo, hi = max(y0, top), min(y1, end)
        ys = sorted(l['m'] for l in self.lines[pi] if lo <= l['m'] <= hi and l['w'][0].x0 < x1 and l['w'][-1].x1 > x0)
        steps = [b - a for a, b in zip([lo] + ys, ys + [hi])]
        return x1 - x0 > 200 and hi - lo > 7 and max(steps) > (7 if not ys else 16)

    def compare(self):
        for pi in sorted(self.ocr):
            self.doubt('compare', 'This page is a scan. Letters and dates in a scan can be misread without anything showing it.', self.rows_of(pi), pi + 1, scan=True)
        bare = {a: p['ok'] is False for a, p in self.proof.items() if not p['ok']}
        for pi in range(len(self.lines)) if bare else ():
            rows = [i for i in self.rows_of(pi) if None in bare or self.tx[i].get('account') in bare]
            if rows and pi not in self.ocr:
                self.doubt('compare', "The rows of this statement don't add up to what it prints, so any of them can be wrong or missing." if any(v and (a is None or any(self.tx[i].get('account') == a for i in rows)) for a, v in bare.items())
                           else 'Nothing printed on this statement can prove its rows: no balances and no totals to add up to.', rows, pi + 1)


def mix(base, picks):
    """The reading the answers choose. base: a result with summary['readings']; picks: 'card' or 'bank' for each of its
    cardOrBankParts. The two readings hold the same rows in the same order; every account takes its rows and totals from its own."""
    said, parts = base['summary']['readings'], base['summary']['cardOrBankParts']
    if len(set(picks)) == 1:
        return said[picks[0]]
    of = lambda acc: said[next((k for p, k in zip(parts, picks) if acc in p['accounts']), picks[0])]
    names = [a['account'] for a in said['card']['summary']['accounts']]
    accts = [of(a)['summary']['accounts'][i] for i, a in enumerate(names)]
    total = lambda k: round(sum(a.get(k) or 0 for a in accts), 2)
    ok = False if any(a['reconciled'] is False for a in accts) else True if all(a['reconciled'] for a in accts) else None
    turn = []       # the dates read the other way round, from the reading each account was given
    for a in names:
        w = of(a)['summary'].get('otherWay')
        own = next((q for q in (w['summary'].get('accounts') or []) if q['account'] == a), None) if w else None
        turn.append(own and (own, [t for t in w['transactions'] if t.get('account') == a]))
    other = {'transactions': [t for _, ts in turn for t in ts], 'summary': {**of(names[0])['summary']['otherWay']['summary'], 'accounts': [a for a, _ in turn]}} if all(turn) else None
    return {'transactions': [of(t.get('account'))['transactions'][i] for i, t in enumerate(said['card']['transactions'])],
            'summary': {**of(names[0])['summary'], 'accounts': accts, 'reconciled': ok, **{k: total(k) for k in ('totalCredits', 'totalDebits', 'netChange', 'rowsFailingBalanceCheck')},
                        'signUnsure': ok is None and any(bool(r['summary'].get('signUnsure')) for r in said.values()), 'otherWay': other}}


def recount(res, before):
    """The sums and the check of a reading whose rows were corrected by hand. before: the summary as it was read."""
    def one(a, was, rows):
        rows = [t for t in rows if not t.get('pending')]
        amt, days = [t['amount'] or 0 for t in rows], [t['date'] for t in rows if t.get('date')]
        old = (was.get('totalCredits'), was.get('totalDebits'))
        a.update(transactions=len(rows), totalCredits=round(sum(v for v in amt if v > 0), 2), totalDebits=round(-sum(v for v in amt if v < 0), 2), netChange=round(sum(amt), 2),
                 firstDate=min(days) if days else None, lastDate=max(days) if days else None)
        a.pop('difference', None)
        op, cl = a.get('openingBalance'), a.get('closingBalance')
        turned = a.get('statementType', res['summary'].get('statementType')) == 'credit card' and not (min(op or 0, cl or 0, *[t.get('balance') or 0 for t in rows]) < 0 and op is not None and cl is not None and abs(op + sum(amt) - cl) < 0.006)
        # the printed balance can also be the credit that is left: then every amount moves it the other way
        best = None
        for way in ((-1, 1) if turned else (1, -1)):
            prev, bad, marks = op, 0, []
            for t in rows:
                mark = None
                if t.get('balance') is not None:
                    if prev is not None:
                        ok = abs(prev + way * (t['amount'] or 0) - t['balance']) < 0.006
                        mark = 'ok' if ok else 'mismatch'; bad += not ok
                    prev = t['balance']
                elif prev is not None:
                    prev = round(prev + way * (t['amount'] or 0), 2)
                marks.append(mark)
            off = bad + (op is not None and cl is not None and abs(op + way * sum(amt) - cl) > 0.006)
            if best is None or off == 0 < best[0]:
                best = (off, way, bad, marks)
        _, way, bad, marks = best
        for t, m in zip(rows, marks):
            t['balanceCheck'] = m
        a['rowsFailingBalanceCheck'] = bad
        if op is not None and cl is not None:
            a['difference'] = round(op + way * sum(amt) - cl, 2)
            a['reconciled'] = abs(a['difference']) < 0.006 and not bad
        else:       # printed totals can't be read again here: they still hold only while the sums are what they were
            a['reconciled'] = False if bad else was.get('reconciled') if old == (a['totalCredits'], a['totalDebits']) else None
            if a.get('printedTotalsCheck') and old != (a['totalCredits'], a['totalDebits']):
                a['printedTotalsCheck'] = 'mismatch'
    sm, tx = res['summary'], res['transactions']
    for t in tx:
        t['debit'] = round(-t['amount'], 2) if t.get('amount') is not None and t['amount'] < 0 else None
        t['credit'] = t['amount'] if t.get('amount') is not None and t['amount'] > 0 else None
    accts = sm.get('accounts')
    if isinstance(accts, list) and accts:
        for a, was in zip(accts, before['accounts']):
            one(a, was, [t for t in tx if t.get('account') == a.get('account')])
        days = [t['date'] for t in tx if t.get('date')]
        sm.update({k: round(sum(a.get(k) or 0 for a in accts), 2) for k in ('totalCredits', 'totalDebits', 'netChange', 'rowsFailingBalanceCheck')}, transactions=len(tx), firstDate=min(days) if days else None, lastDate=max(days) if days else None,
                  reconciled=False if any(a['reconciled'] is False for a in accts) else True if all(a['reconciled'] for a in accts) else None)
    else:
        one(sm, before, tx); sm['transactions'] = len(tx)
    return res


def check(pages, res, ocr_pages=(), pictures=()):
    """pages: the words of each page (anything with x0, y0, x1, y1, t). pictures: (page number from 0, x0, y0, x1, y1) of pictures in a page with text."""
    k = _Look(pages, res, ocr_pages)
    if not k.tx:
        return {'doubts': [], 'facts': []}
    k.place(); k._columns(); k.numbers(); k.add_up(); k.when(); k.missed(); k.loose(); k.ways(); k.two_amounts(); k.kind(); k.posted(); k.printed_totals(); k.empty_part(); k.pages_gone(); k.open_end(); k.twice(); k.copies(); k.apart(); k.number(); k.whose(); k.text(); k.compare()
    heads = {(h[0], h[1]) for h in k.heads}
    for pi, x0, y0, x1, y1 in pictures:
        t = [s for s in k.spot.values() if s.page == pi]
        top, end = min((s.y for s in t), default=0), max((s.y for s in t), default=1e9)
        # rows can stand anywhere between the heading of the table and the closing balance, also above the first row we could read and under the last
        if t:
            marks = [(l['m'], (pi, li) in heads or bool(_OPENS.search(l['t']))) for li, l in enumerate(k.lines[pi]) if (pi, li) in heads or re.search(r'\b(balance|total)\b|\bforward\b', l['t'], re.I)]
            first, last = max((m + 5 for m, h in marks if h and m < top - 3), default=top - 14), min((m - 5 for m, _ in marks if m > end + 3), default=end + 24)
        else:
            first, last = 0, 1e9
        if k._sure() and not k.gap_in(pi, x0, y0, x1, y1, first, last):
            continue    # the balances add up, and the picture leaves no room for rows between the rows: two that cancel each other could hide there
        here = next((d for d in k.doubts if d['kind'] == 'compare' and d['page'] == pi + 1), None)
        # a page that is compared anyway: say so of any picture below its headings; otherwise only of one next to the rows
        if pi not in k.ocr and y1 > min(top - 12, first) and (here or y0 < max(end + 40, last) or not t) and x1 - x0 > 120 and not (here and here.get('picture')):
            if here:
                here['text'] += ' Part of this page is a picture, which we could not read: look inside it for rows, because none of those are in the table.'; here['picture'] = True
            else:
                k.doubt('compare', 'Part of this page is a picture, which we could not read. Look for rows inside it.', k.rows_of(pi), pi + 1, picture=True)
    good = [p['ok'] for p in k.proof.values()]
    if all(good):
        k.facts.append('Printed totals match' if set(good) == {'totals'} else 'Printed balances match')
    if len(k.spot) == len(k.tx) and not any(d['kind'] in ('missed', 'row') for d in k.doubts):
        k.facts.append('Every row on the page is in the file')
    return {'doubts': k.doubts, 'facts': k.facts}
