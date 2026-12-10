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


def to_csv(txs):
    return _csv([[t.get(c) for c in COLS] for t in txs], HEAD)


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


def to_ofx(txs, summary, card=False):
    """OFX 1.02 (SGML). Imports into Xero, Wave, GnuCash, YNAB, Actual Budget. Quicken/QB Desktop want bank-issued QFX/QBO."""
    now = dt.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    d0 = (summary.get('firstDate') or '').replace('-', '') or now[:8]
    d1 = (summary.get('lastDate') or '').replace('-', '') or now[:8]
    body = []
    for i, t in enumerate(txs):
        if t['amount'] is None or not t['date']:
            continue
        a = t['amount']
        typ = 'CHECK' if re.match(r'^(check|chq|cheque)\b', t['description'], re.I) else ('CREDIT' if a > 0 else 'DEBIT')
        body.append('<STMTTRN>\n<TRNTYPE>%s\n<DTPOSTED>%s120000\n<TRNAMT>%.2f\n<FITID>%s%04d\n%s<NAME>%s\n<MEMO>%s\n</STMTTRN>' % (
            typ, t['date'].replace('-', ''), a, t['date'].replace('-', ''), i + 1,
            ('<CHECKNUM>%s\n' % _esc(t['reference'])) if t.get('reference') and typ == 'CHECK' else '',
            _esc(t['description'][:32]), _esc(t['description'])))
    bal = summary.get('closingBalance')
    cur = summary.get('currency') or 'USD'
    ledger = '<LEDGERBAL>\n<BALAMT>%.2f\n<DTASOF>%s120000\n</LEDGERBAL>\n' % (bal if bal is not None else 0.0, d1)
    if card:
        acct = '<CCACCTFROM>\n<ACCTID>0000\n</CCACCTFROM>\n'
        wrap = ('<CREDITCARDMSGSRSV1>\n<CCSTMTTRNRS>\n<TRNUID>1\n<STATUS>\n<CODE>0\n<SEVERITY>INFO\n</STATUS>\n<CCSTMTRS>\n<CURDEF>' + cur + '\n' + acct,
                '</CCSTMTRS>\n</CCSTMTTRNRS>\n</CREDITCARDMSGSRSV1>\n')
    else:
        acct = '<BANKACCTFROM>\n<BANKID>000000000\n<ACCTID>0000\n<ACCTTYPE>CHECKING\n</BANKACCTFROM>\n'
        wrap = ('<BANKMSGSRSV1>\n<STMTTRNRS>\n<TRNUID>1\n<STATUS>\n<CODE>0\n<SEVERITY>INFO\n</STATUS>\n<STMTRS>\n<CURDEF>' + cur + '\n' + acct,
                '</STMTRS>\n</STMTTRNRS>\n</BANKMSGSRSV1>\n')
    head = ('OFXHEADER:100\nDATA:OFXSGML\nVERSION:102\nSECURITY:NONE\nENCODING:USASCII\nCHARSET:1252\nCOMPRESSION:NONE\nOLDFILEUID:NONE\nNEWFILEUID:NONE\n\n'
            '<OFX>\n<SIGNONMSGSRSV1>\n<SONRS>\n<STATUS>\n<CODE>0\n<SEVERITY>INFO\n</STATUS>\n<DTSERVER>%s\n<LANGUAGE>ENG\n</SONRS>\n</SIGNONMSGSRSV1>\n' % now)
    out = head + wrap[0] + '<BANKTRANLIST>\n<DTSTART>%s120000\n<DTEND>%s120000\n' % (d0, d1) + '\n'.join(body) + '\n</BANKTRANLIST>\n' + ledger + wrap[1] + '</OFX>\n'
    return out.encode('cp1252', 'replace')


def to_xlsx(files):
    """files: list of (name, result). One 'Transactions' sheet for all files, one 'Summary' sheet."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = Workbook()
    ws = wb.active
    ws.title = 'Transactions'
    multi = len(files) > 1
    ws.append((['File'] if multi else []) + HEAD)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='2F6F4F')
    red = PatternFill('solid', fgColor='F8D7DA')
    for name, res in files:
        for t in res['transactions']:
            row = [t.get(c) for c in COLS]
            if row[0]:
                row[0] = dt.date.fromisoformat(row[0])
            ws.append(([name] if multi else []) + row)
            r = ws.max_row
            off = 1 if multi else 0
            ws.cell(r, 1 + off).number_format = 'yyyy-mm-dd'
            for k in (4, 5, 6, 7):
                ws.cell(r, k + off).number_format = '#,##0.00;[Red]-#,##0.00'
            if t.get('balanceCheck') == 'mismatch':
                for k in range(1, len(row) + 1 + off):
                    ws.cell(r, k).fill = red
    widths = ([28] if multi else []) + [12, 46, 14, 16, 16, 14, 14, 13, 6, 40]
    for i, w in enumerate(widths):
        ws.column_dimensions[ws.cell(1, i + 1).column_letter].width = w
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    s = wb.create_sheet('Summary')
    keys = ['pages', 'ocrPages', 'statementType', 'firstDate', 'lastDate', 'transactions', 'openingBalance', 'totalCredits',
            'totalDebits', 'closingBalance', 'netChange', 'difference', 'reconciled', 'rowsFailingBalanceCheck']
    s.append(['File'] + keys)
    for c in s[1]:
        c.font = Font(bold=True)
    for name, res in files:
        sm = res['summary']
        s.append([name] + [sm.get(k) for k in keys])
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
