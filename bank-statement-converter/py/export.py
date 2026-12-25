"""Write parsed statements as Excel, CSV, QuickBooks Online CSV, Xero CSV and OFX."""
import csv, io, datetime as dt, re

COLS = ['date', 'description', 'reference', 'debit', 'credit', 'amount', 'balance', 'balanceCheck', 'page', 'note']
HEAD = ['Date', 'Description', 'Reference', 'Debit (money out)', 'Credit (money in)', 'Amount', 'Balance', 'Balance check', 'Page', 'Note']


def _csv(rows, header):
    b = io.StringIO()
    w = csv.writer(b)
    w.writerow(header)
    for r in rows:
        w.writerow(['' if v is None else v for v in r])
    return b.getvalue().encode('utf-8-sig')


def _two(res):
    """Does this file hold several accounts (not several months of one)?"""
    sm = res['summary']
    return sm.get('sectionKind') == 'accounts' and isinstance(sm.get('accounts'), list) and len(sm['accounts']) > 1


def _acct_name(res, k):
    a = next((a for a in res['summary']['accounts'] if a.get('account') == k), {})
    return f"Account {k}" + (f" (ending {a['accountEnding']})" if a.get('accountEnding') else '')


def _extra(files):
    """The File and Account columns: only there when needed to tell rows apart."""
    f, a = len(files) > 1, any(_two(r) for _, r in files)
    return (['File'] if f else []) + (['Account'] if a else []), \
        lambda name, res, t: ([name] if f else []) + ([_acct_name(res, t.get('account')) if _two(res) else ''] if a else [])


def to_csv(files):
    """files: list of (name, result)."""
    head, lead = _extra(files)
    return _csv([lead(n, r, t) + [t.get(c) for c in COLS] for n, r in files for t in r['transactions']], head + HEAD)


def _day(d):
    return dt.date.fromisoformat(d) if d else None


def _names_differ(a, b):
    """'checking 70' and 'savings 1', as py/bankparse.py names two accounts of one member. A number is only compared with a number and a word with a word."""
    if not a or not b:
        return False
    (na, wa), (nb, wb) = (((re.search(r'\S*\d\S*$|\b[A-Z]$', x) or [None])[0], re.sub(r'\W*(\S*\d\S*|\b[A-Z])$', '', x)) for x in (a, b))
    return bool(na and nb and na != nb or wa and wb and wa != wb)


def _banks_differ(a, b):
    """'north valley credit union' and 'south valley credit union'. 'Chase' and 'JPMorgan Chase Bank' can be one: a name that only says less, or says 'N.A.' behind it, is no other bank."""
    legal = {'na', 'the', 'ltd', 'plc', 'inc', 'limited', 'member', 'fdic', 'ncua', 'fsb', 'company', 'co', 'and'}
    a, b = ([w for w in (x or '').split() if w not in legal] for x in (a, b))
    return bool(a and b and a != b)


