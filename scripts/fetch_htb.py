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
details = {}   # per-section breakdown rows → kept for the about page later

def _fetch_one(scope, done_key, total_key, diff_field, diff_done, diff_total):
    d = check(htb(f"user/profile/progress/{scope}/{HTB_USER_ID}"))
    if "profile" in d and isinstance(d["profile"], dict):
        d = d["profile"]
    # envelope: machines exposes aggregated totals directly
    agg = {}
    if scope == "machines":
        agg = d.get("machine_owns") or {}
    elif scope == "challenges":
        agg = d.get("challenge_owns") or {}
    elif scope == "sherlocks":
        agg = d.get("sherlock_owns") or {}
    done = agg.get("solved", agg.get("owned", 0)) or sum(m.get(diff_done, 0) for m in (d.get(diff_field) or []))
    total = agg.get("total", 0) or sum(m.get(diff_total, 0) for m in (d.get(diff_field) or []))
    det = [{"label": m["name"].lower(), "done": m.get(diff_done, 0), "total": m.get(diff_total, 0), "hot": m.get(diff_done, 0) > 0}
           for m in (d.get(diff_field) or []) if m.get(diff_total)]
    return done, total, det

done, total, det = _fetch_one("machines", "solved", "total", "machine_difficulties", "owned_machines", "total_machines")
details["BOXES"] = det
if total:
    sections.append({"label": "MACHINES", "rows": [{"label": "machines", "done": done, "total": total, "hot": done > 0}]})

done, total, det = _fetch_one("challenges", "solved", "total", "challenge_categories", "owned_flags", "total_flags")
details["CHALLS"] = det
if total:
    sections.append({"label": "CHALLENGES", "rows": [{"label": "challenges", "done": done, "total": total, "hot": done > 0}]})

done, total, det = _fetch_one("sherlocks", "solved", "total", "challenge_difficulties", "owned_challenges", "total_challenges")
details["SHERLOCKS"] = det
if total:
    sections.append({"label": "SHERLOCKS", "rows": [{"label": "sherlocks", "done": done, "total": total, "hot": done > 0}]})

out = {"sections": sections, "details": details}
os.makedirs("data", exist_ok=True)
with open(OUT, "w") as f:
    json.dump(out, f, indent=1)
msg = ", ".join(f"{s['label']}={len(s['rows'])}" for s in out["sections"]) if out["sections"] else "EMPTY — check keys"
print(f"wrote {OUT}: {msg}")
if not out["sections"]:
    print("DEBUG keys:", [k for k in (d or {}).keys()])
