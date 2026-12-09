# Domain Availability Checker API (bulk RDAP lookup, any TLD)

Send full domains, or brand names plus TLDs. For each domain you get `available`, `registered` or `unknown`, and for registered ones the registrar, creation, update and expiry dates, days to expiry, registry status codes and nameservers.

Answers come from the registries' RDAP servers (found through IANA's bootstrap file), then registry WHOIS for TLDs without RDAP (e.g. .io, .co), then DNS nameservers. Anything still unclear is `unknown` and free.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~domain-check/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $0.0005 per domain with a definite answer ($0.0004375 Silver, $0.000375 Gold and up). Unknowns free, no start fee.
- **Tested 9 Dec 2026:** .com/.ai/.dev/.app via RDAP, .io/.co via WHOIS, .co.uk via Nominet RDAP, .de via nameservers.
- **Store page:** https://apify.com/rentley/domain-check

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~domain-check/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"names": ["mybrand"], "tlds": ["com", "io", "ai", "co"], "domains": ["example.com"]}'
```

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `domains` | array of strings | | Full domains; URLs and `www.` cleaned; IDNs converted to punycode. |
| `names` + `tlds` | arrays of strings | | Each name checked with each TLD. |
| `domainsText` | string | | Pasted list. |
| `perRegistryConcurrency` | integer | 2 | Requests at a time per registry (registries run in parallel). |
| `maxDomains` | integer | 5000 | Caps a run and its cost. |

## Output (one row per domain)

`domain`, `tld`, `status`, `source` (`rdap`/`whois`/`dns`), `registrar`, `registrarIanaId`, `createdAt`, `updatedAt`, `expiresAt`, `daysToExpiry`, `statuses`, `nameservers`, `note`, `checkedAt`. `SUMMARY` lists counts and all available domains.

"Available" means the registry has no record; premium or reserved names can still be blocked or priced higher at a registrar.

MCP: `https://mcp.apify.com?tools=rentley/domain-check`

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=domain-check. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"domain-check","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
