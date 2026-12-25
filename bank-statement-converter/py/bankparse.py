"""Bank and credit card statement parser: PDF word positions -> transactions, with a balance check.

Works from words with boxes (text layer, or OCR words for scans), so it is layout-generic:
1. group words into lines; find the column header (Date / Description / Debit / Credit / Amount / Balance);
2. a line that starts with a date (or carries amounts under a day-grouped date) starts a transaction;
   lines below it with only text are its description continuation;
3. each amount is put in the nearest money column; the sign comes from, in order of trust:
   the running balance (prev + amount == balance), debit/credit columns, -, (), trailing -, DR/CR marks,
   the section heading (Deposits / Withdrawals), card-statement convention;
4. years are filled in for MM/DD dates from the statement's own full dates, across a Dec-Jan boundary;
5. every row is checked against the printed balance, and opening + sum == closing is checked per file.
Amount convention: money out (purchase, withdrawal, fee) is negative, money in is positive.
"""
import functools, re, difflib, zlib, datetime as dt

MON = {m: i + 1 for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}
MON.update({'sept': 9, 'june': 6, 'july': 7, 'january': 1, 'february': 2, 'march': 3, 'april': 4, 'august': 8,
            'september': 9, 'october': 10, 'november': 11, 'december': 12})
MONEY_US = re.compile(r'^(?P<pre>[-(+]?)(?P<cur>[$€£¥₹]|USD|EUR|GBP|INR|CAD|AUD|NZD|CHF|SGD|ZAR|HKD|Rs\.?|(?:US|CA|C|AU|A|NZ|S|HK)\$)?\s?(?P<pre2>-?)(?P<num>\d{1,3}(?:,\d{2})*,\d{3}\.\d{2}|\d{1,3}(?:,\d{3})*\.\d{2}|\d*\.\d{2})(?P<post>-|\+|\)|CR|DR|Cr|Dr|cr|dr|OD|od)?$')
MONEY_EU = re.compile(r'^(?P<pre>[-(+]?)(?P<cur>[$€£¥₹]|USD|EUR|GBP|INR|CAD|AUD|NZD|CHF|SGD|ZAR|HKD|Rs\.?|(?:US|CA|C|AU|A|NZ|S|HK)\$)?\s?(?P<pre2>-?)(?P<num>\d{1,3}(?:[.\s]\d{3})*,\d{2}|\d*,\d{2})(?P<post>-|\+|\)|CR|DR|Cr|Dr|cr|dr|OD|od|S|H)?$')
D_NUM = re.compile(r'^(\d{1,2})([/\-])(\d{1,2})(?:\2(\d{2}|\d{4}))?$|^(\d{1,2})\.(\d{1,2})\.(\d{2}|\d{4})?$')
D_ISO = re.compile(r'^(\d{4})-(\d{2})-(\d{2})$')
D_DMONY = re.compile(r'^(\d{1,2})[-\s]?([A-Za-z]{3,9})\.?(?:[-\s,]+(\d{2}|\d{4}))?$')
YEAR = re.compile(r'^(19|20)\d{2}$')
# month words: exact names only. 'MARATHON 15' and 'MARKET 22' start with 'mar' and are shops, not dates
_MON_OTHER = {'mars': 3, 'marzo': 3, 'marz': 3, 'juni': 6, 'juli': 7, 'junio': 6, 'julio': 7, 'januar': 1, 'januari': 1, 'februar': 2,
              'februari': 2, 'febrero': 2, 'febbraio': 2, 'augustus': 8, 'aprile': 4, 'septembre': 9, 'septiembre': 9, 'octobre': 10,
              'octubre': 10, 'novembre': 11, 'noviembre': 11, 'novembro': 11, 'decembre': 12}
_MON_LONG = [m for m in MON if len(m) >= 7]


def _mon(t):
    """Month number of a month name or its usual abbreviation, else None. Long names may hold an OCR slip ('Decernber')."""
    t = t.lower().rstrip('.')
    if t in MON:
        return MON[t]
    if t in _MON_OTHER:
        return _MON_OTHER[t]
    if 7 <= len(t) <= 10 and t.isalpha() and t[:3] in MON:
        for m in _MON_LONG:
            if m[:3] == t[:3] and difflib.SequenceMatcher(None, t, m).ratio() >= 0.8:
                return MON[m]
    return None


BAL_ON = re.compile(r'^\s*balance\s+on\s+\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}\s*$', re.I)   # Lloyds: 'Balance on 01 June 2024'
_LEGEND = re.compile(r'^\s*transaction\s+types\b', re.I)
SKIP_BAL = re.compile(r'balance\s+(brought|carried|b/f|c/f)|(brought|carried)\s+forward|^b/?f$|^c/?f$', re.I)
OPEN_BAL = re.compile(r'\b(alter\s+kontostand|anfangssaldo|ancien\s+solde|solde\s+(pr[ée]c[ée]dent|initial|au\s+d[ée]but)|saldo\s+(anterior|inicial|iniziale|precedente))|\b(opening|beginning|b[a-z]ginning|previous|starting|start|prior|old|last statement)\s+(balance|bal\.?)(?![a-z])|(?:^\W*|(?<=[/.-]\d\d\s)|(?<=[/.-]\d{4}\s)|(?<=(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s\d\d\s)|(?<=\d\s(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s)|(?<=(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s\d{4}\s))(your\s+)?(previous|prior)\s+statement\s+balance(?=\W*(?:$|\d|(?:as\s+of|on|at)\s+[\w/]*\d|(?:usd|gbp|eur|cad|aud)\b))|balance\s+(at\s+start|brought forward|b/f|from previous|last statement)|\bopening\b(?=\W*(?:$|\d|(?:balance|bal|ledger|book|value|amount|funds|total|on|at|as|date|account|position|usd|eur|gbp|cad|aud|inr)\b))', re.I)
CLOSE_BAL = re.compile(r'\b(neuer\s+kontostand|endsaldo|nouveau\s+solde|solde\s+(final|au\s+\d)|saldo\s+(final|finale))|\b(closing|ending|new|end|final)\s+(balance|bal\.?)(?![a-z])|(?:^\W*|(?<=[/.-]\d\d\s)|(?<=[/.-]\d{4}\s)|(?<=(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s\d\d\s)|(?<=\d\s(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s)|(?<=(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s\d{4}\s))(your\s+)?((current\s+)?statement\s+balance|balance\s+this\s+statement)(?=\W*(?:$|\d|(?:as\s+of|on|at)\s+[\w/]*\d|(?:usd|gbp|eur|cad|aud)\b))|balance\s+(at\s+end|carried forward|c/f)', re.I)
TOTAL = re.compile(r'^\s*(sub|(closing|ending|final|period|page|statement|column|account|monthly?)\s+)?totals?\b(?!\s+(?:wine|tools?|fitness|beverage|nutrition|energies|petroleum|tan|beauty|vision|hockey|pets?|play|sports?|garage|station|oil|express|erg)\b)|\btotal\s+(deposits|withdrawals|credits|debits|checks|fees|payments|purchases|for|of)', re.I)
TOT_CR = re.compile(r'\b(deposits|credits|additions|money in|paid in)\b', re.I)
TOT_DB = re.compile(r'\b(withdrawals|debits|subtractions|purchases|money out|paid out)\b', re.I)
TOT_DB_ALL = re.compile(r'\b(withdrawals|debits|subtractions|purchases|money out|paid out|checks|cheques|fees|service charges)\b', re.I)
CREDIT_SEC = re.compile(r'^(deposits?|credits?(?!\s+(card|limit|line|union))|additions|other credits|payments and( other)? credits|money in|paid in|electronic deposits|deposits and( other)? (additions|credits))\b', re.I)
DEBIT_SEC = re.compile(r'^(new (charges|purchases)|withdrawals?|debits?|subtractions|checks?( paid)?|cheques|fees|service (charges|fees)|purchases?( and (adjustments|other charges))?|card (purchases|transactions)|interest charged|fees charged|cash advances?|balance transfers?|atm|electronic (withdrawals|payments)|other (debits|withdrawals)|money out|paid out|withdrawals and( other)? (subtractions|debits))\b', re.I)
H_DEBIT = re.compile(r'^(débits?|soll|belastung|lastschrift|cargos?|addebiti|uscite|debet|debits?|debited|withdrawn|spent|withdrawals?|paid\s*out|money\s*out|payments?|charges?|dr|out|withdrawal\s*amount|debit\s*amount|subtractions)$', re.I)
H_CREDIT = re.compile(r'^(crédits?|haben|gutschrift|abonos?|accrediti|entrate|credits?|credited|deposited|received|deposits?|paid\s*in|money\s*in|receipts?|cr|in|deposit\s*amount|credit\s*amount|additions)$', re.I)
H_AMOUNT = re.compile(r'^(betrag|umsatz|montant|importe|importo|bedrag|amount|amounts|\$\s*amount|transaction\s*amount|value|amount\s*\(\S+\))$', re.I)
H_BAL = re.compile(r'^(saldo|solde|kontostand|balance|running\s*balance|daily\s*balance|ledger\s*balance|balance\s*\(\S+\))$', re.I)
# what is left to borrow or spend: never an amount, never money in ('Available Balance' and 'Balance Available' stay a balance)
H_AVAIL = re.compile(r'^((available|avail\.?|remaining|unused|open)\s*(credit|cr\.?|funds|spend)|credit\s*(available|avail\.?|remaining|left)|funds\s*(available|remaining)|available(\s*to\s*(spend|use|borrow))?|(open|available)\s*to\s*buy)$', re.I)
H_DATE = re.compile(r'^(buchungstag|buchungsdatum|datum|date\s*(d[\'’]\s*)?op[ée]ration|fecha|date|txn\s*date|tran\.?\s*date|trans\.?\s*date|transaction\s*date|date\s*of\s*(transaction|trans\.?)|post(ing|ed)?\s*date|booking\s*date|trans|post|date\s*posted|effective\s*date)$', re.I)
H_ODATE = re.compile(r'^(valuta|wertstellung|date\s*(de\s*)?valeur|valeur|fecha\s*valor|value\s*(dt|date)\.?|val\.?\s*date)$', re.I)
H_REF = re.compile(r'^(number|no\.?|check\s*(number|no\.?|#)|chq\.?\s*(no\.?)?|chq\.?/ref\.?\s*no\.?|cheque\s*(number|no\.?)|ref(erence)?\.?\s*(no\.?|number|#)?|check|serial\s*(no\.?)?|doc\.?\s*no\.?)$', re.I)
H_DESC = re.compile(r'^(verwendungszweck|buchungstext|vorgang|libell[ée]|op[ée]rations?|nature\s*des\s*op[ée]rations|concepto|descripci[óo]n|descrizione|causale|omschrijving|description|details|transaction\s*details|particulars|narrative|narration|remarks|paym\s*ent\s*type\s*and\s*details|transaction|memo|reference|merchant|merchant\s*name(\s*or\s*transaction\s*description)?|transaction\s*description)$', re.I)
CHECK_SUMMARY = re.compile(r'summary\s+(by|of)\s+((cleared|paid)\s+)?checks?\b|checks?\s+cleared\s+for\b', re.I)
NOT_TX = re.compile(r'^\s*balance\s+of\b|\b(avg|average)\s+daily\s+balance\b|\btotal\b.*\bfees\b|\bcredit\s+(limit|available)\b|\bavailable\s+credit\b|\bpayment\s+of\s+\S+\s+is\s+due\b|\byear[-\s]to[-\s]date\b|\bytd\b', re.I)
CARD_HINT = re.compile(r'balance\s+owed|credit\s+(card|limit)|minimum\s+payment|payment\s+due\s+date|new\s+balance\s+total|statement\s+closing\s+date|card\s*member', re.I)
_FX_LINE = re.compile(r'\bexch(ange|g|\.)?\s*rate\b|(^|\s)[x×@]\s*\d+[.,]\d{4,}(?![\d%]|\s%)|\brate:?\s*\d+[.,]\d{4,}(?![\d%]|\s%)', re.I)      # '24.99 X 1.392957183 (EXCHG RATE)', not '@ 4.2500%'
# 'USD 25.00', '25.00 US DOLLARS', 'US$ 25.00' alone on a line under a purchase: what it cost abroad
_FX_NAMES = r"(?:(?:u\.?s\.?|american|canadian|australian|new\s+zealand|singapore|hong\s+kong|mexican|swiss|indian|british|japanese|chinese|brazilian|danish|norwegian|swedish|polish|turkish|thai|czech|hungarian|philippine|colombian|chilean|argentine|south\s+african)\s+)?(?:dollars?|euros?|pounds?(?:\s+sterling)?|sterling|pesos?|yen|yuan|renminbi|won|rand|rupees?|francs?|kron[aeo]r?|krona|kronor|reais|real|lira|dirhams?|shekels?|baht|zloty|forint|koruna|riyals?|ringgit|rupiah)|(?:US|CA|C|AU|A|NZ|S|HK|MX|R)\s?\$|[€£¥₹]|AED|ARS|AUD|BDT|BGN|BHD|BRL|CAD|CHF|CLP|CNY|COP|CRC|CZK|DKK|DOP|EGP|EUR|FJD|GBP|GEL|GHS|HKD|HRK|HUF|IDR|ILS|INR|ISK|JMD|JOD|JPY|KES|KRW|KWD|KZT|LBP|LKR|MAD|MOP|MUR|MXN|MYR|NGN|NOK|NPR|NZD|OMR|PEN|PGK|PHP|PKR|PLN|PYG|QAR|RON|RSD|RUB|RWF|SAR|SEK|SGD|THB|TND|TRY|TTD|TWD|TZS|UAH|UGX|USD|UYU|VND|XAF|XCD|XOF|XPF|ZAR|ZMW"
_FX_ALONE = re.compile(r'^\W*(?:(?:in|local|amount|amt|original|foreign|purchase|transaction|currency)\W+)*(?:(?P<a>%s)\s*[-–−+(]*\s*(?:\d[\d.,\s]*|[.,]\d\d)|[-–−+(]*\s*(?:\d[\d.,\s]*|[.,]\d\d)[)\s-]*(?P<b>%s))\W*(?:CR|DR)?\W*$' % (_FX_NAMES, _FX_NAMES), re.I)
_FX_NAME = re.compile(r'^[A-Z. ]*\b(dollars?|pounds?(\s+sterling)?|euros?|pesos?|yen|yuan|won|rand|rupees?|francs?|kron[aeo]r?|krona|real|lira|dirhams?|shekels?|baht|zloty|forint)$', re.I)


def _under_rows(ls):
    """One page's lines as (line, kind): 'row' starts with a date, 'more' stands further right under a row and
    continues its description, 'head' is anything else."""
    left, out = None, []
    for l in ls:
        if _date_parts(l, 0) and len(l) > 1 and re.search(r'[A-Za-z]', ' '.join(w.t for w in l[1:])) and not re.match(r'\W*(to|through|thru|until|and|[-–])\b', ' '.join(w.t for w in l[_date_parts(l, 0)[3]:]) + ' ', re.I):
            left = l[0].x0; out.append((l, 'row'))
        elif left is not None and l[0].x0 > left + 15 and not _header_roles(l):
            out.append((l, 'more'))
        else:
            out.append((l, 'head'))
    return out


def _heading_lines(pages):
    """The text of the lines that aren't transactions, and how many of them stand above the first one."""
    heads, first = [], None
    for p in pages:
        for l, kind in _under_rows(lines_of(p)):
            if kind == 'head':
                heads.append(' '.join(w.t for w in l))
            elif first is None:
                first = len(heads)
    return heads, len(heads) if first is None else first


def _names_shop(desc):
    """Is there more in a rate line's text than the currency and the rate ('EURO X (EXCHG RATE)')?"""
    rest, n = re.subn(r'\b(dollars?|pounds?|sterling|euros?|pesos?|yen|yuan|won|rand|rupees?|francs?|kron[aeo]r?|krona|real|lira|dirhams?|shekels?|baht|zloty|forint)\b', ' ', desc, flags=re.I)
    rest = re.findall(r"[A-Za-z][A-Za-z&.'-]*[A-Za-z]", re.sub(r'\b(exch\w*|rate|(' + '|'.join(_CUR_CODES) + r'))\b', ' ', rest, flags=re.I))
    return len(rest) > (1 if n else 0)      # 'CANADIAN DOLLAR 24.99 X ...' names no shop


_PEND_NOTE = 'Listed as pending: not posted to the account yet. Leave it out if it appears again on the next statement.'
_PEND_IN = 'Listed as pending, but the closing balance printed on the statement already counts it.'
_PEND_HEAD = re.compile(r'^\s*(?:transactions?\s+(?:not\s+(?:yet\s+)?posted|pending)\s*:?\s*$|(?:(?:your|other|current|memo[- ]?posted|pending|outstanding|temporary)\s+)*(?:pending|authori[sz]ed|unposted|not\s+(?:yet\s+)?posted|processing|memo[- ]?posted|(?=holds?\b|authori[sz]ation))\s*((?:card\s+|debit\s+card\s+)?(?:transactions?|activity|items?|purchases?|charges?|authori[sz]ations?|holds?|debits?|credits?|payments?|deposits?|withdrawals?)(?:\s*(?:and|&|/)\s*(?:holds?|authori[sz]ations?|credits?|deposits?|charges?))?)?\s*(\(\s*\d+\s*\))?\s*:?\s*$)', re.I)
_POST_HEAD = re.compile(r"^(?=(\W*[^\W\d_][\w'&/-]*){1,6}\W*(\(?\d+\)?\W*)?$)(?!.*\b(pending|processing|authori[sz]\w+|not\s+(yet\s+)?posted|unposted)\b)"
                        r".*\b(posted|completed|cleared|booked|settled|processed|(transactions?|activity|items?|purchases?|payments?|deposits?|withdrawals?|credits?|debits?)(\s+(history|details?))?\W*(\(?\d+\)?\W*)?$)", re.I)
_HEAD_DATES = re.compile(r'\b\d{1,4}([./-]\d{1,4}){1,2}\b|\b(jan|feb|mar|apr|may|june?|july?|aug|sept?|oct|nov|dec)[a-z]*\.?\b|\b\d{1,4}(st|nd|rd|th)?\b|\b(from|to|through|thru|until|since|between|and|as\s+of|for|on)\b|[–,:-]', re.I)
_PEND_NONE = re.compile(r'^\W*(there\s+are\s+|you\s+have\s+)?no\s+pending\b(?!.*\d[.,]\d\d)', re.I)
FOOTER = re.compile(r'^page\s+\d+(\s+of\s+\d+)?$|^\d+\s+of\s+\d+$|^\d{1,3}$', re.I)


class Word:
    __slots__ = ('x0', 'y0', 'x1', 'y1', 't')

    def __init__(self, x0, y0, x1, y1, t):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.t = re.sub(r"(?<=\d)['’](?=\d{3}(?!\d))", ',', t) if ("'" in t or '’' in t) and re.fullmatch(r"\W*(\d{1,3}(['’]\d{3})+)([.,]\d\d)?\W*(CR|DR)?", t) else t        # Swiss: 1'234.50


