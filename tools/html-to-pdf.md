# HTML to PDF API (templates + JSON data)

How-to with a real run: https://rentleyai.com/html-to-pdf-api.html

An HTML template with Mustache placeholders plus an array of JSON rows in; one PDF per row out, each with a download link. Or plain HTML, or public web page URLs, printed to PDF. Real Chromium print (Playwright), so any CSS works, including @page, web fonts and page breaks. A4/Letter/Legal/A3/A5/Tabloid, landscape, margins, "Page N of M" footers or your own header/footer HTML.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~html-to-pdf/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $0.002 per PDF ($0.00175 Silver, $0.0015 Gold and up). Failed pages are free. + $0.00005 per run start.
- **Speed (measured 9 Dec 2026):** about 0.65 s per invoice PDF after a ~10 s browser start; a 173-page web page in 24 s end to end.
- **Good for:** invoices, receipts, certificates, reports and letters from spreadsheet rows or app data; n8n/Make/Zapier PDF steps; AI agents that write HTML and need a PDF link.
- **Not supported:** pages behind a login; visual template editor (you write HTML).
- **Store page:** https://apify.com/rentley/html-to-pdf
- **n8n template:** https://rentleyai.com/templates/n8n-sheet-rows-to-invoice-pdfs.json (Google Sheet rows to invoice PDFs, link written back to each row)
- **n8n community node:** `n8n-nodes-rentley` on npm (https://www.npmjs.com/package/n8n-nodes-rentley). Self-hosted n8n: Settings, Community Nodes, Install, enter `n8n-nodes-rentley`. Adds a Rentley node with HTML to PDF and free PDF to Markdown.

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~html-to-pdf/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"template": "<h1>Invoice {{number}}</h1><p>Total: {{total}}</p>", "data": [{"number": "INV-1", "total": "$10"}, {"number": "INV-2", "total": "$25"}], "fileName": "invoice-{{number}}"}'
```

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `template` | string | none | HTML with Mustache placeholders (`{{field}}`, `{{a.b}}`, `{{#list}}...{{/list}}`). Used with `data`. |
| `data` | array of objects | none | One PDF per object, rendered through `template`. |
| `html` | string | none | Plain HTML for one PDF (ignored when `template` is set). |
| `url` | array of strings | none | Public pages to print, one PDF each. Can be combined with html/template. |
| `fileName` | string | `document-0001` | File name pattern, placeholders allowed (`invoice-{{number}}`). URLs are named from host + path. |
| `format` | string | `A4` | A4, Letter, Legal, A3, A5, Tabloid. |
| `landscape` | boolean | false | Landscape pages. |
| `marginTop` / `marginRight` / `marginBottom` / `marginLeft` | string | 15mm / 12mm / 15mm / 12mm | CSS lengths. |
| `pageNumbers` | boolean | false | "Page N of M" footer. |
| `headerHtml` / `footerHtml` | string | none | Your own header/footer; classes `pageNumber`, `totalPages`, `date`, `title`, `url`. |
| `printBackground` | boolean | true | Print background colours and images. |
| `scale` | number | 1 | 0.1 to 2. |
| `css` | string | none | Extra CSS added to every page. |
| `mediaType` | string | `print` | `print` or `screen` CSS. |
| `waitUntil` | string | `networkidle` | `load`, `domcontentloaded` or `networkidle`. |
| `delayMs` | integer | 0 | Extra wait before printing (max 30 s). |
| `pageRanges` | string | all | e.g. `1-3, 5`. |
| `concurrency` | integer | 3 | PDFs rendered at once (max 8). |
| `timeoutSecs` | integer | 60 | Per page load. |

Up to 2,000 PDFs per run.

## Output (one item per PDF)

| Field | What it is |
|---|---|
| `index`, `fileName`, `source`, `url` | Row number, PDF name, `html` or `url`, the page URL |
| `ok`, `error` | Success flag and the reason on failure (not billed) |
| `pdfUrl`, `pdfKey` | Download link and key-value store record key |
| `pages`, `bytes`, `ms`, `title`, `status` | Page count, size, render time, page title, HTTP status |

Example (real result, 9 Dec 2026):

```json
{"index": 0, "fileName": "invoice-INV-1001.pdf", "source": "html", "ok": true, "pages": 1, "bytes": 20532, "ms": 651,
 "pdfUrl": "https://api.apify.com/v2/key-value-stores/.../records/pdf-0001?signature=..."}
```

## From an AI agent

MCP server URL `https://mcp.apify.com?tools=rentley/html-to-pdf` (tool `rentley--html-to-pdf`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/html-to-pdf`.

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=html-to-pdf. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"html-to-pdf","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