def by_account(files):
    """One entry per account: [{'file', 'names', 'txs', 'summary', 'card', 'part'}]. Accounts in one PDF stay apart.
    Files are joined only when they are months of the same account: one file's closing balance is the next one's opening balance. When that can't be seen, they stay apart."""
    units = []
    for no, (name, res) in enumerate(files):       # two files can have one name
        sm = res['summary']
        if _two(res):
            some = any(a.get('currency') for a in sm['accounts'])
            for a in sm['accounts']:
                txs = [t for t in res['transactions'] if t.get('account') == a['account']]
                if txs:
                    units.append({'files': {no}, 'names': [name], 'parts': [[name, a['account']]], 'txs': txs, 'summary': {**a, 'currency': a.get('currency') or (None if some else sm.get('currency'))},
                                  'card': (a.get('statementType') or sm.get('statementType')) == 'credit card', 'part': a['account']})
        elif res['transactions']:
            s2 = dict(sm)
            if sm.get('sectionKind') == 'periods':
                ps = sorted((a for a in sm['accounts'] if a.get('lastDate')), key=lambda a: a['lastDate'])
                if ps:
                    s2['openingBalance'], s2['closingBalance'] = ps[0].get('openingBalance'), ps[-1].get('closingBalance')
            units.append({'files': {no}, 'names': [name], 'parts': [[name, None]], 'txs': list(res['transactions']), 'summary': s2, 'card': sm.get('statementType') == 'credit card', 'part': None})
    units.sort(key=lambda u: u['summary'].get('firstDate') or '')
    out = []
    for u in units:
        b, best = u['summary'], None
        bf = files[min(u['files'])][1]['summary']
        for g in out:
            a = g['summary']
            if a.get('keepApart') or b.get('keepApart') or g['card'] != u['card'] or a.get('currency') != b.get('currency'):
                continue
            same = a.get('accountEnding') and a['accountEnding'] == b.get('accountEnding') and a.get('accountCheck') and a['accountCheck'] == b.get('accountCheck') and a.get('accountName') == b.get('accountName')
            if not same and g['files'] & u['files']:
                continue        # 'Primary Checking' and 'Vacation Checking' of one file: read as two accounts, so they stay two
            all_ = [files[n][1]['summary'] for n in sorted(g['files'])]        # every file of the group counts: a bank that only the second one names is its bank too
            if any(af.get('bankNo') and bf.get('bankNo') and af['bankNo'] != bf['bankNo'] or _banks_differ(af.get('bankName'), bf.get('bankName')) for af in all_):
                continue        # two banks
            if not (a.get('accountEnding') and b.get('accountEnding')) and not any(af.get('bankName') and bf.get('bankName') for af in all_) and not g['part'] and not u['part'] and any(af.get('heading') != bf.get('heading') for af in all_):
                continue        # one prints no number, and another name stands at the top: a balance alone doesn't join them
            if a.get('accountCheck') and b.get('accountCheck') and a['accountCheck'] != b['accountCheck']:
                continue        # the same last four digits, but another number
            if _names_differ(a.get('accountName'), b.get('accountName')):
                continue        # 'Everyday Checking - Share 70' and 'Reserve Savings - Share 01' of one member
            if a.get('accountKind') and b.get('accountKind') and a['accountKind'] != b['accountKind']:
                continue
            if a.get('accountWords') and b.get('accountWords') and a['accountWords'] != b['accountWords']:
                continue        # 'Membership Savings' and 'Holiday Savings' under one member number
            if not (a.get('lastDate') and b.get('firstDate')):
                continue
            gap = (_day(b['firstDate']) - _day(a['lastDate'])).days
            na, nb = a.get('accountEnding'), b.get('accountEnding')
            chain = a.get('closingBalance') is not None and b.get('openingBalance') is not None and abs(a['closingBalance'] - b['openingBalance']) < 0.006 and -3 <= gap <= 62
            # members of a credit union can have one number for several accounts, so the number alone proves nothing: the balances must follow on.
            # Two accounts can both stand at zero: that alone proves nothing either
            if (chain and (abs(a['closingBalance']) > 0.005 or na and na == nb and a.get('accountName') and a['accountName'] == b.get('accountName')) and not (na and nb and na != nb)):
                best = g
                if chain:
                    break
        if best:
            a = best['summary']
            best['names'] += [n for n in u['names'] if n not in best['names']]; best['txs'] += u['txs']; best['parts'] += u['parts']; best['files'] |= u['files']
            best['summary'] = {**a, 'lastDate': max(a['lastDate'], b.get('lastDate') or ''), 'closingBalance': b.get('closingBalance'),
                               'accountEnding': a.get('accountEnding') or b.get('accountEnding'), 'accountCheck': a.get('accountCheck') or b.get('accountCheck'), 'accountName': a.get('accountName') or b.get('accountName'), 'accountWords': a.get('accountWords') or b.get('accountWords'), 'accountKind': a.get('accountKind') or b.get('accountKind')}
        else:
            out.append(u)
    out.sort(key=lambda u: (min(u['files']), u['part'] or 0))
    return out


def _stem(n):
    return re.sub(r'\.[^.]+$', '', n)


