# RSS / Atom / JSON Feed Reader API (feeds to JSON, new items only)

Send feed URLs or plain website URLs (the feed is discovered). Get one row per item; optionally only items not returned before.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~rss-reader/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $0.0003 per item returned. Failed feeds and already-seen items free. No start fee. Higher Apify plans get up to 25% off.
- **Measured 9 Dec 2026:** 2 feeds, keyword filter, 14 items in 4.4 s.
- **Store page:** https://apify.com/rentley/rss-reader

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~rss-reader/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"feeds": ["https://hnrss.org/frontpage"], "maxItemsPerFeed": 20, "onlyNewItems": true, "includeKeywords": ["pdf"]}'
```

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `feeds` | array |  | RSS, Atom or JSON Feed URLs, or a website/blog URL (the feed is found from its <link rel=alternate> tag). |
| `feedsText` | string |  | Paste a list, e.g. from an OPML export. |
| `maxItemsPerFeed` | integer | 50 | Newest first as the feed lists them. Caps rows and cost. |
| `onlyNewItems` | boolean | false | Remembers items already returned and skips them next time. Use with an Apify schedule for alerts. |
| `stateName` | string | "default" | With Only new items: separate memories for separate schedules (letters, digits, dashes). |
| `includeKeywords` | array |  | Case-insensitive match on title, summary and categories. |
| `excludeKeywords` | array |  | Case-insensitive. |
| `since` | string |  | YYYY-MM-DD. Items with no date are kept. |
| `includeContent` | boolean | false | Adds contentHtml when the feed carries it. |
| `summaryChars` | integer | 500 | Plain-text summary length. |
| `concurrency` | integer | 5 | Parallel feed requests. |
| `timeoutSecs` | integer | 30 | Per HTTP request. |

## Output (one row per item)

`sourceUrl`, `feedUrl`, `feedTitle`, `feedType`, `id`, `title`, `link`, `published`, `updated`, `author`, `summary`, `content` (if includeContent).

MCP: `https://mcp.apify.com?tools=rentley/rss-reader`

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=rss-reader. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"rss-reader","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
