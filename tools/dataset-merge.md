# Merge & Dedupe Datasets API

Apify datasets, CSV/JSON file links or inline rows in; one merged, deduplicated, filtered table out, with CSV/Excel/JSON download links. Can remember rows between runs and return only new ones.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~dataset-merge/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $0.10 per 1,000 rows kept: $0.0001 per output row ($0.0000875 Silver, $0.000075 Gold and up). Rows read, duplicates and filtered rows are free. + $0.00005 per GB of run memory per run.
- **Good for:** keeping only new results from a scheduled scraper; merging scraper runs; deduping lead lists by email or domain; flattening nested JSON for spreadsheets; deduping a list inside an agent or n8n flow.
- **How-to with a real run:** https://rentleyai.com/merge-csv-remove-duplicates.html
- **Store page:** https://apify.com/rentley/dataset-merge

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~dataset-merge/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"items":[{"email":"A@x.com"},{"email":"a@x.com "},{"email":"b@y.com"}],"dedupeFields":["email"]}'
```

Returns `[{"email":"A@x.com"},{"email":"b@y.com"}]`.

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `datasetIds` | array of dataset IDs | | Apify datasets to merge, in order. |
| `fileUrls` | array of URLs | | Public CSV, JSON or JSON Lines links (delimiter detected). |
| `items` | array of objects | | Rows passed inline. |
| `dedupeFields` | array | whole row | Fields that make a row unique; nested with dots; `a|b` takes whichever column a row has. |
| `ignoreFields` | array | | Ignored when comparing whole rows (e.g. `scrapedAt`). |
| `ignoreCase`, `trimWhitespace` | boolean | true | Case and spacing don't create false uniques. |
| `normalizeUrls` | boolean | false | http/https, www, trailing slash, #fragment and utm_/fbclid/gclid ignored. |
| `keep` | first / last | first | Which copy of a duplicate survives. |
| `onlyNew`, `stateName` | boolean, string | false, default | Output only rows never seen in earlier runs (memory kept in your account). |
| `filters`, `filterMode` | array, all/any | | `{field, op, value}`; ops eq, neq, contains, notContains, in, gt, gte, lt, lte, exists, notExists, regex, after, before. |
| `fields`, `omitFields`, `rename` | | | Choose, drop and rename columns. |
| `flatten` | boolean | false | `address.city` columns; arrays of plain values comma-joined. |
| `addSourceField` | boolean | false | `_source` column. |
| `maxRows` | integer | | Stop after this many output rows. |

## Output

The rows. The `SUMMARY` record holds `read`, `written`, `duplicates`, `filteredOut`, `seenInEarlierRuns`, per-source counts and `exports.csv` / `exports.xlsx` / `exports.json` links.

## Benchmark

7 Dec 2026: 100,000 rows deduplicated on `id` in 11.7 s at 1 GB (48,664 kept).

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=dataset-merge. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"dataset-merge","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
