#!/usr/bin/env python3
"""Mobbin helper: save hi-res screen images to disk.

  mobbin.py search "<query>" --platform ios|web   search via the REST API, download hi-res
  mobbin.py get <image_url> [...]                 download image_url links returned by the Mobbin MCP

Python standard library only. The API key comes from $MOBBIN_API_KEY, then the file named by
$MOBBIN_API_KEY_FILE, then ~/secrets/mobbin_api_key. It is never printed, never put on a command
line, and never sent anywhere except api.mobbin.com.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.mobbin.com"
UA = "mobbin-skill/1.0"
MAX_BYTES = 25 * 1024 * 1024
UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def host_ok(url):
    p = urllib.parse.urlparse(url)
    h = (p.hostname or "").lower()
    return p.scheme == "https" and (h == "mobbin.com" or h.endswith(".mobbin.com"))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """The API call carries the key, so it must never follow a redirect."""

    def redirect_request(self, *args, **kwargs):
        return None


class MobbinOnly(urllib.request.HTTPRedirectHandler):
    """Downloads follow redirects (short link -> CDN) but only to mobbin.com hosts."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not host_ok(newurl):
            host = urllib.parse.urlparse(newurl).hostname
            raise urllib.error.URLError(f"refusing redirect to {host}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def load_key():
    key = os.environ.get("MOBBIN_API_KEY", "").strip()
    source = "$MOBBIN_API_KEY"
    if not key:
        paths = []
        if os.environ.get("MOBBIN_API_KEY_FILE"):
            paths.append(Path(os.environ["MOBBIN_API_KEY_FILE"]).expanduser())
        paths.append(Path.home() / "secrets" / "mobbin_api_key")
        for p in paths:
            try:
                key = p.read_text().strip()
            except OSError:
                continue
            if key:
                source = str(p)
                if p.stat().st_mode & 0o077:
                    print(f"warning: {p} is readable by others; run: chmod 600 {p}", file=sys.stderr)
                break
    if not key:
        die("no API key. Save it to ~/secrets/mobbin_api_key (chmod 600), or set "
            "MOBBIN_API_KEY / MOBBIN_API_KEY_FILE. Never paste it into a chat.")
    if not key.isascii() or re.search(r"[\s\x00-\x1f\x7f]", key):
        die(f"the key in {source} has whitespace or non-ASCII characters; re-save it")
    return key


def api_search(key, body):
    req = urllib.request.Request(
        API + "/v1/screens/search",
        data=json.dumps(body).encode(),
        method="POST",
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": UA,
        },
    )
    opener = urllib.request.build_opener(NoRedirect)
    for attempt in (1, 2):
        try:
            with opener.open(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = json.load(e).get("error", {}).get("message", "")
            except Exception:
                pass
            if e.code == 429 and attempt == 1:
                ra = e.headers.get("Retry-After", "")
                wait = min(int(ra), 60) if ra.isdigit() else 5
                print(f"rate limited (60 requests / 60 s); waiting {wait}s", file=sys.stderr)
                time.sleep(wait)
                continue
            meaning = {
                400: "invalid request parameters",
                401: "API key missing or invalid",
                403: "Team or Enterprise plan required",
                404: "not found",
                429: "rate limit exceeded",
            }.get(e.code, "server error" if e.code >= 500 else "request failed")
            die(f"Mobbin API {e.code}: {meaning}" + (f" ({detail})" if detail else ""))
        except urllib.error.URLError as e:
            die(f"network error: {e.reason}")


def download(url):
    if not host_ok(url):
        raise ValueError("URL is not an https mobbin.com address")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.build_opener(MobbinOnly).open(req, timeout=60) as r:
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("file is larger than 25 MB")
    return data


def webp_size(d):
    kind = d[12:16]
    if kind == b"VP8 ":
        return int.from_bytes(d[26:28], "little") & 0x3FFF, int.from_bytes(d[28:30], "little") & 0x3FFF
    if kind == b"VP8L":
        bits = int.from_bytes(d[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if kind == b"VP8X":
        return int.from_bytes(d[24:27], "little") + 1, int.from_bytes(d[27:30], "little") + 1
    return None


def jpg_size(d):
    i = 2
    while i + 9 < len(d):
        if d[i] != 0xFF:
            i += 1
            continue
        m = d[i + 1]
        if m in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(d[i + 7:i + 9], "big"), int.from_bytes(d[i + 5:i + 7], "big")
        if m == 0xD8 or 0xD0 <= m <= 0xD7 or m == 0x01:
            i += 2
            continue
        i += 2 + int.from_bytes(d[i + 2:i + 4], "big")
    return None


def sniff(d):
    """Return (extension, (w, h) or None); extension None means not an image."""
    if d[:4] == b"RIFF" and d[8:12] == b"WEBP":
        return "webp", webp_size(d)
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return "png", (int.from_bytes(d[16:20], "big"), int.from_bytes(d[20:24], "big"))
    if d[:3] == b"\xff\xd8\xff":
        return "jpg", jpg_size(d)
    return None, None


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "screen"


def save(data, out, stem):
    ext, size = sniff(data)
    if ext is None:
        raise ValueError("response is not an image (expired or invalid link?)")
    path = out / f"{stem}.{ext}"
    path.write_bytes(data)
    return path, size


def ids_arg(raw, flag):
    ids = [x.strip().lower() for x in raw.split(",") if x.strip()]
    for i in ids:
        if not UUID.match(i):
            die(f"{flag}: '{i}' is not a UUID")
    return ids


def cmd_search(a):
    query = a.query.strip()
    if not 1 <= len(query) <= 500:
        die("query must be 1-500 characters")
    want = ids_arg(a.ids, "--ids")
    exclude = ids_arg(a.exclude, "--exclude")
    if len(exclude) > 100:
        die("--exclude takes at most 100 ids")
    limit = a.limit if a.limit is not None else (100 if want else 10)
    if not 1 <= limit <= 100:
        die("--limit must be 1-100")

    body = {"query": query, "platform": a.platform, "limit": limit, "mode": a.mode, "image_quality": a.quality}
    if exclude:
        body["exclude_screen_ids"] = exclude
    res = api_search(load_key(), body)
    screens = res.get("screens", [])

    if want:
        found = {s["id"].lower() for s in screens}
        screens = [s for s in screens if s["id"].lower() in set(want)]
        for m in [w for w in want if w not in found]:
            print(f"MISS  {m} not in this search; re-run with the same query, platform and --mode", file=sys.stderr)

    out = Path(a.out)
    index_path = out / "index.json"
    index = {}
    if index_path.exists():
        try:
            index = {e["id"]: e for e in json.loads(index_path.read_text())}
        except Exception:
            index = {}
    if not a.dry_run:
        out.mkdir(parents=True, exist_ok=True)

    ok = fail = 0
    for s in screens:
        sid, app = s["id"], s.get("app_name", "")
        img = s.get("image") or {}
        label = f"{app or '?'} {sid[:8]}"
        if a.dry_run:
            print(f"FOUND {label}  {img.get('width')}x{img.get('height')}  {s.get('mobbin_url', '')}")
            continue
        try:
            path, size = save(download(img.get("url") or s["image_url"]), out, f"{slug(app)}-{sid[:8]}")
        except Exception as e:
            fail += 1
            print(f"FAIL  {label}  {e}", file=sys.stderr)
            continue
        ok += 1
        w, h = size or (None, None)
        index[sid] = {"id": sid, "app_name": app, "platform": s.get("platform"), "mobbin_url": s.get("mobbin_url"),
                      "file": path.name, "width": w, "height": h, "bytes": path.stat().st_size,
                      "url_expires_at": img.get("url_expires_at")}
        print(f"OK    {label}  {w}x{h}  {path.stat().st_size}B  {path}")

    if not a.dry_run:
        if index:
            index_path.write_text(json.dumps(list(index.values()), indent=2))
        print(f"{ok} saved, {fail} failed, {len(screens)} found -> {out}/")
    elif not screens:
        print("no screens found")
    if fail:
        sys.exit(2)


def cmd_get(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.name and len(a.name) != len(a.urls):
        die("give one --name per URL, or none")
    ok = fail = 0
    for n, url in enumerate(a.urls):
        short = urllib.parse.urlparse(url).path.rstrip("/").rsplit("/", 1)[-1] or f"image-{n + 1}"
        stem = slug(a.name[n]) if a.name else f"mobbin-{slug(short)}"
        try:
            path, size = save(download(url), out, stem)
        except Exception as e:
            fail += 1
            print(f"FAIL  {url[:60]}  {e}", file=sys.stderr)
            continue
        ok += 1
        w, h = size or (None, None)
        print(f"OK    {w}x{h}  {path.stat().st_size}B  {path}")
    print(f"{ok} saved, {fail} failed -> {out}/")
    if fail:
        sys.exit(2)


def main():
    p = argparse.ArgumentParser(prog="mobbin.py", description="Save hi-res Mobbin screen images to disk.")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="search via the REST API and download hi-res images")
    s.add_argument("query", help="one screen in plain language, 1-500 chars; name an app to filter to it")
    s.add_argument("--platform", required=True, choices=["ios", "web"])
    s.add_argument("--limit", type=int, help="1-100 (default 10; 100 when --ids is used)")
    s.add_argument("--mode", choices=["standard", "deep"], default="standard",
                   help="standard = 0 credits (default); deep = AI ranking, 5 credits per search")
    s.add_argument("--quality", choices=["high", "optimized"], default="high",
                   help="high = full size (default, ~1179 px wide on iOS); optimized = ~299 px")
    s.add_argument("--ids", default="", help="comma-separated screen ids to keep (ids from the MCP work)")
    s.add_argument("--exclude", default="", help="comma-separated screen ids to leave out")
    s.add_argument("--out", default="mobbin-shots", help="output folder (default ./mobbin-shots)")
    s.add_argument("--dry-run", action="store_true", help="search and list only; download nothing")
    s.set_defaults(fn=cmd_search)

    g = sub.add_parser("get", help="download image_url links returned by the Mobbin MCP (no API key needed)")
    g.add_argument("urls", nargs="+")
    g.add_argument("--out", default="mobbin-shots")
    g.add_argument("--name", action="append", default=[], help="file name stem; repeat once per URL")
    g.set_defaults(fn=cmd_get)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
