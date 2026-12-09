# Bulk URL Status Checker API (status codes, redirect chains, broken links, canonicals)

Send a list of URLs or a sitemap. For each URL you get the HTTP status, a result (`ok`, `redirect`, `broken`, `client-error`, `server-error`, `timeout`, `error`), every redirect hop, the final URL, response time, page title, canonical tag (and whether it points to itself), meta robots and X-Robots-Tag.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~url-status/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $0.0005 per URL checked ($0.00044 Silver, $0.000375 Gold and up). No start fee.
- **Measured 9 Dec 2026:** a 136-page sitemap took under 3 seconds at 20 at a time; a 3-hop redirect came back with every hop listed.
- **Store page:** https://apify.com/rentley/url-status

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~url-status/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"urls": ["example.com", "http://apify.com"], "sitemapUrls": ["https://rentleyai.com/sitemap.xml"]}'
```

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `urls` | array of strings | | URLs; `https://` optional; duplicates removed. |
| `urlsText` | string | | Pasted list, one per line or comma separated. |
| `sitemapUrls` | array of strings | | Sitemaps or sitemap indexes; every listed page is checked. |
| `checkHtmlTags` | boolean | true | GET and read title, canonical, meta robots. false = HEAD-only status check. |
| `maxRedirects` | integer | 10 | Loops are detected. |
| `timeoutSecs` | integer | 15 | Per request. |
| `concurrency` | integer | 10 | Max 50. |
| `maxUrls` | integer | 10000 | Caps a run and its cost. |

## Output (one row per URL)

`url`, `finalUrl`, `status`, `result`, `error`, `redirectCount`, `redirectChain` (e.g. `["301 http://apify.com/"]`), `redirectType` (`permanent`/`temporary`), `httpsUpgrade`, `responseMs`, `contentType`, `server`, `xRobotsTag`, `title`, `canonical`, `canonicalMatches`, `metaRobots`, `checkedAt`. The key-value store record `SUMMARY` counts results and redirect chains.

MCP: `https://mcp.apify.com?tools=rentley/url-status`

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=url-status. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"url-status","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
