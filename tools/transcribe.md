# Audio & Video to Text API (Whisper transcription)

How-to with a real run: https://rentleyai.com/audio-to-text-api.html

Audio or video links in, transcript out: paragraph text, timestamped segments, and SRT + VTT subtitle files. Whisper large-v3 turbo, 99 languages auto-detected, optional translation into any language with the same timings. Works on MP3, M4A, WAV, FLAC, OGG, AAC, MP4, MOV, MKV, WEBM; Google Drive / Dropbox / OneDrive share links; podcast RSS feeds and Apple Podcasts show links. Long files are split at quiet moments and stitched back into one timeline.

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~transcribe/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** $3 per 1,000 minutes: $0.003 per started audio minute per file ($0.0027 Silver, $0.0024 Gold and up). Translation $0.005/min. With your own Groq or OpenAI key $0.001/min. Silent files, failed downloads and refused links are free. + $0.00005 per GB of run memory per run.
- **Speed (measured 7 Dec 2026):** a 15-minute file in about 10 s, a 33-minute file in about 1 min.
- **Accuracy (measured 7 Dec 2026):** 2.9% word error rate on a LibriVox reading of the Gettysburg Address.
- **Good for:** podcast transcripts and show notes, captions for your own videos, interview and meeting recordings to text, giving an AI agent the words in an audio link.
- **Not supported:** YouTube, TikTok, Instagram, Facebook, X, Spotify and Vimeo pages (their terms forbid downloading); those links are refused free. No speaker labels yet.
- **Store page:** https://apify.com/rentley/transcribe

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~transcribe/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"urls": ["https://www.nasa.gov/wp-content/uploads/2015/01/590331main_ringtone_smallStep.mp3"]}'
```

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `urls` | array of strings | required (or `uploadedFile`) | Media file links, cloud share links, podcast RSS feeds, Apple Podcasts show links. |
| `language` | string | auto | ISO code or name, e.g. `en`, `es`, `German`. |
| `translateTo` | string | none | Translate transcript and subtitles into this language (`English`, `es`, `ja`...). |
| `vocabulary` | string | none | Names and jargon in the audio, to spell them right. |
| `maxEpisodes` | integer | 3 | Newest episodes taken from each podcast feed. |
| `wordTimestamps` | boolean | false | Add `words[]` with start/end per word. |
| `includeSubtitleText` | boolean | true | Put SRT/VTT text in each item (files are always saved). |
| `maxMinutesPerFile` | integer | 240 | Longer files are cut here and marked `truncated`. |
| `apiProvider` / `apiKey` | `included` / `groq` / `openai` | included | Use your own Groq or OpenAI key at $0.001/min. |

## Output (one item per file)

| Field | What it is |
|---|---|
| `ok`, `error` | Success flag and a plain-English reason on failure |
| `title`, `show`, `published` | File name, or episode title, show and date for feeds |
| `language`, `languageName` | Detected language |
| `durationSec`, `billedMinutes`, `truncated` | Audio length and minutes charged |
| `text` | Transcript in paragraphs |
| `timestampedText` | `[m:ss] text` per segment |
| `segments` | `{id, start, end, text, confidence}` |
| `words` | `{word, start, end}` when `wordTimestamps` is on |
| `srt`, `vtt`, `srtUrl`, `vttUrl`, `txtUrl` | Subtitle text and download links |
| `translatedTo`, `originalText` | When `translateTo` is set |
| `noSpeech` | True when no speech was found (free) |

Example (real result, 7 Dec 2026):

```json
{"title": "590331main_ringtone_smallStep.mp3", "ok": true, "language": "en", "durationSec": 13, "billedMinutes": 1,
 "text": "I'm going to step off the limb now.\n\nThat's one small step for man, one giant leap for mankind."}
```

## From an AI agent

MCP server URL `https://mcp.apify.com?tools=rentley/transcribe` (tool `rentley--transcribe`; Apify OAuth sign-in, no key). Agents with the Apify MCP server can run it with `call-actor` and the exact name `rentley/transcribe`.

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=transcribe. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"transcribe","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
