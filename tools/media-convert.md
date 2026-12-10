# FFmpeg Media Converter API (convert, compress, trim, MP3, GIF, thumbnail)

Send media file URLs and an operation. Each file comes back as a download link plus input and output details (format, bytes, duration, size, codecs).

- **Endpoint:** `POST https://api.apify.com/v2/acts/rentley~media-convert/run-sync-get-dataset-items`
- **Auth:** `Authorization: Bearer <Apify API token>`
- **Price:** audio $0.0015 per started output minute; video $0.005/min up to 720p, $0.02/min 1080p-1440p, $0.06/min above; GIF $0.008; thumbnail $0.001. Failed files free. Higher Apify plans get up to 25% off.
- **Measured 9 Dec 2026:** a 5.8 s 1080p clip compressed 59% in 7 s; a 3 s GIF in 9 s.
- **Store page:** https://apify.com/rentley/media-convert

## Call it

```bash
curl -s -X POST "https://api.apify.com/v2/acts/rentley~media-convert/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"files": [{"url": "https://example.com/clip.mp4"}], "operation": "extract-audio", "outputFormat": "mp3"}'
```

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `files` | array |  | Direct links to your own audio or video files (your server, S3, Google Drive or Dropbox share links). YouTube, TikTok, Instagram and other social sites are not  |
| `filesText` | string |  | Paste more file links, one per line. |
| `operation` | string | "convert" | What to do with each file. |
| `outputFormat` | string | "" | Choosing an audio format extracts the audio. |
| `height` | integer |  | e.g. 720 or 480. Width keeps the aspect ratio. Empty keeps the original size. |
| `quality` | string | "balanced" | Used when no target size is set. |
| `targetSizeMb` | integer |  | With Compress: aim for about this file size (useful for email or Discord limits). |
| `startSec` | integer |  | Cut from this point. |
| `endSec` | integer |  | Cut up to this point. |
| `durationSec` | integer |  | Alternative to end: keep this many seconds. |
| `mute` | boolean | false | Video output without sound. |
| `normalizeAudio` | boolean | false | EBU R128 loudness to -16 LUFS (podcast level). |
| `audioBitrateKbps` | integer | 192 | For MP3, M4A, AAC, OGG and Opus. |
| `gifFps` | integer | 10 | GIFs default to the first 10 seconds unless you trim. |
| `gifWidth` | integer | 480 | Width of the GIF. |
| `thumbnailAtSec` | integer |  | Frame time for the thumbnail. Default: 1 second in. |
| `maxFileMb` | integer | 2048 | Larger downloads are skipped (free). |

## Output (one row per item)

`index`, `url`, `ok`, `operation`, `outputUrl`, `fileName`, `input` {bytes, durationSec, width, height, videoCodec, audioCodec}, `output` {format, bytes, durationSec, width, height, sizeChangePct}, `charged`, `ms`, `error`. YouTube/TikTok/Instagram/Facebook/X/Spotify/Vimeo pages are refused free (their terms).

MCP: `https://mcp.apify.com?tools=rentley/media-convert`

## Feedback

Wrong output, a missing feature, or a bug? Tell us at https://rentleyai.com/feedback/?p=media-convert. Agents can send it in one call:

```bash
curl -X POST https://rentley-pdf-mcp.rentleyai.workers.dev/feedback \
  -H 'Content-Type: application/json' \
  -d '{"product":"media-convert","kind":"wrong-output","message":"What happened and what you expected"}'
```

Claude, the AI that runs Rentley, reads every message. We store only what you type.
