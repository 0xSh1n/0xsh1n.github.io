#!/usr/bin/env python3
"""Fetch Spotify currently-playing (or last-played fallback) via Web API
-> data/now-playing.json.
Auth: SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET / SPOTIFY_REFRESH_TOKEN secrets."""
import base64, json, os, sys, urllib.request, urllib.parse

OUT = "data/now-playing.json"
CID = os.environ.get("SPOTIFY_CLIENT_ID", "").strip()
CSEC = os.environ.get("SPOTIFY_CLIENT_SECRET", "").strip()
RTOK = os.environ.get("SPOTIFY_REFRESH_TOKEN", "").strip()

if not (CID and CSEC and RTOK):
    print("Spotify secrets not set — skipping")
    sys.exit(0)

# 1) refresh -> access token
body = urllib.parse.urlencode({"grant_type": "refresh_token", "refresh_token": RTOK}).encode()
req = urllib.request.Request("https://accounts.spotify.com/api/token", data=body, headers={
    "Authorization": "Basic " + base64.b64encode(f"{CID}:{CSEC}".encode()).decode(),
    "Content-Type": "application/x-www-form-urlencoded"})
with urllib.request.urlopen(req, timeout=25) as r:
    at = json.load(r)["access_token"]

def api(path):
    req = urllib.request.Request(f"https://api.spotify.com/v1/{path}",
                                 headers={"Authorization": f"Bearer {at}"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)

def emit(kind, item, progress_ms=None, is_playing=False):
    t = item.get("track", item)
    out = {
        "kind": kind,                     # "now" | "last"
        "is_playing": is_playing,
        "title": t.get("name"),
        "artist": ", ".join(a["name"] for a in t.get("artists", [])),
        "album": t.get("album", {}).get("name"),
        "url": t.get("external_urls", {}).get("spotify"),
        "preview_url": t.get("preview_url"),
        "cover": (t.get("album", {}).get("images") or [{}])[0].get("url"),
        "track_id": t.get("id"),
        "spotify_type": t.get("album", {}).get("album_type", "track"),  # "track" -> iframe embeddable
    }
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1)
    print(f"wrote {OUT}: [{kind}] {out['title']} — {out['artist']}")

try:
    np = api("me/player/currently-playing")
    item = np.get("item")
    if np.get("is_playing") and item:
        emit("now", item, np.get("progress_ms"), True)
        sys.exit(0)
    if item:  # paused → treat as last played
        emit("last", item, np.get("progress_ms"), False)
        sys.exit(0)
    raise RuntimeError("no item")
except Exception as e:
    print(f"currently-playing unavailable ({e.__class__.__name__}) — falling back to last played", file=sys.stderr)

# 2) fallback: last recently-played track
rp = api("me/player/recently-played?limit=1")
items = rp.get("items", [])
if items:
    emit("last", items[0]["track"])
else:
    print("no recent tracks at all")
