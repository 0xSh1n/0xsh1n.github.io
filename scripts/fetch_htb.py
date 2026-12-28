#!/usr/bin/env python3
"""Fetch HTB progress (machines/challenges/sherlocks) via labs.hackthebox.com API v4
-> data/htb.json. Auth via App token (secret HTB_TOKEN)."""
import json, os, sys, urllib.request

HTB_TOKEN = os.environ.get("HTB_TOKEN", "").strip()
HTB_USER_ID = os.environ.get("HTB_USER_ID", "").strip()
OUT = "data/htb.json"

if not HTB_TOKEN:
    print("HTB_TOKEN not set — skipping")
    sys.exit(0)

BASE = "https://labs.hackthebox.com/api/v4"

def htb(path):
    req = urllib.request.Request(
        f"{BASE}/{path}",
        headers={"Authorization": f"Bearer {HTB_TOKEN}",
                 "Accept": "application/json",
                 "User-Agent": "sh1n-chronicles/1.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)

def sec(name, resp, extract_rows):
    try:
        d = check(resp)
        if "profile" in d and isinstance(d["profile"], dict):
            d = d["profile"]
        rows = extract_rows(d)
        return {"label": name, "rows": rows} if rows else None
    except Exception as e:
        print(f"{name}: {e.__class__.__name__}: {e}", file=sys.stderr)
        return None

def check(resp):
    # labs api wraps: {status: true, data: {...}} or direct
    if isinstance(resp, dict) and "data" in resp and isinstance(resp["data"], dict):
        return resp["data"]
    return resp

sections = []

def _rows_diff(d, field):
    return [{"label": m["name"].lower(), "done": m["owned_machines"], "total": m["total_machines"], "hot": m["owned_machines"] > 0}
            for m in (d.get(field) or []) if m.get("total_machines")]

def _rows_flags(d, field):
    return [{"label": c["name"].lower(), "done": c["owned_flags"], "total": c["total_flags"], "hot": c["owned_flags"] > 0}
            for c in (d.get(field) or []) if c.get("total_flags")]

sections.append(s := sec("BOXES", htb(f"user/profile/progress/machines/{HTB_USER_ID}"),
                        lambda d: _rows_diff(d, "machine_difficulties")))
sections = [x for x in sections if x]
sections += [x for x in [sec("CHALLS", htb(f"user/profile/progress/challenges/{HTB_USER_ID}"),
                             lambda d: _rows_flags(d, "challenge_categories") or _rows_flags(d, "categories"))] if x]
def _rows_challdiff(d):
    return [{"label": m["name"].lower(), "done": m["owned_challenges"], "total": m["total_challenges"], "hot": m["owned_challenges"] > 0}
            for m in (d.get("challenge_difficulties") or []) if m.get("total_challenges")]
sections += [x for x in [sec("SHERLOCKS", htb(f"user/profile/progress/sherlocks/{HTB_USER_ID}"),
                             lambda d: _rows_challdiff(d, ))] if x]

out = {"sections": sections}
os.makedirs("data", exist_ok=True)
with open(OUT, "w") as f:
    json.dump(out, f, indent=1)
msg = ", ".join(f"{s['label']}={len(s['rows'])}" for s in out["sections"]) if out["sections"] else "EMPTY — check keys"
print(f"wrote {OUT}: {msg}")
if not out["sections"]:
    print("DEBUG keys:", [k for k in (d or {}).keys()])