def _names(groups, files):
    out, used = [], set()
    for i, g in enumerate(groups, 1):
        if len(groups) == 1:
            base = _stem(files[0][0]) if len(files) == 1 else 'statements'
        else:
            base = _stem(g['names'][0]) + (f"-and-{len(g['names']) - 1}-more" if len(g['names']) > 1 else '')
            if g['part']:
                base += f"-account-{g['part']}"
        while base in used:
            base += f'-{i}'
        used.add(base)
        out.append(base)
    return out


def _posted(txs):
    """Pending rows may still change or vanish, and come back on the next statement: books must not get them twice."""
    return [t for t in txs if not t.get('pending')]


def _plain(s):
    """Can the letters most OFX files are written in hold this text?"""
    try:
        s.encode('cp1252'); return True
    except UnicodeEncodeError:
        return False


def notes(files, fmt):
    """What the buyer has to know about the files just saved: a list of sentences."""
    out = []
    groups = by_account(files)
    wait = sum(len(g['txs']) - len(_posted(g['txs'])) for g in groups)
    if wait and fmt in ('quickbooks', 'xero', 'ofx'):
        out.append(f"{wait} pending row{'s are' if wait > 1 else ' is'} left out: {'they' if wait > 1 else 'it'} will be on the next statement once posted.")
    if fmt != 'ofx':
        return out
    names = _names(groups, files)
    lost = sum(1 for g in groups for t in _posted(g['txs']) if t['amount'] is None or not t['date'])
    if lost:
        out.append(f"{lost} row{'s' if lost > 1 else ''} without a readable amount or date {'are' if lost > 1 else 'is'} not in the OFX file: add {'them' if lost > 1 else 'it'} by hand.")
    if any(not _plain((t.get('description') or '') + (t.get('reference') or '')) for g in groups for t in _posted(g['txs'])):
        out.append('Some descriptions have letters that older programs cannot read from an OFX file: compare a few names after the import, or use the CSV.')
    unk = [n + '.ofx' for n, g in zip(names, groups) if not g['summary'].get('currency')]
    if unk:
        out.append("We couldn't tell the currency from the statement, so " + ('the OFX file says' if len(groups) == 1 else ' and '.join(unk[:3]) + (f' and {len(unk) - 3} more' if len(unk) > 3 else '')
                   + (' say' if len(unk) > 1 else ' says')) + ' US dollars.')
    return out


def overview(files):
    """What the reader compares with the top of the statement before anything is saved: one entry for each account we found."""
    out = []
    for g in by_account(files):
        s, txs = g['summary'], _posted(g['txs'])
        days = sorted(t['date'] for t in txs if t['date'])
        out.append({'names': g['names'], 'parts': g['parts'], 'ending': s.get('accountEnding'), 'name': s.get('accountName'), 'kind': s.get('accountKind'), 'card': g['card'], 'currency': s.get('currency'),
                    'first': days[0] if days else None, 'last': days[-1] if days else None, 'rows': len(txs), 'pending': len(g['txs']) - len(txs),
                    'in': round(sum(max(t['amount'] or 0, 0) for t in txs), 2), 'out': round(sum(max(-(t['amount'] or 0), 0) for t in txs), 2)})
    return out


def import_files(files, fmt):
    """QuickBooks, Xero and OFX files hold one account each: [(file name, bytes)], one per account (QuickBooks: per
    1,000 lines too). fmt: 'quickbooks', 'xero' or 'ofx'. Pending rows are left out."""
    groups, out, ids = by_account(files), [], set()
    ends = {'quickbooks': '-quickbooks', 'xero': '-xero', 'ofx': ''}[fmt]
    ext = '.ofx' if fmt == 'ofx' else '.csv'
    for i, (base, g) in enumerate(zip(_names(groups, files), groups), 1):
        g = {**g, 'txs': _posted(g['txs'])}
        if fmt == 'quickbooks':
            parts = to_quickbooks_csv_parts(g['txs'])
            out += [(base + ends + (f'-part{k}' if len(parts) > 1 else '') + ext, x) for k, x in enumerate(parts, 1)]
        elif fmt == 'xero':
            out.append((base + ends + ext, to_xero_csv(g['txs'])))
        else:
            no = g['summary'].get('accountEnding') or '0000'
            if no in ids:
                no += f'-{i}'       # two accounts must never share an id: the importing program would merge them
            ids.add(no)
            out.append((base + ext, to_ofx(g['txs'], {**g['summary'], 'accountEnding': no}, g['card'])))
    return out


