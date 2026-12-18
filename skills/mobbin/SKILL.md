---
name: mobbin
description: "Use for UI design references from Mobbin: finding screens, flows, website sections or saved collections, and saving hi-res images to disk. Unifies the Mobbin MCP (look, browse, save to collections) with the Mobbin REST API (bulk or scripted hi-res download)."
---

# Mobbin

Two routes reach the same screens. Pick by the job.

## Pick the route

```
What does the user want?
├── See, compare or get inspired
│   ├── screens                       → MCP search_screens
│   ├── multi-step journeys           → MCP search_flows
│   └── website sections (pricing…)   → MCP search_sections
├── Image files on disk
│   ├── already searched with the MCP → scripts/mobbin.py get <image_url>…   (no key, no new search)
│   └── not searched yet, > 30 screens, or no MCP → scripts/mobbin.py search …   (API, needs key)
├── Keep things inside Mobbin         → MCP list_collections / create_collection / save_content / add_comment
└── Flows or sections as files        → not verified, see "Not verified"
```

## What was verified (2026-12-18, iOS screen "N26 login", plus web dry-runs)

- The MCP **inline image** is a ~299×678 preview. The MCP **`image_url`** is a different thing: it redirects (302) to the full image, 1179×2676, byte-identical to the API's `image_quality: "high"`. Web screens come out up to 1920 px wide.
- So never save the inline image, and never conclude "the MCP can't do hi-res". Download `image_url`.
- `image_url` needs no key and expires after 30 days. An expired link returns something that is not an image; re-search.
- A "curated by Mobbin" bar is baked into the bottom of the iOS screens seen so far. Crop it when the image must be clean.
- The screen `id` is the same in the MCP and the API.

## MCP rules

- Look at the returned images. Metadata is only app name and platform; describing a screen from it is a guess.
- One screen, journey or section per query. Combining intents narrows the results to nothing. Name the kind of app; name a specific app to filter to it. Never put ios/web in the query: use `platform`.
- Send `task_intent` (one English sentence, no verbatim user text, no personal data), `output_destination` and `output_tool`. Keep all three identical across every call of one task; Mobbin tunes results with them.
- Default `mode: "standard"`. `deep` costs 5 AI credits per search and is capped at 500 per day on the MCP. Use it only for a nuanced query, and say so. Standard search, browsing, saving and downloading cost 0.
- When a result has `ai_usage_notice`, show its `text` to the user word for word after the results.
- Inline images use context. Use `limit` 5–8 to compare. Past ~10 screens, switch to the API route, which returns metadata only.
- Limits per call: screens ≤ 30; flows ≤ 10 per page; sections ≤ 30 per page.
- Writes change the user's Mobbin account. Call `save_content` or `create_collection` only when the user asked to save. Show the user the exact text of an `add_comment` first: teammates see it.

## API route: `scripts/mobbin.py`

```bash
S=~/.agents/skills/mobbin/scripts/mobbin.py
python3 $S search "login screen with biometric authentication" --platform ios --limit 5 --out /tmp/shots
python3 $S search "pricing page" --platform web --dry-run              # list only, download nothing
python3 $S search "<same query>" --platform ios --ids <uuid>,<uuid>    # specific screens found via the MCP
python3 $S get <image_url> [<image_url>…] --name n26-login --out /tmp/shots
```

- Defaults: `--mode standard`, `--quality high`, limit 10 (100 with `--ids`). Output: `<app>-<id8>.webp` plus `index.json` (id, app, size, mobbin_url, expiry).
- The REST API has one endpoint, `POST /v1/screens/search`. There is no fetch-by-id, so `--ids` only finds screens inside the search window. Match the original query, platform and `--mode`. It prints `MISS` for ids not found; fall back to `get` with the MCP `image_url`.
- Requires a Team or Enterprise plan. Rate limit: 60 requests per 60 s per workspace; the script retries a 429 once, honouring `Retry-After`.
- Exit codes: 0 ok, 1 error, 2 some downloads failed.
- Files are WebP. Convert with `dwebp in.webp -o out.png` when `dwebp` exists.
- Pick `--out` outside the repo, or a git-ignored folder. These are third-party images; a stray `git add` publishes them. Check Mobbin's terms before shipping, publishing or redistributing any of them.

## The API key

- Stored at `~/secrets/mobbin_api_key`, mode 600. The script also reads `$MOBBIN_API_KEY` or the file named by `$MOBBIN_API_KEY_FILE`.
- Never ask the user to paste the key into the chat: transcripts are stored in plain text and sent to the model provider. Tell them to write the file themselves (`nano`, or `pbpaste | ssh <host> 'cat > ~/secrets/mobbin_api_key'`).
- Never print the key, pass it on a command line (`curl -H "Authorization: Bearer $KEY"` shows in the process list), or commit it. Use the script; it sends the key only to `api.mobbin.com`, follows no redirect on that call, and downloads only from `mobbin.com` hosts.
- To check a key's shape without showing it, print length and character classes only. If it leaked, revoke it in Settings > API keys and create a new one.

## When it fails

| Message | Meaning and action |
|---|---|
| `401 … Invalid API key` | The file holds something else, or the key was revoked. Re-save a fresh key. |
| `403 Team or Enterprise plan required` | The workspace plan has no REST API. Use the MCP route and `get`. |
| `429` | Over 60 requests per 60 s. Wait `Retry-After`. |
| `response is not an image` | The link expired (30 days) or was truncated. Search again. |
| MCP tool errors about authorization | The user must re-authorize the Mobbin MCP. Report it; do not work around it. |

## Not verified

- Image resolution of `search_flows` and `search_sections` results, and whether their links download at full size.
- Whether API `mode: "deep"` spends AI credits. Treat it as costing 5.
- Downloading web screens through the script: only a dry-run was run, which showed 1920 px widths.
