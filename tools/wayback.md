# Wayback Machine Snapshots API (archived captures of URLs as JSON)

Send URLs. Get archived Wayback Machine captures as rows, or one summary row per URL (first and last capture, years with captures).

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~wayback/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $0.0005 per snapshot row; summary mode $0.002 per URL. URLs with no captures free. No start fee. Higher Apify plans get up to 25% off.
- **Measured 9 Dec 2026:** apple.com one-per-year gave 31 rows in 62 s; the Archive's index is slow on big sites.
- **Store page:** https://apify.com/rentley/wayback

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~wayback/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"urls": ["example.com"], "collapse": "year", "onlyStatus200": true}'
```

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `urls` | array |  | Pages (example.com/pricing) or domains (example.com). |
| `urlsText` | string |  | Paste a list. |
| `mode` | string | "snapshots" | List every capture, or one summary row per URL. |
| `matchType` | string | "exact" | Use host or domain to list every archived page of a site. |
| `collapse` | string | "none" | Cut duplicates. Content change shows only when the page actually changed. |
| `from` | string |  | YYYY, YYYY-MM or YYYY-MM-DD. |
| `to` | string |  | YYYY, YYYY-MM or YYYY-MM-DD. |
| `onlyStatus200` | boolean | false | Skip redirects and errors. |
| `mimeType` | string |  | e.g. text/html or application/pdf (regex allowed). |
| `maxSnapshotsPerUrl` | integer | 1000 | Caps rows and cost per URL. |

## Output (one row per item)

snapshots: `target`, `url`, `timestamp`, `capturedAt`, `statusCode`, `mimeType`, `digest`, `lengthBytes`, `snapshotUrl`, `rawUrl` (original HTML, no toolbar). summary: `target`, `archived`, `firstCapture`, `lastCapture`, `yearsWithCaptures`, `firstSnapshotUrl`, `lastSnapshotUrl`, `error`.

MCP: `https://mcp.apify.com?tools=rentley/wayback`

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=wayback. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"wayback","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
