# Batch HTTP Request API (bulk API calls to JSON)

Send hundreds or thousands of HTTP calls in one run: GET, POST, PUT, PATCH or DELETE with headers, query parameters and JSON bodies. Fill a URL or body template from rows. You get one row per request with status, timing, parsed JSON and the input row that produced it.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~http-batch/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $0.0005 per request that gets a response ($0.00044 Silver, $0.000375 Gold and up). Connection failures free, no start fee.
- **Store page:** https://apify.com/rentley/http-batch

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~http-batch/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"urlTemplate": "https://api.zippopotam.us/us/{{zip}}", "rows": [{"zip": "90210"}, {"zip": "10001"}]}'
```

## Input

| Field | Type | What it does |
|---|---|---|
| `urls` | array of strings | Plain URLs, sent with the run-level method/headers/query/body. |
| `urlTemplate` + `rows` | string + array of objects | One request per row; `{{field}}` is filled (URI-encoded) from the row. |
| `bodyTemplate` | string or object | Body filled from each row (JSON bodies set `content-type`). |
| `requests` | array of objects | Full control: `{url, method, headers, query, body, meta}` each. |
| `method`, `headers`, `query`, `body` | | Run-level defaults. |
| `secretHeaderName` + `secretHeaderValue` | string | Auth header stored encrypted, masked as `***` in all output and logs. |
| `concurrency`, `delayMs`, `retries`, `timeoutSecs` | integer | Rate limits; 429/5xx retried with `Retry-After` respected. |
| `maxResponseKb`, `maxRequests`, `includeResponseHeaders`, `parseJson` | | Output size and cost caps. |

## Output (one row per request)

`index`, `method`, `url`, `status`, `ok`, `contentType`, `bytes`, `truncated`, `ms`, `attempts`, `json`, `body`, `meta`, `headers`, `error`. `SUMMARY` counts responses, 2xx, other statuses and connection failures.

No proxies or IP rotation: it is for APIs you are allowed to call, within their limits, and identifies itself with an honest User-Agent.

MCP: `https://mcp.apify.com?tools=rentley/http-batch`

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=http-batch. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"http-batch","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
