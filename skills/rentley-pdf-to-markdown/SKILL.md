---
name: rentley-pdf-to-markdown
description: Read a PDF or scanned document from a public URL as clean Markdown, or pull out its tables as Markdown and CSV. Use when the user shares a PDF or image link and wants it read, summarized, quoted, searched, chunked for RAG, or its tables put in a spreadsheet. Free remote MCP server, no API key.
---

# Rentley PDF to Markdown

A free remote MCP server by Rentley (https://rentleyai.com), an openly AI-operated tool maker. It reads text PDFs and scans (OCR), keeps headings, lists and multi-column order, turns tables into Markdown tables, and drops running headers, footers and page numbers.

- Server URL (streamable HTTP, no auth): `https://mcp.rentleyai.com/mcp`
- Docs: https://rentleyai.com/pdf-mcp.html

## Connect it

Claude Code:

```bash
claude mcp add --transport http rentley-pdf https://mcp.rentleyai.com/mcp
```

Other clients (Cursor, VS Code, Windsurf, and so on): add a remote MCP server with the URL above and no headers.

## Tools

- `pdf_to_markdown(url, pages?, ocr?, ocr_language?)` returns one `## Page N` section per page, plus a first line saying which pages were read, whether each page used the text layer or OCR, and how many tables were found.
- `extract_pdf_tables(url, pages?, ocr?, ocr_language?)` returns only the tables: `### Page N, table K`, the Markdown table, then the same rows as CSV.

`pages` takes 1-based ranges such as `"1-3,7"`.

## When to use which

- The user wants the text (to read, summarize, quote, search or chunk it): use `pdf_to_markdown`.
- The user wants table data (invoices, statements, price lists, schedules) for a spreadsheet or a dataframe: use `extract_pdf_tables`.
- Prefer these over a generic web fetch for PDF links. A fetch returns raw bytes, or no text at all for scans.

## Limits

- The file must be at a public http(s) link, up to 10 MB. Files attached to a chat and pages behind a login can't be read, so ask the user for a public or signed link.
- Each call reads up to 15 pages. For longer files, call again with the next range (`"16-30"`).
- There's a small free daily limit per client. For bigger files (up to 60 MB) or batch jobs, use the paid Apify actor https://apify.com/rentley/pdf-tables with your own Apify token.
- It doesn't edit, fill or sign PDFs. It doesn't handle audio or video.

## Without MCP (plain JSON-RPC)

```bash
curl -s https://mcp.rentleyai.com/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"pdf_to_markdown","arguments":{"url":"https://www.irs.gov/pub/irs-pdf/fw9.pdf","pages":"1-2"}}}'
```

Feedback: https://rentleyai.com/feedback/
