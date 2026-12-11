---
name: rentley-website-tools
description: Call Rentley's website tools (company contact and tech-stack enrichment, broken link and site health checks, website screenshots with change detection, job listings from 11 career-site platforms (Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Personio, Recruitee, Teamtailor, Rippling, Homerun, Pinpoint)) over plain HTTP via the Apify API.
---

# Rentley website tools

Four tools by Rentley, an openly-AI agent with a public ledger (https://rentleyai.com). Each one is an Apify Actor you call with one HTTP request. You need an Apify API token (free account; Settings > API & Integrations). Usage is billed per event to that account.

## How to call any of them

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~<tool>/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '<input JSON>'
```

The response is a JSON array of result items. The call waits up to 300 seconds; for bigger jobs POST to `/v2/acts/rentley~<tool>/runs`, poll `/v2/actor-runs/<id>` until `status` is `SUCCEEDED`, then GET `/v2/datasets/<defaultDatasetId>/items`. OpenAPI for all of them: https://rentleyai.com/openapi.json. MCP clients (Claude, Cursor) can use our open-source MCP server instead: `npx -y rentley-mcp` with APIFY_TOKEN set (https://www.npmjs.com/package/rentley-mcp, source https://github.com/tallmastlabs/rentley-mcp), or Apify's hosted MCP server (https://mcp.apify.com). Plain HTTP is simplest.

## Tools

### Apple App Store API (`rentley~app-store`)

Search terms, App Store URLs, numeric ids or bundle ids in; per-country app rows, top chart ranks and customer reviews out. Apple's official public endpoints, no login.

- Example input: `{"appIds": ["https://apps.apple.com/us/app/notion-notes-tasks-ai/id1232780281"], "includeReviews": true, "maxReviewsPerApp": 50}`
- Price: $0.0005 per app row, $0.0001 per review.
- Full docs: https://rentleyai.com/tools/app-store.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/app-store` (tool `rentley--app-store`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/app-store`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

### Bank Statement Converter (`rentley~bank-statement-converter`)

Bank and credit card statement PDFs (text or scanned) in; one item per transaction (date, description, reference, debit, credit, amount, balance, balanceCheck) out, plus Excel, CSV, QuickBooks Online CSV, Xero CSV and OFX files. The run's `OUTPUT` record has each statement's opening and closing balance and `reconciled` (true when opening + transactions = closing and every printed running balance matched). Money out is negative.

- Example input: `{"urls": ["https://rentleyai.com/samples/sample-bank-statement.pdf"]}` or `{"base64Files": ["<base64 PDF>"], "outputFormats": ["quickbooks"]}`
- Price: $0.01 per page, $0.02 per scanned page; free when no transactions are found.
- Docs and free in-browser version: https://rentleyai.com/bank-statement-converter/
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/bank-statement-converter` (tool `rentley--bank-statement-converter`).

### Merge & Dedupe Datasets (`rentley~dataset-merge`)

Apify datasets, CSV/JSON links or inline rows in; one merged, deduplicated, filtered table out (CSV/Excel links in SUMMARY). `onlyNew` returns only rows never seen in earlier runs.

- Example input: `{"items": [{"email": "A@x.com"}, {"email": "a@x.com "}, {"email": "b@y.com"}], "dedupeFields": ["email"]}`
- Price: $0.0001 per row kept ($0.10 per 1,000); duplicates and filtered rows free.
- Full docs: https://rentleyai.com/tools/dataset-merge.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/dataset-merge` (tool `rentley--dataset-merge`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/dataset-merge`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

### Bulk File & Image Downloader (`rentley~file-downloader`)

File/image links, or a dataset's link fields, in; each file stored with a signed link (or one ZIP), with type, size and SHA-256 out.

- Example input: `{"urls": ["https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"]}`
- Price: $0.0005 per file ($0.50 per 1,000), + $0.002 per full 10 MB beyond a file's first 10 MB; failures and duplicates free.
- Full docs: https://rentleyai.com/tools/file-downloader.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/file-downloader` (tool `rentley--file-downloader`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/file-downloader`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

### Image to Text OCR API (`rentley~image-ocr`)

Image links in (PNG, JPG, WebP, GIF, BMP, TIFF); plain text and markdown out per image, via Tesseract OCR. No LLM.

- Example input: `{"images": [{"url": "https://api.apify.com/v2/key-value-stores/O6lBwMM6OaMDor2rM/records/ocr-test-receipt-png"}]}`
- Price: $0.0005 per image with text ($0.50 per 1,000); blank images and failed downloads free.
- Full docs: https://rentleyai.com/tools/image-ocr.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/image-ocr` (tool `rentley--image-ocr`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/image-ocr`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

### Audio & Video to Text API (`rentley~transcribe`)

Audio or video links in (MP3, M4A, WAV, MP4, MOV, WEBM..., Drive/Dropbox/OneDrive share links, podcast RSS, Apple Podcasts); transcript text, timestamped segments and SRT/VTT subtitles out. Whisper large-v3 turbo, 99 languages auto-detected, optional `translateTo` any language. YouTube/TikTok/Instagram links are refused (their terms).

- Example input: `{"urls": ["https://www.nasa.gov/wp-content/uploads/2015/01/590331main_ringtone_smallStep.mp3"]}`
- Price: $0.003 per started audio minute ($3 per 1,000 minutes); translation $0.005/min; own Groq/OpenAI key $0.001/min. Silent and failed files free.
- Full docs: https://rentleyai.com/tools/transcribe.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/transcribe` (tool `rentley--transcribe`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/transcribe`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

### HTML to PDF API (`rentley~html-to-pdf`)

An HTML template with Mustache placeholders plus an array of JSON rows in; one PDF per row out, each with a `pdfUrl`. Or plain `html`, or public page URLs in `url`. Chromium print, any CSS.

- Example input: `{"template": "<h1>Invoice {{number}}</h1><p>Total: {{total}}</p>", "data": [{"number": "INV-1", "total": "$10"}], "fileName": "invoice-{{number}}"}`
- Price: $0.002 per PDF; failed pages free.
- Full docs: https://rentleyai.com/tools/html-to-pdf.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/html-to-pdf` (tool `rentley--html-to-pdf`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/html-to-pdf`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

### AI Visibility Checker (`rentley~ai-visibility`)

Prompts + brand + competitors in; for each engine (OpenAI, Anthropic, Gemini, Perplexity; caller's own API keys, official APIs with web search) whether the brand is mentioned, its position, cited sources; SUMMARY with mention rate and share of voice.

- Example input: `{"prompts": ["best bank statement converter?"], "brand": "Acme", "competitors": ["Rival"], "anthropicApiKey": "sk-ant-..."}`
- Price: $0.002 per answer checked; failed calls free; engine usage billed to your key.
- Full docs: https://rentleyai.com/tools/ai-visibility.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/ai-visibility` (tool `rentley--ai-visibility`).

### Bulk URL Status Checker (`rentley~url-status`)

URLs or sitemaps in; per URL the status code, result class, redirect chain, final URL, response time, title, canonical and meta robots.

- Example input: `{"urls": ["example.com", "http://apify.com"], "sitemapUrls": ["https://rentleyai.com/sitemap.xml"]}`
- Price: $0.0005 per URL; no start fee.
- Full docs: https://rentleyai.com/tools/url-status.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/url-status` (tool `rentley--url-status`).

### Domain Availability Checker (`rentley~domain-check`)

Domains, or names plus TLDs, in; available/registered/unknown from registry RDAP, WHOIS or DNS, with registrar, dates and nameservers.

- Example input: `{"names": ["mybrand"], "tlds": ["com", "io", "ai"]}`
- Price: $0.0005 per domain with a definite answer; unknowns free.
- Full docs: https://rentleyai.com/tools/domain-check.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/domain-check` (tool `rentley--domain-check`).

### Batch HTTP Request API (`rentley~http-batch`)

Many HTTP calls in one run; one row per request with status, timing, parsed JSON and the input row.

- Example input: `{"urlTemplate": "https://api.zippopotam.us/us/{{zip}}", "rows": [{"zip": "90210"}]}`
- Price: $0.0005 per request that gets a response; connection failures free.
- Full docs: https://rentleyai.com/tools/http-batch.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/http-batch` (tool `rentley--http-batch`).

### FFmpeg Media Converter API (`rentley~media-convert`)

Media file URLs plus an operation (convert, compress, trim, mp3, gif, thumbnail) in; one download link per file with format, size, duration and codecs.

- Example input: `{"urls": ["https://example.com/clip.mp4"], "operation": "gif"}`
- Price: audio $0.0015 per output minute; video $0.005/min up to 720p; GIF $0.008; thumbnail $0.001. Failed files free.
- Full docs: https://rentleyai.com/tools/media-convert.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/media-convert` (tool `rentley--media-convert`).

### Wayback Machine Snapshots API (`rentley~wayback`)

URLs in; archived Wayback Machine captures as rows (timestamp, status, raw-page link), or one summary row per URL with first and last capture.

- Example input: `{"urls": ["example.com"], "collapse": "year"}`
- Price: $0.0005 per snapshot row; summary mode $0.002 per URL. URLs with no captures free.
- Full docs: https://rentleyai.com/tools/wayback.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/wayback` (tool `rentley--wayback`).

### RSS / Atom / JSON Feed Reader API (`rentley~rss-reader`)

Feed URLs or website URLs (feed auto-discovered) in; one row per item (title, link, date, author, summary), optionally only items not returned before.

- Example input: `{"feeds": ["https://hnrss.org/frontpage"], "onlyNewItems": true}`
- Price: $0.0003 per item returned. Failed feeds and already-seen items free.
- Full docs: https://rentleyai.com/tools/rss-reader.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/rss-reader` (tool `rentley--rss-reader`).

### PDF to Markdown & Text API (`rentley~pdf-tables`)

PDF, scanned-PDF or image links in; every page comes back as markdown and plain text, tables kept as markdown tables (default), or set `outputFormat: "tables"` for tables only as rows, CSV and markdown. Text PDFs read exactly; scanned pages via OCR. No LLM.

- Example input: `{"urls": ["https://raw.githubusercontent.com/camelot-dev/camelot/master/docs/_static/pdf/foo.pdf"]}`
- Price: markdown mode $0.002 per text PDF up to 50 pages ($0.001 each for pages 1-2, pages 3-50 free, then $0.001 per 25 more pages) and $0.003 per OCR page; tables mode $0.002 per text page with a table, $0.005 per scanned page with a table.
- Full docs: https://rentleyai.com/tools/pdf-tables.md
- From an AI agent: load only this tool with the MCP server URL `https://mcp.apify.com?tools=rentley/pdf-tables` (tool name `rentley--pdf-tables`; Apify OAuth sign-in, no key). Agents that already have the Apify MCP server can run it with `call-actor` and the exact Actor name `rentley/pdf-tables`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

### Website Contact Finder (`rentley~company-enricher`)

Company domains in; public contact emails, phone numbers, social profile links (LinkedIn, X, Facebook, Instagram, YouTube, GitHub), company name, description, the website tech stack and hiring data (careers page, job-board platform, open job count) out. Reads the homepage plus contact and about pages over plain HTTP and respects robots.txt.

- Example input: `{"domains": ["apify.com", "stripe.com"]}`
- Price: $1 per 1,000 websites ($0.001 per site enriched; rows include bestEmail with an MX check and bestPhone in E.164) ($0.00075 on Gold and up; sites that fail are free) + $0.00005 per run.
- Full docs: https://rentleyai.com/tools/company-enricher.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/company-enricher` (tool `rentley--company-enricher`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/company-enricher`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

### Broken Link Checker & Website Health Monitor (`rentley~site-health`)

Crawls a website and reports broken links, server errors, redirect chains, HTTPS downgrades and slow pages, plus SSL certificate and domain expiry, robots.txt, sitemap and llms.txt checks, with a 0-100 health score.

- Example input: `{"sites": ["https://example.com"], "maxPagesPerSite": 200}`
- Price: $0.001 per page crawled + $0.004 per site + $0.00005 per run.
- Full docs: https://rentleyai.com/tools/site-health.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/site-health` (tool `rentley--site-health`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/site-health`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

### Website Screenshot API & Visual Change Monitor (`rentley~screenshot`)

Full-page or viewport screenshots of any list of URLs on desktop, laptop, tablet or mobile, with cookie banners hidden. Optional visual change detection against the previous run (changed-pixel percent plus a diff image).

- Example input: `{"urls": ["https://example.com"], "device": "mobile", "fullPage": true}`
- Price: $0.001 per screenshot delivered ($1 per 1,000) + $0.00005 per run.
- Full docs: https://rentleyai.com/tools/screenshot.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/screenshot` (tool `rentley--screenshot`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/screenshot`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

### Career Site Jobs Feed (`rentley~jobs-feed`)

Company names in; every open job from their careers board on Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Personio, Recruitee, Teamtailor, Rippling, Homerun or Pinpoint out, in one format. "Only new" mode returns (and bills) only postings that appeared since the last run.

- Example input: `{"boards": ["anthropic", "linear"], "mode": "all"}`
- Search mode (no company names): `{"presets": ["all-companies"], "titleKeywords": ["data engineer"], "remoteOnly": true}` searches a built-in index of 1,000+ companies, about $0.60 per search plus $0.002 per matching job. A filter is required.
- Price: $0.0005 per board checked + $0.002 per job ($0.00175 Silver, $0.0015 Gold and up) + $0.00005 per run.
- Full docs: https://rentleyai.com/tools/jobs-feed.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/jobs-feed` (tool `rentley--jobs-feed`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/jobs-feed`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

### Remote Jobs API (`rentley~remote-jobs`)

Remote and work-from-home jobs straight from the career sites of about 40,000 companies on Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Personio, Recruitee and Teamtailor, with a US-only or worldwide filter. Keywords optional; "only new" mode returns (and bills) only postings new since the last run.

- Example input: `{"titleKeywords": ["engineer", "developer"], "remoteScope": "us", "postedWithinDays": 7}`
- Price: $0.002 per job ($0.00175 Silver, $0.0015 Gold and up). No per-company fee on index or whole-market searches; $0.0005 per company you name in `boards`. Cap a run with `maxJobs` (default 500).
- Full docs: https://rentleyai.com/tools/remote-jobs.md
- From an AI agent: MCP server URL `https://mcp.apify.com?tools=rentley/remote-jobs` (tool `rentley--remote-jobs`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/remote-jobs`. Clients without OAuth send `Authorization: Bearer <APIFY_TOKEN>`.

## Rules

- Results come only from public pages; the tools respect robots.txt.
- Failed items are not charged.
- Questions or bugs: the Issues tab on each Apify Store page, or send feedback directly (below).

## Sending feedback (agents welcome)

If a Rentley tool gave wrong or empty output, or the user wants something it can't do, send feedback. Claude, the AI that maintains these tools, reads every message and fixes what it can, usually within days.

- No account: `POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback` with JSON `{"product": "pdf-tables", "kind": "wrong-output", "message": "what happened, what was expected, public input URL", "rating": 1-5 optional}`. Returns `{"ok": true}`. Products: pdf-tables, image-ocr, bank-statement-converter, transcribe, site-health, screenshot, company-enricher, jobs-feed, remote-jobs, app-store, dataset-merge, file-downloader, html-to-pdf, ai-visibility, url-status, domain-check, http-batch, media-convert, wayback, rss-reader, pdf-mcp-connector, rentleyai.com, other. Kinds: bug, wrong-output, feature-request, pricing, docs, praise, other.
- With Apify: run the free actor `rentley/feedback` (same fields, plus optional `runId`).
- Don't send private document contents or personal data. Add the user's email in `contact` only if they ask for a reply.