def skew_slope(words):
    """Median dy/dx between neighbouring words of the same text line (scans and photos are often tilted)."""
    if len(words) < 20:
        return 0.0
    hs = sorted(w.y1 - w.y0 for w in words)
    h = hs[len(hs) // 2] or 8
    by_y = sorted(words, key=lambda w: (w.y0 + w.y1) / 2)
    slopes = []
    for i, w in enumerate(by_y):
        cy, best = (w.y0 + w.y1) / 2, None
        for j in range(max(0, i - 12), min(len(by_y), i + 13)):
            v = by_y[j]
            if v is w or v.x0 <= w.x1:
                continue
            gap = v.x0 - w.x1
            dy = (v.y0 + v.y1) / 2 - cy
            if gap < h * 2.5 and abs(dy) < h * 0.6 and abs((v.y1 - v.y0) - (w.y1 - w.y0)) < h * 0.4:
                if best is None or gap < best[0]:
                    best = (gap, dy / max(1.0, (v.x0 + v.x1) / 2 - (w.x0 + w.x1) / 2))
        if best:
            slopes.append(best[1])
    if len(slopes) < 10:
        return 0.0
    slopes.sort()
    m = slopes[len(slopes) // 2]
    return m if abs(m) > 0.002 else 0.0


def deskew(words):
    m = skew_slope(words)
    if not m:
        return words
    return [Word(w.x0, w.y0 - m * w.x0, w.x1, w.y1 - m * w.x0, w.t) for w in words]


def lines_of(words, tol=None):
    """Group words into visual lines (top to bottom, left to right)."""
    ws = sorted(deskew(words), key=lambda w: ((w.y0 + w.y1) / 2, w.x0))
    if not ws:
        return []
    hs = sorted(w.y1 - w.y0 for w in ws)
    h = hs[len(hs) // 2] or 8
    tol = tol or h * 0.45
    out, cur, cy = [], [], None
    for w in ws:
        y = (w.y0 + w.y1) / 2
        if cur and abs(y - cy) > tol:
            out.append(sorted(cur, key=lambda w: w.x0)); cur = []
        if not cur:
            cy = y
        cur.append(w)
    if cur:
        out.append(sorted(cur, key=lambda w: w.x0))
    return out


def _fix_ocr_num(t):
    t = re.sub(r'(\d\.\d\d)\.(CR|DR)?$', r'\1\2', t)
    if re.fullmatch(r'[-(]?\d{1,3}(\.\d{3})+\.\d\d[-)]?', t):
        t = t[:t.rfind('.')].replace('.', ',') + t[t.rfind('.'):]   # '-3.017.05': a comma misread as a point
    t = re.sub(r'^([\d,]*\d)-(\d\d)$', r'\1.\2', t)
    t = re.sub(r'(\d)[:;](\d\d)(?=$|[-)]|CR|DR)', r'\1.\2', t)
    if re.match(r'^-?[\d.,]+,\d\d[SH]$', t) or re.match(r'^-?[\d.,]*\d[.,]\d\d(OD|CR|DR)$', t):   # S/H, OD marks, not OCR'd digits
        return t
    if MONEY_US.match(t) or MONEY_EU.match(t):
        return t        # already a clean amount: don't turn the letters of 'USD12.00' or 'INR500.00' into digits
    if sum(ch.isdigit() for ch in t) >= max(2, len(t) // 2):
        t = t.translate(str.maketrans({'O': '0', 'o': '0', 'l': '1', 'I': '1', '|': '1', 'S': '5', 'B': '8'}))
        t = t.replace(',,', ',').replace('..', '.')
    return t


def parse_money(t, style):
    t = t.replace('−', '-').replace('–', '-').replace('—', '-')
    m = (MONEY_EU if style == 'eu' else MONEY_US).match(t)
    if not m:
        return None
    num = m.group('num')
    num = re.sub(r'[\s.]', '', num).replace(',', '.') if style == 'eu' else num.replace(',', '')
    v = float(num)
    pre, post = m.group('pre') + m.group('pre2'), (m.group('post') or '').upper()
    mark = None
    if '-' in pre or post == '-' or (pre.startswith('(') and post == ')'):
        mark = '-'
    elif post in ('DR', 'S'):
        mark = 'DR'
    elif post == 'OD':
        mark = '-'
    elif post in ('CR', 'H'):
        mark = 'CR'
    elif pre == '+' or post == '+':
        mark = '+'
    return v, mark


def number_style(all_text_tokens):
    all_text_tokens = [t for t in all_text_tokens if not re.match(r'^\d{1,2}\.\d{1,2}\.(\d{2}|\d{4})?$', t)]
    us = sum(1 for t in all_text_tokens if re.search(r'\d,\d{3}\.\d\d\b|^[-+(]?\d+\.\d\d\b', t))
    eu = sum(1 for t in all_text_tokens if re.search(r'\d[.\s]\d{3},\d\d\b|^[-+(]?\d+,\d\d\b', t))
    return 'eu' if eu > us else 'us'


def _merge_tokens(line, style):
    """Join split money pieces ('$' '12.00', '12.00' 'CR', '12.00' '-', '1 234,56') and dates ('03' 'Oct' '2026')."""
    out = []
    i = 0
    while i < len(line):
        w = line[i]
        t = w.t
        nxt = line[i + 1] if i + 1 < len(line) else None
        gap = (nxt.x0 - w.x1) if nxt else 99
        h = max(w.y1 - w.y0, 4)
        if nxt and t in ('$', '€', '£', '₹', 'Rs', 'Rs.', '-', '+', '(', '-$', '-€', '-£', '-₹') and gap < h * 0.8 and parse_money(t + nxt.t, style):
            nxt = Word(w.x0, w.y0, nxt.x1, nxt.y1, t + nxt.t); line = line[:i] + [nxt] + line[i + 2:]; continue
        if nxt and re.match(r'^-?[$€£]?[\d.,:;]*\d\)?$', t) and (nxt.t.upper() in ('CR', 'DR', '-', 'OD') or (style == 'eu' and (nxt.t == '+' or nxt.t.rstrip('.,') in ('S', 'H')))) and gap < h * 1.2:
            out.append(Word(w.x0, w.y0, nxt.x1, nxt.y1, t + (nxt.t.rstrip('.,') if nxt.t.rstrip('.,') in ('S', 'H') else nxt.t))); i += 2; continue
        if style == 'us' and nxt and re.match(r'^-\d{1,3}$', t) and re.fullmatch(r'\d{3}\.\d\d-?', nxt.t) and gap < h * 0.8:
            # '-1 200.00': a minus sign and a comma lost on a photocopy's text layer
            nxt = Word(w.x0, w.y0, nxt.x1, nxt.y1, t + ',' + nxt.t); line = line[:i] + [nxt] + line[i + 2:]; continue
        nx2 = line[i + 2] if i + 2 < len(line) else None
        if style == 'eu' and nx2 and re.match(r'^-?\d{1,3}$', t) and re.fullmatch(r'\d{3}', nxt.t) and re.match(r'^\d{3},\d\d', nx2.t) \
                and gap < h * 0.6 and nx2.x0 - nxt.x1 < h * 0.6:
            # '1 234 567,89': three groups
            nxt = Word(w.x0, w.y0, nx2.x1, nx2.y1, t + nxt.t + nx2.t); line = line[:i] + [nxt] + line[i + 3:]; continue
        if style == 'eu' and nxt and re.match(r'^-?\d{1,3}$', t) and re.match(r'^\d{3},\d\d', nxt.t) and gap < h * 1.0:
            nxt = Word(w.x0, w.y0, nxt.x1, nxt.y1, t + nxt.t); line = line[:i] + [nxt] + line[i + 2:]; continue
        if nxt and re.match(r'^[-(]?[$€£]?\d{1,3}[,.]$', t) and re.match(r'^\d{3}[.,]\d\d\b', nxt.t) and gap < h * 0.8 and parse_money(t + nxt.t, style):
            nxt = Word(w.x0, w.y0, nxt.x1, nxt.y1, t + nxt.t); line = line[:i] + [nxt] + line[i + 2:]; continue
        out.append(w); i += 1
    return out


class Statement:
    def __init__(self):
        self.style = 'us'
        self.dayfirst = None


def _date_parts(tokens, start):
    """Try to read a date from tokens[start:]. Returns (d, m, y or None, n_tokens, kind) or None."""
    if start >= len(tokens):
        return None
    t0 = tokens[start].t.strip(',')
    m = re.fullmatch(r'([01]\d)[1Il|/(\[]([0-3]\d)[1Il|/(\[](20\d\d)', t0)
    if m and t0.count('/') < 2:
        # a photocopy's text layer read the slashes as 1, I or l ('1010112025', '10I09/2025')
        mo, dd = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12 and 1 <= dd <= 31:
            return mo, dd, int(m.group(3)), 1, 'num'
    m = D_ISO.match(t0)
    if m:
        return int(m.group(3)), int(m.group(2)), int(m.group(1)), 1, 'iso'
    m = D_NUM.match(t0)
    if m:
        g = m.groups()
        a, b, y = (g[0], g[2], g[3]) if g[0] else (g[4], g[5], g[6])
        return int(a), int(b), (int(y) if y else None), 1, 'num'
    # 03 Oct [2026] | 03-Oct-26 | 3Oct
    m = D_DMONY.match(t0)
    if m and _mon(m.group(2)) and 1 <= int(m.group(1)) <= 31:
        mon = _mon(m.group(2))
        y = int(m.group(3)) if m.group(3) else None
        return int(m.group(1)), mon, y, 1, 'dmon'
    if re.match(r'^\d{1,2}$', t0) and start + 1 < len(tokens):
        t1 = tokens[start + 1].t.strip(',.').lower()
        if _mon(t1) and 1 <= int(t0) <= 31:
            mon = _mon(t1); n = 2; y = None
            if start + 2 < len(tokens) and YEAR.match(tokens[start + 2].t.strip(',')):
                y = int(tokens[start + 2].t.strip(',')); n = 3
            elif start + 2 < len(tokens) and re.match(r'^\d{2}$', tokens[start + 2].t):   # 03 Jan 26
                a, b2 = tokens[start + 1], tokens[start + 2]
                prev_mon = start > 0 and _mon(tokens[start - 1].t.strip(',.'))
                if b2.x0 - a.x1 < (a.y1 - a.y0) * 0.9 and 5 <= int(b2.t) <= 40 and not prev_mon \
                        and (int(b2.t) >= 20 or not (start + 3 < len(tokens) and _mon(tokens[start + 3].t.strip(',.')))):     # '18 Jul 07 Aug' is two dates
                    y = 2000 + int(b2.t); n = 3
            return int(t0), mon, y, n, 'dmon'
    tl = t0.lower().rstrip('.')
    if _mon(tl) and start + 1 < len(tokens):
        t1 = tokens[start + 1].t.strip(',')
        if re.match(r'^\d{1,2}$', t1) and 1 <= int(t1) <= 31:
            mon = _mon(tl); n = 2; y = None
            if start + 2 < len(tokens) and YEAR.match(tokens[start + 2].t.strip(',')):
                y = int(tokens[start + 2].t.strip(',')); n = 3
            return int(t1), mon, y, n, 'mond'
    return None


_OUTWORD, _INWORD = r'(?:debits?|withdrawals?|money\s+out|paid\s+out|charges?|purchases?|dr)', r'(?:credits?|deposits?|money\s+in|paid\s+in|cr)'
_BOTHWAYS = re.compile(r'^\(?(?:%s\s*(?:/|\bor\b|\band\b|&|\()\s*%s|%s\s*(?:/|\bor\b|\band\b|&|\()\s*%s)\)?(\s+(amt\.?|amounts?))?:?$' % (_OUTWORD, _INWORD, _INWORD, _OUTWORD), re.I)


def _header_roles(line, left=None):
    """If this line is a column header, return [(role, x0, x1)] for its columns. `left`: a 'Credit' that stands here (x0, x1) is
    the second half of 'Available Credit'."""
    if len(line) > 2 and _date_parts(line, 0) and re.search(r'\d[.,]\d\d(-|CR|DR)?$', line[-1].t, re.I):
        return None         # '03/05 MERCHANT CREDIT -18.95' is a refund, not two column names
    toks = [w for w in line]
    for k in range(3, len(toks)):
        if re.match(r'^\d{1,2}\.$', toks[k].t) and k + 1 < len(toks) and toks[k + 1].t[:1].isalpha():
            toks = toks[:k]; break        # '9. List of deposits': a numbered note printed beside the table
    # merge two-word headers ("Paid out", "Trans Date", "Payment type and details") greedily
    phrases = []
    i = 0
    while i < len(toks):
        best = None
        for n in (5, 4, 3, 2, 1):
            if i + n > len(toks):
                continue
            seg = toks[i:i + n]
            if n > 1 and any(seg[k + 1].x0 - seg[k].x1 > (seg[k].y1 - seg[k].y0) * 1.5 for k in range(n - 1)):
                continue
            ph = ' '.join(w.t for w in seg).strip(':').rstrip('-')
            if _BOTHWAYS.match(ph):
                best = ('amount', seg[0].x0, seg[-1].x1, n); break      # 'Credit / Debit': one column, and the mark says which
            ph = re.sub(r'\s*\((\$|€|£|usd|eur|gbp|cad|aud|inr|rs\.?|₹)\)\s*$', '', ph, flags=re.I)
            ph = re.sub(r'\s+(\$|€|£|₹)$', '', ph)     # 'Paid Out £' (Unity Trust)
            full = ph
            ph = re.sub(r'\s+(amt\.?|amount)$', '', ph, flags=re.I) if not H_AMOUNT.match(ph) and not H_DEBIT.match(ph) and not H_CREDIT.match(ph) else ph
            ph = re.sub(r'^(closing|ending|ending\s+daily|running)\s+(balance)$', r'\2', ph, flags=re.I)
            for role, rx in (('avail', H_AVAIL), ('odate', H_ODATE), ('date', H_DATE), ('desc', H_DESC), ('ref', H_REF), ('debit', H_DEBIT), ('credit', H_CREDIT), ('amount', H_AMOUNT), ('balance', H_BAL)):
                if role == 'avail':
                    near = lambda k, rx: 0 <= k < len(toks) and re.match(rx, toks[k].t, re.I) and max(toks[k].x0 - seg[-1].x1, seg[0].x0 - toks[k].x1) < (seg[0].y1 - seg[0].y0) * 1.5
                    if not rx.match(full) or near(i + n, r'(bal(ance)?|funds|credit)\b') or n == 1 and near(i - 1, r'bal(ance)?\b') \
                            or n > 1 and re.match('credit', full, re.I) and seg[1].x0 - seg[0].x1 > (seg[0].y1 - seg[0].y0) * 0.8 and any(p[0] == 'debit' for p in phrases):
                        continue        # 'Available Balance' is a balance; in 'Debit  Credit  Available' the credit is a column of its own
                if rx.match(ph):
                    best = (role, seg[0].x0, seg[-1].x1, n); break
            if best:
                break
        if left and best and best[0] == 'credit' and left[0] < best[2] and best[1] < left[1]:
            best = ('avail', min(best[1], left[0]), max(best[2], left[1]), best[3])
        if best:
            phrases.append(best[:3]); i += best[3]
        else:
            phrases.append(('other', toks[i].x0, toks[i].x1)); i += 1
    if not any(p[0] == 'credit' for p in phrases):
        # a card's own pair of columns: 'Purchases' (or 'Charges') next to 'Payments', which there is money in
        said = lambda rx: [k for k, p in enumerate(phrases) if re.match(rx, ' '.join(w.t for w in toks if p[1] <= w.x0 and w.x1 <= p[2]).strip(':'), re.I)]
        paid, bought, fees = said(r'payments?$'), said(r'(purchases?|charges?)$'), said(r'(fees?|interest)$')
        if len(paid) == 1 and len(bought) == 1 and all(p[0] != 'other' or k in bought + fees or k < min(paid + bought) for k, p in enumerate(phrases)):      # not beside 'Received'
            phrases = [('credit' if k in paid else 'debit' if k in bought + fees else p[0],) + p[1:] for k, p in enumerate(phrases)]
    roles = [p for p in phrases if p[0] != 'other']
    seen = set()
    for k, p in enumerate(roles):     # second date column (post date / value date) is not the transaction date
        if p[0] == 'date' and 'date' in seen and not any(q[0] in ('debit', 'credit', 'amount', 'balance') for q in roles[:k]):
            roles[k] = ('odate', p[1], p[2])
        seen.add(p[0])
    kinds = {p[0] for p in roles}
    money = kinds & {'debit', 'credit', 'amount', 'balance'}
    if ('date' in kinds or 'desc' in kinds) and money and len(roles) >= max(2, len(phrases) - 2):
        return roles
    return None


def _own_money(line, hr, pages):
    """'USD Amount' beside 'EUR Amount': only the column in the account's own currency holds what was booked."""
    if sum(1 for c in hr if c[0] == 'amount') < 2:
        return hr
    said = {}
    for k, c in enumerate(hr):
        if c[0] == 'amount':
            near = ' '.join(w.t for w in line if w.x1 > c[1] - 12 and w.x0 < c[2] + 12)
            said[k] = {x for x in re.findall(r'\b[A-Z]{3}\b', near) if x in _CUR_CODES or x in _CUR_MORE} | {v for x, v in _CUR_SYMS.items() if x in near}
    own = _currency(pages)
    if len(said) == 2:
        # 'Amount' beside 'Foreign Amount'
        far = [k for k in said if re.search(r'\b(foreign|original|local|merchant)\b', ' '.join(w.t for w in line if w.x1 > hr[k][1] - 12 - 9 * (hr[k][2] - hr[k][1] < 60) * 6 and w.x0 < hr[k][2] + 2), re.I)]
        if len(far) == 1 and not any(re.search(r'\b(foreign|original|local|merchant)\b', ' '.join(w.t for w in line if w.x1 > hr[k][1] - 2 and w.x0 < hr[k][2] + 2), re.I) for k in said if k not in far):
            return [('foreign',) + c[1:] if k in far else c for k, c in enumerate(hr)]
    if own and sum(1 for v in said.values() if v == {own}) == 1 and all(v for v in said.values()):
        return [c if said.get(k, {own}) == {own} else ('foreign',) + c[1:] for k, c in enumerate(hr)]
    return hr


def _header_at(lines, li):
    """The header on this line, with 'Available' looked for just above and below it: 'Available' / 'Credit' on two lines."""
    hr = _header_roles(lines[li])
    if not hr or any(c[0] == 'avail' for c in hr):
        return hr
    y, h = lines[li][0].y0, lines[li][0].y1 - lines[li][0].y0
    for k in (li - 1, li + 1):
        near = lines[k] if 0 <= k < len(lines) else []
        if not near or len(near) > 6 or abs(near[0].y0 - y) > h * 2.2 or any(re.search(r'\d', w.t) for w in near):
            continue
        for w in near:
            if not re.match(r'(available|avail\.?|remaining)$', w.t, re.I) or any(v is not w and max(v.x0 - w.x1, w.x0 - v.x1) < h * 1.5 for v in near):
                continue        # (a word of a sentence or a title: 'Available Credit Summary')
            over = [j for j, c in enumerate(hr) if w.x0 < c[2] and c[1] < w.x1]
            if not over and w.x0 > min([c[1] for c in hr if c[0] in ('debit', 'credit', 'amount')] or [1e9]):
                return sorted(hr + [('avail', w.x0, w.x1)], key=lambda c: c[1])
            if len(over) == 1 and hr[over[0]][0] == 'credit':
                return _header_roles(lines[li], (w.x0, w.x1))
    return hr


def _left_to_spend(monies, cols, label):
    """The number printed under 'Available Credit', if there is one. `label`: a summary line, whose only number may stand anywhere."""
    mc = sorted((c for c in cols or [] if c[0] in ('avail', 'debit', 'credit', 'amount', 'balance')), key=lambda c: c[1])
    k = next((k for k, c in enumerate(mc) if c[0] == 'avail'), None)
    if k is None or label and len(monies) == 1:
        return []
    # its middle stands between the start of this heading and the start of the next, whichever side the numbers are lined up on
    mid = lambda m: (m[0].x0 + m[0].x1) / 2
    end = mc[k + 1][1] if k + 1 < len(mc) else 1e9
    under = [m for m in monies if mc[k][1] - 6 <= mid(m) < end]
    off = lambda m, c: min(abs(m[0].x1 - c[2]), abs(mid(m) - (c[1] + c[2]) / 2), abs(m[0].x0 - c[1]) + 3)
    if k + 1 < len(mc) or len(monies) == 1:      # with nothing to its right the last number is it; elsewhere it must also be the nearest column
        under = [m for m in under if all(off(m, mc[k]) < off(m, c) for c in mc if c is not mc[k])]
    return [max(under, key=mid)] if under else []


NOISE = re.compile(r'^[|©§~‘’\'`".,:;=_\-—–«»*•°]+$')


def _clean_ocr_line(l):
    """Drop OCR specks and stray marks; split glued date tokens (Jul'6 -> Jul 6, 08/01/2026. -> 08/01/2026)."""
    out = []
    for w in l:
        t = w.t
        if NOISE.match(t):
            continue
        t = re.sub(r'^[|©§~‘’`=]+', '', t)
        if not out:
            t = re.sub(r'^[!|\'"`;:,.]+(?=\d)', '', t)        # '!03/13': a speck glued before the date
            if re.fullmatch(r'[!|\'"`;:,.]+', t):
                continue                                      # '!' alone before the date
        t = re.sub(r'(?<=[A-Za-z])\.(?=[A-Za-z]{2})', ' ', t)          # POS.PURCHASE -> POS PURCHASE
        first_or_post = not out or (len(out) == 2 and _mon(out[0].t) and out[1].t.isdigit())
        if first_or_post and not t[:1].isdigit():
            mm = re.match(r'^([A-Za-z]{3})([0-9iIl|oO]{2})[.,]?$', t)
            if mm and mm.group(1).lower() in MON and re.search(r'\d', mm.group(2)):
                dd = mm.group(2).translate(str.maketrans('iIl|oO', '111100'))
                if 1 <= int(dd) <= 31:
                    t = mm.group(1) + dd                          # 'Juni0' -> 'Jun10'
            m = re.match(r'^([A-Za-z]{3,9})[\'.\-]?(\d{1,2})[.,]?$', t)
            if m and _mon(m.group(1)):
                half = (w.x0 + w.x1) / 2
                out.append(Word(w.x0, w.y0, half, w.y1, m.group(1))); out.append(Word(half, w.y0, w.x1, w.y1, m.group(2))); continue
        if not out:
            m0 = re.match(r'^[-.,:;~]+(\d{1,2}(?:[/.\-]\d{1,2}(?:[/.\-]\d{2,4})?)?)$', t)    # '-.05' speck glued to a day
            if m0:
                t = m0.group(1)
            m1 = re.match(r'^(\d{1,2})/(\d{1,2})(\d)$', t)       # '7/114': a speck glued after the day
            if m1 and 1 <= int(m1.group(1)) <= 12 and 1 <= int(m1.group(2)) <= 31 and int(m1.group(2) + m1.group(3)) > 31:
                t = m1.group(1) + '/' + m1.group(2)
            m = re.match(r'^(\d{1,2})[.,\'\-:;](\w{3,9})\.?$', t)
            if m and _mon(m.group(2)):
                half = (w.x0 + w.x1) / 2
                out.append(Word(w.x0, w.y0, half, w.y1, m.group(1))); out.append(Word(half, w.y0, w.x1, w.y1, m.group(2))); continue
        if len(out) <= 2:
            t = re.sub(r'^(\d{1,4}[/.\-]\d{1,2}(?:[/.\-]\d{2,4})?)[.,:;]$', r'\1', t)
            t = re.sub(r'^(\d{1,2})[.,:;]$', r'\1', t)
        if not re.search(r'\d', t):
            t = t.rstrip('.,:;') if len(t) > 3 or not out else t
        if not t:
            continue
        parts = t.split(' ')
        if len(parts) > 1:
            step = (w.x1 - w.x0) / len(t)
            pos = w.x0
            for ptxt in parts:
                out.append(Word(pos, w.y0, pos + step * len(ptxt), w.y1, ptxt)); pos += step * (len(ptxt) + 1)
        else:
            out.append(Word(w.x0, w.y0, w.x1, w.y1, t))
    # a short speck before the date ("7 7/21", "i 07/02")
    if len(out) > 2 and len(out[0].t) <= 2:
        d1 = _date_parts(out, 1)
        if d1 and ((not _date_parts(out, 0) and out[1].x0 - out[0].x1 < 30) or (d1[2] is not None and re.match(r'^\d{4}-\d', out[1].t))):
            out = out[1:]
    return out


_CHECK_NO = re.compile(r'^#?\d{2,8}[*+,.]?$')


_CCY = re.compile(r'^(usd|eur|gbp|cad|aud|nzd|inr|chf|sgd|hkd|zar|nok|sek|dkk|pln|czk|huf|mxn|brl|jpy|cny|rmb|myr|rm|thb|php|idr|krw|ils|aed|sar|qar|kwd|try|ron|bgn|ngn|kes|ghs|egp|pkr|bdt|lkr|vnd|twd|cr|dr|od)\.?$', re.I)


def _split_multi(lines, style):
    """Split lines that print two or more transactions side by side (date .. amount  date .. amount)."""
    out = []
    for l in lines:
        cuts = []
        seen_money = False
        if any(re.fullmatch(r'[*^]+', w.t) for w in l):     # Chase: '1114 * ^ 06/17 1,361.06', the marks point at footnotes
            l = [w for k, w in enumerate(l) if not (re.fullmatch(r'[*^]+', w.t) and any(_CHECK_NO.match(x.t) for x in l[max(0, k - 2):k]) and any(_date_parts(l, j) for j in range(k + 1, min(len(l), k + 3))))]
        num_first = len(l) > 2 and _CHECK_NO.match(l[0].t) and _date_parts(l, 1)     # 'Number Date Amount  Number Date Amount'
        for k, w in enumerate(l):
            if parse_money(w.t, style):
                seen_money = True
            elif seen_money and not _date_parts(l, k) and re.search(r'[A-Za-z]{2}', w.t) and not _CCY.match(w.t):
                seen_money = False   # 'FEE $0.00 REF 03/04   50.00': words between an amount and a date belong to one description
            elif k > 0 and l[k - 1].t.lower().rstrip(':') in ('on', 'to', 'from', 'at', 'of', 'as', 'by'):
                continue    # 'Balance on 01 June 2024' is a label, not a second transaction
            elif seen_money and k > 0 and _date_parts(l, k) and _date_parts(l, k)[4] != 'dmon' or (seen_money and k > 0 and _date_parts(l, k) and parse_money(l[-1].t, style) and k < len(l) - 1):
                cuts.append(k - 1 if num_first and _CHECK_NO.match(l[k - 1].t) else k); seen_money = False
        if cuts and not num_first:
            # 'ATM FEE $0.00 03/04   -20.00  80.00': a date with no description after it, on a line that has one before it
            def words(seg):
                n = (_date_parts(seg, 0) or (0, 0, 0, 0))[3]
                return any((re.search(r'[A-Za-z]{2}', w.t) and not _CCY.match(w.t)) or (re.fullmatch(r'#?\d{2,}[*+,.]?', w.t)) for w in seg[n:])
            ends = cuts[1:] + [len(l)]
            def zero(k):      # the number just before the would-be second date is a '0.00'
                m = [parse_money(w.t, style) for w in l[:k]]
                m = [x for x in m if x]
                return bool(m) and m[-1][0] == 0
            if words(l[:cuts[0]]):
                cuts = [k for k, e in zip(cuts, ends) if not zero(k) or words(l[k:e])]
        if cuts:
            prev = 0
            for k in cuts + [len(l)]:
                seg = l[prev:k]
                if prev:
                    if num_first and _CHECK_NO.match(seg[0].t):
                        n = _date_parts(seg, 1)
                        seg = seg[1:1 + n[3]] + [seg[0]] + seg[1 + n[3]:] if n else seg
                    seg = [Word(-1, w.y0, w.x1, w.y1, w.t) if j == 0 else w for j, w in enumerate(seg)]  # x0=-1 marks a split-off date
                out.append(seg); prev = k
        else:
            out.append(l)
    return out


def _ocr_close(a, b, most=2):
    """True when two numbers differ the way OCR misreads digits: same digit count, at most `most` digits changed."""
    x, y = f'{abs(a):.2f}', f'{abs(b):.2f}'
    if len(x) != len(y):
        return len(x) - len(y) in (1, -1) and (x.replace('1', '', 1) == y or y.replace('1', '', 1) == x)
    return sum(1 for p, q in zip(x, y) if p != q) <= most


def _hdr_minus(fulltext):
    return len(re.findall(r'\b(amount|balance)-(\s|$)', fulltext, re.I)) >= 2


def _drop_callouts(words):
    """Annotated sample statements put small numbers ('7', '9') beside the table, off the text baseline.
    A 1-2 digit token that shares its baseline with no other word nearby is such a callout."""
    out = []
    for w in words:
        if re.fullmatch(r'(?!0)\d{1,2}\.?', w.t):       # a lone 0 says 'none' under a heading
            h = (w.y1 - w.y0) or 8
            if not any(o is not w and abs(o.y0 - w.y0) < h * 0.2 and abs(o.y1 - w.y1) < h * 0.3 and min(abs(o.x0 - w.x1), abs(w.x0 - o.x1)) < 200
                       for o in words):
                continue
        out.append(w)
    return out


_DUE_BOX = re.compile(r'\bpayment\s+due\b.*\b(past\s+due|minimum|new\s+balance)\b|\b(new\s+balance|minimum)\b.*\bpayment\s+due\b|\bdue\s+date\b.*\bminimum\b', re.I)
_MID_HEAD = re.compile(r'(fees|interest)(\s+(charge[sd]?|paid|earned|summary))?|(overdraft|returned\s+item)\s+fees?|transactions|payments\s+and\s+(other\s+)?credits|purchases?(\s+and\s+(other\s+)?(adjustments|charges|debits))?|(cash\s+advances|balance\s+transfers)', re.I)
_MADE_SECOND = re.compile(r'\W*(post(ing|ed)?(\s+(date|dt\.?))?|(date|day)\s+(posted|processed|entered|booked|settled|cleared|of\s+posting)|(booking|process(ing|ed)?|settle(ment|d)?|entry|clearing)\s+(date|dt\.?)|received\s+by\s+us|(posted|booked|processed|settled|cleared)\s+on)\s+((purchase|sale)\s+(date|dt)\b|(purchased|made|bought)\s+on\b|date\s+of\s+purchase|date\s+of\s+trans|tran(s(action)?)?\.?(\s*date)?\b|txn)(?!.*\d)', re.I)
_MADE_FIRST = re.compile(r'\W*((purchase|sale)\s+(date|dt)\b|date\s+of\s+(purchase|trans\w*)|(tran(s(action)?)?|txn)\.?(\s*(date|dt)\.?)?)\s+(post(ing|ed)?|booking|process(ing|ed)?|settle(ment|d)?|entry|clearing|(date|day)\s+(posted|processed|entered|booked|settled|cleared|of\s+posting))\b(?!.*\d)', re.I)
_NOTICE_PAGE = re.compile(r'\bimportant\s+(messages?|information|notices?|changes)\b|\bnotice\s+of\s+(changes|amendment)', re.I)


# Navy Federal prints an 'Items Paid' recap (date, item type, amount) after each account's rows
_ITEMS_PAID = re.compile(r'^\s*(items\s+paid|(transaction\s+)?fee\s+summary)\s*$', re.I)
_DAILY_BAL = re.compile(r'^\s*daily\s+(ending\s+|ledger\s+|closing\s+)?balances?(\s+(detail|summary))?\s*\d?\s*$', re.I)


_TYPE_CODES = {'CR', 'DR', 'DD', 'BP', 'SO', 'VIS', 'ATM', 'TFR', 'CHQ', 'OBP', 'DEB', 'BGC', 'FPI', 'FPO', 'DIV', ')))'}


# Words that can stand in a genuine summary line. 'TOTAL WINE' and 'NEW BALANCE SHOES' hold others: those are shops.
_LABEL_FILL = set("""total totals subtotal grand sub new balance balances bal opening opened closing ending beginning previous statement account
accounts period cycle as of on at the for this your from to and in out by with per all other deposits deposit withdrawals withdrawal credits credit
debits debit checks check cheques cheque fees fee charges charge charged payments payment purchases purchase interest additions subtractions
adjustments transactions transaction items item number amount amounts due card cards cash advances advance transfers transfer electronic atm
service services money paid received brought carried forward date day days month year ytd current available ledger daily activity posted
overdraft bank incoming outgoing external internal misc miscellaneous net returned item nsf usd eur gbp cad aud inr nzd chf cr dr page continued owed owing outstanding
pos ach eft wire wires zelle teller branch mobile online bill pay point sale sales refunds refund reversals direct signature pin recurring""".split())
_SURE_LABEL = re.compile(r'\b(opening|beginning|b[a-z]ginning|previous|closing|ending|starting|last statement)\s+(balance|bal\b)|\b(brought|carried)\s+forward|\b[bc]/f\b'
                         r'|balance\s+(at|on|from|last)\b|kontostand|saldo|solde', re.I)


def _label_rest(desc):
    """Words of a would-be summary line that no summary line uses (a shop's name, a city)."""
    return [w for w in re.findall(r'[^\W\d_]{2,}', desc.lower()) if w not in _LABEL_FILL and not _mon(w)]


def _role_of(w, cols_):
    if not cols_:
        return None
    mc = [c for c in cols_ if c[0] in ('debit', 'credit', 'amount', 'balance', 'foreign')]
    if not mc:
        return None
    best, bd = None, 1e9
    for r, x0, x1 in mc:
        dd = min(abs(w.x1 - x1), abs((w.x0 + w.x1) / 2 - (x0 + x1) / 2), abs(w.x0 - x0) + 3)
        if dd < bd:
            best, bd = r, dd
    return best


def _sums_rows_above(monies, roles, txs):
    """Is a 'Total ...' row the sum of the rows just above it ('TOTAL JOHN SMITH', 'Total Bank Transfers')?"""
    want = [(rl, m[1][0]) for m, rl in zip(monies, roles) if rl != 'balance' and m[1][0]]
    if not want:
        return False
    got, rows = {}, 0
    for t in reversed(txs):
        if not t.get('_monies'):
            continue
        rows += 1
        for w, v in t['_monies']:
            rl = _role_of(w, t['_cols'])
            got[rl] = got.get(rl, 0) + v[0]
        if (rows > 1 or len(want) > 1) and all(abs(got.get(rl, 0) - v) < 0.006 for rl, v in want):
            return True
    return False


def _is_purchase_row(text, desc, dated, monies, cols, txs, opening):
    """A row whose description reads like a summary line but is a transaction: 'TOTAL WINE', 'NEW BALANCE SHOES',
    'GRAND OPENING BONUS'. A dated row needs a word no summary line uses; a row without its own date must also carry on
    the running balance."""
    if _SURE_LABEL.search(text):
        return False
    roles = [_role_of(w, cols) for w, _ in monies]
    with_bal = bool(cols) and any(c[0] == 'balance' for c in cols) and any(c[0] in ('debit', 'credit', 'amount') for c in cols)
    if with_bal and set(roles) == {'balance'}:
        return False        # only a balance is printed: a summary line
    rest = _label_rest(desc)
    if dated and re.match(r'\s*(grand\s+|sub-?\s?)?totals?\b', desc, re.I) and _sums_rows_above(monies, roles, txs):
        return False
    chains = False
    if with_bal and roles.count('balance') == 1 and len(monies) >= 2:
        prev = opening
        for t in reversed(txs):
            if t.get('_monies'):
                last = [m for m in t['_monies'] if _role_of(m[0], t['_cols']) == 'balance']
                prev = last[-1][1][0] if last else None
                break
        b = monies[roles.index('balance')][1][0]
        chains = prev is not None and any(m[1][0] and min(abs(prev + m[1][0] - b), abs(prev - m[1][0] - b)) < 0.006
                                          for m, r in zip(monies, roles) if r != 'balance')
    if not dated:
        return bool(rest) and chains
    store = re.match(r'\s*new\s+balance\s+#?(?!19\d\d|20\d\d)\d{3,5}\b(?![.,]\d)', desc, re.I)       # 'NEW BALANCE 0123': a shop and its number
    return bool(rest) or chains or bool(store) or bool(re.search(r'\bopening\s+deposit\b', desc, re.I))


_NOT_PERIOD = re.compile(r'matur|expir|renew|promo|interest|\bfees?\b|\btax|\byear\b|\bytd\b|\bapy\b|\bapr\b|effective|\bdue\b|\b(previous|prior|last|next)\s+(statement|period|billing|closing|cycle)', re.I)
_JOIN = re.compile(r'^(to|through|thru|until|bis|au|al|and|-|–|—|/|:|\(|\)|the|date|end|ending|ended)$', re.I)


_PRIOR_STATEMENT = re.compile(r'\W*(?:prior|previous|preceding|last)\s+statement\b', re.I)


def _statement_dates(l):
    """(start or None, end) as date parts when the line prints the statement's own period or date, else None."""
    text = ' '.join(w.t for w in l)
    if _PRIOR_STATEMENT.match(text):
        return None
    if re.search(r'\b(\d{1,2}|20\d\d)[-–—](\s|$)', text):      # 'December 01- December 31, 2024': the dash stands by itself
        W = type(l[0])
        l = [p for w in l for p in ([W(w.x0, w.y0, (w.x0 * 0.4 + w.x1 * 0.6), w.y1, w.t[:-1]), W(w.x0 * 0.3 + w.x1 * 0.7, w.y0, w.x1, w.y1, w.t[-1])] if re.fullmatch(r"(\d{1,2}|20\d\d)[-–—]", w.t) else [w])]
    ending = re.match(r'\W*(?:(?:for|activity|transactions|account|statement)\s+)*(?:the\s+)?(?:(?:month|quarter|period)\s+)?(?:end(?:ing|ed)?|through|thru)\W+(?=\w)', text, re.I)
    alone = not ending and not re.search(r'\b(statement|period|billing|cycle|closing\s+date)\b', text, re.I)
    if _NOT_PERIOD.search(text):
        return None
    found, k = [], 0
    while k < len(l):
        dp = _date_parts(l, k)
        if dp:
            found.append((k, dp)); k += dp[3]
        else:
            k += 1
    if not found:
        return None
    head = ' '.join(w.t for w in l[:found[0][0]])
    if ending and len(found) == 1 and found[0][1][2] is not None and ending.end() >= len(head) and found[0][0] + found[0][1][3] == len(l):
        return None, found[0][1]        # 'For the month ending December 31, 2024'
    if alone:
        # 'December 01 - December 31, 2024' on a line of its own
        if len(found) == 2 and found[1][1][2] is not None and re.fullmatch(r'\W*(from|for|dates?|activity|((primary|your)\s+)?(account|acct)(\s+(number|no\.?|#))?\W+[\dxX*.…-]*\d[\dxX*.…-]*)?\W*', head, re.I) and found[1][0] + found[1][1][3] == len(l):
            between = l[found[0][0] + found[0][1][3]:found[1][0]]
            if between and all(_JOIN.match(w.t) for w in between):
                return found[0][1], found[1][1]
        return None
    if not re.search(r'\b(statement|period|billing|cycle|closing\s+date)\b', head, re.I) or len(head.split()) > 8:
        return None
    if len(found) >= 2 and found[1][1][2] is not None:
        a, b = found[0], found[1]
        if all(_JOIN.match(w.t) for w in l[a[0] + a[1][3]:b[0]]):
            return a[1], b[1]
    if found[0][1][2] is not None and re.search(r'\b(statement|closing|billing|period)\b', head, re.I) and not re.search(r'\bfrom\b|\bstart|\bbegin', head, re.I):
        return None, found[0][1]
    return None


_YEAR_FIRST = re.compile(r'\b(?:yy|y)\s?[/.\-]\s?mm?\s?[/.\-]\s?dd?\b', re.I)


def _century(y):
    """99 is 1999 and 26 is 2026: no statement is from the future."""
    return y if y > 99 else 2000 + y if 2000 + y <= dt.date.today().year + 1 else 1900 + y
_DATE_FORMAT = re.compile(r'\b(dd?\s?[/.\-]\s?mm?|mm?\s?[/.\-]\s?dd?)(?=\s?[/.\-]\s?y|\b)', re.I)


_RANGES = [re.compile(r'(?<![\w/.-])' + x, re.I) for x in (
    r"(?P<d1>\d{1,2})(?:st|nd|rd|th)?\s*(?:[-–—]|to|through|thru|until|and)\s*(?:the\s+)?(?P<d2>\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<m1>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?,?\s+(?P<y2>20\d\d)\b",
    r"(?P<d1>\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<m1>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?(?:,?\s+(?P<y1>20\d\d)\b)?\s*(?:[-–—]|to|through|thru|until|and)\s*(?:the\s+)?(?P<d2>\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<m2>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?,?\s+(?P<y2>20\d\d)\b",
    r"(?P<m1>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+(?P<d1>\d{1,2})(?:st|nd|rd|th)?\s*(?:[-–—]|to|through|thru|until|and)\s*(?:the\s+)?(?P<d2>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<y2>20\d\d)\b",
    r"(?P<m1>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+(?P<d1>\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(?P<y1>20\d\d)\b)?\s*(?:[-–—]|to|through|thru|until|and)\s*(?:the\s+)?(?P<m2>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+(?P<d2>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<y2>20\d\d)\b")]


_MONTH_TOP = re.compile(r"""\W*(?:(?:month|period|year|for|of|the|in|transactions|activity|statement|entries|ending|ended)\W+){0,4}
    (?:(?P<y1>20\d\d)\W{0,3}(?P<m1>0[1-9]|1[0-2])|(?P<m2>0?[1-9]|1[0-2])\W{1,3}(?P<y2>20\d\d)|(?P<y3>20\d\d)\W{0,3}(?P<w3>[^\W\d_]{3,10})|(?P<w4>[^\W\d_]{3,10})(?:\W{0,3}(?P<y4>20\d\d)|\W{0,2}['’‘`-]\s?(?P<y5>\d\d))|(?P<y6>20\d\d))
    (?:\W+(?:transactions|activity|statement|entries|cont\w*))?(?:\W*[(\[]?\s*\d{1,4}\s+[^\W\d_]+\s*[)\]]?)?\W*""", re.I | re.X)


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


_NOT_A_DAY = re.compile(r'\W*(inst\w*|part|payment|pmt|pymt|no|nr|exp\w*|valid|thru|page|term|loan)\W*$', re.I)


def _month_head(page_lines):
    """'January 2026 Statement': the last day of the latest month that a heading names, when no full date is printed."""
    ends = []
    for l in (l for pl in page_lines for l in pl if len(l) <= 7):
        for a, b in zip(l, l[1:]):
            m, y = _mon(a.t.strip(',.')), re.fullmatch(r'(20\d\d)[,.]?', b.t)
            if m and y and not re.search(r'print|copy|copies|opened|since|expir|matur|offer|effective|\bnext\b|\bprior\b|\bprevious\b|\blast\b|\bdue\b|\bfrom\b|rev\b|\d[.,]\d\d\b', ' '.join(w.t for w in l), re.I):
                ends.append(dt.date(int(y[1]) + m // 12, m % 12 + 1, 1) - dt.timedelta(days=1))
    return max(ends) if ends else None


def _last_day(days):
    """The last date of a statement that prints no year: (day, month) pairs -> date, or None when this year will do for all of them.
    Its rows are taken to run up to the longest stretch of months without any, so 5 December to 4 January crosses a New Year."""
    days = {(d, m) for d, m in days if 1 <= m <= 12 and 1 <= d <= 31}
    months = sorted({m for _, m in days})
    if not months:
        return None
    gaps = [((months[(k + 1) % len(months)] - m - 1) % 12 + 1, k == len(months) - 1, m) for k, m in enumerate(months)]
    gap, plain, end = max(gaps)
    today, leap = dt.date.today(), (29, 2) in days
    if (plain or gap < 4) and not leap:
        return None
    if gap < 4:
        end = months[-1]
    for y in range(today.year, today.year - 9, -1):
        try:
            last = dt.date(y, end, max(d for d, m in days if m == end))
            if leap:
                dt.date(y if 2 <= end else y - 1, 2, 29)
        except ValueError:
            continue
        if last <= today:
            return last
    return None


def _period_order(periods, num_dates, text_dates, default):
    """'11/11/2024 to 10/12/2024' can only be day first: month first it runs backwards. Returns (day first?, still unsure?)."""
    score = {}
    for df in (False, True):
        good = inside = month = 0
        for a, b in periods:
            try:
                (d1, m1), (d2, m2) = ((a[0], a[1]), (b[0], b[1])) if df else ((a[1], a[0]), (b[1], b[0]))
                y2 = _century(b[2])
                end = dt.date(y2, m2, d2)
                y1 = y2 - ((m1, d1) > (m2, d2)) if a[2] is None else _century(a[2])
                start = dt.date(y1, m1, d1)
            except ValueError:
                continue
            if not 0 <= (end - start).days <= 370:
                continue
            good += 1
            month += 25 <= (end - start).days <= 35
            for ds, num in ((num_dates, True), (text_dates, False)):
                for p in ds:
                    d, m = (p[0], p[1]) if df or not num else (p[1], p[0])
                    for y in ([_century(p[2])] if p[2] is not None else {start.year, end.year}):
                        try:
                            if start <= dt.date(y, m, d) <= end:
                                inside += 1; break
                        except ValueError:
                            pass
        score[df] = (good, inside, month)
    if score[True] == score[False]:
        return default, score[True][0] > 0 and any(a[:2] != a[1::-1] or b[:2] != b[1::-1] for a, b in periods)
    if score[True][:2] == score[False][:2]:
        return score[True] > score[False], True
    return score[True] > score[False], False


_CARD_SURE = re.compile(r'balance\s+owed|minimum\s+payment\s+due|payment\s+due\s+date|new\s+balance\s+total|statement\s+closing\s+date|card\s*member', re.I)
_CARD_HEAD = re.compile(r'^\W*(\w+\s+){0,4}credit\s+card\s+(statement|account)(\s+(summary|details|activity|number|ending)\b.*)?\W*$', re.I)
_CARD_MAYBE = re.compile(r'credit\s+limit|available\s+credit|minimum\s+payment|credit\s+card\s+(statement|account)', re.I)
_DEBIT_HEAD = re.compile(r'^\W*(\w+\s+){0,4}(prepaid|debit)\s+((?!your|the|this|my\b)\w+\s+)?(card|(master\s?card|visa)(\s+card)?)\s+(statements?|accounts?)\b', re.I)
_PREPAID = re.compile(r'^\W*(?!.*\b(your|get|try|apply|offer|buy)\b)(\w+\s+){0,4}prepaid\s+(\w+\s+){0,2}(cards?|visa|master\s?card|debit|accounts?)\b(\W+\w+){0,6}\W*$', re.I)       # a prepaid card holds the buyer's own money
_BANK_WORDS = re.compile(r'\b(checking|savings|share\s+draft|current\s+account|sort\s+code|overdraft|deposits?|withdrawals?|paid\s+in|paid\s+out|money\s+in|money\s+out)\b', re.I)
_PAYS_CARD = re.compile(r'thank\s*you|payment\s+received|auto\s*pay\s+payment|online\s+payment\s+received', re.I)
_CARD_COST = re.compile(r'\b(interest\s+charged?|finance\s+charge|late\s+(payment\s+)?fee|cash\s+advance)\b', re.I)
_BANK_IN = re.compile(r'direct\s+dep|\bdeposit\b|payroll|salary|\bwages\b', re.I)
_BANK_OUT = re.compile(r'\bwithdrawal\b|\bchecks?\s+(paid|#?\d)|credit\s+card\s+(payment|pmt)', re.I)


def _ways(amounts, gap):
    """How many choices of money in and out for these unsigned amounts add up to gap (0, 1 or 2 for 'several'),
    and one of them, as bits for the amounts that are money in."""
    cents = [int(round(a * 100)) for a in amounts]
    twice = int(round(gap * 100)) + sum(cents)
    if twice < 0 or twice % 2:
        return 0, 0
    goal, ways = twice // 2, {0: (1, 0)}
    for i, c in enumerate(cents):
        nw = dict(ways)
        for k, (n, bits) in ways.items():
            if k + c <= goal:
                m = nw.get(k + c)
                nw[k + c] = (min(2, n + (m[0] if m else 0)), m[1] if m else bits | 1 << i)
        ways = nw
        if len(ways) > 50000:
            return 2, 0
    return ways.get(goal, (0, 0))


def _columns_owe(txs, opening):
    """'Debit' and 'Credit' columns name the direction themselves. When every debit raises the balance and every credit
    lowers it, that balance is money owed: a card or a credit line, whatever the title says."""
    rows = [t for t in txs if t.get('_amt')]
    if not rows or any(t.get('_side') not in ('debit', 'credit') or t.get('_bmark') in ('CR', 'DR') or t.get('_mark') for t in rows):
        return False
    def fits(seq, way):
        # the columns whose rows were checked, or None when one row says otherwise
        prev, seen = opening, set()
        for t in seq:
            b = t.get('balance')
            if None not in (prev, b):
                if abs(prev + way * (t['_amt'] if t['_side'] == 'debit' else -t['_amt']) - b) > 0.006:
                    return None
                seen.add(t['_side'])
            prev = b
        return seen
    back = rows[::-1]
    # equal amounts printed newest first fit both ways: the account's own reading comes first
    if fits(rows, -1) or fits(back, -1):
        return False
    seen = fits(back if (rows[0].get('date') or '') > (rows[-1].get('date') or '') else rows, 1)
    if not seen:
        return False
    if len(seen) == 2:
        return True
    # one column only: an amount printed a little out of line could stand in the wrong one, so the rows have to agree
    said = [t['description'] for t in rows]
    if seen == {'credit'}:
        return all(_PLAIN_PAY.match(x) or _PAYS_CARD.search(x) or _CARD_CREDIT.search(x) or re.match(r'\W*(\w+\s+)?(payment|auto\W?pay)\b', x, re.I) for x in said)
    return bool(seen) and not any(_WAGES.search(x) or _BANK_IN.search(x) or _ROW_IN.search(x) or _PAYS_CARD.search(x) or _PLAIN_PAY.match(x) for x in said)


def _says_card(lines):
    """Is one of the lines a card's own title, such as 'Platinum Reserve Credit Card' or 'Example Card Services'?"""
    return any(re.search(r'\bcard\b', x, re.I) and not _NOT_CARD.search(x) and len(x.split()) <= 8 and not re.search(
        r'\b(your|pay|view|online|payments?|from|to|purchases?)\b|\d[.,]\d\d\b', x, re.I) for x in lines)


def _bank_signs(txs, opening, closing):
    """A card whose purchases carry the minus sign and whose payments don't ('PAYMENT THANK YOU 80.00', 'BOOK SHOP -60.00')."""
    rows = [(t['_mark'], t['_amt'], t['description']) for t in txs if t.get('_amt') and t['_side'] == 'amount']
    if any(re.search(r'\brevers|\breturn|\b(rev|rvsl|void(ed)?|nsf)\b|\bbounced|\bfail|\bdeclin|\bcancel|\breject|\bchargeback', d, re.I)
           or m == '-' and re.search(r'\b(payment|pymt|pmt|(auto|bill)\W?pay|direct\s+debit|transfer|deposit)\b', d, re.I) and not re.search(r'\bfee', d, re.I) for m, _, d in rows):
        return False
    back = lambda d: _PAYS_CARD.search(d) or _PLAIN_PAY.match(d) or _CARD_CREDIT.search(d)
    if any(m not in (None, '+', '-') for m, _, _ in rows) or not any(m != '-' and _PAYS_CARD.search(d) for m, _, d in rows) \
            or not any(m == '-' for m, _, _ in rows) or any((m == '-') == bool(back(d)) for m, _, d in rows):
        return False
    # where balances are printed, they have to say so too
    return None in (opening, closing) or abs(opening - sum(-a if m == '-' else a for m, a, _ in rows) - closing) < 0.006


_TURN_NOTE = {True: 'Amounts with a minus were read as purchases. If they are payments or refunds, money in and money out are the wrong way round.',
              False: 'Amounts with a minus were read as payments or refunds. If they are purchases, money in and money out are the wrong way round.'}


# 'Credit Lane Shoes' is a shop; 'CREDIT ADJUSTMENT', 'Statement Credit' and 'REFUND' are not
_SHOP_CREDIT = re.compile(r'(?!.*\b(?:refund|return|revers|rebate|adjust|cash\s*back|thank|payment|pymt|pmt|balance|interest|statement|memo|voucher|void|rev|rvsl))\W*credit\s+(?!card|for\b|from\b|to\b|on\b|issued|posted|applied|received)[A-Za-z]', re.I)


def _owed_minus(txs, opening, closing):
    """What is owed and every purchase carry a minus ('Neuer Saldo 566,20-', 'SHOP 18,20-'), payments and refunds don't, and the rows add up that way."""
    rows = [t for t in txs if t.get('_amt')]
    back = lambda t: bool(_PAYS_CARD.search(t['description']) or _PLAIN_PAY.match(t['description']) or _CARD_CREDIT.search(t['description']))
    return None not in (opening, closing) and max(opening, closing) < 0 and len(rows) > 1 and all(t['_side'] == 'amount' and t['_mark'] in (None, '+', '-') and (back(t) if t['_mark'] != '-' else not back(t) or bool(_SHOP_CREDIT.match(t['description']))) for t in rows) \
        and any(map(back, rows)) and abs(opening + sum(-t['_amt'] if t['_mark'] == '-' else t['_amt'] for t in rows) - closing) < 0.006


def _minus_is(txs, opening, closing, balances_owed, below):
    """What a minus means among a card's amounts: 'in' (a payment or a refund), 'out' (a purchase), or None when nothing on the
    statement settles it. balances_owed: the printed balances are plain sums of money owed, so they can settle it.
    below: they carry a minus of their own."""
    rows = [t for t in txs if t.get('_amt') and t['_side'] == 'amount']
    def says(t):
        d = t['description']
        if re.search(r'\bfees?\b|\binterest\b|\bcash\s+advance', d, re.I) and not re.search(r'\brefund|\brevers|\bcredit(ed)?\b|\bwaive|\badjust|\brebate|\brvsl', d, re.I):
            return None
        if _PAYS_CARD.search(d) or _PLAIN_PAY.match(d) or _CARD_CREDIT.search(d) or t.get('_section') == '+' \
                or re.match(r'\W*((online|mobile|electronic|internet|web|auto\w*|ach)\W+)?(payment|pymt|pmt)\b(?!\s+(to|for)\b)', d, re.I):
            return 'credit'
        return 'maybe' if re.search(r'\b(payment|pymt|pmt|auto\W?pay)\b', d, re.I) else None
    minus, plain = [says(t) for t in rows if t['_mark'] == '-'], [says(t) for t in rows if t['_mark'] != '-']
    bought = None in plain      # a row without a minus that reads like a purchase
    # one kind of sign on every row: nothing but '+60.00', or nothing but payments and refunds without a sign
    alike = bool(rows) and len({t['_mark'] for t in rows}) == 1 and (rows[0]['_mark'] == '+' or rows[0]['_mark'] is None and len(rows) == sum(1 for t in txs if t.get('_amt')) and set(plain) == {'credit'} and not any(t.get('_section') for t in rows))
    if not alike and not minus or any(t['_mark'] not in (None, '+', '-') for t in rows):
        return 'in'
    if None not in (opening, closing) and (balances_owed or 'credit' in minus and 'credit' not in plain and plain.count(None) > minus.count(None)):
        # the second way: a minus is money in, and so is a row without one under a heading such as 'Payments and Credits'
        owes = lambda t, k: 1 if t['_side'] == 'debit' else -1 if t['_side'] == 'credit' or k == 2 and t['_mark'] is None and t.get('_section') == '+' else (-1 if t['_mark'] == '-' else 1) * (-1 if k == -1 else 1)
        fits = {way for way, k in (('in', 1), ('in', 2), ('out', -1)) for some in (txs, [t for t in txs if not t.get('_held')])
                if abs(opening + sum(t['_amt'] * owes(t, k) for t in some if t.get('_amt')) - closing) < 0.006}
        # (what is owed can be printed with a minus and a credit without one: then the rows say the opposite)
        if fits == {'in'} and not balances_owed:
            return 'in'     # an overpaid card ('New Balance -67.00') whose refunds carry a minus
        if balances_owed and len(fits) == 1 and not ('in' in fits and 'credit' in plain and not bought and (None in minus or not minus) and 'credit' not in minus):
            return fits.pop()
    if below and _owed_minus(txs, opening, closing):
        return 'out'
    if _bank_signs(txs, opening, closing):
        return 'out'
    if not minus:
        return 'out' if rows[0]['_mark'] == '+' and set(plain) == {'credit'} else None
    listed = [t.get('_section') for t in rows if t['_mark'] is None]
    if '+' in listed and listed.count('-') > minus.count(None):
        return 'in'     # payments and purchases stand under headings of their own, both without a minus: it marks a refund
    if None not in minus and (bought or 'credit' in minus and 'credit' not in plain):
        return 'in'
    if 'credit' in minus and 'credit' not in plain and plain.count(None) > minus.count(None) and not below:
        return 'in'     # most purchases stand without a minus: the odd one with it is a refund
    return None


def _money_owed(txs, opening, lines):
    """Is the running balance of this card statement the money owed (a purchase raises it)? Arithmetic alone can't
    tell '-50.00' paid to a card from '-50.00' taken out of a bank account, so what the rows say decides. None: can't tell."""
    bals = [(t['balance'], t.get('_bmark')) for t in txs if t.get('balance')] + ([(opening, None)] if opening else [])
    if not bals:
        return False
    below = sum(1 for b, m in bals if b > 0 and m != 'CR') * 2 <= len(bals)      # an overpaid card, or an account that prints what is owed as '-'
    yes = no = 0
    prev = opening
    for t in txs:
        b = t.get('balance')
        if b is None:
            prev = None; continue
        if prev is not None and abs(b - prev) > 0.005 and t.get('_amt') is not None and abs(abs(b - prev) - t['_amt']) < 0.006:
            up, d = b > prev, t['description']
            for rx, owed_up in ((_PAYS_CARD, False), (_CARD_COST, True)):
                if rx.search(d):
                    yes, no = (yes + 1, no) if up == owed_up else (yes, no + 1)
            for rx, bank_up in ((_BANK_IN, True), (_BANK_OUT, False)):
                if rx.search(d) and up == bank_up:
                    no += 1
            if t.get('_side') in ('debit', 'credit'):
                yes, no = (yes + 1, no) if up == (t['_side'] == 'debit') else (yes, no + 1)
        prev = b
    lines = _no_overdraft(lines)
    plain = ' '.join(lines)
    if below:
        return None if yes > no else None if not no and opening is not None and opening > 0 and _says_card(lines) and not _BANK_WORDS.search(plain) and not any(_DEBIT_HEAD.match(x) for x in lines) else False
    sure = bool(_CARD_SURE.search(plain)) or any(_CARD_HEAD.match(x) and not re.search(r'\b(your|pay|view|online)\b', x, re.I) for x in lines)
    maybe = bool(_CARD_MAYBE.search(plain))
    prints_both = re.search(r'previous\s+balance', plain, re.I) and re.search(r'new\s+balance', plain, re.I)
    if _BANK_WORDS.search(plain):
        # a bank account that mentions a card, or a card that mentions a bank account: only clear rows may turn the signs
        if sure and not any(_DEBIT_HEAD.match(x) for x in lines):
            return True if yes > 1 and not no else False if no > yes else None
        return False
    if any(_DEBIT_HEAD.match(x) for x in lines):
        return False
    if sure:
        return True if yes >= no else None
    if maybe:
        if not yes and re.search(r'\b(beginning|ending)\s+balance', plain, re.I):
            return False        # 'Beginning Balance' with a credit limit: an account with an overdraft line
        return True if (yes and not no) or (prints_both and not no and re.search(r'credit\s+limit|available\s+credit', plain, re.I)) else False if no > yes else None
    if yes > no:
        return None
    # a line of its own says 'card' and nothing on the rows speaks for a bank account: only the reader can tell
    return None if not no and _says_card(lines) else False


_MONEY_IN = re.compile(r'^(direct\s+dep|((mobile|cash|branch|counter|atm|check|cheque|opening|initial|online|remote)\s+)*deposit\b|payroll|salary|wages|refund\b|interest\s+(paid|earned|credit)|credit\s+interest|incoming\b|transfer\s+from\b)', re.I)


_CARD_NAME = re.compile(r'\b(visa|master\s?card|american\s+express|amex|discover\s+(card|it)|diners\s+club)\b', re.I)
_NOT_CARD = re.compile(r'\b(debit|prepaid|pre-paid|gift|lost|stolen|call|protect|apply|offer|accept\w*|(check|cheque|atm|cash|bank)\s*card)\b', re.I)
_PAID_CARD = re.compile(r'payment.*thank\s*you|thank\s*you.*payment|payment\s+received', re.I)
_OWN_MONEY = re.compile(r'\b(debit\s+(card|master\s?card|visa)|(visa|master\s?card)\s+debit|(check|cheque|atm)\s*card|savings|che(cking|quing|que\s+account)|current\s+account)\b', re.I)
_PAY_FROM = re.compile(r'\b(from|pay|autopay|transfer)\b', re.I)       # 'Pay from your checking account' stands on cards too

_PLAIN_PAY = re.compile(r'^\W*((online|mobile|auto\w*|web|electronic|ach)\W+)?(payment|pa?y?mt)\W*$|^\W*auto\W?pay\W*$', re.I)
_WAGES = re.compile(r'direct\s+dep|\b(re-?load|top-?\s?up|incoming|money\s+(added|in|received)|(funds?|cash)\s+(added|loaded|received)|(card|travel|wallet)\s+load(ed)?)\b|^\W*(funds?\s+)?(load|added)\b|\binterest\s+(earned|paid|credit(ed)?|income)\b|\bcredit\s+interest\b|payroll|salary|\bwages\b|^\W*((mobile|cash|atm|check|cheque)\s+)?deposit\b', re.I)

_CARD_CREDIT = re.compile(r'\brefund|\breturn|\bcredit\b|\brevers|cash\s*back|\brebate|\badjust|\b(rev|rvsl|void(ed)?)\b', re.I)
# any line that names an account by a word of its own: 'Your Everyday Account ending 5678', 'Everyday Account Statement'; not 'Your account ending 1234'
_ACCOUNT_LINE = re.compile(r"\b(?!(cards?|credit|your|this|my|the|an?|new|statement|of|for|to|and|on|in|with|by|per|from|or|member|cardmember|cardholder|customer|loyalty|rewards?|closing|open|online|charge)\b)[a-z][a-z'&-]+\s+(account|acct|a/c)\b", re.I)
_STORED_MONEY = re.compile(r'\bpre-?paid\b|\bre-?load|\btravel\s+(money|card|wallet)|\b(money|currency|gift|cash|spending)\s*(card|account|wallet)\b', re.I)
_INTEREST_IN = re.compile(r'^(?!.*\b(charg|purchas|cash|advance|fee|balance|transfer)).*\binterest\b', re.I)
_TRANSFERS = re.compile(r'\bdebit\s+card|\bpos\s+debit|\btransfer\s+(to|from)\b|\b(payment|sent|received)\s+(to|from)\b|\b(zelle|venmo|e-?transfer|ach(?!\s+(payment|pmt))|bill\s*pay)\b', re.I)


_BOX_END = re.compile(r'\W*(?:your\s+)?(?:new|closing|ending|current|final)\s+(?:statement\s+)?balance\b\D*\d[\d,. ]*[.,]\d\d\W*(?:cr|dr)?\W*$', re.I)
_SPENT = re.compile(r'\W*(?:(?:your|total|new|card)\s+)*(?:spend(?:ing)?|charges|transactions|debits)\b(?!.*\b(?:refund|return|credit))\D*(\d[\d,]*\.\d\d)\W*$', re.I)


def _spending_lines(heads):
    """'New spending 3,038.08' is a card's total for purchases when the summary adds it: Previous balance - payments + spending = New balance.
    A bank account's summary never does, so the sum decides and not the word."""
    one = lambda rx: next((round(float(m[1].replace(',', '')) * 100) for x in heads for m in [re.match(rx + r'\D*(\d[\d,]*\.\d\d)\W*$', x, re.I)] if m), None)
    was, now = one(r'\W*(?:your\s+)?(?:previous|last|opening)\s+(?:statement\s+)?balance\b'), one(r'\W*(?:your\s+)?(?:new|closing|current)\s+(?:statement\s+)?balance\b')
    paid = one(r'\W*(?:total\s+)?(?:new\s+)?payments?\b(?!\s+due)')
    if not was or now is None or not paid:
        return heads
    more = [v for v in (one(r'\W*(?:total\s+)?(?:new\s+)?fees\b'), one(r'\W*(?:total\s+)?(?:new\s+)?interest\b')) if v]
    fits = lambda v: v and any(was - paid + v + e == now for e in {0, sum(more), *more})
    return [f'New purchases {m[1]}' if (m := _SPENT.match(x)) and fits(round(float(m[1].replace(',', '')) * 100)) else x for x in heads]


def _summary_adds_purchases(opening, closing, heads, lowers=None, raises=None):
    """'Previous Balance 80, Payments -80, Purchases +60, Fees +29, New Balance 89': the printed summary itself adds the
    purchases to the balance and takes the payments off, which no bank account does."""
    got = {}
    for x in heads:
        m = re.match(r'\W*(?:total\s+)?(?:new\s+)?(payments?|purchases|fees|interest|cash\s+advances|balance\s+transfers|other\s+credits)\b\D*(\d[\d,]*\.\d\d)\W*$', x, re.I)
        if m:
            got.setdefault(re.sub(r's$', '', m.group(1).lower()), round(float(m.group(2).replace(',', '')) * 100))
    if not got.get('payment') or not got.get('purchase'):
        return False
    if raises is not None and (got['payment'] + got.get('other credit', 0) != sum(round(t['_amt'] * 100) for t in lowers)
                               or got['purchase'] + sum(got.get(k, 0) for k in ('fee', 'interest', 'cash advance', 'balance transfer')) != sum(round(t['_amt'] * 100) for t in raises)):
        return False
    return abs(round(opening * 100) + sum(-v if k in ('payment', 'other credit') else v for k, v in got.items()) - round(closing * 100)) < 1


def _purchases_raise(lowers, raises, heads):
    """The summary prints a total for purchases, and it's the rows that raise the balance that make it up, not those that
    lower it: what the balance counts is money owed."""
    rows = lambda ts: [round(t['_amt'] * 100) for t in ts]
    buys = [t for t in raises if not re.search(r'\bfees?\b|\binterest\b|\bcharge\b', t['description'], re.I)]
    for x in heads:
        m = re.match(r'\W*(?:total\s+)?(?:new\s+)?purchases\b(?!.*\b(?:refund|return|credit))\D*(\d[\d,]*\.\d\d)\W*$', x, re.I)
        p = round(float(m.group(1).replace(',', '')) * 100) if m else 0
        if p and p in (sum(rows(raises)), sum(rows(buys))):
            sums = {0}
            for a in rows(lowers):
                sums |= {v + a for v in sums if v + a <= p}
                if len(sums) > 50000:
                    return False
            return p not in sums
    return False


def _reads_as_card(txs, opening, closing, heads, above, has_bal_col):
    """A card statement can print no due date, no minimum payment and no credit limit. Its rows then add up like a bank
    account's with every sign the wrong way round, so adding up proves nothing. True: a card. False: no sign of one.
    None: could be either."""
    rows = [t for t in txs if t.get('_amt')]
    if not rows or any(t.get('_side') in ('debit', 'credit') for t in rows):
        return False
    # 'VISA PLATINUM' as a title, not in a sentence
    title = any(_CARD_NAME.search(x) and not _NOT_CARD.search(x) and len(re.findall(r'[A-Za-z]{2,}', x)) <= 8 for x in above)
    lower = lambda t: t.get('_mark') in ('-', 'CR')
    if opening is None or closing is None:
        # no balances to try the signs on: a card's payment printed with a minus is enough to ask for a look
        return None if any(re.search(r'\bcard\b', x, re.I) and not _NOT_CARD.search(x) for x in above) and any(lower(t) and re.search(r'payment.*thank\s*you', t['description'], re.I) for t in rows) \
            and not any(_OWN_MONEY.search(x) or _ACCOUNT_LINE.search(x) for x in above) else False
    if not any(abs(opening + sum(-t['_amt'] if lower(t) else t['_amt'] for t in some) - closing) < 0.006 for some in (rows, [t for t in rows if not t.get('_held')])):
        return False
    lowers, raises = [t for t in rows if lower(t)], [t for t in rows if not lower(t)]
    moved = lambda t: _TRANSFERS.search(t['description']) and not _PLAIN_PAY.match(t['description'])
    paid = any(_PAID_CARD.search(t['description']) and not moved(t) and not re.search(r'\brevers|\breturn|\brefund|\bfailed|\bdebit\s+card', t['description'], re.I) for t in lowers)
    refunds = all(re.search(r'\brefund|\breturn|\bcredit\b|\breversal', t['description'], re.I) for t in raises)
    if not paid and any(_PAYS_CARD.search(t['description']) or _PLAIN_PAY.match(t['description']) for t in raises):
        return False        # a payment raises the balance: money of one's own, or a debt printed as a negative balance
    # 'Previous 100, Payments/credits -30, New charges +45, New 115', and the rows make up both totals the same way: only a card does that
    if any(re.search(r'\b(?:master)?card\b', x, re.I) and not _NOT_CARD.search(x) for x in above) and not _BANK_WORDS.search(re.sub(r'\bcash\s+withdrawals?\b', ' ', ' '.join(heads), flags=re.I)) and not any(_STORED_MONEY.search(x) or _OWN_MONEY.search(x) and not _PAY_FROM.search(x) for x in above) and all(t.get('_mark') != 'DR' for t in rows) \
            and sum(round(t['_amt'] * 100) for t in lowers) != sum(round(t['_amt'] * 100) for t in raises) and _summary_adds_purchases(opening, closing, heads, lowers, raises):
        return True
    if not paid and opening < 0:
        return None if title and closing >= 0 else False
    if any(_OWN_MONEY.search(x) and not _PAY_FROM.search(x) for x in above) or any(_DEBIT_HEAD.match(x) for x in heads) \
            or any((_WAGES if title else _BANK_IN).search(t['description']) for t in raises) or any(re.search(r'\bpos\s+debit\b', t['description'], re.I) for t in lowers) or any(_BANK_OUT.search(re.sub(r'credit\s+card\s+(?=payment|pmt)', '', t['description'], flags=re.I)) for t in lowers):
        return False
    plain = ' '.join(heads)
    prev = bool(re.search(r'\bprevious\s+balance', plain, re.I))
    # without a card payment, only refunds, credits and plain payments may lower what is owed, and nothing is transferred
    if not paid and (any(moved(t) for t in rows) or any(_ACCOUNT_LINE.search(x) and not _CARD_NAME.search(x) for x in above)
                     or any(_INTEREST_IN.search(t['description']) for t in rows)):
        return False
    if not paid and any(not _CARD_CREDIT.search(t['description']) and not _PLAIN_PAY.match(t['description']) and not _PAYS_CARD.search(t['description']) for t in lowers):
        return None if title and prev and len(raises) > len(lowers) else False
    # for a payment that says no 'thank you'; without any payment row it could be a bank's direct debit
    pay_row = any(_PLAIN_PAY.match(t['description']) or _PAYS_CARD.search(t['description']) for t in lowers)
    bank = _BANK_WORDS.search(re.sub(r'\bcash\s+withdrawals?\b', ' ', plain, flags=re.I))
    if not paid and pay_row and not bank and not refunds and all(t.get('_mark') != 'DR' for t in rows) and _purchases_raise(lowers, raises, heads):
        own = any(_STORED_MONEY.search(x) for x in above)
        own = own or any(_CARD_CREDIT.search(t['description']) or re.search(r'\brev\b|\brvsl\b', t['description'], re.I) for t in raises)       # 'CARD PURCHASE ADJUSTMENT' as money in
        own = own or not all(_PLAIN_PAY.match(t['description']) for t in lowers)       # 'DIRECT DEBIT CREDIT CARD' is a bill, not a credit
        return True if not own and _summary_adds_purchases(opening, closing, heads) else None
    if title and not paid and any(_PLAIN_PAY.match(t['description']) for t in lowers):
        return None         # without 'thank you' it may as well be a payment made from an account that has a card: don't guess, don't say it adds up
    if paid and any(re.search(r'\bdebit\s+card\b|\bpos\s+debit\b', t['description'], re.I) for t in rows):
        return False
    pays = any(_BANK_OUT.search(t['description']) or _PAID_CARD.search(t['description']) and _CARD_NAME.search(t['description']) for t in lowers)      # 'Credit card payment - thank you' stands on both ends of it
    named = any(_CARD_NAME.search(x) and not _NOT_CARD.search(x) for x in above) or any(re.match(r'\W*purchases?\b', x, re.I) for x in heads)
    maybe = any(re.search(r'\bcard\b', x, re.I) and not _NOT_CARD.search(x) for x in above)      # 'ACME CARDS LTD' is a customer
    both = prev and bool(re.search(r'\bnew\s+balance', plain, re.I))
    more = len(raises) > len(lowers)
    if paid and any(_ACCOUNT_LINE.search(x) and not _CARD_NAME.search(x) for x in above):
        return None
    if refunds and not paid:
        return False
    if pays:
        return True if paid and title and both else None if named or both else False
    if bank:
        return True if paid and named and both else None if paid and (named or both) or named and both and more else False
    if paid and (named or both):
        return True
    if named and both and more:
        # 'PURCHASES' alone is a heading over rows, and the rest of the parser reads those; with a total behind it, it is a summary line
        return None if any(_CARD_NAME.search(x) and not _NOT_CARD.search(x) for x in above) or any(re.match(r'\W*purchases?\b.*\d[.,]\d\d\b', x, re.I) for x in heads) else False
    return None if paid or not has_bal_col and (named or both and (maybe or more)) else False


_ROW_IN = re.compile(r'\brefund|\bpension|\bdividend|\bbenefits?\b|\btransfer(red)?\s+from\b|\bzelle\s+from\b|\bcustomer\s+(payment|receipt)|\bpayment\s+from\b', re.I)
_ROW_OUT = re.compile(r'\bwithdrawal|\batm\b|\b(check|cheque|chq)\s*(paid\b|(no\.?|number|#)?\s*\d)|\b(debit|check|cheque)\s*card\b|\bpos\s+debit|\btransfer(red)?\s+to\b|\bzelle\s+to\b|\bbill\s*pay|\brent\b|\bmortgage|\bstanding\s+order|\bloan\b|\bdirect\s+debit\b(?!\s+(payment|pmt))|\bfees?\b|\bcharges?\b|\bpurchase', re.I)


_OVERDRAFT = re.compile(r'\boverdraft|\bchecking\s+(plus|reserve)|\breserve\s+line', re.I)      # 'Overdraft Credit Limit' stands on a checking account


def _no_overdraft(heads):
    """The lines without those of an overdraft: its limit can stand on the line below 'Overdraft Protection'."""
    out, over = [], False
    for x in heads:
        limit = over and re.match(r'\W*(credit\s+limit|available(\s+credit)?|limit)\b', x, re.I)
        over = bool(_OVERDRAFT.search(x)) and not re.search(r'\bcredit\s+card\b', x, re.I) or bool(limit)
        if not over:
            out.append(x)
    return out


def _names_account(x, above):
    """'Everyday Account' names a bank account. Next to a card's own name ('VISA PLATINUM' over 'Revolving Account') it proves nothing."""
    if not _ACCOUNT_LINE.search(x) or _CARD_NAME.search(x):
        return False
    return bool(_BANK_ACCOUNT.search(x)) or not any(re.search(r'\b(card|visa|master\s?card|amex|american\s+express|revolving)\b', y, re.I) and not _NOT_CARD.search(y) for y in above)


_BANK_ACCOUNT = re.compile(r'\b(everyday|joint|current|cheque|chequing|checking|savings?|transaction|spending|money\s+market|share|draft|deposit|student|basic|easy\s+access|bank)\s+(account|acct|a/c)\b', re.I)


def _proves_bank(rows, heads, above):
    """Does anything show that this is a bank account's statement? A printed sign isn't enough: a card prints '-80.00' for the
    payment it received, and the balances add up either way round."""
    if any(_OWN_MONEY.search(x) and not _PAY_FROM.search(x) or _STORED_MONEY.search(x) or _names_account(x, above) for x in above):
        return True
    if any(_DEBIT_HEAD.match(x) or _BANK_WORDS.search(re.sub(r'\bcash\s+withdrawals?\b', ' ', x, flags=re.I)) and not _PAY_FROM.search(x) and len(re.findall(r'[A-Za-z]{2,}', x)) <= 6 for x in heads):
        return True
    lowers, raises = [t for t in rows if t.get('_mark') in ('-', 'CR')], [t for t in rows if t.get('_mark') not in ('-', 'CR')]
    paid = lambda t: _PLAIN_PAY.match(t['description']) or _PAYS_CARD.search(t['description']) or re.search(r'\bpa?y?mt\b|\bpayment|\bauto\W?pay\b', t['description'], re.I)
    if any(_WAGES.search(t['description']) or _ROW_IN.search(t['description']) or _PAYS_CARD.search(t['description']) or _PLAIN_PAY.match(t['description']) for t in raises):
        return True
    if any(_ROW_OUT.search(t['description']) and not _CARD_CREDIT.search(t['description']) for t in lowers):
        return True
    # shops that lower the balance: spending, unless there are only a few beside a payment (a refund can carry just the shop's name)
    shops = [t for t in lowers if not paid(t) and not _CARD_CREDIT.search(t['description'])]
    return len(shops) > (len(raises) if any(paid(t) for t in lowers) else len(raises) / 2)


def _card_or_bank(txs, opening, closing, heads, above, has_bal_col, purchases):
    """True: a card's statement. False: a bank account's. None: nothing on it settles that, so the reader has to say."""
    got = _reads_as_card(txs, opening, closing, heads, above, has_bal_col)
    rows = [t for t in txs if t.get('_amt')]
    if got is not False or not rows or any(t.get('_side') in ('debit', 'credit') for t in rows):
        return got
    lower = lambda t: t.get('_mark') in ('-', 'CR')
    if opening is None or closing is None:
        if not any(t.get('_mark') == '-' for t in rows) or all(lower(t) for t in rows):
            return False
    elif not any(abs(opening + sum(-t['_amt'] if lower(t) else t['_amt'] for t in some) - closing) < 0.006 for some in (rows, [t for t in rows if not t.get('_held')])):
        return False
    # nothing but charges, under a title with 'card' and next to a total for purchases: a card's
    return False if _proves_bank(rows, heads, above) else True if purchases and not any(lower(t) or _CARD_CREDIT.search(t['description']) for t in rows) else None


def _likelier_card(txs, heads, above):
    """For a statement that could be either and nobody to ask: a card needs a payment that lowers the balance, or a title that says card over nothing but purchases, and no word of a bank account."""
    if _BANK_WORDS.search(re.sub(r'\bcash\s+withdrawals?\b', ' ', ' '.join(heads), flags=re.I)):
        return False
    if any(_names_account(x, above) or _STORED_MONEY.search(x) for x in above):
        return False
    rows = [t for t in txs if t.get('_amt')]
    lowers = [t for t in rows if t.get('_mark') in ('-', 'CR')]
    if lowers:
        return any(re.search(r'\bpa?y?mt\b|\bpayment|\bauto\W?pay\b|thank\s*you', t['description'], re.I) for t in lowers)
    # purchases only: the title has to say card
    return any((_CARD_NAME.search(x) or re.search(r'\bcard\b', x, re.I)) and not _NOT_CARD.search(x) for x in above) and not any(_WAGES.search(t['description']) for t in rows)


def _plain_dates(l):
    """'07/07/26*' and '7 Jul*' without the mark (the second reading looks up what it means), and 'Oct 05 / Oct 06 SHOP' without the stroke between its two dates."""
    out = []
    for k, w in enumerate(l):
        m = re.fullmatch(r'[*†‡§]*(\d{1,4}([/.-])\d{1,2}(?:\2\d{2,4})?|\d{1,2}|[^\W\d_]{3,9}\.?)[*†‡§]+|[*†‡§]+(\d{1,2}([/-])\d{1,2}(?:\4\d{2,4})?)', w.t) if k < 6 else None
        if m:
            t = m[1] or m[3]
            if m[2] and m[2] != '.' or m[3] or t.count('.') == 2 or t.isdigit() and k and _mon(l[k - 1].t.strip('.,')) or _mon(t.strip('.')) and k and re.fullmatch(r'\d{1,2}', l[k - 1].t):
                w = Word(w.x0, w.y0, w.x1, w.y1, t)
        out.append(w)
    a = _date_parts(out, 0)
    if a and len(out) > a[3] + 2 and out[a[3]].t in ('/', '|') and (b := _date_parts(out, a[3] + 1)) and len(out) > a[3] + 1 + b[3]:
        del out[a[3]]
    return out


def _list_ended(txs):
    for t in txs:
        if t.get('_open') != 'doubt':
            t.pop('_open', None)


def _parse_core(pages, page_width=612, ocr_pages=(), ctx=None, hdr_minus=None, kind=None):
    # the reader's answer: 'card' or 'bank' for what the statement is, 'in' or 'out' for what a minus means on a card
    turn = 'in' if kind in ('in', 'card in') else 'out' if kind in ('out', 'bank out') else None
    kind = 'card' if kind in ('card', 'card in') else 'bank' if kind in ('bank', 'bank out') else None
    """pages: list of lists of Word. Returns dict(transactions=[...], summary={...})."""
    all_tokens = [w.t for p in pages for w in p]
    style = number_style(all_tokens)
    fulltext = ' '.join(all_tokens)
    # a row that pays a credit card doesn't make the statement a card's: only lines that aren't rows say what it is
    heads, first = _heading_lines(pages)
    heads = _spending_lines(heads)
    title_lines = (heads, heads[:first])
    prepaid = any(_PREPAID.match(x) and not re.search(r'\d[.,]\d\d\b', x) for x in heads[:first])        # below the first row it can be a shop's text
    is_card = bool(CARD_HINT.search(' '.join(_no_overdraft(heads)))) and not prepaid
    if is_card and re.search(r'beginning\s+balance', fulltext, re.I) and re.search(r'\b(share|checking|savings)\b|deposits\s+and\s+other\s+(additions|credits)|withdrawals\s+and\s+other\s+(subtractions|debits)', fulltext, re.I):
        is_card = False   # credit union statement with a credit line or loan section, not a card statement
    # some statements print a '-' after every number, headers included ('Amount-  Balance-'): then it means nothing
    if hdr_minus is None:
        hdr_minus = _hdr_minus(fulltext)
    pages = [p if pi in ocr_pages else _drop_callouts(p) for pi, p in enumerate(pages)]
    page_lines = [[_merge_tokens(_clean_ocr_line(l) if pi in ocr_pages else l, style) for l in lines_of(p)] for pi, p in enumerate(pages)]
    page_lines = [[_whole_range(_plain_dates(l), _mon) for l in pl if l] for pl in page_lines]
    # 'Date (YY/MM/DD)': 26/03/30 is the 30th of March
    first_year = False
    for l in (l for pl in page_lines for l in pl):
        t_ = ' '.join(w.t for w in l)
        if _YEAR_FIRST.search(t_):
            first_year = True
        elif _DATE_FORMAT.search(t_):
            first_year = False
        elif first_year:
            for k, w in enumerate(l):
                m = re.fullmatch(r'(\d\d)([./-])(\d\d)\2(\d\d)', w.t)
                if m and 1 <= int(m[3]) <= 12 and 1 <= int(m[4]) <= 31:
                    l[k] = Word(w.x0, w.y0, w.x1, w.y1, f'20{m[1]}-{m[3]}-{m[4]}')
    # notice pages ('Important Messages - Please Read', fee-change letters) quote dates and $ amounts in prose: skip them
    for pi, pl in enumerate(page_lines):
        head = ' '.join(' '.join(w.t for w in l) for l in pl[:6])
        if _NOTICE_PAGE.search(head) and not any(_header_roles(l) for l in pl):
            page_lines[pi] = []
    if is_card:   # a credit union statement can mention a credit limit (loan section) but has Deposit/Withdrawal columns
        for pl in page_lines:
            for l in pl:
                t_ = ' '.join(w.t for w in l)
                if re.search(r'deposit', t_, re.I) and re.search(r'withdrawal', t_, re.I) and _header_roles(l):
                    is_card = False

    # 'Posting date  Transaction date': the day the purchase was made, in the second column, is the row's date
    desc_at = None
    made_second = any(_MADE_SECOND.match(' '.join(w.t for w in l)) for pl in page_lines for l in pl if 2 < len(l) < 25) \
        or any(re.match(r'\W*(post(ing|ed)?|booking|process(ing|ed)?|entry|settlement)\s+(trans(action)?|purchase|sale)\b\W*(?!.*\d)', ' '.join(w.t for w in a), re.I) and re.match(r'\W*dates?\s+dates?\b', ' '.join(w.t for w in b), re.I)
               for pl in page_lines for a, b in zip(pl, pl[1:]))      # 'Posting  Transaction' above 'Date  Date'

    # '03 Jan 24 HOUR FITNESS': is '24' a year or the shop's name? A year agrees with the statement's other years,
    # or most rows print one. Otherwise move the number off the date so that it reads as text.
    lead = [l for pl in page_lines for l in pl if len(l) > 2 and re.fullmatch(r'\d{1,2}', l[0].t) and _mon(l[1].t.strip(',.'))
            and not YEAR.match(l[2].t.strip(',.'))]
    yy = [l for l in lead if re.fullmatch(r'\d{2}', l[2].t) and (_date_parts(l, 0) or (0, 0, 0, 0))[3] == 3]
    if yy:
        years = {int(y) for t in all_tokens for y in re.findall(r'(?<![\d.,])(?:19|20)\d{2}(?![\d.,])', t)}
        copies = {int(y) for pl in page_lines for l in pl if re.search(r'\b(?:run|report|retrieval|creation|export|download|print)\s*(?:date|on|time)\b|\b(?:retrieved|created|exported|extracted|accessed|viewed|produced|requested|prepared|re-?\s?issued?|re-?generated|re-?produced|re-?\s?sent|mailed|certified|ordered)\b|\bsecond\s+copy\b|\breplacement\b|\bre-?print|\bprinted\b|\bduplicate\b|\bcopy\b|\bdownloaded\b', ' '.join(w.t for w in l), re.I)
                  for w in l for y in re.findall(r'(?<![\d.,])(?:19|20)\d{2}(?![\d.,])', w.t)}
        other = [int(y) for pl in page_lines for l in pl if not re.search(r'\b(?:run|report|retrieval|creation|export|download|print)\s*(?:date|on|time)\b|\b(?:retrieved|created|exported|extracted|accessed|viewed|produced|requested|prepared|re-?\s?issued?|re-?generated|re-?produced|re-?\s?sent|mailed|certified|ordered)\b|\bsecond\s+copy\b|\breplacement\b|\bre-?print|\bprinted\b|\bduplicate\b|\bcopy\b|\bdownloaded\b', ' '.join(w.t for w in l), re.I)
                 for w in l for y in re.findall(r'(?<![\d.,])(?:19|20)\d{2}(?![\d.,])', w.t)]
        firm = years - (copies - set(other))        # the day a copy was printed says nothing about the rows
        for l in yy:
            v = 2000 + int(l[2].t)
            agree = not years and v >= 2020 or v in years or any(abs(v - y) <= 1 for y in years) and (v > min(years) or _mon(l[1].t.strip(',.')) >= 11)
            most = len(yy) * 2 >= len(lead) and len(lead) >= 3 and sum(1 for o in yy if abs(int(o[2].t) + 2000 - v) <= 1) * 2 >= len(lead)
            same = len(lead) >= 2 and len(yy) == len(lead) and len({o[2].t for o in yy}) == 1 and all(y < v for y in firm)     # 'Account opened in 2012', 'Reprinted 05 Feb 2026'
            hour = len(l) > 3 and re.match(r'(hours?|hrs?)\b', l[3].t, re.I)
            if not most and (not agree or len(lead) >= 3 or hour) and (hour or not same):
                w = l[2]
                l[2] = Word(max(w.x0, l[1].x1 + (l[1].y1 - l[1].y0)), w.y0, w.x1, w.y1, w.t)

    # pass 1: header columns, candidate dates (for day-first detection and year anchors)
    header = None
    headers = {}
    num_dates, full_dates, off_dates, stmt_dates, text_dates, open_dates = [], [], [], [], [], []
    for pi, lines in enumerate(page_lines):
        for li, l in enumerate(lines):
            hr = _header_at(lines, li)
            if hr:
                headers.setdefault(pi, (li, hr))
            sd = _statement_dates(l)
            if sd:
                stmt_dates.append(sd)
            off = bool(re.search(r'\b\d{1,2}:\d{2}(:\d{2})?\s*([ap]\.?m\b|\W|$)', ' '.join(w.t for w in l), re.I) and not re.search(r'\b(statement|period|closing)\b|\d[.,]\d\d(?!\d)', ' '.join(w.t for w in l), re.I)) or bool(re.search(r'\b(?:run|report|retrieval|creation|export|download|print)\s*(?:date|on|time)\b|\b(?:retrieved|created|exported|extracted|accessed|viewed|produced|requested|prepared|re-?\s?issued?|re-?generated|re-?produced|re-?\s?sent|mailed|certified|ordered)\b|\bsecond\s+copy\b|\breplacement\b|matur|expir|renew|promo|offer|\bdownload|\b(re-?)?print(ed)?\b|\bgenerated\b|\b(interest|current)\s+rates?\b', ' '.join(w.t for w in l), re.I)) and not _date_parts(l, 0)
            for k in range(len(l)):
                dp = _date_parts(l, k)
                if dp:
                    if off and dp[4] == 'num' and dp[2] is None:
                        continue        # 'Card expiry 08/28' is a month and a year
                    if dp[4] == 'num' and dp[2] is None and (k > 1 and _NOT_A_DAY.match(l[k - 1].t) or k and re.match(r'\W*(page|pg|sheet|seite)\W*$', l[k - 1].t, re.I)):
                        continue        # 'LOAN INSTALMENT 12/24' is the twelfth of twenty-four
                    if dp[4] == 'num' and dp[2] is None and k and not _date_parts(l, 0) and sum(1 for w in l if re.fullmatch(r'\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?[,;)]?', w.t)) < 2:
                        continue        # 'Statement 01/25' and 'Card valid to 02/28': a number or a month and a year
                    if dp[4] == 'num':
                        num_dates.append(dp)
                    elif k == 0:
                        text_dates.append(dp)
                    if dp[2] and dp[2] > 1900 or (dp[2] is not None and dp[4] != 'num'):
                        full_dates.append(dp)
                        if _PRIOR_STATEMENT.match(' '.join(w.t for w in l)) or OPEN_BAL.search(' '.join(w.t for w in l)) or re.search(r'\bbalance\s+forward\b', ' '.join(w.t for w in l), re.I):
                            open_dates.append(dp)
                        if off:
                            off_dates.append(dp)
    order_unsure = False
    said = [m[0][0] in 'dD' for pl in page_lines for l in pl for m in _DATE_FORMAT.finditer(' '.join(w.t for w in l))]       # 'Date (DD/MM/YYYY)'
    first = sum(1 for d in num_dates if d[0] > 12)
    second = sum(1 for d in num_dates if d[1] > 12)
    if first > second:
        dayfirst = True
    elif second > first:
        dayfirst = False
    else:
        local = len(re.findall(r'[₹£]|\bRs\.?\s?\d|\bsort\s+code\b|\bBSB\b|\bIFSC\b', fulltext, re.I))
        top = []        # what stands above the first row: a note under a purchase ('Original currency: USD') is not the account's currency
        for l in (l for pl in page_lines for l in pl):
            if _date_parts(l, 0) and any(parse_money(w.t, style) for w in l[1:]):
                break
            top.append(' '.join(w.t for w in l))
        if any(re.search(r'(?<!original )(?<!foreign )(?<!transaction )(?<!purchase )(?<!local )\b(currency|amounts?|figures|balances?)\s*(is|are|shown)?\s*(in|:)?\s*(USD|US\s*\$|U\.?S\.?\s+dollars?)', x, re.I) for x in top):
            local = 0       # an account in dollars that lists a purchase in pounds
        dayfirst = ctx[1] if ctx else (style == 'eu' or local > fulltext.count('$') + len(re.findall(r'\bUSD\b|\bU\.?S\.?\s+dollars?\b', fulltext, re.I)))
        both = [(a, b) for a, b in stmt_dates if a is not None and a[4] == 'num' and b[4] == 'num']
        if both and not ctx:
            order, order_unsure = _period_order(both, num_dates, text_dates, dayfirst)
            dayfirst = order
        spans = [(a, b) for a, b in stmt_dates if a is not None and a[4] != 'num' and b[4] != 'num' and b[2]]
        if spans and not ctx:
            # '1 March 2026 - 31 March 2026': the way round that puts the rows in it
            own = {(d[0], d[1]) for pl in page_lines for l in pl for d in [_date_parts(l, 0)] if d and d[4] == 'num' and d[0] != d[1]}
            def inside(a, b, d, m):
                try:
                    end = dt.date(b[2], b[1], b[0]); start = dt.date(a[2] or end.year - ((a[1], a[0]) > (b[1], b[0])), a[1], a[0])
                    return any(start <= dt.date(y, m, d) <= end for y in {start.year, end.year})
                except ValueError:
                    return False
            fit = [sum(any(inside(a, b, *(p[::k])) for a, b in spans) for p in own) for k in (1, -1)]
            if fit[0] != fit[1]:
                dayfirst = fit[0] > fit[1]
        ends = [b for a, b in stmt_dates if b[4] != 'num']      # 'Statement Date: 31 Jan 2026': 05/01/2026 is 5 January
        if ends and not ctx:
            try:
                lim = max(dt.date(_century(b[2]), b[1], b[0]) for b in ends) + dt.timedelta(days=5)
                late = [0, 0]
                for a, b, y in {(d[0], d[1], d[2]) for d in num_dates if d[2]}:
                    y = _century(y)
                    late[0] += dt.date(y, a, b) > lim; late[1] += dt.date(y, b, a) > lim
                if late[0] != late[1]:
                    dayfirst = late[1] < late[0]
            except ValueError:
                pass
    if said and len(set(said)) == 1 and first == second:
        dayfirst = said[0]
    order_open = first == second and not said and any(d[0] != d[1] for d in num_dates)
    if _FORCED[0] is not None and order_open:
        dayfirst = _FORCED[0]

    def mk(dp):
        d, m, y = dp[0], dp[1], dp[2]
        if dp[4] == 'num' and not dayfirst:
            d, m = m, d
        if y is not None and y < 100:
            y = _century(y)
        return d, m, y

    def as_date(dp):
        try:
            a = dt.date(*reversed(mk(dp)))
            return a if 1990 <= a.year <= 2100 else None
        except Exception:
            return None

    anchors = [a for a in map(as_date, full_dates) if a]
    if len(anchors) > 1 or anchors and off_dates:
        # a maturity, expiry or offer date is not the statement's year
        odd = {id(dp) for dp in off_dates}
        kept = [a for a in (as_date(dp) for dp in full_dates if id(dp) not in odd) if a]
        anchors = kept or ([] if _month_head(page_lines) else anchors)
    period = [(as_date(b), a) for a, b in stmt_dates]
    period = [(e, a) for e, a in period if e]
    start_anchor = None
    if period and sum(1 for a in anchors if a > max(e for e, _ in period) + dt.timedelta(days=5)) >= 3:
        period = []     # several statements in one file, and only an early one's period was readable
    if period:
        # the period or date the statement prints for itself decides the year
        end_anchor, a = max(period, key=lambda p: p[0])
        if a is not None:
            d, m, y = mk(a)
            for y_ in ([y] if y is not None else [end_anchor.year, end_anchor.year - 1]):
                try:
                    if dt.date(y_, m, d) <= end_anchor:
                        start_anchor = dt.date(y_, m, d); break
                except ValueError:
                    pass
    else:
        end_anchor = max(anchors) if anchors else (_month_head(page_lines) or ctx[0]) if ctx else None        # an account's own 'January 2025 Statement' goes before the date of the account beside it
        if end_anchor and not period:
            # 'January 2026 Statement', and the only date in full is that of the opening balance, 12/31/2025
            head, from_ = _month_head(page_lines), [a for a in map(as_date, open_dates) if a]
            if head and end_anchor < head <= end_anchor + dt.timedelta(days=70):
                end_anchor = head
            elif from_ and max(from_) == end_anchor:
                end_anchor += dt.timedelta(days=90)
        if not end_anchor:
            end_anchor = _month_head(page_lines) or _last_day([mk(d)[:2] for d in num_dates + text_dates])

    top_year = None         # (month or None, year) of the heading the rows stand under: '2024-01', "Dec '24"
    # 'For the year ended 31 March 2025': 14 April is the one before
    slack = 0 if re.search(r'\b(?:(?:tax|financial|fiscal)\s+)?year\W+(?:end(?:ed|ing)?|to)\b|\b(?:12|twelve)\s+months\b|\bannual\s+statement\b|\bstatement\s+to\s+\d|\bperiod\s+end(?:ed|ing)?\b|\bstatement\s+date\b', ' '.join(title_lines[1]), re.I) else 40

    def resolve(dp):
        d, m, y = mk(dp)
        if y is None and top_year and top_year[0] in (None, m):
            y = top_year[1]
        if y is None:
            if end_anchor:
                opts = []
                for y_ in (end_anchor.year, end_anchor.year - 1):
                    try:
                        opts.append(dt.date(y_, m, d))
                    except ValueError:
                        pass            # 02/29 exists only in the period's leap year
                if start_anchor:
                    for o in opts:
                        if start_anchor <= o <= end_anchor:
                            return o
                return next((o for o in opts if o <= end_anchor + dt.timedelta(days=slack)), None)
            else:
                y = dt.date.today().year
        try:
            return dt.date(y, m, d)
        except ValueError:
            return None

    # pass 2: transactions
    lead_ = [(d, l) for pl in page_lines for l in pl for d in [_date_parts(l, 0)] if d and any(parse_money(w.t, style) for w in l[1:])]
    two_ = sum(1 for d, l in lead_ if _date_parts(l, d[3]) and l[d[3]].t != '7/11')       # '7/11 STORE 8841' is a shop, also when it stands in most rows
    two_dates = two_ > 1 and two_ == len(lead_) or two_ > 2 and two_ * 2 > len(lead_)     # does the table have a second date without a heading of its own?
    txs = []
    opening = closing = None
    marks = {}
    opening_eod = False
    printed_totals = []
    cols = None
    section = None
    part_x, bare, boxed = None, None, False
    cur = None
    desc_x = None
    check_summary = False
    daily_bal = False
    tbl_closed = False      # after the closing balance / Totals line, undated lines with amounts are summary text, not rows
    pend_want = 0
    pending_sec = False     # under a 'Pending transactions' heading
    after_total = False     # after a section's 'Total ...' line, until the next dated row
    for pi, lines in enumerate(page_lines):
        prev_y = None; last_cont = None
        pending_sec = 'doubt' if pending_sec else False      # a new page
        rows_ = _split_multi(lines, style)
        for li, l in enumerate(rows_):
            if pending_sec and len(txs) < pend_want:
                pending_sec = 'doubt'       # the line above looked like a row and wasn't one: '03/09 Opening balance 500.00'
            pend_want = 0
            if 2 < len(l) < 25:       # each table's own heading says which of its two dates comes first
                t_ = ' '.join(w.t for w in l)
                made_second = True if _MADE_SECOND.match(t_) else False if _MADE_FIRST.match(t_) else made_second
            top_ = _month_top(' '.join(w.t for w in l), {**{x.lower(): k + 1 for k, x in enumerate(_EN)}, **{x[:3].lower(): k + 1 for k, x in enumerate(_EN)}, 'sept': 9}) if 0 < len(l) < 9 else None
            if top_ and any(_header_at(rows_, k) or _date_parts(rows_[k], 0) for k in (li + 1, li + 2) if k < len(rows_)):
                top_year = top_
            hr = _header_at(rows_, li)
            if boxed and section and _BOX_END.match(' '.join(w.t for w in l)):
                section = None; boxed = False       # 'Payments and credits 306.34' / 'New spending ...' / 'New balance ...': a line of the summary, no heading over rows
            if hr and (check_summary or daily_bal) and not any(c[0] == 'desc' for c in hr):
                continue        # 'Number  Date  Amount' / 'Date  Amount': the check summary's or daily balance table's own header
            if hr:
                part_x = None; bare = li
                check_summary = False; daily_bal = False; tbl_closed = False; after_total = False
                cols = _own_money(l, hr, pages)
                dx = [c for c in cols if c[0] == 'desc']
                desc_x = dx[0][1] if dx else desc_x
                if pending_sec:
                    # the pending table's own header, or the next table's: 'Posted Date  Description  Amount'
                    h = ' '.join(w.t for w in l).lower()
                    if re.search(r'\bposted\b|\bpost(ing)?\s+date\b', h) or txs and txs[-1].get('_held') and txs[-1]['page'] == pi + 1:      # a new table on the same page
                        pending_sec = False; _list_ended(txs); cur = None
                    elif any(t.get('_held') for t in txs):
                        pending_sec = 'doubt'       # a table on the next page: the pending one goes on, or the posted one starts
                continue
            if (cols and cols[0][0] == 'ref' or len(l) - (_date_parts(l, 1) or (0, 0, 0, 9))[3] == 2 and parse_money(l[-1].t, style)) and not check_summary and len(l) > 2 and _CHECK_NO.match(l[0].t) and _date_parts(l, 1):
                n = _date_parts(l, 1)[3]
                d_ = l[1]
                l = [Word(-1, d_.y0, d_.x1, d_.y1, d_.t)] + l[2:1 + n] + [l[0]] + l[1 + n:]         # 'Number  Date  Amount': the date leads, the check number follows
            text = ' '.join(w.t for w in l)
            if cols and l:
                right_edge = max(c[2] for c in cols)
                if max(cols, key=lambda c: c[1])[0] in ('desc', 'ref'):
                    right_edge = next((b.x0 - 46 for a, b in zip(l, l[1:]) if b.x0 > right_edge + 45 and b.x0 - a.x1 > 3 * (b.y1 - b.y0)), 1e9)      # the words are printed last: they run on past their heading
                if any(w.x0 > right_edge + 45 for w in l) and any(w.x1 <= right_edge + 45 for w in l) \
                        and not (re.match(r'\s*(opening|beginning|previous|closing|ending|new)\s+balance\W*[-$£€\d(]', text, re.I)):
                    # notes printed right of the table are not part of the row
                    l = [w for w in l if w.x0 <= right_edge + 45]
                    text = ' '.join(w.t for w in l)
            if pending_sec and not (_date_parts(l, 0) and any(parse_money(w.t, style) and not _date_parts(l, k) for k, w in enumerate(l) if k >= _date_parts(l, 0)[3])):
                pending_sec = 'doubt'       # any line that isn't a dated row with its amount ('0', 'New charges', '03/01 - 03/31'): the rows under it may be posted ones
            elif pending_sec:
                pend_want = len(txs) + 1
            if FOOTER.match(text.strip()):
                continue
            if re.match(r'(ending\s+)?daily\s+balance\W*[\d.,]+\W*$', text, re.I):
                continue        # 'Daily Balance: 275.00' between rows
            if _CHECK_IMG.match(text):
                continue  # caption under a check image ('CHECK#:117 $250.00'), not a transaction
            if li and not re.search(r'[^\W\d_]', text) and any(_DUE_BOX.search(' '.join(w.t for w in r_)) and not _header_roles(r_) for r_ in rows_[max(0, li - 3):li]):
                continue        # '$395.84  4/27/2023  $8.10  $28.10' under 'New Balance  Payment Due Date  Amount Past Due': the payment slip
            if NOT_TX.search(text) and not (l and _date_parts(l, 0)):
                continue        # fee/loan summary lines: 'Total Overdraft Fees $0.00 $20.00', 'Credit Limit $5,800.00'
            if _PEND_HEAD.match(text) and not re.search(r'\(\s*0+\s*\)', text):
                pending_sec = True; cur = None; continue
            if pending_sec:
                bare = re.sub(r'\W*[$£€]?\s?\d[\d,.]*[.,]\d\d\b(?![./]\d)\W*$', '', text)       # 'Deposits and additions $300.00'
                plain_ = _HEAD_DATES.sub(' ', bare).strip()
                if _PEND_NONE.match(text) or not re.match(r'\W*(sub|grand\s+)?-?totals?\b', text, re.I) and not _date_parts(l, 0) and not re.search(r'[.,]\d\d\b(?![./]\d)', bare) and not re.search(r'\bpending\b', text, re.I) \
                        and (_POST_HEAD.match(plain_) or CREDIT_SEC.match(text) or DEBIT_SEC.match(text)):
                    pending_sec = False; cur = None
                    if _POST_HEAD.match(plain_) and bare == text or _PEND_NONE.match(text):
                        _list_ended(txs)        # 'Credits $300.00' may just as well be a total under the last row
                    if _PEND_NONE.match(text):
                        continue        # any other heading may also say which way its rows go: 'Deposits and additions'
            if CHECK_SUMMARY.search(text):
                check_summary = True; cur = None; continue
            if _DAILY_BAL.match(text) or _ITEMS_PAID.match(text):
                # 'DAILY ENDING BALANCE' table (date + balance only): not transactions; it ends at the next table header
                daily_bal = True; cur = None; continue
            if daily_bal:
                if OPEN_BAL.search(text) or CLOSE_BAL.search(text):
                    daily_bal = False
                else:
                    continue
            if check_summary:
                # 'Summary by Check Number' repeats checks already listed as transactions; it ends at the next dated row,
                # the next column header or the next balance line
                dcol = next((c[1] for c in (cols or []) if c[0] == 'date'), None)
                if (l and l[0].x0 != -1 and _date_parts(l, 0) and (abs(l[0].x0 - dcol) < 15 if dcol is not None else l[0].x0 < page_width * 0.3)) \
                        or OPEN_BAL.search(text) or CLOSE_BAL.search(text):
                    check_summary = False
                else:
                    continue
            # money tokens on the line (right part)
            monies = []
            bal_label = bool(OPEN_BAL.search(text) or CLOSE_BAL.search(text))
            lead_date = bool(l and _date_parts(l, 0))
            for wi, w in enumerate(l):
                # a leading MM-DD date ('12-12', Navy Federal) is not '12.12'
                wt = w.t if (wi == 0 and lead_date) else _fix_ocr_num(w.t)
                if wi > 0 and re.fullmatch(r'\d{1,2}:\d\d', w.t) and (_date_parts(l, wi - 1) or re.fullmatch(r'[\d/.-]{6,10}', l[wi - 1].t)):
                    continue    # a time after a date ('05/10/2025 09:35'), not an amount
                if wi + 1 < len(l) and l[wi + 1].t == '%':
                    continue    # a rate ('9.53 %'), not an amount
                if style == 'us' and pi in ocr_pages:
                    # the scan read the decimal point as a comma: '275,00' (a thousands comma is followed by 3 digits)
                    wt = re.sub(r'^(\$?\d{1,3}(?:,\d{3})*),(\d\d)$', r'\1.\2', wt)
                pm = parse_money(wt, style)
                if pm and (w.x0 > page_width * 0.35 or cols or bal_label):
                    monies.append((w, pm))
            left_ = {id(m[0]) for m in _left_to_spend(monies, cols, not lead_date and bool(bal_label or SKIP_BAL.search(text) or TOTAL.search(text)))}
            if not left_ and monies and cols:
                # the same number cut off at the edge of the page ('1,000.0'): not an amount, and not part of the description either
                mc = max((c for c in cols if c[0] in ('avail', 'debit', 'credit', 'amount', 'balance')), key=lambda c: c[1], default=None)
                if mc and mc[0] == 'avail' and l[-1].x0 > max(m[0].x1 for m in monies) and (l[-1].x0 + l[-1].x1) / 2 >= mc[1] - 6 and re.fullmatch(r'-?[$€£]?\d[\d,]*([.,]\d?)?', l[-1].t):
                    left_ = {id(l[-1])}
            if left_:
                monies = [m for m in monies if id(m[0]) not in left_]
                l = [w for w in l if id(w) not in left_]
                text = ' '.join(w.t for w in l)
            if monies and cols and not bal_label and not TOTAL.search(text) and any(c[0] == 'desc' for c in cols) \
                    and not (cur is not None and cur.get('_pending') and not lead_date):
                # an amount that ends left of every money column is part of the text: 'REF 1,250.00 PART'
                edge = min([c[1] for c in cols if c[0] in ('debit', 'credit', 'amount', 'balance')] or [-1e9])
                pos = {id(w): k for k, w in enumerate(l)}
                # (a wide gap before it means a column whose title could not be read)
                right = [m for m in monies if m[0].x1 >= edge - 12 or m[0].x0 - l[max(pos[id(m[0])] - 1, 0)].x1 > (m[0].y1 - m[0].y0) * 1.5]
                if len(right) < len(monies) and (any(_role_of(m[0], cols) != 'balance' for m in right) or tbl_closed or not lead_date and len([w for w in l if re.fullmatch(r'[^\W\d_]{3,}[.,:]?', w.t)]) >= 2):
                    monies = right
            zero_ws = set()
            if len(monies) >= 3 and any(m[1][0] == 0 for m in monies[:-1]) and any(m[1][0] != 0 for m in monies[:-1]):
                # 'Paid out £0.00  Paid in £601.50  Balance': the bank fills the unused column with zero (Unity Trust)
                zero_ws = {id(m[0]) for m in monies[:-1] if m[1][0] == 0}
            elif len(monies) >= 2 and all(m[1][0] == 0 for m in monies[:-1]) and monies[-1][1][0] != 0 \
                    and (OPEN_BAL.search(text) or SKIP_BAL.search(text) or CLOSE_BAL.search(text)):
                zero_ws = {id(m[0]) for m in monies[:-1]}     # 'Balance brought forward £0.00 £0.00 £207,846.48'
            if zero_ws:
                monies = [m for m in monies if id(m[0]) not in zero_ws]
                l = [w for w in l if id(w) not in zero_ws]
                text = ' '.join(w.t for w in l)
            dec_fix = False
            if not monies and pi in ocr_pages and len(l) >= 3 and l[0].x0 < page_width * 0.3 and cols \
                    and any(c[0] in ('amount', 'debit', 'credit') for c in cols) and _date_parts(l, 0):
                # a dated row whose only amount lost its decimal point on the scan ("12713" for 127.13,
                # "1,23842CR" for 1,238.42CR, "283756" + "CR")
                k = len(l) - 1
                suf = ''
                if k >= 3 and l[k].t.upper() in ('CR', 'DR') and l[k].x0 - l[k - 1].x1 < (l[k].y1 - l[k].y0) * 1.5:
                    suf = l[k].t.upper(); k -= 1
                m = re.match(r'^[\'"`‘’.,:;]*(\d{1,3}(?:,\d{3})*,\d{5}|\d{3,7})(CR|DR)?$', l[k].t, re.I)
                if m and l[k].x1 > page_width * 0.6 and l[k].x0 - l[k - 1].x1 > (l[k].y1 - l[k].y0) * 2:
                    dg = m.group(1).replace(',', '')
                    if 3 <= len(dg) <= 7:
                        w = l[k]; w2 = Word(w.x0, w.y0, l[-1].x1, w.y1, dg[:-2] + '.' + dg[-2:] + (m.group(2) or suf).upper())
                        l = l[:k] + [w2]; monies = [(w2, parse_money(w2.t, 'us'))]; dec_fix = True
            dp = None
            date_col = next((c[1] for c in (cols or []) if c[0] == 'date'), None)
            if date_col is not None and l and l[0].x0 < date_col - 40 and l[0].x0 != -1 and any(abs(w.x0 - date_col) < 15 for w in l) \
                    and (any(abs(w.x0 - date_col) < 15 and _date_parts(l, k) for k, w in enumerate(l))\
                         or not (monies and (TOTAL.search(text) or OPEN_BAL.search(text) or CLOSE_BAL.search(text) or SKIP_BAL.search(text)))):
                # text printed left of the table (a margin note) is not part of the row
                l = [w for w in l if w.x1 > date_col - 5]
                text = ' '.join(w.t for w in l)
            if l and (l[0].x0 < page_width * 0.3 or (date_col is not None and abs(l[0].x0 - date_col) < 15)):
                dp = _date_parts(l, 0)
                if l[0].x0 == -1 and not dp:
                    continue
                if dp and not monies and len(l) > dp[3] + 1 and re.match(r'(to|through|thru|until|-|–|—)$', l[dp[3]].t, re.I) and _date_parts(l, dp[3] + 1):
                    cur = None; continue        # '01 Feb 2025 to 28 Feb 2025': the period, not a row
                if dp and (dp[4] in ('mond', 'dmon') and dp[2] is None or not monies) and date_col is not None and desc_x is not None and txs \
                        and date_col + 25 < desc_x and l[0].x0 >= desc_x - 3 and any(c[0] == 'desc' for c in cols):
                    dp = None       # starts in the description column, under a date printed once per day
            nd = dp[3] if dp else 0
            dp2 = _date_parts(l, nd) if dp else None     # card: transaction date + posting date
            if dp2 and dp2[4] == 'num' and desc_x is not None and l[nd].x0 >= desc_x - 3 and any(c[0] == 'desc' for c in cols or []) and not two_dates:
                dp2 = None      # '7/11 STORE 8841' under 'Description'
            if dp2:
                nd += dp2[3]
                if made_second:
                    dp, dp2 = dp2, dp
            money_ws = {id(w) for w, _ in monies}
            desc_words = [w for w in l[nd:] if id(w) not in money_ws]
            ref = ''
            tcols = [c for c in (cols or []) if c[0] in ('desc', 'ref', 'odate', 'date')]
            if tcols and any(c[0] in ('ref', 'odate') for c in tcols):
                keep, refs = [], []
                for w in desc_words:
                    left_of = [c for c in tcols if c[1] - 4 <= w.x0]
                    c = max(left_of, key=lambda c: c[1]) if left_of else min(tcols, key=lambda c: abs(w.x0 - c[1]))
                    if c[0] == 'ref' and re.search(r'\d', w.t) and not (refs and keep and keep[-1].x0 > ref_at):       # a number behind words behind the reference belongs to the words ('TRANSFER FROM SAVINGS 7741')
                        refs.append(w.t); ref_at = w.x0
                    elif c[0] == 'odate' and (_date_parts([w], 0) or re.match(r'^\d{1,2}[.:,]\d{1,2}[.:,]\d{2,4}$', w.t)):
                        pass
                    else:
                        keep.append(w)
                desc_words, ref = keep, ' '.join(refs)
            desc = ' '.join(w.t for w in desc_words).strip()
            if dp and desc_words:
                desc_at = desc_words[0].x0
            if ref and re.fullmatch(r'[\d ]*', desc):
                desc = ('Check ' + ref + ' ' + desc).strip()       # 'Check #' and a bank's 'Reference', and no words
            if not l:
                continue
            ly = (l[0].y0 + l[0].y1) / 2
            fx = _FX_LINE.search(text) if txs else None
            if fx and dp and _names_shop(desc):
                # a dated line that names a shop is a purchase with its rate, not the rate line under one
                fx = None
                nxt = rows_[li + 1] if li + 1 < len(rows_) else []
                if text.rfind(monies[-1][0].t) < _FX_LINE.search(text).end() if monies else False:
                    if nxt and not _date_parts(nxt, 0) and any(parse_money(w.t, style) for w in nxt) and not _FX_LINE.search(' '.join(w.t for w in nxt)):
                        monies = []         # its own amount is on the next line
                        desc = ' '.join(w.t for w in l[nd:])
            if fx and (cols or not dp and not (cur is not None and cur.get('_pending'))):
                # the rate line under a foreign purchase: its amount is the foreign one, never a second purchase
                mc = [c for c in (cols or []) if c[0] in ('debit', 'credit', 'amount', 'balance')]
                own = [w for w, _ in monies if any(min(abs(w.x1 - c[2]), abs((w.x0 + w.x1 - c[1] - c[2]) / 2)) < 20 for c in mc)
                       or any(abs(w.x1 - m[0].x1) < 6 for t in txs[-10:] for m in t.get('_monies') or [])]
                if not own:
                    if cur is not None and cur.get('_pending') and _FX_NAME.match(cur['description']) and len(txs) > 1:
                        txs.pop()           # '02/14 POUND STERLING' above it names the currency
                        txs[-1]['description'] += ' ' + cur['description']; cur = txs[-1]
                    if cur is not None and len(text) < 120:
                        cur['description'] = (cur['description'] + ' ' + text).strip()
                    prev_y = ly; last_cont = None
                    continue
            if txs and cur is not None and not dp and monies and not cur.get('_pending') and _FX_ALONE.match(text):
                cur['description'] = (cur['description'] + ' ' + text).strip()
                prev_y = ly; last_cont = None
                continue
            # summary/total lines: each amount belongs to the label printed before it
            if _LEGEND.match(text):
                cur = None; continue      # 'Transaction types BGC Bank Giro Credit ...' legend under the table
            if monies and _is_purchase_row(text, desc, bool(dp), monies, cols, txs, opening):
                pass        # a shop called 'Total Wine' or 'New Balance', not a summary line
            elif monies and not dp and cur is not None and cur.get('_pending') and re.match(r'\W*((previous|prior)\s+)?statement\s+balance\b', text, re.I):
                pass        # 'ONLINE PAYMENT' / 'STATEMENT BALANCE -85.00': the second line of a payment
            elif monies and (OPEN_BAL.search(text) or CLOSE_BAL.search(text) or SKIP_BAL.search(text) or TOTAL.search(desc or text)
                           or re.search(r'\bbalance\s+on\s+\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}', text, re.I)):
                lab = []
                for w in l:
                    hit = [m for m in monies if m[0] is w]
                    if not hit:
                        lab.append(w.t); continue
                    seg = ' '.join(lab) or text
                    lab = []
                    v = hit[0][1]
                    val = -v[0] if (v[1] == 'DR' or (v[1] == '-' and not hdr_minus)) else v[0]
                    if BAL_ON.search(re.sub(r'^.*?(?=balance\s+on)', '', seg, flags=re.I)):
                        if opening is None and not txs:
                            opening = val; opening_eod = True
                        elif closing is None or txs:
                            closing = val
                    elif SKIP_BAL.search(seg):
                        if ('brought' in seg.lower() or 'b/f' in seg.lower()) and opening is None and not txs:
                            opening = val
                    elif OPEN_BAL.search(seg):
                        if opening is None:
                            opening = val; marks['open'] = v[1]
                    elif CLOSE_BAL.search(seg):
                        if closing is None or txs:
                            closing = val; marks['close'] = v[1]
                        if txs:
                            tbl_closed = True
                    elif TOTAL.search(seg):
                        printed_totals.append((seg, v[0]))
                        after_total = True
                cur = None
                continue
            if not monies and not dp:
                # section heading or description continuation
                if re.fullmatch(r'\*{2,}[^*]{4,}\*{2,}', text.strip()):
                    cur = None          # '***Checking Account Transactions***' starts a new table
                s = text.strip()
                if after_total and len(s.split()) <= 5 and re.fullmatch(r'[A-Z][A-Z &/\-]{3,}', s) and re.search(r'\b(CHECKS?|DEPOSITS?|WITHDRAWALS?|ADDITIONS|DEBITS?|CREDITS?|FEES|TRANSACTIONS?|ACTIVITY|PAYMENTS?|PURCHASES?|TRANSFERS?)\b', s):
                    after_total = False     # a new section heading ('CHECKS PAID') after the previous section's total
                if txs and l and l[0].t in _TYPE_CODES and len(s) < 60 \
                        and (len(l) == 1 or l[1].x0 - l[0].x1 > (l[0].y1 - l[0].y0) * 1.5) \
                        and sum(1 for t in txs[-12:] if t['description'].split()[:1] and t['description'].split()[0] in _TYPE_CODES) >= 2:
                    # HSBC: a payment-type code ('CR', 'BP') starts a new entry under the same date; its
                    # amount comes on a later line ('CR' / 'AFC HAYDON VALE' / '11027   195.00')
                    cur = {'date': next((t['date'] for t in reversed(txs) if t.get('_monies')), txs[-1]['date']), 'description': s, '_pending': True, 'page': pi + 1, '_monies': [], 'reference': None}
                    txs.append(cur); prev_y = ly; last_cont = None; continue
                if l and (desc_x is None or l[0].x0 < desc_x - 4) and len(l) <= 7 and ':' not in s:
                    if CREDIT_SEC.match(s):
                        section = '+'; cur = None; boxed = bool(re.search(r'\d[.,]\d\d\W*$', s)); continue
                    if re.match(r'(card\s+)?purchases?\s*(and|&|/)\s*(refunds?|returns?|credits?)\W*$', s, re.I):
                        section = None; cur = None; continue      # 'Purchases and Refunds': money both ways
                    if DEBIT_SEC.match(s):
                        section = '-'; cur = None; boxed = bool(re.search(r'\d[.,]\d\d\W*$', s)); continue
                if l and _MID_HEAD.fullmatch(s) and bare is not None and 0 < li - bare < 3 and cur is None:
                    part_x = l[0].x0        # 'PAYMENTS AND OTHER CREDITS' over the descriptions, right under the table's heading: its other parts are named the same way
                elif l and part_x is not None and abs(l[0].x0 - part_x) < 2 and _MID_HEAD.fullmatch(s) and li + 1 < len(rows_) and _date_parts(rows_[li + 1], 0) and not (cur is not None and cur.get('_pending')):
                    cur = None; last_cont = None; continue
                if l and desc_at is not None and abs(l[0].x0 - desc_at) > (l[0].y1 - l[0].y0) * 1.5 and not (cur is not None and cur.get('_pending')) and _MID_HEAD.fullmatch(s):
                    cur = None; last_cont = None; continue        # 'Fees' or 'INTEREST CHARGED' set in the middle, between two parts of the table
                if cur is not None and not cur.get('_pending') and re.match(r'(sub-?\s?)?totals?\s+(for|of)\b.*\d[.,]\d\d\W*$', s, re.I):
                    cur = None; last_cont = None; continue        # 'Total for JANE $25.00' between two card holders
                if re.fullmatch(r'\d{1,2}', s):
                    continue        # a lone callout number ('8') from an annotated sample, not description text
                if cur is not None and l and prev_y is not None and ly - prev_y < (l[0].y1 - l[0].y0) * 2.6 \
                        and (desc_x is None or l[0].x0 >= desc_x - 6) and len(s) < 120:
                    cur['description'] = (cur['description'] + ' ' + s).strip()
                    if not cur.get('_pending'):
                        cur.setdefault('_after', []).append(s)   # text below the amount line (maybe the next entry's start)
                    last_cont = (cur, s, ly, l[0].y1 - l[0].y0)
                    prev_y = ly
                elif cur is not None and cur.get('_pending') and len(s) < 120:
                    cur['description'] = (cur['description'] + ' ' + s).strip(); prev_y = ly
                else:
                    cur = None
                continue
            if monies and not dp and not (cur is not None and cur.get('_pending')) and all(m[1][0] == 0 for m in monies) and not _label_rest(desc):
                continue        # 'Checks -0.00' in a summary box
            bad_date = False
            if dp:
                after_total = False
                d = resolve(dp)
                if d is None:
                    if not (monies and cols and desc and txs):
                        cur = None; continue
                    d = txs[-1]['date']; bad_date = True      # keep the money; the date needs a look
            elif monies and txs and desc and cols is not None and not tbl_closed and not after_total and not re.match(r'^[\d\s.,$-]+$', desc):
                d = None   # day-grouped: date printed once per day, inherit
            elif monies and cur is not None and cur.get('_pending') and (not desc or (len(desc.split()) <= 3 and len(desc) < 30 and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 .,'&/#-]*", desc))):
                d = None   # the amounts of a dated row printed on the next line, maybe with the end of its description ('Francisco 649.80- 116.02')
            else:
                continue
            if dp and not monies:
                # amounts come on a later line
                cur = {'date': d, 'description': desc, '_pending': True, '_was_pending': True, 'page': pi + 1, '_monies': [], 'reference': ref or None, '_also': dp2 and resolve(dp2)}
                if pending_sec:
                    cur['note'] = _PEND_NOTE; cur['_held'] = True; cur['_open'] = pending_sec
                txs.append(cur); prev_y = ly; continue
            if not dp and cur is not None and cur.get('_pending'):
                cur['description'] = (cur['description'] + ' ' + desc).strip()
                cur['_monies'] = monies; cur['_pending'] = False; cur['_section'] = section; cur['_cols'] = cols
                prev_y = ly; continue
            if d is None:
                d = txs[-1]['date'] if txs else None
            if dp and not desc.strip() and last_cont and txs and last_cont[0] is txs[-1] and 0 < ly - last_cont[2] < last_cont[3] * 1.8 \
                    and txs[-1]['description'].endswith(' ' + last_cont[1]):
                # description printed on the line above the date/amount line ('DBT CRD ... NY' / '2/22   37.62-' / 'C#0000')
                txs[-1]['description'] = txs[-1]['description'][:-len(last_cont[1]) - 1].rstrip()
                desc = last_cont[1]
            last_cont = None
            cur = {'date': d, 'description': desc, 'page': pi + 1, '_monies': monies, '_section': section, '_cols': cols, 'reference': ref or None, '_also': dp2 and resolve(dp2)}
            if bad_date:
                cur['note'] = 'The printed date could not be read; the date of the row above is used. Check it against the statement.'
            if (pending_sec or re.match(r'pending\b', desc, re.I)) and not any(_role_of(w, cols) == 'balance' for w, _ in monies):
                cur['note'] = _PEND_NOTE; cur['_held'] = True; cur['_open'] = pending_sec or 'doubt'       # its own text alone, 'PENDING AUTHORIZATION REVERSAL', proves nothing
            if dec_fix:
                cur['note'] = 'Decimal point missing on the scan; read as cents (please glance at it).'
            txs.append(cur); prev_y = ly
    txs = [t for t in txs if t.get('_monies')]
    # NatWest-style blocks: each entry's text is printed ABOVE its amount, on the lines after the previous amount.
    # Seen as: most dated lines carry no amount, and text follows many amount lines. Move that text down one entry.
    n_after = sum(1 for t in txs if t.get('_after'))
    n_pend = sum(1 for t in txs if t.get('_was_pending'))
    if len(txs) >= 4 and n_after >= max(2, len(txs) // 5) and n_pend >= 2 and n_pend >= n_after // 3:
        for t0, t1 in zip(txs, txs[1:]):
            if t0.get('_after') and not t1.get('_was_pending') and t0['page'] == t1['page']:
                moved = ' '.join(t0['_after'])
                if t0['description'].endswith(moved):
                    t0['description'] = t0['description'][:-len(moved)].rstrip()
                    t1['description'] = (moved + ' ' + t1['description']).strip()
    bal_pages = sorted(p_ for p_, (_, hr_) in headers.items() if any(c[0] == 'balance' for c in hr_))
    if bal_pages:
        # pages before the first table with a Balance column (an application form, a cover letter): a lone
        # number there with no table header is not a transaction
        txs = [t for t in txs if not (t['page'] - 1 < bal_pages[0] and len(t['_monies']) < 2
                                    and not any(c[0] == 'desc' for c in (t['_cols'] or [])))]

    # pass 3: assign amounts to columns and decide signs
    role_of = _role_of
    for t in txs:
        if any(c[0] == 'foreign' for c in t['_cols'] or ()):
            t['_monies'] = [m for m in t['_monies'] if role_of(m[0], t['_cols']) != 'foreign'] or t['_monies']
    has_bal_col = any(c[0] == 'balance' for p in headers.values() for c in p[1])
    split = []
    for t in txs:
        rs = [role_of(w, t['_cols']) for w, _ in t['_monies']]
        if len(rs) == 2 and set(rs) == {'credit', 'debit'} and any(m_[1][0] == 0 for m_ in t['_monies']):
            # '12.50  0.00': the bank prints zero in the unused column
            split.append({**t, '_monies': [max(t['_monies'], key=lambda m_: m_[1][0])]})
        elif len(rs) == 2 and set(rs) == {'credit', 'debit'}:
            # one line, a deposit and a withdrawal and no balance: two transactions on the same day
            for m_ in (t['_monies'][rs.index('credit')], t['_monies'][rs.index('debit')]):
                split.append({**t, '_monies': [m_]})
        else:
            split.append(t)
    txs = split
    for t in txs:
        ms = t['_monies']
        cols_ = t['_cols']
        roles = [role_of(w, cols_) for w, _ in ms]
        if not cols_ or None in roles:
            n = len(ms)
            if n >= 2:
                roles = ['amount'] * (n - 1) + ['balance']
            else:
                roles = ['amount']
        # two values in one column: keep the rightmost as that role
        amt = bal = None
        bmark = None
        mark = None
        side = None
        for (w, (v, mk_)), r in zip(ms, roles):
            if hdr_minus and mk_ == '-':
                mk_ = None
            if r == 'balance':
                bal = -v if mk_ in ('-', 'DR') else v
                bmark = mk_
            elif amt is None or r in ('debit', 'credit') or (r == 'amount' and side == 'amount'):
                # two numbers both nearest the Amount column: the rightmost is the amount, the other is
                # a reference in the description ('Deposit ref 1,250.00   300.00   731.50')
                amt, mark, side = v, mk_, r
                t['_x1'], t['_x0'] = w.x1, w.x0
        if amt is None and bal is not None and len(ms) == 1:
            hdr_ok = cols_ and any(c[0] == 'balance' for c in cols_) and any(c[0] in ('debit', 'credit', 'amount') for c in cols_)
            t['_x1'], t['_x0'] = ms[0][0].x1, ms[0][0].x0
            if not (hdr_ok and ocr_pages and (t['page'] - 1) in ocr_pages):
                amt, mark, side, bal = bal, ms[0][1][1], 'amount', None
        t['_amt'], t['_mark'], t['_side'], t['balance'], t['_bmark'] = amt, mark, side, bal, bmark

    columns_owe = not prepaid and has_bal_col and _columns_owe(txs, opening)
    asked = True if columns_owe and not is_card else False if is_card or prepaid else _card_or_bank(txs, opening, closing if closing is not None or not txs else txs[-1].get('balance'), *title_lines, has_bal_col,
        any(re.search(r'\bcard\b', x, re.I) and not _NOT_CARD.search(x) for x in title_lines[1]) and re.search(r'\bnew\s+balance\b', fulltext, re.I) and any(re.match(r'\s*purchases?(\s*$|\b\D*(?!0?[.,]00\b)\d[\d,. ]*[.,]\d\d\b)', x, re.I) for x in heads))
    if asked is None and None not in (opening, closing) and not kind:
        # rows without a sign under 'Credits' and under 'Fees', and the balances agree with those headings: a bank account
        plain_ = [t for t in txs if t.get('_amt') and t['_mark'] is None]
        if {'+', '-'} <= {t['_section'] for t in plain_} and all(t['_section'] for t in plain_) and abs(opening + sum(t['_amt'] * (
                (1 if t['_section'] == '+' else -1) if t['_mark'] is None else -1 if t['_mark'] in ('-', 'DR') else 1) for t in txs if t.get('_amt')) - closing) < 0.006:
            asked = False
    # None: only the reader can tell. Until the answer comes ('card' or 'bank' in kind), read it the likelier way and claim nothing
    if (is_card or asked is not False) and any(t.get('balance') is not None for t in txs):
        bare, has_bal_col = not has_bal_col, True      # a table without column names can carry a running balance too
    else:
        bare = False
    owed = is_card and has_bal_col and txs and _money_owed(txs, opening, heads + [' '.join(w.t for w in l) for pl in page_lines for l, kind_ in _under_rows(pl) if kind_ == 'more' and TOTAL.match(' '.join(w.t for w in l))])
    if columns_owe:
        owed = True
    if bare and is_card and owed is False:
        has_bal_col = False     # nothing shows whose money that balance is: go by the signs, as for a table without one
    ask = asked is None or owed is None
    if ask:
        asked = kind == 'card' if kind else _likelier_card(txs, *title_lines)
    unsure = ask and not kind
    is_card = asked if ask else is_card or asked is True
    if is_card and not has_bal_col:         # 'Previous Balance 3,112.81 Dr' on a card is what is owed
        opening = abs(opening) if marks.get('open') == 'DR' and opening is not None else opening
        closing = abs(closing) if marks.get('close') == 'DR' and closing is not None else closing
    # '+45.10' under a card's purchases: what is owed goes up by it, and the printed balances say so
    plus_out = is_card and None not in (opening, closing) and min(opening, closing) >= 0 and 'CR' not in (marks.get('open'), marks.get('close')) \
        and not any(t['_mark'] == '+' and (_CARD_CREDIT.search(t['description']) or _PLAIN_PAY.match(t['description']) or _PAYS_CARD.search(t['description'])) for t in txs) and abs(opening + sum((-1 if t['_mark'] in ('-', 'CR') else 1) * (t['_amt'] or 0) for t in txs) - closing) < 0.006
    as_bank = turn_ask = below = False
    if is_card and not has_bal_col and (not asked or _owed_minus(txs, *(None if v is None else -abs(v) if marks.get(k) == '-' else v for v, k in ((opening, 'open'), (closing, 'close'))))):
        # a card's own signs: most print a payment with a minus, some a purchase. Never guess which without a row or a balance that shows it
        signed = [v for v, m in ((opening, marks.get('open')), (closing, marks.get('close'))) if v is not None and (v < 0 or m in ('-', 'CR', 'DR'))]
        way = _minus_is(txs, opening, closing, None not in (opening, closing) and not signed, bool(signed))
        # 'New Charges': 84.73 and -84.73 under one heading, a payment without a sign under another: the minus is a return
        under = [t for t in txs if t.get('_amt') and t['_side'] == 'amount']
        if None not in (opening, closing) and all(t.get('_section') for t in under) and {None, '-'} <= {t['_mark'] for t in under if t['_section'] == '-'} and all(t['_mark'] is None for t in under if t['_section'] == '+') \
                and len(under) == sum(1 for t in txs if t.get('_amt')) and abs(opening + sum(t['_amt'] * (-1 if t['_section'] == '+' or t['_mark'] == '-' else 1) for t in under) - closing) < 0.006:
            way = 'in'
        turn_ask = way is None
        if turn_ask:
            n_ = [t['_mark'] == '-' for t in txs if t.get('_amt') and t['_side'] == 'amount']
            way = turn or ('out' if sum(n_) * 2 > len(n_) else 'in')
        as_bank = way == 'out'
        # purchases with a minus and what is owed printed with one too ('New Balance -67.00')
        sum_ = sum((-1 if t['_side'] == 'debit' or t['_side'] == 'amount' and t['_mark'] == '-' else 1) * (t['_amt'] or 0) for t in txs)
        below = as_bank and None not in (opening, closing) and abs(opening - sum_ - closing) > 0.006 and abs(opening + sum_ - closing) < 0.006
        if way == 'in' and any(t['_mark'] == '+' for t in txs) and all(t['_mark'] for t in txs if t.get('_amt') and t['_side'] == 'amount') and (turn_ask or any(t['_mark'] == '-' for t in txs)):
            plus_out = True     # '+' and '-' side by side are opposites
    unsure = unsure or turn_ask and not turn
    # sign: explicit evidence first
    for t in txs:
        a, mark, side = t['_amt'], t['_mark'], t['_side']
        if a is None:
            t['amount'] = None; continue
        if side == 'debit':
            s = -1
        elif side == 'credit':
            s = 1
        elif as_bank and mark in ('-', '+', None):
            s = -1 if mark == '-' else 1
        elif asked and not (owed is None and mark is None):
            s = 1 if mark in ('-', 'CR') else -1
        elif ask and owed is not None and not has_bal_col and opening is not None and closing is not None:
            # a bank account: the balances add up with the signs as printed, so a heading such as 'Purchases' changes nothing
            s = -1 if mark in ('-', 'DR') or mark is None and any(t2['_mark'] == 'CR' for t2 in txs) else 1
        elif mark in ('-', 'DR'):
            s = -1 if not is_card or mark == 'DR' else 1
        elif mark in ('CR', '+'):
            s = -1 if mark == '+' and plus_out and side == 'amount' else 1
        elif t['_section']:
            s = 1 if t['_section'] == '+' else -1
        elif is_card:
            s = -1
            if has_bal_col and side == 'amount' and mark is None:
                s = 1 if _PAYS_CARD.search(t['description']) else -1
                t['_guess'] = t is txs[0]
        else:
            s = None
        t['_s'] = s
        t['amount'] = a if s is None else s * a
    # a card's running balance is money owed: turn it round, so that the arithmetic below reads like a bank account's
    owed = has_bal_col if asked else is_card and owed
    if unsure:
        txs[0]['note'] = (txs[0]['note'] + ' ' if txs[0].get('note') else '') + (_TURN_NOTE[as_bank] if turn_ask else "Read as a credit card statement. If it is a bank account, money in and money out are the wrong way round." if asked
            else "Read as a bank account. If it is a credit card statement, money in and money out are the wrong way round.")
    plain_card = is_card and not owed and not has_bal_col
    if plain_card and marks.get('open') == 'CR' and (opening or 0) > 0:
        opening = -opening          # 'Previous Balance 20.00CR': the card owes its holder
    if plain_card and marks.get('close') == 'CR' and (closing or 0) > 0:
        closing = -closing
    if owed:
        for t in txs:
            if t.get('balance') is not None:
                t['balance'] = t['balance'] if t.get('_bmark') == 'CR' else 0.0 - t['balance']
        opening = None if opening is None else opening if marks.get('open') == 'CR' else 0.0 - opening
        closing = None if closing is None else closing if marks.get('close') == 'CR' else 0.0 - closing
    if opening_eod and opening is not None and txs and txs[0].get('date') and \
            any(t.get('balance') is not None and abs(t['balance'] - opening) < 0.006 for t in txs if t.get('date') == txs[0]['date']):
        opening = None      # Lloyds' 'Balance on <first day>' is that day's closing balance: chain from the first row instead
    # online "print friendly" statements (Lloyds and others) list the newest transaction first: put them in date order
    newest_first = False
    ds_ = [t['date'] for t in txs if t.get('date')]
    # (with an opening balance printed too, the last row must be the one that starts from it and the first one end on the closing balance)
    ends_ = [t.get('balance') for t in txs[:1] + txs[-1:]]
    from_last = None not in ends_ and None not in (opening, closing) and len(txs) > 1 and abs(ends_[0] - closing) < 0.006 and abs(abs(ends_[1] - opening) - (txs[-1].get('_amt') or 0)) < 0.006
    if (opening is None or from_last) and len(ds_) >= (2 if from_last else 3) and ds_[0] > ds_[-1] and all(a >= b for a, b in zip(ds_, ds_[1:])):
        txs.reverse()
        newest_first = True
    # running balance: the bank's own arithmetic decides the sign when it is printed
    prev = opening
    for i, t in enumerate(txs):
        if t.get('amount') is None:
            if t.get('balance') is not None and prev is not None:
                t['amount'] = round(t['balance'] - prev, 2); t['_amt'] = abs(t['amount']); t['_x1'] = -1e9; t['_s'] = 1 if t['amount'] >= 0 else -1
                t['note'] = 'Amount unreadable on the scan; worked out from the printed balances.'
                if t['amount'] == 0:
                    t['_zero'] = True        # a balance line ("Ending balance on ..."), not a transaction
                prev = t['balance']
            continue
        b, a = t['balance'], t['_amt']
        if b is not None and prev is not None:
            plus, minus = abs(prev + a - b) < 0.006, abs(prev - a - b) < 0.006
            if plus != minus:
                t['amount'] = a if plus else -a
                t['_s'] = 1 if plus else -1; t['_chain'] = True
        if b is not None:
            prev = b
        elif prev is not None and t.get('_s') is not None:
            prev = round(prev + t['amount'], 2)
    if is_card and has_bal_col and opening is None and txs and txs[0].get('_s') and txs[0].get('_side') == 'amount':
        # no balance stands before a card's first row: its sign means what the same sign means on the rows the balances settled
        signed_ = [t for t in txs if t.get('_side') == 'amount' and t.get('_amt') and t.get('_mark') in (None, '+', '-')]
        says_ = {t['_s'] * (1 if t['_mark'] == '-' else -1) for t in signed_ if t.get('_chain')}
        paid_ = txs and txs[0]['_mark'] is None and (_PAYS_CARD.search(txs[0]['description']) or _PLAIN_PAY.match(txs[0]['description']) or txs[0].get('_section') == '+')
        if len(says_) == 1 and txs[0] in signed_ and not (paid_ and says_ == {1}) and any(t['_mark'] == '-' for t in signed_):
            txs[0]['_s'] = says_.pop() * (1 if txs[0]['_mark'] == '-' else -1)
            txs[0]['amount'] = txs[0]['_s'] * txs[0]['_amt']; txs[0]['_guess'] = False
    # a bank that keeps money in and money out in columns of their own, under a heading we could not read: where the
    # balances settled the other rows, the column settles this one
    signed_out = not is_card and any(t.get('_mark') == '-' and t.get('_side') == 'amount' for t in txs)
    for pg in {t['page'] for t in txs} if not signed_out else ():      # page by page: margins differ
        here = [t for t in txs if t['page'] == pg]
        placed = [t for t in here if t.get('_x0') is not None and t.get('_x1', -1) >= 0]
        # one left-aligned or centred column looks like two when the numbers differ in width
        if len(placed) < 2 or min(max(f(t) for t in placed) - min(f(t) for t in placed) for f in (lambda t: t['_x0'], lambda t: (t['_x0'] + t['_x1']) / 2)) < 8:
            continue
        edge = {k: [t['_x1'] for t in here if t.get('_chain') and t.get('_s') == k] for k in (1, -1)}
        if not edge[1] or not edge[-1]:
            continue
        far = min(abs(x - y) for x in edge[1] for y in edge[-1])
        for t in here:
            if t.get('_amt') is not None and t.get('_s') is None and t.get('_x1') is not None:
                near = {k: min(abs(x - t['_x1']) for x in edge[k]) for k in edge}
                k = min(near, key=near.get)
                if far > 15 and near[k] < 4:
                    t['_s'] = k; t['amount'] = k * t['_amt']
    # one Amount column where money out carries a minus sign: an unsigned amount there is money in
    for t in txs:
        if t.get('amount') is not None and t.get('_s') is None:
            if signed_out and t.get('_side') == 'amount' and t.get('_mark') is None and t['_amt'] is not None:
                t['amount'] = t['_amt']
            else:
                t['amount'] = -t['_amt'] if t['_amt'] is not None else None  # unsigned single column: assume money out
                t['_guess'] = True
                fee = re.search(r'\b(fee|charge)s?\b', t['description'], re.I)
                back = re.search(r'\b(reversal|reversed|refund|rebate|waived)\b', t['description'], re.I)
                if t['amount'] is not None and (fee and back or not fee and not re.search(r'\brevers|\breturn|\bbounced|\btax\b|\bpayments?\b', t['description'], re.I) and _MONEY_IN.search(t['description'])):
                    t['amount'] = t['_amt']      # 'DIRECT DEPOSIT', 'PAYROLL', 'FEE REVERSAL'
    guess = [t for t in txs if t.get('_guess') and t.get('amount') is not None]
    swap = False
    if guess and not is_card:
        # between two printed balances the unsigned rows must make up the difference: with one way to do that the signs
        # are settled, with several ways adding up proves nothing about them
        start, seg = opening, []
        several = bool(_account_sections(pages))        # two accounts read as one: their sum settles nothing
        for t in txs + [None]:
            if t is not None:
                seg.append(t)
                if t.get('balance') is None:
                    continue
            end = t['balance'] if t is not None else closing
            open_ = [u for u in seg if u.get('_guess') and u.get('_amt')]
            if start is not None and end is not None and open_ and all(u.get('amount') is not None for u in seg):
                gap = end - start - sum(u['amount'] for u in seg if not u.get('_guess'))
                n, plus = _ways([u['_amt'] for u in open_], gap)
                swap = swap or n > 1
                alike = plus in (0, (1 << len(open_)) - 1) and not has_bal_col
                # a misread amount can also leave one way that fits: then the words ('FEE') must not be overruled
                if n == 1 and (alike or len(open_) <= 6 and not several and not ocr_pages):
                    for k, u in enumerate(open_):
                        u['amount'] = u['_amt'] if plus >> k & 1 else -u['_amt']
            start, seg = end, []

    # reconcile
    first_guess = bool(opening is None and txs and txs[0].get('balance') is not None and txs[0].get('_guess'))
    if first_guess:
        # nothing printed says whether the first amount went in or out: don't work out an opening balance from a guess,
        # it would always 'add up'
        txs[0]['note'] = 'No opening balance is printed and the amount has no sign: check whether this is money in or out.'
    elif opening is None and txs and txs[0].get('balance') is not None and txs[0]['amount'] is not None:
        opening = round(txs[0]['balance'] - txs[0]['amount'], 2)
    prev = opening
    mism = 0
    for i, t in enumerate(txs):
        if t.get('balance') is not None and prev is not None and t['amount'] is not None \
                and abs(prev + t['amount'] - t['balance']) >= 0.006:
            a_ = '%.2f' % abs(t['amount'])
            want = round(t['balance'] - prev, 2)
            last_ = closing is not None and not any(u.get('balance') is not None for u in txs[i + 1:]) and abs(closing - t['balance']) > 0.006
            if not last_ and a_[0] == '5' and len(a_) > 4 and a_[1] != '.' and abs(float(a_[1:]) - abs(want)) < 0.006 and want != 0:
                # a '$' read as '5' or 'S' ('S700.00', '511,081.55' for $11,081.55): the running balance confirms it
                t['amount'] = want
                t['note'] = 'Amount corrected using the printed running balance (a $ sign was misread as 5).'
        if t.get('balance') is not None and prev is not None and t['amount'] is not None and ocr_pages \
                and (t['page'] - 1) in ocr_pages and abs(prev + t['amount'] - t['balance']) >= 0.006:
            want = round(t['balance'] - prev, 2)
            nxt = next((u for u in txs[i + 1:] if u.get('balance') is not None and u.get('amount') is not None), None)
            # the printed balance can be the misread number, or simply wrong: only trust it to fix the amount
            # when something else confirms it (the next row's balance chains on from it, or the printed closing balance, read from the text)
            later = [u for u in txs[i + 1:] if u.get('balance') is not None]
            confirmed = (nxt is not None and nxt is txs[i + 1] and abs(t['balance'] + nxt['amount'] - nxt['balance']) < 0.006) \
                or (not later and closing is not None and abs(closing - t['balance']) < 0.006)
            # one misread digit is an OCR slip; two digits off is as likely a missing or extra row
            if confirmed and _ocr_close(abs(want), abs(t['amount']), 1):
                t['amount'] = want if abs(want) > 0 else t['amount']
                t['note'] = 'Amount corrected from the scan using the printed running balance (please glance at it).'
            elif nxt is not None and abs(prev + t['amount'] + nxt['amount'] - nxt['balance']) < 0.006 and _ocr_close(prev + t['amount'], t['balance'], 1):
                t['balance'] = round(prev + t['amount'], 2)
                t['note'] = 'Balance corrected from the scan using the next row (please glance at it).'
        if t.get('balance') is not None and prev is not None and t['amount'] is not None:
            ok = abs(prev + t['amount'] - t['balance']) < 0.006
            t['balanceCheck'] = 'ok' if ok else 'mismatch'
            if not ok:
                mism += 1
            prev = t['balance']
        elif prev is None and t.get('balance') is not None:
            t['balanceCheck'] = None
            prev = t['balance']     # no opening balance read: check the chain from the first printed balance on
        else:
            t['balanceCheck'] = None
            if prev is not None and t['amount'] is not None:
                prev = round(prev + t['amount'], 2)
    if closing is None and has_bal_col and txs and txs[-1].get('balance') is not None:
        closing = txs[-1]['balance']
    total = round(sum(t['amount'] for t in txs if t['amount'] is not None), 2)
    reconciled = None
    held = round(sum(t['amount'] or 0 for t in txs if t.get('_held')), 2)
    if any(t.get('_held') for t in txs) and opening is not None and closing is not None:
        # does the printed closing balance count the pending rows? Then they belong to it; if not, it adds up without them
        flip = -1 if is_card and not has_bal_col and not below else 1
        if not held and all(t.get('_held') or t is txs[0] or not txs[i - 1].get('_held') for i, t in enumerate(txs)) and all(t.get('_open') is True for t in txs if t.get('_held')):
            pass        # a hold and its release under 'Pending authorizations', below all posted rows: they were not posted
        elif abs(opening + flip * total - closing) < 0.006:
            for t in txs:
                if t.pop('_held', None) and t.get('note') == _PEND_NOTE and held:
                    t['note'] = _PEND_IN
        elif abs(opening + flip * (total - held) - closing) < 0.006:
            total = round(total - held, 2)
        else:
            for t in txs:
                t.pop('_held', None)        # it adds up neither way: leave nothing out, the notes stay
    else:
        last = max([i for i, t in enumerate(txs) if not t.get('_held')], default=-1)
        for i, t in enumerate(txs):
            if t.get('_open') or i > last:
                t.pop('_held', None)        # no balances, and nothing says where the pending list ends: these may be posted rows
    if opening is not None and closing is not None:
        # a card statement's balance is money owed: purchases (negative here) raise it
        expect = opening - total if is_card and not has_bal_col and not below else opening + total     # (with a balance column it is already turned round)
        reconciled = abs(expect - closing) < 0.006 and mism == 0
        if not reconciled and not is_card and not ask and not prepaid and not has_bal_col and mism == 0 and total and abs(opening - total - closing) < 0.006 \
                and re.search(r'\bcard\b', ' '.join(all_tokens[:60]), re.I) and re.search(r'\bnew\s+balance\b', fulltext, re.I) \
                and any(re.match(r'\s*purchases?\b', ' '.join(w.t for w in l), re.I) for pl in page_lines for l in pl) \
                and not _BANK_WORDS.search(fulltext):
            is_card = reconciled = True     # 'Previous Balance' + purchases = 'New Balance': money owed on a card
        if not reconciled and not is_card and not ask and not has_bal_col and mism == 0 and total and opening >= 0 and closing >= 0 and abs(opening - total - closing) < 0.006 \
                and any(t['amount'] and t['amount'] > 0 and _PAID_CARD.search(t['description']) for t in txs) and not any(t.get('_guess') for t in txs) \
                and (_CARD_NAME.search(fulltext) or re.search(r'thank\s*you|\bcredit\s+(card|limit|line)\b|\b(remaining|available)\s+credit\b', fulltext, re.I)) and not _BANK_WORDS.search(fulltext):
            is_card = reconciled = True     # payments received lower the balance: it is what is owed
    elif mism:
        reconciled = False
    if unsure and reconciled:
        reconciled = None       # the rows add up either way round, so adding up proves nothing about the signs
    if swap and reconciled:
        reconciled = None
    if owed:
        for t in txs:
            if t.get('balance') is not None:
                t['balance'] = 0.0 - t['balance']
        opening = None if opening is None else 0.0 - opening
        closing = None if closing is None else 0.0 - closing
    minus = is_card and not has_bal_col and not below or owed
    out = []
    for t in txs:
        if t.get('_zero'):
            continue
        a = t['amount'] or 0.0 if t['amount'] is not None else None      # never '-0.0'
        out.append({'date': t['date'].isoformat() if t['date'] else None, 'description': t['description'], 'reference': t.get('reference'),
                    'amount': a, 'debit': round(-a, 2) if a is not None and a < 0 else None,
                    'credit': a if a is not None and a > 0 else None, 'balance': t.get('balance'),
                    'balanceCheck': t.get('balanceCheck'), 'page': t['page'], **({'note': t['note']} if t.get('note') else {}), **({'pending': True} if t.get('_held') else {}),
                    **({'dateAlso': t['_also'].isoformat()} if t.get('_also') and t['_also'] != t['date'] else {})})      # its second date: another statement may print only that one
    dates = [t['date'] for t in txs if t['date']]
    summary = {'transactions': len(out), 'openingBalance': opening, 'closingBalance': closing,
               'totalCredits': round(sum(t['credit'] or 0 for t in out if not t.get('pending')), 2),
               'totalDebits': round(sum(t['debit'] or 0 for t in out if not t.get('pending')), 2),
               'netChange': total if not any(t.get('pending') for t in out) else round(sum(t['amount'] or 0 for t in out if not t.get('pending')), 2), 'reconciled': reconciled, 'rowsFailingBalanceCheck': mism,
               'firstDate': min(dates).isoformat() if dates else None, 'lastDate': max(dates).isoformat() if dates else None,
               'statementType': 'credit card' if is_card else 'bank', 'numberFormat': style, 'dayFirstDates': dayfirst, **({'dateOrderOpen': True} if order_open else {})}
    if order_unsure and any(d[0] != d[1] for d in num_dates):
        summary['dateOrderUnsure'] = True
    if (first_guess or unsure or swap) and reconciled is None:
        summary['signUnsure'] = True    # rereading a scan can't settle this
    if ask:
        summary['cardOrBank'] = kind or 'ask'
    if turn_ask:
        summary['cardOrBank'] = 'signs' if turn else 'ask'
        summary['askAbout'] = 'signs'       # it is a card's: the question is what a minus means
    if newest_first:
        summary['newestFirst'] = True   # printed newest first; rows returned oldest first
    # printed totals ("Total deposits 1,234.56", "Total withdrawals ..."): a second check, and the only one
    # when a statement prints no balances at all
    tot_cr = [(seg, v) for seg, v in printed_totals if TOT_CR.search(seg) and not TOT_DB.search(seg)]
    tot_db = [(seg, v) for seg, v in printed_totals if TOT_DB.search(seg) and not TOT_CR.search(seg)]
    def full(kind):
        # a 'Subtotal' covers only some of the rows: use the totals, or all subtotals together
        sub = [v for seg, v in kind if re.match(r'^\s*sub-?\s?totals?\b', seg, re.I)]
        return [v for seg, v in kind if not re.match(r'^\s*sub-?\s?totals?\b', seg, re.I)] or ([round(sum(sub), 2)] if sub else [])
    if tot_cr or tot_db:
        db_all = full([(seg, v) for seg, v in printed_totals if TOT_DB_ALL.search(seg) and not TOT_CR.search(seg)])
        db_each = sum({seg: v for seg, v in printed_totals if (TOT_DB_ALL.search(seg) or TOT_DB.search(seg)) and not TOT_CR.search(seg)}.values())
        tot_cr, tot_db = full(tot_cr), full(tot_db)
        cr_ok = not tot_cr or any(abs(v - summary['totalCredits']) < 0.006 for v in tot_cr)
        db_ok = not tot_db or any(abs(v - summary['totalDebits']) < 0.006 for v in tot_db) \
            or abs(sum(db_all) - summary['totalDebits']) < 0.006 or abs(db_each - summary['totalDebits']) < 0.006  # e.g. withdrawals + checks printed separately
        summary['printedTotalsCheck'] = 'ok' if cr_ok and db_ok else 'mismatch'
        if guess and not is_card and not swap and reconciled is None and cr_ok and db_ok and tot_cr and tot_db:
            known = sum(t['amount'] for t in txs if t.get('amount') is not None and not t.get('_guess'))
            swap = _ways([t['_amt'] for t in guess], total - known)[0] > 1
            if swap:
                summary['signUnsure'] = True
        if reconciled is None and tot_cr and tot_db and mism == 0 and not swap and not unsure:
            if cr_ok and db_ok:
                reconciled = summary['reconciled'] = True
                summary.pop('signUnsure', None)
                summary['reconcileNote'] = 'Checked against the printed totals for money in and out.' if has_bal_col else 'No balances printed; checked against the printed totals instead.'
            elif len(tot_cr) == 1 and len(tot_db) == 1:
                reconciled = summary['reconciled'] = False
                summary['reconcileNote'] = 'The totals of the rows found differ from the totals the bank printed.'
    if reconciled is None:
        summary['reconcileNote'] = 'No opening balance is printed, so the first row could not be checked; the other rows follow the printed balances.' \
            if first_guess and not unsure else 'The statement does not show what a minus means on this card. ' + _TURN_NOTE[as_bank] \
            if unsure and turn_ask else 'The statement does not say whether it is a credit card or a bank account. ' + (
                'It was read as a credit card: purchases are money out, payments are money in.' if asked else 'It was read as a bank account.') + ' If that is wrong, money in and money out are swapped.' \
            if unsure else 'The rows add up, but the amounts have no signs and other combinations would add up too: check which is money in and which is money out.' \
            if swap else 'No opening/closing balance found to check against.'
    elif opening is not None and closing is not None:
        summary['difference'] = round((opening - total if minus else opening + total) - closing, 2)
    return {'transactions': out, 'summary': summary, '_ctx': (end_anchor, dayfirst)}


def words_from_pdf_page(page):
    return [Word(w[0], w[1], w[2], w[3], w[4]) for w in page.get_text('words')]


_CHECK_IMG = re.compile(r'^\s*(check|chk|chq)\s*(#|no\.?|number)\s*:\s*\d+\s+(amount\s*:?\s*)?\$?\s?[\d,]+\.\d{2}\s*$', re.I)
_DATE_TOK = r'(\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\d{4}-\d{2}-\d{2}|\d{1,2}\s+[A-Za-z]{3,9}\.?,?\s+\d{4}|[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{4})'
_PERIOD = re.compile(r'(statement|period|from|for)\b.*?' + _DATE_TOK + r'.*?\b(to|through|thru|until|bis|au)\b\W*' + _DATE_TOK, re.I)


def _period_starts(pages):
    """Pages where a new statement period begins: a period header ('Statement From 17/12/2025 To 16/01/2026')
    whose dates differ from the previous one. Page headers that repeat the same period are not new statements."""
    out, last = [], None
    for pi, p in enumerate(pages):
        for l in lines_of(p):
            m = _PERIOD.search(' '.join(w.t for w in l))
            if m:
                key = (m.group(2), m.group(4))
                if key != last:
                    out.append((pi, -1e9))
                    last = key
                break
    return out if len(out) >= 2 else []


def _is_row(l):
    """A line that starts with a date and holds an amount. 'March 1 - March 31, 2026' belongs to a heading."""
    return bool(_date_parts(l, 0)) and any(re.search(r'\d[.,]\d\d(?!\d)', w.t) for w in l)


def _head_above(pages, p, y):
    """The words between the last dated row and (page p, height y): the heading of the account that starts there."""
    head, named = [], False
    for l, kind in _under_rows(lines_of([w for w in pages[p] if w.y0 + 0.01 < y])) if p < len(pages) else []:
        text = ' '.join(w.t for w in l)
        # (a line with an amount under a dated row is a row too: 'CARD REFUND' / 'HARBOR BOOKS 23.55')
        if _is_row(l) or CLOSE_BAL.search(text) or kind == 'more' and not named and any(re.search(r'\d[.,]\d\d(?!\d)', w.t) for w in l):
            head, named = [], False
        else:
            head, named = head + l, named or kind == 'head' and bool(_ACCOUNT_TITLE.search(text))
    return head


_ACCOUNT_TITLE = re.compile(r'\b(account|acct|card|visa|master\s?card|amex|american\s+express|checking|chequing|savings|share|money\s+market)\b', re.I)


def _title_above(pages, p, y):
    """The ids of the words of that heading, from the line that names the account: they belong to the account that starts there."""
    ls = lines_of(_head_above(pages, p, y))
    more = {id(w) for l, kind in _under_rows(lines_of(pages[p])) if kind == 'more' for w in l} if p < len(pages) else ()
    first = next((i for i, l in enumerate(ls) if id(l[0]) not in more and _ACCOUNT_TITLE.search(' '.join(w.t for w in l)) and not any(re.search(r'\d[.,]\d\d(?!\d)', w.t) for w in l)), len(ls))
    return {id(w) for l in ls[first:] for w in l}


def _account_sections(pages, by_number=False):
    """(page, y) of each opening-balance line that starts a new account section (2nd and later),
    plus pages where a new statement period begins (several monthly statements in one PDF)."""
    starts = []
    for pi, p in enumerate(pages):
        above = None
        for l in lines_of(p):
            text = ' '.join(w.t for w in l)
            up, above = above, l
            if up and _date_parts(up, 0) and not _is_row(up) and l[0].x0 > up[0].x0 + 15:
                continue        # the second line of a row: 'PAID' / 'PREVIOUS STATEMENT BALANCE -15.34'
            if OPEN_BAL.search(text) and not SKIP_BAL.search(text) and (_SURE_LABEL.search(text) or not _label_rest(text)) and any(parse_money(_fix_ocr_num(w.t), 'us') or parse_money(w.t, 'eu') for w in l):
                y = min(w.y0 for w in l) - 0.5
                # a new statement's header (title, period, 'credit card' heading) sits above its opening balance:
                # when nothing above it on the page is a dated row, the section starts at the top of the page
                if not any(st[0] == pi for st in starts) and not any(
                        ll and min(w.y0 for w in ll) < y and _is_row(ll) for ll in lines_of(p)):
                    y = -1e9
                starts.append((pi, y))
    period = set(_period_starts(pages))
    # another account's number over its own table, with no opening balance printed
    last, rows, cand, left = None, False, None, 0
    electronic = by_number and any(_own_electronic(l) for p in pages for l in lines_of(p))
    for pi, p in enumerate(pages if by_number else []):
        for l in lines_of(p):
            if _date_parts(l, 0):
                rows, cand, left = True, None, l[0].x0
                continue
            y = min(w.y0 for w in l) - 0.5
            no = _own_electronic(l) if electronic else None if any(re.match(r'cards?\b', w.t, re.I) for w in l) else _account_no([l])      # a debit card's own list belongs to its account
            if no:
                if rows and last and no != last and l[0].x0 < left + 15:      # further right it is a payee's text
                    cand = (pi, y)
                last = no
            elif cand and any(cand < x <= (pi, y) for x in starts):
                cand = None
            elif cand and _header_roles(l):
                if not any(x < cand for x in starts):
                    starts.append((0, -1e9))
                starts.append(cand); cand = None
    starts = sorted(set(starts) | period)
    keep = []
    for st in starts:
        # a new period's header and the opening balance below it, with no dated row between, are one section
        if keep and keep[-1] in period and st not in period and keep[-1][0] == st[0] and not any(
                ll and keep[-1][1] < min(w.y0 for w in ll) < st[1] and _date_parts(ll, 0) for ll in lines_of(pages[st[0]])):
            continue
        keep.append(st)
    return keep[1:]


_WHOSE = ('accountEnding', 'accountCheck', 'currency')       # what tells one account from another


def _answer(kinds, no):
    """What the reader said about section `no` (0: the whole statement): 'card', 'bank' or None."""
    return kinds if isinstance(kinds, str) or not kinds else kinds.get(no) or kinds.get(str(no))


def _parse_accounts(pages, page_width=612, ocr_pages=(), kinds=None):
    """pages: list of lists of Word. Returns dict(transactions=[...], summary={...}).
    A statement holding several accounts (checking, savings, loan), each with its own opening and closing
    balance, is read section by section when reading it as one account does not reconcile."""
    res = _parse_core(pages, page_width, ocr_pages, kind=_answer(kinds, 0))
    ctx = res.pop('_ctx', None)
    cuts = _account_sections(pages)
    # cardholders on one card account have numbers of their own: they share its balance and stay together
    more = _account_sections(pages, True) if res['summary']['statementType'] != 'credit card' else cuts
    if more != cuts:
        two = _split_accounts(pages, more, res, ctx, True, page_width, ocr_pages, kinds)
        if two:
            return two
    # adding up as one account doesn't prove it is one: two accounts can follow on by chance, or print no totals to check
    got = cuts and _split_accounts(pages, cuts, res, ctx, res['summary'].get('reconciled') is not False, page_width, ocr_pages, kinds)
    if not got:
        _doubt_merged(res, pages)
    return got or res


_MERGED = 'Part of this file seems to hold a credit card and a bank account, read here as one. Check which amounts are money in and which are money out.'


def _doubt_merged(res, pages):
    if res['summary'].get('reconciled') and _card_beside_account(pages):
        res['summary'].update(reconciled=None, signUnsure=True, reconcileNote=_MERGED)


def _card_beside_account(pages):
    """Does one starting balance stand under a card's title and another under a bank account's? Read as one, the money of one of them is turned round."""
    kinds, block, left = set(), [], None
    for p in pages:
        for l in lines_of(p):
            text = ' '.join(w.t for w in l)
            if _date_parts(l, 0) and not re.match(r'(january|february|march|april|may|june|july|august|september|october|november|december)\b.*\b20\d\d\W*$', text, re.I):
                left, block = l[0].x0, []
            elif re.search(r'\b(opening|beginning|previous|prior|starting)\s+(statement\s+)?balance\b|\bbalance\s+(brought\s+)?forward\b', text, re.I) and re.search(r'\d[.,]\d\d\b', text):
                card = any((_CARD_NAME.search(x) or _says_card([x])) and not _NOT_CARD.search(x) for x in block)
                bank = any(_OWN_MONEY.search(x) or _BANK_ACCOUNT.search(x) or re.search(r'\bchecking\b|\bsavings\b|\bmoney\s+market\b|\bshare\b|\bonline\s+banking\b|^\W*statement\s+of\s+account\b', x, re.I) for x in block)
                bank = bank or not card and bool(block) and bool(re.search(r'\bbeginning\s+balance', text, re.I))
                if card != bank:
                    kinds.add('card' if card else 'bank')
            elif (left is None or l[0].x0 < left + 15) and not re.search(r'\d[.,]\d\d\b', text) and len(l) <= 8:
                block.append(text)
    return len(kinds) > 1


def _title(pages):
    """The first line of the statement's text, without numbers: 'visa card ending'. A bank prints the same one over every month of an account."""
    for p in pages:
        for l in lines_of(p):
            text = ' '.join(w.t for w in l)
            if _is_row(l) or OPEN_BAL.search(text):
                return None
            words = re.findall(r'[^\W\d_]{2,}', _HEAD_DATES.sub(' ', text).lower())
            if words and not FOOTER.match(text) and not _header_roles(l):
                return ' '.join(words)
    return None


def _bank_name(pages):
    """'north fen credit union': the first short line above the rows that names a bank."""
    for p in pages[:1]:
        for l in lines_of(p):
            text = ' '.join(w.t for w in l)
            if _is_row(l) or OPEN_BAL.search(text):
                return None
            if len(l) <= 8 and re.search(r'\b(bank|bancorp|credit\s+union|fcu|building\s+society|savings\s+(?:&|and)\s+loan|trust\s+company)\b', text, re.I) and not re.search(r'\b(account|statement|routing|sort|code|number|call|visit|write|your|member|to|from)\b', text, re.I):
                return ' '.join(re.findall(r'[^\W\d_]{2,}', text.lower()))
    return None


def _bank_no(pages):
    """The routing number, sort code or BSB printed above the rows, beside its label or under it: two banks never share one."""
    # A six-digit sort code can be followed by a numeric account in the next column.
    # ('02-10-00-021' and '12 34 56 789' are one longer number, never a sort code with something behind it)
    code = r'([A-Z]{4}0\w{6}|\d\d(?:[ ·–-]\d\d){2}[ ·–-]\d{1,3}(?!\d)|\d\d[ ·–-]\d\d[ ·–-]\d\d|\d{3}[ -]\d{3}[ -]\d{3}(?!\d)|\d{3}[ -]\d{3}(?!\d)|\d[\d-]{3,14}\d)(?![\w.,/]|[·–-]\d)'
    for p in pages[:2]:
        ls = lines_of(p)
        for li, l in enumerate(ls):
            if _is_row(l):
                return None
            t = ' '.join(w.t for w in l)
            m = re.search(r'\b(?:routing|(?:branch\s+)?transit|aba|sort\s*code|bsb|ifsc|branch\s+(?:no\b\.?|number|code|id|#))(?!\w)(?:\s*(?:number|no\b\.?|code|#))?\W*' + code, t, re.I)
            if m:
                return re.sub(r'\W', '', m[1]).upper()
            at = next((w for w in l if re.match(r'\W*(routing|transit|aba|sort|bsb|ifsc|branch)\b', w.t, re.I)), None)
            if at and li + 1 < len(ls) and not _is_row(ls[li + 1]) and re.search(r'\b(routing|transit|aba|sort\s*code|bsb|ifsc|branch\s+(no|number|code|id|transit))\b', t, re.I):
                under = [w for w in ls[li + 1] if w.x1 > at.x0 - 6 and w.x0 < at.x1 + 60]
                m = re.match(r'\W*' + code, ' '.join(w.t for w in under), re.I)
                if m:
                    return re.sub(r'\W', '', m[1]).upper()
    return None


def _open_label(pages):
    """The word the statement uses for the balance it starts from ('previous', 'opening'): one bank uses one word on all its pages."""
    for p in pages:
        for l in lines_of(p):
            m = re.search(r'\b(opening|beginning|previous|prior|starting)\s+(statement\s+)?balance|\bbalance\s+(brought\s+)?(forward)', ' '.join(w.t for w in l), re.I)
            if m:
                return (m.group(1) or m.group(4)).lower()
    return None


def _split_accounts(pages, cuts, res, ctx, same_rows, page_width, ocr_pages, kinds=None):
    """The statement read section by section, or None when that is no better than res, the reading as one account.
    same_rows: take it only when the sections name different accounts or currencies and hold the same rows as res."""
    bounds = [(0, -1e9)] + cuts + [(len(pages), -1e9)]
    hm = _hdr_minus(' '.join(w.t for p in pages for w in p))
    secs = []
    unread = 0
    for no, ((p0, y0), (p1, y1)) in enumerate(zip(bounds, bounds[1:]), 1):
        sp, mine, theirs = [], _title_above(pages, p0, y0), _title_above(pages, p1, y1)
        for pi, p in enumerate(pages):
            sp.append([w for w in p if id(w) in mine or id(w) not in theirs and (p0, y0) <= (pi, w.y0 + 0.01) < (p1, y1)])
        said = _answer(kinds, no)
        r = _parse_core(sp, page_width, ocr_pages, ctx, hm, said)
        if r['summary'].get('cardOrBank') == 'ask' and re.fullmatch(r'\W*(\w+\s+){0,3}(checking|savings|current\s+account|chequing)(\s+(account|summary|details?|activity|transactions))*\W*', ' '.join(w.t for w in (lines_of(_head_above(pages, p0, y0)) or [[]])[-1]), re.I):
            r = _parse_core(sp, page_width, ocr_pages, ctx, hm, 'bank')      # 'Savings' stands above this account's opening balance
            r['summary'].pop('cardOrBank', None)
        _doubt_merged(r, sp)
        r['summary']['section'] = no
        r.pop('_ctx', None)
        if r['transactions'] or r['summary'].get('reconciled'):
            # the account's own heading may stand just above its opening balance, and the next account's just before the end
            head, nxt = _head_above(pages, p0, y0), {id(w) for w in _head_above(pages, p1, y1)}
            own = [head] + [[w for w in p if id(w) not in nxt] for p in sp]
            own = [p for p in own if p]
            top = _own_head(own)
            r['summary'].update(label=_open_label(own), title=_title(own), accountName=_account_name(top), accountWords=_account_words(top), accountKind=_account_kind(top), accountEnding=_account_no(top), accountCheck=_account_no(top, True), currency=_currency(own))
            secs.append(r)
        elif any(sp):
            unread += 1
    if len(secs) < 2 or not any(r['transactions'] for r in secs):
        return None
    # (a section that waits for the reader's answer adds up either way round)
    ok_split = sum(1 for r in secs if r['summary'].get('reconciled') or r['summary'].get('cardOrBank') == 'ask' and None not in (r['summary']['openingBalance'], r['summary']['closingBalance']))
    if same_rows or not ok_split:
        # split it only when the sections name different accounts or currencies and no row changes
        apart = any(len({r['summary'].get(k) for r in secs} - {None}) > 1 for k in _WHOSE)
        named = [r['summary'].get('accountName') for r in secs]
        apart = apart or any(_names_differ(a, b) for a in named for b in named)
        # a card's 'Previous Balance' and an account's 'Opening Balance' in one file: they are two, even when one starts on the balance the other ends on
        apart = apart or (kinds or any(r['summary'].get('cardOrBank') == 'ask' for r in secs) or len({r['summary']['statementType'] for r in secs}) > 1) and all(r['transactions'] for r in secs) and max(len({r['summary'][k] for r in secs} - {None}) for k in ('label', 'title')) > 1
        # (each may print its own date format: 'DD/MM/YYYY' above one table and 'MM/DD/YYYY' above the other)
        rows = [(t['description'], abs(t['amount'] or 0)) for t in res['transactions']]
        if not apart or rows != [(t['description'], abs(t['amount'] or 0)) for r in secs for t in r['transactions']]:
            return None
        k = 0
        for r in secs:
            n = len(r['transactions'])
            if not r['summary'].get('reconciled') and not r['summary'].get('cardOrBank'):
                # nothing in this section settles its signs: the whole statement showed more rows to judge them by
                r['transactions'] = res['transactions'][k:k + n]
                got = [t['amount'] or 0 for t in r['transactions'] if not t.get('pending')]
                r['summary'].update(totalCredits=round(sum(a for a in got if a > 0), 2), totalDebits=round(-sum(a for a in got if a < 0), 2), netChange=round(sum(got), 2))
            k += n
    txs, accts = [], []
    for k, r in enumerate(secs, 1):
        for t in r['transactions']:
            txs.append({**t, 'account': k})
        accts.append({'account': k, **{key: r['summary'].get(key) for key in (
            'transactions', 'openingBalance', 'closingBalance', 'totalCredits', 'totalDebits', 'netChange', 'reconciled',
            'rowsFailingBalanceCheck', 'difference', 'firstDate', 'lastDate', 'statementType', 'currency', 'accountEnding', 'accountCheck', 'accountName', 'accountWords', 'accountKind', 'cardOrBank', 'askAbout', 'section', 'label', 'title') if key in r['summary']}})
    sm = dict(secs[0]['summary'])
    dates = [t['date'] for t in txs if t['date']]
    # sections one after another in time are monthly statements bundled in one PDF; overlapping ones are accounts
    rng = [(a['firstDate'], a['lastDate']) for a in accts if a['firstDate'] and a['lastDate']]
    srt = sorted(rng)
    # (two shares of a credit union can follow on in time as well: months of one account start on the balance the month before ended on)
    byday = sorted((a for a in accts if a['firstDate'] and a['lastDate']), key=lambda a: a['firstDate'])
    of = {m.group().lower() for a in accts for m in re.finditer(r'\b(che(cking|quing)|savings|current|money\s+market|deposit)\b', a.get('title') or '', re.I)}      # 'everyday checking' above one, 'reserve savings' above the other
    chain = all(a.get('closingBalance') is not None and b.get('openingBalance') is not None and abs(a['closingBalance'] - b['openingBalance']) < 0.006 for a, b in zip(byday, byday[1:]))
    kind = 'periods' if len(rng) == len(accts) and chain and all(r1[0] > r0[1] for r0, r1 in zip(srt, srt[1:])) \
        and not any(len({a.get(k) for a in accts} - {None}) > 1 for k in _WHOSE) and len(of) < 2 and not any(_names_differ(a.get('accountName'), b.get('accountName')) for a in accts for b in accts) else 'accounts'
    sm.update({'transactions': len(txs), 'openingBalance': None, 'closingBalance': None,
               'totalCredits': round(sum(a['totalCredits'] for a in accts), 2), 'totalDebits': round(sum(a['totalDebits'] for a in accts), 2),
               'netChange': round(sum(a['netChange'] for a in accts), 2),
               'reconciled': all(a['reconciled'] for a in accts) if all(a['reconciled'] is not None for a in accts) else (False if any(a['reconciled'] is False for a in accts) else None),
               'rowsFailingBalanceCheck': sum(a['rowsFailingBalanceCheck'] or 0 for a in accts),
               'firstDate': min(dates) if dates else None, 'lastDate': max(dates) if dates else None,
               'accounts': accts, 'sectionKind': kind,
               'reconcileNote': (f'{len(accts)} statement periods in this file, each checked against its own opening and closing balance.' if kind == 'periods'
                                 else f'{len(accts)} accounts on this statement, each checked against its own opening and closing balance.')
               + (f' {unread} other section(s) (for example a loan with principal and interest columns) were not read.' if unread else '')})
    asks = [a['cardOrBank'] for a in accts if a.get('cardOrBank')]
    for a in accts:
        if not a.get('cardOrBank'):
            a.pop('section', None)
    for key in ('section', 'cardOrBank', 'askAbout', 'signUnsure', 'label', 'title'):
        sm.pop(key, None)
    if asks:
        sm['cardOrBank'] = 'ask' if 'ask' in asks else asks[0]
    if 'ask' in asks or any(r['summary'].get('signUnsure') for r in secs) and sm['reconciled'] is None:
        sm['signUnsure'] = True
    if any(r['summary'].get('reconcileNote') == _MERGED for r in secs):
        sm['reconcileNote'] = _MERGED
    if 'ask' in asks:
        sm['reconcileNote'] = 'At least one part of this statement does not say ' + ('what a minus means on the card' if all(a.get('askAbout') for a in accts if a.get('cardOrBank') == 'ask') else 'whether it is a credit card or a bank account') + ', so its money in and money out may be swapped.'
    sm.pop('accountEnding', None); sm.pop('accountCheck', None); sm.pop('accountName', None); sm.pop('accountWords', None); sm.pop('accountKind', None); sm.pop('currency', None); sm.pop('difference', None); sm.pop('printedTotalsCheck', None)
    return {'transactions': txs, 'summary': sm}


def _flag_odd_dates(txs):
    """A date far from both neighbours (which agree with each other) is likely misread, e.g. 03/17 read as 08/17 on a scan.
    The balance check can't see dates, so mark the row for a glance."""
    import datetime as _dt
    D = [(_dt.date.fromisoformat(t['date']) if t.get('date') else None) for t in txs]
    n = 0
    for i in range(len(txs)):
        if D[i] is None:
            continue
        nb = [D[j] for j in (i - 1, i + 1) if 0 <= j < len(txs) and D[j] is not None and txs[j].get('account') == txs[i].get('account')]
        if not nb:
            continue
        if len(nb) == 2 and abs((nb[0] - nb[1]).days) > 45:
            continue
        if all(abs((D[i] - d).days) > 45 for d in nb):
            note = 'Date is far from the rows around it; check it against the statement.'
            txs[i]['note'] = (txs[i]['note'] + ' ' + note) if txs[i].get('note') else note
            n += 1
    return n


_CUR_CODES = ('USD', 'GBP', 'EUR', 'INR', 'CAD', 'AUD', 'NZD', 'CHF', 'ZAR', 'SGD', 'HKD', 'IEP')
_CUR_MORE = set('AED ARS BDT BGN BHD BRL CLP CNY COP CRC CZK DKK DOP EGP FJD GEL GHS HRK HUF IDR ILS ISK JMD JOD JPY KES KRW KWD KZT LBP LKR MAD MOP MUR MXN MYR NGN NOK NPR OMR PEN PGK PHP PKR PLN PYG QAR RON RSD RUB RWF SAR SEK THB TND TRY TTD TWD TZS UAH UGX UYU VND XAF XCD XOF XPF ZMW'.split())      # only where the account names them
_CUR_SYMS = {'£': 'GBP', '€': 'EUR', '₹': 'INR'}


_DOLLARS = {'us': 'USD', 'american': 'USD', 'canadian': 'CAD', 'australian': 'AUD', 'newzealand': 'NZD', 'singapore': 'SGD', 'hongkong': 'HKD'}
_FOREIGN = re.compile(r'\b(original|foreign|local|transaction|purchase|merchant)\s+(currency|amount)\b|\bexch(ange|g)?\.?\s*rate\b|\brate:?\s*\d|[x×@]\s*\d+[.,]\d{4,}', re.I)


_MONEY_NAMES = (('us dollar', 'USD'), ('american dollar', 'USD'), ('united states dollar', 'USD'), ('canadian dollar', 'CAD'), ('australian dollar', 'AUD'), ('new zealand dollar', 'NZD'), ('singapore dollar', 'SGD'), ('hong kong dollar', 'HKD'), ('euro', 'EUR'), ('sterling', 'GBP'), ('british pound', 'GBP'), ('uk pound', 'GBP'), ('swiss franc', 'CHF'),
                ('indian rupee', 'INR'), ('pakistani rupee', 'PKR'), ('sri lankan rupee', 'LKR'), ('nepalese rupee', 'NPR'), ('yen', 'JPY'), ('yuan', 'CNY'), ('renminbi', 'CNY'), ('zloty', 'PLN'), ('mexican peso', 'MXN'), ('philippine peso', 'PHP'), ('south african rand', 'ZAR'), ('uae dirham', 'AED'), ('danish kron', 'DKK'), ('norwegian kron', 'NOK'), ('swedish kron', 'SEK'), ('czech koruna', 'CZK'), ('forint', 'HUF'), ('turkish lira', 'TRY'), ('baht', 'THB'), ('ringgit', 'MYR'))


def _money_name(t):
    """'PLN', 'U.S. Dollars', 'USD - US Dollar' -> its code, or None."""
    t = t.strip(' .:()-–')
    codes = {c for c in re.findall(r'\b[A-Z]{3}\b', t) if c in _CUR_CODES or c in _CUR_MORE}
    low = re.sub(r'\s+', ' ', t.lower().replace('u.s.', 'us').replace('.', ''))
    names = {c for k, c in _MONEY_NAMES if k in low} or {_CUR_SYMS[x] for x in t if x in _CUR_SYMS}
    got = codes or names
    return next(iter(got)) if len(got) == 1 and len(t.split()) <= 6 else None


_GLUED = {'US$': 'USD', 'CA$': 'CAD', 'C$': 'CAD', 'AU$': 'AUD', 'A$': 'AUD', 'NZ$': 'NZD', 'S$': 'SGD', 'HK$': 'HKD', 'R$': 'BRL', '£': 'GBP', '€': 'EUR', '₹': 'INR', '¥': 'JPY', 'zł': 'PLN'}


def _head_money(pages):
    """Every currency that the lines outside the rows name: as a code, a sign or in words. A rate or a foreign amount doesn't count."""
    got = set()
    for ws in pages:
        for l, kind in _under_rows(lines_of(ws)):
            t = ' '.join(w.t for w in l)
            t = re.sub(r'\b(?:foreign|multi)\W*(?:currency|exchange)\s+(?=(?:\w+\s+){0,2}(?:account|acct|a/c|deposit|current|savings))', '', t, flags=re.I)       # 'US$ Foreign Currency Deposit Account'
            if kind != 'head' or _FOREIGN.search(t) or re.search(r'\b(ltd|limited|inc|llc|plc|gmbh|corp|co|holder|customer|client|name)\b', t, re.I) or re.search(r'\b(foreign|exchange|convert\w*|conversion|fees?|charges?|payments?|purchases?|transfers?|withdrawals?|limit|insur\w*|protect\w*|guarantee\w*|compensat\w*)\b', t, re.I):
                continue
            got |= {c for c in re.findall(r'(?<![A-Za-z])([A-Z]{3})(?![A-Za-z])', t) if c in _CUR_CODES or c in _CUR_MORE}
            got |= {c for k, c in _GLUED.items() if re.search(r'(?<![A-Za-z])' + re.escape(k) + r'(?![A-Za-z])', t)}
            low = re.sub(r'\s+', ' ', t.lower().replace('u.s.', 'us').replace('.', ''))
            own = re.search(r'\b(account|acct|a/c|currency|ccy|denominat\w*|held|figures|values?|amounts?|statement|balances?|deposit|savings|checking)\b', low) or not re.sub('|'.join(k + r'\w*' for k, _ in _MONEY_NAMES) + r'|\W|\b(in|uk|british)\b', '', low)
            got |= {c for k, c in _MONEY_NAMES if own and re.search(r'\b' + k + (r'\w*' if k.endswith('kron') else r's?\b'), low)}
    return got


def _money_label(pages):
    """The currency under or beside a label 'Account Currency', and one that ends the account's title: 'Current Account - PKR'. The code, or None."""
    got = set()
    for ws in pages:
        ls = _under_rows(lines_of(ws))
        for i, (l, kind) in enumerate(ls):
            if kind != 'head' or _date_parts(l, 0):
                continue
            line = ' '.join(w.t for w in l)
            m = re.search(r'(?:\b(?:account|acct|a/c|statement|chequing|checking|savings|current|card)\b[^()\d]*?)\s*[-–:/|,]\s*([A-Z]{3})\W*$', line)
            if (m or (m := re.search(r'(?i:\b(?:account|acct|a/c|statement|chequing|checking|savings|current)\b).{0,40}?[-–:/|,]\s*([A-Z]{3})\W*$', line))) and len(l) <= 9 and (m[1] in _CUR_CODES or m[1] in _CUR_MORE) and not re.search(r'\b(payment|transfer|fee|charge|purchase|original|foreign|local|rate|exchange)\b|\d[.,]\d\d\b', line, re.I):
                got.add(m[1])
            k = next((k for k, w in enumerate(l) if re.match(r'currency\W*$', w.t, re.I)), None)
            if k is None or re.search(r'\b(foreign|original|local|transaction|purchase|merchant|multi)\b', line, re.I):
                continue
            a = k - 1 if k and re.match(r'(account|acct|a/c|statement|base|home|card)$', l[k - 1].t, re.I) else k
            if k == a and k and not re.search(r'[:|]$', l[k - 1].t) and l[k].x0 - l[k - 1].x1 < 1.5 * (l[k].y1 - l[k].y0):
                continue
            beside = ' '.join(w.t for w in l[k + 1:])
            if beside and (l[k + 1].x0 - l[k].x1 < 60 or not re.search(r'[^\W\d_]{3}', beside)):
                c = _money_name(' '.join(w.t for n, w in enumerate(l[k + 1:]) if n < 4 and (not n or w.x0 - l[k + n].x1 < 1.5 * (w.y1 - w.y0))))
                if c:
                    got.add(c)
                    continue
            if i + 1 < len(ls) and ls[i + 1][0][0].y0 - l[0].y0 < 40:
                below = [w for w in ls[i + 1][0] if w.x1 > l[a].x0 - 4 and w.x0 < l[k].x1 + 40]
                c = _money_name(' '.join(w.t for w in below))
                if c:
                    got.add(c)
    return next(iter(got)) if len(got) == 1 else None


# code: the ways to write it, without dots, plurals or a space in front of the sign
_MONIES = {c: set(x.split('|')) for c, x in {
    'USD': 'us$|usd$|us dollar|american dollar|united states dollar|u s dollar|dollar us|usa dollar', 'CAD': 'ca$|c$|cad$|cdn$|can$|canadian dollar|canadian$|cdn dollar', 'AUD': 'au$|a$|aud$|australian dollar|aus dollar|aust$|australian$', 'NZD': 'nz$|nzd$|new zealand dollar|nz dollar|new zealand$', 'SGD': 's$|sg$|sgd$|singapore dollar|singaporean dollar|singapore$', 'HKD': 'hk$|hkd$|hong kong dollar|hong kong$|hk dollar',
    'GBP': '£|sterling|pound sterling|british pound|uk pound|great british pound|gb pound|£ sterling|stg', 'EUR': '€|euro', 'INR': '₹|indian rupee', 'JPY': 'japanese yen|yen|jp¥', 'CNY': 'rmb|renminbi|yuan|chinese yuan|yuan renminbi|chinese renminbi|chinese yuan renminbi|cn¥', 'BRL': 'r$|brazilian real|brazilian reai|reai', 'TWD': 'nt$|taiwan dollar|new taiwan dollar|taiwanese dollar', 'KRW': '₩|korean won|south korean won|won',
    'AED': 'dh|uae dirham|emirati dirham|aed dirham', 'SAR': 'saudi riyal|saudi rial|sr', 'QAR': 'qatari riyal|qatari rial|qr', 'OMR': 'omani rial', 'KWD': 'kuwaiti dinar|kd', 'BHD': 'bahraini dinar|bd', 'JOD': 'jordanian dinar|jd', 'IQD': 'iraqi dinar', 'TND': 'tunisian dinar', 'RSD': 'serbian dinar', 'DZD': 'algerian dinar', 'MAD': 'moroccan dirham', 'TRY': '₺|turkish lira|tl', 'ILS': '₪|israeli shekel|new israeli shekel|israeli new shekel|shekel|ni', 'EGP': 'egyptian pound|e£|le', 'LBP': 'lebanese pound|lebanese lira', 'SYP': 'syrian pound',
    'THB': '฿|thai baht|baht', 'PHP': '₱|philippine peso|filipino peso', 'IDR': 'indonesian rupiah|rupiah|rp', 'MYR': 'rm|malaysian ringgit|ringgit', 'VND': '₫|vietnamese dong|dong|vietnam dong', 'PKR': 'pakistani rupee|pakistan rupee', 'LKR': 'sri lankan rupee|sri lanka rupee', 'NPR': 'nepalese rupee|nepali rupee', 'BDT': '৳|bangladeshi taka|taka', 'MUR': 'mauritian rupee|mauritius rupee', 'MMK': 'myanmar kyat|kyat', 'KHR': 'cambodian riel|riel', 'LAK': 'lao kip|kip', 'MOP': 'mop$|macau pataca|macanese pataca|pataca', 'MVR': 'maldivian rufiyaa|rufiyaa',
    'NGN': '₦|nigerian naira|naira', 'KES': 'ksh|kenyan shilling|kenya shilling', 'GHS': 'gh₵|₵|ghana cedi|ghanaian cedi|cedi|gh¢', 'TZS': 'tanzanian shilling|tsh', 'UGX': 'ugandan shilling|uganda shilling|ush', 'ZAR': 'south african rand|rand|sa rand', 'ZMW': 'zambian kwacha', 'MWK': 'malawian kwacha', 'BWP': 'botswana pula|pula', 'NAD': 'namibian dollar|namibia dollar|n$', 'ETB': 'ethiopian birr|birr', 'RWF': 'rwandan franc', 'XOF': 'west african cfa franc|cfa franc bceao', 'XAF': 'central african cfa franc|cfa franc beac', 'MZN': 'mozambican metical', 'AOA': 'angolan kwanza', 'ZWL': 'zimbabwean dollar', 'SCR': 'seychelles rupee',
    'CHF': 'swiss franc|sfr', 'SEK': 'swedish krona|swedish kronor|swedish krone', 'NOK': 'norwegian krone|norwegian kroner|norwegian krona', 'DKK': 'danish krone|danish kroner|danish krona', 'ISK': 'icelandic krona|icelandic krone|icelandic kronur', 'CZK': 'kč|czech koruna|czech crown', 'PLN': 'zł|polish zloty|polish złoty|zloty|złoty', 'HUF': 'ft|hungarian forint|forint', 'RON': 'romanian leu|romanian lei|lei', 'BGN': 'лв|bulgarian lev', 'HRK': 'croatian kuna', 'RUB': '₽|russian ruble|russian rouble|rouble|ruble', 'UAH': '₴|ukrainian hryvnia|hryvnia', 'GEL': '₾|georgian lari|lari', 'AMD': 'armenian dram', 'AZN': '₼|azerbaijani manat', 'KZT': '₸|kazakhstani tenge|tenge', 'UZS': 'uzbek som', 'ALL': 'albanian lek', 'MKD': 'macedonian denar', 'MDL': 'moldovan leu', 'BYN': 'belarusian ruble', 'BAM': 'bosnian mark|convertible mark',
    'MXN': 'mex$|mx$|mexican peso|mxn$', 'ARS': 'ar$|argentine peso|argentinian peso', 'CLP': 'clp$|chilean peso', 'COP': 'col$|cop$|colombian peso', 'UYU': 'uruguayan peso|$u', 'PEN': 's/|peruvian sol|peruvian nuevo sol|nuevo sol', 'DOP': 'rd$|dominican peso', 'CRC': '₡|costa rican colon|costa rican colón', 'GTQ': 'guatemalan quetzal|quetzal', 'HNL': 'honduran lempira|lempira', 'NIO': 'c$ nicaragua|nicaraguan cordoba', 'BOB': 'boliviano|bolivian boliviano', 'PYG': '₲|paraguayan guarani|guarani', 'VES': 'venezuelan bolivar|bolivar', 'CUP': 'cuban peso', 'JMD': 'j$|ja$|jamaican dollar|jamaica dollar', 'TTD': 'tt$|trinidad and tobago dollar|trinidad dollar|trinidad & tobago dollar', 'BBD': 'bd$|bds$|barbados dollar|barbadian dollar', 'BSD': 'b$|bahamian dollar|bahamas dollar', 'BZD': 'bz$|belize dollar', 'BMD': 'bermudian dollar|bermuda dollar', 'KYD': 'ci$|cayman islands dollar|cayman dollar', 'GYD': 'gy$|guyanese dollar|guyana dollar', 'XCD': 'ec$|east caribbean dollar|eastern caribbean dollar', 'AWG': 'aruban florin|aruban guilder', 'HTG': 'haitian gourde',
    'FJD': 'fj$|fijian dollar|fiji dollar', 'PGK': 'papua new guinean kina|kina', 'WST': 'samoan tala', 'TOP': "tongan pa'anga", 'SBD': 'solomon islands dollar', 'VUV': 'vanuatu vatu|vatu', 'XPF': 'cfp franc|pacific franc', 'BND': 'brunei dollar'}.items()}
# said without a country these are the money of several: only what else the page shows can tell
_FAMILY = {'$': 'USD CAD AUD NZD SGD HKD', 'dollar': 'USD CAD AUD NZD SGD HKD', 'pound': 'GBP', 'rupee': 'INR', 'r': 'ZAR INR', '¥': 'JPY CNY', 'gb': 'GBP', 'franc': 'CHF'}


def _phrase_money(x):
    """What a statement calls its money -> the code, a set of the ones it can be, '' when it names none ('the account currency'), or None for one that we don't know."""
    x = re.sub(r'\([^()]*\)', lambda m: ' ' + m[0][1:-1] + ' ', x).strip(' .:;,()[]-–—*"\'')
    if not x:
        return ''
    code = {c for c in re.findall(r'(?<![A-Za-z])[A-Z]{3}(?![A-Za-z])', x) if c in _CUR_CODES or c in _CUR_MORE or c in _MONIES}
    low = re.sub(r'\s+', ' ', re.sub(r'(?<=\w)s\b', '', re.sub(r'(?<=[a-z])\s+(?=\$)', '', x.lower().replace('.', '').replace(' -', ' ')))).strip()
    named = {c for c, all_ in _MONIES.items() if low in all_ or re.sub(r'\s*[(/–-]\s*|\)', ' ', low).strip() in all_ or low.replace(' ', '') in all_}
    if len(code | named) == 1:
        return next(iter(code | named))
    if len(code) > 1:
        return None
    if not named:
        # 'canadian dollar account', 'thai baht only': the name with a word more
        named = {c for c, all_ in _MONIES.items() for k in all_ if len(k) > 4 and re.search(r'(?<![\w])' + re.escape(k) + r'(?![\w$])', low)}
        if len(named) == 1 and len(low.split()) < 7:
            return next(iter(named))
    if named:
        return None
    if low in _FAMILY:
        return set(_FAMILY[low].split())
    if len(low.split()) > 4 or re.search(r'\d|\b(currency|currencie|account|local|own|thi|the|your|full|date|order|detail|total|whole|cent|pence|thousand|million|it|which|both|out|in|page|section|table|bracket|parenthese|debit|credit|minu|above|below|unles|month|year)\b', low):
        return ''
    return None


def _declared(pages):
    """The money that the statement itself says its amounts are in: 'All amounts in RMB', 'Currency: Brazilian Real', 'Amount (SG $)'. -> what _phrase_money makes of it, '' when nothing does.
    These words outweigh what the country of an IBAN or a sort code suggests."""
    got = []
    for ws in pages:
        for l, kind in _under_rows(lines_of(ws)):
            t = ' '.join(w.t for w in l)
            other = r'\b(foreign|original|local|transaction|purchase|merchant|multi|exchange|convert\w*|conversion|equivalents?|approx\w*|indicative|estimated?|fees?|limit|rate|spent|abroad)\b'
            table = not re.search(r'\d', t) and len(_headings(l)) > 1 and any(re.search(r'\bdate\b', h[2], re.I) for h in _headings(l)) and any(re.search(r'\b(amount|balance|value|debit|credit)s?\b', h[2], re.I) for h in _headings(l))
            if table and re.search(other, t, re.I):
                kind = 'head'
                t = '   '.join(h[2] for h in _headings(l) if not re.search(other, h[2], re.I))      # 'Purchase Date   Amount (U.S. Dollars)': the other heading says nothing about this one
                got += [y for y in (_phrase_money(m[1]) for m in re.finditer(r'\b(?:amounts?|balances?|values?|debits?|credits?)\s+in\s+(.+?)(?=\s{3}|$)', t, re.I)) if y != '']
            if kind != 'head' or len(l) > 14 or re.search(other, t, re.I) or re.search(r'\d[.,]\d\d\b', t):
                continue
            x = [m[1] for m in (re.match(r'\W*(?:(?:all|the|these|statement|account|your|our)\s+)*(?:amounts?|balances?|figures?|values?|sums?|money)\b(?:\s+(?!in\b)[a-z]+){0,5}?\s+in\s+(.+?)(?:\s+(?:unless|except|only)\b.*|\W*)$', t, re.I),
                                re.match(r'\W*(?:(?:account|acct|a/c|statement|base|home|your|the|card)\s+)?(?:currency|ccy)(?:\s+of\s+(?:the\s+)?(?:account|statement))?\s*(?:is\b|:|-|–)?\s*(.+?)\W*$', t, re.I), re.match(r'\W*(?:[^\W\d_]+\s+){0,4}?(?:denominated|expressed|stated|shown|reported|quoted|held|kept|maintained)\s+in\s+(.+?)\W*$', t, re.I)) if m]
            if not re.search(r'\d', t):
                x += [m[1] for m in re.finditer(r'\b(?:amounts?|balances?|debits?|credits?|withdrawals?|deposits?|money\s+(?:in|out)|paid\s+(?:in|out)|value|net)\s*\(([^()]{1,30}(?:\([^()]*\))?)\)', t, re.I) if not re.match(r'\W*([-+]|cr|dr|debits?|credits?|in|out|minus|plus|[^\w$£€¥₹])\W*([-/+,]|$)', m[1], re.I)]
            got += [y for y in map(_phrase_money, x) if y != '']
    if not got:
        return ''
    if any(y is None for y in got):
        return None
    left = functools.reduce(lambda a, z: a & z, [y if isinstance(y, set) else {y} for y in got])
    return next(iter(left)) if len(left) == 1 else left or None


def _currency(pages):
    """The currency of the statement: what it says itself, else what its codes, signs and numbers show. None when it says one that we don't know, or nothing does."""
    said, got = _declared(pages), _currency_shown(pages)
    if said == '':
        return got
    if isinstance(said, str):
        signs = {_CUR_SYMS[x] for ws in pages for l in lines_of(ws) for t in [' '.join(w.t for w in l)] if OPEN_BAL.search(t) or CLOSE_BAL.search(t) for x in re.findall('[£€₹]', t)}
        if signs and said not in signs:
            return None         # the heading says one thing, the balances another
    if said is None or isinstance(said, set):
        return got if said is None and got and got in _head_money(pages) or said and got in said else None
    return said


def _currency_shown(pages):
    """Statement currency from printed ISO codes, else from £/€/₹ symbols; None when unclear."""
    import collections
    said = _money_label(pages)
    if said:
        return said
    codes, syms = collections.Counter(), collections.Counter()
    rupee = any(re.search(r'\bINR\b|₹|\bIFSC\b|\bUPI\b|\bNEFT\b|\bRTGS\b|\bIMPS\b|\bIndia\b|^\d{1,2}(,\d{2})+,\d{3}\.\d{2}$', w.t, re.I) for ws in pages for w in ws)      # 'Rs.' is also Pakistan's, Sri Lanka's and Nepal's
    for ws in pages:
        other = {id(w) for l, kind in _under_rows(lines_of(ws)) if kind == 'more' or _FOREIGN.search(' '.join(w.t for w in l)) for w in l}       # 'USD 25.00' under a purchase: what it cost abroad
        for w in ws:
            for c in () if id(w) in other else re.findall(r'\b([A-Z]{3})\b', w.t):
                if c in _CUR_CODES:
                    codes[c] += 1
            for ch, c in _CUR_SYMS.items():
                if re.fullmatch(r'[-(]?' + ch + r'\s?\d[\d.,\s]*\d[)]?|\d[\d.,]*\d\s?' + ch, w.t):
                    syms[c] += 1
            if re.match(r'^(Rs\.?|INR)\d', w.t) and rupee:
                syms['INR'] += 1
    # what the account itself says beats the currencies of single purchases: 'Paid in (£)', 'Currency: GBP'
    own, dollar = collections.Counter(), False
    for ws in pages:
        for l, kind in _under_rows(lines_of(ws)):
            if kind == 'more':
                continue        # 'Currency: EUR' under a purchase in Paris
            named = re.search(r'\b(account|acct|statement|chequing|checking|savings|card)\b.*?\b(' + '|'.join(_CUR_CODES) + r')\b\W*$', ' '.join(w.t for w in l), re.I)
            line = ' '.join(w.t for w in l)
            all_ = re.match(r'\W*(?:(?:all|the)\s+)?(?:amounts?|balances?|figures?|values?|transactions?)\b(?:\s+[a-z]+){0,5}?\s+in\s+([A-Z]{3})\b(?=\W*$|\W+(?i:unless|except)\b)', line, re.I)
            if all_ and all_[1].isupper() and (all_[1] in _CUR_CODES or all_[1] in _CUR_MORE) and not re.search(r'\b(original|foreign|local)\b', line, re.I):
                own[all_[1]] += 1       # 'All amounts shown in GBP unless otherwise stated'
                continue
            slash = re.search(r'(?<![\w/.,])[\dXx*•]{5,}(?:[ -]?[\dXx*•]{2,})*(?:\s*[/(–-]\s*|\s+)([A-Z]{3})\)?(?=\s|$|/)', line)
            if slash and kind == 'head' and (slash[1] in _CUR_CODES or slash[1] in _CUR_MORE) and not re.search(r'\d[.,]\d\d\b', line):
                own[slash[1]] += 1      # 'Account Number/Currency' above '8600000000002211/USD'
                continue
            lead = re.match(r'\W*(' + '|'.join(_CUR_CODES) + '|' + '|'.join(sorted(_CUR_MORE)) + r')\s+(?:[^\W\d_]+\s+){0,2}(?i:account|acct|statement|chequing|checking|savings)\b(?!.*\b(?i:payment|transfer|fee|charge|purchase)\b)', line)
            paren = re.search(r'\b(?:account|acct|statement|chequing|checking|savings|card)\b[^()]*\(([A-Z]{3})\)', line, re.I)
            dollars = re.match(r'\W*(?:[^\W\d_]+\s+){0,2}?(US|U\.S\.|American|Canadian|Australian|New\s+Zealand|Singapore|Hong\s+Kong)\s+dollars?\s+(?:[^\W\d_]+\s+){0,3}(?:account|acct|statement|chequing|checking|savings)\b(?!.*\b(?:payment|transfer|fee|charge|purchase)\b)', line, re.I)
            plain = re.sub(r'\bforeign\s+currency\s+(?=account|acct|a/c|current|checking|savings)', '', line, flags=re.I)
            sign = re.search(r'(?<!\w)(US|CA|C|AU|A|NZ|HK|S)\$(?!\s?\d)', line)
            if sign and kind == 'head' and len(l) <= 6 and re.search(r'\b(account|acct|statement|chequing|checking|savings|card)\b', line, re.I) and not re.search(r'\b(payment|transfer|fee|charge|purchase|original|foreign|local|rate|exchange|convert\w*)\b|\d[.,]\d\d\b', plain, re.I):
                own[{'US': 'USD', 'CA': 'CAD', 'C': 'CAD', 'AU': 'AUD', 'A': 'AUD', 'NZ': 'NZD', 'HK': 'HKD', 'S': 'SGD'}[sign[1]]] += 1      # 'US$ CURRENT ACCOUNT'
                continue
            words = re.search(r'\b(US|U\.S\.|American|Canadian|Australian|New\s+Zealand|Singapore|Hong\s+Kong)\s+dollars?\b|\b(euros?)\b|\b((?:pounds?\s+)?sterling)\b|\b(swiss\s+francs?)\b|\b(indian\s+rupees?)\b', line, re.I)
            if words and kind == 'head' and len(l) <= 9 and not re.search(r'\b(holder|customer|client|owner|name|ltd|limited|inc|llc|plc|gmbh|corp)\b', line, re.I) and re.search(r'\b(account|acct|statement|chequing|checking|savings|card|currency|master\s?card|visa|amex)\b', line, re.I) and not re.search(r'\b(payment|transfer|fee|charge|purchase|original|foreign|local|rate|exchange|convert\w*)\b|\d[.,]\d\d\b', plain, re.I):
                own[_DOLLARS[re.sub(r'\W', '', words[1]).lower()] if words[1] else 'EUR' if words[2] else 'GBP' if words[3] else 'CHF' if words[4] else 'INR'] += 1       # 'Current Account 1111 (US Dollars)'
                continue
            said = _DOLLARS[re.sub(r'\W', '', dollars[1]).lower()] if dollars else lead[1] if lead else paren[1] if paren and (paren[1] in _CUR_CODES or paren[1] in _CUR_MORE) else None
            if said and kind == 'head' and len(l) <= 9 and not _date_parts(l, 0) and not re.search(r'\d[.,]\d\d\b', line):
                own[said] += 1          # 'EUR Current Account', 'Checking Account (CAD) ending 1234'
                continue
            if named and len(l) <= 8 and not _date_parts(l, 0) and not re.search(r'\d[.,]\d\d\b', ' '.join(w.t for w in l)):
                own[named[2].upper()] += 1      # 'Everyday Checking Account (CAD)'
                continue
            pound = re.findall('[£€₹]', line)
            if len(set(pound)) == 1 and kind == 'head' and not re.search(r'\d', line) and len(l) <= 10 and (re.search(r'\b(account|acct|statement|current|savings|currency|amounts?|balances?|values?|date|description|details)\b', line, re.I)) and not re.search(r'\b(payment|transfer|fee|charge|purchase|original|foreign|local|rate|exchange|convert\w*)\b', line, re.I):
                own[_CUR_SYMS[pound[0]]] += 1       # 'Current Account £', 'Date  Description  Net (£)'
                continue
            hr = _header_roles(l)
            if hr and not any(re.search(r'\d', w.t) for w in l):
                t = ' '.join(w.t for w in l)
                own.update({_CUR_SYMS.get(c, c) for c in re.findall(r'[£€₹]|\b(?:' + '|'.join(_CUR_CODES) + r')\b', t)})
            else:
                t = ' '.join(w.t for w in l)
                if OPEN_BAL.search(t) or CLOSE_BAL.search(t):
                    c = set(re.findall(r'\b(?:' + '|'.join(_CUR_CODES) + r')\b', t)) or {_CUR_SYMS[x] for x in re.findall('[£€₹]', t)}
                    own.update(c)
                    dollar = dollar or not c and '$' in t
                m = re.search(r'(?:^|\b(?:account|statement|base|home|your|the)\s+|[^\w\s]\s*|\d\s+)currency\s*(?:is|:|-)?\s*(' + '|'.join(_CUR_CODES) + r')\b', t, re.I) \
                    or re.search(r'(?:^|\b(?:[Aa]ccount|ACCOUNT|[Ss]tatement|STATEMENT|[Bb]ase|BASE)\s+)(?:[Cc]urrency|CURRENCY)\s*[:\-]?\s*(' + '|'.join(_CUR_MORE) + r')\b', t)
                if m and not _date_parts(l, 0):
                    own[m.group(1).upper()] += 1
    if len(own) == 1:
        return next(iter(own))
    if dollar:
        syms.clear()        # balances in $: a £ in the text is a purchase's
    if not codes and not syms:
        # weaker hints: an IBAN's country, or Indian lakh grouping (7,80,736.53)
        euro = {'DE', 'FR', 'NL', 'BE', 'ES', 'IT', 'AT', 'IE', 'PT', 'FI', 'LU', 'GR', 'SK', 'SI', 'EE', 'LV', 'LT', 'MT', 'CY', 'HR'}
        some = any(re.match(r'^[-(+]?\$\s?\d', w.t) for ws in pages for w in ws) or any(re.search(r'\b(foreign|multi-?)\s*currency\s+(account|acct|a/c|current|savings|statement)|\bdollars?\b(?=.*\b(account|acct|a/c)\b)|\b(account|acct|a/c)\b.*\bdollars?\b', ' '.join(w.t for w in l), re.I) for ws in pages for l, kind in _under_rows(lines_of(ws)) if kind == 'head')        # amounts in $ on an account with a British number
        for ws in pages:
            for i, w in enumerate(ws):
                if not some and w.t.upper().rstrip(':') == 'IBAN' and i + 1 < len(ws) and re.match(r'[A-Z]{2}\d{2}', ws[i + 1].t):
                    cc = ws[i + 1].t[:2].upper()
                    if cc in euro:
                        syms['EUR'] += 2
                    elif cc == 'GB':
                        syms['GBP'] += 2
                if re.fullmatch(r'\d{1,2},\d{2},\d{2},?\d{3}\.\d{2}|\d{1,2},\d{2},\d{3}\.\d{2}', w.t):
                    syms['INR'] += 1
        # Australian statements: a BSB label plus a 123-456 branch number
        allw = [w.t for ws in pages for w in ws]
        if any(re.fullmatch(r'\(?BSB\)?:?', t) for t in allw) and any(re.fullmatch(r'\d{3}-\d{3}', t) for t in allw):
            syms['AUD'] += 2
        # another currency named in a heading outweighs what the country of the account number suggests
        guess = next(iter(syms), None)
        told = _head_money(pages)
        if guess and len(syms) == 1 and told - {guess}:
            return next(iter(told)) if len(told) == 1 else None
        if guess and len(syms) == 1 and any(c != guess and (c in _CUR_CODES or c in _CUR_MORE) for ws in pages for l, kind in _under_rows(lines_of(ws)) if kind == 'head' and not _FOREIGN.search(' '.join(w.t for w in l)) for w in l for c in re.findall(r'\b[A-Z]{3}\b', w.t)):
            syms.clear()
    codes = collections.Counter({k: v for k, v in codes.items() if v >= 2})
    if codes and syms and syms.most_common(1)[0][1] > codes.most_common(1)[0][1]:
        codes.clear()       # £ on every amount says more than a few codes in the text
    best = (codes or syms).most_common(2)
    if not best or (not codes and best[0][1] < 2) or (len(best) > 1 and best[1][1] * 2 > best[0][1]):
        return None
    return best[0][0]


_ACCT_LABEL = re.compile(r'^(account|acct\.?|a/c|card|konto(nummer)?|kontonr\.?|iban|compte|cuenta|conto|rekening)[:#]?$', re.I)
_ACCT_FILL = re.compile(r'^(number/currency|number|numbers?:|no\.?:?|nr\.?:?|#|:|ending|ends|in|with|checking|savings|current|business|personal|primary|iban|is|\W?\d\d·\d\d·\d\d\W?|sort|code)[:#]?$', re.I)


_NOT_OWN_NO = re.compile(r'\b(linked|associated|connected|overdraft\s+(protection|transfer)|transfers?|(to|from|by|via)\s+(\w+\s+){0,3}(account|acct|a/c)|external|beneficiary|payee|(previous|old|former|closed|other|second(ary)?|alternat\w+)\s+(\w+\s+){0,2}(account|card|acct)|(auto-?\s?pay(ment)?|overdraft|sweep|back-?up|funding|settlement|(re)?payment|debit(ed)?|reserve\s+line|protection|loan|escrow)\s+(\w+\s+)?(account|acct|card|a/c)|(rewards?|loyalty)\s+((?!che|sav|cur|mar|mon|cer|deb|cre)\w+\s+)?(account|acct|card|a/c)|debit\s+cards?|atm\s+card)\b', re.I)


_OWN_WORD = re.compile(r'\W*(your|the|this|checking|chequing|savings?|current|business|personal|private|primary|main|joint|bank|banking|share|draft|market|deposit|student|cash|management|giro|statement|for|of)\W*$|.*[:|]$', re.I)


_KIND_NO = re.compile(r'^\W*(?:(?!(?:to|from|via)\b)[^\W\d_]+\W+){0,3}?(?:checking|chequing|savings|money\s+market|certificate|share\s+draft|current)\b(?:\s|[-–—:#(]|(?:account|acct|a/c|number|no|nr|checking|chequing|savings|money\s+market)\b\.?|(?:ending|ends)\s+(?:in|with)\b)*(?:[^\W\d_]+\s+(?:account|acct)\W+)?((?:[Xx*•]{2,}[\s-]*)+\d{4,}|\d[\dXx*•-]{4,24}\d|(?<=ending in )\d{4}|(?<=ending with )\d{4}|(?<=ends in )\d{4})\)?(?:\W+(?:activity|transactions?|details|statement|summary|history))*\W*$', re.I)


def _no_below(ls, li, x0, x1):
    """The number that stands under its label: 'Account Number/Currency' above '8600000000002211/USD'. '' when there is none."""
    if li + 1 >= len(ls):
        return ''
    l, up = ls[li + 1], ls[li]
    if l[0].y0 - up[0].y0 > 3 * (up[0].y1 - up[0].y0) or any(re.search(r'\d[.,]\d\d\b', w.t) for w in l):
        return ''
    k = next((k for k, w in enumerate(l) if w.x0 < x1 + 12 and w.x1 > x0 - 12 and re.fullmatch(r'[\dXx*•\-]{3,}(?:/[A-Z]{3})?', w.t) and re.search(r'\d', w.t) and not D_NUM.match(w.t) and not D_ISO.match(w.t)), None)
    if k is None:
        return ''
    got = l[k].t.split('/')[0]
    coded = re.search(r'\b(sort\s*code|bsb)\b', ' '.join(w.t for w in up), re.I)
    while k + 1 < len(l) and l[k + 1].x0 - l[k].x1 < 8 and not (coded and len(re.sub(r'\D', '', got)) > 6 and len(re.sub(r'\D', '', ''.join(w.t for w in l[k + 1:k + 4]))) == 6) and re.fullmatch(r'[\dXx*•\-]{2,}(?:/[A-Z]{3})?', l[k + 1].t):
        k += 1; got += l[k].t.split('/')[0]
    got = re.sub(r'[^\dXx*•]', '', got)
    return got if len(got) > 4 else ''


def _own_electronic(l):
    """'ID 0075 - CHECKING (Electronic Account Number: 1751234567890)': the number of this account, where the page's 'Account Number' is the member's."""
    if _date_parts(l, 0) or re.search(r'\b(to|from|transfers?|payments?|deposits?|withdrawals?|xfer|trf|tfr|protect\w*|cover\w*)\b|\d[.,]\d\d\b', ' '.join(w.t for w in l), re.I) or _NOT_OWN_NO.search(' '.join(w.t for w in l)):
        return None         # 'TRANSFER TO SAVINGS (ACCOUNT 11223344)' names the other side
    m = re.search(r'\b(?:checking|chequing|savings|money\s+market|certificate|share|club)\b.*\(\s*(?:[^\W\d_]+\s+){0,2}(?:account|acct)\s*(?:number|no\.?|#)?\s*[:#]?\s*(\d{6,17})\s*\)', ' '.join(w.t for w in l), re.I)
    return m and m[1]


def _own_part(text):
    """'Checking Account' of 'Checking Account / Linked Savings': the rest is a feature of it. Any other line as it is."""
    first = re.split(r'\s[-–—|/]\s|:\s|\s?[(\[]|\swith\s', text.strip())[0]
    # Do not discard the second kind in a combined title as if it were a feature.
    tail = text.strip()[len(first):]
    if tail and len(_kinds_in(text)) > 1 and re.search(r'\b(statement|summary|accounts?|checking|chequing|savings?)\W*$', tail, re.I) and not _NOT_OWN_NO.search(tail):
        return text
    return first if first != text.strip() and re.search(r'\b(account|acct|a/c|checking|chequing|savings)\W*$', first, re.I) and _kinds_in(first) and not _NOT_OWN_NO.search(first) else text


def _account_no(pages, check=False):
    """Last four digits of the account number the statement prints first, or None. An account's number goes before a card's.
    check: instead, a checksum of the whole number when all of it is printed, to tell two accounts with the same ending apart."""
    found, own = [], None
    for ws in pages[:2]:
        ls, near = lines_of(ws), None
        for li, l in enumerate(ls):
            if len(l) > 2 and _date_parts(l, 0) and any(re.search(r'\d[.,]\d\d\b', w.t) for w in l[1:]):
                break       # the rows start here: 'CARD 0123' below is part of a purchase
            other = bool(_NOT_OWN_NO.search(' '.join(w.t for w in l)))
            if not other and li and re.search(r'\d{4}', ' '.join(w.t for w in l)):      # the number stands under 'Linked Account Details'
                up = ' '.join(w.t for w in ls[li - 1])
                other = bool(_NOT_OWN_NO.search(_own_part(up))) and not re.search(r'\d', up) and len(ls[li - 1]) < 6 and bool(re.search(r'\b(accounts?|acct|a/c)\b', up, re.I)) and len(l) < 6
            listed = len(l) < 9 and re.search(r'\d[.,]\d\d\b(?!\s*%)', l[-1].t) and _TYPES.search(' '.join(w.t for w in l))      # 'Savings Account 11223344  50.00': a list of all accounts
            named = None if other else _KIND_NO.match(' '.join(w.t for w in l))
            if named and not D_NUM.match(named[1]) and not D_ISO.match(named[1]):
                near = re.sub(r'[^\dXx*•]', '', named[1])      # 'Savings Account - 8840012345' goes before the member's 'Account Number: 123456789'; of several, the one nearest to the rows
            if near is None and li and re.fullmatch(r'\W*(?:[Xx*•]{2,}[\s-]*)*\d[\d -]{5,20}\d\W*', ' '.join(w.t for w in l)) and not re.fullmatch(r'\W*(19|20)\d\d\W+(19|20)\d\d\W*', ' '.join(w.t for w in l)):
                up = ' '.join(w.t for w in ls[li - 1])
                if _kinds_in(_BANKNAME.sub(' ', up)) and not re.search(r'\d', up) and len(ls[li - 1]) < 8 and not _NOT_OWN_NO.search(up) and not re.search(r'\b(phone|call|tel|fax|sort|routing|customer|member)\b', up, re.I):
                    h, tops = l[0].y1 - l[0].y0, _headings(ls[li - 1])
                    at = next((n for n, x in enumerate(tops) if _kinds_in(_BANKNAME.sub(' ', x[2]))), 0)
                    got = [w for w in l if (not at or w.x0 > tops[at][0] - h) and (at + 1 == len(tops) or w.x0 < tops[at + 1][0] - h)]
                    k = next((k for k in range(1, len(got)) if got[k].x0 - got[k - 1].x1 > 0.9 * h and len(re.sub(r'[^\dXx*•]', '', ''.join(w.t for w in got[:k]))) > 6), len(got))
                    got = got[:k]
                    near = re.sub(r'[^\dXx*•]', '', ' '.join(w.t for w in got))       # the number alone under 'Rewards Checking Account'; what stands beside it has a heading of its own
            for i, w in enumerate(l):
                if not _ACCT_LABEL.match(w.t):
                    continue
                member = i and re.match(r'(member(ship)?|customer|client|user|profile|relationship|portfolio|household|holder|payer|combined|master|group|login|access)\W*$', l[i - 1].t, re.I)
                k, got, wide = i + 1, '', []
                while k < len(l) and _ACCT_FILL.match(l[k].t):
                    k += 1
                def apart(k):
                    """Is the figure at k set off from the number in front of it? '1234   5678   2211' is one number in groups; '55662211      001' has a page counter behind it."""
                    gap, h, t = l[k].x0 - l[k - 1].x1, l[k].y1 - l[k].y0, re.sub(r'[^\dXx*•]', '', l[k].t)
                    if re.search(r'\b(sort\s*code|bsb)\b', ' '.join(x.t for q in ls[max(li - 1, 0):li + 1] for x in q), re.I) and len(got) > 5 and re.fullmatch(r'\d{6}|\d\d', l[k].t) and len(re.sub(r'\D', '', ''.join(x.t for x in l[k:k + 3]))) == 6:
                        return True         # '55662211 401234' under 'Account Number  Sort Code'
                    if gap > 0.9 * h and li and any(abs(x.x0 - l[k].x0) < h and (not n or x.x0 - ls[li - 1][n - 1].x1 > 1.4 * h) for n, x in enumerate(ls[li - 1])):
                        return True         # it has a heading of its own
                    if gap <= 1.5 * h:
                        return False
                    if len(t) == 4 and len(got) % 4 == 0 and gap < 5 * h and re.search(r'(?<![\dXx*•-])(?:[\dXx*•]{4}[ -])+[\dXx*•]{4}$', ' '.join(x.t for x in l[:k])):
                        wide.append(gap); return False       # '1234 5678   2211'
                    if len(got) > 6 and not (wide and abs(gap - wide[-1]) < 3):
                        return True
                    if k + 1 < len(l) and re.match(r'of\b|/', l[k + 1].t, re.I):
                        return True
                    even = wide and abs(gap - wide[-1]) < 3 or gap < 3.2 * h and k + 1 < len(l) and re.fullmatch(r'\d{1,4}', l[k + 1].t) and abs(l[k + 1].x0 - l[k].x1 - gap) < 3       # '123456   789   01'
                    if len(t) < 4 and not even:
                        return True
                    if wide and abs(gap - wide[-1]) < 3 or len(got) < 5 or gap < 3.2 * h and not YEAR.match(t):
                        wide.append(gap); return False
                    return True
                while k < len(l) and re.fullmatch(r'(?:[A-Z]{2}\d{2})?[\dXx*•.\-]+|[\dXx*•]{2,}(?:/[\dXx*•]{2,}){2,}', l[k].t) and not D_NUM.match(l[k].t) and not D_ISO.match(l[k].t) \
                        and not re.search(r'[.,]\d\d$', l[k].t) and not (got and apart(k)):
                    got += re.sub(r'[^\dXx*•]', '', re.sub(r'^[A-Z]{2}', '', l[k].t)); k += 1
                if not got and k < len(l) and re.fullmatch(r'[\dXx*•\-]{5,}/[A-Z]{3}', l[k].t):
                    got = re.sub(r'[^\dXx*•]', '', l[k].t[:-4])       # '8600000000002211/USD'
                if not got and (k > i + 1 or k < len(l) and l[k].x0 - l[k - 1].x1 > 1.4 * (w.y1 - w.y0) and re.search(r'[^\W\d_]{2}', l[k].t) and not _is_row(l) or k == len(l) and li + 1 < len(ls) and len(ls[li + 1]) < 4 and not any(re.search(r'[^\W\d_]{2}', re.sub(r'[Xx]', '', u.t)) for u in ls[li + 1])):
                    got = _no_below(ls, li, w.x0, l[k - 1].x1)
                m = re.search(r'\d{4}$', got)
                if m and got != m.group() or m and int(m.group()) and not YEAR.match(got) or m and k and re.match(r'ending|ends|in\b|with\b', l[k - 2].t if k > 1 else '', re.I):
                    # 'Nominated Account 1111' above 'Account No 2233': a word we don't know in front of it, so a plain label goes first
                    odd = i and w.x0 - l[i - 1].x1 < 1.5 * (w.y1 - w.y0) and not _OWN_WORD.match(l[i - 1].t)
                    found.append((2 if other else 1.5 if listed else 1 if member or re.match('card', w.t, re.I) else 0.5 if odd else 0, len(found), got))
        own = own or near
    # 'ID 0075 - CHECKING (Electronic Account Number: 1751234567890)': this one's own number, beside the member's
    for l in (l for ws in pages[:2] for l, kind in _under_rows(lines_of(ws)) if kind == 'head'):
        m = _own_electronic(l)
        if m:
            own = m; break
    if own and re.search(r'\d{4}$', own):
        found.append((-1, len(found), own))
    if not found:
        return None
    if min(found)[0] == 2:
        return None     # only a debit card's number or that of another account is printed
    got = min(found)[2]
    if check:
        return '%08x' % zlib.crc32(got.encode()) if got.isdigit() and len(got) > 5 else None
    return got[-4:]


_TYPES = re.compile(r'\b(che(?:cking|quing)|savings|current(?!\s+(?:balance|statement|period|month|interest|rate|year|cycle|activity))|money\s+market|certificate|club|deposit(?!\s+account\s+statement))\b', re.I)


_TITLEWORDS = re.compile(r'account|acct|statement|your|my|the|of|for|to|from|and|number|no|nr|id|share|summary|activity|details?|history|name|type|apy|rate|interest|page|period|ending|date|as|in|member|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*$', re.I)


def _own_head(pages):
    """The pages without a list of several accounts above the rows ('Savings Account 11223344  470.00' over 'Checking Account 55662211  980.00'):
    of that list only the entry stays that the account's own heading, the last one before the rows, points to."""
    entries, titles, n, stop = [], [], 0, False
    for p in pages[:2]:
        for l in lines_of(p):
            text = ' '.join(w.t for w in l)
            if _is_row(l) or OPEN_BAL.search(text) and re.search(r'\d[.,]\d\d\b', text):
                stop = True; break
            n += 1
            said = _BANKNAME.sub(' ', text)
            kinds = sorted(_kinds_in(said)) or (['CHECKING'] if re.search(r'\bcurrent\b', said, re.I) else [])
            if not kinds or _NOT_OWN_NO.search(text) or len(l) > 14:
                continue
            nos = {re.sub(r'\D', '', m)[-4:] for m in re.findall(r'(?<![\d.,/])(?:[Xx*•]+[\s-]?)?\d(?:[\d -]{2,22})\d(?![.,/]?\d)', re.sub(r'\S*\d[.,]\d\d\b', ' ', text)) if not YEAR.match(m.strip())}
            if nos:
                entries.append((n, l, kinds, nos))
            if not _header_roles(l) and not re.search(r'\b(with|earn|open|our|more|get|all|from)\b', said, re.I):
                titles.append((n, kinds, nos))
        if stop:
            break
    if len({x for *_, nos in entries for x in nos}) < 2 or not titles or any(_own_electronic(x[1]) for x in entries):
        return pages
    at, kinds, nos = titles[-1]
    last = [x for x in entries if x[0] == at]
    if last and len(nos) == 1 and not (any(x[0] == at - 1 and len(x[3]) == 1 for x in entries) and sum(nos <= x[3] for x in entries) == 1):
        keep = [x for x in entries if x[3] == nos]
    elif last:
        keep = []           # the list itself stands right above the rows: nothing says which one they belong to
    else:
        keep = [x for x in entries if x[2] == kinds and len(x[3]) == 1]
        keep = keep if len({next(iter(x[3])) for x in keep}) == 1 else []
    drop = {id(w) for x in entries if x not in keep for w in x[1]}
    return [[w for w in p if id(w) not in drop] for p in pages]


def _account_words(pages):
    """'membership savings' for 'SAVINGS - 0001 - MEMBERSHIP': two shares of one member can both be savings."""
    for p in pages[:2]:
        for l in lines_of(p):
            text = ' '.join(w.t for w in l)
            if _is_row(l) or OPEN_BAL.search(text) and re.search(r'\d[.,]\d\d\b', text):
                return None
            if len(l) <= 7 and _TYPES.search(_BANKNAME.sub(' ', text)) and not _NOT_OWN_NO.search(text) and not re.search(r'\d[.,]\d\d\b(?!\s*%)', text) and not _header_roles(l):
                said = {w.lower() for w in re.findall(r'[^\W\d_]{2,}', _BANKNAME.sub(' ', text)) if not re.fullmatch(_TITLEWORDS.pattern, w, re.I)}
                # 'SAVINGS - 0001 - REGULAR', 'Regular Savings (0002)': the number is what tells two shares apart
                said |= {re.sub(r'^0+(?=\d)', '', m) for m in re.findall(r'(?:^|[-–—(/#]\s*|\b(?:id|share|suffix)\W*)(\d{1,4})(?=\)|/?\s|$)(?!\s*(?:%|days?\b|months?\b|years?\b))', text, re.I) if not YEAR.match(m)}
                said |= {m.lower() for m in re.findall(r'\b(?:savings|checking|chequing|market|account)\s+([A-Z])$', text, re.I)}      # 'Savings A' and 'Savings B'
                return ' '.join(sorted(said)) or None
    return None


_KINDS = ((r'\b(mma|money\s+market)\b', 'MONEYMRKT'), (r'\b(savings?|savers?|isa|passbook)\b', 'SAVINGS'), (r'\b(che(cking|quing)|share\s+draft|current\s+(account|a/c))\b', 'CHECKING'))
# 'HIGHLAND SAVINGS BANK', 'First Savings & Loan': the name of the bank says nothing about the account
_BANKNAME = re.compile(r"\bsavings\s*(?:(?:&|and)\s*loans?\b(?:\s+(?:association|assn\.?|bank))?|(?:credit\s+union|bank|institution|association|assn\.?|society|fsb|f\.s\.b\.?|trust|fund\s+society)\b)", re.I)


def _kinds_in(text):
    """The kinds of account that a title names. In 'Cash Saver Checking Account' the last word is the kind, and 'Money Market Savings' is a money market account; 'Savings & Checking' are two."""
    at = sorted((m.start(), m.end(), k) for rx, k in _KINDS for m in re.finditer(rx, text, re.I))
    if len({k for *_, k in at}) < 2:
        return {k for *_, k in at}
    first, *rest = re.split(r'\s[-–—|/]\s|:\s|\s?[(\[]|\s(?:with|incl\.?|including|plus)\s', text.strip(), flags=re.I)
    if rest and re.search(r'\w\W+(account|acct|a/c|checking|chequing)\W*$', first, re.I) and not re.search(r'\b(accounts?|acct|a/c|statement|summary)\b', ' '.join(rest), re.I) and not re.search(r'[&,/+;]|\b(and|or)\b', first, re.I):
        one = {k for a, z, k in at if a < len(first)}
        if one:
            return one if len(one) == 1 else _kinds_in(first)        # 'Checking Account - Round-Up Savings Plan': a feature of it
    if any(re.search(r'[&,/+;|]|\b(and|or|with|to|from)\b', text[a[1]:z[0]], re.I) for a, z in zip(at, at[1:])) or re.search(r'\baccounts\b', text, re.I) or re.search(r'\b(?:che(cking|quing)\W+savings|savings\W+che(cking|quing))\b', text, re.I):
        return {k for *_, k in at}
    return {'MONEYMRKT'} if {k for *_, k in at} == {'MONEYMRKT', 'SAVINGS'} else {at[-1][2]}


def _account_kind(pages):
    """SAVINGS, MONEYMRKT or CHECKING where a heading says so ('Smart Saver Account', 'Cash ISA', 'MMA 55662211'), else None.
    What stands beside 'Account Type' goes first, then a line with the account's number or the word account, then any other title."""
    got, own = [], _account_no(pages)
    for p in pages[:2]:
        for n, l in enumerate(lines_of(p)):
            text = ' '.join(w.t for w in l)
            if _is_row(l) or OPEN_BAL.search(text) and re.search(r'\d[.,]\d\d\b', text):
                return min(got)[2] if got else None
            m = re.match(r'\W*(?:(?:account|acct|a/c|product)\s+(?:type|kind|name)|type(?:\s+of\s+account)?|product)\b\W*(.*)', text, re.I)
            said = _BANKNAME.sub(' ', re.split(r'\s[-–—|]\s|[$€£]?\d[\d,]*[.,]\d\d\b', m[1])[0] if m else _own_part(text))
            mine = own and re.search(r'%s\b' % own, text) and re.search(r'\b(account|acct|a/c)\b', text, re.I)       # 'Savings Account 55662211   Balance 980.00', with this account's number
            if not m and (len(l) > 9 or _NOT_OWN_NO.search(_own_part(text)) or not mine and re.search(r'\d[.,]\d\d\b(?!\s*%)', text) or _header_roles(l) or re.search(r'\b(with|earn|open|our|more|get|all|and|or|customers?|fees?|from)\b', said, re.I)):
                continue
            both = _kinds_in(said)
            if len(both) > 1 and not mine and not m:
                continue        # 'Savings & Checking Account Statement' is the title of a paper with several accounts
            for rx, kind in _KINDS:
                if kind in both:
                    got.append((0 if m else 1 if re.search(r'\b(account|acct|a/c|statement)\b|\d{4}', said, re.I) else 2, len(got), kind)); break
    return min(got)[2] if got else None


def _account_name(pages):
    """'checking 70' for 'Everyday Checking - Share 70': what tells the shares of one member apart, who has one number for all of them."""
    kind = no = None
    num = r'(\d+(?:[-–./][A-Z]{0,3}\d+)+(?:[-–][A-Z]{1,2})?|\d{2,8} \d{1,3}(?=\W*$)|[A-Z]{0,3}[-./ ]?\d{1,8}(?:[-–./](?:[A-Z]{1,2}|\d{1,4}))*[A-Z]?|[A-Z](?=\W*$))'
    long = r'(\d+(?:[-–./][A-Z]{0,3}\d*)+|[A-Z]\d+(?:[-–./]\d+)+|\d{2,8} \d{1,3}|\d{5})\W*$'
    for p in pages[:2]:
        for l in lines_of(p):
            text = ' '.join(w.t for w in l)
            if _is_row(l) or OPEN_BAL.search(text) and re.search(r'\d[.,]\d\d\b', text):
                return ' '.join(x for x in (kind, no) if x) or None
            if len(l) <= 9 and not _NOT_OWN_NO.search(text) and (not re.search(r'\d[.,]\d\d\b(?!\s*%)', text) or re.fullmatch(r'\W*(?:(?:share|suffix|sub-?account|savings|checking|account)\s+)+(?:id|no|number)?\W*\d{1,8}\.\d\d', text, re.I)) and not _header_roles(l):
                m, k = re.search(r'\b(?:share(?:\s+account)?|suffix|sub-?account)\W*(?:id\W*|no\.?\W*|number\W*|#\W*)?' + num + r'(?!\w)', text, re.I), _TYPES.search(text)
                k = None if len(_kinds_in(text)) > 1 and not re.search(r'\d{4}', text) else k      # a title for both
                # 'Checking ID 0200', '0001 REGULAR SAVINGS', 'REGULAR SAVINGS 0001'
                m = m or re.match(r'\W*(?:account\s+)?ID\W+' + num + r'\W*$', text, re.I) or k and (re.match(r'\W*ID\W*([A-Z]{0,2}\d{1,4})\b', text) or re.search(r'\b(?:checking|chequing|savings|certificate|club|loan|account)\s+id\W*([A-Z]{0,2}\d{1,4})\b', text, re.I)
                                or not _date_parts(l, 0) and re.match(r'\W*(?:[^\W\d_]+\s+){0,2}(?:checking|chequing|savings|certificate|club|money\s+market)(?:\s+(?:account|share))?[\s#:]+(?!(?:19|20)\d\d\b)' + long, text, re.I)
                                or re.match(r'\W*([A-Z]?\d{1,4})\s+(?:[^\W\d_]+\s+){0,3}(?:checking|chequing|savings|certificate|club|money\s+market)(?:\s+(?:account|share))?\W*$', text, re.I)
                                or re.match(r'\W*(?:[^\W\d_]+\s+){0,3}(?:checking|chequing|savings|certificate|club|money\s+market)(?:\s+(?:account|share))?[\s#:–-]+(?!(?:19|20)\d\d\W*$)([A-Z]?\d{1,4})\W*$', text, re.I))
                # (the first line that names either; the number may stand on a line of its own under the kind)
                if m and no is None:
                    no = re.sub(r'(?<!\d)0+(?=\d)', '', re.sub(r'[\W_]+', '-' if re.match(r'[A-Z]?\d+\W+\w', m[1], re.I) else '', m[1])).upper()
                if k and kind is None and no is None or k and m and kind is None:
                    kind = k[1].lower()
    return ' '.join(x for x in (kind, no) if x) or None


def _names_differ(a, b):
    """Two such names of two accounts. A number is only compared with a number and a word with a word."""
    if not a or not b:
        return False
    (na, wa), (nb, wb) = (((re.search(r'\S*\d\S*$|\b[A-Z]$', x) or [None])[0], re.sub(r'\W*(\S*\d\S*|\b[A-Z])$', '', x)) for x in (a, b))
    return bool(na and nb and na != nb or wa and wb and wa != wb)


_AMTHEAD = re.compile(r'^(withdrawals?|deposits?|debits?|credits?|amounts?|cheques?)\W*$', re.I)
_DAYWORD = re.compile(r'^([A-Za-z]{3,9}\.?\s?\d{1,2}|\d{1,2}\s?[A-Za-z]{3,9}|\d{1,2}[/-]\d{1,2}([/-]\d{2,4})?|\d{1,2}|[A-Za-z]{3,9}\.?)$')


def _date_first(pages):
    """TD Canada prints the date after the amounts (Description, Withdrawals, Deposits, Date, Balance). Its words are moved in front
    of the row, where every other statement has them."""
    out, col, mid = [], None, None
    for p in pages:
        lines = []
        for w in sorted(p, key=lambda w: (w.y0 + w.y1) / 2):
            m = (w.y0 + w.y1) / 2
            if lines and abs(lines[-1][0] - m) < 0.4 * max(4.0, w.y1 - w.y0):
                lines[-1][1].append(w)
            else:
                lines.append((m, [w]))
        moved, left = {}, min((w.x0 for w in p), default=0) - 70
        for _, ws in lines:
            ws.sort(key=lambda w: w.x0)
            # 'Description   Tran Date   Date Paid   Amount' (Commerce Bank): the days stand between the words and the amount
            tops = _headings(ws) if len(ws) <= 12 and not any(re.search(r'\d', w.t) for w in ws) else []
            if len(tops) > 2 and any(_AMTHEAD.match(w.t) for w in ws):
                n = 1
                while n < len(tops) and (re.search(r'\b(date|day)\b', tops[n][2], re.I) or re.fullmatch('posted', tops[n][2], re.I)) and not re.search(r'\b(descr\w*|details)\b', tops[n][2], re.I):
                    n += 1
                mid = None
                if n > 1 and n < len(tops) and (H_DESC.fullmatch(tops[0][2].strip(' .:')) or re.fullmatch(r'payee|transactions', tops[0][2], re.I)):
                    mid = (tops[1][0], tops[n - 1][1], left + 70 - tops[n - 1][1] - 30, [x[:2] for x in tops[1:n]])
                    moved.update({id(w): mid[2] for w in ws if mid[0] - 1 < w.x0 < mid[1]}); col = None
                    continue
            if mid:
                day = [w for w in ws if any(w.x0 < z + 12 and w.x1 > a - 12 for a, z in mid[3]) and _DAYWORD.match(w.t)]
                if day and re.search(r'\d', ''.join(w.t for w in day)) and any(re.search(r'\d[.,]\d\d(?:CR|DR)?\b', w.t, re.I) and w.x0 > mid[1] for w in ws):
                    moved.update({id(w): mid[2] for w in day})
                continue
            d = [i for i, w in enumerate(ws) if re.fullmatch(r'dates?\W*', w.t, re.I)]
            heads = [i for i, w in enumerate(ws) if _AMTHEAD.match(w.t)]
            if heads and len(ws) <= 12 and re.match(r'(description|details|transactions?|particulars)\W*$', ws[0].t, re.I):
                i = d[0] if len(d) == 1 and len(heads) >= 2 and d[0] > max(heads) else None
                col = None if i is None else (ws[i - 1].x1, ws[i + 1].x0 if i + 1 < len(ws) else ws[i].x1 + 60, (ws[i].x0 + ws[i].x1) / 2)
                if col:
                    moved[id(ws[i])] = left - ws[i].x0
                continue
            if not col:
                continue
            own = [w for w in ws if w.x0 > col[0] - 25 and w.x1 < col[1] + 12 and abs((w.x0 + w.x1) / 2 - col[2]) < 35 and _DAYWORD.match(w.t)]
            if own and re.search(r'\d', ''.join(w.t for w in own)) and re.search(r'[A-Za-z]|[/-]', ''.join(w.t for w in own)):
                for w in own:
                    moved[id(w)] = left - own[0].x0
        q = []
        for w in p:
            if id(w) not in moved:
                q.append(w)
                continue
            a, by = re.fullmatch(r'([A-Za-z]{3,9})\.?(\d{1,2})', w.t), moved[id(w)]
            for x, t in ((w.x0 + by, a[1]), (w.x0 + by + 26, a[2])) if a else ((w.x0 + by, w.t),):     # "MAR05" is read as MAR 05
                q.append(Word(x, w.y0, x + (22 if a else w.x1 - w.x0), w.y1, t))
        out.append(q)
    return out


_FORCED = [None]        # True or False: read dates in numbers with the day first or the month first, whatever the statement looks like


_NOTE_AFTER = re.compile(r'^([-–−(+$€£¥₹]*(?:\d[\d.,]*)?[.,]\d\d\)?-?)((?:[€$£¥₹]|USD|EUR|GBP|INR|CAD|AUD|NZD|CHF|SGD|ZAR|HKD)?(?:[*†‡§¶#^~°¹²³⁴⁵⁶⁷⁸⁹]+\d?|[(\[]\w{1,2}[)\]])?)$')
_NOTE_BEFORE = re.compile(r'^([*†‡§¶~]+)([-–−(+$€£¥₹]*(?:\d[\d.,]*)?[.,]\d\d[)-]?(?:CR|DR)?)$', re.I)


def _notes_off(words):
    """'25.00€', '25.00†' and '*25.00': the amount, and the sign or footnote mark printed against it, as two words."""
    out = []
    for w in words:
        c = re.match(r'^(\S*[.,]\d\d)?\((CR|DR)\)$', w.t, re.I)
        if c and (c[1] or out and (MONEY_US.match(out[-1].t) or MONEY_EU.match(out[-1].t))):
            w = Word(w.x0, w.y0, w.x1, w.y1, (c[1] or '') + c[2].upper())       # '20.00(DR)'
        a, b = _NOTE_AFTER.match(w.t), _NOTE_BEFORE.match(w.t)
        m = a if a and a[2] else b
        if not m or MONEY_US.match(w.t) or MONEY_EU.match(w.t) or not any(x.match(m[1 if m is a else 2]) for x in (MONEY_US, MONEY_EU)):
            out.append(w); continue
        x = w.x0 + (w.x1 - w.x0) * len(m[1]) / len(w.t)
        out += [Word(w.x0, w.y0, x, w.y1, m[1]), Word(x, w.y0, w.x1, w.y1, m[2])]
    return out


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


_LANDS = {'canadian': 'CA', 'cdn': 'CA', 'cad': 'CA', 'can': 'CA', 'canada': 'CA', 'australian': 'AU', 'aust': 'AU', 'aus': 'AU', 'aussie': 'AU', 'australia': 'AU', 'american': 'US', 'unitedstates': 'US', 'usa': 'US', 'newzealand': 'NZ', 'hongkong': 'HK', 'singapore': 'S', 'sing': 'S', 'sgp': 'S', 'brazilian': 'R', 'us': 'US', 'nz': 'NZ', 'hk': 'HK'}
_LAND = r'(canad(?:ian|a)|cdn|cad|can|austral(?:ian|ia)|aust?|aussie|american|united\s+states|usa?|u\.s\.a?|new\s+zealand|nz|hong\s+kong|hk|singapore|sing|sgp|brazilian)\.?'


def _land_sign(lines):
    """'Canadian $', '$ (Canadian)' and 'Cdn$' outside the rows as one word 'CA$': a dollar sign with a country beside it is that country's. -> {id of a word: new word or None}"""
    out = {}
    for l in lines:
        t = ' '.join(w.t for w in l)
        if '$' not in t and not re.search(r'\(.*dollar', t, re.I) or re.search(r'\d[.,]\d\d(?!\d)', t):
            continue
        at, n = [], 0
        for w in l:
            at.append((n, n + len(w.t))); n += len(w.t) + 1
        for m in re.finditer(r'(?<![\w$])' + _LAND + r'\s?[-–]?\$(?![\d$])|(?<![\w$])\$\s?\(?' + _LAND + r'\)?(?![\w$])|(?<=\()dollars?\s?\(' + _LAND + r'\)|(?<=\()' + _LAND + r'\s+dollars?(?=\))', t, re.I):
            land = _LANDS.get(re.sub(r'[\W_]', '', m[1] or m[2] or m[3] or m[4]).lower())
            own = [k for k, (a, z) in enumerate(at) if a < m.end() and z > m.start()]
            if not land or any(id(l[k]) in out for k in own):
                continue
            a, z = l[own[0]], l[own[-1]]
            whole = t[at[own[0]][0]:m.start()] + land + '$' + t[m.end():at[own[-1]][1]]
            out[id(a)] = Word(a.x0, a.y0, z.x1, a.y1, whole)
            out.update((id(l[k]), None) for k in own[1:])
    return out


def _one_sign(words):
    """'US $', 'U.S. $' and 'US-$' as one word 'US$': the dollar of a country, not a bare one."""
    out = []
    for w in words:
        m = re.match(r'(\(?)(U\.?S\.?|CA|AU|NZ|HK)-?$', out[-1].t) if out and w.t[:1] == '$' else None
        if m and abs(out[-1].y0 - w.y0) < 2 and -1 < w.x0 - out[-1].x1 < 0.8 * (w.y1 - w.y0):
            out[-1] = Word(out[-1].x0, w.y0, w.x1, w.y1, m[1] + m[2].replace('.', '') + w.t)
        elif re.search(r'(?<!\w)(U\.S\.|US-)\$', w.t):
            out.append(Word(w.x0, w.y0, w.x1, w.y1, re.sub(r'(?<!\w)(U\.S\.|US-)\$', 'US$', w.t)))
        else:
            out.append(w)
    return out


def parse_pages(pages, page_width=612, ocr_pages=(), kinds=None, day_first=None):
    _FORCED[0] = day_first
    try:
        return _parse_pages(pages, page_width, ocr_pages, kinds)
    finally:
        _FORCED[0] = None


def other_dates(res, parse):
    """When nothing settles whether 05/12 is 5 December or 12 May, every row also gets the date it has when read the other way
    (t['dateOther']). The whole statement is read again for it, because the year of a row can change too. parse(kinds, day_first) -> result."""
    if not res['summary'].get('dateOrderOpen'):
        return res
    way = not res['summary']['dayFirstDates']
    two = with_readings(lambda kinds: parse(kinds, way))
    pairs = [(res, two)] + [(res['summary']['readings'][k], two['summary']['readings'][k]) for k in res['summary'].get('readings') or {} if k in (two['summary'].get('readings') or {})]
    for a, b in pairs:
        ta, tb = a['transactions'], b['transactions']
        key = lambda t: (t['description'], abs(t['amount'] or 0), t['page'], t.get('balance'))
        if [key(t) for t in ta] == [key(t) for t in tb]:
            for t, u in zip(ta, tb):
                t['dateOther'] = u['date']
        else:       # 04/01 above 05/12 is a newest-first list one way and not the other, so its rows and sums differ too: the answer takes that reading whole
            b['summary'].pop('readings', None)
            left = list(tb)
            for t in ta:
                u = next((u for u in left if key(u) == key(t)), None)
                if u:
                    t['dateOther'] = u['date']; left.remove(u)
            a['summary']['otherWay'] = {'transactions': tb, 'summary': b['summary']}
    return res


def _date_kind(pages):
    """Which day its rows are dated by, where the heading says so: 'made' for the purchase, 'posted' for the booking, else None."""
    got = set()
    for p in pages:
        for l in lines_of(p):
            text = ' '.join(w.t for w in l)
            if re.search(r'\d', text):
                continue
            made, posted = re.search(r'\b(purchased?|trans(action)?\.?|tran|sale|activity)\s+(date|on)\b|\bdate\s+of\s+(purchase|transaction)', text, re.I), re.search(r'\b(post(ed|ing)?|book(ed|ing)?|settle(d|ment)?|value|effective|process(ed|ing)?|entry|clear(ed|ing))\s+(date|on)\b|\bdate\s+(posted|booked|of\s+posting)', text, re.I)
            if made or posted:
                got.add('made' if made else 'posted')
    return got.pop() if len(got) == 1 else None


def _date_name(pages):
    """The word before 'Date' above the rows ('value', 'booking'): two reports of one payment can go by different days."""
    got = {m[1].lower() for p in pages for l in lines_of(p) for t in [' '.join(w.t for w in l)] if not re.search(r'\d', t) and len(l) > 1 for m in re.finditer(r'\b(value|book(?:ed|ing)?|post(?:ed|ing)?|purchased?|transaction|trans|entry|effective|settlement|process(?:ed|ing)?)\s+date\b', t, re.I)}
    return got.pop() if len(got) == 1 else None


def _parse_pages(pages, page_width=612, ocr_pages=(), kinds=None):
    """pages: list of lists of Word. Returns dict(transactions=[...], summary={...}).
    When a statement doesn't show whether it is a card's or a bank account's, summary['cardOrBank'] is 'ask'. The answer goes
    in kinds: 'card' or 'bank' for all of it, or {section: 'card' | 'bank'}, section 0 being the whole statement. When it is a card's
    but nothing shows whether a minus is a purchase or a payment, summary['askAbout'] is 'signs' as well, and the answer is 'in' or 'out'."""
    # Some banks (ANZ) print the word "blank" in empty table cells for screen readers.
    pages = [_notes_off([w for w in p if w.t != 'blank']) for p in pages]
    # Lloyds' accessible PDFs repeat each column name per cell in near-zero-size white text ('Money In (£)',
    # 'blank.'), and their tiny '.' separators glue onto the visible words ('13,228.12.', 'DEP.')
    pages = [_one_sign(p) for p in pages]
    for n, p in enumerate(pages):
        new = _land_sign(lines_of(p)) if any('$' in w.t or re.search('dollar', w.t, re.I) for w in p) else None
        if new:
            pages[n] = [x for w in p for x in [new.get(id(w), w)] if x]
    seen, accounts, coded = [], set(), any(re.search(r'\d\d[-–]\d\d[-–]\d\d(?!\d)', w.t) for p in pages for w in p)
    for n, p in enumerate(pages) if coded else ():
        new = _sort_codes(lines_of(p), lambda w, t: Word(w.x0, w.y0, w.x1, w.y1, t), seen, accounts)
        pages[n] = [new.get(id(w), w) for w in p]
    new = _plain_labels([lines_of(p) for p in pages])
    if new:
        pages = [[x for w in p for x in new.get(id(w), [w])] for p in pages]
    groups = _groups([l for p in pages for l in lines_of(p)])
    heads = []
    for n, p in enumerate(pages):
        new, _ = _spaced(lines_of(p), lambda w, t, x1: Word(w.x0, w.y0, x1, w.y1, t), groups, heads)
        if new:
            pages[n] = [x for w in p for x in [new.get(id(w), w)] if x]
    out_pages = []
    for p in pages:
        # Chase marks the parts of a page with invisible words ('*end*checks paidsection3') that stand on the rows
        mark = max([w.y1 - w.y0 for w in p if re.match(r'\*(start|end)\*', w.t)] or [0])
        if 0 < mark < 3:
            p = [w for w in p if w.y1 - w.y0 > 1.3 * mark]
        tiny = [w for w in p if w.y1 - w.y0 < 1.0]
        if len(tiny) >= 10:
            p = [w for w in p if w.y1 - w.y0 >= 1.0]
            p = [Word(w.x0, w.y0, w.x1, w.y1, w.t[:-1]) if len(w.t) > 1 and w.t.endswith('.') and w.t[-2].isalnum() else w for w in p]
        out_pages.append(p)
    pages = _date_first(out_pages)
    res = _parse_accounts(pages, page_width, ocr_pages, kinds)
    for t in res['transactions']:
        t['description'] = re.sub(r'(?<=\S)(?:\s+[€$£¥₹])+$', '', t['description'] or '')      # the sign printed behind the amount
    cur = _currency(pages)
    if cur:
        res['summary']['currency'] = cur
    top = _own_head(pages)
    name = _account_name(top)
    if name and res['summary'].get('sectionKind') != 'accounts':
        res['summary']['accountName'] = name
        res['summary']['accountWords'] = _account_words(top)
    if res['summary'].get('sectionKind') != 'accounts' and _account_kind(top):
        res['summary']['accountKind'] = _account_kind(top)
    no = _account_no(top)
    if no and res['summary'].get('sectionKind') != 'accounts':
        res['summary']['accountEnding'] = no
        res['summary']['accountCheck'] = _account_no(top, True)
    res['summary'].update(heading=_title(pages), bankNo=_bank_no(pages), bankName=_bank_name(pages))
    res['summary']['dateKind'] = _date_kind(pages)
    res['summary']['dateName'] = _date_name(pages)
    n = _flag_odd_dates(res['transactions'])
    if n:
        res['summary']['datesToCheck'] = n
    return res


def with_readings(parse):
    """parse(kinds) -> result of parse_pages. When the statement doesn't say whether it is a card's or a bank account's, the
    result comes with both: summary['readings'] holds the whole result read as a 'card' and as a 'bank' account, and
    summary['cardOrBankParts'] lists what to ask about. Each part names its accounts, which take their rows and their entry
    in summary['accounts'] from one of the two readings; the rows stand in the same order in both."""
    res = parse(None)
    sm = res['summary']
    if sm.get('cardOrBank') != 'ask':
        return _tidy(res)
    parts = []
    for a in sm.get('accounts') or [{**sm, 'section': 0}]:
        if a.get('cardOrBank') != 'ask':
            continue
        # monthly statements of one account are one question: each starts with the balance the other ended on
        same = next((p for p in parts if p[0].get('askAbout') == a.get('askAbout') and any(_follows(m, a) or _follows(a, m) for m in p)), None)
        if same:
            same.append(a)
        else:
            parts.append([a])
    likely = 'card' if sm.get('statementType') == 'credit card' else 'bank'
    # a card whose minus signs are unclear has two readings too: 'card' takes a minus as money in, 'bank' as money out
    signs = {'card': 'in', 'bank': 'out'}
    said = {k: parse({a['section']: signs[k] if a.get('askAbout') else k for p in parts for a in p}) for k in ('card', 'bank')}
    if any(r['summary'].get('cardOrBank') == 'ask' for r in said.values()):
        said = {k: parse(f'{k} {signs[k]}') for k in said}      # the answer changed where the accounts are cut: ask once, for all of them
        parts = [[a for p in parts for a in p]]
    rows = {k: [(t['date'], t['description'], abs(t['amount'] or 0), t.get('account')) for t in r['transactions']] for k, r in said.items()}
    if rows['card'] != rows['bank'] or len(said['card']['summary'].get('accounts') or []) != len(said['bank']['summary'].get('accounts') or []):
        parts = [[a for p in parts for a in p]]     # the two readings can't be mixed row by row
        mixed = True
    else:
        # rows marked CR and DR come out the same either way: then there is nothing to ask
        mixed = False
        differ = {c.get('account') for c, b in zip(said['card']['transactions'], said['bank']['transactions']) if c['amount'] != b['amount']}
        parts = [p for p in parts if any(a.get('account') in differ for a in p)]
    if not parts:
        res = said[likely]
        for x in [res['summary'], *(res['summary'].get('accounts') or [])]:
            x.pop('cardOrBank', None); x.pop('askAbout', None)
        return _tidy(res)
    sm['cardOrBankParts'] = [{'accounts': [] if mixed else [a['account'] for a in p if a.get('account')],
                              'accountEnding': next((a['accountEnding'] for a in p if a.get('accountEnding')), None) if len(p) == 1 or not mixed else None,
                              **({'signs': True} if all(a.get('askAbout') for a in p) else {})} for p in parts]
    sm['readings'] = {k: _tidy(r) for k, r in said.items()}
    return _tidy(res)


def _tidy(res):
    for a in res['summary'].get('accounts') or []:
        a.pop('label', None); a.pop('title', None)
    return res


def _follows(a, b):
    """Is b the next statement of the same account as a?"""
    return a.get('closingBalance') and a['closingBalance'] == b.get('openingBalance') and (a.get('lastDate') or '') < (b.get('firstDate') or '') and a.get('label') == b.get('label') \
        and not any(a.get(k) and b.get(k) and a[k] != b[k] for k in _WHOSE + ('title',))
