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

def check(resp):
    # labs api wraps: {status: true, data: {...}} or direct
    if isinstance(resp, dict) and "data" in resp and isinstance(resp["data"], dict):
        return resp["data"]
    return resp

sections = []

# --- BOXES ---
d = check(htb(f"user/profile/progress/machines/{HTB_USER_ID}"))
if "profile" in d and isinstance(d["profile"], dict):
    d = d["profile"]
rows = []
for m in (d.get("machine_difficulties") or []):
    done, total = m.get("owned_machines", 0), m.get("total_machines", 0)
    if total:
        rows.append({"label": m["name"].lower(), "done": done, "total": total, "hot": done > 0})
if rows:
    sections.append({"label": "BOXES", "rows": rows})

# --- CHALLS ---
d = check(htb(f"user/profile/progress/challenges/{HTB_USER_ID}"))
if "profile" in d and isinstance(d["profile"], dict):
    d = d["profile"]
rows = []
for c in (d.get("challenge_categories") or d.get("categories") or []):
    done, total = c.get("owned_flags", 0), c.get("total_flags", 0)
    if total:
        rows.append({"label": c["name"].lower(), "done": done, "total": total, "hot": done > 0})
if rows:
    sections.append({"label": "CHALLS", "rows": rows})

# --- SHERLOCKS ---
d = check(htb(f"user/profile/progress/sherlocks/{HTB_USER_ID}"))
if "profile" in d and isinstance(d["profile"], dict):
    d = d["profile"]
rows = []
for c in (d.get("sherlock_categories") or d.get("categories") or []):
    done, total = c.get("owned_flags", 0), c.get("total_flags", 0)
    if total:
        rows.append({"label": c["name"].lower(), "done": done, "total": total, "hot": done > 0})
if rows:
    sections.append({"label": "SHERLOCKS", "rows": rows})

out = {"sections": sections}
os.makedirs("data", exist_ok=True)
with open(OUT, "w") as f:
    json.dump(out, f, indent=1)
msg = ", ".join(f"{s['label']}={len(s['rows'])}" for s in out["sections"]) if out["sections"] else "EMPTY — check keys"
print(f"wrote {OUT}: {msg}")
if not sections:
    print(json.dumps(d)[:400])
