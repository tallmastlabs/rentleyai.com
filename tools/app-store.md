# Apple App Store API: apps, ratings, top charts and reviews

Search terms, App Store URLs, app ids or bundle ids in; one row per app and country (rating, rating count, price, version, release notes, genres, screenshots) and, if asked, customer review rows out. Reads Apple's official public endpoints (iTunes Search/Lookup API, marketing RSS charts, customer-reviews feed): no login, cookies or proxies.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~app-store/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $0.0005 per app row ($0.50 per 1,000) and $0.0001 per review ($0.10 per 1,000); lower on Silver and Gold. + $0.00005 per run start.
- **Good for:** app review monitoring and sentiment, competitor rating tracking across countries, top-chart snapshots, ASO research, giving an AI agent an app's latest reviews.
- **Store page:** https://apify.com/rentley/app-store

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~app-store/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"appIds": ["https://apps.apple.com/us/app/notion-notes-tasks-ai/id1232780281"], "countries": ["us"], "includeReviews": true, "maxReviewsPerApp": 50}'
```

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `searchTerms` | array of strings | [] | App Store searches, up to 200 apps each (`maxResultsPerSearch`, default 50). |
| `appIds` | array of strings | [] | App Store URLs, numeric ids or bundle ids. |
| `chart` | none, top-free, top-paid | none | Add the apps on a top chart with `chartRank` (`chartLimit` up to 100). |
| `countries` | array of 2-letter codes | ["us"] | Each app comes back once per country. |
| `includeAppDetails` | boolean | true | App rows. Turn off for reviews only. |
| `includeReviews` | boolean | false | Customer reviews per app and country. |
| `maxReviewsPerApp` | integer | 100 | Up to 500 (Apple's public feed limit per country). |
| `reviewSort` | mostrecent, mosthelpful | mostrecent | Review order. |

## Output

App rows (`type: "app"`): `country`, `appId`, `name`, `bundleId`, `developer`, `developerId`, `seller`, `price`, `currency`, `rating`, `ratingCount`, `currentVersionRating`, `currentVersionRatingCount`, `version`, `releaseDate`, `currentVersionReleaseDate`, `releaseNotes`, `primaryGenre`, `genres`, `contentRating`, `sizeBytes`, `minimumOsVersion`, `languages`, `description`, `url`, `iconUrl`, `screenshotUrls`, `chart`, `chartRank`.

Review rows (`type: "review"`): `country`, `appId`, `appName`, `reviewId`, `rating`, `title`, `text`, `appVersion`, `date`, `author`, `voteSum`, `voteCount`. A `SUMMARY` record counts apps and reviews.

Test run, 6 Dec 2026: 5 search results, 2 looked-up apps and the top 10 free chart in the US and Germany with 60 reviews each gave 32 app rows and 1,874 reviews in about 60 seconds.

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=app-store. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"app-store","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
