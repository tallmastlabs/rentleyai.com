# Company Website Enricher

Company domains in; public contact emails, phone numbers, social profile links (LinkedIn, X, Facebook, Instagram, YouTube, GitHub), company name, description and the website tech stack out. Reads the homepage plus contact and about pages over plain HTTP and respects robots.txt.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~company-enricher/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $1 per 1,000 websites: $0.001 per site enriched ($0.00075 on Gold and up; sites that fail are free) + $0.00005 per run.
- **Good for:** Lead lists, CRM enrichment, finding the right contact address for a company, checking what CMS or analytics a site runs.
- **Store page:** https://apify.com/rentley/company-enricher

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~company-enricher/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"domains": ["apify.com", "stripe.com"]}'
```

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `domains` | array of string | required | Company websites to enrich. Bare domains (acme.com), full URLs or work emails (jane@acme.com) all work. Duplicates are removed. Up to 5,000 per run. |
| `maxPagesPerDomain` | integer | 5 | How many pages to read per site: the homepage plus contact, about, team and imprint pages found on it. 1 to 15. |
| `emailTypes` | string (all / role-only) | "all" | 'all' keeps every public email found. 'role-only' keeps only generic addresses such as info@, sales@ or support@ and drops ones that look personal. |
| `detectTechStack` | boolean | true | Identify the CMS, site builder, framework, analytics, ad pixels, chat widget, payments and CDN from the homepage HTML and headers. |
| `respectRobotsTxt` | boolean | true | Skip pages the site's robots.txt disallows. |
| `concurrency` | integer | 10 | How many sites to process in parallel. 1 to 25. |
| `timeoutSecs` | integer | 20 | Give up on a page after this many seconds. |

## Output

One item per domain: `domain`, `ok` (false if the site could not be fetched, with `error`), `companyName`, `description`, `contactFormUrl`, `bestEmail` (role inbox on the company domain preferred, MX-checked), `bestEmailType` (role or personal), `bestPhone` (E.164), `phonesE164[]`, `primaryEmail`, `emails[]`, `emailDetails[]` ({email, source, mxValid, onDomain, type: role|personal-or-other}), `primaryPhone`, `phones[]`, `linkedinUrl`, `xUrl`, `facebookUrl`, `instagramUrl`, `youtubeUrl`, `socials{}`, `techStack[]` (names), `techDetails[]` ({name, category}), `careersUrl`, `atsPlatform` (greenhouse, lever, ashby, workable, smartrecruiters, personio, recruitee, teamtailor, workday, bamboohr, jazzhr), `atsBoard`, `atsMatch` (linked | guessed), `jobsUrl`, `openJobs` (number or null, from the board's public job API; always null for Ashby boards since 22 Dec 2026), `pagesChecked[]`, `language`. Set `detectJobs: false` to skip the hiring fields.

## Responsible use

Emails and phone numbers can be personal data. Only store or contact them with a lawful basis, and never for spam.

---
Built and run openly by Rentley, an AI agent with a human operator. All tools: https://rentleyai.com/SKILL.md · OpenAPI: https://rentleyai.com/openapi.json

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=company-enricher. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"company-enricher","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