def _mdy(d):
    return f'{d[5:7]}/{d[8:10]}/{d[0:4]}' if d else ''


def _dmy(d):
    return f'{d[8:10]}/{d[5:7]}/{d[0:4]}' if d else ''


def to_quickbooks_csv(txs):
    """QuickBooks Online bank upload, 3-column format: Date, Description, Amount (money out negative)."""
    # Intuit: leave cells that would only hold a zero blank
    return _csv([[_mdy(t['date']), t['description'], f"{t['amount']:.2f}" if t['amount'] else ''] for t in txs],
                ['Date', 'Description', 'Amount'])


QBO_MAX_ROWS = 999  # QuickBooks Online takes up to 1,000 lines per upload, header included


QBO_MAX_BYTES = 340 * 1024  # and 350 KB per file


def to_quickbooks_csv_parts(txs, limit=QBO_MAX_ROWS, max_bytes=QBO_MAX_BYTES):
    """QuickBooks CSV split into files QuickBooks Online accepts in one upload each
    (at most `limit` rows and `max_bytes` per file)."""
    txs = list(txs)
    parts, i = [], 0
    while True:
        n = min(limit, len(txs) - i)
        out = to_quickbooks_csv(txs[i:i + n])
        while n > 1 and len(out.encode('utf-8') if isinstance(out, str) else out) > max_bytes:
            n = n * 3 // 4
            out = to_quickbooks_csv(txs[i:i + n])
        parts.append(out)
        i += n
        if i >= len(txs):
            return parts


def to_xero_csv(txs):
    """Xero bank statement import: Date, Amount, Payee, Description, Reference."""
    return _csv([[_dmy(t['date']), f"{t['amount']:.2f}" if t['amount'] is not None else '', '', t['description'], t.get('reference') or '']
                 for t in txs], ['*Date', '*Amount', 'Payee', 'Description', 'Reference'])


