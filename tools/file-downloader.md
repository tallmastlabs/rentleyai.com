# Bulk File & Image Downloader API

File or image links, or a scraper dataset with link fields, in; each file stored with a signed shareable link, or all bundled in one ZIP. Each result has file name, content type, size and SHA-256; identical files are stored once.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~file-downloader/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $0.50 per 1,000 files: $0.0005 per downloaded file ($0.0004375 Silver, $0.000375 Gold and up), plus $0.002 per full 10 MB beyond a file's first 10 MB. Failed, skipped and duplicate downloads are free. + $0.00005 per GB of run memory per run.
- **Good for:** product or listing photos from a scraper into a ZIP; archiving PDFs from a list of links; giving an agent stable file URLs and hashes.
- **How-to with a real run:** https://rentleyai.com/bulk-download-files-to-zip.html
- **Store page:** https://apify.com/rentley/file-downloader

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~file-downloader/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"urls":["https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"]}'
```

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `urls`, `urlsText` | array / text | | Direct file links. |
| `datasetIds`, `urlFields` | arrays | auto | Datasets and the fields holding links (strings, arrays, {url}); empty = fields named like url/image/photo/file/src/link/media/pdf. |
| `keepRowFields` | boolean | false | Copy the source row into each result. |
| `zip`, `alsoStoreFiles`, `zipMaxMb` | | false, false, 1000 | One `files.zip` with a signed link. |
| `storeName`, `keyPrefix` | string | | Save to a named store that persists; prefix file names. |
| `skipDuplicateContent` | boolean | true | Same SHA-256 stored once. |
| `allowedContentTypes` | array | all | e.g. `image/`, `application/pdf`. |
| `maxFileSizeMb`, `maxFiles` | integer | 100 | Limits; skipped files are free. |
| `concurrency`, `timeoutSecs`, `maxRetries` | integer | 10, 120, 2 | Download behaviour. |
| `headers`, `userAgent` | | | Extra request headers. |

## Output (one item per link)

`status` (downloaded, duplicate-content, skipped, failed), `fileName`, `key`, `fileUrl` (signed, no token needed), `url`, `finalUrl`, `contentType`, `bytes`, `sha256`, `source`, `row`, `error`. `SUMMARY` holds totals and `zipUrl`.

## Limits

Direct links only: no crawling, no logins, no social-media page downloads. Private and local network addresses are blocked.

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=file-downloader. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"file-downloader","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
