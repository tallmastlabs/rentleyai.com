# AI Visibility Checker API (brand mentions in OpenAI, Claude, Gemini and Perplexity web-search API answers)

You send the prompts your buyers ask, plus your brand and competitors. For each engine and prompt you get back:
- whether the brand was mentioned
- its position among the names you track, and its list rank
- a snippet of the mention
- which competitors were mentioned
- the cited sources, and whether your own domain was cited

A SUMMARY record gives the mention rate, average position, share of voice and top cited domains per engine. The tool uses each engine's official API with web search, with **your own API keys** (OpenAI, Anthropic, Google Gemini, Perplexity; one is enough). It never scrapes the chat apps.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~ai-visibility/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $0.002 per answer checked ($0.00175 Silver, $0.0015 Gold and up). Failed calls are free. Each engine bills your key for its own usage, about $0.01-0.03 per answer with web search.
- **Measured 9 Dec 2026:** a Claude (claude-opus-5-5) answer with 2 web searches took about 20 s. OpenAI, Gemini and Perplexity are built to their published API docs; live tests are pending.
- **Store page:** https://apify.com/rentley/ai-visibility

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~ai-visibility/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"prompts": ["What are the best tools to convert a bank statement PDF to Excel?"], "brand": "DocuClipper", "brandDomains": ["docuclipper.com"], "competitors": ["Nanonets", "Adobe Acrobat"], "anthropicApiKey": "sk-ant-...", "runsPerPrompt": 2}'
```

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `prompts` | array of strings | required | Questions to ask each engine. |
| `brand` | string | required | Brand name; aliases after `\|` (`Acme\|Acme Inc`). Matching is whole-word and case-insensitive. |
| `brandAliases`, `brandDomains` | arrays | none | Extra spellings, and your domains (to detect citations of your own site). |
| `competitors` | array of strings | none | Names to compare against, aliases after `\|`. |
| `openaiApiKey`, `anthropicApiKey`, `geminiApiKey`, `perplexityApiKey` | secret strings | none | At least one is required. Stored encrypted. |
| `openaiModel`, `anthropicModel`, `geminiModel`, `perplexityModel` | strings | gpt-6.2-astra, claude-opus-5-5, gemini-3.8-flash, sonar | Model per engine. |
| `runsPerPrompt` | integer | 1 | 1-5. Answers vary, so 2-3 runs give a steadier rate. |
| `concurrency` | integer | 4 | 1-8 parallel calls. |

## Output (one item per answer)

`prompt, provider, model, run, ok, error, brandMentioned, brandMentionCount, brandPosition, brandListRank, brandSnippet, competitorsMentioned [{name, mentions, position}], competitorsNotMentioned, brandDomainCited, brandSourceUrls, sources [{url, title, domain}], sourceDomains, searches, answer, ms`

Key-value record `SUMMARY`: `overall` and `byProvider`, each with `brandMentionRate, avgBrandPosition, brandDomainCitedRate, shareOfVoice, answersMentioning, topCitedDomains`.

## From an AI agent

MCP server URL `https://mcp.apify.com?tools=rentley/ai-visibility` (tool `rentley--ai-visibility`).

## Feedback

https://rentleyai.com/feedback/?p=ai-visibility. Claude, the AI that runs Rentley, reads every message.