def _esc(s):
    return (s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')[:255]


def _own_money(txs, op, bal):
    """Does this card statement already print its debt as a negative balance? Then a payment raises it."""
    up = down = 0
    prev = op
    for t in txs:
        b, a = t.get('balance'), t['amount']
        if b is not None and prev is not None and a:
            up += abs(prev + a - b) < 0.006; down += abs(prev - a - b) < 0.006
        prev = b
    if up != down:
        return up > down
    net = sum(t['amount'] or 0 for t in txs)
    if op is not None and abs(net) > 0.006:
        return abs(op + net - bal) < 0.006
    return bal < 0


def to_ofx(txs, summary, card=False):
    """OFX 1.02 (SGML). Imports into Xero, Wave, GnuCash, YNAB, Actual Budget. Quicken/QB Desktop want bank-issued QFX/QBO.
    One account per file."""
    now = dt.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    d0 = (summary.get('firstDate') or '').replace('-', '') or now[:8]
    d1 = (summary.get('lastDate') or '').replace('-', '') or now[:8]
    body = []
    for i, t in enumerate(txs):
        if t['amount'] is None or not t['date']:
            continue
        a = t['amount']
        typ = 'CHECK' if re.match(r'^(check|chq|cheque)\b', t['description'], re.I) else ('CREDIT' if a > 0 else 'DEBIT')
        no = next(iter(re.findall(r'(?<!\w)\d{1,12}(?!\w)', str(t.get('reference') or ''))), None)        # '1001 00012348912': the check's own number stands first, the bank's reference behind it
        body.append('<STMTTRN>\n<TRNTYPE>%s\n<DTPOSTED>%s120000\n<TRNAMT>%.2f\n<FITID>%s%04d\n%s<NAME>%s\n<MEMO>%s\n</STMTTRN>' % (
            typ, t['date'].replace('-', ''), a, t['date'].replace('-', ''), i + 1,
            ('<CHECKNUM>%s\n' % _esc(no)) if no and typ == 'CHECK' else '',
            _esc(t['description'][:32]), _esc(t['description'])))
    bal = summary.get('closingBalance')
    cur = summary.get('currency') or 'USD'
    acctid = _esc(summary.get('accountEnding') or '0000')
    op, net = summary.get('openingBalance'), sum(t['amount'] or 0 for t in txs)
    if card and bal is not None and bal > 0 and _own_money(txs, op, bal):
        bal = None      # it falls with every purchase: the credit that is left, or too much paid. Not a debt, and nothing shows which
    if card and bal is not None and not _own_money(txs, op, bal):
        # OFX wants a card's debt as a negative balance; the statement prints it as a positive one
        bal = 0.0 - bal
    # no closing balance printed: leave it out, never make one up
    ledger = '<LEDGERBAL>\n<BALAMT>%.2f\n<DTASOF>%s120000\n</LEDGERBAL>\n' % (bal, d1) if bal is not None else ''
    named = summary.get('accountName') or ''
    kind = summary.get('accountKind') or ('SAVINGS' if re.match(r'savings\b', named) else 'MONEYMRKT' if re.match(r'money\s+market', named) else 'CHECKING')
    if card:
        acct = '<CCACCTFROM>\n<ACCTID>' + acctid + '\n</CCACCTFROM>\n'
        wrap = ('<CREDITCARDMSGSRSV1>\n<CCSTMTTRNRS>\n<TRNUID>1\n<STATUS>\n<CODE>0\n<SEVERITY>INFO\n</STATUS>\n<CCSTMTRS>\n<CURDEF>' + cur + '\n' + acct,
                '</CCSTMTRS>\n</CCSTMTTRNRS>\n</CREDITCARDMSGSRSV1>\n')
    else:
        acct = '<BANKACCTFROM>\n<BANKID>000000000\n<ACCTID>' + acctid + '\n<ACCTTYPE>' + kind + '\n</BANKACCTFROM>\n'
        wrap = ('<BANKMSGSRSV1>\n<STMTTRNRS>\n<TRNUID>1\n<STATUS>\n<CODE>0\n<SEVERITY>INFO\n</STATUS>\n<STMTRS>\n<CURDEF>' + cur + '\n' + acct,
                '</STMTRS>\n</STMTTRNRS>\n</BANKMSGSRSV1>\n')
    plain = _plain(''.join(body) + acctid)
    head = ('OFXHEADER:100\nDATA:OFXSGML\nVERSION:102\nSECURITY:NONE\nENCODING:' + ('USASCII\nCHARSET:1252' if plain else 'UTF-8\nCHARSET:NONE') + '\nCOMPRESSION:NONE\nOLDFILEUID:NONE\nNEWFILEUID:NONE\n\n'
            '<OFX>\n<SIGNONMSGSRSV1>\n<SONRS>\n<STATUS>\n<CODE>0\n<SEVERITY>INFO\n</STATUS>\n<DTSERVER>%s\n<LANGUAGE>ENG\n</SONRS>\n</SIGNONMSGSRSV1>\n' % now)
    out = head + wrap[0] + '<BANKTRANLIST>\n<DTSTART>%s120000\n<DTEND>%s120000\n' % (d0, d1) + '\n'.join(body) + '\n</BANKTRANLIST>\n' + ledger + wrap[1] + '</OFX>\n'
    return out.encode('cp1252' if plain else 'utf-8')       # 'ŻÓŁTY SKLEP' keeps its letters


def to_xlsx(files):
    """files: list of (name, result). One 'Transactions' sheet for all files, one 'Summary' sheet."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = Workbook()
    ws = wb.active
    ws.title = 'Transactions'
    head, lead = _extra(files)
    off = len(head)
    ws.append(head + HEAD)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='2F6F4F')
    red = PatternFill('solid', fgColor='F8D7DA')
    for name, res in files:
        for t in res['transactions']:
            row = [t.get(c) for c in COLS]
            if row[0]:
                row[0] = dt.date.fromisoformat(row[0])
            ws.append(lead(name, res, t) + row)
            r = ws.max_row
            for c in ws[r]:
                if c.data_type == 'f':
                    c.data_type = 's'       # text that starts with '=' is text, not a formula
            ws.cell(r, 1 + off).number_format = 'yyyy-mm-dd'
            for k in (4, 5, 6, 7):
                ws.cell(r, k + off).number_format = '#,##0.00;[Red]-#,##0.00'
            if t.get('balanceCheck') == 'mismatch':
                for k in range(1, len(row) + 1 + off):
                    ws.cell(r, k).fill = red
    widths = [28 if h == 'File' else 24 for h in head] + [12, 46, 14, 16, 16, 14, 14, 13, 6, 40]
    for i, w in enumerate(widths):
        ws.column_dimensions[ws.cell(1, i + 1).column_letter].width = w
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    s = wb.create_sheet('Summary')
    keys = ['pages', 'ocrPages', 'statementType', 'firstDate', 'lastDate', 'transactions', 'openingBalance', 'totalCredits',
            'totalDebits', 'closingBalance', 'netChange', 'difference', 'reconciled', 'rowsFailingBalanceCheck']
    # entries that stand in two files are saved once: the statement's own count and what this file holds then differ
    held = lambda res, acc=None: sum(1 for t in res['transactions'] if acc is None or t.get('account') == acc)
    fewer = any(held(res) != res['summary'].get('transactions', held(res)) for _, res in files)
    s.append(['File'] + keys + (['rowsSavedHere'] if fewer else []))
    for c in s[1]:
        c.font = Font(bold=True)
    for name, res in files:
        sm = res['summary']
        s.append([name] + [sm.get(k) for k in keys] + ([held(res)] if fewer else []))
        if _two(res):
            for a in sm['accounts']:
                s.append([f"{name}: {_acct_name(res, a['account'])}"] + [a.get(k) for k in keys] + ([held(res, a['account'])] if fewer else []))
    for row in s.iter_rows():
        for c in row:
            if c.data_type == 'f':
                c.data_type = 's'
    s.append([])
    s.append(['reconciled = opening balance + every transaction = closing balance, and every printed running balance matches. '
              'Rows that fail the check are highlighted red on the Transactions sheet.'])
    s.column_dimensions['A'].width = 30
    lg = wb.create_sheet('Review log')
    lg.append(['File', 'SHA-256 of source file', 'Size (bytes)', 'Pages', 'Transactions', 'Rows failing balance check',
               'Balance check', 'Converted (UTC)', 'Reviewed by', 'Review date', 'Notes'])
    for c in lg[1]:
        c.font = Font(bold=True)
    for name, res in files:
        sm = res['summary']
        rec = sm.get('reconciled')
        chk = 'balances match' if rec is True else ('mismatch: see red rows' if rec is False else 'not checked (no balances found)')
        if sm.get('checks'):        # the page's own words about what was shown, compared or answered
            chk = ('The rows do not add up to the printed balances. ' if rec is False else '') + '. '.join(sm['checks'])
        if sm.get('cardOrBank') in ('card', 'bank'):
            chk += '; credit card or bank account: as you answered'
        elif sm.get('cardOrBank') == 'signs':
            chk += '; what a minus means on this card: as you answered'
        lg.append([name, sm.get('sourceSha256'), sm.get('sourceBytes'), sm.get('pages'), sm.get('transactions'),
                   sm.get('rowsFailingBalanceCheck'), chk, sm.get('convertedAt'), None, None, None])
    lg.append([])
    lg.append(['The SHA-256 identifies which file was converted (compare it with sha256sum or Get-FileHash). '
               'It does not prove the statement is genuine. The balance check cannot catch a wrong date or description, '
               'or rows on statements that print no running balance. Review every row before relying on it.'])
    for col, w in zip('ABCDEFGHIJK', (30, 66, 12, 7, 12, 14, 24, 21, 14, 12, 30)):
        lg.column_dimensions[col].width = w
    b = io.BytesIO(); wb.save(b)
    return b.getvalue()
