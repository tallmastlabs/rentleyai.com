# PDF to Markdown & Text API (with table extraction)

PDF, scanned-PDF or image links in. Default: every page comes back as markdown and plain text, with headings, lists and tables kept as markdown tables, one item per page (good for LLMs and RAG). With `outputFormat: "tables"`: every table found comes back as rows (JSON), CSV and markdown. Text PDFs are read from the text layer (exact numbers); scanned pages and photos go through Tesseract OCR with table detection. No LLM, deterministic output.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~pdf-tables/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** markdown mode $0.002 per text PDF up to 50 pages ($0.001 each for pages 1-2, pages 3-50 free, then $0.001 per 25 more pages; a 100-page PDF is $0.004), $0.003 per scanned page or image (OCR). Tables mode $0.002 per text-PDF page with a table, $0.005 per scanned page with a table. Blank pages, failed downloads and unreadable files are free. Silver plan 12.5% off, Gold and up 25% off. + $0.00005 per GB of run memory per run.
- **Good for:** PDF to markdown for LLM/RAG ingestion with tables intact; turning report, budget, statement and invoice tables into spreadsheets; feeding table data to an LLM as markdown; bulk PDF-to-CSV.
- **Store page:** https://apify.com/rentley/pdf-tables

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~pdf-tables/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"urls": ["https://raw.githubusercontent.com/camelot-dev/camelot/master/docs/_static/pdf/foo.pdf"]}'
```

## Use it from an AI agent (MCP)

Add `https://mcp.apify.com?tools=rentley/pdf-tables` as a remote MCP server (Streamable HTTP). It loads one tool, `rentley--pdf-tables`, and signs in with Apify OAuth, or send `Authorization: Bearer <APIFY_TOKEN>`. Claude Code: `claude mcp add apify "https://mcp.apify.com?tools=rentley/pdf-tables" -t http`. Each call runs on the caller's own Apify account.

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `urls` | array of string | required | Public links to PDFs (text or scanned) or images (PNG, JPG, WebP, TIFF). Up to 60 MB each. Scanned pages are read in page mode at 300 dpi, so side-by-side columns stay apart. |
| `outputFormat` | string (markdown / tables) | "markdown" | markdown: one item per page with `markdown`, `text`, `tableCount`, `wordCount`. tables: one item per table with rows, CSV and markdown. |
| `pages` | string | all | Pages to read, e.g. "1-3,7". |
| `ocr` | string (auto / always / never) | "auto" | Auto runs OCR only on pages without a text layer. |
| `languages` | array (eng, deu, fra, spa, por, ita, nld) | ["eng"] | OCR languages. |
| `maxPagesPerFile` | integer | 50 | Stop reading a file after this many pages. |

## Output in markdown mode (one item per page)

```json
{"url": "https://.../foo.pdf", "page": 1, "method": "text-layer", "tableCount": 1, "wordCount": 424, "markdown": "## 2.1 Savings ...\n|Cycle Name|KI (1/km)|...|\n|---|---|...|", "text": "2.1 Savings ..."}
```

## Output in tables mode (one item per table)

`url`, `page`, `tableIndex`, `method` (text-layer/lines, text-layer/text or ocr), `rowCount`, `columnCount`, `header`, `rows` (array of arrays of strings), `csv`, `markdown`. Failed links come back as `{url, error}` and are not charged. Key-value record `SUMMARY` counts files, pages, tables and failures.

## Limits

- Best on tables with ruling lines or clear column gaps. Dense sub-columns without lines can come back stacked in one cell.
- OCR accuracy depends on scan quality; check OCR numbers before relying on them.
- Public links only; password-protected PDFs are skipped.

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=pdf-tables. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"pdf-tables","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
